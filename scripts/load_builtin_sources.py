#!/usr/bin/env python3
"""
Load built-in sources (e.g., tax laws) from PDF files.

This script processes PDF files from a configured directory and creates built-in sources
using the same pipeline as user-uploaded sources. Built-in sources are:
- Always available in all notebooks (automatically included in search and context)
- Hidden from the UI (not shown in source listings)
- Read-only (cannot be deleted or modified)

Usage:
    python scripts/load_builtin_sources.py [--dir /path/to/pdfs] [--force]

Environment Variables Required:
    SURREAL_URL - Database connection URL (e.g., ws://localhost:8000/rpc)
    SURREAL_USER - Database username
    SURREAL_PASSWORD - Database password
    SURREAL_NAMESPACE - Database namespace
    SURREAL_DATABASE - Database name

    Or load from .env file in project root.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import List, Optional

from loguru import logger

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        logger.info(f"Loaded environment variables from {env_path}")
    else:
        # Try docker.env as fallback
        docker_env_path = Path(__file__).parent.parent / "docker.env"
        if docker_env_path.exists():
            load_dotenv(docker_env_path)
            logger.info(f"Loaded environment variables from {docker_env_path}")
except ImportError:
    # python-dotenv not installed, continue without it
    logger.debug("python-dotenv not installed, using system environment variables only")

# Add parent directory to path to import open_notebook modules
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import commands to register them (required for vectorize_source command)
# This must happen before importing Source.vectorize() which uses submit_command()
try:
    # Import all command modules to register them with surreal-commands
    import commands.embedding_commands  # noqa: F401 - registers vectorize_source
    import commands.source_commands  # noqa: F401
    # Explicitly import the command function to ensure it's registered
    from commands.embedding_commands import vectorize_source_command  # noqa: F401
    logger.info("Commands registered successfully")
except Exception as e:
    logger.warning(f"Failed to import some commands: {e}")
    logger.warning("Vectorization may fail if commands are not registered")

from open_notebook.database.repository import db_connection, repo_query
from open_notebook.domain.notebook import Source
from open_notebook.graphs.source import source_graph


async def check_existing_builtin_sources() -> int:
    """Check how many built-in sources already exist."""
    try:
        result = await repo_query(
            "SELECT count() as count FROM source WHERE is_builtin = true GROUP ALL",
            {}
        )
        if result and len(result) > 0:
            count = result[0].get("count", 0) if isinstance(result[0], dict) else result[0]
            return int(count) if count else 0
        return 0
    except Exception as e:
        logger.warning(f"Error checking existing built-in sources: {e}")
        return 0


async def get_pdf_files(directory: str) -> List[Path]:
    """Get all PDF files from the directory."""
    pdf_dir = Path(directory)
    if not pdf_dir.exists():
        logger.error(f"Directory does not exist: {directory}")
        return []
    
    if not pdf_dir.is_dir():
        logger.error(f"Path is not a directory: {directory}")
        return []
    
    pdf_files = list(pdf_dir.glob("*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDF files in {directory}")
    return pdf_files


async def load_builtin_source(pdf_path: Path, force: bool = False) -> Optional[str]:
    """
    Load a single PDF as a built-in source.
    
    Args:
        pdf_path: Path to the PDF file
        force: If True, reload even if source already exists
    
    Returns:
        Source ID if successful, None otherwise
    """
    try:
        # Check if source with this filename already exists
        if not force:
            existing = await repo_query(
                """
                SELECT id FROM source 
                WHERE is_builtin = true 
                  AND asset.file_path = $file_path
                LIMIT 1
                """,
                {"file_path": str(pdf_path)}
            )
            if existing and len(existing) > 0:
                source_id = existing[0].get("id") if isinstance(existing[0], dict) else existing[0]
                logger.info(f"Skipping {pdf_path.name} - already loaded as {source_id}")
                return str(source_id)
        
        logger.info(f"Processing {pdf_path.name}...")
        
        # Create source record with is_builtin=true
        source = Source(
            title=pdf_path.stem,  # Use filename without extension as title
            topics=[],
            is_builtin=True
        )
        await source.save()
        
        logger.info(f"Created source record: {source.id}")
        
        # Process via source_graph (same pipeline as user uploads)
        result = await source_graph.ainvoke({
            "content_state": {
                "file_path": str(pdf_path),
                "delete_source": False,  # Don't delete the original file
            },
            "source_id": str(source.id),
            "notebook_ids": [],  # Empty - not linked to any notebook
            "apply_transformations": [],  # No transformations by default
            "embed": True,  # Enable embedding for RAG
        })
        
        processed_source = result["source"]
        
        # Check if text was extracted successfully
        if not processed_source.full_text or not processed_source.full_text.strip():
            logger.warning(
                f"No text extracted from {pdf_path.name}. "
                "This may be an image-only PDF that requires OCR, or the extraction failed. "
                "Source created but not embedded."
            )
            # Source is still created, just without embeddings
            # This is acceptable - user can retry later or the PDF might need OCR
        else:
            logger.success(f"Successfully processed {pdf_path.name} as built-in source {processed_source.id}")
        
        return str(processed_source.id)
        
    except Exception as e:
        logger.error(f"Failed to load {pdf_path.name}: {e}")
        logger.exception(e)
        return None


async def main():
    """Main function to load built-in sources."""
    import argparse
    
    # Check required environment variables
    required_vars = ["SURREAL_URL", "SURREAL_USER", "SURREAL_PASSWORD", "SURREAL_NAMESPACE", "SURREAL_DATABASE"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error("Missing required environment variables:")
        for var in missing_vars:
            logger.error(f"  - {var}")
        logger.error("\nPlease set these variables or create a .env file in the project root.")
        logger.error("Example .env file:")
        logger.error("  SURREAL_URL=ws://localhost:8000/rpc")
        logger.error("  SURREAL_USER=root")
        logger.error("  SURREAL_PASSWORD=root")
        logger.error("  SURREAL_NAMESPACE=open_notebook")
        logger.error("  SURREAL_DATABASE=open_notebook")
        sys.exit(1)
    
    parser = argparse.ArgumentParser(
        description="Load built-in sources (e.g., tax laws) from PDF files"
    )
    parser.add_argument(
        "--dir",
        type=str,
        default=os.getenv("QISTAX_BUILTIN_SOURCES_DIR", "data/builtin_sources"),
        help="Directory containing PDF files (default: data/builtin_sources or QISTAX_BUILTIN_SOURCES_DIR env var)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reload sources even if they already exist"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only check how many built-in sources exist, don't load anything"
    )
    
    args = parser.parse_args()
    
    # Initialize database connection
    async with db_connection() as _:
        # Check existing built-in sources
        existing_count = await check_existing_builtin_sources()
        logger.info(f"Found {existing_count} existing built-in sources")
        
        if args.check_only:
            logger.info("Check-only mode: exiting")
            return
        
        if existing_count > 0 and not args.force:
            logger.warning(
                f"Found {existing_count} existing built-in sources. "
                "Use --force to reload them, or they will be skipped."
            )
        
        # Get PDF files
        pdf_files = await get_pdf_files(args.dir)
        if not pdf_files:
            logger.error("No PDF files found. Exiting.")
            return
        
        # Process each PDF
        success_count = 0
        failed_count = 0
        
        for pdf_file in pdf_files:
            source_id = await load_builtin_source(pdf_file, force=args.force)
            if source_id:
                success_count += 1
            else:
                failed_count += 1
        
        # Summary
        logger.info("=" * 60)
        logger.info(f"Processing complete:")
        logger.info(f"  Successfully loaded: {success_count}/{len(pdf_files)}")
        logger.info(f"  Failed: {failed_count}/{len(pdf_files)}")
        
        if success_count > 0:
            final_count = await check_existing_builtin_sources()
            logger.info(f"  Total built-in sources in database: {final_count}")
        
        logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

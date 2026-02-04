#!/usr/bin/env python3
"""Quick test script for built-in sources integration."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from open_notebook.database.repository import db_connection, repo_query
from open_notebook.domain.notebook import Notebook, Source, vector_search
from open_notebook.utils.context_builder import ContextBuilder


async def run_tests():
    async with db_connection() as _:
        print("=" * 60)
        print("Testing Built-in Sources Integration")
        print("=" * 60)
        
        # Test 1: Check built-in sources exist
        print("\n1. Checking built-in sources in database...")
        builtin_sources = await repo_query(
            "SELECT id, title FROM source WHERE is_builtin = true",
            {}
        )
        print(f"   Found {len(builtin_sources)} built-in sources")
        if builtin_sources:
            for src in builtin_sources[:5]:  # Show first 5
                print(f"   - {src.get('id')}: {src.get('title')}")
        else:
            print("   ⚠️  No built-in sources found. Run load_builtin_sources.py first!")
            return
        
        builtin_ids = [str(s.get('id')) for s in builtin_sources]
        
        # Test 2: Verify they don't appear in notebook sources
        print("\n2. Testing notebook source filtering...")
        notebooks = await repo_query("SELECT id FROM notebook LIMIT 1", {})
        if notebooks:
            notebook_id = str(notebooks[0].get('id'))
            notebook = await Notebook.get(notebook_id)
            sources = await notebook.get_sources()
            builtin_count = sum(1 for s in sources if s.is_builtin)
            print(f"   Notebook {notebook_id} has {len(sources)} sources")
            print(f"   Built-in sources in list: {builtin_count} (should be 0)")
            if builtin_count > 0:
                print("   ❌ FAIL: Built-in sources should not appear in notebook sources!")
            else:
                print("   ✓ PASS: Built-in sources correctly filtered out")
        else:
            print("   ⚠️  No notebooks found. Create one first to test filtering.")
        
        # Test 3: Verify search includes built-in sources
        print("\n3. Testing search includes built-in sources...")
        try:
            results = await vector_search("tax", 10, source=True, note=False)
            print(f"   Search returned {len(results)} results")
            # Check if any results reference built-in sources
            found_builtin = False
            for result in results:
                parent_id = str(result.get('parent_id', ''))
                if parent_id in builtin_ids:
                    found_builtin = True
                    print(f"   ✓ Found built-in source in results: {parent_id}")
                    break
            if not found_builtin and len(results) > 0:
                print("   ⚠️  No built-in sources in search results (may need better query)")
            elif len(results) == 0:
                print("   ⚠️  No search results (may need embedding model configured)")
        except Exception as e:
            print(f"   ⚠️  Search test skipped: {e}")
        
        # Test 4: Verify context includes built-in sources
        print("\n4. Testing context includes built-in sources...")
        if notebooks:
            try:
                builder = ContextBuilder(notebook_id=notebook_id)
                context = await builder.build()
                context_source_ids = [s.get('id') for s in context.get('sources', [])]
                builtin_in_context = sum(1 for sid in context_source_ids if sid in builtin_ids)
                print(f"   Context has {len(context['sources'])} sources")
                print(f"   Built-in sources in context: {builtin_in_context}")
                if builtin_in_context > 0:
                    print("   ✓ PASS: Built-in sources included in context")
                else:
                    print("   ❌ FAIL: Built-in sources should be in context!")
            except Exception as e:
                print(f"   ⚠️  Context test failed: {e}")
        else:
            print("   ⚠️  No notebooks found. Create one first to test context.")
        
        # Test 5: Verify protection
        print("\n5. Testing built-in source protection...")
        if builtin_sources:
            test_source_id = str(builtin_sources[0].get('id'))
            try:
                source = await Source.get(test_source_id)
                print(f"   Testing source: {test_source_id}")
                print(f"   is_builtin flag: {source.is_builtin}")
                if source.is_builtin == True:
                    print("   ✓ PASS: Source correctly marked as built-in")
                else:
                    print("   ❌ FAIL: Source should be marked as built-in!")
            except Exception as e:
                print(f"   ⚠️  Could not load source: {e}")
        
        # Test 6: Check embeddings
        print("\n6. Checking embeddings for built-in sources...")
        if builtin_sources:
            test_source_id = str(builtin_sources[0].get('id'))
            embeddings = await repo_query(
                "SELECT count() as count FROM source_embedding WHERE source = $source_id GROUP ALL",
                {"source_id": test_source_id}
            )
            if embeddings and len(embeddings) > 0:
                count = embeddings[0].get('count', 0) if isinstance(embeddings[0], dict) else embeddings[0]
                print(f"   Source {test_source_id} has {count} embeddings")
                if count > 0:
                    print("   ✓ PASS: Embeddings generated for built-in source")
                else:
                    print("   ⚠️  No embeddings found (may still be processing)")
        
        print("\n" + "=" * 60)
        print("Test summary: Check results above")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_tests())

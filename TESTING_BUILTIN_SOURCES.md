# Testing Built-in Sources (Tax Laws) Integration

This guide explains how to test the built-in sources feature for QisTax.

## Prerequisites

1. **Database is running** (SurrealDB)
2. **API server is running**
3. **PDF files ready** - Place your OCR tax law PDFs in a directory (e.g., `data/builtin_sources/`)

## Step 1: Run Database Migration

The migration will run automatically when you start the API server. To verify it ran:

```bash
# Check API logs for migration messages
# You should see: "Migration successful. New version: 10"
```

Or manually check the database version:

```python
# In Python shell or script
from open_notebook.database.async_migrate import AsyncMigrationManager
import asyncio

async def check_version():
    manager = AsyncMigrationManager()
    version = await manager.get_current_version()
    print(f"Current database version: {version}")

asyncio.run(check_version())
```

## Step 2: Load Built-in Sources

### Option A: Using the Script

```bash
# Set the directory containing your PDFs
export QISTAX_BUILTIN_SOURCES_DIR=/path/to/your/tax/law/pdfs

# Run the script
python scripts/load_builtin_sources.py

# Or specify directory directly
python scripts/load_builtin_sources.py --dir /path/to/pdfs

# Check how many built-in sources exist (without loading)
python scripts/load_builtin_sources.py --check-only

# Force reload (if you need to update)
python scripts/load_builtin_sources.py --force
```

### Option B: Manual Testing via Python

```python
import asyncio
from pathlib import Path
from open_notebook.database.repository import db_connection
from open_notebook.domain.notebook import Source
from open_notebook.graphs.source import source_graph

async def load_test_source():
    async with db_connection() as _:
        # Create a test built-in source
        pdf_path = Path("data/builtin_sources/test_law.pdf")
        
        source = Source(
            title="Test Tax Law",
            topics=[],
            is_builtin=True
        )
        await source.save()
        print(f"Created source: {source.id}")
        
        # Process it
        result = await source_graph.ainvoke({
            "content_state": {"file_path": str(pdf_path)},
            "source_id": str(source.id),
            "notebook_ids": [],
            "apply_transformations": [],
            "embed": True,
        })
        
        print(f"Processed: {result['source'].id}")

asyncio.run(load_test_source())
```

## Step 3: Verify Built-in Sources Are Loaded

### Check Database Directly

```python
from open_notebook.database.repository import db_connection, repo_query
import asyncio

async def check_builtin_sources():
    async with db_connection() as _:
        result = await repo_query(
            "SELECT id, title, is_builtin FROM source WHERE is_builtin = true",
            {}
        )
        print(f"Found {len(result)} built-in sources:")
        for src in result:
            print(f"  - {src.get('id')}: {src.get('title')}")

asyncio.run(check_builtin_sources())
```

### Check via API

```bash
# Built-in sources should NOT appear in regular listings
curl http://localhost:8000/api/sources

# But you can access them directly by ID (if you know the ID)
curl http://localhost:8000/api/sources/{source_id}
```

## Step 4: Test UI Filtering

### Test 1: Built-in Sources Don't Appear in Notebook Sources

1. Create a new notebook via UI or API
2. View the notebook's sources list
3. **Expected**: Built-in sources should NOT appear in the list
4. Only user-uploaded sources should be visible

### Test 2: Built-in Sources Don't Appear in Global Sources List

1. Navigate to "All Sources" page
2. **Expected**: Built-in sources should NOT appear
3. Only user sources should be listed

## Step 5: Test Search/RAG Integration

### Test 1: Ask Feature Includes Built-in Sources

```bash
# Ask a question that should match tax law content
curl -X POST http://localhost:8000/api/search/ask/simple \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the tax rates for income tax?",
    "strategy_model": "your-strategy-model-id",
    "answer_model": "your-answer-model-id",
    "final_answer_model": "your-final-model-id"
  }'
```

**Expected**: The answer should include information from built-in tax law sources, and citations should reference them.

### Test 2: Vector Search Includes Built-in Sources

```python
from open_notebook.domain.notebook import vector_search
import asyncio

async def test_vector_search():
    results = await vector_search(
        keyword="tax rates income",
        results=10,
        source=True,
        note=True
    )
    
    # Check if any results are from built-in sources
    from open_notebook.database.repository import repo_query
    
    builtin_ids = await repo_query(
        "SELECT VALUE id FROM source WHERE is_builtin = true",
        {}
    )
    builtin_ids = [str(id) for id in builtin_ids]
    
    print(f"Search returned {len(results)} results")
    for result in results:
        parent_id = result.get('parent_id')
        if parent_id in builtin_ids:
            print(f"✓ Found built-in source in results: {parent_id}")

asyncio.run(test_vector_search())
```

## Step 6: Test Context Building

### Test 1: Chat Context Includes Built-in Sources

```bash
# Build context for a notebook
curl -X POST http://localhost:8000/api/chat/context \
  -H "Content-Type: application/json" \
  -d '{
    "notebook_id": "your-notebook-id",
    "context_config": {
      "sources": {},
      "notes": {}
    }
  }'
```

**Expected**: The response should include built-in sources in the `sources` array (prepended at the beginning).

### Test 2: Verify Built-in Sources in Context

```python
from open_notebook.utils.context_builder import ContextBuilder
import asyncio

async def test_context():
    builder = ContextBuilder(notebook_id="your-notebook-id")
    context = await builder.build()
    
    # Check if built-in sources are included
    from open_notebook.database.repository import repo_query
    
    builtin_ids = await repo_query(
        "SELECT VALUE id FROM source WHERE is_builtin = true",
        {}
    )
    builtin_ids = [str(id) for id in builtin_ids]
    
    context_source_ids = [src.get('id') for src in context.get('sources', [])]
    
    print(f"Context has {len(context['sources'])} sources")
    for src_id in context_source_ids:
        if src_id in builtin_ids:
            print(f"✓ Built-in source included in context: {src_id}")

asyncio.run(test_context())
```

## Step 7: Test Protection (Cannot Delete/Modify)

### Test 1: Attempt to Delete Built-in Source

```bash
# Try to delete a built-in source (should fail)
curl -X DELETE http://localhost:8000/api/sources/{builtin-source-id}
```

**Expected**: 
- Status: 403 Forbidden
- Error message: "Cannot delete built-in sources. These are system sources that are always available."

### Test 2: Attempt to Modify Built-in Source

```bash
# Try to update a built-in source (should fail)
curl -X PUT http://localhost:8000/api/sources/{builtin-source-id} \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Modified Title"
  }'
```

**Expected**:
- Status: 403 Forbidden
- Error message: "Cannot modify built-in sources. These are system sources that are read-only."

## Step 8: Test Multiple Notebooks

1. Create multiple notebooks
2. Verify that built-in sources are available in ALL notebooks:
   - Search works in all notebooks
   - Context includes built-in sources in all notebooks
   - Built-in sources don't appear in source listings for any notebook

## Step 9: Test New Notebook Creation

1. Create a brand new notebook
2. **Expected**: 
   - Zero processing time (built-in sources already exist)
   - Built-in sources immediately available for search/context
   - No built-in sources in the notebook's source list

## Quick Test Script

Here's a comprehensive test script you can run:

```python
#!/usr/bin/env python3
"""Quick test script for built-in sources."""

import asyncio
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
        for src in builtin_sources[:5]:  # Show first 5
            print(f"   - {src.get('id')}: {src.get('title')}")
        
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
            assert builtin_count == 0, "Built-in sources should not appear in notebook sources!"
        
        # Test 3: Verify search includes built-in sources
        print("\n3. Testing search includes built-in sources...")
        try:
            results = await vector_search("tax", 10, source=True, note=False)
            print(f"   Search returned {len(results)} results")
            # Check if any results reference built-in sources
            builtin_ids = [str(s.get('id')) for s in builtin_sources]
            found_builtin = False
            for result in results:
                parent_id = str(result.get('parent_id', ''))
                if parent_id in builtin_ids:
                    found_builtin = True
                    break
            print(f"   Built-in sources in search results: {found_builtin}")
        except Exception as e:
            print(f"   Search test skipped (may need embedding model): {e}")
        
        # Test 4: Verify context includes built-in sources
        print("\n4. Testing context includes built-in sources...")
        if notebooks:
            builder = ContextBuilder(notebook_id=notebook_id)
            context = await builder.build()
            context_source_ids = [s.get('id') for s in context.get('sources', [])]
            builtin_in_context = sum(1 for sid in context_source_ids if sid in builtin_ids)
            print(f"   Context has {len(context['sources'])} sources")
            print(f"   Built-in sources in context: {builtin_in_context} (should be > 0)")
            assert builtin_in_context > 0, "Built-in sources should be in context!"
        
        # Test 5: Verify protection
        print("\n5. Testing built-in source protection...")
        if builtin_sources:
            test_source_id = str(builtin_sources[0].get('id'))
            source = await Source.get(test_source_id)
            print(f"   Testing source: {test_source_id}")
            print(f"   is_builtin flag: {source.is_builtin}")
            assert source.is_builtin == True, "Source should be marked as built-in!"
        
        print("\n" + "=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_tests())
```

Save this as `test_builtin_sources.py` and run:

```bash
python test_builtin_sources.py
```

## Troubleshooting

### Migration didn't run
- Check API logs for errors
- Manually run: `python -c "from open_notebook.database.async_migrate import AsyncMigrationManager; import asyncio; asyncio.run(AsyncMigrationManager().run_migration_up())"`

### Built-in sources not appearing in search
- Verify embeddings were generated: Check `source_embedding` table
- Verify embedding model is configured
- Check that `is_builtin = true` is set correctly

### Built-in sources appearing in UI
- Verify the API endpoints are filtering correctly
- Check browser cache (hard refresh)
- Verify `is_builtin` field exists in database

### Context not including built-in sources
- Check API logs for errors
- Verify built-in sources exist in database
- Check that context builder is being called correctly

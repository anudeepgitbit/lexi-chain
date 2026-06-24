# IMPORT ERROR FIX - BACKEND STARTUP

## Issue Fixed ✅

**Error:** `ImportError: cannot import name 'delete_document_chunks' from 'app.services.vectorstore'`

### Root Cause
The file `app/api/documents.py` was importing `delete_document_chunks` function from `app/services/vectorstore.py`, but that function didn't exist in the vectorstore module.

### Solution Implemented
Added the missing `delete_document_chunks()` function to `BACKEND/app/services/vectorstore.py`:

```python
def delete_document_chunks(
    user_id: str,
    doc_id: str,
) -> None:
    """
    Delete all chunks belonging to a specific document from the user's collection.
    """
    collection = get_or_create_collection(user_id)
    
    # Find all chunk IDs for this document
    results = collection.get(
        where={"doc_id": doc_id},
        include=[],
    )
    
    if results and results["ids"]:
        collection.delete(ids=results["ids"])
        print(f"[VECTORSTORE] Deleted {len(results['ids'])} chunks for doc {doc_id}")
```

### What It Does
- Removes all vector embeddings/chunks for a document when it's deleted
- Ensures clean removal from ChromaDB vector store
- Prevents orphaned chunks in the vector database

## Status ✅
**Backend is now running successfully on http://0.0.0.0:8000**

### Verification
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [8732] using WatchFiles
```

No errors - Backend is operational and ready for API requests.

#!/usr/bin/env python3
"""
Clear ChromaDB corrupted embeddings.

Use this when you see:
  "Collection expecting embedding with dimension of 1024, got 384"

This script deletes ChromaDB data so it can reinitialize fresh.
"""

import os
import shutil
from pathlib import Path

# ChromaDB data directory
CHROMA_DIR = Path("./chroma_data")

def clear_chroma():
    """Delete all ChromaDB data."""
    if CHROMA_DIR.exists():
        print(f"🗑️  Deleting {CHROMA_DIR}...")
        shutil.rmtree(CHROMA_DIR)
        print(f"✅ Deleted {CHROMA_DIR}")
    else:
        print(f"ℹ️  {CHROMA_DIR} does not exist")

def clear_mongo_docs():
    """Optional: Delete all documents from MongoDB (ask user first)."""
    response = input("\n❓ Also delete all documents from MongoDB? (y/N): ")
    if response.lower() == "y":
        try:
            from app.models.document import LegalDocument
            import asyncio
            
            async def delete_docs():
                count = await LegalDocument.find_all().delete()
                print(f"✅ Deleted {count} documents from MongoDB")
            
            asyncio.run(delete_docs())
        except Exception as e:
            print(f"⚠️  Could not delete from MongoDB: {e}")

if __name__ == "__main__":
    print("🔄 LEXI-CHAIN Embeddings Cleanup\n")
    print("This will delete:")
    print("  • ChromaDB vector store data")
    print("  • Optionally: All documents from MongoDB\n")
    
    response = input("Continue? (y/N): ")
    if response.lower() == "y":
        clear_chroma()
        clear_mongo_docs()
        print("\n✅ Cleanup complete!")
        print("📝 Next steps:")
        print("  1. Make sure Ollama is running: ollama serve")
        print("  2. Restart the backend: python run.py")
        print("  3. Upload documents again - they'll use fresh embeddings")
    else:
        print("Cancelled.")

#!/usr/bin/env python
"""Diagnostic script to check backend services and connections."""

import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

async def check_mongodb():
    """Check MongoDB connection."""
    print("🔍 Checking MongoDB...")
    try:
        from motor.motor_asyncio import AsyncClient
        from app.core.config import settings
        
        client = AsyncClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
        await client.admin.command('ping')
        client.close()
        print("✅ MongoDB: Connected successfully")
        return True
    except Exception as e:
        print(f"❌ MongoDB: Failed - {str(e)}")
        return False

async def check_ollama():
    """Check Ollama connection."""
    print("🔍 Checking Ollama...")
    try:
        import httpx
        from app.core.config import settings
        
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{settings.ollama_base_url_safe}/api/tags")
            response.raise_for_status()
            print(f"✅ Ollama: Connected successfully at {settings.ollama_base_url_safe}")
            return True
    except Exception as e:
        print(f"❌ Ollama: Failed - {str(e)}")
        return False

async def check_chroma():
    """Check ChromaDB."""
    print("🔍 Checking ChromaDB...")
    try:
        from app.core.config import settings
        import chromadb
        
        client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        collections = client.list_collections()
        print(f"✅ ChromaDB: Connected successfully ({len(collections)} collections)")
        return True
    except Exception as e:
        print(f"❌ ChromaDB: Failed - {str(e)}")
        return False

async def check_gemini():
    """Check Gemini API key."""
    print("🔍 Checking Gemini API...")
    try:
        from app.core.config import settings
        
        if not settings.GEMINI_API_KEY:
            print("⚠️  Gemini: API key not set (will fallback to Ollama)")
            return False
        print("✅ Gemini: API key configured")
        return True
    except Exception as e:
        print(f"❌ Gemini: Failed - {str(e)}")
        return False

async def main():
    print("\n" + "="*60)
    print("LexiChain Backend Diagnostic Report")
    print("="*60 + "\n")
    
    results = {
        "MongoDB": await check_mongodb(),
        "Ollama": await check_ollama(),
        "ChromaDB": await check_chroma(),
        "Gemini": await check_gemini(),
    }
    
    print("\n" + "="*60)
    print("Summary:")
    print("="*60)
    for service, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {service}: {'Ready' if status else 'Not Ready'}")
    
    print("\n💡 Next steps:")
    if not results["MongoDB"]:
        print("  1. Start MongoDB: mongod or use Docker")
        print("  2. Ensure it's running on localhost:27017")
    
    if results.get("Ollama", False):
        print("  - Ollama is running (good for local fallback)")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    asyncio.run(main())

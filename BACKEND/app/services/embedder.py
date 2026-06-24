"""Embedding generation using Ollama mxbai-embed-large (1024-dim) with sentence-transformers fallback."""

import asyncio
import json
import os
from typing import List

import httpx

from app.core.config import settings

# Persist _store_dim to disk so it survives server restarts
_STORE_DIM_PATH = os.path.join(settings.CHROMA_PERSIST_DIR, "_store_dim.json")

# ── Dimensions lookup ────────────────────────────────────────────────
_DIMS = {
    "mxbai-embed-large": 1024,
    "nomic-embed-text": 768,
    "snowflake-arctic-embed": 1024,
    "all-MiniLM-L6-v2": 384,
}

EMBEDDING_DIM: int = _DIMS.get(settings.OLLAMA_EMBED_MODEL, 1024) if settings.EMBEDDING_BACKEND == "ollama" else 384

# Track the *actual* dimension of the last successful embedding call.
# This lets vectorstore detect fallback-vs-primary mismatches at runtime.
_actual_dim: int = EMBEDDING_DIM

# Track the dimension used when documents were stored (persisted to disk)
def _load_store_dim() -> int | None:
    """Load persisted store dimension from disk."""
    try:
        if os.path.exists(_STORE_DIM_PATH):
            with open(_STORE_DIM_PATH, "r") as f:
                data = json.load(f)
                return data.get("dim")
    except Exception:
        pass
    return None

def _save_store_dim(dim: int) -> None:
    """Persist store dimension to disk."""
    try:
        os.makedirs(os.path.dirname(_STORE_DIM_PATH), exist_ok=True)
        with open(_STORE_DIM_PATH, "w") as f:
            json.dump({"dim": dim}, f)
    except Exception as e:
        print(f"⚠️  Could not persist store_dim: {e}")

_store_dim: int | None = _load_store_dim()

# Lazy-loaded sentence-transformers fallback
_st_model = None

# Shared httpx client for Ollama (avoids per-request connection overhead)
_ollama_client: httpx.AsyncClient | None = None


def _get_ollama_client() -> httpx.AsyncClient:
    """Return a reusable async httpx client for Ollama."""
    global _ollama_client
    if _ollama_client is None or _ollama_client.is_closed:
        _ollama_client = httpx.AsyncClient(timeout=120.0)
    return _ollama_client


def get_actual_dim() -> int:
    """Return the dimension of the most recently generated embeddings."""
    return _actual_dim


def _get_st_model():
    global _st_model
    if _st_model is None:
        from sentence_transformers import SentenceTransformer
        _st_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _st_model


# ── Ollama helpers ───────────────────────────────────────────────────

async def _ollama_embed_batch(texts: List[str]) -> List[List[float]]:
    """Embed texts using Ollama /api/embed endpoint.

    Sends texts in sub-batches. If a batch call fails, falls back to
    sending texts one-by-one so a single bad input doesn't break the
    whole batch.
    """
    embeddings: List[List[float]] = []
    batch_size = 16  # conservative batch size for reliability
    client = _get_ollama_client()

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        # Filter out empty/whitespace-only strings (Ollama may reject them)
        cleaned = [t if t.strip() else "empty" for t in batch]
        try:
            resp = await client.post(
                f"{settings.ollama_base_url_safe}/api/embed",
                json={"model": settings.OLLAMA_EMBED_MODEL, "input": cleaned, "truncate": True},
            )
            resp.raise_for_status()
            data = resp.json()
            embeddings.extend(data["embeddings"])
        except Exception:
            # Fallback: embed one-by-one if batch fails
            for text in cleaned:
                resp = await client.post(
                    f"{settings.ollama_base_url_safe}/api/embed",
                    json={"model": settings.OLLAMA_EMBED_MODEL, "input": text, "truncate": True},
                )
                resp.raise_for_status()
                data = resp.json()
                embeddings.append(data["embeddings"][0])

    return embeddings


async def _ollama_embed_single(text: str) -> List[float]:
    """Embed a single query string via Ollama."""
    client = _get_ollama_client()
    resp = await client.post(
        f"{settings.ollama_base_url_safe}/api/embed",
        json={"model": settings.OLLAMA_EMBED_MODEL, "input": text if text.strip() else "empty", "truncate": True},
    )
    resp.raise_for_status()
    data = resp.json()
    return data["embeddings"][0]


# ── Sentence-Transformers helpers (fallback) ─────────────────────────

def _st_embed_texts(texts: List[str]) -> List[List[float]]:
    model = _get_st_model()
    embs = model.encode(texts, batch_size=64, show_progress_bar=True)
    return embs.tolist()


def _st_embed_query(query: str) -> List[float]:
    model = _get_st_model()
    return model.encode(query).tolist()


# ── Public API (async) ───────────────────────────────────────────────

async def embed_texts(texts: List[str], **kwargs) -> List[List[float]]:
    """
    Generate embeddings for a list of texts.

    Uses Ollama mxbai-embed-large (1024-dim) by default.
    Falls back to sentence-transformers all-MiniLM-L6-v2 (384-dim) if Ollama is unavailable.
    
    Returns 384-dim embeddings if dimension mismatch detected to avoid corrupting vectorstore.
    """
    global _actual_dim, _store_dim
    if settings.EMBEDDING_BACKEND == "ollama":
        try:
            result = await _ollama_embed_batch(texts)
            _actual_dim = len(result[0]) if result else EMBEDDING_DIM
            
            # Check for dimension mismatch with stored documents
            if _store_dim is not None and _actual_dim != _store_dim:
                print(f"⚠️  Dimension mismatch: Ollama returned {_actual_dim}-dim but store has {_store_dim}-dim")
                print(f"⚠️  Please clear ChromaDB (delete ./chroma_data) and restart")
                raise RuntimeError(f"Embedding dimension mismatch: {_actual_dim} vs {_store_dim}")
            
            if _store_dim is None:
                _store_dim = _actual_dim
                _save_store_dim(_actual_dim)
            return result
        except Exception as e:
            print(f"⚠️  Ollama embedding failed ({e}), falling back to sentence-transformers...")
            # Use fallback - it will use consistent 384-dim
            result = await asyncio.to_thread(_st_embed_texts, texts)
            _actual_dim = 384
            
            # If store was 1024-dim, don't corrupt it with 384-dim
            if _store_dim is not None and _store_dim != 384:
                print(f"⚠️  CRITICAL: Cannot use 384-dim fallback with {_store_dim}-dim stored embeddings")
                print(f"⚠️  Please clear ChromaDB (delete ./chroma_data) or fix Ollama")
                raise RuntimeError(
                    f"Embedding dimension mismatch: fallback={_actual_dim}, stored={_store_dim}. "
                    f"Delete ./chroma_data and restart to reinitialize."
                )
            
            if _store_dim is None:
                _store_dim = 384
                _save_store_dim(384)
            return result
    else:
        result = await asyncio.to_thread(_st_embed_texts, texts)
        _actual_dim = 384
        if _store_dim is None:
            _store_dim = 384
            _save_store_dim(384)
        return result


async def embed_query(query: str) -> List[float]:
    """Generate embedding for a single query string.

    Raises RuntimeError if the resulting dimension doesn't match
    the dimension used when documents were stored, preventing
    silent garbage results from dimension mismatches.
    """
    global _actual_dim
    if settings.EMBEDDING_BACKEND == "ollama":
        try:
            result = await _ollama_embed_single(query)
            _actual_dim = len(result)
            # Guard: check dimension matches what was used at storage time
            if _store_dim is not None and _actual_dim != _store_dim:
                print(f"⚠️  Query dim {_actual_dim} != store dim {_store_dim}. Retrying with Ollama...")
                # One more attempt before giving up
                result = await _ollama_embed_single(query)
                _actual_dim = len(result)
                if _actual_dim != _store_dim:
                    raise RuntimeError(
                        f"Embedding dimension mismatch: query={_actual_dim}, stored={_store_dim}. "
                        f"Ensure Ollama is running with the correct model."
                    )
            return result
        except RuntimeError:
            raise  # Re-raise dimension mismatch
        except Exception as e:
            print(f"⚠️  Ollama query embedding failed ({e}), falling back to sentence-transformers...")
            result = await asyncio.to_thread(_st_embed_query, query)
            _actual_dim = 384
            # Guard: if stored with 1024-dim Ollama, don't use 384-dim fallback
            if _store_dim is not None and _store_dim != 384:
                raise RuntimeError(
                    f"Embedding dimension mismatch: fallback produces 384-dim but documents "
                    f"were stored with {_store_dim}-dim. Ensure Ollama is running."
                )
            return result
    else:
        result = await asyncio.to_thread(_st_embed_query, query)
        _actual_dim = 384
        return result
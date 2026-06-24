"""Multi-document comparison API routes."""

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import List

from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.document import LegalDocument
from app.models.user import User
from app.schemas.schemas import (
    ComparisonRequest,
    ComparisonResponse,
    ComparisonResult,
    ContextWindowStatus,
    TokenMetrics,
    RetrievalQuality,
)
from app.services.rag import compare_documents

router = APIRouter(prefix="/api/comparison", tags=["Comparison"])


# ── Schema for single-aspect comparison ──────────────────────────────────
class SingleAspectRequest(BaseModel):
    doc_ids: List[str] = Field(min_length=2, max_length=3)
    aspect: str


@router.post("/compare-one", response_model=ComparisonResult)
@limiter.limit("15/minute")
async def compare_one_aspect(
    request: Request,
    req: SingleAspectRequest,
    user: User = Depends(get_current_user),
):
    """
    Compare 2–3 documents on a SINGLE legal aspect.
    Frontend calls this per-aspect to stream results progressively.
    """
    doc_name_map = {}
    docs = await asyncio.gather(*(LegalDocument.get(doc_id) for doc_id in req.doc_ids))
    for doc_id, doc in zip(req.doc_ids, docs):
        if not doc or doc.user_id != str(user.id):
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "ready":
            raise HTTPException(
                status_code=400,
                detail=f"Document '{doc.original_name}' is still processing.",
            )
        doc_name_map[doc_id] = doc.original_name

    raw = await compare_documents(
        user_id=str(user.id),
        doc_ids=req.doc_ids,
        aspect=req.aspect,
        doc_name_map=doc_name_map,
    )

    return ComparisonResult(
        aspect=raw["aspect"],
        doc_results=raw["doc_results"],
        summary=raw.get("summary"),
    )


@router.post("/compare", response_model=ComparisonResponse)
@limiter.limit("10/minute")
async def compare_docs(request: Request, req: ComparisonRequest, user: User = Depends(get_current_user)):
    """
    Compare 2–3 documents across selected legal aspects.
    Returns side-by-side findings with LLM-generated diff summaries.
    """
    # Validate documents (parallel fetch)
    doc_name_map = {}
    docs = await asyncio.gather(*(LegalDocument.get(doc_id) for doc_id in req.doc_ids))
    for doc_id, doc in zip(req.doc_ids, docs):
        if not doc or doc.user_id != str(user.id):
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "ready":
            raise HTTPException(
                status_code=400,
                detail=f"Document '{doc.original_name}' is still processing.",
            )
        doc_name_map[doc_id] = doc.original_name

    # Compare aspects concurrently — the global _llm_semaphore in rag.py
    # ensures only 1 Gemini call runs at a time to preserve quota.
    async def compare_one(aspect):
        return await compare_documents(
            user_id=str(user.id),
            doc_ids=req.doc_ids,
            aspect=aspect,
            doc_name_map=doc_name_map,
        )

    raw_results = await asyncio.gather(*(compare_one(a) for a in req.aspects))

    results = [
        ComparisonResult(
            aspect=r["aspect"],
            doc_results=r["doc_results"],
            summary=r.get("summary"),
        )
        for r in raw_results
    ]

    # Extract window info from the first result (all should have similar status)
    context_window_status = None
    token_metrics = None
    retrieval_quality = None
    
    if raw_results and raw_results[0]:
        window_info = raw_results[0].get("window_info", {})
        if window_info:
            context_window_status = ContextWindowStatus(
                model=window_info.get("model", "gemini-2.5-flash-lite"),
                context_window=window_info.get("context_window", 1000000),
                safe_window=window_info.get("safe_window", 750000),
                used_tokens=window_info.get("used_tokens", 0),
                remaining_tokens=window_info.get("remaining_tokens", 0),
                expected_output=window_info.get("expected_output", 1024),
                available_for_output=window_info.get("available_for_output", 0),
                window_fill_percentage=window_info.get("window_fill_percentage", 0),
                status=window_info.get("status", "UNKNOWN"),
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        
        # Extract token breakdown
        token_breakdown = raw_results[0].get("token_breakdown", {})
        if token_breakdown:
            token_metrics = TokenMetrics(
                system_prompt=token_breakdown.get("system_prompt", 0),
                chat_history=0,  # Comparisons don't use chat history
                query=token_breakdown.get("aspect_query", 0),
                context_chunks=token_breakdown.get("context", 0),
                query_template=token_breakdown.get("prompt_overhead", 0),
                answer=token_breakdown.get("answer", 0),
                total=token_breakdown.get("total", 0),
            )

    return ComparisonResponse(
        results=results,
        context_window_status=context_window_status,
        token_metrics=token_metrics,
        retrieval_quality=retrieval_quality,
    )

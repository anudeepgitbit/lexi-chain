"""Analysis and Chat API routes — RAG Q&A and document summaries."""

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.document import LegalDocument
from app.models.session import ChatSession
from app.models.user import User
from app.models.verification import ResponseVerification
from app.schemas.schemas import (
    AnalysisSummaryResponse,
    ChatRequest,
    ChatResponse,
    Citation,
    TranslationDetail,
    ContextWindowStatus,
    TokenMetrics,
    RetrievalQuality,
)
from app.services.rag import rag_query
from app.services.translator import detect_language, translate_response_to_languages

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


@router.post("/chat", response_model=ChatResponse)
@limiter.limit("30/minute")
async def chat_with_documents(request: Request, req: ChatRequest, user: User = Depends(get_current_user)):
    """
    Ask a natural-language question about uploaded documents.
    Uses RAG pipeline: embed query → retrieve chunks → LLM generation.
    
    Supports:
    - Multi-language queries and responses
    - Human verification of responses
    - Language detection and translation
    """
    # Validate all doc_ids belong to user (parallel fetch)
    doc_name_map = {}
    docs = await asyncio.gather(*(LegalDocument.get(doc_id) for doc_id in req.doc_ids))
    for doc_id, doc in zip(req.doc_ids, docs):
        if not doc or doc.user_id != str(user.id):
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "ready":
            raise HTTPException(
                status_code=400,
                detail=f"Document '{doc.original_name}' is still processing. Please wait.",
            )
        doc_name_map[doc_id] = doc.original_name

    # Detect query language if not specified
    query_language = req.query_language or "en"
    if query_language == "en":  # Auto-detect if English specified
        detected = await detect_language(req.query)
        query_language = detected.get("language", "en")
    
    # Handle backward compatibility: if old response_languages parameter is used
    response_language = req.response_language or "en"
    additional_languages = req.additional_languages or []
    
    if req.response_languages and len(req.response_languages) > 0:
        # Old format: response_languages = ["hi", "te", "ta"]
        # Convert to: response_language = "hi", additional_languages = ["te", "ta"]
        response_language = req.response_languages[0]
        additional_languages = req.response_languages[1:] if len(req.response_languages) > 1 else []
    
    # Update request with parsed values for later use
    req.response_language = response_language
    req.additional_languages = additional_languages

    # Get or create chat session
    session = None
    chat_history = []
    if req.session_id:
        session = await ChatSession.get(req.session_id)
        if session and session.user_id == str(user.id):
            chat_history = session.messages
        else:
            session = None

    if not session:
        session = ChatSession(
            user_id=str(user.id),
            doc_ids=req.doc_ids,
            title=req.query[:80],
        )
        await session.insert()

    # Add user message to history
    session.messages.append({
        "role": "user",
        "content": req.query,
        "language": query_language,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    # Run RAG pipeline
    result = await rag_query(
        user_id=str(user.id),
        query=req.query,
        doc_ids=req.doc_ids,
        doc_name_map=doc_name_map,
        chat_history=chat_history,
        search_method=req.search_method,
        keyword_weight=req.keyword_weight,
        lambda_param=req.lambda_param,
    )

    answer_text = result["answer"]
    
    # Handle language translation based on requested language
    translations = None
    translated_answer = answer_text  # Default to English response
    
    print(f"[CHAT] Answer generated. Length: {len(answer_text)} chars. Response language: {response_language}")
    
    # Step 1: Translate to primary response language (if not English)
    if response_language and response_language != "en":
        try:
            primary_translation = await translate_response_to_languages(
                response_text=answer_text,
                target_languages=[response_language],
                source_language="en"
            )
            
            if response_language in primary_translation.get("translations", {}):
                translated_answer = primary_translation["translations"][response_language].get("text", answer_text)
                print(f"[CHAT] ✓ Response translated to {response_language}. Translated length: {len(translated_answer)} chars")
            else:
                print(f"[CHAT] ⚠️ Translation to {response_language} failed, using English ({len(answer_text)} chars)")
                translated_answer = answer_text
        except Exception as e:
            print(f"[CHAT] ⚠️ Primary language translation error: {e}")
            translated_answer = answer_text
    
    # Step 2: Create additional translations if requested
    if req.additional_languages and len(req.additional_languages) > 0:
        try:
            # Additional languages should be translated from English, not from primary language
            additional_translation = await translate_response_to_languages(
                response_text=answer_text,
                target_languages=req.additional_languages,
                source_language="en"
            )
            
            translations = {
                lang: TranslationDetail(
                    language=trans.get("language", "Unknown"),
                    language_code=lang,
                    text=trans.get("text", answer_text),
                    error=trans.get("error")
                )
                for lang, trans in additional_translation.get("translations", {}).items()
            }
            print(f"[CHAT] ✓ Additional translations created for: {', '.join(req.additional_languages)}")
        except Exception as e:
            print(f"[CHAT] ⚠️ Additional languages translation error: {e}")
            # Don't fail the chat if additional translation fails

    # Create verification record if requested
    verification_id = None
    verification_status = None
    if req.require_human_verification:
        verification = ResponseVerification(
            user_id=str(user.id),
            chat_session_id=str(session.id),
            llm_response=answer_text,
            llm_response_tokens=len(answer_text.split()),
            query=req.query,
            doc_ids=req.doc_ids,
            citations=[
                {
                    "doc_name": c["doc_name"],
                    "page_number": c.get("page_number"),
                    "clause_text": c["clause_text"],
                    "clause_type": c.get("clause_type"),
                }
                for c in result["citations"]
            ],
            search_method=req.search_method,
        )
        await verification.insert()
        verification_id = str(verification.id)
        verification_status = "pending"

    # Add assistant message to history
    session.messages.append({
        "role": "assistant",
        "content": translated_answer,  # Store translated response in history
        "language": response_language,  # Track language used
        "original_language": "en",  # Track source language
        "citations": result["citations"],
        "verification_id": verification_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    session.updated_at = datetime.now(timezone.utc)
    await session.save()

    # Build response citations
    citations = [
        Citation(
            doc_name=c["doc_name"],
            page_number=c.get("page_number"),
            clause_text=c["clause_text"],
            clause_type=c.get("clause_type"),
        )
        for c in result["citations"]
    ]

    # Extract token metrics from result
    token_breakdown = result.get("token_breakdown", {})
    token_metrics = TokenMetrics(
        system_prompt=token_breakdown.get("system_prompt", 0),
        chat_history=token_breakdown.get("chat_history", 0),
        query=token_breakdown.get("query", 0),
        context_chunks=token_breakdown.get("chunks", 0),
        query_template=token_breakdown.get("query_template", 0),
        answer=token_breakdown.get("answer", 0) if "answer" in token_breakdown else 0,
        total=token_breakdown.get("total", 0),
    )

    # Extract retrieval quality metrics
    retrieval_info = result.get("retrieval_quality", {})
    retrieval_quality = RetrievalQuality(
        chunks_retrieved=retrieval_info.get("chunks_retrieved", 0),
        chunks_used_for_generation=retrieval_info.get("chunks_used_for_generation", 0),
        retrieval_method=retrieval_info.get("retrieval_method", "unknown"),
        query_complexity=retrieval_info.get("query_complexity"),
    )

    # Extract context window status
    window_info = result.get("window_info", {})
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

    return ChatResponse(
        answer=translated_answer,  # Return answer in the user's selected language
        citations=citations,
        session_id=str(session.id),
        translations=translations,
        detected_language=response_language,  # Show the language of the primary answer
        verification_id=verification_id,
        requires_verification=req.require_human_verification,
        verification_status=verification_status,
        context_window_status=context_window_status,
        token_metrics=token_metrics,
        retrieval_quality=retrieval_quality,
        chat_history_summarized=result.get("chat_history_summarized", False),
        context_summary=result.get("context_summary"),
    )


@router.get("/{doc_id}/summary", response_model=AnalysisSummaryResponse)
@limiter.limit("30/minute")
async def get_analysis_summary(request: Request, doc_id: str, user: User = Depends(get_current_user)):
    """Get clause extraction and risk analysis summary for a document."""
    doc = await LegalDocument.get(doc_id)
    if not doc or doc.user_id != str(user.id):
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.status != "ready":
        raise HTTPException(status_code=400, detail="Document is still processing")

    return AnalysisSummaryResponse(
        doc_id=str(doc.id),
        doc_name=doc.original_name,
        page_count=doc.page_count,
        clauses=doc.clauses,
        risk_score=doc.risk_score or 0,
        risk_level=doc.risk_level or "Unknown",
        risk_flags=doc.risk_flags,
    )


@router.get("/sessions", response_model=list)
async def list_chat_sessions(user: User = Depends(get_current_user)):
    """List all chat sessions for the current user."""
    sessions = await ChatSession.find(
        ChatSession.user_id == str(user.id)
    ).sort("-updated_at").to_list()

    return [
        {
            "id": str(s.id),
            "title": s.title,
            "doc_ids": s.doc_ids,
            "message_count": len(s.messages),
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in sessions
    ]


@router.get("/sessions/{session_id}")
async def get_chat_session(session_id: str, user: User = Depends(get_current_user)):
    """Get full chat history for a session."""
    session = await ChatSession.get(session_id)
    if not session or session.user_id != str(user.id):
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "id": str(session.id),
        "title": session.title,
        "doc_ids": session.doc_ids,
        "messages": session.messages,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
    }


@router.get("/context-window/status")
async def get_context_window_status(user: User = Depends(get_current_user)):
    """
    Get current context window status and token usage metrics.
    
    Returns real-time information about:
    - Current model and its context window limit
    - Safe window threshold (75%)
    - System resource utilization
    - Remaining capacity for responses
    - Status indicators (HEALTHY, WARNING, CRITICAL)
    
    This endpoint helps monitor system health and plan large operations.
    """
    from app.services.rag import get_context_window_info, LLM_MODELS, estimate_system_prompt_tokens
    
    # Get status for primary model
    primary_model = LLM_MODELS[0]
    
    # Estimate baseline tokens for a typical request
    baseline_tokens = estimate_system_prompt_tokens() + 500  # Average query + overhead
    
    # Get window info
    window_info = get_context_window_info(
        model_name=primary_model,
        current_tokens=baseline_tokens,
        expected_output_tokens=1024,
    )
    
    # Convert to ContextWindowStatus response
    status = ContextWindowStatus(
        model=window_info["model"],
        context_window=window_info["context_window"],
        safe_window=window_info["safe_window"],
        used_tokens=window_info["used_tokens"],
        remaining_tokens=window_info["remaining_tokens"],
        expected_output=window_info["expected_output"],
        available_for_output=window_info["available_for_output"],
        window_fill_percentage=window_info["window_fill_percentage"],
        status=window_info["status"],
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    
    return {
        "status": status,
        "available_models": [
            {
                "name": model,
                "type": "gemini" if "gemini" in model else "ollama",
                "priority": i,
            }
            for i, model in enumerate(LLM_MODELS)
        ],
        "system_health": {
            "primary_model": primary_model,
            "status": status.status,
            "recommendation": (
                "All systems nominal. Ready for complex operations." if status.status == "HEALTHY"
                else "Moderate load. Consider scheduling large operations." if status.status == "WARNING"
                else "High load. Recommend waiting before new operations."
            ),
        },
    }

"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import List, Optional, Dict

from pydantic import BaseModel, EmailStr, Field


# ──────────────── Auth Schemas ────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


# ──────────────── Document Schemas ────────────────

class DocumentResponse(BaseModel):
    id: str
    original_name: str
    file_size: int
    page_count: int
    upload_date: datetime
    status: str
    processing_step: Optional[str] = None
    processing_progress: int = 0
    extracted_text_preview: Optional[str] = None
    total_chunks: int = 0
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    clauses: List[dict] = []
    risk_flags: List[dict] = []


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int


# ──────────────── Chat / Analysis Schemas ────────────────

class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    doc_ids: List[str] = Field(min_length=1, max_length=3)
    session_id: Optional[str] = None
    search_method: str = Field(default="semantic", description="Search method: semantic, keyword, mmr, or hybrid")
    keyword_weight: float = Field(default=0.3, ge=0.0, le=1.0, description="Weight for keyword search in hybrid mode")
    lambda_param: float = Field(default=0.6, ge=0.0, le=1.0, description="MMR diversity parameter")
    
    # Language support
    query_language: str = Field(default="en", description="Language code of user query (en, hi, te, ta, etc.)")
    response_language: str = Field(default="en", description="Primary language for response (en, hi, te, ta, etc.)")
    additional_languages: List[str] = Field(default=[], description="Additional languages to translate response to (for multi-language support)")
    
    # Backward compatibility: if response_languages is provided, use first as primary
    response_languages: Optional[List[str]] = Field(default=None, description="[DEPRECATED] Use response_language and additional_languages instead")
    
    require_human_verification: bool = Field(default=False, description="Request human verification of response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the payment terms?",
                "doc_ids": ["doc1", "doc2"],
                "response_language": "hi",
                "additional_languages": ["te", "ta"],
                "require_human_verification": False
            }
        }


class Citation(BaseModel):
    doc_name: str
    page_number: Optional[int] = None
    clause_text: str
    clause_type: Optional[str] = None


class TranslationDetail(BaseModel):
    language: str
    language_code: str
    text: str
    error: Optional[str] = None


# ──────────────── Context Window Status Schema ────────────────

class ContextWindowStatus(BaseModel):
    """Dynamic context window tracking for every request/response."""
    model: str = Field(description="LLM model being used")
    context_window: int = Field(description="Total context window size in tokens")
    safe_window: int = Field(description="Safe window (75% of total)")
    used_tokens: int = Field(description="Tokens used in this request")
    remaining_tokens: int = Field(description="Tokens remaining in safe window")
    expected_output: int = Field(description="Expected output tokens")
    available_for_output: int = Field(description="Available tokens for output")
    window_fill_percentage: float = Field(description="Percentage of safe window filled")
    status: str = Field(description="Status level: HEALTHY (0-70%), WARNING (70-90%), CRITICAL (>90%)")
    timestamp: str = Field(description="ISO timestamp of status check")
    
    class Config:
        example = {
            "model": "gemini-2.5-flash-lite",
            "context_window": 1000000,
            "safe_window": 750000,
            "used_tokens": 125000,
            "remaining_tokens": 625000,
            "expected_output": 1024,
            "available_for_output": 623976,
            "window_fill_percentage": 16.7,
            "status": "HEALTHY",
            "timestamp": "2025-05-15T10:30:00Z"
        }


class TokenMetrics(BaseModel):
    """Detailed token breakdown for transparency."""
    system_prompt: int = Field(description="Tokens for system instructions")
    chat_history: int = Field(description="Tokens for conversation history")
    query: int = Field(description="Tokens for user query")
    context_chunks: int = Field(description="Tokens for retrieved document chunks")
    query_template: int = Field(description="Tokens for structural overhead")
    answer: int = Field(description="Tokens generated in answer")
    total: int = Field(description="Total tokens used")


class RetrievalQuality(BaseModel):
    """Metadata about retrieval quality and method."""
    chunks_retrieved: int = Field(description="Total chunks retrieved from vector store")
    chunks_used_for_generation: int = Field(description="Chunks actually used in LLM prompt")
    retrieval_method: str = Field(description="Method used: semantic, keyword, mmr, hybrid")
    query_complexity: Optional[str] = Field(description="Detected query complexity: simple, moderate, complex")


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation] = []
    session_id: str
    
    # Language translations
    translations: Optional[Dict[str, TranslationDetail]] = None
    detected_language: Optional[str] = None
    
    # Verification info
    verification_id: Optional[str] = None
    requires_verification: bool = False
    verification_status: Optional[str] = None
    
    # NEW: Context window and token tracking
    context_window_status: ContextWindowStatus = Field(description="Real-time context window status")
    token_metrics: TokenMetrics = Field(description="Detailed token usage breakdown")
    retrieval_quality: RetrievalQuality = Field(description="Retrieval quality metrics")
    chat_history_summarized: Optional[bool] = Field(default=False, description="Whether chat history was summarized due to window constraints")
    context_summary: Optional[str] = Field(default=None, description="Summary of previous conversation if history was condensed")


class VerificationRequest(BaseModel):
    verification_id: str
    action: str = Field(description="approve, reject, or modify")
    verified_response: Optional[str] = None
    satisfaction_rating: Optional[int] = Field(None, ge=1, le=5)
    verification_notes: Optional[str] = None


class VerificationResponse(BaseModel):
    verification_id: str
    status: str
    original_response: str
    verified_response: Optional[str] = None
    satisfaction_rating: Optional[int] = None
    updated_at: str


class LanguageInfo(BaseModel):
    language: str
    language_name: str
    language_code: str


class LanguagesResponse(BaseModel):
    supported_languages: List[LanguageInfo]
    indian_languages: List[LanguageInfo]


class AnalysisSummaryResponse(BaseModel):
    doc_id: str
    doc_name: str
    page_count: int
    clauses: List[dict]
    risk_score: float
    risk_level: str
    risk_flags: List[dict]


# ──────────────── Comparison Schemas ────────────────

class ComparisonRequest(BaseModel):
    doc_ids: List[str] = Field(min_length=2, max_length=3)
    aspects: List[str] = Field(
        default=["termination", "renewal", "confidentiality", "indemnity", "governing_law"]
    )


class ComparisonResult(BaseModel):
    aspect: str
    doc_results: List[dict]
    # Each: {doc_id, doc_name, finding, page, clause_text}
    summary: Optional[str] = None


class ComparisonResponse(BaseModel):
    results: List[ComparisonResult]
    # NEW: Context window and token tracking for comparison operations
    context_window_status: Optional[ContextWindowStatus] = None
    token_metrics: Optional[TokenMetrics] = None
    retrieval_quality: Optional[RetrievalQuality] = None


# ──────────────── Admin Schemas ────────────────

class AdminUserUpdate(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[str] = None


class PlatformStats(BaseModel):
    total_users: int
    total_documents: int
    documents_processing: int
    documents_ready: int
    documents_error: int
    avg_risk_score: Optional[float] = None
    total_clauses: int = 0
    high_risk_count: int = 0

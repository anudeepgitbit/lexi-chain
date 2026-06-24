"""Response verification model for human review."""

from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


class ResponseVerification(Document):
    """Track LLM responses that need human verification."""
    
    user_id: str = Field(index=True)
    chat_session_id: str = Field(index=True)
    llm_response: str
    llm_response_tokens: int = Field(default=0)
    query: str
    doc_ids: list[str] = []
    citations: list[dict] = []
    
    # Verification details
    verification_status: str = Field(default="pending")  # pending, approved, rejected, modified
    verified_response: Optional[str] = None
    verification_notes: Optional[str] = None
    verified_by_user: bool = Field(default=False)
    
    # Quality metrics
    confidence_score: Optional[float] = None  # 0-1, LLM confidence
    human_satisfaction: Optional[int] = None  # 1-5 rating
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    verified_at: Optional[datetime] = None
    search_method: str = Field(default="semantic")
    
    class Settings:
        name = "response_verifications"
        indexes = ["user_id", "chat_session_id", "created_at", "verification_status"]
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user123",
                "chat_session_id": "session123",
                "llm_response": "Payment is due within 30 days...",
                "query": "What are the payment terms?",
                "verification_status": "pending",
            }
        }

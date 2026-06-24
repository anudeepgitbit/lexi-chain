"""Verification API routes - Human verification of LLM responses."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.user import User
from app.models.verification import ResponseVerification
from app.schemas.schemas import VerificationRequest, VerificationResponse

router = APIRouter(prefix="/api/verification", tags=["Verification"])


@router.get("/pending/{user_id}")
async def get_pending_verifications(user_id: str, user: User = Depends(get_current_user)):
    """Get all pending verifications for user."""
    if str(user.id) != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    verifications = await ResponseVerification.find(
        ResponseVerification.user_id == user_id,
        ResponseVerification.verification_status == "pending"
    ).to_list()
    
    return {
        "count": len(verifications),
        "verifications": [
            {
                "id": str(v.id),
                "query": v.query,
                "llm_response": v.llm_response[:500],  # Preview
                "created_at": v.created_at.isoformat(),
                "search_method": v.search_method,
            }
            for v in verifications
        ]
    }


@router.get("/{verification_id}")
async def get_verification(verification_id: str, user: User = Depends(get_current_user)):
    """Get detailed verification info."""
    from bson import ObjectId
    
    try:
        verification = await ResponseVerification.get(ObjectId(verification_id))
    except Exception as e:
        raise HTTPException(status_code=404, detail="Verification not found")
    
    if verification.user_id != str(user.id):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    return {
        "id": str(verification.id),
        "query": verification.query,
        "llm_response": verification.llm_response,
        "citations": verification.citations,
        "status": verification.verification_status,
        "confidence_score": verification.confidence_score,
        "created_at": verification.created_at.isoformat(),
        "verified_response": verification.verified_response,
    }


@router.post("/{verification_id}/submit")
async def submit_verification(
    verification_id: str,
    req: VerificationRequest,
    user: User = Depends(get_current_user)
):
    """Submit human verification of LLM response."""
    from bson import ObjectId
    
    if req.verification_id != verification_id:
        raise HTTPException(status_code=400, detail="Verification ID mismatch")
    
    try:
        verification = await ResponseVerification.get(ObjectId(verification_id))
    except Exception as e:
        raise HTTPException(status_code=404, detail="Verification not found")
    
    if verification.user_id != str(user.id):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    if verification.verification_status != "pending":
        raise HTTPException(status_code=400, detail="Verification already processed")
    
    # Process verification action
    if req.action == "approve":
        verification.verification_status = "approved"
        verification.verified_response = verification.llm_response
    elif req.action == "reject":
        verification.verification_status = "rejected"
    elif req.action == "modify":
        if not req.verified_response:
            raise HTTPException(status_code=400, detail="Modified response required")
        verification.verification_status = "modified"
        verification.verified_response = req.verified_response
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    # Record verification
    verification.verified_by_user = True
    verification.verified_at = datetime.now(timezone.utc)
    verification.human_satisfaction = req.satisfaction_rating
    verification.verification_notes = req.verification_notes
    
    await verification.save()
    
    return VerificationResponse(
        verification_id=str(verification.id),
        status=verification.verification_status,
        original_response=verification.llm_response,
        verified_response=verification.verified_response,
        satisfaction_rating=verification.human_satisfaction,
        updated_at=verification.verified_at.isoformat()
    )


@router.get("/history/{user_id}")
async def get_verification_history(user_id: str, user: User = Depends(get_current_user)):
    """Get verification history for user."""
    if str(user.id) != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    verifications = await ResponseVerification.find(
        ResponseVerification.user_id == user_id
    ).to_list()
    
    status_counts = {
        "pending": 0,
        "approved": 0,
        "rejected": 0,
        "modified": 0
    }
    
    for v in verifications:
        status = v.verification_status
        if status in status_counts:
            status_counts[status] += 1
    
    return {
        "total": len(verifications),
        "status_counts": status_counts,
        "average_satisfaction": (
            sum(v.human_satisfaction for v in verifications if v.human_satisfaction) 
            / len([v for v in verifications if v.human_satisfaction])
            if any(v.human_satisfaction for v in verifications) else None
        ),
        "recent": [
            {
                "id": str(v.id),
                "query": v.query[:100],
                "status": v.verification_status,
                "satisfaction": v.human_satisfaction,
                "verified_at": v.verified_at.isoformat() if v.verified_at else None,
            }
            for v in sorted(verifications, key=lambda x: x.created_at, reverse=True)[:10]
        ]
    }

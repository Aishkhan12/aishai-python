"""POST /feedback - Store user feedback."""

from fastapi import APIRouter, HTTPException

from app.models import FeedbackRequest, FeedbackResponse
from app.services import FeedbackStore

router = APIRouter()
feedback_store = FeedbackStore()


@router.get("/feedback")
def list_feedback(limit: int = 100):
    """List recent feedback entries (for admin panel)."""
    return feedback_store.list_all(limit=limit)


@router.delete("/feedback/{feedback_id}")
def delete_feedback(feedback_id: str):
    """Delete one feedback entry by id (for admin panel)."""
    deleted = feedback_store.delete_by_id(feedback_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return {"ok": True, "message": "Feedback deleted"}


@router.post("/feedback", response_model=FeedbackResponse)
def feedback(request: FeedbackRequest) -> FeedbackResponse:
    """Store feedback (rating + optional comment) for a Q&A pair."""
    feedback_store.add(
        question=request.question,
        answer=request.answer,
        rating=request.rating,
        comment=request.comment,
    )
    return FeedbackResponse(ok=True, message="Feedback stored")

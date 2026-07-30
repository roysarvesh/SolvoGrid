from fastapi import APIRouter, Depends

from app.api.dependencies import get_feedback_repo
from app.db.repositories.feedback_repo import FeedbackRepository
from app.models.schemas import FeedbackRequest

router = APIRouter(tags=["feedback"])


@router.post("/feedback")
def submit_feedback(
    request: FeedbackRequest,
    feedback_repo: FeedbackRepository = Depends(get_feedback_repo),
) -> dict[str, str]:
    feedback_repo.add(request.session_id, request.query, request.rating, request.comment)
    return {"status": "recorded"}

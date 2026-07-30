from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import (
    get_knowledge_updater,
    get_pending_answer_repo,
)
from app.db.repositories.pending_answer_repo import PendingAnswerRepository
from app.domain.exceptions import InvalidPendingAnswerStateError, PendingAnswerNotFoundError
from app.models.schemas import KnowledgeDocumentOut, PendingAnswerOut, ReviewRequest
from app.services.knowledge_updater import KnowledgeUpdater

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/pending", response_model=list[PendingAnswerOut])
def list_pending(
    pending_repo: PendingAnswerRepository = Depends(get_pending_answer_repo),
) -> list[PendingAnswerOut]:
    return [
        PendingAnswerOut(
            id=p.id,
            query=p.query,
            answer_text=p.answer_text,
            source=p.source.value,
            confidence=p.confidence,
            status=p.status.value,
            created_at=p.created_at,
            reviewed_by=p.reviewed_by,
            reviewed_at=p.reviewed_at,
        )
        for p in pending_repo.list_pending()
    ]


@router.post("/pending/{pending_id}/approve", response_model=KnowledgeDocumentOut)
def approve(
    pending_id: int,
    body: ReviewRequest,
    updater: KnowledgeUpdater = Depends(get_knowledge_updater),
) -> KnowledgeDocumentOut:
    try:
        meta = updater.approve_pending_answer(pending_id, body.reviewed_by)
    except PendingAnswerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidPendingAnswerStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return KnowledgeDocumentOut(
        id=meta.id,
        title=meta.title,
        path=meta.path,
        chunk_count=meta.chunk_count,
        source_type=meta.source_type,
        last_updated=meta.last_updated,
    )


@router.post("/pending/{pending_id}/reject")
def reject(
    pending_id: int,
    body: ReviewRequest,
    updater: KnowledgeUpdater = Depends(get_knowledge_updater),
) -> dict[str, str]:
    try:
        updater.reject_pending_answer(pending_id, body.reviewed_by)
    except PendingAnswerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {"status": "rejected"}

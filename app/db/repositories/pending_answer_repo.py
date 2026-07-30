from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PendingAnswerORM
from app.domain.entities import AnswerSource, PendingAnswer, PendingAnswerStatus
from app.domain.exceptions import PendingAnswerNotFoundError


def _to_entity(row: PendingAnswerORM) -> PendingAnswer:
    return PendingAnswer(
        id=row.id,
        query=row.query,
        answer_text=row.answer_text,
        source=AnswerSource(row.source),
        confidence=row.confidence,
        status=PendingAnswerStatus(row.status),
        created_at=row.created_at,
        reviewed_by=row.reviewed_by,
        reviewed_at=row.reviewed_at,
    )


class PendingAnswerRepository:
    """Persistence for the admin-review queue described in the spec:
    fallback answers land here as 'pending' until an admin approves or rejects them."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(self, pending: PendingAnswer) -> PendingAnswer:
        row = PendingAnswerORM(
            query=pending.query,
            answer_text=pending.answer_text,
            source=pending.source.value,
            confidence=pending.confidence,
            status=pending.status.value,
            created_at=pending.created_at,
        )
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return _to_entity(row)

    def get(self, pending_id: int) -> PendingAnswer:
        row = self._db.get(PendingAnswerORM, pending_id)
        if row is None:
            raise PendingAnswerNotFoundError(f"pending_answer id={pending_id} not found")
        return _to_entity(row)

    def list_pending(self) -> list[PendingAnswer]:
        stmt = select(PendingAnswerORM).where(
            PendingAnswerORM.status == PendingAnswerStatus.PENDING.value
        )
        rows = self._db.execute(stmt).scalars().all()
        return [_to_entity(r) for r in rows]

    def update_status(
        self, pending_id: int, status: PendingAnswerStatus, reviewed_by: str
    ) -> PendingAnswer:
        row = self._db.get(PendingAnswerORM, pending_id)
        if row is None:
            raise PendingAnswerNotFoundError(f"pending_answer id={pending_id} not found")
        row.status = status.value
        row.reviewed_by = reviewed_by
        row.reviewed_at = datetime.utcnow()
        self._db.commit()
        self._db.refresh(row)
        return _to_entity(row)

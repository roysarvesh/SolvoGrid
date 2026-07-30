from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ConversationHistoryORM
from app.domain.entities import ChatMessage, MessageRole


class ConversationRepository:
    """Persistence for conversation turns, used by the memory service."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def add_message(self, message: ChatMessage) -> None:
        row = ConversationHistoryORM(
            session_id=message.session_id,
            role=message.role.value,
            content=message.content,
            timestamp=message.timestamp,
        )
        self._db.add(row)
        self._db.commit()

    def get_recent(self, session_id: str, limit: int) -> list[ChatMessage]:
        stmt = (
            select(ConversationHistoryORM)
            .where(ConversationHistoryORM.session_id == session_id)
            .order_by(ConversationHistoryORM.timestamp.desc())
            .limit(limit)
        )
        rows = self._db.execute(stmt).scalars().all()
        # reverse: we queried newest-first for the LIMIT, but callers want
        # chronological order for prompt construction.
        return [
            ChatMessage(
                session_id=r.session_id,
                role=MessageRole(r.role),
                content=r.content,
                timestamp=r.timestamp,
            )
            for r in reversed(rows)
        ]

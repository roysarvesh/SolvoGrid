from sqlalchemy.orm import Session

from app.db.models import FeedbackORM


class FeedbackRepository:
    """Stores user-supplied quality signals (thumbs up/down, ratings)."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, session_id: str, query: str, rating: int, comment: str | None) -> None:
        row = FeedbackORM(session_id=session_id, query=query, rating=rating, comment=comment)
        self._db.add(row)
        self._db.commit()

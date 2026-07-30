from sqlalchemy.orm import Session

from app.db.models import LogORM


class LogRepository:
    """Writes one row per agent pipeline run — the durable counterpart to the
    JSON stdout logs from app.core.logging. Stdout logs are for real-time
    tailing/aggregation; this table is for querying pipeline history
    (e.g. 'show me every low-confidence answer this week')."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def add(
        self,
        *,
        session_id: str,
        question: str,
        retrieved_documents: dict,
        similarity_score: float | None,
        latency_ms: float,
        model_used: str,
        confidence: float | None,
        source: str,
        error: str | None = None,
    ) -> None:
        row = LogORM(
            session_id=session_id,
            question=question,
            retrieved_documents=retrieved_documents,
            similarity_score=similarity_score,
            latency_ms=latency_ms,
            model_used=model_used,
            confidence=confidence,
            source=source,
            error=error,
        )
        self._db.add(row)
        self._db.commit()

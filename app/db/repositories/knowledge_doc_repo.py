from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import KnowledgeDocumentORM
from app.domain.entities import KnowledgeDocumentMeta


def _to_entity(row: KnowledgeDocumentORM) -> KnowledgeDocumentMeta:
    return KnowledgeDocumentMeta(
        id=row.id,
        title=row.title,
        path=row.path,
        chunk_count=row.chunk_count,
        source_type=row.source_type,
        last_updated=row.last_updated,
    )


class KnowledgeDocumentRepository:
    """Tracks which files have been ingested into the vector store, so we can
    show an admin what the KB currently contains and avoid duplicate ingestion."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def upsert(self, meta: KnowledgeDocumentMeta) -> KnowledgeDocumentMeta:
        existing = self._db.execute(
            select(KnowledgeDocumentORM).where(KnowledgeDocumentORM.path == meta.path)
        ).scalar_one_or_none()

        if existing is not None:
            existing.title = meta.title
            existing.chunk_count = meta.chunk_count
            existing.source_type = meta.source_type
            existing.last_updated = meta.last_updated
            self._db.commit()
            self._db.refresh(existing)
            return _to_entity(existing)

        row = KnowledgeDocumentORM(
            title=meta.title,
            path=meta.path,
            chunk_count=meta.chunk_count,
            source_type=meta.source_type,
            last_updated=meta.last_updated,
        )
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return _to_entity(row)

    def list_all(self) -> list[KnowledgeDocumentMeta]:
        rows = self._db.execute(select(KnowledgeDocumentORM)).scalars().all()
        return [_to_entity(r) for r in rows]

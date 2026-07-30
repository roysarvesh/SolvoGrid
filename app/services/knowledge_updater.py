import re
import uuid
from datetime import datetime
from pathlib import Path

from app.core.logging import get_logger
from app.db.repositories.knowledge_doc_repo import KnowledgeDocumentRepository
from app.db.repositories.pending_answer_repo import PendingAnswerRepository
from app.domain.entities import ChunkMetadata, KnowledgeDocumentMeta, PendingAnswerStatus
from app.domain.interfaces.embedder import Embedder
from app.domain.interfaces.vector_store import VectorStore
from app.infrastructure.loaders.loader_factory import LoaderFactory
from app.utils.chunking import chunk_text

logger = get_logger(__name__)


class KnowledgeUpdater:
    """
    Owns the two ways content enters the knowledge base:

      1. `ingest_document` — a human directly uploads/places a file. Trusted
         immediately (the human is the review step).
      2. `approve_pending_answer` — an admin approves a fallback-generated
         answer sitting in the pending queue. This is the "never update the
         KB automatically without approval" requirement: nothing generated
         by the fallback LLM reaches the vector store until this method is
         explicitly called by an admin action.
    """

    def __init__(
        self,
        embedder: Embedder,
        vector_store: VectorStore,
        loader_factory: LoaderFactory,
        knowledge_doc_repo: KnowledgeDocumentRepository,
        pending_repo: PendingAnswerRepository,
        knowledge_base_dir: Path,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._loader_factory = loader_factory
        self._knowledge_doc_repo = knowledge_doc_repo
        self._pending_repo = pending_repo
        self._knowledge_base_dir = knowledge_base_dir

    def ingest_document(self, path: Path) -> KnowledgeDocumentMeta:
        loader = self._loader_factory.get_loader(path)
        title, raw_text = loader.load(path)

        document_id = self._document_id_for_path(path)
        metadata = ChunkMetadata(
            document_id=document_id,
            title=title,
            last_updated=datetime.utcnow().isoformat(),
        )
        chunks = chunk_text(raw_text, metadata)

        # Re-ingestion safety: remove any previous chunks for this document
        # first, so edits to a file don't leave stale chunks behind.
        self._vector_store.delete_by_document(document_id)

        embeddings = self._embedder.embed_batch([c.content for c in chunks])
        self._vector_store.upsert(chunks, embeddings)

        meta = KnowledgeDocumentMeta(
            id=None,
            title=title,
            path=str(path),
            chunk_count=len(chunks),
            source_type=path.suffix.lstrip(".").lower(),
            last_updated=datetime.utcnow(),
        )
        saved = self._knowledge_doc_repo.upsert(meta)
        logger.info(
            "document_ingested",
            extra={"path": str(path), "chunk_count": len(chunks), "document_id": document_id},
        )
        return saved

    def approve_pending_answer(self, pending_id: int, reviewed_by: str) -> KnowledgeDocumentMeta:
        pending = self._pending_repo.get(pending_id)

        # Write the approved Q&A as a traceable Markdown "case" file, so the
        # knowledge base stays inspectable/versionable in git, not just a
        # black-box vector index.
        cases_dir = self._knowledge_base_dir / "resolved-cases"
        cases_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", pending.query.lower()).strip("-")[:60] or "case"
        case_path = cases_dir / f"{slug}-{uuid.uuid4().hex[:8]}.md"
        case_path.write_text(
            f"# {pending.query}\n\n{pending.answer_text}\n\n"
            f"_Approved by {reviewed_by} on {datetime.utcnow().isoformat()}_\n",
            encoding="utf-8",
        )

        self._pending_repo.update_status(pending_id, PendingAnswerStatus.APPROVED, reviewed_by)

        meta = self.ingest_document(case_path)
        logger.info("pending_answer_approved", extra={"pending_id": pending_id, "case_path": str(case_path)})
        return meta

    def reject_pending_answer(self, pending_id: int, reviewed_by: str) -> None:
        self._pending_repo.update_status(pending_id, PendingAnswerStatus.REJECTED, reviewed_by)
        logger.info("pending_answer_rejected", extra={"pending_id": pending_id})

    @staticmethod
    def _document_id_for_path(path: Path) -> str:
        return str(path.resolve())

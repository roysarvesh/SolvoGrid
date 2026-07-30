"""
One-off CLI to ingest every file in knowledge_base/ into the vector store.

Run once after `ollama pull qwen2.5:7b` and before starting the server, so
the knowledge base isn't empty on first query:

    python -m scripts.ingest_knowledge_base
"""

from pathlib import Path

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.database import SessionLocal, init_db
from app.db.repositories.knowledge_doc_repo import KnowledgeDocumentRepository
from app.db.repositories.pending_answer_repo import PendingAnswerRepository
from app.infrastructure.embeddings.bge_embedder import BgeEmbedder
from app.infrastructure.loaders.loader_factory import LoaderFactory
from app.infrastructure.vectorstore.chroma_store import ChromaVectorStore
from app.services.knowledge_updater import KnowledgeUpdater

_SUPPORTED_SUFFIXES = {".md", ".markdown", ".pdf", ".docx", ".html", ".htm"}


def main() -> None:
    configure_logging()
    logger = get_logger(__name__)
    settings = get_settings()
    init_db()

    embedder = BgeEmbedder(settings.embedding_model_name)
    vector_store = ChromaVectorStore(settings.chroma_persist_dir, settings.chroma_collection_name)
    loader_factory = LoaderFactory()

    db = SessionLocal()
    try:
        updater = KnowledgeUpdater(
            embedder=embedder,
            vector_store=vector_store,
            loader_factory=loader_factory,
            knowledge_doc_repo=KnowledgeDocumentRepository(db),
            pending_repo=PendingAnswerRepository(db),
            knowledge_base_dir=settings.knowledge_base_dir,
        )

        files = [
            p
            for p in settings.knowledge_base_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in _SUPPORTED_SUFFIXES
        ]
        logger.info("ingesting_knowledge_base", extra={"file_count": len(files)})

        for path in files:
            meta = updater.ingest_document(path)
            print(f"Ingested: {path} -> {meta.chunk_count} chunks")
    finally:
        db.close()


if __name__ == "__main__":
    main()

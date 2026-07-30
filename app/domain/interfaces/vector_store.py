from abc import ABC, abstractmethod

from app.domain.entities import DocumentChunk, RetrievedChunk


class VectorStore(ABC):
    """Contract for the vector database. ChromaDB is today's implementation
    (app/infrastructure/vectorstore/chroma_store.py); nothing in app/services
    should import chromadb directly."""

    @abstractmethod
    def upsert(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        """Insert or update chunks + their embeddings."""

    @abstractmethod
    def query(self, query_embedding: list[float], top_k: int) -> list[RetrievedChunk]:
        """Return the top_k most similar chunks to the query embedding."""

    @abstractmethod
    def delete_by_document(self, document_id: str) -> None:
        """Remove all chunks belonging to a document (used on re-ingestion)."""

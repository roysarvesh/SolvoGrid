from app.core.logging import get_logger
from app.domain.entities import RetrievedChunk
from app.domain.interfaces.embedder import Embedder
from app.domain.interfaces.vector_store import VectorStore

logger = get_logger(__name__)


class Retriever:
    """Embeds the query and pulls the top_k most similar chunks from the
    vector store. Deliberately thin — reranking is a separate service so each
    stage stays independently testable."""

    def __init__(self, embedder: Embedder, vector_store: VectorStore, top_k: int) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._top_k = top_k

    def retrieve(self, query: str) -> list[RetrievedChunk]:
        query_embedding = self._embedder.embed_text(query)
        chunks = self._vector_store.query(query_embedding, top_k=self._top_k)
        logger.info(
            "retrieval_complete",
            extra={"query": query, "chunks_returned": len(chunks), "top_k": self._top_k},
        )
        return chunks

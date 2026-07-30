from abc import ABC, abstractmethod

from app.domain.entities import RetrievedChunk


class Reranker(ABC):
    """Contract for reordering/pruning retrieved chunks before they're sent to
    the LLM. Default implementation is a lightweight lexical-overlap scorer;
    swappable for a cross-encoder model later without touching the retriever."""

    @abstractmethod
    def rerank(self, query: str, chunks: list[RetrievedChunk], top_n: int) -> list[RetrievedChunk]:
        """Return the top_n chunks, reordered by relevance to the query."""

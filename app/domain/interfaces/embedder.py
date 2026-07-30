from abc import ABC, abstractmethod


class Embedder(ABC):
    """Contract for any text-embedding backend. bge-small is today's implementation;
    swapping to a different model or provider means writing one new class."""

    @abstractmethod
    def embed_text(self, text: str) -> list[float]:
        """Embed a single string (typically a user query)."""

    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed many strings at once (typically document chunks at ingest time)."""

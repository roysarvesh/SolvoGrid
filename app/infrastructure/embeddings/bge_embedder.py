from sentence_transformers import SentenceTransformer

from app.core.logging import get_logger
from app.domain.interfaces.embedder import Embedder

logger = get_logger(__name__)


class BgeEmbedder(Embedder):
    """BAAI/bge-small-en-v1.5 via sentence-transformers, run locally (no API cost).
    The model is loaded once at construction and reused for every call, since
    loading it is the expensive part."""

    def __init__(self, model_name: str) -> None:
        logger.info("loading_embedding_model", extra={"model_name": model_name})
        self._model = SentenceTransformer(model_name)

    def embed_text(self, text: str) -> list[float]:
        return self._model.encode(text, normalize_embeddings=True).tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._model.encode(texts, normalize_embeddings=True, batch_size=32)
        return embeddings.tolist()

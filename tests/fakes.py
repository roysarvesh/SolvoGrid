"""
Fake implementations of the domain interfaces, used in tests so the suite
never needs a running Ollama server, a HuggingFace API token, or a real
sentence-transformers model download. Each fake implements the same
interface as its real counterpart, so tests exercise real orchestration
logic against predictable, fast, offline stand-ins.
"""

from app.domain.entities import DocumentChunk, RetrievedChunk
from app.domain.interfaces.embedder import Embedder
from app.domain.interfaces.llm_client import LLMClient
from app.domain.interfaces.vector_store import VectorStore


class FakeEmbedder(Embedder):
    def embed_text(self, text: str) -> list[float]:
        return [float(len(text) % 7)] * 8

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]


class FakeVectorStore(VectorStore):
    def __init__(self, canned_results: list[RetrievedChunk] | None = None) -> None:
        self._canned_results = canned_results or []
        self.upserted: list[DocumentChunk] = []
        self.deleted_document_ids: list[str] = []

    def upsert(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        self.upserted.extend(chunks)

    def query(self, query_embedding: list[float], top_k: int) -> list[RetrievedChunk]:
        return self._canned_results[:top_k]

    def delete_by_document(self, document_id: str) -> None:
        self.deleted_document_ids.append(document_id)


class FakeLLMClient(LLMClient):
    """Returns a fixed canned response, or echoes the prompt if none configured.

    Special-cases the intent-detector's system prompt (which asks for exactly
    "SUPPORT" or "OTHER") so a single fake instance can be reused as both the
    intent classifier and the answer generator within one test, without the
    two roles' canned responses colliding.
    """

    def __init__(self, canned_response: str | None = None, model: str = "fake-model") -> None:
        self._canned_response = canned_response
        self._model = model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        if system_prompt and "SUPPORT or OTHER" in system_prompt:
            return "SUPPORT"
        if self._canned_response is not None:
            return self._canned_response
        return f"echo: {prompt[:50]}"

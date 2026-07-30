import re

from app.domain.entities import RetrievedChunk
from app.domain.interfaces.reranker import Reranker

_WORD_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


class LexicalOverlapReranker(Reranker):
    """
    Lightweight reranker: combines the vector similarity score with a lexical
    (word-overlap) score between the query and each chunk, then re-sorts.

    Why not a cross-encoder model here: cross-encoders give better ranking
    quality but cost an extra model load + inference pass per query. This
    interface (app.domain.interfaces.reranker.Reranker) is the seam where a
    cross-encoder implementation can be dropped in later with zero changes
    to the retriever or orchestrator — starting lexical keeps the pipeline
    fast and dependency-light while that tradeoff is still being evaluated.
    """

    def __init__(self, lexical_weight: float = 0.3) -> None:
        self._lexical_weight = lexical_weight

    def rerank(self, query: str, chunks: list[RetrievedChunk], top_n: int) -> list[RetrievedChunk]:
        if not chunks:
            return []

        query_tokens = _tokenize(query)

        def combined_score(chunk: RetrievedChunk) -> float:
            chunk_tokens = _tokenize(chunk.content)
            if not query_tokens or not chunk_tokens:
                lexical_score = 0.0
            else:
                overlap = len(query_tokens & chunk_tokens)
                lexical_score = overlap / len(query_tokens)
            vector_weight = 1.0 - self._lexical_weight
            return vector_weight * chunk.similarity_score + self._lexical_weight * lexical_score

        ranked = sorted(chunks, key=combined_score, reverse=True)
        return ranked[:top_n]

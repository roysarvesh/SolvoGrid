from app.domain.entities import ChunkMetadata, RetrievedChunk
from app.services.reranker import LexicalOverlapReranker


def _chunk(chunk_id: str, content: str, similarity: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        content=content,
        metadata=ChunkMetadata(document_id="d1", title="t1"),
        similarity_score=similarity,
    )


def test_rerank_empty_returns_empty():
    reranker = LexicalOverlapReranker()
    assert reranker.rerank("query", [], top_n=3) == []


def test_rerank_respects_top_n():
    reranker = LexicalOverlapReranker()
    chunks = [_chunk(str(i), f"content {i}", 0.5) for i in range(10)]
    result = reranker.rerank("content", chunks, top_n=3)
    assert len(result) == 3


def test_rerank_boosts_lexical_overlap():
    reranker = LexicalOverlapReranker(lexical_weight=0.5)
    low_sim_high_overlap = _chunk("a", "password reset instructions here", 0.4)
    high_sim_no_overlap = _chunk("b", "unrelated billing invoice details", 0.5)

    result = reranker.rerank("password reset", [high_sim_no_overlap, low_sim_high_overlap], top_n=2)

    # the lexically-overlapping chunk should outrank the marginally higher
    # pure-vector-similarity chunk once lexical score is weighted in
    assert result[0].chunk_id == "a"

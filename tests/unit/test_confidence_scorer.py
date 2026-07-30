from app.domain.entities import ChunkMetadata, RetrievedChunk
from app.services.confidence_scorer import ConfidenceScorer


def _chunk(score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="c1",
        content="some content",
        metadata=ChunkMetadata(document_id="d1", title="t1"),
        similarity_score=score,
    )


def test_no_answer_phrase_forces_zero_confidence():
    scorer = ConfidenceScorer()
    score = scorer.score("I don't have enough information to answer that.", [_chunk(0.95)])
    assert score == 0.0


def test_no_chunks_means_zero_confidence():
    scorer = ConfidenceScorer()
    assert scorer.score("Here is an answer.", []) == 0.0


def test_confidence_is_average_similarity():
    scorer = ConfidenceScorer()
    score = scorer.score("Here is an answer.", [_chunk(0.8), _chunk(0.6)])
    assert score == 0.7

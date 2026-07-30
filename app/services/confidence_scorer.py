from app.domain.entities import RetrievedChunk

_NO_ANSWER_PHRASE = "i don't have enough information"


class ConfidenceScorer:
    """
    Heuristic confidence score in [0, 1], combining:
      1. Retrieval strength — the average similarity of the chunks actually
         used in the prompt (a low score here means the KB probably doesn't
         cover this topic well, regardless of what the LLM says).
      2. A self-abstention signal — if the LLM's answer contains the
         "I don't have enough information" phrase we instructed it to use,
         confidence is forced to 0 regardless of retrieval strength, since
         the model itself flagged it couldn't ground an answer.

    This is intentionally a heuristic, not a learned model — documented here
    as a known simplification. A future iteration could replace this with a
    small classifier trained on (query, chunks, answer, human_rating) tuples
    once enough feedback data exists in the `feedback` table.
    """

    def score(self, answer_text: str, chunks: list[RetrievedChunk]) -> float:
        if _NO_ANSWER_PHRASE in answer_text.lower():
            return 0.0

        if not chunks:
            return 0.0

        avg_similarity = sum(c.similarity_score for c in chunks) / len(chunks)
        return round(min(1.0, max(0.0, avg_similarity)), 4)

import time
from datetime import datetime

from app.core.logging import get_logger
from app.db.repositories.log_repo import LogRepository
from app.db.repositories.pending_answer_repo import PendingAnswerRepository
from app.domain.entities import (
    AnswerSource,
    GeneratedAnswer,
    MessageRole,
    PendingAnswer,
    PendingAnswerStatus,
)
from app.domain.exceptions import LLMGenerationError, OutOfScopeQueryError
from app.domain.interfaces.llm_client import LLMClient
from app.services.confidence_scorer import ConfidenceScorer
from app.services.intent_detector import IntentDetector
from app.services.memory import MemoryService
from app.services.prompt_builder import PromptBuilder
from app.services.reranker import LexicalOverlapReranker
from app.services.retriever import Retriever

logger = get_logger(__name__)


class AgentOrchestrator:
    """
    Wires the full pipeline described in the architecture doc:

        memory -> intent detection -> retrieval -> rerank -> prompt build
        -> Qwen2.5 (Ollama) -> confidence score
              |-- high confidence --> return
              |-- low confidence  --> HuggingFace fallback --> pending queue --> return (flagged unverified)

    This is the only class that knows the full pipeline order; every stage
    it calls is independently unit-testable in isolation.
    """

    def __init__(
        self,
        intent_detector: IntentDetector,
        retriever: Retriever,
        reranker: LexicalOverlapReranker,
        prompt_builder: PromptBuilder,
        primary_llm: LLMClient,
        fallback_llm: LLMClient,
        confidence_scorer: ConfidenceScorer,
        memory: MemoryService,
        pending_repo: PendingAnswerRepository,
        log_repo: LogRepository,
        confidence_threshold: float,
        rerank_top_n: int,
    ) -> None:
        self._intent_detector = intent_detector
        self._retriever = retriever
        self._reranker = reranker
        self._prompt_builder = prompt_builder
        self._primary_llm = primary_llm
        self._fallback_llm = fallback_llm
        self._confidence_scorer = confidence_scorer
        self._memory = memory
        self._pending_repo = pending_repo
        self._log_repo = log_repo
        self._confidence_threshold = confidence_threshold
        self._rerank_top_n = rerank_top_n

    async def handle_query(self, session_id: str, query: str) -> GeneratedAnswer:
        start = time.monotonic()
        self._memory.record_turn(session_id, MessageRole.USER, query)
        recent_turns = self._memory.get_recent_turns(session_id)

        try:
            in_scope = await self._intent_detector.is_support_query(query)
            if not in_scope:
                raise OutOfScopeQueryError(query)

            retrieved = self._retriever.retrieve(query)
            reranked = self._reranker.rerank(query, retrieved, top_n=self._rerank_top_n)

            system_prompt, user_prompt = self._prompt_builder.build(query, reranked, recent_turns)
            raw_answer = await self._primary_llm.generate(user_prompt, system_prompt=system_prompt)
            confidence = self._confidence_scorer.score(raw_answer, reranked)

            if confidence >= self._confidence_threshold:
                answer = GeneratedAnswer(
                    text=raw_answer,
                    source=AnswerSource.RAG,
                    confidence=confidence,
                    model_used=self._primary_llm.model_name,
                    retrieved_chunks=reranked,
                )
                self._finish(session_id, query, answer, start, reranked, error=None)
                return answer

            # --- Low confidence: fall back to HuggingFace, queue for review ---
            logger.info(
                "confidence_below_threshold_falling_back",
                extra={"confidence": confidence, "threshold": self._confidence_threshold},
            )
            fallback_text = await self._fallback_llm.generate(query, system_prompt=None)

            self._pending_repo.create(
                PendingAnswer(
                    id=None,
                    query=query,
                    answer_text=fallback_text,
                    source=AnswerSource.FALLBACK,
                    confidence=confidence,
                    status=PendingAnswerStatus.PENDING,
                    created_at=datetime.utcnow(),
                )
            )

            answer = GeneratedAnswer(
                text=fallback_text,
                source=AnswerSource.FALLBACK,
                confidence=confidence,
                model_used=self._fallback_llm.model_name,
                retrieved_chunks=reranked,
            )
            self._finish(session_id, query, answer, start, reranked, error=None)
            return answer

        except OutOfScopeQueryError:
            text = "That's outside what I can help with as a support assistant."
            answer = GeneratedAnswer(
                text=text, source=AnswerSource.RAG, confidence=0.0, model_used="none"
            )
            self._finish(session_id, query, answer, start, [], error="out_of_scope")
            return answer

        except LLMGenerationError as exc:
            self._log_repo.add(
                session_id=session_id,
                question=query,
                retrieved_documents={},
                similarity_score=None,
                latency_ms=(time.monotonic() - start) * 1000,
                model_used="none",
                confidence=None,
                source="error",
                error=str(exc),
            )
            raise

    def _finish(self, session_id, query, answer, start, chunks, error) -> None:
        self._memory.record_turn(session_id, MessageRole.ASSISTANT, answer.text)
        latency_ms = (time.monotonic() - start) * 1000
        avg_similarity = (
            sum(c.similarity_score for c in chunks) / len(chunks) if chunks else None
        )
        self._log_repo.add(
            session_id=session_id,
            question=query,
            retrieved_documents={
                "chunk_ids": [c.chunk_id for c in chunks],
                "titles": [c.metadata.title for c in chunks],
            },
            similarity_score=avg_similarity,
            latency_ms=latency_ms,
            model_used=answer.model_used,
            confidence=answer.confidence,
            source=answer.source.value,
            error=error,
        )

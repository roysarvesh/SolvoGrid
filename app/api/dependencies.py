"""
Dependency-injection wiring.

This is the ONLY module allowed to construct infrastructure classes
(ChromaVectorStore, BgeEmbedder, OllamaClient, HuggingFaceClient) directly.
Everywhere else, code depends on the abstract interfaces in
app.domain.interfaces. This is what makes "swap ChromaDB for another vector
DB" a one-function change instead of a grep-and-replace across the codebase.

Expensive singletons (embedding model, vector store client, LLM clients) are
built once via lru_cache. Request-scoped objects (DB session, orchestrator)
are built fresh per request via FastAPI's Depends().
"""

from functools import lru_cache

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.database import get_db
from app.db.repositories.conversation_repo import ConversationRepository
from app.db.repositories.feedback_repo import FeedbackRepository
from app.db.repositories.knowledge_doc_repo import KnowledgeDocumentRepository
from app.db.repositories.log_repo import LogRepository
from app.db.repositories.pending_answer_repo import PendingAnswerRepository
from app.domain.interfaces.embedder import Embedder
from app.domain.interfaces.llm_client import LLMClient
from app.domain.interfaces.vector_store import VectorStore
from app.infrastructure.embeddings.bge_embedder import BgeEmbedder
from app.infrastructure.llm.huggingface_client import HuggingFaceClient
from app.infrastructure.llm.ollama_client import OllamaClient
from app.infrastructure.loaders.loader_factory import LoaderFactory
from app.infrastructure.vectorstore.chroma_store import ChromaVectorStore
from app.services.agent_orchestrator import AgentOrchestrator
from app.services.confidence_scorer import ConfidenceScorer
from app.services.intent_detector import IntentDetector
from app.services.knowledge_updater import KnowledgeUpdater
from app.services.memory import MemoryService
from app.services.prompt_builder import PromptBuilder
from app.services.reranker import LexicalOverlapReranker
from app.services.retriever import Retriever

# --- Process-wide singletons (expensive to construct, safe to share) ---


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    return BgeEmbedder(settings.embedding_model_name)


@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    return ChromaVectorStore(settings.chroma_persist_dir, settings.chroma_collection_name)


@lru_cache
def get_primary_llm() -> LLMClient:
    settings = get_settings()
    return OllamaClient(settings.ollama_host, settings.ollama_model, settings.ollama_timeout_seconds)


@lru_cache
def get_fallback_llm() -> LLMClient:
    settings = get_settings()
    return HuggingFaceClient(settings.huggingface_api_token, settings.huggingface_model)


@lru_cache
def get_loader_factory() -> LoaderFactory:
    return LoaderFactory()


@lru_cache
def get_reranker() -> LexicalOverlapReranker:
    return LexicalOverlapReranker()


@lru_cache
def get_prompt_builder() -> PromptBuilder:
    return PromptBuilder()


@lru_cache
def get_confidence_scorer() -> ConfidenceScorer:
    return ConfidenceScorer()


# --- Request-scoped services (depend on the per-request DB session) ---


def get_conversation_repo(db: Session = Depends(get_db)) -> ConversationRepository:
    return ConversationRepository(db)


def get_pending_answer_repo(db: Session = Depends(get_db)) -> PendingAnswerRepository:
    return PendingAnswerRepository(db)


def get_knowledge_doc_repo(db: Session = Depends(get_db)) -> KnowledgeDocumentRepository:
    return KnowledgeDocumentRepository(db)


def get_feedback_repo(db: Session = Depends(get_db)) -> FeedbackRepository:
    return FeedbackRepository(db)


def get_log_repo(db: Session = Depends(get_db)) -> LogRepository:
    return LogRepository(db)


def get_memory_service(
    conversation_repo: ConversationRepository = Depends(get_conversation_repo),
    settings: Settings = Depends(get_settings),
) -> MemoryService:
    return MemoryService(conversation_repo, settings.memory_max_turns)


def get_intent_detector(llm: LLMClient = Depends(get_primary_llm)) -> IntentDetector:
    return IntentDetector(llm)


def get_retriever(
    embedder: Embedder = Depends(get_embedder),
    vector_store: VectorStore = Depends(get_vector_store),
    settings: Settings = Depends(get_settings),
) -> Retriever:
    return Retriever(embedder, vector_store, settings.retrieval_top_k)


def get_agent_orchestrator(
    intent_detector: IntentDetector = Depends(get_intent_detector),
    retriever: Retriever = Depends(get_retriever),
    reranker: LexicalOverlapReranker = Depends(get_reranker),
    prompt_builder: PromptBuilder = Depends(get_prompt_builder),
    primary_llm: LLMClient = Depends(get_primary_llm),
    fallback_llm: LLMClient = Depends(get_fallback_llm),
    confidence_scorer: ConfidenceScorer = Depends(get_confidence_scorer),
    memory: MemoryService = Depends(get_memory_service),
    pending_repo: PendingAnswerRepository = Depends(get_pending_answer_repo),
    log_repo: LogRepository = Depends(get_log_repo),
    settings: Settings = Depends(get_settings),
) -> AgentOrchestrator:
    return AgentOrchestrator(
        intent_detector=intent_detector,
        retriever=retriever,
        reranker=reranker,
        prompt_builder=prompt_builder,
        primary_llm=primary_llm,
        fallback_llm=fallback_llm,
        confidence_scorer=confidence_scorer,
        memory=memory,
        pending_repo=pending_repo,
        log_repo=log_repo,
        confidence_threshold=settings.confidence_threshold,
        rerank_top_n=settings.rerank_top_n,
    )


def get_knowledge_updater(
    embedder: Embedder = Depends(get_embedder),
    vector_store: VectorStore = Depends(get_vector_store),
    loader_factory: LoaderFactory = Depends(get_loader_factory),
    knowledge_doc_repo: KnowledgeDocumentRepository = Depends(get_knowledge_doc_repo),
    pending_repo: PendingAnswerRepository = Depends(get_pending_answer_repo),
    settings: Settings = Depends(get_settings),
) -> KnowledgeUpdater:
    return KnowledgeUpdater(
        embedder=embedder,
        vector_store=vector_store,
        loader_factory=loader_factory,
        knowledge_doc_repo=knowledge_doc_repo,
        pending_repo=pending_repo,
        knowledge_base_dir=settings.knowledge_base_dir,
    )

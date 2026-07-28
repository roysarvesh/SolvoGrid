"""FastAPI dependency providers."""
from functools import lru_cache

from app.core.config import get_settings
from app.db.database import get_connection
from app.db.repositories import SupportRepository
from app.services.agent import SupportAgent
from app.services.gemini import GeminiService
from app.services.rag import KnowledgeBaseService


@lru_cache
def get_knowledge_base() -> KnowledgeBaseService:
    """Create and load the singleton FAISS-backed knowledge base."""
    settings = get_settings()
    gemini = GeminiService(settings.gemini_api_key, settings.gemini_model, settings.gemini_embedding_model)
    knowledge_base = KnowledgeBaseService(gemini.embeddings, settings.faiss_index_path)
    knowledge_base.load()
    return knowledge_base


@lru_cache
def get_agent() -> SupportAgent:
    """Create the singleton LangGraph agent."""
    settings = get_settings()
    gemini = GeminiService(settings.gemini_api_key, settings.gemini_model, settings.gemini_embedding_model)
    return SupportAgent(gemini, get_knowledge_base(), settings.confidence_threshold)


def get_repository() -> SupportRepository:
    """Return a short-lived repository backed by the configured SQLite database."""
    return SupportRepository(get_connection(get_settings().database_path))

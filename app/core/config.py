"""Centralized settings for the support agent."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_embedding_model: str = "models/gemini-embedding-001"
    database_path: Path = Path("data/third_ai.db")
    faiss_index_path: Path = Path("data/faiss_index")
    knowledge_base_path: Path = Path("knowledge_base")
    confidence_threshold: float = 0.85
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""
    return Settings()

"""
Centralized application configuration.

All environment-derived values MUST be read through the `Settings` class below.
No other module should call `os.environ.get(...)` directly — this keeps every
configurable value discoverable in one place, validated at startup, and typed.
"""

from functools import lru_cache
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[2]
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Typed application settings, loaded from environment variables and/or a
    `.env` file. Fields with no default are REQUIRED — the app will refuse to
    start if they are missing, which is intentional: we want config errors to
    surface immediately, not three requests into a demo.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App metadata ---
    app_name: str = "Third Eye AI"
    app_env: str = Field(default="development", description="development | staging | production")
    debug: bool = Field(default=True)

    # --- API server ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # --- Ollama / local LLM ---
    ollama_host: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="qwen2.5:7b")
    ollama_timeout_seconds: int = Field(default=60)

    # --- HuggingFace fallback ---
    huggingface_api_token: str = Field(default="", description="Required only when fallback is triggered")
    huggingface_model: str = Field(default="Qwen/Qwen2.5-7B-Instruct")

    # --- Embeddings ---
    embedding_model_name: str = Field(default="BAAI/bge-small-en-v1.5")

    # --- ChromaDB ---
    chroma_persist_dir: Path = Field(default=BASE_DIR / "data" / "chroma")
    chroma_collection_name: str = Field(default="knowledge_base")

    # --- SQLite ---
    sqlite_db_path: Path = Field(default=BASE_DIR / "data" / "third_eye_ai.db")

    # --- Retrieval / agent behavior ---
    retrieval_top_k: int = Field(default=8, description="Chunks pulled from vector search before reranking")
    rerank_top_n: int = Field(default=4, description="Chunks kept after reranking, sent to the LLM")
    confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    memory_max_turns: int = Field(default=6, description="Conversation turns kept in the LLM context window")

    # --- Filesystem ---
    knowledge_base_dir: Path = Field(default=BASE_DIR / "knowledge_base")

    # --- Logging ---
    log_level: str = Field(default="INFO")

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}, got {v!r}")
        return upper

    @field_validator("confidence_threshold")
    @classmethod
    def _validate_threshold(cls, v: float) -> float:
        # Defensive: even though ge/le on Field already enforce this, a named
        # validator gives a clearer error message for a value this important
        # to get right (it directly controls the fallback trigger).
        if not (0.0 <= v <= 1.0):
            raise ValueError("confidence_threshold must be between 0.0 and 1.0")
        return v


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.

    Using lru_cache instead of a bare module-level `settings = Settings()`
    means:
      1. Settings are only constructed on first use (lazy), which matters for
         test suites that set environment variables before importing app code.
      2. Tests can call `get_settings.cache_clear()` to force re-reading the
         environment with different values.
      3. It's directly usable as a FastAPI dependency: `Depends(get_settings)`.
    """
    return Settings()

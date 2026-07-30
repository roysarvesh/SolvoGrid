import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Point Settings at a throwaway SQLite file and Chroma dir BEFORE any app
# module is imported, since get_settings() is cached on first call.
_TMP_DIR = tempfile.mkdtemp(prefix="third_eye_ai_test_")
os.environ["SQLITE_DB_PATH"] = str(Path(_TMP_DIR) / "test.db")
os.environ["CHROMA_PERSIST_DIR"] = str(Path(_TMP_DIR) / "chroma")
os.environ["KNOWLEDGE_BASE_DIR"] = str(Path(_TMP_DIR) / "knowledge_base")
os.environ["APP_ENV"] = "test"
os.environ["DEBUG"] = "false"

from app.api import dependencies as deps  # noqa: E402
from app.db.database import init_db  # noqa: E402
from app.main import create_app  # noqa: E402
from tests.fakes import FakeEmbedder, FakeLLMClient, FakeVectorStore  # noqa: E402


@pytest.fixture
def fake_vector_store() -> FakeVectorStore:
    return FakeVectorStore()


@pytest.fixture
def fake_primary_llm() -> FakeLLMClient:
    return FakeLLMClient(canned_response="SUPPORT")  # satisfies intent detector by default


@pytest.fixture
def fake_fallback_llm() -> FakeLLMClient:
    return FakeLLMClient(canned_response="fallback answer text")


@pytest.fixture
def test_app(fake_vector_store, fake_primary_llm, fake_fallback_llm) -> Generator:
    init_db()
    app = create_app()

    app.dependency_overrides[deps.get_embedder] = lambda: FakeEmbedder()
    app.dependency_overrides[deps.get_vector_store] = lambda: fake_vector_store
    app.dependency_overrides[deps.get_primary_llm] = lambda: fake_primary_llm
    app.dependency_overrides[deps.get_fallback_llm] = lambda: fake_fallback_llm

    yield app

    app.dependency_overrides.clear()


@pytest.fixture
def client(test_app) -> TestClient:
    return TestClient(test_app)

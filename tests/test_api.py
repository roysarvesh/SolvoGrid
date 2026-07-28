"""API endpoint tests with dependency overrides."""
from fastapi.testclient import TestClient

from app.api.dependencies import get_agent, get_knowledge_base, get_repository
from app.db.database import get_connection, initialize_database
from app.db.repositories import SupportRepository
from app.main import app


class FakeKnowledgeBase:
    ready = True


class FakeAgent:
    def run(self, question, history):
        return {
            "intent": "third_ai",
            "answer": "Verify the index status is ready.",
            "confidence": 0.95,
            "documents": [{"source": "guide.md", "content": "Index status can be ready.", "score": 0.1}],
        }


def test_health_and_chat_endpoints(tmp_path):
    database = tmp_path / "api.db"
    initialize_database(database)
    app.dependency_overrides[get_knowledge_base] = lambda: FakeKnowledgeBase()
    app.dependency_overrides[get_agent] = lambda: FakeAgent()
    app.dependency_overrides[get_repository] = lambda: SupportRepository(get_connection(database))
    try:
        client = TestClient(app)
        assert client.get("/health").json() == {"status": "ok", "vector_index_ready": True}
        response = client.post("/chat", json={"message": "Why are search results missing?"})
        assert response.status_code == 200
        assert response.json()["status"] == "answered"
        assert response.json()["sources"][0]["source"] == "guide.md"
    finally:
        app.dependency_overrides.clear()

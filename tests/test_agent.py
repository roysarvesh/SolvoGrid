"""LangGraph behavior tests using deterministic substitutes."""
from langchain_core.documents import Document

from app.services.agent import OUTSIDE_MESSAGE, SupportAgent


class FakeGemini:
    def __init__(self, responses):
        self.responses = iter(responses)

    def json_response(self, prompt):
        return next(self.responses)


class FakeKnowledgeBase:
    ready = True

    def search(self, query, k=5):
        return [(Document(page_content="Index status can be ready or syncing.", metadata={"source": "guide.md"}), 0.2)]


def test_unrelated_question_escalates_without_retrieval():
    agent = SupportAgent(FakeGemini([{"intent": "unrelated"}]), FakeKnowledgeBase(), 0.85)
    result = agent.run("What is the weather tomorrow?", [])

    assert result["answer"] == OUTSIDE_MESSAGE
    assert result["escalation_reason"] == OUTSIDE_MESSAGE


def test_low_confidence_answer_escalates():
    agent = SupportAgent(
        FakeGemini([{"intent": "third_ai"}, {"answer": "Check index status.", "supported": True}, {"confidence": 0.6}]),
        FakeKnowledgeBase(),
        0.85,
    )
    result = agent.run("Why are results missing?", [])

    assert result["confidence"] == 0.6
    assert "Confidence" in result["escalation_reason"]

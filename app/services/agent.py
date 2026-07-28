"""LangGraph workflow for grounded Third AI technical support."""
import logging
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.services.gemini import GeminiService
from app.services.rag import KnowledgeBaseService

logger = logging.getLogger(__name__)
OUTSIDE_MESSAGE = "This issue appears to be outside the Third AI knowledge base."


class AgentState(TypedDict, total=False):
    """State passed between the support-agent workflow nodes."""

    question: str
    history: list[dict[str, str]]
    intent: Literal["third_ai", "unrelated"]
    context_valid: bool
    documents: list[dict[str, object]]
    answer: str
    confidence: float
    escalation_reason: str


class SupportAgent:
    """Coordinates intent gating, RAG, answer generation, and confidence routing."""

    def __init__(self, gemini: GeminiService, knowledge_base: KnowledgeBaseService, threshold: float) -> None:
        self._gemini = gemini
        self._knowledge_base = knowledge_base
        self._threshold = threshold
        self._graph = self._build_graph()

    def run(self, question: str, history: list[dict[str, str]]) -> AgentState:
        """Execute the support graph for one question."""
        return self._graph.invoke({"question": question, "history": history})

    def _build_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("intent", self._intent)
        graph.add_node("validate_context", self._validate_context)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("generate", self._generate)
        graph.add_node("confidence", self._confidence)
        graph.add_node("escalate", self._escalate)
        graph.add_edge(START, "intent")
        graph.add_conditional_edges("intent", self._after_intent, {"validate_context": "validate_context", "escalate": "escalate"})
        graph.add_conditional_edges("validate_context", self._after_validation, {"retrieve": "retrieve", "escalate": "escalate"})
        graph.add_edge("retrieve", "generate")
        graph.add_edge("generate", "confidence")
        graph.add_conditional_edges("confidence", self._after_confidence, {"answer": END, "escalate": "escalate"})
        graph.add_edge("escalate", END)
        return graph.compile()

    def _intent(self, state: AgentState) -> AgentState:
        prompt = f'''Classify whether this question concerns Third AI products, supported plugins, APIs, account administration, licensing, or documented operations. Return JSON only: {{"intent":"third_ai"}} or {{"intent":"unrelated"}}.\nQuestion: {state["question"]}'''
        result = self._gemini.json_response(prompt)
        return {"intent": "third_ai" if result.get("intent") == "third_ai" else "unrelated"}

    @staticmethod
    def _after_intent(state: AgentState) -> str:
        return "validate_context" if state["intent"] == "third_ai" else "escalate"

    def _validate_context(self, state: AgentState) -> AgentState:
        if not self._knowledge_base.ready:
            return {"context_valid": False, "escalation_reason": "Knowledge base index is unavailable."}
        return {"context_valid": True}

    @staticmethod
    def _after_validation(state: AgentState) -> str:
        return "retrieve" if state["context_valid"] else "escalate"

    def _retrieve(self, state: AgentState) -> AgentState:
        retrieved = self._knowledge_base.search(state["question"], k=5)
        documents = [{"source": str(document.metadata.get("source", "knowledge base")), "content": document.page_content, "score": float(score)} for document, score in retrieved]
        if not documents:
            return {"documents": [], "context_valid": False, "escalation_reason": "No relevant documentation was retrieved."}
        return {"documents": documents}

    def _generate(self, state: AgentState) -> AgentState:
        context = "\n\n".join(f"SOURCE: {item['source']}\n{item['content']}" for item in state["documents"])
        history = "\n".join(f"{message['role']}: {message['content']}" for message in state["history"][-6:])
        prompt = f'''You are Third AI Technical Support. Answer ONLY with claims explicitly supported by the KNOWLEDGE BASE below. Do not use outside knowledge. If the context does not fully answer the question, return JSON {{"answer":"", "supported":false}}. Otherwise return JSON {{"answer":"concise grounded answer", "supported":true}}.\nConversation history:\n{history}\nQuestion: {state["question"]}\nKNOWLEDGE BASE:\n{context}'''
        result = self._gemini.json_response(prompt)
        if not result.get("supported") or not str(result.get("answer", "")).strip():
            return {"answer": "", "escalation_reason": "Retrieved documentation could not fully support an answer."}
        return {"answer": str(result["answer"])}

    def _confidence(self, state: AgentState) -> AgentState:
        if not state.get("answer"):
            return {"confidence": 0.0}
        context = "\n".join(str(item["content"]) for item in state["documents"])
        prompt = f'''Score how completely the context supports the proposed answer. Use only 0 to 1 and return JSON {{"confidence": number}}. Be conservative: incomplete, ambiguous, or unsupported claims must score below 0.85.\nQuestion: {state["question"]}\nAnswer: {state["answer"]}\nContext: {context}'''
        confidence = float(self._gemini.json_response(prompt).get("confidence", 0))
        confidence = max(0.0, min(1.0, confidence))
        logger.info("agent_confidence score=%.2f", confidence)
        return {"confidence": confidence}

    def _after_confidence(self, state: AgentState) -> str:
        return "answer" if state.get("confidence", 0) >= self._threshold else "escalate"

    @staticmethod
    def _escalate(state: AgentState) -> AgentState:
        reason = state.get("escalation_reason")
        if not reason:
            reason = OUTSIDE_MESSAGE if state.get("intent") == "unrelated" else "Confidence is below the required 85% threshold."
        logger.warning("agent_escalation reason=%s", reason)
        return {"escalation_reason": reason, "answer": OUTSIDE_MESSAGE if state.get("intent") == "unrelated" else "I could not verify a reliable answer from the Third AI knowledge base. An engineer can review this issue."}

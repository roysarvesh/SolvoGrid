from app.core.logging import get_logger
from app.domain.interfaces.llm_client import LLMClient

logger = get_logger(__name__)

_INTENT_SYSTEM_PROMPT = (
    "You classify whether a user message is a product-support question "
    "(something answerable from technical documentation, troubleshooting "
    "guides, or API/account/security docs) or not. "
    "Reply with exactly one word: SUPPORT or OTHER."
)


class IntentDetector:
    """Cheap gate that runs before retrieval: keeps obviously off-topic
    messages ('write me a poem', 'what's 2+2') from burning a retrieval +
    generation cycle, and keeps the agent from confidently answering things
    it has no business answering."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    async def is_support_query(self, query: str) -> bool:
        try:
            response = await self._llm.generate(query, system_prompt=_INTENT_SYSTEM_PROMPT)
        except Exception as exc:  # noqa: BLE001
            # Fail open: if intent detection itself errors, don't block a
            # possibly-legitimate support question — let retrieval run and
            # rely on confidence scoring downstream instead.
            logger.warning("intent_detection_failed_open", extra={"error": str(exc)})
            return True

        return "support" in response.strip().lower()

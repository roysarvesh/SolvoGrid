import asyncio

from huggingface_hub import InferenceClient

from app.core.logging import get_logger
from app.domain.exceptions import LLMGenerationError
from app.domain.interfaces.llm_client import LLMClient

logger = get_logger(__name__)


class HuggingFaceClient(LLMClient):
    """Fallback LLM, used only when RAG-grounded confidence is below threshold.
    Deliberately the *only* place in the codebase that calls an external paid
    API, per the 'minimize API usage' optimization goal."""

    def __init__(self, api_token: str, model: str) -> None:
        self._client = InferenceClient(model=model, token=api_token or None)
        self._model = model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        try:
            response = await asyncio.to_thread(
                self._client.text_generation, full_prompt, max_new_tokens=512
            )
            return response
        except Exception as exc:  # noqa: BLE001
            logger.error("huggingface_generation_failed", extra={"error": str(exc)})
            raise LLMGenerationError(f"HuggingFace fallback failed: {exc}") from exc

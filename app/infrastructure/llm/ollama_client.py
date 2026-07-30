import asyncio

import ollama

from app.core.logging import get_logger
from app.domain.exceptions import LLMGenerationError
from app.domain.interfaces.llm_client import LLMClient

logger = get_logger(__name__)


class OllamaClient(LLMClient):
    """Primary LLM: Qwen2.5:7B served locally via Ollama. Local-first per the
    optimization goals — no API cost, no network dependency for the common case."""

    def __init__(self, host: str, model: str, timeout_seconds: int) -> None:
        self._client = ollama.Client(host=host, timeout=timeout_seconds)
        self._model = model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            # ollama's Python client is synchronous; run it in a thread so it
            # doesn't block the FastAPI event loop.
            response = await asyncio.to_thread(
                self._client.chat, model=self._model, messages=messages
            )
            return response["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            logger.error("ollama_generation_failed", extra={"error": str(exc)})
            raise LLMGenerationError(f"Ollama generation failed: {exc}") from exc

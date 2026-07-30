from abc import ABC, abstractmethod


class LLMClient(ABC):
    """Contract for any text-generation backend. Ollama/Qwen2.5 is the primary
    implementation, HuggingFace Inference API is the fallback — both implement
    this same interface so the orchestrator can swap between them transparently."""

    @abstractmethod
    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate a completion for the given prompt."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier logged alongside every generation (the 'model_used' log field)."""

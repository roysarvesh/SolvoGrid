"""Domain-level exceptions. Framework-agnostic — no HTTP status codes here.
The API layer (app/api) is responsible for translating these into HTTP responses.
"""


class ThirdEyeError(Exception):
    """Base class for all application-specific exceptions."""


class OutOfScopeQueryError(ThirdEyeError):
    """Raised when the intent detector determines a query is not support-related."""


class RetrievalError(ThirdEyeError):
    """Raised when the vector store fails to return results."""


class LLMGenerationError(ThirdEyeError):
    """Raised when both the primary (Ollama) and fallback (HuggingFace) LLMs fail."""


class VectorStoreError(ThirdEyeError):
    """Raised on ChromaDB read/write failures."""


class DocumentLoadError(ThirdEyeError):
    """Raised when a document cannot be parsed by any registered loader."""


class PendingAnswerNotFoundError(ThirdEyeError):
    """Raised when an admin tries to approve/reject a pending answer id that doesn't exist."""


class InvalidPendingAnswerStateError(ThirdEyeError):
    """Raised when trying to approve/reject a pending answer that's already been reviewed."""

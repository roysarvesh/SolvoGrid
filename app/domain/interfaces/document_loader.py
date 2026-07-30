from abc import ABC, abstractmethod
from pathlib import Path


class DocumentLoader(ABC):
    """Contract for a file-format-specific document loader. Each loader turns
    a file on disk into raw text plus a title, so the chunker never has to
    care whether the source was Markdown, PDF, DOCX, or HTML."""

    @abstractmethod
    def can_load(self, path: Path) -> bool:
        """Return True if this loader handles the given file's extension."""

    @abstractmethod
    def load(self, path: Path) -> tuple[str, str]:
        """Return (title, raw_text) extracted from the file."""

from pathlib import Path

from pypdf import PdfReader

from app.domain.exceptions import DocumentLoadError
from app.domain.interfaces.document_loader import DocumentLoader


class PdfLoader(DocumentLoader):
    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() == ".pdf"

    def load(self, path: Path) -> tuple[str, str]:
        try:
            reader = PdfReader(str(path))
            pages_text = [page.extract_text() or "" for page in reader.pages]
        except Exception as exc:  # noqa: BLE001
            raise DocumentLoadError(f"Failed to parse PDF {path}: {exc}") from exc

        title = path.stem
        if reader.metadata and reader.metadata.title:
            title = reader.metadata.title
        return title, "\n\n".join(pages_text)

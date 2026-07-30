from pathlib import Path

import docx

from app.domain.exceptions import DocumentLoadError
from app.domain.interfaces.document_loader import DocumentLoader


class DocxLoader(DocumentLoader):
    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() == ".docx"

    def load(self, path: Path) -> tuple[str, str]:
        try:
            document = docx.Document(str(path))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        except Exception as exc:  # noqa: BLE001
            raise DocumentLoadError(f"Failed to parse DOCX {path}: {exc}") from exc

        title = paragraphs[0] if paragraphs else path.stem
        return title, "\n\n".join(paragraphs)

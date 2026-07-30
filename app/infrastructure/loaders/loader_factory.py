from pathlib import Path

from app.domain.exceptions import DocumentLoadError
from app.domain.interfaces.document_loader import DocumentLoader
from app.infrastructure.loaders.docx_loader import DocxLoader
from app.infrastructure.loaders.html_loader import HtmlLoader
from app.infrastructure.loaders.markdown_loader import MarkdownLoader
from app.infrastructure.loaders.pdf_loader import PdfLoader


class LoaderFactory:
    """Picks the correct DocumentLoader for a given file. Adding a new format
    means writing one new loader class and registering it here — nothing else
    in the ingestion pipeline changes."""

    def __init__(self) -> None:
        self._loaders: list[DocumentLoader] = [
            MarkdownLoader(),
            PdfLoader(),
            DocxLoader(),
            HtmlLoader(),
        ]

    def get_loader(self, path: Path) -> DocumentLoader:
        for loader in self._loaders:
            if loader.can_load(path):
                return loader
        raise DocumentLoadError(f"No loader registered for file type: {path.suffix}")

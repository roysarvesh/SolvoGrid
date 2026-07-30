from pathlib import Path

from bs4 import BeautifulSoup

from app.domain.exceptions import DocumentLoadError
from app.domain.interfaces.document_loader import DocumentLoader


class HtmlLoader(DocumentLoader):
    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() in {".html", ".htm"}

    def load(self, path: Path) -> tuple[str, str]:
        try:
            soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        except Exception as exc:  # noqa: BLE001
            raise DocumentLoadError(f"Failed to parse HTML {path}: {exc}") from exc

        title = soup.title.string.strip() if soup.title and soup.title.string else path.stem
        text = soup.get_text(separator="\n")
        return title, text

from pathlib import Path

from app.domain.interfaces.document_loader import DocumentLoader


class MarkdownLoader(DocumentLoader):
    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() in {".md", ".markdown"}

    def load(self, path: Path) -> tuple[str, str]:
        text = path.read_text(encoding="utf-8")
        # Title = first '# Heading' line if present, else the filename.
        title = path.stem
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                title = stripped[2:].strip()
                break
        return title, text

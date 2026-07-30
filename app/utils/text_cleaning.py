import re


def normalize_whitespace(text: str) -> str:
    """Collapse repeated blank lines and trailing spaces, without touching
    intentional paragraph breaks."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

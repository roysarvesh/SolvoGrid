import uuid

from app.domain.entities import ChunkMetadata, DocumentChunk
from app.utils.text_cleaning import normalize_whitespace


def chunk_text(
    text: str,
    metadata: ChunkMetadata,
    chunk_size_words: int = 220,
    overlap_words: int = 40,
) -> list[DocumentChunk]:
    """
    Sliding-window chunker, word-based rather than character-based so chunk
    boundaries stay roughly aligned with sentence/token boundaries.

    chunk_size_words=220 / overlap_words=40 are reasonable defaults for a
    small embedding model like bge-small (max ~512 tokens) — leaves headroom
    below the model's limit while keeping enough overlap that an answer
    split across a chunk boundary is still retrievable from either chunk.
    """
    cleaned = normalize_whitespace(text)
    words = cleaned.split()

    if not words:
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    step = max(1, chunk_size_words - overlap_words)

    while start < len(words):
        end = min(start + chunk_size_words, len(words))
        chunk_words = words[start:end]
        content = " ".join(chunk_words)

        chunks.append(
            DocumentChunk(
                chunk_id=f"{metadata.document_id}::{uuid.uuid4().hex[:8]}",
                content=content,
                metadata=metadata,
            )
        )

        if end == len(words):
            break
        start += step

    return chunks

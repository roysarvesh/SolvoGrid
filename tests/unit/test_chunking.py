from app.domain.entities import ChunkMetadata
from app.utils.chunking import chunk_text


def _metadata() -> ChunkMetadata:
    return ChunkMetadata(document_id="doc-1", title="Test Doc")


def test_chunk_text_empty_returns_no_chunks():
    assert chunk_text("", _metadata()) == []


def test_chunk_text_short_text_returns_one_chunk():
    chunks = chunk_text("hello world this is a short document", _metadata())
    assert len(chunks) == 1
    assert chunks[0].content == "hello world this is a short document"
    assert chunks[0].metadata.document_id == "doc-1"


def test_chunk_text_long_text_produces_overlapping_chunks():
    words = [f"word{i}" for i in range(600)]
    text = " ".join(words)

    chunks = chunk_text(text, _metadata(), chunk_size_words=220, overlap_words=40)

    assert len(chunks) > 1
    # every chunk should respect the max size
    for chunk in chunks:
        assert len(chunk.content.split()) <= 220
    # consecutive chunks should overlap
    first_words = chunks[0].content.split()
    second_words = chunks[1].content.split()
    assert set(first_words[-40:]) & set(second_words[:40])


def test_chunk_ids_are_unique():
    words = [f"word{i}" for i in range(600)]
    chunks = chunk_text(" ".join(words), _metadata())
    ids = [c.chunk_id for c in chunks]
    assert len(ids) == len(set(ids))

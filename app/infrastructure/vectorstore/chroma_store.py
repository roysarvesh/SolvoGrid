from pathlib import Path

import chromadb

from app.core.logging import get_logger
from app.domain.entities import ChunkMetadata, DocumentChunk, RetrievedChunk
from app.domain.exceptions import VectorStoreError
from app.domain.interfaces.vector_store import VectorStore

logger = get_logger(__name__)


def _metadata_to_dict(meta: ChunkMetadata) -> dict:
    # Chroma metadata values must be str/int/float/bool — no lists/None —
    # so tags are joined into a comma-separated string and None becomes "".
    return {
        "document_id": meta.document_id,
        "title": meta.title,
        "section": meta.section or "",
        "page": meta.page if meta.page is not None else -1,
        "tags": ",".join(meta.tags),
        "last_updated": meta.last_updated or "",
    }


def _dict_to_metadata(d: dict) -> ChunkMetadata:
    return ChunkMetadata(
        document_id=d.get("document_id", ""),
        title=d.get("title", ""),
        section=d.get("section") or None,
        page=None if d.get("page", -1) == -1 else int(d["page"]),
        tags=[t for t in d.get("tags", "").split(",") if t],
        last_updated=d.get("last_updated") or None,
    )


class ChromaVectorStore(VectorStore):
    """ChromaDB-backed implementation of VectorStore. Persisted to disk so the
    index survives process restarts without re-embedding everything."""

    def __init__(self, persist_dir: Path, collection_name: str) -> None:
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )

    def upsert(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise VectorStoreError("chunks and embeddings length mismatch")
        if not chunks:
            return
        try:
            self._collection.upsert(
                ids=[c.chunk_id for c in chunks],
                embeddings=embeddings,
                documents=[c.content for c in chunks],
                metadatas=[_metadata_to_dict(c.metadata) for c in chunks],
            )
            logger.info("vector_store_upsert", extra={"chunk_count": len(chunks)})
        except Exception as exc:  # noqa: BLE001 — wrap any Chroma-internal error uniformly
            raise VectorStoreError(f"upsert failed: {exc}") from exc

    def query(self, query_embedding: list[float], top_k: int) -> list[RetrievedChunk]:
        try:
            result = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"query failed: {exc}") from exc

        if not result["ids"] or not result["ids"][0]:
            return []

        chunks: list[RetrievedChunk] = []
        for chunk_id, content, metadata, distance in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
            strict=True,
        ):
            # Cosine distance -> similarity: Chroma returns distance in [0, 2];
            # for normalized embeddings this is well-approximated by 1 - distance.
            similarity = max(0.0, 1.0 - distance)
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    content=content,
                    metadata=_dict_to_metadata(metadata),
                    similarity_score=similarity,
                )
            )
        return chunks

    def delete_by_document(self, document_id: str) -> None:
        try:
            self._collection.delete(where={"document_id": document_id})
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"delete failed: {exc}") from exc

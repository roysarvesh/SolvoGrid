"""
Core domain entities.

Plain dataclasses on purpose — this module must never import FastAPI,
SQLAlchemy, ChromaDB, or Pydantic. It is the vocabulary every other layer
speaks, and it should be possible to unit-test all of `services/` against
these types with zero infrastructure running.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class AnswerSource(str, Enum):
    RAG = "rag"
    FALLBACK = "fallback"


class PendingAnswerStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True)
class ChatMessage:
    session_id: str
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ChunkMetadata:
    document_id: str
    title: str
    section: str | None = None
    page: int | None = None
    tags: list[str] = field(default_factory=list)
    last_updated: str | None = None


@dataclass(frozen=True)
class DocumentChunk:
    """A chunk of text produced by the chunker, ready to be embedded."""
    chunk_id: str
    content: str
    metadata: ChunkMetadata


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned from the vector store, with a similarity score attached."""
    chunk_id: str
    content: str
    metadata: ChunkMetadata
    similarity_score: float


@dataclass(frozen=True)
class GeneratedAnswer:
    text: str
    source: AnswerSource
    confidence: float
    model_used: str
    retrieved_chunks: list[RetrievedChunk] = field(default_factory=list)


@dataclass
class PendingAnswer:
    id: int | None
    query: str
    answer_text: str
    source: AnswerSource
    confidence: float
    status: PendingAnswerStatus
    created_at: datetime
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None


@dataclass(frozen=True)
class KnowledgeDocumentMeta:
    id: int | None
    title: str
    path: str
    chunk_count: int
    source_type: str
    last_updated: datetime

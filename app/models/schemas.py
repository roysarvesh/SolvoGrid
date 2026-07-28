"""Request and response schemas for the support API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """A support question with an optional client-owned conversation id."""

    message: str = Field(min_length=3, max_length=8000)
    conversation_id: str | None = Field(default=None, max_length=100)


class SourceCitation(BaseModel):
    """A documentation source used by an answer."""

    source: str
    excerpt: str
    score: float | None = None


class ChatResponse(BaseModel):
    """Outcome of a support-agent turn."""

    conversation_id: str
    status: Literal["answered", "escalated", "unrelated"]
    answer: str
    confidence: float = Field(ge=0, le=1)
    sources: list[SourceCitation] = Field(default_factory=list)
    ticket_id: str | None = None


class FeedbackRequest(BaseModel):
    """Feedback associated with one assistant response."""

    conversation_id: str
    rating: Literal["helpful", "not_helpful"]
    comment: str | None = Field(default=None, max_length=2000)


class TicketCreateRequest(BaseModel):
    """Manual escalation request."""

    conversation_id: str
    issue: str = Field(min_length=3, max_length=8000)
    reason: str = Field(min_length=3, max_length=1000)


class TicketResponse(BaseModel):
    """Persisted technical-support ticket."""

    ticket_id: str
    conversation_id: str
    issue: str
    reason: str
    status: str
    created_at: datetime
    resolution: str | None = None
    resolved_at: datetime | None = None


class TicketResolutionRequest(BaseModel):
    """Engineer-reviewed ticket resolution approved for knowledge-base publication."""

    resolution: str = Field(min_length=10, max_length=12000)
    category: str = Field(default="resolved-cases", min_length=2, max_length=80)


class TicketResolutionResponse(BaseModel):
    """Result of resolving a ticket and updating the knowledge base."""

    ticket: TicketResponse
    knowledge_base_file: str
    indexed_chunks: int


class HealthResponse(BaseModel):
    """Liveness and service readiness information."""

    status: str
    vector_index_ready: bool

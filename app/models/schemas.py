from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Client-generated id identifying the conversation")
    message: str = Field(..., min_length=1)


class RetrievedChunkOut(BaseModel):
    title: str
    section: str | None = None
    similarity_score: float


class ChatResponse(BaseModel):
    answer: str
    source: str  # "rag" | "fallback"
    confidence: float
    unverified: bool = Field(
        ..., description="True when this answer came from the fallback LLM and is pending admin review"
    )
    retrieved: list[RetrievedChunkOut] = []


class FeedbackRequest(BaseModel):
    session_id: str
    query: str
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = None


class PendingAnswerOut(BaseModel):
    id: int
    query: str
    answer_text: str
    source: str
    confidence: float
    status: str
    created_at: datetime
    reviewed_by: str | None
    reviewed_at: datetime | None


class ReviewRequest(BaseModel):
    reviewed_by: str = Field(..., description="Admin identifier/username")


class KnowledgeDocumentOut(BaseModel):
    id: int
    title: str
    path: str
    chunk_count: int
    source_type: str
    last_updated: datetime


class HealthResponse(BaseModel):
    status: str
    app: str
    env: str
    database: str
    vector_store: str

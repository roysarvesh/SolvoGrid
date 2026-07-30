from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_agent_orchestrator
from app.domain.entities import AnswerSource
from app.domain.exceptions import LLMGenerationError
from app.models.schemas import ChatRequest, ChatResponse, RetrievedChunkOut
from app.services.agent_orchestrator import AgentOrchestrator

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    orchestrator: AgentOrchestrator = Depends(get_agent_orchestrator),
) -> ChatResponse:
    try:
        answer = await orchestrator.handle_query(request.session_id, request.message)
    except LLMGenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return ChatResponse(
        answer=answer.text,
        source=answer.source.value,
        confidence=answer.confidence,
        unverified=answer.source == AnswerSource.FALLBACK,
        retrieved=[
            RetrievedChunkOut(
                title=c.metadata.title,
                section=c.metadata.section,
                similarity_score=c.similarity_score,
            )
            for c in answer.retrieved_chunks
        ],
    )

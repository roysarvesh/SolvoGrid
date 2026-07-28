"""Support-agent HTTP endpoints."""
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.dependencies import get_agent, get_knowledge_base, get_repository
from app.core.config import get_settings
from app.db.repositories import SupportRepository
from app.models.schemas import ChatRequest, ChatResponse, FeedbackRequest, HealthResponse, SourceCitation, TicketCreateRequest, TicketResolutionRequest, TicketResolutionResponse, TicketResponse
from app.services.case_publisher import ResolvedCasePublisher
from app.services.agent import SupportAgent
from app.services.rag import KnowledgeBaseService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["support"])
ALLOWED_EXTENSIONS = {".md", ".txt", ".pdf", ".docx"}


@router.get("/health", response_model=HealthResponse)
async def health(knowledge_base: KnowledgeBaseService = Depends(get_knowledge_base)) -> HealthResponse:
    """Report service availability without calling the model."""
    return HealthResponse(status="ok", vector_index_ready=knowledge_base.ready)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, agent: SupportAgent = Depends(get_agent), repository: SupportRepository = Depends(get_repository)) -> ChatResponse:
    """Run one grounded support-agent turn and persist its outcome."""
    conversation_id = repository.ensure_conversation(request.conversation_id)
    repository.add_message(conversation_id, "user", request.message)
    try:
        state = agent.run(request.message, repository.get_history(conversation_id))
    except RuntimeError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
    confidence = float(state.get("confidence", 0))
    sources = [SourceCitation(source=Path(str(item["source"])).name, excerpt=str(item["content"])[:280], score=float(item["score"])) for item in state.get("documents", [])]
    if state.get("intent") == "unrelated":
        ticket = repository.create_ticket(conversation_id, request.message, state["escalation_reason"])
        response = ChatResponse(conversation_id=conversation_id, status="unrelated", answer=state["answer"], confidence=confidence, sources=[], ticket_id=ticket.ticket_id)
    elif confidence < get_settings().confidence_threshold:
        ticket = repository.create_ticket(conversation_id, request.message, state.get("escalation_reason", "Confidence below threshold."))
        response = ChatResponse(conversation_id=conversation_id, status="escalated", answer=state["answer"], confidence=confidence, sources=sources, ticket_id=ticket.ticket_id)
    else:
        response = ChatResponse(conversation_id=conversation_id, status="answered", answer=state["answer"], confidence=confidence, sources=sources)
    repository.add_message(conversation_id, "assistant", response.answer)
    logger.info("chat_completed conversation_id=%s status=%s confidence=%.2f", conversation_id, response.status, confidence)
    return response


@router.post("/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def feedback(request: FeedbackRequest, repository: SupportRepository = Depends(get_repository)) -> None:
    """Store user feedback for later support-quality review."""
    repository.ensure_conversation(request.conversation_id)
    repository.add_feedback(request.conversation_id, request.rating, request.comment)


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(request: TicketCreateRequest, repository: SupportRepository = Depends(get_repository)) -> TicketResponse:
    """Create a manual engineering escalation."""
    repository.ensure_conversation(request.conversation_id)
    return repository.create_ticket(request.conversation_id, request.issue, request.reason)


@router.post("/tickets/{ticket_id}/resolve", response_model=TicketResolutionResponse)
async def resolve_ticket(
    ticket_id: str,
    request: TicketResolutionRequest,
    repository: SupportRepository = Depends(get_repository),
    knowledge_base: KnowledgeBaseService = Depends(get_knowledge_base),
) -> TicketResolutionResponse:
    """Publish an engineer-approved resolution and immediately refresh the RAG index."""
    try:
        ticket = repository.resolve_ticket(ticket_id, request.resolution)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    publisher = ResolvedCasePublisher(get_settings().knowledge_base_path)
    case_file = publisher.publish(ticket, request.category)
    try:
        chunks = knowledge_base.build_from_directory(get_settings().knowledge_base_path)
    except Exception as error:
        logger.exception("knowledge_base_publication_failed ticket_id=%s", ticket_id)
        raise HTTPException(status_code=503, detail="Resolution was saved, but the knowledge-base index refresh failed. Retry this endpoint.") from error
    repository.mark_ticket_published(ticket_id)
    logger.info("resolved_ticket_published ticket_id=%s file=%s", ticket_id, case_file)
    return TicketResolutionResponse(ticket=ticket, knowledge_base_file=str(case_file), indexed_chunks=chunks)


@router.post("/upload-documents")
async def upload_documents(files: list[UploadFile] = File(...), knowledge_base: KnowledgeBaseService = Depends(get_knowledge_base)) -> dict[str, int]:
    """Store approved documentation locally and rebuild the authoritative FAISS index."""
    settings = get_settings()
    settings.knowledge_base_path.mkdir(parents=True, exist_ok=True)
    for file in files:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix or 'unknown'}")
        destination = settings.knowledge_base_path / Path(file.filename or "document").name
        contents = await file.read()
        if len(contents) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Each document must be 10 MB or smaller.")
        destination.write_bytes(contents)
    chunks = knowledge_base.build_from_directory(settings.knowledge_base_path)
    return {"indexed_chunks": chunks}

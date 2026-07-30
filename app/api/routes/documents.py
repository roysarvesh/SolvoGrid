import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.api.dependencies import get_knowledge_updater
from app.core.config import Settings, get_settings
from app.domain.exceptions import DocumentLoadError
from app.models.schemas import KnowledgeDocumentOut
from app.services.knowledge_updater import KnowledgeUpdater

router = APIRouter(prefix="/documents", tags=["documents"])

_ALLOWED_SUFFIXES = {".md", ".markdown", ".pdf", ".docx", ".html", ".htm"}


@router.post("/upload", response_model=KnowledgeDocumentOut)
async def upload_document(
    file: UploadFile,
    updater: KnowledgeUpdater = Depends(get_knowledge_updater),
    settings: Settings = Depends(get_settings),
) -> KnowledgeDocumentOut:
    suffix = Path(file.filename).suffix.lower()
    if suffix not in _ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    settings.knowledge_base_dir.mkdir(parents=True, exist_ok=True)
    destination = settings.knowledge_base_dir / file.filename
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        meta = updater.ingest_document(destination)
    except DocumentLoadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return KnowledgeDocumentOut(
        id=meta.id,
        title=meta.title,
        path=meta.path,
        chunk_count=meta.chunk_count,
        source_type=meta.source_type,
        last_updated=meta.last_updated,
    )

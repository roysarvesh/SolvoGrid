from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import get_vector_store
from app.core.config import Settings, get_settings
from app.db.database import get_db
from app.domain.interfaces.vector_store import VectorStore
from app.models.schemas import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health(
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
    vector_store: VectorStore = Depends(get_vector_store),
) -> HealthResponse:
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        db_status = f"error: {exc}"

    vector_status = "ok"
    try:
        vector_store.query([0.0] * 384, top_k=1)
    except Exception as exc:  # noqa: BLE001
        vector_status = f"error: {exc}"

    return HealthResponse(
        status="ok" if db_status == "ok" and vector_status == "ok" else "degraded",
        app=settings.app_name,
        env=settings.app_env,
        database=db_status,
        vector_store=vector_status,
    )

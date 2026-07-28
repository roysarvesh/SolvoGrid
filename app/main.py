"""Application entry point for uvicorn app.main:app --reload."""
from fastapi import FastAPI

from app.api.router import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.database import initialize_database

settings = get_settings()
configure_logging(settings.log_level)
initialize_database(settings.database_path)

app = FastAPI(title="Third AI Agentic Support", version="1.0.0")
app.include_router(router)

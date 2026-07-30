"""
Application entrypoint.

Uses the "app factory" pattern (a `create_app()` function instead of a bare
module-level `app = FastAPI()`) so that:
  1. Tests can call `create_app()` multiple times with different settings
     overrides, instead of importing one shared global instance.
  2. Startup order is explicit and controlled: logging is configured before
     anything else runs, so even import-time errors in later modules log
     correctly.

Run with:
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.database import init_db

configure_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        version="0.1.0",
    )

    @app.on_event("startup")
    def _on_startup() -> None:
        init_db()
        logger.info("app_startup", extra={"app_env": settings.app_env, "debug": settings.debug})

    app.include_router(api_router)

    return app


app = create_app()

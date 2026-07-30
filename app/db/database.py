"""SQLite engine and session management via SQLAlchemy 2.0 style."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings
from pathlib import Path

class Base(DeclarativeBase):
    """Declarative base class every ORM model inherits from."""


def _build_engine():
    settings = get_settings()

    db_path = settings.sqlite_db_path.resolve()
    db_url = f"sqlite:///{db_path}"

    print("DATABASE URL:", db_url)
    print("DATABASE FILE:", db_path)
    print("ABSOLUTE PATH:", db_path)
    print("PARENT EXISTS:", db_path.parent.exists())
    print("FILE EXISTS:", db_path.exists())

    return create_engine(
        db_url,
        connect_args={"check_same_thread": False},
    )

engine = _build_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

def init_db() -> None:
    """Create all tables if they don't exist. Called once at app startup.
    For a real production system this would be replaced by Alembic migrations;
    create_all() is intentionally simple for this stage of the project."""
    from app.db import models  # noqa: F401  (ensures models are registered on Base)

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields a request-scoped session, always closed after."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

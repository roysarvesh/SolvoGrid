"""Structured logging setup."""
import logging


def configure_logging(level: str) -> None:
    """Configure application logging once at process startup."""
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

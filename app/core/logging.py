"""
Structured logging setup.

Every log line is emitted as a single JSON object so it can be shipped to
any log aggregator (CloudWatch, Datadog, ELK, etc.) and filtered/queried by
field, rather than grepped as free text. This directly supports the
"log everything" requirement: question, retrieved docs, similarity score,
latency, model used, confidence, feedback, and errors should all show up as
structured fields on log records, not string-concatenated messages.
"""

import logging
import sys
from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings

# Reserved attributes on Python's LogRecord — anything else set on a record
# (via the `extra={...}` kwarg on a logger call) is treated as a custom field
# and included in the JSON output. This is what lets call sites do:
#   logger.info("retrieval_complete", extra={"similarity_score": 0.82, ...})
_RESERVED_LOG_RECORD_ATTRS = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
    "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
    "created", "msecs", "relativeCreated", "thread", "threadName",
    "processName", "process", "taskName",
}


class JsonFormatter(logging.Formatter):
    """Formats each LogRecord as a single-line JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        import json

        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        # Merge in any custom fields passed via `extra={...}`.
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_RECORD_ATTRS and not key.startswith("_"):
                payload[key] = value

        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """
    Configures the root logger once, at application startup.

    Idempotent: safe to call more than once (e.g. once from main.py, once
    from a test fixture) without producing duplicate log lines, because it
    clears existing handlers before attaching a fresh one.
    """
    settings = get_settings()
    root = logging.getLogger()
    root.setLevel(settings.log_level)

    # Clear any handlers a prior call (or a third-party library) attached,
    # so we don't end up with duplicate JSON lines per log call.
    root.handlers.clear()

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)

    # Third-party libraries (uvicorn, httpx, etc.) are noisy at DEBUG/INFO;
    # keep them at WARNING unless the app itself is in debug mode.
    noisy_loggers = ("httpx", "httpcore", "uvicorn.access")
    for name in noisy_loggers:
        logging.getLogger(name).setLevel(
            logging.DEBUG if settings.debug else logging.WARNING
        )


def get_logger(name: str) -> logging.Logger:
    """
    Returns a module-scoped logger.

    Usage:
        logger = get_logger(__name__)
        logger.info(
            "retrieval_complete",
            extra={"query": query, "top_k": 8, "latency_ms": 142.3},
        )
    """
    return logging.getLogger(name)

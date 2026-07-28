"""Repository implementations for conversations, tickets, and feedback."""
import sqlite3
import uuid
from datetime import UTC, datetime

from app.models.schemas import TicketResponse


def utc_now() -> str:
    """Return a stable, timezone-aware timestamp."""
    return datetime.now(UTC).isoformat()


class SupportRepository:
    """Single SQLite repository for all support-agent persistence."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def ensure_conversation(self, conversation_id: str | None = None) -> str:
        """Create a conversation when needed and return its identifier."""
        identifier = conversation_id or str(uuid.uuid4())
        now = utc_now()
        self._connection.execute(
            "INSERT OR IGNORE INTO conversations (id, created_at, updated_at) VALUES (?, ?, ?)",
            (identifier, now, now),
        )
        self._connection.commit()
        return identifier

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        """Persist one user or assistant message."""
        now = utc_now()
        self._connection.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, now),
        )
        self._connection.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))
        self._connection.commit()

    def get_history(self, conversation_id: str, limit: int = 8) -> list[dict[str, str]]:
        """Return recent conversation messages in chronological order."""
        rows = self._connection.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def create_ticket(self, conversation_id: str, issue: str, reason: str) -> TicketResponse:
        """Create an open technical-engineering escalation ticket."""
        ticket_id = f"TE-{uuid.uuid4().hex[:10].upper()}"
        created_at = datetime.now(UTC)
        self._connection.execute(
            "INSERT INTO tickets (id, conversation_id, issue, reason, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ticket_id, conversation_id, issue, reason, "open", created_at.isoformat()),
        )
        self._connection.commit()
        return TicketResponse(ticket_id=ticket_id, conversation_id=conversation_id, issue=issue, reason=reason, status="open", created_at=created_at)

    def resolve_ticket(self, ticket_id: str, resolution: str) -> TicketResponse:
        """Persist an engineer-approved resolution for a ticket."""
        resolved_at = datetime.now(UTC)
        cursor = self._connection.execute(
            "UPDATE tickets SET status = ?, resolution = ?, resolved_at = ? WHERE id = ?",
            ("resolved", resolution, resolved_at.isoformat(), ticket_id),
        )
        if cursor.rowcount != 1:
            self._connection.rollback()
            raise KeyError(f"Ticket {ticket_id} was not found.")
        self._connection.commit()
        row = self._connection.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return self._ticket_from_row(row)

    def mark_ticket_published(self, ticket_id: str) -> None:
        """Record successful publication of a resolution to the knowledge base."""
        self._connection.execute("UPDATE tickets SET knowledge_published_at = ? WHERE id = ?", (utc_now(), ticket_id))
        self._connection.commit()

    @staticmethod
    def _ticket_from_row(row: sqlite3.Row) -> TicketResponse:
        """Map a SQLite ticket row into its API schema."""
        return TicketResponse(
            ticket_id=row["id"], conversation_id=row["conversation_id"], issue=row["issue"],
            reason=row["reason"], status=row["status"], created_at=datetime.fromisoformat(row["created_at"]),
            resolution=row["resolution"], resolved_at=datetime.fromisoformat(row["resolved_at"]) if row["resolved_at"] else None,
        )

    def add_feedback(self, conversation_id: str, rating: str, comment: str | None) -> None:
        """Persist feedback without mutating prior messages."""
        self._connection.execute(
            "INSERT INTO feedback (conversation_id, rating, comment, created_at) VALUES (?, ?, ?, ?)",
            (conversation_id, rating, comment, utc_now()),
        )
        self._connection.commit()

"""Publishing engineer-approved ticket resolutions into the knowledge base."""
from pathlib import Path

from app.models.schemas import TicketResponse


class ResolvedCasePublisher:
    """Writes a structured, traceable resolved case as Markdown."""

    def __init__(self, knowledge_base_path: Path) -> None:
        self._knowledge_base_path = knowledge_base_path

    def publish(self, ticket: TicketResponse, category: str) -> Path:
        """Create or replace the authoritative Markdown case for a resolved ticket."""
        safe_category = "".join(character if character.isalnum() or character in {"-", "_"} else "-" for character in category.lower()).strip("-") or "resolved-cases"
        directory = self._knowledge_base_path / safe_category
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / f"{ticket.ticket_id.lower()}.md"
        destination.write_text(
            f"# Resolved case: {ticket.ticket_id}\n\n"
            f"## Reported issue\n{ticket.issue}\n\n"
            f"## Escalation reason\n{ticket.reason}\n\n"
            f"## Engineer-approved resolution\n{ticket.resolution}\n\n"
            f"## Metadata\n- Ticket: {ticket.ticket_id}\n- Resolved at: {ticket.resolved_at.isoformat() if ticket.resolved_at else 'unknown'}\n- Status: resolved\n",
            encoding="utf-8",
        )
        return destination

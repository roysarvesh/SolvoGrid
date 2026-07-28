"""Tests for publishing engineer-approved support cases."""
from datetime import UTC, datetime

from app.models.schemas import TicketResponse
from app.services.case_publisher import ResolvedCasePublisher


def test_publisher_creates_grounding_document(tmp_path):
    ticket = TicketResponse(
        ticket_id="TE-ABC123", conversation_id="conversation", issue="Search timed out", reason="Confidence low",
        status="resolved", created_at=datetime.now(UTC), resolution="Increase the connector timeout to 60 seconds.", resolved_at=datetime.now(UTC),
    )
    file = ResolvedCasePublisher(tmp_path).publish(ticket, "Incident Cases")

    assert file.name == "te-abc123.md"
    assert "Engineer-approved resolution" in file.read_text(encoding="utf-8")

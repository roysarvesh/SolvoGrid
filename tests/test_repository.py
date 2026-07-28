"""SQLite persistence tests."""
from app.db.database import get_connection, initialize_database
from app.db.repositories import SupportRepository


def test_repository_persists_messages_ticket_and_feedback(tmp_path):
    database = tmp_path / "support.db"
    initialize_database(database)
    repository = SupportRepository(get_connection(database))
    conversation_id = repository.ensure_conversation()
    repository.add_message(conversation_id, "user", "Search is unavailable")
    repository.add_feedback(conversation_id, "helpful", "Solved it")
    ticket = repository.create_ticket(conversation_id, "Search unavailable", "Index status needs review")
    resolved = repository.resolve_ticket(ticket.ticket_id, "The engineer rebuilt the failed index.")
    repository.mark_ticket_published(ticket.ticket_id)

    assert repository.get_history(conversation_id) == [{"role": "user", "content": "Search is unavailable"}]
    assert ticket.ticket_id.startswith("TE-")
    assert resolved.status == "resolved"
    assert resolved.resolution == "The engineer rebuilt the failed index."

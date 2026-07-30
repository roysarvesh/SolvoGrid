from app.db.repositories.conversation_repo import ConversationRepository
from app.domain.entities import ChatMessage, MessageRole


class MemoryService:
    """Reads/writes conversation turns and enforces the context-window limit
    (memory_max_turns from Settings), so the prompt builder never has to
    think about trimming — it just gets an already-bounded list."""

    def __init__(self, repo: ConversationRepository, max_turns: int) -> None:
        self._repo = repo
        self._max_turns = max_turns

    def get_recent_turns(self, session_id: str) -> list[ChatMessage]:
        return self._repo.get_recent(session_id, limit=self._max_turns)

    def record_turn(self, session_id: str, role: MessageRole, content: str) -> None:
        self._repo.add_message(ChatMessage(session_id=session_id, role=role, content=content))

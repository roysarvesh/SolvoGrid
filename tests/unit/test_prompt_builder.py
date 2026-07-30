from app.domain.entities import ChatMessage, ChunkMetadata, MessageRole, RetrievedChunk
from app.services.prompt_builder import PromptBuilder


def test_build_includes_context_and_question():
    builder = PromptBuilder()
    chunk = RetrievedChunk(
        chunk_id="c1",
        content="Reset your password from Settings > Security.",
        metadata=ChunkMetadata(document_id="d1", title="Account Guide", section="Security"),
        similarity_score=0.9,
    )

    system_prompt, user_prompt = builder.build("How do I reset my password?", [chunk], [])

    assert "CONTEXT" in system_prompt
    assert "Reset your password" in user_prompt
    assert "Account Guide" in user_prompt
    assert "How do I reset my password?" in user_prompt


def test_build_with_no_chunks_signals_missing_context():
    builder = PromptBuilder()
    _, user_prompt = builder.build("some question", [], [])
    assert "no relevant documents found" in user_prompt


def test_build_includes_conversation_history():
    builder = PromptBuilder()
    history = [ChatMessage(session_id="s1", role=MessageRole.USER, content="earlier question")]
    _, user_prompt = builder.build("follow up", [], history)
    assert "earlier question" in user_prompt

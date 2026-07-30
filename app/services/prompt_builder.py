from app.domain.entities import ChatMessage, RetrievedChunk

_SYSTEM_PROMPT = (
    "You are a support assistant. Answer ONLY using the CONTEXT provided "
    "below. If the context does not contain the answer, say exactly: "
    "\"I don't have enough information to answer that.\" "
    "Do not use outside knowledge. Do not make anything up. "
    "Be concise and cite which section of the context you used when relevant."
)


class PromptBuilder:
    """Assembles the final prompt sent to the LLM: system instructions +
    retrieved context + recent conversation memory + the new question.
    Kept as pure string formatting — no I/O, fully unit-testable."""

    def build(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        memory: list[ChatMessage],
    ) -> tuple[str, str]:
        """Returns (system_prompt, user_prompt)."""
        context_block = self._format_context(chunks)
        history_block = self._format_history(memory)

        user_prompt_parts = []
        if history_block:
            user_prompt_parts.append(f"Conversation so far:\n{history_block}")
        user_prompt_parts.append(f"Context:\n{context_block}")
        user_prompt_parts.append(f"Question: {query}")

        return _SYSTEM_PROMPT, "\n\n".join(user_prompt_parts)

    @staticmethod
    def _format_context(chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return "(no relevant documents found)"
        parts = []
        for i, chunk in enumerate(chunks, start=1):
            section = f" / {chunk.metadata.section}" if chunk.metadata.section else ""
            parts.append(f"[{i}] ({chunk.metadata.title}{section})\n{chunk.content}")
        return "\n\n".join(parts)

    @staticmethod
    def _format_history(memory: list[ChatMessage]) -> str:
        if not memory:
            return ""
        return "\n".join(f"{m.role.value}: {m.content}" for m in memory)

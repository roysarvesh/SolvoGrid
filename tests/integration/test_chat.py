from app.domain.entities import ChunkMetadata, RetrievedChunk


def test_chat_high_confidence_returns_rag_answer(client, fake_vector_store, fake_primary_llm):
    # Seed the fake vector store with a high-similarity chunk so retrieval
    # produces something, and configure the primary LLM's canned response.
    fake_vector_store._canned_results = [
        RetrievedChunk(
            chunk_id="c1",
            content="To reset your password, go to Settings > Security > Reset Password.",
            metadata=ChunkMetadata(document_id="d1", title="Account Guide"),
            similarity_score=0.95,
        )
    ]
    fake_primary_llm._canned_response = "Go to Settings > Security > Reset Password."

    response = client.post(
        "/chat", json={"session_id": "s1", "message": "How do I reset my password?"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "rag"
    assert body["unverified"] is False
    assert body["confidence"] >= 0.75


def test_chat_low_confidence_falls_back_and_flags_unverified(
    client, fake_vector_store, fake_primary_llm, fake_fallback_llm
):
    # No canned results => empty retrieval => confidence scorer returns 0.0
    fake_vector_store._canned_results = []
    fake_primary_llm._canned_response = "I don't have enough information to answer that."
    fake_fallback_llm._canned_response = "Here's a best-effort answer from the fallback model."

    response = client.post(
        "/chat", json={"session_id": "s2", "message": "What's our refund policy for enterprise?"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "fallback"
    assert body["unverified"] is True
    assert body["answer"] == "Here's a best-effort answer from the fallback model."


def test_chat_admin_queue_receives_low_confidence_answer(
    client, fake_vector_store, fake_primary_llm, fake_fallback_llm
):
    fake_vector_store._canned_results = []
    fake_primary_llm._canned_response = "I don't have enough information to answer that."
    fake_fallback_llm._canned_response = "Fallback answer for admin review."

    client.post("/chat", json={"session_id": "s3", "message": "Some uncovered topic"})

    pending_response = client.get("/admin/pending")
    assert pending_response.status_code == 200
    pending_items = pending_response.json()
    assert any(p["answer_text"] == "Fallback answer for admin review." for p in pending_items)

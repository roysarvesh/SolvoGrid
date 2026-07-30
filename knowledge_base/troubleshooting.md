# Troubleshooting

## The chat endpoint returns a 503 error

This means both the primary model (Ollama) and the fallback model
(HuggingFace) failed to generate a response.

1. Confirm Ollama is running: `ollama list` should show `qwen2.5:7b` in the
   installed models.
2. Confirm `OLLAMA_HOST` in `.env` matches where Ollama is actually listening
   (default `http://localhost:11434`).
3. Confirm `HUGGINGFACE_API_TOKEN` is set and valid if the fallback path is
   being exercised.

## Answers are always low-confidence

Low confidence usually means the knowledge base doesn't contain content
relevant to the question. Upload the relevant documentation via
`/documents/upload`, or approve a fallback answer through the admin review
queue so it becomes part of the trusted knowledge base.

## The vector store seems empty after restart

Check that `CHROMA_PERSIST_DIR` points to a writable, persistent directory
and hasn't been deleted between runs.

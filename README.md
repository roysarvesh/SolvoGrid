# Third Eye AI — Enterprise Support Agent

A production-oriented RAG support agent built with FastAPI, Ollama (Qwen2.5),
ChromaDB, and a HuggingFace fallback — following Clean Architecture.

## Architecture

```
app/
├── main.py              # FastAPI app factory
├── core/                 # config, logging (framework glue, no business logic)
├── domain/                # entities + interfaces — zero third-party imports
├── services/              # orchestration: intent, retrieval, rerank, prompt,
│                           # confidence scoring, memory, knowledge updates
├── infrastructure/        # concrete implementations of domain interfaces:
│                           # Ollama, HuggingFace, ChromaDB, bge embeddings,
│                           # document loaders (md/pdf/docx/html)
├── db/                    # SQLAlchemy models + repositories (SQLite)
├── api/                   # routes + dependency injection wiring
└── models/                 # Pydantic request/response DTOs
```

`app/domain` never imports a third-party library. Only `app/infrastructure`
and `app/api/dependencies.py` are allowed to construct concrete clients
(ChromaDB, Ollama, HuggingFace). Swapping any of these — a different vector
DB, a different local model — means changing one file in `infrastructure/`
and its one binding in `dependencies.py`.

## Pipeline

```
User Query → Memory → Intent Detection → Vector Search (ChromaDB)
→ Rerank → Prompt Build → Qwen2.5 (Ollama) → Confidence Score
    ├─ confidence ≥ threshold → return, log
    └─ confidence < threshold → HuggingFace fallback → return (flagged
       "unverified") → queued in pending_answers for admin review
                              │
                    Admin approves via /admin/pending/{id}/approve
                              │
              Written to knowledge_base/resolved-cases/, re-chunked,
                    re-embedded, upserted into ChromaDB
                              │
                 Future users get it directly from RAG
```

The knowledge base is **never** updated automatically. Only an explicit
admin approval call writes a fallback-generated answer into the trusted
knowledge base.

## Setup

1. Python 3.11+ virtual environment.
2. `pip install -r requirements.txt`
3. `cp .env.example .env` and adjust as needed.
4. Install and run [Ollama](https://ollama.com), then `ollama pull qwen2.5:7b`.
5. Get a HuggingFace API token (used only as fallback) and set
   `HUGGINGFACE_API_TOKEN` in `.env`.
6. Start the server:
   ```
   uvicorn app.main:app --reload
   ```
7. On first request, the app auto-creates SQLite tables (`init_db()` runs at
   startup) and the ChromaDB persistence directory. The knowledge base is
   *empty* until you ingest documents — either upload files via
   `POST /documents/upload`, or write a small ingestion script that loops
   over `knowledge_base/*.md` calling `KnowledgeUpdater.ingest_document`.

Swagger UI: `http://127.0.0.1:8000/docs`

## Endpoints

- `POST /chat` — ask a question, get a grounded (or flagged-fallback) answer.
- `POST /feedback` — submit a rating for a prior answer.
- `GET /admin/pending` — list fallback answers awaiting review.
- `POST /admin/pending/{id}/approve` — approve → knowledge base updated.
- `POST /admin/pending/{id}/reject` — discard.
- `POST /documents/upload` — directly ingest a trusted document (md/pdf/docx/html).
- `GET /health` — DB + vector store connectivity check.

## Testing

```
pytest
```

Tests never require a running Ollama server, a HuggingFace token, or a
downloaded embedding model — `tests/fakes.py` provides fake implementations
of every domain interface, wired in via FastAPI's `dependency_overrides` in
`tests/conftest.py`. Unit tests cover chunking, confidence scoring,
reranking, and prompt building in isolation; integration tests exercise the
full `/chat`, `/health`, and `/admin/pending` flow end-to-end against the
fakes.

## Known simplifications (documented, not hidden)

- **Confidence scoring** is a heuristic (average retrieval similarity +
  self-abstention detection), not a trained model. Swappable once enough
  `feedback` table data exists to train one.
- **Reranking** is lexical-overlap + vector-similarity blending, not a
  cross-encoder. The `Reranker` interface makes swapping in a cross-encoder
  a contained change.
- **Intent detection** uses the primary LLM itself for a cheap classification
  call rather than a dedicated small classifier — reasonable at this scale,
  worth revisiting if latency becomes a concern.

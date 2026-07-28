# Third AI Agentic Support Backend

Production-oriented FastAPI service for grounded technical support. It uses Gemini, LangGraph, FAISS, and SQLite. There is no frontend requirement.

## Safety model

- The agent determines whether a question is about Third AI before retrieval.
- It answers only from the top five retrieved knowledge-base chunks.
- Gemini must mark an answer as supported, then score its support confidence.
- Scores below 85%, unavailable documentation, and unrelated questions automatically create an open engineering ticket.

## Setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
4. Build the initial index by uploading documents to `POST /upload-documents`, or run the service and upload the included `knowledge_base` files.
5. Start: `uvicorn app.main:app --reload`.

Swagger UI is available at `http://127.0.0.1:8000/docs`.

## Endpoints

- `POST /chat` — agentic, grounded support response.
- `POST /feedback` — user quality signal.
- `POST /tickets` — manual engineering escalation.
- `POST /tickets/{ticket_id}/resolve` — engineer-approved resolution; writes a knowledge-base case and rebuilds FAISS.
- `POST /upload-documents` — Markdown, TXT, PDF, and DOCX ingestion.
- `GET /health` — service and index readiness.

## Test

Run `pytest` after installing dependencies. Tests use fake model and retrieval services, so no Gemini key or external request is required.

## Automatic knowledge-base learning

When a ticket is resolved, a technical engineer submits the verified fix to `POST /tickets/{ticket_id}/resolve`. The service saves the resolution in SQLite, creates a traceable Markdown case in `knowledge_base/resolved-cases/`, and rebuilds the FAISS index. This is deliberately an engineer-review step: unresolved or user-supplied reports are never automatically treated as trusted knowledge.

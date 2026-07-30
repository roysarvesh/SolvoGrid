# API Guide

## POST /chat

Send a support question and receive a grounded answer.

Request body:
```json
{ "session_id": "abc123", "message": "How do I reset my password?" }
```

Response includes `source` (`rag` or `fallback`), `confidence`, and
`unverified` (true when the answer is pending admin review).

## POST /feedback

Submit a 1-5 rating and optional comment for a prior answer.

## POST /documents/upload

Admin-only in practice: upload a Markdown, PDF, DOCX, or HTML file to add it
directly to the trusted knowledge base.

## GET /admin/pending

List answers awaiting admin review.

## POST /admin/pending/{id}/approve

Approve a pending answer. This writes it into the knowledge base as a
resolved case, re-embeds it, and makes it available to future users via
RAG directly.

## POST /admin/pending/{id}/reject

Discard a pending answer without adding it to the knowledge base.

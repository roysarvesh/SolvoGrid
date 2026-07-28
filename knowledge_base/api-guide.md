# Third AI API Guide

All REST endpoints are versioned under `/v1` and require `Authorization: Bearer <service-token>`. Service tokens are created in Admin > API Tokens. Tokens are shown only once and must be stored in an approved secret manager.

## Search

`POST /v1/search` accepts `workspace_id`, `query`, and an optional `limit` from 1 to 20. The default limit is 5. A successful response returns `results`, each with `document_id`, `title`, `snippet`, and `source_url`.

Use `401` for missing or invalid tokens, `403` when the token lacks workspace access, and `429` when the per-token rate limit is exceeded. The default API rate limit is 60 requests per minute per token.

## Index status

`GET /v1/workspaces/{workspace_id}/index-status` returns `ready`, `syncing`, or `failed`. Search may return partial results while the index status is `syncing`.

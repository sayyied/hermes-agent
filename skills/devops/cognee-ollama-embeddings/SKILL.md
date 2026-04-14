---
name: cognee-ollama-embeddings
description: Configure Cognee API to use Ollama for embeddings via OpenAI-compatible endpoint
version: 1.0
triggers:
  - cognee embedding ollama
  - cognee tiktoken error
  - nomic-embed-text tokenizer
---

# Cognee + Ollama Embeddings

## Problem

Cognee's health check uses `tiktoken` to validate the embedding model name. Ollama model names like `nomic-embed-text` or `nomic-embed-text:latest` are NOT valid tiktoken model names, causing:

```
KeyError: 'Could not automatically map nomic-embed-text to a tokeniser.'
```

This error occurs during `get_vector_engine()` initialization, not during actual embedding — so even `MOCK_EMBEDDING=true` doesn't help.

## ⚠️ WARNING: Partial Workaround Only

The approach below makes the health check pass, but **data insertion will fail** because Ollama doesn't actually have a model called `text-embedding-3-small`. The health check validates the model name via tiktoken without calling Ollama, but actual embedding calls send the model name to Ollama which rejects it.

**As of April 2026, there is no clean config-only fix for Cognee 0.5.8 + Ollama embeddings.** The tiktoken validation happens at engine initialization and cannot be bypassed via environment variables.

**Recommended alternative:** Use **Supermemory** instead (`hermes memory setup` → select "supermemory"). It's a native Hermes memory provider that replaces Cognee entirely with zero embedding/tokenizer configuration. See the [Hermes memory providers docs](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory-providers#supermemory).

---

## Partial Workaround (health check only)

Use `openai_compatible` provider with a tiktoken-valid model name, pointing to Ollama's OpenAI-compatible API.

### Environment Variables (cognee.env)

```env
EMBEDDING_PROVIDER=openai_compatible
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_ENDPOINT=http://localhost:11434/v1
EMBEDDING_DIMENSIONS=768
EMBEDDING_API_KEY=ollama
```

### What This Fixes

- Health check passes (`/health` returns `"status":"ready"`)
- Authentication and API endpoints work

### What Still Breaks

- `POST /api/v1/add` fails with Internal Server Error — Ollama doesn't have `text-embedding-3-small`
- Vector DB operations fail at embedding time

### Prerequisites

- Ollama running with an embedding model: `ollama pull nomic-embed-text`
- Ollama's OpenAI-compatible API available at `http://localhost:11434/v1`

### Verification

```bash
# Check Cognee health
curl -s http://localhost:8000/health
# Should return: {"status":"ready","health":"healthy","version":"0.5.8"}

# Test Ollama embeddings directly
curl -s http://localhost:11434/v1/embeddings \
  -d '{"model":"nomic-embed-text","input":"test"}'
```

## Pitfalls

- **Don't use `ollama` provider** — Cognee's OllamaEmbeddingEngine uses HuggingFaceTokenizer which may fail to download
- **Don't use `:latest` tag** in model name — tiktoken chokes on it
- **`MOCK_EMBEDDING=true`** doesn't prevent the tiktoken error at initialization time
- **Port 8000 conflicts** — kill old Cognee processes before restarting: `sudo fuser -k 8000/tcp`

## Related Skills

- `cognee-external-db-setup` — PostgreSQL connection config
- `cognee-openrouter-setup` — LLM provider config

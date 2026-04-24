---
name: cognee-docker-setup
title: Cognee Setup with External PostgreSQL/Neo4j
description: Configure Cognee to connect to external PostgreSQL and Neo4j databases (native recommended, Docker legacy)
version: 2.0.0
trigger: when setting up Cognee with external PostgreSQL/Neo4j databases
category: devops
tags: [cognee, postgresql, neo4j, knowledge-graph, systemd]
---

# Cognee Setup with External Databases

## ⚠️ DOCKER APPROACH BROKEN FOR COGNEE 0.5.8+

The Docker container's hardcoded `entrypoint.sh` runs alembic migrations that hang with external PostgreSQL. The entrypoint cannot be overridden (--entrypoint flag ignored). **Use native install instead.**

## Recommended: Native Install + Systemd

```bash
# Install in hermes-agent venv
source ~/.hermes/hermes-agent/venv/bin/activate
pip install cognee[postgres] gunicorn
```

Create systemd service `/etc/systemd/system/cognee-api.service`:

```ini
[Unit]
Description=Cognee API Server
After=network.target hermes-postgres.service
Wants=hermes-postgres.service

[Service]
Type=simple
User=tcf
WorkingDirectory=/home/tcf/.hermes/hermes-agent/venv/lib/python3.11/site-packages
EnvironmentFile=/home/tcf/.hermes/cognee.env
ExecStart=/home/tcf/.hermes/hermes-agent/venv/bin/python -m gunicorn -w 1 -k uvicorn.workers.UvicornWorker -t 30000 --bind=0.0.0.0:8000 --log-level info cognee.api.client:app
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

NOTE: Uses gunicorn with uvicorn worker (not `python -m cognee.api.main`). Cognee takes 30-60s to fully start (loading embedding model). Give it time after restart.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cognee-api.service
```

## Actual Container Ports (verified April 2026)

- PostgreSQL: host `localhost:8432` → container `5432`
- Neo4j HTTP: host `localhost:7475` → container `7474`
- Neo4j Bolt: host `localhost:7688` → container `7687`
- Neo4j password: `password` (not `hermesneo4j`)
- Cognee API: runs natively on host port `8000` (NOT in Docker)

## Environment File (`~/.hermes/cognee.env`)

### Relational DB (PostgreSQL)
```
DB_PROVIDER=postgres
DB_HOST=localhost
DB_PORT=8432
DB_USERNAME=hermes_memory
DB_PASSWORD=<password>
DB_NAME=cognee
```

### LLM (OpenRouter)
```
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_ENDPOINT=https://openrouter.ai/api/v1
LLM_API_KEY=<key>
```

### Embeddings (Ollama)
```
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text:latest
EMBEDDING_ENDPOINT=http://localhost:11434/api/embed
EMBEDDING_DIMENSIONS=768
HUGGINGFACE_TOKENIZER=bert-base-uncased    # REQUIRED — Cognee loads HF tokenizer even for Ollama
```

### Other
```
VECTOR_DB_PROVIDER=lancedb
ENABLE_BACKEND_ACCESS_CONTROL=false
```

⚠️ **HUGGINGFACE_TOKENIZER is required** — Cognee 0.5.8's OllamaEmbeddingEngine loads a HuggingFace tokenizer for token counting. Without this env var, it defaults to None and crashes trying to load `google-bert/bert-base-uncased` from HuggingFace.

## Known Pitfalls

- **DO NOT use `DB_PROVIDER=postgresql`** — code checks for `postgres` exactly. Wrong value silently falls back to SQLite.
- **DO NOT use `DATABASE_URL`** — Cognee uses separate `DB_HOST`, `DB_PORT`, etc.
- **Docker entrypoint can't be overridden** — `--entrypoint` flag is ignored by cognee/cognee:latest image.
- **Migrations fail silently** — if env vars are wrong, Cognee falls back to SQLite and runs migrations there.
- **Create the `cognee` database first** in PostgreSQL before connecting.
- **UFW blocks container-to-host** — use Docker bridge IPs (172.17.0.x) not localhost.

## Cognee Credentials & Token Refresh

Cognee requires authentication. Register a user first:

```bash
# Register
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"hermes@local.ai","password":"<password>"}'

# Login (returns JWT)
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=hermes@local.ai&password=<password>" \
  -H "Content-Type: application/x-www-form-urlencoded"
```

Save credentials to `~/.hermes/.cognee_credentials`:
```
EMAIL=hermes@local.ai
PASSWORD=<password>
```

Token auto-refresh is handled by `~/.hermes/custom/cognee_integration/token_manager.py`. It checks JWT expiry and re-logins automatically when token has <5 min remaining.

## User-Level vs System-Level Systemd

- **User-level** (`~/.config/systemd/user/`): manages The Seven agents, PostgreSQL, Neo4j. No sudo needed.
- **System-level** (`/etc/systemd/system/`): manages Cognee API only.
- **DO NOT create both** for the same service — they conflict over bot tokens / ports.
- `loginctl enable-linger tcf` ensures user services start at boot.

## Verification

```bash
# Check API
curl -s http://localhost:8000/docs

# Check PostgreSQL tables
docker exec <postgres> psql -U hermes_memory -d cognee -c "\dt"

# Check service status
systemctl status cognee-api.service
```

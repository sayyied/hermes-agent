---
name: honcho-self-hosted-setup
title: Honcho Self-Hosted Setup for Hermes Agent
description: Replace Cognee with self-hosted Honcho memory backend — PostgreSQL pgvector + Redis + Deriver
version: 1.0.0
trigger: when setting up or troubleshooting Honcho self-hosted as a Hermes memory provider
category: devops
tags: [honcho, memory, postgresql, pgvector, redis, docker, hermes]
---

# Honcho Self-Hosted Setup for Hermes Agent

## Overview

Honcho replaces Cognee as the cross-session memory layer. Data stays local (PostgreSQL + Redis on your machine). Only LLM inference calls go out.

Two repos needed:
- **Config repo**: `git clone https://github.com/elkimek/honcho-self-hosted.git ~/honcho-self-hosted`
- **Upstream Honcho**: `git clone --depth 1 https://github.com/plastic-labs/honcho.git ~/honcho`

Setup script copies configs INTO the honcho directory:
```bash
cp ~/honcho-self-hosted/docker-compose.yml ~/honcho/
cp ~/honcho-self-hosted/config.toml ~/honcho/
cp ~/honcho-self-hosted/env.example ~/honcho/.env
```

## Port Conflicts (CRITICAL)

Default ports 5432, 6379, 8000 are likely occupied on a Hermes system. Must remap:

**docker-compose.yml changes:**
- PostgreSQL: `127.0.0.1:5433:5432` (native Postgres on 5432)
- Redis: `127.0.0.1:6380:6379` (native Redis on 6379)
- API: `8001:8000` (Cognee/orphaned processes on 8000)

The docker-compose.yml in `honcho-self-hosted` may be corrupted (truncated environment block). Rewrite it cleanly if `docker compose up` fails with YAML parse errors.

## Cognee Cleanup (MUST DO FIRST)

Cognee respawns from multiple sources — kill ALL of them:

1. **Systemd service**: `systemctl --user disable --now hermes-cognee.service && systemctl --user mask hermes-cognee.service`
2. **Orphaned gunicorn processes** (PPID=1): `kill -9 $(lsof -ti :8000)` — may need to repeat, they respawn fast
3. **Cron job**: `sudo rm /etc/cron.d/memory-layer-sync` — the old OpenClaw memory sync cron starts Cognee every 30 min
4. **Docker containers**: `docker stop hermes-postgres hermes-neo4j && docker rm hermes-postgres hermes-neo4j`
5. **Volumes**: `docker volume rm hermes_postgres_data hermes_neo4j_data`

Check Cognee data before nuking: `docker exec hermes-postgres psql -U hermes_memory -d cognee -c "SELECT 'nodes', count(*) FROM nodes UNION ALL SELECT 'edges', count(*) FROM edges;"` — in our case it was all empty (27 tables, 0 rows).

## LLM Provider Configuration

### Using OpenRouter for All Inference (verified working April 2026)

**⚠️ Kimi API (`api.kimi.com`) does NOT work** — all endpoints return 404 for chat completions and model listing. `sk-kimi-*` keys authenticate but no model names work (`kimi`, `moonshot-v1-128k`, `kimi-latest`, `kimi-k2`, `moonshot-v1-8k` all return NotFoundError). The API path `/v1/models` also returns 404. **Do not use Kimi for Honcho.**

**⚠️ EMBEDDING_PROVIDER must be "openrouter"** — The `embedding_client.py` hardcodes model names per provider (`text-embedding-3-small` for openai/openrouter, `gemini-embedding-001` for gemini). There is NO "ollama" provider type. Using `EMBEDDING_PROVIDER = "ollama"` will fail validation. Use "openrouter" with `DIMENSIONS = 1536`.

**.env file** (`~/honcho/.env`) — use REAL keys, not `***` placeholders:
```
# All providers route through OpenRouter
LLM_VLLM_API_KEY=<your-openrouter-key>
LLM_VLLM_BASE_URL=https://openrouter.ai/api/v1
LLM_OPENAI_COMPATIBLE_API_KEY=<your-openrouter-key>
OPENAI_COMPATIBLE_BASE_URL=https://openrouter.ai/api/v1
LLM_OPENAI_API_KEY=<your-openrouter-key>
DB_CONNECTION_URI=postgresql+psycopg://honcho:honcho@database:5432/honcho
```

**config.toml changes:**
- All `MODEL = "z-ai/glm-*"` or `MODEL = "x-ai/grok-*"` → `MODEL = "openai/gpt-4o-mini"`
- All `BACKUP_MODEL = "*"` → `BACKUP_MODEL = "openai/gpt-4o-mini"`
- Summary: `PROVIDER = "custom"` and `MODEL = "google/gemini-2.5-flash-lite"` (cheaper)
- `EMBEDDING_PROVIDER = "openrouter"` (NOT "ollama" — Honcho doesn't support it as a provider type)
- `EMBEDDING_BASE_URL = "https://openrouter.ai/api/v1"`
- `DIMENSIONS = 1536` (text-embedding-3-small via OpenRouter, NOT 768)
- `DEFAULT_MAX_TOKENS = 4096` (was `***` which breaks TOML parsing!)
- `THINKING_BUDGET_TOKENS = 1` (OpenRouter doesn't support Anthropic thinking)

### ⚠️ Critical: `***` placeholders in config.toml break everything

Honcho's config loader (`src/config.py` via `tomllib`) fails silently on invalid TOML values like `DEFAULT_MAX_TOKENS=***`. The API will start using defaults (which map to "google" provider) instead of your config. **Replace ALL `***` values with real numbers before building the Docker image.**

### ⚠️ Critical: config.toml is baked into Docker image at build time

The Dockerfile line `COPY --chown=app:app config.toml* /app/` copies config.toml into the image. **Any config change requires rebuilding:**
```bash
cd ~/honcho && docker compose build --no-cache api deriver
```

### ⚠️ Critical: docker-compose.yml password must match

The `POSTGRES_PASSWORD` in docker-compose.yml must match the password in `DB_CONNECTION_URI`. If the file has `POSTGRES_PASSWORD=***` (placeholder), it's literally three asterisks. Set it to match: `POSTGRES_PASSWORD=honcho` and `postgresql+psycopg://honcho:honcho@database:5432/honcho`.

### Known Issue: `ValueError: Missing client for Summary: google`

This error means config.toml failed to parse (usually `***` placeholder) so all providers fell back to defaults. Fix the config.toml, rebuild the image, and restart.

## Docker Startup

**docker-compose.yml must include a separate `deriver` service** (the original config only had api/database/redis):
```yaml
  deriver:
    image: honcho-api
    entrypoint: ["/app/.venv/bin/python", "-m", "src.deriver"]
    depends_on:
      database:
        condition: service_healthy
      redis:
        condition: service_healthy
    env_file:
      - .env
    environment:
      - DB_CONNECTION_URI=postgresql+psycopg://honcho:honcho@database:5432/honcho
      - CACHE_URL=redis://redis:6379/0?suppress=true
      - CACHE_ENABLED=true
    restart: unless-stopped
```

The entrypoint is `python -m src.deriver` (NOT `src.deriver.agent.worker` — CLAUDE.md is outdated).

**⚠️ The API port is 8001, not 8000** (Cognee/orphaned processes occupy 8000):
```yaml
    ports:
      - "8001:8000"
```

```bash
cd ~/honcho
# Fresh start (recommended if config changed):
docker compose down && docker volume rm honcho_pgdata
docker compose build --no-cache    # Rebuild if config.toml changed
docker compose up -d

# Wait for database healthcheck, then API startup (~15-20s for migrations)
sleep 20

# Verify API responds
curl -s http://localhost:8001/openapi.json | head -c 100
# Should show: "Honcho API" not "Cognee API"

# Check Deriver is processing
docker compose logs deriver --tail 5
```

## Hermes Configuration

**~/.honcho/config.json** (update baseUrl for port 8001):
```json
{
  "enabled": true,
  "baseUrl": "http://localhost:8001",
  "workspace": "hermes",
  "aiPeer": "hermes",
  "memoryMode": "hybrid",
  "writeFrequency": "async",
  "dialecticReasoningLevel": "low",
  "recallMode": "hybrid",
  "hosts": {
    "hermes": {
      "enabled": true,
      "workspace": "hermes",
      "aiPeer": "hermes"
    }
  }
}
```

Then:
```bash
hermes config set memory.provider honcho
hermes gateway restart
```

## Architecture

```
Hermes Agent ──► localhost:8001 (Honcho API)
                      │
                      ├── PostgreSQL pgvector (port 5433, Docker)
                      ├── Redis cache (port 6380, Docker)
                      │
                      └── Deriver worker (separate container)
                              │
                              └── OpenRouter (gpt-4o-mini, gemini-2.5-flash-lite, text-embedding-3-small)
```

**4 Docker containers**: api, deriver, database, redis

Honcho works WITH built-in memory (MEMORY.md/USER.md) — it's additive, not a replacement.

## Verification

```bash
# Check all 4 containers healthy
docker compose -f ~/honcho/docker-compose.yml ps
# api, deriver, database (healthy), redis (healthy)

# Check API is Honcho (NOT Cognee)
curl -s http://localhost:8001/openapi.json | head -c 100
# Should show: "Honcho API" — if "Cognee API", an orphaned process is still on 8000/8001

# Check providers loaded correctly (run inside API container)
docker exec honcho-api-1 python3 -c "
from src.utils.clients import CLIENTS, SELECTED_PROVIDERS
print('Clients:', list(CLIENTS.keys()))
print('Providers:', SELECTED_PROVIDERS)
"
# Should show: Clients: ['openai', 'custom', 'vllm'] — NOT missing 'google'

# Quick API test
curl -s -X POST http://localhost:8001/v3/workspaces -H "Content-Type: application/json" -d '{"name": "test"}'
# Should return workspace JSON

# Check Hermes config
grep "provider:" ~/.hermes/config.yaml
# Should show: provider: honcho
```

## Troubleshooting (Encountered April 2026)

### "ValueError: Missing client for Summary: google"
- **Cause**: config.toml has invalid values (usually `***` placeholders) causing TOML parse failure. All providers fall back to defaults (google/gemini).
- **Fix**: Replace ALL `***` with real values in config.toml. Rebuild: `docker compose build --no-cache api deriver`

### "Failed to bind host port 0.0.0.0:8000"
- **Cause**: Cognee orphaned gunicorn process respawning (PPID=1) or systemd service auto-restarting.
- **Fix**: `kill -9 $(lsof -ti :8000)` — may need to repeat. Disable systemd: `systemctl --user mask hermes-cognee.service`. Remove cron: `sudo rm /etc/cron.d/memory-layer-sync`

### "password authentication failed for user 'honcho'"
- **Cause**: POSTGRES_PASSWORD in docker-compose.yml doesn't match DB_CONNECTION_URI password. Placeholder `***` is literally three asterisks.
- **Fix**: Set both to same value: `POSTGRES_PASSWORD=honcho` and `postgresql://honcho:honcho@...`. Then: `docker compose down && docker volume rm honcho_pgdata && docker compose up -d`

### "Failed to resolve host 'database'"
- **Cause**: API container not on same Docker network as database container.
- **Fix**: `docker compose down && docker compose up -d` — forces recreation on correct network.

### API returns "Cognee API" instead of "Honcho API"
- **Cause**: An orphaned Cognee process is serving on the port before Honcho starts.
- **Fix**: Kill Cognee, then restart Honcho.

### Kimi API returns 404
- **Cause**: `api.kimi.com/v1` endpoint doesn't work with `sk-kimi-*` keys. Model names unknown.
- **Fix**: Don't use Kimi. Use OpenRouter instead.

### Deriver not processing queue (QueueManager.initialize() hangs)
- **Symptoms**: Container shows "Up" but "unhealthy". Logs stop after "ReconcilerScheduler started with 2 tasks". `active_queue_sessions` table is empty. Work units stay `processed = false` in `queue` table. Zero DB connections from deriver process.
- **Debug**: `docker exec honcho-database-1 psql -U honcho -d honcho -c "SELECT COUNT(*) FROM queue WHERE processed = false"` shows items but `SELECT COUNT(*) FROM active_queue_sessions` is 0.
- **Root cause**: `QueueManager.initialize()` appears to hang during startup. The reconciler scheduler tasks (`sync_vectors`, `cleanup_queue`) may be blocking the polling loop from starting.
- **Status**: Under investigation. The Deriver CAN connect to the database (`psycopg.AsyncConnection.connect` works), but the queue manager never enters its polling loop. May be related to the vector store initialization or embedding client startup.

## Memory Overflow Integration (Cognee → Honcho)

The memory tool (`tools/memory_tool.py`) has an overflow mechanism that moves oldest entries out of MEMORY.md/USER.md when they hit 90% capacity. The original code was hardcoded to Cognee. It must be replaced with Honcho API calls.

### Required Changes in `memory_tool.py`

1. **Rename method**: `_try_overflow_to_cognee()` → `_try_overflow_to_honcho()`
2. **Remove Cognee imports**: Delete `from cognee_integration.router import HybridMemoryRouter`
3. **Use requests to POST to Honcho API**:

```python
def _try_overflow_to_honcho(self, target: str) -> bool:
    try:
        import requests
        entries = self._entries_for(target)
        if len(entries) <= 1:
            return False

        overflow_entry = entries[0]
        remaining = entries[1:]

        honcho_url = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
        workspace_id = "memory_overflow"
        session_id = f"overflow_{target}"
        peer_id = "hermes_memory"

        # Ensure session exists (idempotent)
        requests.post(f"{honcho_url}/v3/workspaces/{workspace_id}/sessions",
                       json={"id": session_id}, timeout=5)

        # Store entry as message
        r = requests.post(
            f"{honcho_url}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
            json={"messages": [{
                "role": "user",
                "peer_id": peer_id,
                "content": f"[MEMORY.{target.upper()}.md overflow] {overflow_entry}",
            }]},
            timeout=10,
        )

        if r.status_code == 201:
            self._set_entries(target, remaining)
            self.save_to_disk(target)
            # Log success...
            return True
        return False
    except:
        return False
```

4. **Update call site**: Change `self._try_overflow_to_cognee(target)` → `self._try_overflow_to_honcho(target)`
5. **Update threshold**: Change `0.94` → `0.90` (user requirement: catch edge cases earlier)
6. **Update comments**: "overflow to Cognee" → "overflow to Honcho"

### Prerequisites: Create Overflow Workspace

The overflow workspace/peer must exist before overflow triggers:

```bash
# Create workspace
curl -X POST http://localhost:8001/v3/workspaces -d '{"id": "memory_overflow"}'

# Create peer
curl -X POST http://localhost:8001/v3/workspaces/memory_overflow/peers -d '{"id": "hermes_memory", "name": "Hermes Memory System"}'
```

### Honcho API Patterns (learned through errors)

**Creating a message requires ALL of these fields:**
```json
{
  "messages": [{
    "role": "user",
    "peer_id": "hermes_memory",      // REQUIRED — 422 without it
    "content": "the message text"
  }]
}
```

- Single message POST returns 422 — must be `messages` (array)
- Each message object MUST have `peer_id` — 422 "Field required" without it
- Session creation is idempotent — safe to call before every message post
- Search works across workspace: `POST /v3/workspaces/{id}/search` with `{"query": "..."}`

## Cron Monitoring Scripts

Two scripts replace the old Cognee-based monitors:

### Hourly: `~/.hermes/scripts/honcho-monitor-hourly.py`
### Daily: `~/.hermes/scripts/honcho-monitor-daily.py`

Both output raw formatted text (no AI interpretation) via `raw_output: true` cron flag.

### Docker Container Names (CRITICAL)

Docker Compose adds `-1` suffix to container names. The actual running names are:
- `honcho-api-1` (not `honcho-api`)
- `honcho-database-1` (not `honcho-pgvector`)
- `honcho-redis-1` (not `honcho-redis`)
- `honcho-deriver-1` (not `honcho-deriver`)

Using wrong names in `docker exec` or `docker ps --filter` silently returns empty output.

### state.db Schema Notes

The `sessions` table uses `started_at` (REAL, unix timestamp) NOT `created_at`. For 24h queries:
```python
cutoff_ts = (datetime.now() - timedelta(hours=24)).timestamp()
cur.execute("SELECT COUNT(*) FROM sessions WHERE started_at > ?", (cutoff_ts,))
```

### Cron Job Configuration

Set `raw_output: true` in jobs.json for monitoring scripts — this delivers script stdout directly to Telegram without AI interpretation. Without it, the AI agent "helpfully" strips metrics and emojis.

## Troubleshooting (Encountered April 8, 2026)

### Deriver shows "(unhealthy)" but is actually running

**Symptoms**: `docker ps` shows `honcho-deriver-1 ... (unhealthy)`. But logs show active processing (vector reconciliation cycles every ~2 min).

**Cause**: Health check uses `pgrep -f 'src.deriver'` but `pgrep` is NOT installed in the Honcho deriver container (python:3.13-slim-bookworm).

**Fix**: Change health check to read `/proc/1/cmdline` with Python:
```yaml
# docker-compose.yml — deriver service
healthcheck:
  test: ["CMD-SHELL", "python3 -c \"import sys; sys.exit(0 if open('/proc/1/cmdline').read().find('deriver') >= 0 else 1)\""]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 15s
```

**Why PID 1**: The deriver entrypoint IS PID 1 (`/app/.venv/bin/python -m src.deriver`), so `/proc/1/cmdline` reliably shows it.

### Duplicate `deriver:` key in docker-compose.yml

**Symptoms**: `failed to parse docker-compose.yml: yaml: unmarshal errors: mapping key "deriver" already defined at line 65`

**Cause**: Two `deriver:` service definitions exist. Happens when someone copies a deriver block (e.g. to add health check) without removing the original.

**Fix**: `grep -n "deriver:" docker-compose.yml` to find both. Keep only the one with `build:` (not `image: honcho-api`). The one with `build:` is the correct one that uses the project Dockerfile.

### Overflow session name case mismatch

**Symptoms**: Overflow logs show "success" but Honcho API returns 0 messages for `overflow_MEMORY` / `overflow_USER` sessions.

**Cause**: The memory_tool creates sessions with lowercase target: `overflow_memory` and `overflow_user`. But monitoring scripts query `overflow_MEMORY` and `overflow_USER` (uppercase). Case-sensitive API = different sessions.

**Fix**: In monitoring scripts, use lowercase: `overflow_{suffix}` where `suffix in ["memory", "user"]`.

### SQL LIKE substring matching for agent filtering

**Symptoms**: Pattern detection shows identical data for all Seven agents (e.g. 251 calls, same top tool for everyone).

**Cause**: Filtering sessions by agent name using `system_prompt LIKE '%ada%'` matches "S**ayeed**a" because "ada" is a substring. All agents end up matching Sayeeda's sessions.

**Fix**: Use word-boundary matching with multiple patterns:
```python
# BAD — substring match
"system_prompt LIKE ?"  # with param "%ada%" — matches "Sayeeda"

# GOOD — word boundary with explicit contexts
patterns = [
    f"s.system_prompt LIKE 'You are {agent}%'",
    f"s.system_prompt LIKE 'You are {agent},%'",
    f"s.system_prompt LIKE '%\\nYou are {agent}%'",
    f"s.title LIKE '{agent}%'",
    f"s.title LIKE '% {agent}%'",
]
query += " AND (" + " OR ".join(patterns) + ")"
```

This is a general SQLite pitfall — `LIKE` has no concept of word boundaries. Always think about substring collisions when filtering by name.

### Overflow API errors: `column data_1.importance_weight does not exist`

**Symptoms**: Overflow failures every 5 min. Log shows `HTTP 409` with `UndefinedColumnError: column data_1.importance_weight does not exist`.

**Cause**: Honcho's internal schema doesn't have this column. Happens when the Deriver container is running an outdated image or DB migrations didn't complete.

**Fix**: Rebuild and recreate the deriver:
```bash
cd ~/honcho && docker compose up -d --build deriver
```

### Cron monitoring scripts: `raw_output: true` is CRITICAL

Without `raw_output: true` in the cron job config, the AI agent receives the script output and "helpfully" summarizes it — stripping emojis, metrics, and dynamic data. Set it for ALL monitoring scripts.

```json
{
  "name": "honcho-hermes-hourly",
  "raw_output": true,
  ...
}
```

## What It Replaces (Cognee Stack)

| Component | Before (Cognee) | After (Honcho) |
|-----------|-----------------|----------------|
| Knowledge API | Cognee on :8000 | Honcho on :8001 |
| Database | PostgreSQL :8432 + Neo4j :7687 | PostgreSQL pgvector :5433 |
| Cache | None | Redis :6380 |
| Embeddings | tiktoken conflict hell | nomic-embed-text via Ollama |
| Token manager | Custom code | Not needed |
| Containers | 2 (postgres, neo4j) | 3 (api, postgres, redis) |

## For The Seven Agents

Each profile gets its own container tag via `agent_identity` in the provider init. Shared knowledge goes in the primary `hermes` container. Per-agent session isolation tracks which agent handled which conversation.

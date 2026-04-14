---
name: cognee-external-db-setup
title: Connect Cognee Docker container to external PostgreSQL and Neo4j
description: Configure Cognee (v0.5.5 Docker container) to connect to external PostgreSQL and Neo4j databases via host.docker.internal. Discovers correct env vars from Cognee source code.
version: 1.0.0
trigger: when configuring Cognee Docker container with external PostgreSQL/Neo4j databases
category: devops
tags: [cognee, docker, postgresql, neo4j, knowledge-graph]
---

# Cognee External Database Setup

Connect Cognee 0.5.5 Docker container to external PostgreSQL and Neo4j.

## Key Discovery: Correct Environment Variables

Cognee 0.5.5 uses pydantic-settings with specific env var names (NOT the standard `DATABASE_URL` pattern). Discovered by reading source at `/app/cognee/infrastructure/databases/*/config.py`:

### ⚠️ CRITICAL: pydantic-settings reads from `.env` file, NOT `docker run -e` vars
Pydantic-settings's `env_file=".env"` reads from disk in the working directory. The `docker run -e` flag sets env vars in the container's process environment, but **pydantic-settings does NOT automatically read them**. You MUST mount an `.env` file at both `/app/.env` AND `/app/cognee/.env` (because alembic runs from `/app/cognee/`).

### ⚠️ CRITICAL: `host.docker.internal` may NOT work with UFW
If UFW is active with default-deny, container-to-host traffic is blocked. Use **bridge network IPs directly** instead:
```bash
# Get PostgreSQL container IP on bridge network
docker inspect <postgres_container> --format '{{range $k, $v := .NetworkSettings.Networks}}{{$v.IPAddress}}{{end}}'
# e.g. 172.17.0.2
```

### Relational DB — `infrastructure/databases/relational/config.py`
| Env Var | Value |
|---------|-------|
| `DB_PROVIDER` | `postgres` (NOT `postgresql`) |
| `DB_HOST` | bridge network IP (e.g. `172.17.0.2`) |
| `DB_PORT` | `5432` (internal container port, NOT host-mapped port) |
| `DB_USERNAME` | database user |
| `DB_PASSWORD` | database password |
| `DB_NAME` | `cognee` |

### Graph DB (Neo4j) — `infrastructure/databases/graph/config.py`
| Env Var | Value |
|---------|-------|
| `GRAPH_DATABASE_PROVIDER` | `neo4j` |
| `GRAPH_DATABASE_URL` | `bolt://host.docker.internal:7688` |
| `GRAPH_DATABASE_USERNAME` | `neo4j` |
| `GRAPH_DATABASE_PASSWORD` | `<password>` |
| `GRAPH_DATABASE_PORT` | `7688` |

### Graph DB (Neo4j) — Bridge network IPs
| Env Var | Value |
|---------|-------|
| `GRAPH_DATABASE_PROVIDER` | `neo4j` |
| `GRAPH_DATABASE_URL` | `bolt://<bridge_ip>:7687` (e.g. `bolt://172.17.0.4:7687`) |
| `GRAPH_DATABASE_USERNAME` | `neo4j` |
| `GRAPH_DATABASE_PASSWORD` | `<password>` |

### Other Required Vars
- `COGNEE_HOST=0.0.0.0`, `COGNEE_PORT=8000`
- `ENABLE_BACKEND_ACCESS_CONTROL=false`
- `LLM_PROVIDER=openai`, `LLM_ENDPOINT=https://openrouter.ai/api/v1`
- `EMBEDDING_PROVIDER=ollama`, `EMBEDDING_ENDPOINT=http://host.docker.internal:11434/api/embed` (Ollama may need host.docker.internal if it's on the host)

## Setup Steps

1. Create the database:
   ```bash
   docker exec <postgres_container> psql -U <user> -c "CREATE DATABASE cognee;"
   ```

2. Get bridge network IPs:
   ```bash
   PG_IP=$(docker inspect <postgres_container> --format '{{range $k, $v := .NetworkSettings.Networks}}{{$v.IPAddress}}{{end}}')
   NEO4J_IP=$(docker inspect <neo4j_container> --format '{{range $k, $v := .NetworkSettings.Networks}}{{$v.IPAddress}}{{end}}')
   ```

3. Create `.env` file at `~/.hermes/docker/cognee/.env`:
   ```
   DB_PROVIDER=postgres
   DB_HOST=<PG_IP>
   DB_PORT=5432
   DB_USERNAME=<user>
   DB_PASSWORD=<pass>
   DB_NAME=cognee
   GRAPH_DATABASE_PROVIDER=neo4j
   GRAPH_DATABASE_URL=bolt://<NEO4J_IP>:7687
   GRAPH_DATABASE_USERNAME=neo4j
   GRAPH_DATABASE_PASSWORD=<pass>
   LLM_PROVIDER=openai
   LLM_MODEL=gpt-4o-mini
   LLM_ENDPOINT=https://openrouter.ai/api/v1
   LLM_API_KEY=<key>
   EMBEDDING_PROVIDER=ollama
   EMBEDDING_MODEL=nomic-embed-text:latest
   EMBEDDING_ENDPOINT=http://host.docker.internal:11434/api/embed
   EMBEDDING_DIMENSIONS=768
   VECTOR_DB_PROVIDER=lancedb
   ```

4. Run Cognee container with mounted `.env`:
   ```bash
   docker run -d \
     --name hermes-cognee \
     --restart unless-stopped \
     --add-host=host.docker.internal:host-gateway \
     -v ~/.hermes/docker/cognee/.env:/app/cognee/.env:ro \
     -v ~/.hermes/docker/cognee/.env:/app/.env:ro \
     -p 8000:8000 \
     -e COGNEE_HOST=0.0.0.0 \
     -e HTTP_PORT=8000 \
     -e ENABLE_FRONTEND=false \
     -e ENABLE_BACKEND_ACCESS_CONTROL=false \
     -e COGNEE_SKIP_CONNECTION_TEST=true \
     cognee/cognee:latest
   ```

5. Verify connection:
   ```bash
   # In PostgreSQL, should see Cognee tables
   psql -U <user> -d cognee -c "\\dt"
   ```

## Pitfalls

- **DO NOT use `DATABASE_URL` or `VECTOR_DB_URL`** — Cognee reads individual vars like `DB_HOST`, `DB_PORT`, etc.
- **pydantic-settings requires `.env` file on disk** — `docker run -e` vars alone are NOT read. Mount the file at `/app/cognee/.env` AND `/app/.env`.
- **UFW blocks container-to-host traffic** — Do NOT use `host.docker.internal:8432` (host-mapped port). Use bridge network IPs with internal ports (5432, 7687).
- **`DB_PROVIDER=postgres`** — NOT `postgresql`. Source code checks `== \"postgres\"` exactly.
- **Cognee API is port 8000** (not 8081)
- **Alembic migrations may hang** — If migrations already ran (check `alembic_version` table), skip entrypoint by overriding with gunicorn:
  ```bash
  --entrypoint gunicorn
  cognee/cognee:latest -w 1 -k uvicorn.workers.UvicornWorker -t 30000 --bind=0.0.0.0:8000 --log-level info cognee.api.client:app
  ```

### Volume Mount Instability (Docker on Linux)
Volume mounts (`-v`) for `.env` files can cause container crashes on some Docker setups. **Workaround**: copy the file into the container instead:
```bash
docker run -d --name hermes-cognee ... cognee/cognee:latest
docker cp ~/.hermes/docker/cognee/.env hermes-cognee:/app/cognee/.env
docker cp ~/.hermes/docker/cognee/.env hermes-cognee:/app/.env
```
Then start gunicorn via `docker exec`:
```bash
docker exec -d hermes-cognee bash -c "cd /app && exec gunicorn -w 1 -k uvicorn.workers.UvicornWorker -t 30000 --bind=0.0.0.0:8000 --log-level info cognee.api.client:app"
```

### `--entrypoint` Flag Inconsistency
The `--entrypoint` flag sometimes does NOT override the image's hardcoded ENTRYPOINT (`/app/entrypoint.sh`). Verified with `cognee/cognee:latest`. Workaround: build a custom image:
```dockerfile
FROM cognee/cognee:latest
ENTRYPOINT ["gunicorn", "-w", "1", "-k", "uvicorn.workers.UvicornWorker", "-t", "30000", "--bind=0.0.0.0:8000", "--log-level", "info", "cognee.api.client:app"]
```

### Detached Mode Crashes
Cognee container may crash after ~5 seconds in detached mode despite gunicorn working in foreground. Possible causes: signal handling, PID 1 issues. Workaround: use `tail -f /dev/null` as entrypoint + `docker exec` to start gunicorn, or use the custom Dockerfile approach above.

### Testing PostgreSQL Connection From Inside Container
```bash
# Verify env vars are picked up by Pydantic
docker run --rm --entrypoint python3 cognee/cognee:latest -c "
from cognee.infrastructure.databases.relational.config import RelationalConfig
c = RelationalConfig()
print(f'provider={c.db_provider}, host={c.db_host}:{c.db_port}, name={c.db_name}')
"

# Test actual connection
docker run --rm --env-file ~/.hermes/docker/cognee/.env --add-host=host.docker.internal:host-gateway \
  --entrypoint python3 cognee/cognee:latest -c "
import socket
s = socket.socket(); s.settimeout(3)
r = s.connect_ex(('172.17.0.2', 5432))
print(f'PG: {\"OPEN\" if r == 0 else \"CLOSED\"}'
s.close()
"
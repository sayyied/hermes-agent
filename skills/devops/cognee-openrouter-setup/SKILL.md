---
name: cognee-openrouter-setup
title: Cognee with OpenRouter Integration
description: Install and configure Cognee knowledge graph system with OpenRouter LLM and embeddings, replacing Honcho/Hindsight
version: 1.0.0
trigger: when setting up Cognee as primary memory system with OpenRouter
category: devops
tags: [cognee, openrouter, memory, knowledge-graph, postgresql, llm]
---

# Cognee + OpenRouter Integration

Install and configure Cognee as the primary memory system for Hermes Agent, using OpenRouter for LLM and embeddings, with PostgreSQL backend.

## Prerequisites

- PostgreSQL running (port 5432)
- OpenRouter API key
- Python 3.10+
- Git

## Installation Steps

### 1. Clone and Setup Cognee

```bash
cd ~
git clone https://github.com/topoteretes/cognee.git
cd cognee
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Configure Environment

Create `.env` file:

```bash
cd ~/projects/cognee
cat > .env << 'EOF'
# LLM Configuration (OpenRouter)
LLM_PROVIDER=openrouter
LLM_API_KEY=sk-or-v1-YOUR_KEY
LLM_MODEL=openrouter/openai/gpt-4o
LLM_ENDPOINT=https://openrouter.ai/api/v1

# Embedding Configuration (OpenRouter)
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=openai/text-embedding-3-small
EMBEDDING_ENDPOINT=https://openrouter.ai/api/v1
EMBEDDING_API_KEY=sk-or-v1-YOUR_KEY
EMBEDDING_DIMENSIONS=1536

# Vector DB (PGVector via PostgreSQL)
VECTOR_DB_PROVIDER=pgvector
VECTOR_DB_URL=postgresql+psycopg://postgres:postgres@localhost:5432/cognee

# Graph DB (PostgreSQL)
GRAPH_DB_PROVIDER=networkx

# Other settings
HOST=0.0.0.0
NEXT_TELEMETRY_DISABLED=1
EOF
```

### 3. CRITICAL: Patch LiteLLM Embedding Engine

OpenRouter requires specific handling. Patch `LiteLLMEmbeddingEngine.py`:

```bash
cd ~/projects/cognee
source .venv/bin/activate
python3 << 'PATCH'
import os

file_path = "cognee/infrastructure/llm/lite_llm/LiteLLMEmbeddingEngine.py"

with open(file_path, 'r') as f:
    content = f.read()

# Fix 1: Add encoding_format to the litellm call
old_call = '''response = await litellm.aembedding(
                    model=self.llm_config.model,
                    api_key=self.llm_config.api_key,
                    api_base=self.llm_config.endpoint,
                    input=texts,
                )'''

new_call = '''response = await litellm.aembedding(
                    model=self.llm_config.model,
                    api_key=self.llm_config.api_key,
                    api_base=self.llm_config.endpoint,
                    input=texts,
                    encoding_format="float",
                )'''

content = content.replace(old_call, new_call)

# Fix 2: Remove dimensions from litellm call (OpenRouter doesn't support it)
old_dims = '''if self.llm_config.dimensions:
                    embedding_params["dimensions"] = self.llm_config.dimensions'''

content = content.replace(old_dims, "# dimensions removed - OpenRouter doesn't support this parameter")

with open(file_path, 'w') as f:
    f.write(content)

print("Patched LiteLLMEmbeddingEngine.py for OpenRouter compatibility")
PATCH
```

### 4. Initialize Database

```bash
cd ~/projects/cognee
source .venv/bin/activate
python3 -c "
import asyncio
from cognee.shared.utils import setup
asyncio.run(setup()))
"
```

Verify tables created:
```bash
psql -U postgres -d cognee -c "\dt" | wc -l  # Should show ~23 tables
```

### 5. Create Hermes Integration Tools

Create `~/.hermes/hermes-agent/tools/cognee_integration.py` with tools:
- `cognee_add` - Add documents
- `cognee_search` - Search graph
- `cognee_cognify` - Build knowledge graph

Use subprocess to call Cognee's venv (avoids dependency conflicts).

### 6. Register Tools in Hermes

**model_tools.py:**
```python
from hermes_agent.tools import cognee_integration  # Add to imports
```

**toolsets.py:**
```python
_HERMES_CORE_TOOLS = [
    # ... other tools ...
    cognee_integration.cognee_add,
    cognee_integration.cognee_search,
    cognee_integration.cognee_cognify,
]
```

### 7. Disable Old Memory Systems

Comment out in `tools/__init__.py`:
```python
# from . import honcho_tools, hindsight_tools  # DISABLED - using Cognee
```

Remove from `_HERMES_CORE_TOOLS` in toolsets.py:
- honcho_search
- honcho_conclude  
- honcho_context
- hindsight_search
- hindsight_add_trajectory

### 8. Test Integration

```python
# Test add
cognee_add("Test document content", agent_name="sayeeda")

# Test cognify (takes 60-120s)
cognee_cognify(agent_name="sayeeda")

# Test search (takes 60s+)
results = cognee_search("test query", agent_name="sayeeda")
```

## Migration from Honcho/Hindsight

Run migration script to transfer existing data:

```bash
cd ~/.hermes/hermes-agent
python3 scripts/migrate_honcho_to_cognee.py
```

This migrates:
- Honcho conclusions → Cognee documents
- Per-agent namespaces preserved

## Verification

Check graph status:
```bash
psql -U postgres -d cognee -c "SELECT COUNT(*) FROM datapoints;"
psql -U postgres -d cognee -c "SELECT COUNT(*) FROM nodes;"
psql -U postgres -d cognee -c "SELECT COUNT(*) FROM edges;"
```

## Troubleshooting

### Issue: Cognee container starts but API connection refused / crashes on migrations
**Root Cause:** Cognee container has environment variables pointing to `localhost` or `127.0.0.1` for PostgreSQL/Neo4j, but from inside a Docker container, localhost is the container itself, not the host machine. Host port mappings (e.g., `8432:5432`) are only visible from the host, not from other containers.
**Fix:** You must either:
1. Add host.docker.internal as the DB host: `DATABASE_URL=postgresql://hermes_memory:PASSWORD@host.docker.internal:8432/postgres` (requires `--add-host` on Linux: `--add-host=host.docker.internal:host-gateway`)
2. Put Cognee and PostgreSQL on the same Docker network: `docker network connect hermes-memory hermes-cognee`, then use container names: `DATABASE_URL=postgresql://hermes_memory:PASSWORD@hermes-postgres:5432/postgres`
**Verification:** `docker inspect hermes-cognee --format '{{json .Config.Env}}'` — must NOT have localhost/127.0.0.1 for DB connections. Cognee must be on a network shared with PostgreSQL.
**Port check:** Cognee API serves on port 8000 (NOT 8081). Test with: `curl http://localhost:8000/api/v1/knowledge-base/list`

### Issue: Embedding fails with "encoding_format" error
**Fix:** Apply the LiteLLMEmbeddingEngine.py patch (Step 3)

### Issue: Embedding fails with "dimensions" error  
**Fix:** Remove dimensions parameter from litellm call (in patch)

### Issue: Cognify hangs indefinitely
**Check:** LLM_API_KEY is set correctly in .env
**Check:** OpenRouter credits available
**Check:** Network connectivity to openrouter.ai

### Issue: Tools not appearing in Hermes
**Check:** Import added to model_tools.py
**Check:** Tools added to _HERMES_CORE_TOOLS
**Check:** Restart Hermes Agent

## Performance Notes

- **cognee_add**: Fast (<1s), just stores document
- **cognee_cognify**: Slow (60-120s), LLM entity extraction
- **cognee_search**: Slow (60s+), LLM graph traversal

This is normal - Cognee uses LLM for knowledge graph operations.

## Architecture

```
Hermes Agent
    ↓ (subprocess calls)
Cognee (.venv)
    ↓
PostgreSQL (5432)
    ├── PGVector (embeddings)
    └── Native (graph storage)
    ↓
OpenRouter API
    ├── LLM (gpt-4o)
    └── Embeddings (text-embedding-3-small)
```
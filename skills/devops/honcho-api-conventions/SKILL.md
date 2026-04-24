---
name: honcho-api-conventions
description: Honcho self-hosted API conventions — correct endpoints, session management, and common pitfalls. Use when reading/writing data to Honcho PostgreSQL via the REST API.
category: devops
---

# Honcho API Conventions

Self-hosted Honcho API running on port 8001 (container maps 8001→8000).

## Critical: POST for Lists, Not GET

Honcho uses **POST** for list/read endpoints that you'd normally expect to be GET:

| Operation | Method | Endpoint |
|-----------|--------|----------|
| **List messages** | `POST` | `/v3/workspaces/{ws}/sessions/{sid}/messages/list` |
| **Create messages** | `POST` | `/v3/workspaces/{ws}/sessions/{sid}/messages` |
| **Read single message** | `GET` | `/v3/workspaces/{ws}/sessions/{sid}/messages/{msg_id}` |
| **List sessions** | `POST` | `/v3/workspaces/{ws}/sessions/list` |
| **Create session** | `POST` | `/v3/workspaces/{ws}/sessions` |
| **Search messages** | `POST` | `/v3/workspaces/{ws}/sessions/{sid}/search` |

**Common mistake:** Using `GET /messages` returns 405 "Method Not Allowed".
**Common mistake:** Using `GET /messages/list` returns 404 — Honcho treats "list" as a message ID.

## Session Must Exist Before Reading

Always create the session before reading from it:

```python
import requests

HONCHO_URL = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
workspace_id = "learning"
session_id = "reflections_sayeeda"

# 1. Ensure session exists (idempotent — POST is safe to repeat)
requests.post(
    f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions",
    json={"id": session_id},
    timeout=5,
)

# 2. Write messages
requests.post(
    f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
    json={"messages": [{
        "role": "user",
        "peer_id": "hermes_learning",
        "content": json.dumps(data),
        "metadata": {"type": "reflection"}
    }]},
    timeout=10,
)

# 3. Read messages back (POST, not GET!)
r = requests.post(
    f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages/list",
    json={"limit": 100},
    timeout=10,
)
messages = r.json().get("messages", [])
```

## Verified Endpoints (from /openapi.json)

```
POST /v3/workspaces/{workspace_id}/sessions/{session_id}/messages/list
POST /v3/workspaces/{workspace_id}/sessions/{session_id}/messages
POST /v3/workspaces/{workspace_id}/sessions/{session_id}/messages/upload
GET  /v3/workspaces/{workspace_id}/sessions/{session_id}/messages/{message_id}
PUT  /v3/workspaces/{workspace_id}/sessions/{session_id}/messages/{message_id}
POST /v3/workspaces/{workspace_id}/sessions/{session_id}/search
GET  /v3/workspaces/{workspace_id}/sessions/{session_id}/context
GET  /v3/workspaces/{workspace_id}/sessions/{session_id}/summaries
POST /v3/workspaces/{workspace_id}/sessions
POST /v3/workspaces/{workspace_id}/sessions/list
```

## Pitfalls

1. **GET on `/messages` → 405** — Always use POST for listing
2. **GET on `/messages/list` → 404** — "list" is treated as a message ID, use POST
3. **Missing session → 404** — Create session first with POST
4. **Response shape** — `/messages/list` returns `{"messages": [...]}` not a flat array
5. **Docker port** — API is on localhost:8001 (container internal 8000)

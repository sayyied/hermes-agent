---
name: verify-system-from-code
description: When asked about YOUR OWN system (memory layer, learning system, integrations), always read the actual codebase first. Never build assessments from session_search alone — data goes stale fast. Read the Python files, trace the imports, verify what's actually running.
version: 1.0
tags: [investigation, verification, anti-assumption]
triggers: [user asks about system architecture, user asks "does X work with Y", user asks about their own infrastructure]
---

# Verify System From Code

**Trigger:** User asks about how THEIR system works, what's integrated, or whether something would work with their setup.

**Rule:** Read the actual codebase. Don't trust session_search results for current system state.

## Why

Session data goes stale. Components get removed, replaced, or rearchitected between sessions. If you build a comparison or assessment from session history without verifying against code, you risk making claims about components that no longer exist.

**Example failure:** Built a comparison referencing Cognee as part of the hybrid memory layer. Cognee was removed weeks ago. The session_search results (April 2-5) were stale. The user had to correct me.

## Investigation Order

1. **Check what files actually exist:**
   ```bash
   find /home/tcf/.hermes/hermes-agent -name "*.py" | xargs grep -li "keyword"
   ```

2. **Read the source files** — not summaries, not session history. The actual Python.

3. **Trace the integration** — how does it hook into run_agent.py? What's the ABC interface? What gets registered?

4. **Check for removals** — if session history references a component, verify it still exists in the codebase before referencing it.

5. **Only then** form an assessment.

## Red Flags (read the code instead)

- "I remember from a previous session that..."
- "Based on session history, your system uses..."
- Building a comparison from session_search results without code verification
- Referencing a component by name without checking if the import still works

## The Hybrid Memory Layer (current components as of April 2026)

If you need to reference the memory system, these are the actual files:

- `tools/memory_tool.py` — MemoryStore (MEMORY.md + USER.md, Honcho overflow)
- `agent/reflection_engine.py` — Post-task analysis with Gemini Flash Lite
- `agent/behavioral_guardrails.py` — Rule enforcement (hardcoded + learned)
- `agent/thermal_mass.py` — Weighted decay learning signals
- `agent/council_learning_orchestrator.py` — Cross-profile pattern detection
- `agent/learning_hooks.py` — Wires learning into agent loop
- `tools/session_search_tool.py` — Full conversation history search

**Backend:** Honcho (self-hosted PostgreSQL), NOT Cognee. Cognee was removed.

Always verify this list is current before using it.

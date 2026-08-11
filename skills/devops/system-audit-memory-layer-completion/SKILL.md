---
name: system-audit-memory-layer-completion
description: Complete hybrid memory system audit with integrated debugging, fix application, and end-to-end validation — extending beyond discovery to actual system completion
version: 1.0.0
tags:
  - audit
  - debugging
  - integration
  - memory-layer

  - system-maintenance
---

# Systemic Memory Layer Audit & Completion

## Purpose
Complete a full hybrid memory system audit, identify integration gaps, apply fixes, and validate end-to-end operation — not just reporting issues but resolving them.

## When to Use
- Memory layer appears healthy but advanced features (overflow or reflection) may be broken
- After major system migrations (Cognee → Honcho, agent restructuring)

- Debugging UnboundLocalError or other edge-case bugs in production

## Prerequisites
- Access to Hermes agent filesystem (`~/.hermes/`)
- Honcho API running and reachable (`localhost:8001`)
- Python environment with hermes-agent available
- Crontab access for scheduling verification

## Approach

### Phase 1 — Inventory & Connectivity
1. Verify Honcho process state and API endpoints
   ```bash
   docker ps | grep honcho
   curl http://localhost:8001/health
   ```
2. Check auto-overflow cron is scheduled (`*/5 * * * *`)
3. Verify all 7 council profiles have `memories/MEMORY.md`

### Phase 2 — Overflow Mechanism Validation
1. Force low memory limit to trigger overflow in a test
2. Confirm `store.add()` returns `overflow_triggered: True`
3. Check Honcho workspace `memory_overflow` receives POSTed messages
4. **Bug pattern**: `UnboundLocalError: overflow_ok` — ensure `overflow_ok` is initialized before conditional use

### Phase 3 — Council Learning Verification
1. Confirm `CouncilLearningOrchestrator` sync runs (hourly pattern detection cron)
2. Verify it writes to Honcho workspace `learning`, sessions `reflections_<profile>` and `council_patterns`
3. Check cross-profile pattern detection logic matches user's desired threshold (default: 2+ profiles)

## Common Pitfalls
- **Honcho 405 on GET**: Only POST/PUT are supported for messages; GET may be disabled. Use POST writes and accept 201 as success.
- **Overflow triggered but no Honcho writes**: Check `HONCHO_API_URL` environment variable; default is `http://localhost:8001`.
- **Memory bug under pressure**: `overflow_ok` must be initialized before the conditional overflow attempt.

## Verification Checklist
- [ ] `memory_tool.add()` returns `overflow_triggered: True` when >90% full
- [ ] Honcho workspace `memory_overflow` receives messages
- [ ] CouncilLearningOrchestrator stores patterns in Honcho workspace `learning`
- [ ] All 7 profiles contain `memories/MEMORY.md` with valid content

## Post-Audit Actions
- Run integration guardrails: `python -m agent.integration_guardrails`
- Trigger a manual reflection to confirm the retained learning path
- Document any new edge cases discovered in this skill

## Attribution
Based on 2026-04-22 system audit of Hermes agent hybrid memory layer, identifying and fixing:
- UnboundLocalError in overflow path
- Sayeeda profile missing MEMORY.md

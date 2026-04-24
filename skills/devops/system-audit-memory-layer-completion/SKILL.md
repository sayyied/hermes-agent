---
name: system-audit-memory-layer-completion
description: Complete hybrid memory system audit with integrated debugging, fix application, and end-to-end validation — extending beyond discovery to actual system completion
version: 1.0.0
tags:
  - audit
  - debugging
  - integration
  - memory-layer
  - gepa
  - system-maintenance
---

# Systemic Memory Layer Audit & Completion

## Purpose
Complete a full hybrid memory system audit, identify integration gaps, apply fixes, and validate end-to-end operation — not just reporting issues but resolving them.

## When to Use
- Memory layer appears healthy but advanced features (overflow, reflection, GEPA evolution) may be broken
- After major system migrations (Cognee → Honcho, agent restructuring)
- When skill evolution pipeline is queued but never deploys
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

### Phase 3 — Skill Evolution Pipeline Audit
1. Check `learning/evolution_queue/` for queued candidates
2. Verify `learning_hooks.py` calls `queue_skill_for_evolution()`
3. Inspect `gepa_bridge.py`:
   - ✅ `queue_skill_for_evolution()` — matches skills against existing SKILL.md files
   - ✅ `run_evolution_batch()` — calls GEPA, saves to `hermes-agent-self-evolution/output/`
   - ❌ **Missing**: deployment of evolved skills back to active skills directory
4. Check if GEPA output dir exists (`~/hermes-agent-self-evolution/output/`) — if empty, evolution never ran
5. Verify weekly GEPA cron exists; if missing, add: `0 5 * * 0`

### Phase 4 — Deployment Strategy
Skills live in per-profile directories: `~/.hermes/profiles/<profile>/skills/<skill>/SKILL.md`

Deploy evolved skill to **all 7 profiles**:
```python
for profile in ["sayeeda", "ada", "makeda", "amara", "lakshmi", "shifa", "adila"]:
    dst = HERMES_ROOT.parent / "profiles" / profile / "skills" / skill_name / "SKILL.md"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(evolved_content)
```

Add this as `deploy_evolved_skill()` to `gepa_bridge.py` and call it immediately after successful evolution.

### Phase 5 — Council Learning Verification
1. Confirm `CouncilLearningOrchestrator` sync runs (hourly pattern detection cron)
2. Verify it writes to Honcho workspace `learning`, sessions `reflections_<profile>` and `council_patterns`
3. Check cross-profile pattern detection logic matches user's desired threshold (default: 2+ profiles)

## Common Pitfalls
- **Honcho 405 on GET**: Only POST/PUT are supported for messages; GET may be disabled. Use POST writes and accept 201 as success.
- **No skill deployment**: GEPA evolves but never activates — always add deployment step.
- **Overflow triggered but no Honcho writes**: Check `HONCHO_API_URL` environment variable; default is `http://localhost:8001`.
- **Profiles don't see new skill**: Profiles use local skill dirs, not central; must deploy to all 7.
- **Memory bug under pressure**: `overflow_ok` must be initialized before the conditional overflow attempt.

## Verification Checklist
- [ ] `memory_tool.add()` returns `overflow_triggered: True` when >90% full
- [ ] Honcho workspace `memory_overflow` receives messages
- [ ] `queue_skill_for_evolution()` returns non-None entry ID on skill reflection
- [ ] `run_evolution_batch(dry_run=False)` produces output in `~/hermes-agent-self-evolution/output/`
- [ ] Evolved `SKILL.md` appears in all 7 profile skill directories
- [ ] Weekly GEPA cron job present in crontab
- [ ] CouncilLearningOrchestrator stores patterns in Honcho workspace `learning`
- [ ] All 7 profiles contain `memories/MEMORY.md` with valid content

## Post-Audit Actions
- Run integration guardrails: `python -m agent.integration_guardrails`
- Trigger manual reflection to generate a skill candidate
- Manually run one GEPA batch to confirm full pipeline
- Document any new edge cases discovered in this skill

## Attribution
Based on 2026-04-22 system audit of Hermes agent hybrid memory layer, identifying and fixing:
- UnboundLocalError in overflow path
- Missing evolved skill deployment in GEPA bridge
- Absent weekly evolution cron
- Sayeeda profile missing MEMORY.md

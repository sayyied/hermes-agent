---
name: system-audit-memory-layer
description: Comprehensive audit of Hermes memory layer (ALS + overflow + pattern detection + reflection + guardrails + cron health). Identifies blockers, residues, and misalignments after major migrations (e.g., Cognee→Honcho).
---

# Hermes Memory Layer System Audit

## Trigger Conditions
- After major memory backend migration (Cognee → Honcho, etc.)
- When reflection storage appears broken or pattern detector blind
- Before declaring a system "production ready" after core rewrites
- When guardrails appear to be failing or not applied

## Pre-Audit Checklist
- [ ] All services reloaded/restarted post-migration
- [ ] git diff reviewed for accidental leftover references
- [ ] Active code paths identified (which memory_tool.py is loaded by which profile)

## Audit Phases

### Phase 1 — Core Memory & Overflow
**Files**: `tools/memory_tool.py`, `config.yaml`, `overflow_backup/`, `logs/overflow*.log`
- Syntax/import scan (no placeholders, no bare except)
- Overflow threshold logic (≥90% or would-exceed-limit)
- Fallback path: local JSONL directory exists & writable
- Log rotation present (success + failure logs)
- Recent overflow entries show successes, not errors

### Phase 2 — Reflection Engine
**Files**: `agent/reflection_engine.py`
- Verify storage method points to Honcho (not Cognee)
- Test: trigger a reflection; check DB schema compatibility
- **Critical check**: column names match (e.g., `importance_weight` vs `importance`)
- If DB error → all reflections failing → pattern detector starved

### Phase 3 — Pattern Detector
**Files**: `custom/tools/pattern_detector.py`
- Confirm integration target (Honcho workspace/session)
- Verify `_fetch_reflections()` queries correct source
- Runtime check: does it return non-empty when reflections exist?
- If blind → check reflection storage first

### Phase 4 — Integration Guardrails
**Files**: `agent/integration_guardrails.py`, `agent/run_agent.py`
- Run all 14 checks; expect all PASS
- Confirm hooks wired: `on_conversation_complete`, `on_response_generate`
- If any fail → agent behavior compromised

### Phase 5 — Infra Guardrails (Often Missed)
**Files**: `custom/agent/infra_guardrails.py`, cron scripts
- Rules exist (5 hard-coded checks)
- **Application check**: Do cron monitors import and call `get_infra_guardrails().check_report()`?
- Common failure: guardrails defined but never invoked in `hybrid-memory-monitor.py`

### Phase 6 — Cron & Monitoring Health
**Files**: crontab entries, `cron/hybrid-memory-monitor.py`, `cron/hybrid-memory-daily.py`, `cron/memory-stack-monitor.py`, `scripts/honcho-monitor-*.py`

**Critical discovery (2026-04-22):** The `cron/` directory contains **backup files** (e.g., `hybrid-memory-monitor.py.backup.20260329`) while `scripts/` holds the **active** scripts referenced by crontab. If a monitor is missing or broken in `scripts/`, check if it was accidentally deleted and needs restore from `cron/` backup.

**Checklist:**
- Hourly monitor: must include overflow health check (call `check_overflow()`)
- Remove dead Cognee checks (`check_cognee_graph()`, `check_cognee_token()`)
- Ensure `scripts/honcho-monitor-hourly.py` and `honcho-monitor-daily.py` exist and are executable
- Verify crontab entries point to `scripts/honcho-monitor-*.py` (NOT `hybrid-memory-*.py` which are obsolete)
- Verify pattern detector cron uses correct detector (Honcho-based, not old SQL-only)

**Post-Cognee cleanup (empirical):**
- `hybrid-memory-monitor.py` and `hybrid-memory-daily.py` in `scripts/` are **legacy backups** — delete or replace with `honcho-monitor-*` equivalents
- `memory-stack-monitor.py` (in `cron/`) is the comprehensive health check — ensure it's **scheduled** OR its logic merged into hourly
- Monitor script must check **Honcho API on port 8001** (NOT 8000) — port mapping changed
- Monitor must query Honcho DB via `docker exec honcho-database-1 psql` (NOT localhost:5432)
- **Remove Hindsight checks** — Hindsight (port 8888) is optional media generation, not core memory
- **Remove Deriver from critical path** — background processing only; monitor but don't fail on down state

### Phase 7 — Residual Code Scan
**Search patterns**: `cognee`, `Cognee`, `COGNEE`, `cognee_`
- Check: `profiles/*/hermes-agent/tools/memory_tool.py` — may contain old overflow code
- Check: `custom/tools/` — dead bridge modules
- Check: logs, docs, config for lingering references
- Action: unify all memory_tool.py to global version; delete dead files

### Phase 8 — Verification & Documentation
- Import test all core modules (`memory_tool`, `pattern_detector`, `reflection_engine`)
- Run functional overflow trigger; verify both Honcho target AND local fallback written
- Manually store a reflection; confirm DB write (no column errors)
- Check `docs/hybrid-memory-layer.md` reflects current (Honcho-only) design

## Output Report Structure
```
HERMES SYSTEM VERIFICATION REPORT
Date | Agent

Executive Summary (table: PASS/PARTIAL/FAIL per area)
Detailed Findings (per phase above)
Critical Blockers (items that stop the learning loop)
Recommended Next Steps (actionable, prioritized)
Metrics Snapshot (overflow last run, failures, reflection count)
```

## Common Blockers & Fixes

| Blocker | Symptom | Fix |
|---------|---------|-----|
| Reflection DB schema mismatch | `column data_1.importance_weight does not exist` | Update Honcho dataset schema OR rename payload field to match existing column |
| Profile memory_tool divergence | Some agents try to hit Cognee API | Delete/symlink all profile copies to global `tools/memory_tool.py` |
| Infra guardrails not applied | Monitor scripts run without endpoint verification | Add `from custom.agent.infra_guardrails import get_infra_guardrails` and wrap outputs |
| Hourly monitor missing overflow check | No overflow health in hourly report | Replace `check_cognee_graph()` with `check_overflow()` from `memory-stack-monitor.py` |
| Old SQL pattern detector scheduled | Cron runs non-Honcho detector | Switch to Honcho-based detector or decommission old script |
| **Zombie Cognee processes** | gunicorn running on port 8000, service active | Kill processes, `systemctl disable --user hermes-cognee`, delete `~/.cognee_*` |
| **Backup scripts in use** | Monitor crashes with NameError from dead Cognee code | Restore clean version from `cron/*.backup.*` to `scripts/` OR switch to `honcho-monitor-*` |
| **Overflow Ok UnboundLocalError** | `UnboundLocalError: overflow_ok` in `memory_tool.py` line 306 | Initialize `overflow_ok = True` before conditional block; ensures variable always defined |
| **GEPA skills never deployed** | `run_evolution_batch()` succeeds but skills remain in `output/` dir | Add `deploy_evolved_skill()` call after successful evolve; copy to `~/.hermes/skills/<skill>/` and all profile skills dirs |
| **GEPA evolution never scheduled** | Weekly cron was a placeholder (no crontab entry) | Add `0 5 * * 0` cron: `python -m agent.gepa_bridge run_evolution_batch --max-candidates 3` |
| **Main gateway memory location confusion** | Main gateway uses `~/.hermes/memories/MEMORY.md`, not `profiles/sayeeda/` | Verify via `get_memory_dir()` -> `get_hermes_home() / "memories"`; main gateway HERMES_HOME defaults to `~/.hermes` without profile flag |
| **Wrong Honcho port** | "Honcho API not responding on port 8000" | Change all checks to `localhost:8001` (Docker maps 8001→8000) |
| **Wrong DB connection** | `psql: connection to /var/run/postgresql/.s.PGSQL.5432 failed` | Use `docker exec honcho-database-1 psql -U honcho -d honcho` instead of localhost |
| **Hindsight marked critical** | "Hindsight API not responding on port 8888 — critical" | Remove Hindsight from core memory monitors (optional feature) |
| **Overflow log parser bug** | `Could not parse overflow_failures.log: name 'timedelta' is not defined` | Add `from datetime import timedelta` to monitor script |
| **Missing honcho_integration** | `check_honcho_llm()` fails with ImportError | Delete that check — module doesn't exist in active codebase |

## Empirical Findings (2026-04-22 Cleanup)

**Actual failure patterns observed during production Cognee removal:**

1. **Backup script trap**: Crontab pointed to `scripts/hybrid-memory-monitor.py` which was deleted. Restoring from `cron/hybrid-memory-monitor.py.backup.*` reintroduced Cognee code. Solution: use `honcho-monitor-hourly.py` (already correct) instead of reviving broken hybrids.

2. **Port 8000 vs 8001**: Honcho Docker maps host 8001 → container 8000. Old code checked 8000 (host) and failed. Production monitor correctly checks 8001.

3. **Container naming**: Actual names are `honcho-api-1`, `honcho-database-1`, `honcho-redis-1` (Docker Compose suffixes). Scripts checking `hermes-honcho-api` (systemd-style names) fail.

4. **Deriver optional**: `honcho-deriver-1` container processes messages with LLM but failures shouldn't mark memory stack critical. Monitor only.

5. **Hindsight not core**: No `hindsight` database, no container, port 8888 closed. It's a separate media-generation feature, not memory infrastructure.

6. **Overflow log parsing**: `check_overflow()` reads `overflow_failures.log` with `datetime.strptime()` but forgot `timedelta` import → runtime exception. Check imports carefully.

7. **Integration guardrails present but not always invoked**: `honcho-monitor-hourly.py` imports `infra_guardrails` but must explicitly call `get_infra_guardrails().check_report(report)`. Verify call site exists.

8. **Council Learning Sync via Hermes cron, not crontab**: `crontab -l` won't show it; check `~/.hermes/cron/jobs.json` instead.

## Post-Audit Actions
- Update skill if new blocker patterns discovered
- Consolidate memory_tool.py across all active profiles
- Schedule `memory-stack-monitor.py` or merge into hourly
- Document any schema changes required for Honcho datasets
- Verify GEPA deployment logic is present and cron scheduled
- Confirm main gateway memory location: `~/.hermes/memories/MEMORY.md` (not `profiles/sayeeda/`)
- Run manual reflection + GEPA batch to validate end-to-end

**2026-04-22 — Overflow bug fix:** `UnboundLocalError: overflow_ok` in `memory_tool.py:306`. Add `overflow_ok = True` before conditional block (line 250 area). Verified: forced overflow now succeeds and writes to Honcho.

**2026-04-22 — GEPA deployment gap:** `run_evolution_batch()` did not copy evolved skills back into system. Added `deploy_evolved_skill()` function and invoked after successful evolution. Deploys to central `~/.hermes/skills/<skill>/` and all 7 profile skill directories.

**2026-04-22 — GEPA cron scheduling:** Weekly evolution cron was a placeholder. Added crontab entry `0 5 * * 0` to run `python -m agent.gepa_bridge run_evolution_batch --max-candidates 3 >> /home/tcf/.hermes/cron/output/gepa-evolution.log 2>&1`.

**2026-04-22 — Memory file locations clarified:** Main gateway (Sayeeda) uses `~/.hermes/memories/MEMORY.md`. Council profiles use `~/.hermes/profiles/<name>/memories/MEMORY.md`. Both resolve via `get_memory_dir()` → `get_hermes_home() / "memories"`.

**2026-04-22 — Insight-harvest threshold correction:** Optimal `INJECT_THRESHOLD = 0.80` (not 0.70). Harvest should inject while memory is below 80%, allowing continuous learning; auto-overflow still protects at 90%. Fix: `honcho-insight-harvest.py:30`.

**2026-04-22 — Autoheal Honcho port correction:** Autoheal must use `http://localhost:8001/docs` (not 8000). Honcho API container maps 8000→8001 externally. Fix: `memory-stack-autoheal.py:16`.

---
name: hybrid-memory-health-audit
description: Systematic validation and repair of Hermes hybrid memory stack (MEMORY.md/USER.md → Honcho overflow → insight-harvest → deriver → dream). Diagnoses threshold mismatches, port errors, verifies end-to-end data flow.
tags: [hermes, honcho, memory, overflow, validation, debugging]
_version: 1.0
---

## When to Use

Use when:
- Dream metrics missing from hourly/daily monitors
- Insight-harvest skips injections at <90% memory
- Auto-overflow not triggering >90%
- Need to verify all 7 council agents can access Honcho
- Post-migration sanity check (Cognee→Honcho)
- Integration guardrails need re-validation

Do NOT use for single-component checks (use `honcho-feature-investigation`).

---

## Prerequisites

- Docker: honcho-api-1, honcho-database-1, honcho-deriver-1 running
- Cron jobs active: auto-overflow (*/5), honcho-insight-harvest (0 */6), hybrid-memory-monitor (0 *), hybrid-memory-daily (0 0)
- Honcho URL: http://localhost:8001

---

## Phase 1 — Smoke Test (5 min)

1. **Hourly monitor** — dream section present?
   ```bash
   /usr/bin/python3 ~/.hermes/scripts/honcho-monitor-hourly.py
   ```
   Exit 0, shows "💭 DREAM SYSTEM" with collection emojis (✅ ⏱️ 📄).

2. **Daily brief** — dream metrics present?
   ```bash
   /usr/bin/python3 ~/.hermes/cron/hybrid-memory-daily.py
   ```

3. **Deriver health** — queue status JSON:
   ```bash
   curl -s http://localhost:8001/v3/workspaces/hermes/queue/status | python3 -m json.tool
   ```
   Keys: `total_work_units`, `completed_work_units`, `pending_work_units`, `in_progress_work_units`.

4. **Containers up:**
   ```bash
   docker ps --filter "name=honcho" --format "{{.Names}}\t{{.Status}}"
   ```
   Expect: honcho-api-1, honcho-database-1, honcho-redis-1, honcho-deriver-1 all "Up".

### Phase 2 — Threshold & Port Sanity (3 min)

| Component | Expected | Wrong Value Symptom | Fix |
|-----------|----------|-------------------|-----|
| `honcho-insight-harvest.py:30` `INJECT_THRESHOLD` | `0.80` | "Memory above threshold — skipping" at 70-79% | `sed -i 's/INJECT_THRESHOLD = 0.70/INJECT_THRESHOLD = 0.80/' ~/.hermes/scripts/honcho-insight-harvest.py` |
| `memory-stack-autoheal.py:16` Honcho URL | `http://localhost:8001/docs` | 404 errors, cannot reach Honcho API | `sed -i 's|http://localhost:8000/docs|http://localhost:8001/docs|' ~/.hermes/cron/memory-stack-autoheal.py` |
| Monitor `DREAM_THRESHOLD` | `50` | Wrong remaining-doc counts in Collection Status | Add `DREAM_THRESHOLD = 50` near top of both monitor scripts |

### Phase 3 — Data Flow Verification (10 min)

**Step 1: Test insight-harvest injection**
```bash
# Check memory level (<80% allows injection)
MEM_BYTES=$(wc -c < ~/.hermes/memories/MEMORY.md)
echo "MEMORY.md: $((MEM_BYTES * 100 / 2200))%"

/usr/bin/python3 ~/.hermes/scripts/honcho-insight-harvest.py
```
Look for: `"Injected X insights. Memory: N% → M%"`. If "skipping — memory full", fix threshold (Phase 2).

**Step 2: Test overflow reclaim (memory >90%)**
After harvest injection, memory may exceed 90%. Run immediately:
```bash
/usr/bin/python3 ~/.hermes/scripts/auto-overflow.py
```
Expected: `"MEMORY at 94.x% - triggering overflow... ✓ Overflow SUCCESS"`.
Verify Honcho received overflow entries:
```bash
docker exec honcho-database-1 psql -U honcho -d honcho -t -c \
  "SELECT workspace_name, level, COUNT(*) FROM documents \
   WHERE created_at > NOW() - INTERVAL '2 minutes' GROUP BY workspace_name, level;"
```

**Step 3: Verify dream metrics increment**
Re-run hourly monitor; `docs_since` in Collection Status should increase as new docs arrive from deriver.

**Step 4: Deriver work unit flow**
```bash
curl -s http://localhost:8001/v3/workspaces/hermes/queue/status | python3 -c \
  "import sys,json; d=json.load(sys.stdin); print(f"pending:{d['pending_work_units']} in_progress:{d['in_progress_work_units']} completed:{d['completed_work_units']}")"
```
`in_progress` fluctuates 0–4; `completed` trends upward.

### Phase 4 — Council Agent Access (2 min)

All 7 profiles must have `memory_enabled: true`:
```bash
for a in ada adila amara lakshmi makeda shifa sayeeda; do
  grep -q "memory_enabled: true" ~/.hermes/profiles/$a/config.yaml && echo "$a: OK" || echo "$a: MISSING"
done
```

### Phase 5 — Integration Guardrails (1 min)

```bash
cd ~/.hermes/hermes-agent
./venv/bin/python -m agent.integration_guardrails
```
Expected: `14/14 checks passed`. Any 🔴 critical failures block deployment.

---

## Diagnostic Patterns

### Dream metrics show 0/50 for all collections
**Cause:** `get_dream_metrics()` not called or `DREAM_THRESHOLD` undefined.
**Fix:** Copy dream section from `hybrid-memory-monitor.py` lines 364–390 into both monitors.

### Insight harvest "Memory above threshold" at 78%
**Cause:** `INJECT_THRESHOLD = 0.70` (Cognee-era). Honcho needs 0.80.
**Fix:** Change to `INJECT_THRESHOLD = 0.80  # Inject below 80%, overflow at 90%`.

### Autoheal Honcho API 404
**Cause:** Port 8000 hardcoded; container maps host 8001.
**Fix:** Replace `http://localhost:8000/docs` → `http://localhost:8001/docs` in autoheal script.

### Overflow not triggering >90%
**Checklist:**
1. `crontab -l | grep auto-overflow` — schedule `*/5 * * * *` present
2. `tail -5 ~/.hermes/logs/auto-overflow.log` — recent runs exist
3. `wc -c < ~/.hermes/memories/MEMORY.md` — > 1980 bytes (90% of 2200)
4. If no runs: manually trigger `auto-overflow.py` to verify logic

---

## Empirical Findings

**2026-04-22 — Insight-harvest threshold:**
Harvest skipped at 78.6% because `INJECT_THRESHOLD = 0.70`. Lowered to 0.80; now injects below 80% while auto-overflow protects at 90%. Fix: `honcho-insight-harvest.py:30`.

**2026-04-22 — Autoheal port mismatch:**
Autoheal used localhost:8000 but Honcho API maps container 8000 → host 8001. Fixed to 8001 in `memory-stack-autoheal.py:16`.

**2026-04-22 — Dream metrics pre-integrated:**
Both monitors already contain `get_dream_metrics()` implementation. Only verification needed, no code changes.

**2026-04-22 — Reflection flow clarified:**
Reflection is synchronous (in-process, thermal vault deposit), not queued. "Triggering reflection" log refers to immediate execution; dream/summary are async queued tasks.

---

## Validation Checklist

- [ ] Hourly monitor exit 0, dream section with collection status emojis
- [ ] Daily brief exit 0, dream collection summary present
- [ ] `INJECT_THRESHOLD = 0.80` in `honcho-insight-harvest.py`
- [ ] Autoheal uses port 8001 (not 8000)
- [ ] Deriver `/queue/status` returns valid JSON with work unit counts
- [ ] Auto-overflow succeeded recently when memory >90%
- [ ] `overflow.log` has entries within last 24h
- [ ] Integration guardrails: 14/14 passed
- [ ] All 7 council profiles: `memory_enabled: true`
- [ ] Thermal vault non-empty (`~/.hermes/learning/thermal_vault.json` has `_signals` entries)
- [ ] Honcho DB has overflow documents from last hour

---

## Related Skills

- `system-audit-memory-layer` — broader audit including residues, pattern detection, ALS alignment
- `honcho-feature-investigation` — deep-dive for individual subsystems (deriver, dream, summary)
- `two-way-memory-overflow` — conceptual architecture of overflow loop
- `integration-guardrails` — meta-validation of hooks and wiring

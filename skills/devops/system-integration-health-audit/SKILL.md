---
name: system-integration-health-audit
description: Comprehensive post-migration system audit — verify all components after major changes (model switch, dependency removal, architecture shift). Checks wiring, data flow, guardrail enforcement, and cron alignment.
category: devops
version: 1.0
---

# System Integration Health Audit

## When to Use

After any **major system change**:
- New model deployment (e.g. Step 3.5 switch)
- Dependency removal (Cognee → Honcho)
- Architecture migration (SQLite → Postgres)
- Config overhaul (provider switching)
- Guardrail updates

User asks: *"Verify everything is working"* or *"Make sure nothing is broken"*.

## What This Skill Provides

A systematic, layered verification methodology that goes beyond syntax checking — it validates **runtime wiring, data pipeline integrity, and operational health**.

---

## Phase 0: Pre-Audit Setup

```python
from hermes_constants import get_hermes_home
from pathlib import Path

HERMES_HOME = get_hermes_home()
ACTIVE_PATHS = [
    HERMES_HOME / "hermes-agent",
    HERMES_HOME / "custom",
    HERMES_HOME / "profiles" / os.environ.get("HERMES_PROFILE", "sayeeda"),
]
CRON_DIR = HERMES_HOME / "cron"
SCRIPTS_DIR = HERMES_HOME / "scripts"
LOGS_DIR = HERMES_HOME / "logs"
```

---

## Phase 1: Import & Syntax Gate

**Goal:** Verify every core module loads without placeholder errors.

```python
MODULES_TO_LOAD = {
    "memory_tool": "from tools.memory_tool import MemoryStore; MemoryStore()",
    "pattern_detector": "from tools.pattern_detector import get_pattern_detector; get_pattern_detector()",
    "reflection_engine": "from agent.reflection_engine import get_reflection_engine; get_reflection_engine()",
    "infra_guardrails": "from agent.infra_guardrails import get_infra_guardrails; get_infra_guardrails()",
    "integration_guardrails": "from agent.integration_guardrails import run_all_checks; run_all_checks()",
}

for name, code in MODULES_TO_LOAD.items():
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            cwd=str(HERMES_HOME / "hermes-agent"))
    assert result.returncode == 0, f"{name} import failed: {result.stderr[:300]}"
```

**Red flag:** ImportError, ModuleNotFoundError, NameError from placeholder names.

---

## Phase 2: Integration Wiring Check

**Run the built-in guardrail:**

```bash
cd ~/.hermes/hermes-agent
python -m agent.integration_guardrails
```

**Expected:** All critical checks pass:
- `on_conversation_complete` wired into `run_agent.py` (check **call site**, not just definition)
- `on_response_generate` wired into `run_agent.py`
- `learning_hooks.py` exports both hooks
- `reflection_engine.py` has `ReflectionEngine` class
- `behavioral_guardrails.py` has `check_response` and `BUILT_IN_RULES`
- GEPA bridge intact, council sync cron scheduled, `auto_evolve: true`

**If fail:** Inspect `run_agent.py` lines 11225–11275 for the actual `from agent.learning_hooks import ...` calls.

---

## Phase 3: Data Pipeline Health

### 3.1 Overflow System

1. **Read recent overflow log** (`logs/overflow.log`):
   ```python
   lines = (LOGS_DIR / "overflow.log").read_text().splitlines()[-10:]
   assert all("trimmed to 50%" in l for l in lines if "moved" in l), "Overflow format changed"
   ```

2. **Check fallback dir** exists and is writable:
   ```python
   backup = HERMES_HOME / "overflow_backup"
   assert backup.exists() and os.access(backup, os.W_OK), "Overflow backup dir not writable"
   ```

3. **Check overflow failures** (last 1h):
   ```python
   failures = (LOGS_DIR / "overflow_failures.log").read_text().splitlines()
   recent = [l for l in failures if datetime.fromisoformat(l.split("|")[0]) > now - timedelta(hours=1)]
   assert len(recent) == 0, f"{len(recent)} overflow failures in last hour"
   ```

4. **Search for legacy Cognee overflow code** in active paths:
   ```bash
   grep -r "_overflow_to_cognee" ~/.hermes --include="*.py" \
     --exclude-dir=backup* --exclude-dir=site-packages
   ```
   **Expected:** Zero matches in `active_paths`. If found → profile divergence.

### 3.2 Reflection Storage

**Critical check — reflections MUST store successfully:**

1. **Inspect error logs** for `importance_weight` or schema errors:
   ```bash
   grep -i "importance_weight\\|Store failed" ~/.hermes/logs/errors.log | tail -20
   ```

2. **Verify Honcho schema** matches what `reflection_engine.py` sends:
   - Reflection sends: `importance` (float)
   - Honcho expects: check dataset schema column names
   - Mismatch → all reflections rejected with HTTP 409

3. **If mismatch found,** this is a **critical blocker** — no cross-session learning.

4. **Test storage manually** (optional):
   ```python
   from agent.reflection_engine import ReflectionEngine
   # Create a minimal ReflectionResult and call _store_reflection_honcho()
   # Expect True return value
   ```

### 3.3 Pattern Detector Feed

Pattern detector depends on reflections being present.

Check that the session it queries actually has messages:
```bash
# Via curl or Python:
curl -s http://localhost:8001/v3/workspaces/learning/sessions/reflections_<profile>/messages | jq '.messages | length'
```

**If zero:** Reflection storage failure (above) is the root cause.

---

## Phase 4: Cron & Monitor Alignment

### 4.1 List Active Crontab

```bash
crontab -l
```

Verify expected jobs exist:
- Hourly memory health (`hybrid-memory-monitor.py` or `memory-stack-monitor.py`)
- Daily memory brief (`hybrid-memory-daily.py`)
- Auto-overflow every 5min (`auto-overflow.py`)
- Pattern detection every 6h (`pattern-detection-v2.py` or ALS version)

### 4.2 Check Each Cron Script

For each scheduled script:

1. **Does it call the right functions?** Search for:
   - `sweep_overflow()` — should be present in hourly
   - `check_overflow()` — more detailed health
   - `infra_guardrails` — should wrap final report

2. **Remove dead/legacy code:** Scripts may contain `check_cognee_token()` or `check_cognee_graph()`. These should be excised.

3. **Verify structured output:** Hourly should emit JSON (for `memory-stack-reporter.py` to format), not free-text.

### 4.3 Common Misalignment Patterns

| Symptom | Diagnosis | Fix |
|---------|-----------|-----|
| `memory-stack-monitor.py` exists but not in crontab | Richer monitor not scheduled | Add `*/30 * * * * python3 ~/.hermes/cron/memory-stack-monitor.py` OR replace `hybrid-memory-monitor.py` with its logic |
| Hourly script has no overflow check | `check_overflow()` missing from main() | Insert call before JSON output |
| Daily brief checks Cognee token | `check_cognee_token()` present | Delete function and its call site |
| Two different pattern detectors | Both `pattern-detection.py` (ALS) and `pattern-detection-v2.py` (SQLite) run | Decommission the SQLite one; ALS uses Honcho |

---

## Phase 5: Infra Guardrails Enforcement (The "Guardrails Aren't Guarding" Check)

`infra_guardrails.py` defines rules like *no-container-only-health*, *no-static-as-metric*, etc.

**Verification:**
1. Find every script that generates an infrastructure/health report.
2. Confirm it does:
   ```python
   from agent.infra_guardrails import get_infra_guardrails
   guardrails = get_infra_guardrails()
   result = guardrails.check_report(report_text)
   if not result.passed:
       # Append violations to report or abort
   ```
3. If missing → **violation of guardrail policy**. Add immediately.

**Audit result should be:** All report generator scripts pass through `infra_guardrails`.

---

## Phase 6: Profile & Configuration Drift

### 6.1 Profile Divergence

Check if profiles override core tools with stale code:

```bash
for p in ~/.hermes/profiles/*/hermes-agent/tools/memory_tool.py; do
  if grep -q "cognee" "$p"; then
    echo "STALE COGNEE CODE IN PROFILE: $p"
  fi
done
```

**If detected:** Replace profile `memory_tool.py` with symlink to global version, or copy the global version and remove Cognee code.

### 6.2 Environment Consistency

Ensure `HERMES_PROFILE` env var is set system-wide (cron, systemd, interactive shells). Mismatched profiles cause divergent behavior.

---

## Phase 7: Log Forensics (Last 24h)

```python
from datetime import datetime, timedelta

log_files = {
    "overflow": LOGS_DIR / "overflow.log",
    "overflow_failures": LOGS_DIR / "overflow_failures.log",
    "errors": LOGS_DIR / "errors.log",
    "insights": LOGS_DIR / "insight_harvest.log",
}

for name, path in log_files.items():
    if not path.exists():
        continue
    lines = path.read_text().splitlines()
    day_ago = datetime.now() - timedelta(days=1)
    recent = [l for l in lines if datetime.fromisoformat(l.split("|")[0].strip()) > day_ago]
    if recent:
        print(f"\n{name} (last 24h, {len(recent)} lines):")
        for line in recent[-5:]:
            print(" ", line)
```

**Flag:**
- Any `overflow_failures.log` entries in last hour → **critical**
- `importance_weight` or `Store failed` in `errors.log` → **critical**
- Reflection timeouts or retries → **warning**

---

## Phase 8: Schema & API Contract Validation

If reflection or overflow uses an external API (Honcho), check that the **payload keys match the destination schema**.

```python
# Example: reflection_engine sends 'importance' but Honcho expects 'importance_weight'
PAYLOAD_SCHEMA = {
    "reflection_engine": {
        "honcho_endpoint": "/v3/workspaces/learning/sessions/reflections_<profile>/messages",
        "expected_fields": ["profile", "task_summary", "what_went_wrong", "importance_weight", ...],
        "actual_fields_sent": ["profile", "task_summary", "what_went_wrong", "importance", ...],
    }
}
```

**Detect via:**
- HTTP 409 errors mentioning missing columns
- SQLAlchemy `ProgrammingError: column X does not exist`

**Fix:** Align field names OR alter DB schema. Choose whichever is less disruptive.

---

## Phase 9: Synthesis & Report

Compile findings into a structured verdict:

```python
report = {
    "timestamp": datetime.now().isoformat(),
    "imports": {"memory_tool": True, "pattern_detector": True, ...},
    "integration_wiring": {"passed": True, "checks": 14/14},
    "overflow_system": {"status": "healthy", "recent_failures_1h": 0},
    "reflection_storage": {"status": "broken", "error": "importance_weight column missing"},
    "pattern_detector_feed": {"status": "starved", "reason": "zero reflections"},
    "infra_guardrails": {"applied_in": ["memory-stack-reporter"], "missing_from": ["hybrid-memory-monitor"]},
    "cron_alignment": {"issues": ["memory-stack-monitor not scheduled"]},
    "profile_drift": {"profiles_with_cognee": ["ada", "adila", ...]},
    "critical_blockers": ["Reflection storage schema mismatch", "Profile memory_tool divergence"],
}
print(json.dumps(report, indent=2))
```

**Exit code semantics:**
- 0 = all healthy
- 1 = warnings only (degraded but functional)
- 2 = critical failures (blocked learning or data loss risk)

---

## Phase 10: Remediation (Pre-Fix Verification)

Before making any change, answer:
1. **What is the root cause?** (not symptom)
2. **What single change will fix it?**
3. **What verification will confirm the fix?**
4. **What could break?** (rollback plan)

Execute one change → wait for next data point → verify → repeat.

---

## Common Findings & Fixes

| Finding | Root Cause | Fix |
|---------|------------|-----|
| Reflections failing with `importance_weight` | Honcho dataset schema includes `importance_weight`; reflection pays `importance` | Rename field in `reflection_engine._store_reflection_honcho()` OR alter DB column |
| Infra guardrails not applied | Monitor scripts don't import/get/check | Add `from agent.infra_guardrails import get_infra_guardrails` and call `check_report()` |
| Profile memory_tool contains Cognee code | Profile created before Cognee removal; never updated | Overwrite with global version; standardize via symlink |
| Overflow failures spike | Honcho API down or schema changed | Fallback activated (check `overflow_backup/`); root cause: fix Honcho |
| Pattern detector returns empty | No reflections in Honcho | Fix reflection storage first |
| Two pattern detectors scheduled | Migration left old script | Comment out or delete the obsolete one |

---

## Pitfalls & Lessons Learned

1. **Don't trust file existence** — a file can be present but not wired. Verify **call sites**.
2. **Profile divergence** — multiple `profiles/*/tools/memory_tool.py` will drift. Use a single source of truth.
3. **Schema drift** — external DB schemas can evolve; your payloads must match. Check error logs for column mismatches.
4. **Cron drift** — scripts get updated but crontab doesn't. Verify scheduled commands point to the right paths.
5. **Guardrails can exist without enforcement** — the mere presence of `infra_guardrails.py` does nothing unless called.
6. **Backups are noise** — exclude `backup-*` directories from search; they contain old, irrelevant code.
7. **Silent fallback masking failures** — overflow fallback prevents data loss but Honcho failure still needs fixing; don't ignore `overflow_failures.log`.

---

## Post-Audit Actions

After fixes:
1. Re-run **integration_guardrails** → expect 14/14
2. Manually trigger overflow: `echo "test" >> MEMORY.md` → watch `overflow.log`
3. Manually trigger reflection (complete a task) → check Honcho DB for new row
4. Wait for next cron run → verify hourly/daily reports arrive with guardrail-pass status

---

## Related Skills

- `integration-guardrails` — meta-validation of system wiring
- `infra-guardrails` — health claim verification rules
- `cognee-memory-bridge-removal` — excising legacy memory backends
- `self-evolution` — GEPA-based improvement pipeline (depends on reflections working)

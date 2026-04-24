---
name: dependency-decommissioning-hardening
description: Safely remove a dependency from an active system while adding fallbacks, monitoring, and preserving data integrity.
category: devops
---

# Dependency Decommissioning & System Hardening

## When to Use

- Removing a broken/unavailable dependency (library, service, API) from production
- Must maintain data flow and prevent data loss during transition
- Need to add resilience (fallbacks, health monitoring)
- Comprehensive documentation required for future maintainers

---

## Phase 0 — Diagnose Before Touching Anything

**Goal:** Understand actual runtime state.

1. **Identify loaded code**
   - Trace `sys.path` to see which module path is active
   - Check process environment (systemd/cron) for `HERMES_HOME`, profile overrides
   - Verify which code path the gateway uses (e.g., `hermes-agent` vs per-profile copies)

2. **Map data flows**
   - Where does data go when dependency works?
   - Where does it go when dependency fails?
   - Are there existing fallbacks? Are they functional?

3. **Audit dependency health**
   - API health endpoint status
   - Authentication validity (token expiry)
   - Recent error logs (last 24–48h)
   - Last successful operation timestamp

4. **Inventory references**
   ```bash
   # Search active code only (exclude venv, backups)
   grep -r "dependency_name" ~/.hermes/hermes-agent/ --include="*.py"
   grep -r "dependency_name" ~/.hermes/profiles/*/hermes-agent/ --include="*.py"
   # Also check: config.yaml, cron directory, systemd units, credentials files
   ```

5. **Document findings** in a migration plan *before* any changes.

---

## Phase 1 — Backup (No Deletions)

Create a timestamped backup directory *outside* the working tree.

```bash
BACKUP_DIR=~/backup/pre-decommission-$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP_DIR"
```

Copy critical state:
- Log files (especially overflow/failure logs)
- Core memory files (`MEMORY.md`, `USER.md`)
- Configuration (`config.yaml`)
- Any data the dependency manages (if accessible)
- Full tarball of hermes home for rollback

Validate backups: spot-check a few files are readable.

---

## Phase 2 — Remove Dependency from Code Paths

### Stop systemd units

```bash
systemctl --user disable --now <service>.service
# Remove unit file from user/systemd directory
rm ~/.config/systemd/user/<service>.service
systemctl --user daemon-reload
```

Verify status shows `inactive (dead)`.

### Delete credentials & integration code

- Remove token/credential files
- Delete data directories if safe
- Remove custom integration code (`custom/<dep>_integration/`, `custom/tools/<dep>_*.py`)
- Delete cron scripts related to dependency
- Remove per-profile dead code loops (`profiles/*/hermes-agent/memory/<dep>_adapter.py`, `router.py`, `tools/<dep>_integration.py`)
- Delete duplicate copies in `custom/agent/` (not loaded by gateway)
- Clean `config.yaml` of all `<dep>:` blocks

### Verify clean state

```bash
# Should return nothing in active code
grep -r "cognee\|<dep>" ~/.hermes/hermes-agent/ --include="*.py"

# Uninstall from venv if present
~/.hermes/hermes-agent/venv/bin/pip show <dep> && pip uninstall -y <dep>
```

---

## Phase 3 — Harden Replacement Path

### Add Local Fallback Storage

When primary destination (e.g., Honcho) fails, write to local emergency backup.

**Implementation pattern:**
```python
def _overflow_to_local_fallback(self, target: str, entries: List[str], primary_error: str) -> bool:
    """Write to local JSONL if primary fails."""
    try:
        fallback_dir = get_hermes_home() / "overflow_backup"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        date_str = datetime.now().strftime("%Y-%m-%d")
        path = fallback_dir / f"overflow_{date_str}.jsonl"
        
        record = {
            "timestamp": datetime.now().isoformat(),
            "target": target,
            "entries": entries,
            "primary_error": primary_error,
        }
        with open(path, 'a') as f:
            f.write(json.dumps(record) + "\n")
        return True
    except Exception as e:
        logger.debug(f"Fallback write failed: {e}")
        return False
```

### Structured Error Returns

Change primary function to return tuple:
```python
def _overflow_to_primary(target) -> (bool, str, list):
    # Returns: (success, error_message, entries_moved)
```

Caller can distinguish: `if not success and fallback_ok:` overall succeeded.

### Wire Fallback into All Call Sites

Two typical call sites:

1. In `add()`: on overflow failure, attempt fallback before rejecting new entry
2. In `sweep_overflow()`: on failure, attempt fallback and report status `overflowed_fallback`

Enrich result dict:
```python
if overflow_triggered:
    result["overflow_triggered"] = True
if not overflow_ok and fallback_used:
    result["overflow_fallback"] = True
    result["overflow_warning"] = "Primary unavailable; entries saved locally."
```

---

## Phase 4 — Health Monitoring

Add a check function to existing infrastructure monitor (e.g., `memory-stack-monitor.py`):

```python
def check_overflow() -> Tuple[str, str]:
    issues = []; warnings = []
    fail_log = Path.home() / ".hermes/logs/overflow_failures.log"
    if fail_log.exists():
        # Count failures in last hour
        one_hour_ago = datetime.now() - timedelta(hours=1)
        recent = sum(1 for line in open(fail_log) if datetime.fromisoformat(line.split('|')[0]) > one_hour_ago)
        if recent: issues.append(f"{recent} overflow failure(s) in last hour")
    
    backup_dir = Path.home() / ".hermes/overflow_backup"
    if backup_dir.exists() and list(backup_dir.glob("overflow_*.jsonl")):
        warnings.append("Honcho unavailable — local fallback active")
    
    # Check memory capacity >85% for both files
    for name, limit in [("MEMORY.md", 2200), ("USER.md", 1375)]:
        path = Path.home() / ".hermes/memories" / name
        if path.exists() and len(path.read_text()) > limit * 0.85:
            warnings.append(f"{name} approaching overflow threshold")
    
    if issues: return "critical", "; ".join(issues)
    if warnings: return "degraded", "; ".join(warnings)
    return "healthy", "Overflow system operational"
```

Integrate into `main()` and contribute to overall health status.

---

## Phase 5 — Rewrite Dependent Components

Any component that previously queried the old dependency must be rewritten.

**Example: Pattern Detector (Cognee → Honcho)**

Replace:
```python
from cognee_rest_client import CogneeRestClient, SearchType
client = CogneeRestClient()
results = await client.search(query=..., search_type=..., top_k=50)
```

With:
```python
import os, requests, json
from datetime import datetime, timedelta

honcho_url = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
workspace_id = "learning"
profile = os.environ.get("HERMES_PROFILE", "sayeeda")
session_id = f"reflections_{profile}"

resp = requests.get(f"{honcho_url}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages", timeout=30)
messages = resp.json().get("messages", [])

since = datetime.now() - timedelta(days=self.lookback_days)
reflections = []
for msg in messages:
    ts_str = msg.get("created_at") or msg.get("timestamp")
    if ts_str:
        try:
            ts = datetime.fromisoformat(ts_str.replace("Z",""))
            if ts < since: continue
        except: pass
    try:
        data = json.loads(msg.get("content",""))
        if data.get("reflection_id"): reflections.append(data)
    except json.JSONDecodeError: continue
```

Update docstrings: replace "Cognee" with "Honcho" in titles and comments.

---

## Phase 6 — Verification & Guardrails

### Syntax & Imports
```python
import py_compile
py_compile.compile("module.py", doraise=True)
```

### Unit Tests
Test fallback writes, error returns.

### Integration Test (Semi-Manual)
1. `Honcho UP`: fill MEMORY.md >90%, verify overflow to Honcho succeeds
2. `Honcho DOWN`: stop Honcho, trigger overflow, verify:
   - Local fallback file created
   - Core file trimmed
   - Response includes `overflow_fallback: true`
3. Restart Honcho; future overflows work normally

### Guardrail Audit
- No remaining dependency references in active code
- No bare `except:` (use `except Exception as e:`)
- No `TODO`/`FIXME` placeholders
- All modified files compile

### Clean Residuals
- Uninstall dependency from venv
- Remove `__pycache__` from deleted files

---

## Phase 7 — Documentation

### LLM Wiki Entry (`~/.hermes/llm-wiki/<topic>.md`)

Include:
- Overview & components table
- Operation flow (primary → fallback)
- Failure handling table
- Historical incident (if any data loss occurred)
- Health checks & maintenance
- Known technical debt
- References to implementation files and migration plan

### Architecture Doc (`docs/`)
Update or create human-facing architecture guide.

### Incident Report (if applicable)
`docs/incidents/YYYY-MM-DD-<topic>-failure.md` with timeline, root cause, impact, fixes.

---

## Phase 8 — Post-Migration

- Keep backups for 30 days, then archive
- Update `MEMORY.md`/`USER.md` with key fact: workspace IDs, monitor location
- Notify stakeholders if any
- After 1 week: review fallback activations, memory stability, alerting

---

## Common Pitfalls

| Pitfall | Encountered | Fix |
|---------|-------------|-----|
| Orphaned lines from incremental patches causing syntax errors | Yes | Rewrote function wholesale instead of patching |
| Changing signature without updating all call sites | Initially missed `sweep_overflow()` | Grep for all call sites before commit |
| Assuming silence means no data loss | Overflow failures rejected NEW entries once ≥90% | Added fallback and monitoring |
| Not verifying which code is actually loaded | Thought per-profile memory_tool was active | Confirmed gateway loads hermes-agent first |
| Forgetting venv residual package | Cognee still installed | Explicit `pip uninstall` |
| Deleting needed code because user said "remove all" but some was still required | Deleted `pattern_detector.py` | Restored from backup; clarified requirement first |

---

## Decision Checklist

- [ ] Migration plan documented before any change
- [ ] Full backup created and validated
- [ ] Systemd units stopped and removed
- [ ] Credentials, data, integration code deleted
- [ ] Config cleaned of dependency blocks
- [ ] Active code grep shows zero references
- [ ] Fallback implementation added and tested
- [ ] Error return types structured (bool, msg, payload)
- [ ] All call sites updated
- [ ] Health check integrated into monitor
- [ ] Rewritten components (e.g., pattern detector) use new API
- [ ] All modified files compile, no guardrail violations
- [ ] LLM Wiki and architecture docs updated
- [ ] Backups retained for 30 days

---

## References

- Built from real 2026-04-22 Cognee → Honcho migration
- Related: `trading-bot-regression-debug` (isolate variables, verify baseline)

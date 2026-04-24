---
name: post-cognee-removal-cleanup
description: Checklist and patterns for cleaning up after Cognee→Honcho migration. Empirical findings from real removal incidents.
category: devops
version: 1.0
---

# Post-Cognee Removal Cleanup — Empirical Patterns

**Context:** After migrating from Cognee to Honcho for hybrid memory, residual artifacts and misconfigurations commonly remain. This skill captures the actual failure patterns discovered during production cleanups.

## Pre-Check: Confirm Active Code Path

**Problem:** Profile directories contain dead code copies that never run. Changing them has no effect.

**Discovery Method:**
```bash
# Find the entry script
ps aux | grep gateway
# Read run.py to see sys.path.insert(0, PROJECT_ROOT)
# Active module resolves from PROJECT_ROOT/tools/..., NOT profiles/*/tools/...
```

**Action:**
- Search for duplicate `memory_tool.py` across `profiles/*/hermes-agent/tools/`
- Delete ALL per-profile copies — they are dead code
- Active code lives in `~/.hermes/hermes-agent/tools/memory_tool.py`

## Pattern 1: Zombie Cognee Processes

**Symptom:** `ps aux` shows gunicorn running Cognee API, port 8000 open.

**Reality:** These are leftovers from old systemd service. No active code calls them, but they consume resources.

**Fix:**
```bash
# Kill processes
ps aux | grep -E 'cognee|gunicorn' | grep -v grep
kill -9 <pids>

# Stop & disable service
systemctl --user stop hermes-cognee.service
systemctl --user disable hermes-cognee.service

# Remove service file & reload
rm ~/.config/systemd/user/hermes-cognee.service
systemctl --user daemon-reload

# Remove credentials/data
rm -f ~/.cognee_token ~/.cognee_credentials
rm -rf ~/.cognee_data
```

## Pattern 2: Backup Scripts in cron/ vs scripts/

**Symptom:** `hybrid-memory-monitor.py` crashes with `NameError: name 'nodes' is not defined`.

**Root Cause:** The working scripts were deleted from `scripts/` but backups remain in `cron/`. Crontab points to `scripts/` so it was running deleted/broken code from a previous incomplete restore.

**Discovery:**
```bash
ls -la /home/tcf/.hermes/scripts/hybrid-memory-monitor.py  # Missing (broken)
ls -la /home/tcf/.hermes/cron/hybrid-memory-monitor.py.*   # Backup exists
crontab -l  # Points to scripts/ directory
```

**Fix:**
- Copy `cron/hybrid-memory-monitor.py.backup.YYYYMMDD` → `scripts/hybrid-memory-monitor.py`
- **BUT** first purge all Cognee checks from the backup (see Pattern 3)
- Or better: replace with `honcho-monitor-hourly.py` which is already correct

## Pattern 3: Hardcoded Cognee Metrics in Monitors

**Symptom:** Monitor output contains `check_cognee_graph()`, `check_cognee_token()`, metrics like `cognee_nodes`, `cognee_edges`.

**Root Cause:** Old Cognee-era monitoring scripts were restored from backup without stripping Cognee-specific checks.

**Code Pattern to Remove:**
```python
# DELETE these entire functions:
def check_cognee_graph():
    """Check Cognee knowledge graph"""
    node_status, node_result = run_sql("SELECT COUNT(*) FROM nodes")
    # ...

def check_cognee_token():
    """Check Cognee API token valid"""
    # ...

# DELETE these from main() service dict entries:
"cognee_nodes": nodes,
"cognee_edges": edges,
"cognee_docs": docs,

# DELETE import lines:
from cognee_rest_client import ...
import cognee
```

**Keep instead:**
- `check_honcho_api()` — checks port 8001 (NOT 8000)
- `check_honcho_db()` — uses `docker exec honcho-database-1 psql`
- `check_overflow()` — reads `overflow.log` and `overflow_summary.json`

## Pattern 4: Honcho Port Confusion

**Symptom:** Monitor says "Honcho API not responding on port 8000" but containers are up.

**Root Cause:** Honcho port mapping changed. Old code checks `localhost:8000`, current Docker maps `8001→8000`.

**Discovery:**
```bash
docker ps | grep honcho
# honcho-api-1 | 0.0.0.0:8001->8000/tcp
curl http://localhost:8000  # 404 or connection refused
curl http://localhost:8001/health  # 200 OK
```

**Fix:** Replace ALL `localhost:8000` with `localhost:8001` in monitoring code.

**Exception:** Inside Docker exec, use container port 8000 (the mapping is host→container).

## Pattern 5: Wrong Database Connection Method

**Symptom:** `psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed`

**Root Cause:** Code tries to connect to `localhost:5432` but Honcho's Postgres is in Docker on port 5433 (host) → 5432 (container).

**Discovery:**
```bash
docker inspect honcho-database-1 --format '{{json .NetworkSettings.Ports}}'
# Shows "5433/tcp" host port mapping
```

**Wrong approach:** `psql -h localhost -p 5432` — tries local socket or wrong port.

**Correct approach (from working `honcho-monitor-hourly.py`):**
```python
subprocess.run([
    "docker", "exec", "honcho-database-1", "psql", "-U", "honcho", "-d", "honcho",
    "-t", "-c", "SELECT ..."
])
```
This uses Docker's internal network, no port guessing.

## Pattern 6: Hindsight is NOT Required

**Symptom:** Monitor reports `critical` because "Hindsight API not responding on port 8888".

**Root Cause:** Hindsight (media generation: podcasts, clips) is an optional feature, not part of core memory stack.

**Fix:** Remove ALL Hindsight checks from `memory-stack-monitor.py`:
- Delete `check_hindsight_api()` function
- Delete `"hindsight_api"` entry from services dict
- Delete its impact on overall status logic

**Required services only:**
- Core memory files (MEMORY.md, USER.md)
- state.db (SQLite sessions/messages)
- External Postgres 5432 (hermes_agents DB with TimescaleDB/pgvector)
- Honcho API (port 8001)
- Honcho DB connectivity (via docker exec)
- Honcho recent activity (messages in last 24h)
- Overflow system (logs present, no recent failures)
- Honcho containers (api, database, redis)

**Optional:**
- Deriver (`honcho-deriver-1`) — background LLM processing; monitor but don't mark critical if down
- Hindsight — entirely separate service

## Pattern 7: Overflow Failures Log Parser Bug

**Symptom:** `Could not parse overflow_failures.log: name 'timedelta' is not defined`

**Root Cause:** `check_overflow()` function uses `datetime.now() - timedelta(hours=24)` but forgot to import `timedelta`.

**Fix:**
```python
from datetime import datetime, timedelta  # Add timedelta
```

## Pattern 8: Ghost Database Names

**Symptom:** `Missing: {'hindsight', 'honcho'}` when checking databases.

**Root Cause:** Old code expects 3 databases (`honcho`, `hindsight`, `hermes_agents`). Hindsight DB doesn't exist (optional). Check only what's required.

**Fix:**
```python
# Change:
expected = {'honcho', 'hindsight', 'hermes_agents'}
# To:
expected = {'honcho', 'hermes_agents'}
```

## Pattern 9: Missing `honcho_integration.client` Check

**Symptom:** `honcho_llm` check reports "degraded: No module named 'honcho_integration'".

**Root Cause:** That module doesn't exist in active codebase. The check is vestigial.

**Fix:** Delete entire `check_honcho_llm()` function and its service entry. LLM integration is handled differently (not via that path).

## Pattern 10: Council Learning Sync Configured but Not Running via Standard Cron

**Symptom:** Integration guardrails report "Council Learning Sync cron active" but `crontab -l` shows nothing.

**Root Cause:** Council sync runs via Hermes-managed cron (`jobs.json`), not user crontab.

**Discovery:**
```bash
cat ~/.hermes/cron/jobs.json | jq '.jobs[] | select(.name|contains("Council"))'
# Shows schedule: 0 2 * * *, enabled: true
```

**Fix:** No action needed — this is correct behavior. Don't confuse Hermes cron with system crontab.

## Verification Checklist (Post-Cleanup)

Run in order:

1. **Process audit**
   ```bash
   ps aux | grep -E 'cognee|gunicorn'  # Should be empty
   systemctl --user status hermes-cognee  # Should be not-found
   ```

2. **Code scan**
   ```bash
   grep -r 'cognee' ~/.hermes/hermes-agent  # Zero hits
   grep -r 'cognee' ~/.hermes/profiles/*/hermes-agent  # Zero hits (deleted)
   ```

3. **Monitor health**
   ```bash
   python3 ~/.hermes/cron/memory-stack-monitor.py
   # Should exit 0, overall: "healthy", 9-11 services green
   ```

4. **Honcho connectivity**
   ```bash
   curl http://localhost:8001/health  # 200
   docker exec honcho-database-1 psql -U honcho -d honcho -c "SELECT COUNT(*) FROM messages;"
   # Should return number > 0
   ```

5. **Reflection flow**
   ```bash
   # Trigger manually:
   python3 -c "import sys; sys.path.insert(0,'~/.hermes/hermes-agent');
   from agent.learning_hooks import on_conversation_complete;
   import asyncio; asyncio.run(on_conversation_complete(...))"
   
   # Check stored:
   ls ~/.hermes/learning/reflections/ | wc -l  # Should increment
   docker exec honcho-database-1 psql -U honcho -d honcho -c "SELECT COUNT(*) FROM messages WHERE content LIKE '%reflection%';"
   ```

6. **Overflow trigger**
   ```bash
   # Force overflow:
   python3 -c "from tools.memory_tool import MemoryStore; ms=MemoryStore(); ms.load_from_disk();
   # Add many entries until >90%, verify overflow.log updated
   tail -5 ~/.hermes/logs/overflow.log
   ```

7. **Cron sanity**
   ```bash
   crontab -l  # Should reference honcho-monitor-*.py, not hybrid-memory-*.py
   ls ~/.hermes/scripts/honcho-monitor-hourly.py  # Exists, executable
   ```

## Migration Timeline Reference

| Date | Action |
|------|--------|
| 2026-04-21 | Overflow path fixed (memory_tool.py already used Honcho, dead Cognee copies deleted) |
| 2026-04-22 | Full cleanup: killed zombie processes, removed services/credentials, restored monitors, fixed port mappings, removed Hindsight checks, verified end-to-end |

## Related Skills

- `system-audit-memory-layer` — The full 8-phase audit methodology this cleanup follows
- `two-way-memory-overflow-v2` — Overflow architecture details (Honcho + local fallback)
- `integration-guardrails` — Hook wiring verification (on_conversation_complete, on_response_generate)
- `active-code-path-discovery` — How to determine which code is actually loaded

## Red Flags (Immediate Investigation)

- `cognee` string found in any active `.py` file → dead code residue
- `port 8000` in monitoring scripts → should be 8001
- `hindsight` or `deriver` marked as critical → optional services
- `hybrid-memory-monitor.py` present in `scripts/` → replace with `honcho-monitor-hourly.py`
- `check_cognee_*` functions in any monitor → delete immediately
- Overflow not triggered on 90%+ memory → `_try_overflow_to_honcho` broken

## Recovery Commands (One-Liners)

```bash
# Quick health check
python3 ~/.hermes/cron/memory-stack-monitor.py | jq '.overall'  # expect "healthy"

# Force overflow sweep
python3 -c "from tools.memory_tool import MemoryStore; MemoryStore().sweep_overflow()"

# View recent overflow failures
tail -20 ~/.hermes/logs/overflow_failures.log  # should be empty

# Check Honcho message rate
docker exec honcho-database-1 psql -U honcho -d honcho -c "SELECT COUNT(*) FROM messages WHERE created_at > NOW() - INTERVAL '1 hour';"
```

---
name: hermes-system-audit
category: devops
description: Audit and verify Hermes system components are actually working, not just appearing to work
---

# Hermes System Audit & Verification

## The Golden Rule: Verify, Don't Assume

Status messages lie. Error-free != working. Always verify actual data output.

## Cognee Knowledge Graph Monitoring

**WRONG**: Query PostgreSQL directly
```sql
SELECT COUNT(*) FROM documents;  -- Fails silently, returns 0
```

**RIGHT**: Use Cognee API
```bash
TOKEN=$(cat ~/.hermes/.cognee_token)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/datasets
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/datasets/{id}/data
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/datasets/{id}/graph
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/search?query=test
```

**Why**: Cognee uses internal SQLite storage, NOT PostgreSQL. The PostgreSQL container is only for stigmergy notifications.

## Memory Overflow Verification

**WRONG**: Check for `[AUTO_OVERFLOW_TRIGGER]` marker in memory files
- Marker presence doesn't mean overflow actually worked
- Could be stale from previous failed attempts

**RIGHT**: Check overflow logs
```bash
cat ~/.hermes/logs/overflow.log           # Successful moves
cat ~/.hermes/logs/overflow_failures.log  # Failed attempts
tail -5 ~/.hermes/cron/state/hybrid_memory_last_metrics.json  # State tracking
```

**Verify Cognee received data**:
```bash
# Check datasets exist and have content
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/datasets
# Should show hermes_memory_overflow with document count > 0
```

## Systemd Agent Services

**Correct service file** (`/etc/systemd/system/hermes-agent@.service`):
```ini
[Service]
EnvironmentFile=-/home/tcf/.hermes/profiles/%i/.env
Environment="HERMES_HOME=/home/tcf/.hermes/profiles/%i"
Environment="HERMES_PROFILE=%i"
ExecStart=/home/tcf/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run
Restart=always
```

**Common failures**:
- Wrong command: `agent.daemon --agent %i` doesn't exist
- Wrong env path: `~/.hermes/agents/%i/.env` doesn't exist (use `profiles/`)
- Wrong profile isolation: Each agent needs separate `HERMES_HOME`

## Telegram Token Conflicts

**Symptom**: "Another local Hermes gateway is already using this Telegram bot token"

**Cause**: Multiple gateway processes trying to poll with same bot token

**Resolution**:
1. Find existing gateways: `ps aux | grep "gateway run"`
2. Stop conflicting processes before starting new ones
3. Systemd services will fail if manual gateways are running
4. Clean handoff: stop all manual, enable systemd, start systemd

## Container Persistence Check

All containers should use `--restart unless-stopped`:
```bash
docker inspect -f '{{.Name}}: {{.HostConfig.RestartPolicy.Name}}' $(docker ps -q)
```

**Verified persistent**:
- `hermes-cognee`: Bind mount to `~/.hermes/cognee_data`
- `hermes-neo4j`: Named volume `hermes_neo4j_data`
- `hermes-postgres`: Named volume `hermes_postgres_data`

## Debugging Silent Failures

1. **Check actual output**: Run queries manually, don't trust error-free scripts
2. **Verify credentials**: User `cognee` doesn't exist in PostgreSQL - it's `hermes_memory`
3. **Check logs**: `journalctl -u hermes-agent@{agent}`, `docker logs container`
4. **Test APIs directly**: `curl` before using in scripts
5. **Verify data moved**: After overflow, check Cognee has the new entries

## Learning Pipeline Verification

The Autonomous Learning System has three layers. ALL three must be wired or nothing works:

| Layer | File | Hook Function | Wired Into |
|-------|------|---------------|------------|
| Guardrails | `agent/learning_hooks.py` → `on_response_generate` | Checks every response | `run_agent.py` ~line 9120 |
| Reflection | `agent/learning_hooks.py` → `on_conversation_complete` | Post-task analysis | `run_agent.py` ~line 9140 |
| Council Sync | `agent/council_learning_orchestrator.py` | Cross-profile patterns | Cron job only |

**VERIFY wiring — don't trust file existence alone:**
```bash
# Check hooks are actually imported in run_agent.py
grep -n 'on_response_generate\|on_conversation_complete' ~/.hermes/hermes-agent/run_agent.py

# Both should appear. If only one appears, the other is disconnected.
# A missing on_conversation_complete means reflections never fire,
# so the council sync cron has nothing to process.

# Check config gate
grep 'auto_evolve' ~/.hermes/config.yaml   # Must be true

# Check cron job exists and ran successfully
# (council_learning_orchestrator is cron-only, not wired into agent loop)
```

**Common failure mode**: Files exist in `agent/` but are never imported by `run_agent.py` or `gateway/run.py`. The system LOOKS complete but the pipeline is broken. Always grep for actual import/call sites.

**Background thread pattern for async hooks**: `on_conversation_complete` is async but `run_conversation` is sync. Wire it using a daemon thread with its own event loop — same pattern as `_spawn_background_review`.

## Quick Health Check Script

```bash
#!/bin/bash
echo "=== HERMES SYSTEM HEALTH ==="
echo "1. Cognee API: $(curl -s http://localhost:8000/health | grep -o healthy || echo FAIL)"
TOKEN=$(cat ~/.hermes/.cognee_token 2>/dev/null)
echo "2. Token valid: $([ -n "$TOKEN" ] && echo YES || echo NO)"
echo "3. Overflow today: $(grep -c $(date +%Y-%m-%d) ~/.hermes/logs/overflow.log 2>/dev/null || echo 0)"
echo "4. Containers: $(docker ps --format '{{.Names}}' | grep hermes | tr '\n' ' ')"
echo "5. Agents:" ; systemctl list-units 'hermes-agent@*' --state=running --no-legend | awk '{print "   " $1}'
echo "6. Learning hooks wired:"
echo "   guardrails: $(grep -c on_response_generate ~/.hermes/hermes-agent/run_agent.py) refs"
echo "   reflection: $(grep -c on_conversation_complete ~/.hermes/hermes-agent/run_agent.py) refs"
echo "   auto_evolve: $(grep auto_evolve ~/.hermes/config.yaml | awk '{print $2}')"
```
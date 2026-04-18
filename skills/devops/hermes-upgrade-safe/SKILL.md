---
name: hermes-upgrade-safe
description: Safely upgrade hermes-agent to a new upstream release while preserving custom files (ALS system, pattern detection, etc.)
triggers: [upgrade hermes, update hermes, pull upstream, new version]
---

# Safe Hermes-Agent Upgrade

## Context
Running a fork (`sayyied/hermes-agent`) of upstream (`NousResearch/hermes-agent`) with custom additions. Upgrades can lose custom code if not done carefully.

## Custom Files to Preserve

**Always custom (never in upstream):**
- `agent/behavioral_guardrails.py`
- `agent/learning_hooks.py`
- `agent/reflection_engine.py`
- `agent/council_learning_orchestrator.py`
- `agent/tool_metrics_tracker.py`
- `tools/pattern_detector.py`
- `migrations/` (entire directory)
- `docs/als-enhancement-plan.md`, `docs/persistence-status.md`

**Modified upstream files:**
- `run_agent.py` — has behavioral guardrails integration added
- `tools/memory_tool.py` — has custom ALS hooks

## Steps

### 1. Backup everything first
```bash
BACKUP_DIR=~/.hermes/backup-pre-$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP_DIR"
cd ~/.hermes/hermes-agent
cp agent/behavioral_guardrails.py agent/learning_hooks.py agent/reflection_engine.py \
   agent/council_learning_orchestrator.py agent/tool_metrics_tracker.py \
   run_agent.py tools/memory_tool.py tools/pattern_detector.py "$BACKUP_DIR/"
cp -r migrations/ docs/ "$BACKUP_DIR/" 2>/dev/null
cp ~/.hermes/config.yaml ~/.hermes/.env "$BACKUP_DIR/" 2>/dev/null
```

### 2. Check what changed upstream between versions
```bash
cd ~/.hermes/hermes-agent
for f in run_agent.py tools/memory_tool.py; do
  count=$(git log --oneline <old_tag>..<new_tag> -- "$f" | wc -l)
  [ "$count" -gt 0 ] && echo "CONFLICT: $f ($count changes)"
done
```

### 3. Stash, checkout, pop
```bash
git stash push -m "pre-upgrade-backup"
git checkout <new_tag>
git checkout -b main-v<version>
git stash pop
```

### 4. Resolve conflicts
- Custom files deleted by upstream → just `git add` them back (they're yours, not upstream's)
- `run_agent.py` conflicts → keep the behavioral guardrails section
- `memory_tool.py` usually auto-merges cleanly

### 5. Update dependencies
```bash
cd ~/.hermes/hermes-agent
venv/bin/python -m pip install -e ".[dev,messaging,cron]"
```
Note: venv uses Python 3.11, use `venv/bin/python -m pip` (no pip binary in venv).

### 6. Commit customizations
```bash
git add -A
git commit -m "Custom ALS system: all preserved files"
```

### 7. Restart gateways via systemd (NOT nohup)
The main gateway runs as a systemd user service. **Always use systemd**, not nohup:
```bash
systemctl --user daemon-reload
systemctl --user restart hermes-gateway
# Verify:
systemctl --user status hermes-gateway
```

The Seven (sub-agent profiles) also have systemd services:
```bash
for p in ada adila amara lakshmi makeda shifa; do
  systemctl --user restart hermes-gateway-$p
done
```

After code updates, clear stale pycache before restarting profiles:
```bash
find ~/.hermes/hermes-agent -name "__pycache__" -type d -exec rm -rf {} +
systemctl --user restart hermes-gateway
for p in ada adila amara lakshmi makeda shifa; do
  systemctl --user restart hermes-gateway-$p
done
```

## Pitfalls
- `venv/bin/pip` doesn't exist — use `venv/bin/python -m pip`
- **NEVER use nohup for the gateway** — use `systemctl --user restart hermes-gateway`
- `nohup ... > gateway.log` **overwrites** the log (use `>>` to append) — but don't use nohup at all
- The systemd service file is at `~/.config/systemd/user/hermes-gateway.service`
- **Must have `Restart=always`** (not `Restart=on-failure`) — clean exits (like Telegram restart commands) won't trigger `on-failure` restarts, leaving the gateway dead
- CLI sessions do NOT use the gateway — they're direct API connections
- Always verify gateway processes are actually connected after restart
- The `time` variable scoping bug — check if upstream fixed it after upgrade
- After gateway restart, check `journalctl --user -u hermes-gateway -n 20` for Telegram connection status

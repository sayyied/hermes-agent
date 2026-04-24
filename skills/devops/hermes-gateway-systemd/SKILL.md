---
name: hermes-gateway-systemd
description: Manage Hermes gateway agents as systemd services - creation, handoff, troubleshooting
category: devops
---

# Hermes Gateway Systemd Management

## When to Use
- Setting up agent gateways as systemd services for automatic restart
- Debugging gateway startup failures
- Transitioning from manual processes to systemd management
- Fixing token lock conflicts between manual and systemd processes

## Service File Structure

Service files: `/etc/systemd/system/hermes-{agent}.service`
Environment files: `~/.hermes/agents/{agent}/.env`

### Writing service files
Cannot write directly to `/etc/systemd/system/` from Python (permission denied even with sudo). Must:
1. Write to `/tmp/systemd-services/` first
2. `sudo cp` to `/etc/systemd/system/`
3. `sudo systemctl daemon-reload`

### Main Gateway (no profile)
```ini
ExecStart=/home/tcf/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run
```

### Agent Profiles (with --replace)
```ini
ExecStart=/home/tcf/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run --replace
```

### Environment file format (`~/.hermes/agents/{name}/.env`)
```
HERMES_HOME=/home/tcf/.hermes
PATH=/home/tcf/.hermes/hermes-agent/venv/bin:/usr/local/bin:/usr/bin:/bin
VIRTUAL_ENV=/home/tcf/.hermes/hermes-agent/venv
HOME=/home/tcf
PYTHONIOENCODING=utf-8
HERMES_PROFILE=ada
HERMES_HOME=/home/tcf/.hermes/profiles/ada
```

For the main gateway (sayeeda), omit `HERMES_PROFILE` and the profiled `HERMES_HOME` line.

## Clean Handoff Process (manual -> systemd)

1. Verify service files exist and are valid: `sudo systemctl status hermes-{name}.service`
2. Enable all services: `sudo systemctl enable hermes-{name}.service`
3. Kill manual gateway processes one by one: `sudo kill -9 {PID}`
4. Wait for systemd to pick up (RestartSec=5, so ~5 seconds per agent)
5. Verify: `ps aux | grep gateway | grep -v grep` should show systemd-spawned processes
6. Confirm: `systemctl is-active hermes-*.service` should show "active"

## Common Pitfalls

### Token Lock Conflicts
Telegram bot token locks prevent duplicate pollers. If a manual process holds a token, the systemd service will fail to start. MUST kill manual processes first.

### Service Files Disappear
Service files in `/etc/systemd/system/` can be deleted during system updates or migrations. Always verify they exist before relying on systemd.

### --replace Flag
Agent profiles MUST use `--replace` flag. Main gateway (no profile) MUST NOT use `--replace`.

### Cognee Port is 8000, NOT 8081
Cognee API serves on port 8000. Previous docs/scripts may reference 8081 — that's wrong. Test with: `curl http://localhost:8000/api/v1/knowledge-base/list`

### Cognee Container Crashes on "Running database migrations"
Cognee has ZERO PostgreSQL/Neo4j connection environment variables by default. It hangs on migrations and crashes because it can't connect. Fix by either:
- **Network connect:** `docker network connect hermes-memory hermes-cognee` then set DB hostname to `hermes-postgres:5432`
- **host.docker.internal:** Start Cognee with `--add-host=host.docker.internal:host-gateway` and use `host.docker.internal:8432` as DB host
Cognee also needs `DATABASE_URL`, `PG_HOST`, `NEO4J_URI` etc. — verify with `docker inspect hermes-cognee --format '{{json .Config.Env}}'`

## ⚠️ User-Level vs System-Level Services

**The Seven run under USER-LEVEL systemd, NOT system-level.**

- **User-level:** `hermes-gateway-ada.service`, `hermes-gateway-makeda.service`, etc.
  - Managed via `systemctl --user`
  - Run as `tcf` user (PPID=1138, user systemd)
  - Start at boot via `loginctl enable-linger`
- **System-level:** `hermes-agent@.service` template
  - Managed via `sudo systemctl`
  - **MUST be disabled** — conflicts with user-level services for bot tokens

If system-level services are enabled, they fight user-level services for Telegram bot tokens, causing restart loops (62+ restarts). The fix:

```bash
# Disable conflicting system-level services
for agent in sayeeda ada adila amara lakshmi makeda shifa; do
  sudo systemctl stop hermes-agent@$agent.service 2>/dev/null
  sudo systemctl disable hermes-agent@$agent.service 2>/dev/null
done

# Verify user-level services are running
systemctl --user list-units 'hermes-gateway*' --all
```

## Verification Commands
```bash
# Check all services
for agent in sayeeda ada makeda amara lakshmi shifa adila; do
  systemctl is-active hermes-$agent.service
done

# Check running gateway processes
ps aux | grep "gateway run" | grep -v grep

# Check token status
docker exec hermes-neo4j cypher-shell -u neo4j -p hermes_neo4j_pass "MATCH (t:Token) RETURN t.status, count(*)"
```
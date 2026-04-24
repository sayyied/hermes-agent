---
name: honcho-dynamic-monitor
description: Operational dynamic health monitor for Honcho/Hermes memory stack — no log scraping. Checks deriver, insight-harvest, API, DB, containers, overflow via live queries.
---

# Honcho Dynamic Monitor

Operational health monitor for the Honcho/Hermes memory stack. **No log scraping** — all checks are dynamic: database queries, API calls, Docker status, and file-system inspection. Produces structured JSON for automation.

## When to Use

- Monitoring Honcho stack health (API, DB, Redis, deriver, insight-harvest, overflow)
- Replacing fragile log-scraping checks with live state queries
- Creating unified health dashboards across Hermes infrastructure
- Debugging memory-layer component status quickly

## Key Principles

1. **Dynamic only** — Never parse logs; query state directly
2. **Structured output** — JSON with per-service status + detail + overall rollup
3. **Fail informative** — distinguish between `down`, `degraded`, `healthy`, `error`
4. **Single source** — One script, no duplicated logic across cron jobs
5. **Hermes-native paths** — Uses `~/.hermes/` convention everywhere

## What It Checks

| Service | Check Method | Healthy Threshold |
|---------|-------------|-------------------|
| `memory` / `user` | File size vs limit (2200 / 1375 chars) | < 75% green, < 90% yellow |
| `state_db` | SQLite `sessions` + `messages` row counts | Any rows = healthy |
| `postgresql` | `SELECT 1` on port 5432 | Returns 1 |
| `extensions` | `pg_extension` for `timescaledb`, `vector` | Both present |
| `agents` | `agents WHERE status='active'` | Exactly 7/7 |
| `honcho_api` | HTTP GET `/health` on port 8001 | 200 OK |
| `honcho_db` | Recent messages in last hour | > 0 |
| `deriver` | `COUNT(*) FROM message_embeddings` | > 0 |
| `insight_harvest` | `insight_harvest_state.json` last_harvest timestamp | < 6h old |
| `overflow` | `overflow_failures.log` (24h) + `overflow_summary.json` | 0 failures or active overflow |
| `containers` | `docker ps -a --filter name=honcho` | `honcho-api-1`, `honcho-database-1`, `honcho-redis-1` all present |

## Implementation Pattern

```python
#!/usr/bin/env python3
"""Dynamic Honcho memory stack monitor — no log scraping."""
import json, subprocess, urllib.request, sqlite3
from datetime import datetime, timedelta
from pathlib import Path

HERMES_HOME = Path.home() / ".hermes"
HONCHO_URL = "http://localhost:8001"

def check_<service>():
    # Dynamic query (DB/API/file/Docker) — NO LOG PARSING
    # Return: {"status": "healthy|degraded|down|error", "detail": "..."}
    pass

def main():
    services = {}
    # Populate services dict with all check_*() calls
    # Compute overall: critical if any 'down', degraded if any 'degraded', else healthy
    result = {"timestamp": ..., "services": services, "overall": overall, "summary": f"{healthy}/{total} healthy"}
    print(json.dumps(result, indent=2))
    sys.exit(0 if overall in ('healthy','degraded') else 2)
```

## Pitfalls

- **Docker permissions**: The script must be run as a user who can `docker exec` into Honcho containers (typically via `sudo` group or Docker group membership). If permission denied, wrap calls with `sudo` or adjust group.
- **Timing races**: Insight-harvest state file may be briefly stale during long harvest runs; use `age_h < 6` not absolute timestamp.
- **PostgreSQL port**: External DB may run on non-standard port; adjust `-p 5432` accordingly.
- **Container naming**: If Honcho containers use custom names, update the `expected` list.

## Deployment

```bash
# Write to cron directory
sudo tee /home/tcf/.hermes/cron/memory-stack-monitor.py > /dev/null <<'PY'
<full script content>
PY
chmod +x /home/tcf/.hermes/cron/memory-stack-monitor.py

# Test manually
/home/tcf/.hermes/cron/memory-stack-monitor.py | jq .

# Add to crontab (hourly)
crontab -e
# 0 * * * * /home/tcf/.hermes/cron/memory-stack-monitor.py
```

## Integration

- **Cron delivery**: Use `cronjob(action='create', passthrough=True)` for raw JSON → Telegram
- **Alerting**: Parse JSON; alert only on `overall: critical` or new `degraded` services
- **Dashboards**: Feed services.*.status into Grafana/Prometheus via `textfile` collector

## Related Skills

- `system-audit-memory-layer` — one-off audit, not continuous monitoring
- `hyperliquid-bot-monitor` — trading-specific monitor with 4-section report
- `cron-verbatim-delivery` — deliver raw JSON via cron to Telegram

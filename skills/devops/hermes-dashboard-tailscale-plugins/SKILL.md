---
name: hermes-dashboard-tailscale-plugins
category: devops
description: Set up the native Hermes web dashboard with embedded TUI, Tailscale Serve access, and dashboard UI plugins such as Honcho Memory.
---

# Native Hermes Dashboard + Tailscale + Plugins

Use when Travis asks to run `hermes dashboard`, enable the embedded TUI/chat tab, expose it to phone via Tailscale, or install dashboard plugins.

## Key lessons from Travis's setup

- Installed Hermes Agent v0.11.0 may report `Hermes Agent v0.11.0` but still lack `hermes dashboard --tui` in the installed checkout.
- Current upstream `NousResearch/hermes-agent` main may have the dashboard/TUI code before Travis's local fork/install does.
- The dashboard is a powerful local admin UI. Prefer Tailscale Serve tailnet-only; do not use Funnel/public exposure.
- Hermes hard-blocks some systemd control commands from agent execution. If restart is blocked, ask Travis to run the restart manually.

## 1. Verify installed capabilities

```bash
hermes --version
hermes dashboard --help
python3 - <<'PY'
try:
    import fastapi, uvicorn
    print('fastapi/uvicorn: OK')
except Exception as e:
    print('fastapi/uvicorn:', e)
try:
    import ptyprocess
    print('ptyprocess: OK')
except Exception as e:
    print('ptyprocess:', e)
PY
command -v tailscale
tailscale status | head -80
tailscale serve status
```

If `hermes dashboard --help` lacks `--tui`, use a separate upstream checkout rather than editing Travis's active custom Hermes repo.

## 2. Stage upstream dashboard-capable checkout

```bash
mkdir -p ~/src
rm -rf ~/src/hermes-agent-dashboard-main
git clone --depth=1 https://github.com/NousResearch/hermes-agent ~/src/hermes-agent-dashboard-main
cd ~/src/hermes-agent-dashboard-main
PYTHONPATH=$PWD ~/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main dashboard --help
```

Expected: help includes `--tui`.

## 3. Launch dashboard with embedded TUI

```bash
cd ~/src/hermes-agent-dashboard-main
HERMES_DASHBOARD_ACCEPT_HOSTS=tcf-ai.tail4aaeb8.ts.net \
HERMES_DASHBOARD_TRUST_PROXY_WS=1 \
PYTHONPATH=$PWD \
~/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main dashboard --tui --no-open --port 9119
```

Verify locally:

```bash
curl -sS --max-time 10 http://127.0.0.1:9119/ | head -c 150
curl -sS --max-time 10 http://127.0.0.1:9119/api/dashboard/themes | head -c 150
```

## 4. Tailscale Serve tailnet-only access

Expose localhost dashboard on a separate Tailscale HTTPS port:

```bash
sudo tailscale serve --bg --https 9120 http://127.0.0.1:9119
tailscale serve status
```

Travis's dashboard URL:

```text
https://tcf-ai.tail4aaeb8.ts.net:9120
```

If root is required, Tailscale may print:

```text
Use 'sudo tailscale serve ...'
To not require root, use 'sudo tailscale set --operator=$USER' once.
```

### Host header rejection fix

Native dashboard protects against DNS rebinding and may reject Tailscale Serve with:

```json
{"detail":"Invalid Host header. Dashboard requests must use the hostname the server was bound to."}
```

Patch the staged checkout to allow trusted Tailscale host aliases:

```python
# hermes_cli/web_server.py near _LOOPBACK_HOST_VALUES
def _extra_accepted_hosts() -> set[str]:
    raw = os.environ.get("HERMES_DASHBOARD_ACCEPT_HOSTS", "")
    return {h.strip().lower() for h in raw.split(",") if h.strip()}
```

Then in `_is_accepted_host`, before loopback checks:

```python
if host_only in _extra_accepted_hosts():
    return True
```

Run dashboard with:

```bash
HERMES_DASHBOARD_ACCEPT_HOSTS=tcf-ai.tail4aaeb8.ts.net
```

### WebSocket/TUI 403 fix

TUI chat websockets may return HTTP 403 through Tailscale because `/api/pty`, `/api/ws`, `/api/pub`, and `/api/events` restrict clients to loopback.

Patch the staged checkout:

```python
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


def _trusted_ws_client(client_host: str) -> bool:
    if not client_host or client_host in _LOOPBACK_HOSTS:
        return True
    return os.environ.get("HERMES_DASHBOARD_TRUST_PROXY_WS", "").lower() in {"1", "true", "yes"}
```

Replace each websocket guard:

```python
if client_host and client_host not in _LOOPBACK_HOSTS:
```

with:

```python
if client_host and not _trusted_ws_client(client_host):
```

Run dashboard with:

```bash
HERMES_DASHBOARD_TRUST_PROXY_WS=1
```

## 5. Persistent user systemd service

Write `~/.config/systemd/user/hermes-dashboard.service`:

```ini
[Unit]
Description=Hermes Native Web Dashboard with embedded TUI
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/home/tcf/src/hermes-agent-dashboard-main
Environment=PYTHONPATH=/home/tcf/src/hermes-agent-dashboard-main
Environment=HERMES_DASHBOARD_ACCEPT_HOSTS=tcf-ai.tail4aaeb8.ts.net
Environment=HERMES_DASHBOARD_TRUST_PROXY_WS=1
Environment=HERMES_DASHBOARD_TUI=1
Environment=PATH=/home/tcf/.hermes/hermes-agent/venv/bin:/home/tcf/.local/bin:/usr/local/bin:/usr/bin:/bin
Environment=PYTHONIOENCODING=utf-8
ExecStart=/home/tcf/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main dashboard --tui --no-open --port 9119
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
```

Start/enable:

```bash
systemctl --user daemon-reload
systemctl --user enable --now hermes-dashboard.service
systemctl --user status hermes-dashboard.service --no-pager
```

If agent execution is blocked from restarting services, tell Travis to run:

```bash
systemctl --user daemon-reload
systemctl --user restart hermes-dashboard.service
```

## 6. Install dashboard plugins

Hermes dashboard plugin discovery checks user plugins at:

```text
~/.hermes/plugins/<plugin-name>/dashboard/manifest.json
```

Install GumbyEnder Honcho plugin:

```bash
rm -rf ~/src/hermes-plugins
git clone --depth=1 https://github.com/GumbyEnder/hermes-plugins ~/src/hermes-plugins
mkdir -p ~/.hermes/plugins
ln -sfn ~/src/hermes-plugins/honcha-memory ~/.hermes/plugins/honcha-memory
```

Patch plugin for Travis's Honcho API port if needed:

```python
# ~/src/hermes-plugins/honcha-memory/dashboard/api.py
HONCHA_ROOT = Path(os.environ.get("HONCHO_ROOT", "~/.hermes/honcho")).expanduser()
HONCHA_API_URL = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
```

Verify syntax/tests:

```bash
node --check ~/src/hermes-plugins/honcha-memory/dashboard/dist/index.js
python3 -m py_compile ~/src/hermes-plugins/honcha-memory/dashboard/api.py
cd ~/src/hermes-plugins/honcha-memory
~/.hermes/hermes-agent/venv/bin/python -m pytest -q tests/test_api.py
```

Rescan plugin manifest without restart:

```bash
curl -sS http://127.0.0.1:9119/api/dashboard/plugins/rescan
curl -sS http://127.0.0.1:9119/api/dashboard/plugins | python3 -m json.tool | grep -A16 -B2 honcha
```

Important: manifest discovery can rescan at runtime, but backend plugin API routes are mounted on dashboard process startup. Restart dashboard after installing a backend plugin.

## 7. Honcho plugin environment verification

Travis's Honcho stack has used:

```text
honcho-api-1        host port 8001 -> container 8000
honcho-database-1   host port 5433 -> container 5432
honcho-redis-1      host port 6380 -> container 6379
honcho-deriver-1
```

Check:

```bash
docker ps --format '{{.Names}}\t{{.Ports}}' | grep -Ei 'honcho|postgres|memory|hermes'
docker exec honcho-database-1 psql -U honcho -d honcho -t -A -c "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;"
```

Directly test the plugin backend against the real DB before claiming it works:

```bash
cd ~/src/hermes-plugins/honcha-memory
~/.hermes/hermes-agent/venv/bin/python - <<'PY'
import asyncio, importlib.util
spec = importlib.util.spec_from_file_location('api', 'dashboard/api.py')
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
async def main():
    print('health', await mod.health())
    stats = await mod.get_stats()
    print('stats', {k: stats[k] for k in ['documents','messages','embeddings','queue_pending','healthy']})
    print('api_url', mod.HONCHA_API_URL)
asyncio.run(main())
PY
```

A nonzero `queue_pending` may make the plugin report `healthy: false`; this is the plugin's threshold, not necessarily a dashboard failure.

## Verification checklist

- `hermes dashboard --help` source being used includes `--tui`.
- Local root returns 200: `http://127.0.0.1:9119/`.
- Tailscale root returns 200: `https://tcf-ai.tail4aaeb8.ts.net:9120/`.
- `/api/dashboard/themes` returns JSON via local and Tailscale.
- `/chat` returns SPA HTML.
- WebSocket `/api/ws` connects locally; if Tailscale gives 403, apply the trusted proxy websocket patch and restart.
- `tailscale serve status` shows port 9120 tailnet-only, not Funnel.
- Plugin appears in `/api/dashboard/plugins` after rescan.
- Backend plugin routes work only after dashboard restart.

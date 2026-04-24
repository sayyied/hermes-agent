---
name: telegram-miniapp-setup
description: Setup guide for Hermes Telegram Mini App (community project)
category: devops
---

# Telegram Mini App Setup for Hermes

## Source
GitHub: https://github.com/clawvader-tech/hermes-telegram-miniapp
Cloned to: `/tmp/hermes-telegram-miniapp/`
Installed to: `~/.hermes/miniapp/index.html`

## Prerequisites
- Tailscale installed and authenticated (already done for nextcloud)
- Hermes gateway running (default port 8642)
- Telegram bot (BotFather)

## Setup Steps

### 1. Tailscale Funnel (HTTPS for Telegram's browser)
```bash
# Gateway is on port 8642. Funnel on 8643 avoids conflict with existing serve/funnel.
tailscale funnel --bg --https 8643 http://localhost:8642
```
URL: `https://tcf-ai.tail4aaeb8.ts.net:8643/`

### 2. Install Mini App files
```bash
mkdir -p ~/.hermes/miniapp
cp /tmp/hermes-telegram-miniapp/index.html ~/.hermes/miniapp/index.html
```

### 3. Gateway API endpoints (api_server.py)
Already added — see gateway run.py and api_server.py for:
- Telegram initData auth (HMAC-SHA256)
- `/api/model`, `/api/processes`, `/api/commands`, `/api/command`, `/api/debug`
- Static file serving for `/miniapp/index.html`

### 4. BotFather setup
- `/setmenubutton` → pick bot → set Mini App URL
  OR
- Use `/app` command in Telegram (sends web_app button)
  (Added CommandDef("app", ...) and `_handle_app_command` in gateway/run.py)
  NOTE: /app command requires gateway restart to load.

### 5. Menu button vs commands menu
Telegram only allows ONE menu button. Options:
- Web App button: loses quick command menu, gains one-tap Mini App
- Commands menu (default): use `/app` command for Mini App access (Option 2 — user preferred this)

## Key Files
- `~/.hermes/miniapp/index.html` — the Mini App
- `gateway/platforms/telegram.py` — `send_mini_app_button()` method
- `gateway/run.py` — `_handle_app_command()` handler
- `hermes_cli/commands.py` — `CommandDef("app", ...)` entry
- `tools/api_server.py` — all new API endpoints + Telegram auth

## Pitfalls
- Don't set menu button to web app AND keep commands — they're mutually exclusive
- Gateway must be restarted to load new endpoints
- DO NOT restart gateway without user permission (guardrail now blocks this anyway)
- Tailscale funnel on port 8643, gateway serves on 8642 — don't mix these up

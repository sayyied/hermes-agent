---
name: xurl-setup
description: Set up xurl (official X API CLI) with OAuth 2.0 PKCE authentication
triggers: [xurl setup, xurl auth, xurl install, twitter auth, x api setup]
---

# xurl Setup Guide

## Context
xurl is the official X API CLI from the xdevplatform team. It is completely separate from Nous — NOT a Nous Tool Gateway tool. It requires its own X Developer app credentials.

## Prerequisites
- X Developer account at https://developer.x.com/en/portal/dashboard
- An X Developer app configured as **Web App (confidential)** type

## Installation

```bash
curl -fsSL https://raw.githubusercontent.com/xdevplatform/xurl/main/install.sh -o /tmp/xurl-install.sh
bash /tmp/xurl-install.sh
```

Installs to `~/.local/bin/xurl`. If that's not in PATH:
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## X Developer Console App Configuration (CRITICAL)

These settings must be correct or OAuth will fail with "You weren't able to give access to the App":

1. **App type**: Must be **Web App (confidential)** — NOT "Native App (public client)". xurl registers with --client-secret, which requires confidential type.

2. **Callback URL**: Must be EXACTLY `http://localhost:8080/callback`. xurl listens on port 8080 for the OAuth callback.

3. **App permissions**: Needs at minimum **Read and Write**. Set under User authentication settings → App permissions.

4. **Website URL**: Any valid URL required (e.g., `https://example.com`).

## Auth Setup

```bash
# Register app (do NOT paste secrets in agent sessions — run this yourself)
xurl auth apps add Hermes --client-id YOUR_CLIENT_ID --client-secret YOUR_CLIENT_SECRET

# Complete OAuth flow (opens browser)
xurl auth oauth2
```

Verify: `xurl auth status`

## Reusing Existing X Developer App

If you already have an X Developer app (e.g., from x-bookmarks), you can reuse it BUT:
- x-bookmarks uses `http://localhost:8739/callback` (different port)
- xurl needs `http://localhost:8080/callback`
- Add BOTH callback URLs to the same app in the Developer Console
- x-bookmarks may use public client (no secret), xurl needs confidential (with secret) — change app type if needed

## Pitfalls
- **Port 8080 conflicts**: xurl's OAuth listener binds to 127.0.0.1:8080. If something else uses it (or a stale xurl process), auth fails. Kill stale processes first.
- **App type mismatch**: "Native App" (public client) registered with --client-secret will fail. Must be "Web App" (confidential).
- **Stale xurl processes**: Timed-out auth attempts leave xurl listening on 8080. `kill $(ss -tlnp | grep 8080 | grep -oP 'pid=\K[0-9]+')` to clean up.
- **NOT part of Nous Tool Gateway**: xurl is independent. The Tool Gateway covers web search, image gen, TTS, and browser only.
- **Secret safety**: Never read, print, or parse `~/.xurl` in agent sessions. Never use --verbose (exposes auth headers). Never pass --client-id/--client-secret flags in agent sessions.

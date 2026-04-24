---
name: hermes-relay-tailscale
description: "Set up Hermes-Relay when phone and server are on different networks using Tailscale"
version: 1.0.0
category: devops
triggers:
  - hermes-relay over tailscale
  - remote phone pairing
  - relay wss setup
---

# Hermes-Relay Tailscale Setup

## When to Use
- Phone and server are on different networks (not same LAN)
- User has Tailscale already configured on both devices
- `hermes-pair` advertises LAN IP, phone can't reach it

## Problem
`hermes-pair` auto-detects the LAN IP for both the API server and relay URL. When the phone is remote (mobile data, different WiFi), it can't reach the LAN IP. Even with Tailscale providing connectivity, the app requires `wss://` (TLS WebSocket) while the relay runs with `--no-ssl`.

## Procedure

### 1. Verify Tailscale is active on both devices
```bash
tailscale status
```
Look for the phone's hostname with `active` status.

### 2. Check relay binds to all interfaces
```bash
ss -tlnp | grep 8767
```
Expect `0.0.0.0:8767` (not `127.0.0.1:8767`).

### 3. Expose relay via Tailscale serve (TLS termination)
The relay runs `--no-ssl`, so the app (expecting `wss://`) will time out on plain `ws://`. Use Tailscale serve to terminate TLS:

```bash
sudo tailscale serve --bg --https 7772 http://127.0.0.1:8767
```

**Important:** `tailscale serve` requires root. Pick a port not already in use — check `tailscale serve status` first. Port 443 is often already taken. The syntax is `--https PORT http://localhost:RELAY_PORT` (no path argument — old docs showing `/relay` path are wrong).

This makes the relay reachable at `wss://<hostname>.tailNNNNN.ts.net:7772/`.

### 4. Pair the phone manually
Generate a fresh code:
```bash
hermes-pair --no-qr
```

In Hermes-Relay app → Settings → Connection → Manual Entry:

| Field | Value |
|---|---|
| API Server | `http://<TAILSCALE_IP>:8000` |
| Relay URL | `wss://<hostname>.tailNNNNN.ts.net:7772` |
| Pairing Code | (from `hermes-pair` output) |

**Critical corrections from testing:**
- **API server port is 8000** (Cognee), NOT 8642. Port 8642 is the Tailscale Funnel proxy target which may have nothing listening.
- **`--host` flag only accepts IPs/hostnames** — passing a full URL like `https://...` creates a malformed URL (`http://https://...`). Just use `--no-qr` and enter URLs manually.
- **Relay URL is NOT overridable via CLI** — must be entered manually in the app regardless.

### 5. Verify connection
```bash
hermes-status
```
Expect `phone_connected: true`.

## Known Bug: FrozenList/tuple TypeError breaks API server (aiohttp 3.13+)

**Symptom:** After installing hermes-relay, the gateway logs show every 5 minutes:
```
ERROR gateway.platforms.api_server: [Api_Server] Failed to start API server: 'tuple' object has no attribute 'freeze'
```
Port 8642 never comes up. The Android app can't create chat sessions.

**Root cause:** hermes-relay's bootstrap patch (`hermes_relay_bootstrap/_command_middleware.py`) monkey-patches `web.Application.__setitem__` to intercept `api_server_adapter`. When it installs command middleware, line 671-672 unpacks `_middlewares` (a `FrozenList`) into a plain tuple:
```python
existing = getattr(app, "_middlewares", ())
app._middlewares = (*existing, middleware)  # Converts FrozenList → tuple
```
aiohttp 3.13+ calls `.freeze()` on `_middlewares` at `AppRunner.setup()`, but tuples don't have `.freeze()`.

**Fix:** Edit `~/.hermes/hermes-relay/hermes_relay_bootstrap/_command_middleware.py` around line 671:
```python
# OLD (broken):
existing = getattr(app, "_middlewares", ())
app._middlewares = (*existing, middleware)

# NEW (fixed):
existing = getattr(app, "_middlewares", None)
if existing is not None and hasattr(existing, "append"):
    existing.append(middleware)
else:
    app._middlewares = (*existing, middleware) if existing else (middleware,)
```

**Verify fix:**
```bash
# After restart, port 8642 should come up
ss -tlnp | grep 8642
curl -s http://localhost:8642/health
```

**Note:** The API server (port 8642) is separate from Cognee (port 8000). The API server is what the Android app uses for chat sessions.

## Pitfalls
- `hermes-pair --host` only overrides the API server, NOT the relay URL — you must manually enter the relay URL in the app
- The app requires `wss://` (TLS) — plain `ws://` over Tailscale times out even though Tailscale itself is encrypted
- Tailscale serve needs `sudo` (or `sudo tailscale set --operator=$USER` to grant non-root access)
- Check `tailscale serve status` for port conflicts before picking a port
- The relay listens on `0.0.0.0:8767` by default — if changed to `127.0.0.1`, Tailscale serve proxy still works (proxies from localhost)
- **Gateway API server (port 8642) may be broken** by hermes-relay's bootstrap patch on aiohttp 3.13+ — see "Known Bug" section above for fix
- Pairing codes are one-shot and expire in 10 minutes — re-run `hermes-pair --no-qr` if expired
- UFW/ts-input rules: Tailscale interface traffic is ACCEPTed by default via `ts-input` chain — no firewall changes needed for Tailscale traffic
- **Gateway doesn't expose a REST API** for direct chat creation — it's a messaging bridge (Telegram/WhatsApp). If the app can't create sessions, it may need the provider's inference API base URL directly

## Known Bug: Relay rate-limits localhost (breaks Tailscale Funnel)

**Symptom:** Relay logs show repeated:
```
WebSocket from blocked IP 127.0.0.1 — rejecting
GET /ws HTTP/1.1" 429
```
The app can't connect to the relay even though Tailscale serve is configured correctly. Restarting the relay fixes it temporarily, but the block returns quickly because the app's health check retries accumulate failures.

**Root cause:** Tailscale Funnel proxies all traffic through localhost (`127.0.0.1`). The relay's rate limiter treats each failed auth (expired code, app retry) as a strike against `127.0.0.1`. After enough strikes, ALL connections through the Funnel are blocked — including legitimate ones.

**Fix:** Edit `~/.hermes/hermes-relay/plugin/relay/server.py` around line 1413-1418. Skip rate limiting for localhost:

```python
# OLD:
if server.rate_limiter.is_blocked(remote_ip):
    logger.warning("WebSocket from blocked IP %s — rejecting", remote_ip)
    raise web.HTTPTooManyRequests(...)

# NEW:
if remote_ip not in ("127.0.0.1", "::1") and server.rate_limiter.is_blocked(remote_ip):
    logger.warning("WebSocket from blocked IP %s — rejecting", remote_ip)
    raise web.HTTPTooManyRequests(...)
```

Restart the relay after patching.

## Known Issue: API server returns 401 when TELEGRAM_BOT_TOKEN is set

**Symptom:** The API server returns `{"error": {"message": "Invalid API key", ...}}` (401) even though `API_SERVER_KEY` is not configured. The user expects the API server to work without auth.

**Root cause:** The `_check_auth` method (line 493) allows unauthenticated access only when BOTH `API_SERVER_KEY` and `TELEGRAM_BOT_TOKEN` are unset:
```python
if not self._api_key and not os.getenv("TELEGRAM_BOT_TOKEN"):
    return None  # Allow
```
If Telegram is configured (which it usually is), the API server enforces auth.

**Fix:** Set `API_SERVER_KEY` in `~/.hermes/.env` and pass it in the app:
```bash
# Generate a key
openssl rand -hex 32
# Add to .env
echo "API_SERVER_KEY=<generated-key>" >> ~/.hermes/.env
```
Enter the same key in the Hermes-Relay app's API key field. Restart the gateway.

## Known Bug: /v1/runs returns JSON instead of SSE (Android app stream error)

**Symptom:** App shows: `Stream error: Invalid content-type: application/json; charset=utf-8`

**Root cause:** The `/v1/runs` endpoint always returns JSON (202 with run_id), even when `stream: true`. The Android app expects SSE (`text/event-stream`) directly from the POST response.

**Fix:** Edit `~/.hermes/hermes-agent/gateway/platforms/api_server.py` in `_handle_runs()`. Before the final `return web.json_response(...)`, add a streaming branch:

```python
stream = body.get("stream", False)
if stream:
    response = web.StreamResponse(
        status=200,
        headers={
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
    await response.prepare(request)
    try:
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=30.0)
            except asyncio.TimeoutError:
                await response.write(b": keepalive\n\n")
                continue
            if event is None:
                await response.write(b": stream closed\n\n")
                break
            payload = f"data: {json.dumps(event)}\n\n"
            await response.write(payload.encode())
    except Exception as exc:
        logger.debug("[api_server] SSE stream error for run %s: %s", run_id, exc)
    finally:
        self._run_streams.pop(run_id, None)
        self._run_streams_created.pop(run_id, None)
    return response

return web.json_response({"run_id": run_id, "status": "started"}, status=202)
```

## Verification
```bash
# Health check via Tailscale IP
curl -s http://<TAILSCALE_IP>:8767/health

# Health check via Tailscale serve (TLS)
curl -sk https://<hostname>.tailNNNNN.ts.net:7772/health

# Phone status
hermes-status
```

## Cleanup
Remove the Tailscale serve rule:
```bash
sudo tailscale serve --https 7772 off
```

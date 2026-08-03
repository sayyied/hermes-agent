---
name: loopback-operator-ui-operations
description: Use for loopback UIs exposed through Tailscale Serve.
author: Sayeeda
version: 1.0.0
---

# Loopback Operator UI Operations

## Trigger

Use when a local-first browser UI exists but the operator needs to understand its function, identify the live entrypoint, make it reachable through a tailnet-only URL, or diagnose a page that serves static HTML while real data routes are slow or broken.

This skill applies to private operator workbenches, local admin consoles, evidence/review UIs, and other applications intentionally bound to `127.0.0.1`.

## Core boundaries

- Identify the product and active server before touching an existing Tailscale port. Multiple local UIs can coexist.
- Keep the canonical application bound to loopback unless its product contract explicitly allows a remote bind.
- Use Tailscale Serve tailnet-only for private data. Never use Funnel merely to obtain a convenient URL.
- A working root page proves only static delivery. Required data/API routes must be exercised against live state.
- `Host`, `Origin`, mutation-token, authentication, and body-size checks are independent. Do not weaken all of them to solve one proxy failure.
- Tailscale routing and backend persistence are separate claims. Do not install or modify systemd/autostart without explicit approval.
- Treat live private data access as an explicit authorization boundary; a request for a tailnet link authorizes that access path, not unrelated publication or public exposure.

## Active-path discovery

1. Locate the product's normal UI command and server implementation.
2. Confirm the package/module imported by the running interpreter, not merely a source copy.
3. Map listeners to process command lines, working directories, and service cgroups.
4. Inspect current Tailscale Serve routes before assigning or reusing a port.
5. Verify the intended database/configuration source without printing credentials or private records.
6. Distinguish nearby unrelated UIs by PID, command, port, and product title.

## Local verification first

Before adding remote access:

1. Start the UI through its normal entrypoint with browser auto-open disabled.
2. Verify `/`, static assets, and session/bootstrap endpoints locally.
3. Exercise every required product destination with live data.
4. Measure response times. Static HTTP 200 with a hanging Home/API route is not a working UI.
5. Verify a deliberately unauthenticated mutation remains denied.

## Host and Origin failures behind Tailscale

Strict loopback servers often expect:

- `Host: 127.0.0.1:<port>` on every request;
- `Origin: http://127.0.0.1:<port>` on mutations.

Tailscale Serve can successfully reach the process while the application returns `400 invalid_host` or `403 invalid_origin` because the browser uses the tailnet HTTPS origin.

Preferred remediation order:

1. Use an application-supported explicit trusted-proxy/trusted-origin setting while retaining loopback bind.
2. If the product has no such setting and the user explicitly authorized tailnet access, use a narrow loopback-only adapter that rewrites only `Host` and `Origin` to the canonical loopback origin.
3. Preserve request method, path, body limits, mutation token, security headers, and response status.
4. Bind the adapter to loopback and expose only that adapter through tailnet-only Serve.
5. Do not describe the adapter as authentication. Tailnet membership is the network access boundary; application authorization still matters.

## Live SQLite performance pitfall

A local UI can become unusable when ordinary page loads execute heavyweight diagnostics against a large canonical database.

A recurring example is `PRAGMA integrity_check` inside Home/System health rendering. On multi-gigabyte SQLite stores this can take tens of seconds or minutes, even though normal indexed operator queries are fast.

Correct pattern:

- Keep full integrity verification on the explicit health/diagnostic command.
- Add an explicit lightweight health mode for page loads that checks connectivity, schema/migration posture, and required tables without claiming full integrity verification.
- Return truthful fields such as `integrity_check_performed: false` and `integrity_check: not_checked`.
- Preserve full-check defaults for existing CLI/service contracts.
- Add tests proving UI paths request lightweight health and explicit diagnostics still perform the full check.
- Benchmark Home/System against the real database after the change; fixture-only tests do not prove live responsiveness.

Do not hide or relabel a skipped integrity check as `ok`.

## Remote verification

Verify through the actual tailnet URL:

- root HTML and expected product title;
- session/bootstrap response without printing tokens;
- every required data route and its response time;
- static assets;
- intentionally unauthenticated mutation returns the expected denial;
- Tailscale Serve status says `tailnet only`;
- no Funnel exposure exists for that port;
- local canonical UI and adapter still listen only on loopback.

## Delivery language

Explain the UI by user workflows, not implementation modules:

- what Home/Attention shows;
- how cited recall works;
- what decisions/mutations are possible;
- where lifecycle, provenance, Council/autonomy, and system/writeback state appear;
- which operations are real canonical mutations versus read-only inspection.

Give the verified tailnet URL near the top. State whether the backend is persistent or merely running for the current session.

## References

- `references/cmc-tailnet-ui-and-live-db-performance.md` — CMC/Mnemoir active-path, proxy, and multi-gigabyte SQLite example.

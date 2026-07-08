---
name: remote-oauth-mcp-onboarding
description: Onboard OAuth-protected remote MCP servers into Hermes safely, including discovery probes, config staging, PKCE login, non-interactive gateway handoff, and post-auth verification.
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [hermes, mcp, oauth, pkce, remote-mcp, onboarding, security]
---

# Remote OAuth MCP Onboarding

Use this when adding a hosted/remote MCP server to Hermes where the endpoint is protected by OAuth or exposes sensitive account actions. Examples include finance/trading, payments, issue trackers, CRM, productivity suites, or any third-party account integration.

## Objectives

- Confirm the endpoint is actually an MCP endpoint before changing config.
- Discover OAuth/resource metadata instead of guessing auth shape.
- Minimize exposed tool surface, especially for mutating or financial systems.
- Stage config with backup and a rollback path.
- Complete OAuth via the right interaction mode for the current platform.
- Verify with `hermes mcp list/test` and, when safe, tool discovery before claiming success.

## Safety gate

Before enabling a remote MCP connected to a sensitive account, separate these decisions:

1. **Stage only** — write config with `enabled: false` so it cannot load yet.
2. **Enable + authenticate** — write config with `enabled: true` and start OAuth.
3. **Manual only** — provide commands and safety notes without changing config.

For finance/trading MCPs, do not treat OAuth as routine. It can grant agent access to live account data or actions. Ask for an explicit onboarding mode unless the user already gave clear authorization.

## Discovery sequence

1. Probe basic HTTP behavior:
   - `OPTIONS <mcp-url>` for allowed methods and CORS headers.
   - A minimal JSON-RPC `POST` initialize request to confirm the auth challenge.
2. Inspect `WWW-Authenticate` on `401 Unauthorized`.
   - Look for `Bearer resource_metadata="..."`.
3. Fetch OAuth protected-resource metadata:
   - `/.well-known/oauth-protected-resource/...`
   - Capture `resource`, `authorization_servers`, `scopes_supported`, and bearer methods.
4. Fetch OAuth authorization-server metadata:
   - `/.well-known/oauth-authorization-server`
   - If needed, also try path-scoped metadata such as `/.well-known/oauth-authorization-server/<path>`.
   - Capture `authorization_endpoint`, `token_endpoint`, `registration_endpoint`, supported grants, PKCE challenge methods, and token auth methods.

Do not invent OAuth URLs or scopes. Use metadata returned by the service.

## Hermes config pattern

Prefer the CLI first:

```bash
hermes mcp add <name> --url <https://remote.example/mcp> --auth oauth
```

If the CLI cannot complete because OAuth needs interaction, it may decline to save config. In that case, back up config and add the minimal server entry manually:

```yaml
mcp_servers:
  <name>:
    url: "https://remote.example/mcp"
    auth: oauth
    enabled: true
    timeout: 300
    connect_timeout: 300
    tools:
      resources: false
      prompts: false
```

For sensitive systems, keep resources/prompts disabled unless there is a reason to expose them. After auth, use `hermes mcp configure <name>` to narrow native tools with an allowlist.

## Non-interactive platform OAuth handoff

Telegram/gateway sessions often cannot complete initial OAuth because Hermes needs a browser redirect or pasted callback URL. The reliable pattern is:

1. Start login in a tracked PTY background process:

```bash
hermes mcp login <name>
```

2. Read the printed authorization URL.
3. Send the user only the URL plus precise instructions:
   - open the URL;
   - approve in the provider UI;
   - if the browser lands on a failed `127.0.0.1:<port>/callback?...` page, copy the full redirected URL or the `?code=...&state=...` portion;
   - paste it back into the chat.
4. Submit the pasted redirect to the waiting process stdin.
5. Verify with:

```bash
hermes mcp test <name>
hermes mcp list
```

Pitfall: a foreground non-PTY command may report `non-interactive environment and no cached tokens found`. That is not proof the MCP server is broken. It means initial OAuth needs an interactive browser/paste handoff.

Pitfall: if `hermes mcp login <name>` times out around 40s even though the server config has a larger `connect_timeout`, inspect `hermes_cli/mcp_config.py::_probe_single_server`. Affected versions hard-default the CLI probe to `connect_timeout=30`, then call `_run_on_mcp_loop(..., timeout=connect_timeout + 10)`, ignoring `mcp_servers.<name>.connect_timeout`. Fix by making the probe default `None` and resolving `float(config.get("connect_timeout", 30))` before scheduling. Then py-compile and run the MCP config tests before retrying OAuth.

## Post-auth tool-surface reduction

After OAuth succeeds:

1. Run tool discovery/configuration.
2. Prefer `tools.include` for sensitive servers.
3. Disable or exclude destructive tools by default.
4. Ask for explicit user approval before invoking account-changing tools, especially orders, transfers, deletions, refunds, postings, or external sends.

## Verification before reporting done

A correct closeout states:

- endpoint/auth metadata verified;
- config file backup path;
- server name and enabled state;
- OAuth completed or still waiting for user redirect;
- exact verification command output, or the blocker that prevents it;
- remaining safety action, usually tool allowlisting after discovery.

## References

- `references/robinhood-trading-mcp-2026-06-24.md` — concrete Robinhood trading MCP metadata and Hermes onboarding transcript pattern.

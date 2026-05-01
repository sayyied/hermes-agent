---
name: claude-code-mcp-setup
description: Configure and verify Claude Code MCP servers, especially web-development MCPs such as shadcn, Figma, and Sentry. Covers discovery, official-doc lookup, fallback from failed plugin installs, safe manual ~/.claude.json edits, and authentication/verification.
---

# Claude Code MCP setup

Use this skill when the user asks to install, configure, audit, or troubleshoot MCP servers for Claude Code/Codex-style web development workflows.

## Core principles

1. Use the todo tool for multi-server setup.
2. Discover the active client/config before editing anything.
3. Prefer official provider docs and official endpoints.
4. Verify with `claude mcp list` and `claude mcp get <name>`.
5. Do not claim OAuth-backed MCPs are usable until they show connected/authenticated.
6. If manually editing config, back up the config first and redact secrets in any report.

## Discovery

Run:

```bash
command -v claude || true
claude mcp --help 2>&1 | sed -n '1,240p'
claude mcp list 2>&1
```

Also search likely config locations when needed:

```bash
# Use search_files/read_file tools rather than shell find/cat where available.
# Likely Claude Code config path found in practice:
~/.claude.json
```

In this environment, `claude mcp add ...` writes local/private project config under `projects["/home/tcf"].mcpServers` in `/home/tcf/.claude.json`.

## shadcn MCP

Official docs: https://ui.shadcn.com/docs/mcp

Recommended Claude Code command:

```bash
claude mcp add shadcn -- npx shadcn@latest mcp
```

Equivalent project `.mcp.json` shape from shadcn docs:

```json
{
  "mcpServers": {
    "shadcn": {
      "command": "npx",
      "args": ["shadcn@latest", "mcp"]
    }
  }
}
```

Verify:

```bash
claude mcp list 2>&1
claude mcp get shadcn 2>&1
npx --yes shadcn@latest mcp --help 2>&1 | sed -n '1,160p'
```

Expected status after install: `✓ Connected`.

## Figma MCP

Official docs:
- https://help.figma.com/hc/en-us/articles/39888612464151-Claude-Code-and-Figma-Set-up-the-MCP-server
- https://help.figma.com/hc/en-us/articles/32132100833559-Guide-to-the-Figma-MCP-server

Preferred documented plugin command may be:

```bash
claude plugin install figma@claude-plugins-official
```

Pitfall: this can fail with `Plugin "figma" not found in marketplace "claude-plugins-official"`. If it fails, use the remote MCP endpoint manually:

```bash
claude mcp add --transport http figma https://mcp.figma.com/mcp
```

Expected status before interactive login: `! Needs authentication`.

User must complete OAuth interactively inside Claude Code:

```text
/mcp
```

Then select/authenticate Figma. Do not type credentials for the user.

## Sentry MCP

Official docs: https://docs.sentry.io/ai/mcp/

Cloud endpoint:

```text
https://mcp.sentry.dev/mcp
```

Try:

```bash
claude mcp add --transport http sentry https://mcp.sentry.dev/mcp
```

Pitfall: in this environment the command timed out/hung. Do not blindly retry a blocked timeout. Instead, back up `/home/tcf/.claude.json` and manually add the HTTP server config if needed.

Manual config entry under the current project:

```json
"sentry": {
  "type": "http",
  "url": "https://mcp.sentry.dev/mcp"
}
```

Expected status before interactive login: `! Needs authentication`.

User must complete OAuth interactively inside Claude Code:

```text
/mcp
```

Then select/authenticate Sentry.

For self-hosted Sentry, use the stdio server with token/host per Sentry docs instead of the cloud endpoint. Required scopes documented by Sentry include org/project/team/event scopes; never expose the token in chat.

## Safe manual config edit pattern

If `claude mcp add` fails or times out, use Python to back up and edit JSON rather than shell text manipulation:

```python
import json, os, shutil, time
p=os.path.expanduser('~/.claude.json')
backup=p+'.bak-mcp-'+time.strftime('%Y%m%d-%H%M%S')
shutil.copy2(p, backup)
with open(p) as f: data=json.load(f)
proj=data.setdefault('projects',{}).setdefault('/home/tcf',{})
servers=proj.setdefault('mcpServers',{})
servers['sentry']={'type':'http','url':'https://mcp.sentry.dev/mcp'}
with open(p,'w') as f: json.dump(data,f,indent=2)
print('backup', backup)
```

Adjust project path if `claude mcp add` reports a different project scope.

## Verification checklist

Run:

```bash
claude mcp list 2>&1
claude mcp get shadcn 2>&1
claude mcp get figma 2>&1
claude mcp get sentry 2>&1
```

Report each server with one of:
- connected
- configured but needs authentication
- failed/not configured

For OAuth-backed HTTP MCPs, `Needs authentication` is a successful config state but not a complete usable state. Tell the user to open Claude Code and run `/mcp` to authenticate.

## Current Travis web-dev baseline

Travis has Context7 and GitHub available for web development. GitHub pushes deploy through his Netlify account and auto-update his website. Browser Harness is preferred as the default browser automation layer for agent hands; Playwright is mainly for formal regression/CI browser tests.

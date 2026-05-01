---
name: touchdesigner-mcp-setup
description: Research, install, and verify Hermes TouchDesigner MCP integration via the official optional touchdesigner-mcp skill and twozero.tox. Use when the user asks how to get Hermes controlling TouchDesigner, references the Nous TouchDesigner demo, or wants real-time creative-coding control from Hermes.
version: 1.0.0
author: Sayeeda
metadata:
  hermes:
    tags: [touchdesigner, mcp, twozero, creative-coding, hermes, setup]
---

# TouchDesigner MCP setup for Hermes

Use this when Travis asks about the Nous/Hermes TouchDesigner demo, “how do we get this?”, or setting up Hermes to control TouchDesigner.

## Key finding

The relevant official optional Hermes skill is `touchdesigner-mcp`.

Docs page:
`https://hermes-agent.nousresearch.com/docs/user-guide/skills/optional/creative/creative-touchdesigner-mcp`

It controls a running TouchDesigner instance through twozero MCP on port `40404`.

Architecture:

```text
Hermes Agent -> MCP (Streamable HTTP) -> twozero.tox (port 40404) -> TouchDesigner Python
```

## Preferred discovery route

If the source is a public X link and the user asks to “review/get/report,” prefer public web/search extraction over xurl unless authenticated X API access is explicitly needed. Search queries that worked:

```text
Nous Research Hermes TouchDesigner skill macbethAI
site:hermes-agent.nousresearch.com/docs touchdesigner-mcp Hermes Agent TouchDesigner MCP skill install
TouchDesigner twozero MCP GitHub twozero.tox port 40404
```

Useful public sources:

- Hermes skill page: `https://hermes-agent.nousresearch.com/docs/user-guide/skills/optional/creative/creative-touchdesigner-mcp`
- Optional skills catalog: `https://hermes-agent.nousresearch.com/docs/reference/optional-skills-catalog`
- twozero docs/download: `https://www.404zero.com/twozero`

## Installation workflow

1. Install the optional Hermes skill:

```bash
hermes skills install official/creative/touchdesigner-mcp
```

If run in a non-interactive agent terminal, this may stop at:

```text
Install 'touchdesigner-mcp'?
Confirm [y/N]: Installation cancelled.
```

Use an interactive PTY or have Travis run it locally if confirmation cannot be answered cleanly.

2. Run the skill setup script:

```bash
bash "${HERMES_HOME:-$HOME/.hermes}/skills/creative/touchdesigner-mcp/scripts/setup.sh"
```

Expected setup responsibilities:

- check whether TouchDesigner is running
- download/cache `twozero.tox`
- add `twozero_td` MCP server to Hermes config if missing
- test MCP connection on port `40404`
- report remaining manual TouchDesigner steps

3. Manual TouchDesigner setup:

- Open TouchDesigner.
- Drag `~/Downloads/twozero.tox` into the TouchDesigner network editor.
- Click `Install`.
- In twozero settings, go to `mcp`.
- Set `auto start MCP` to `Yes`.
- Keep default MCP base port as `40404` unless there is a conflict.
- Restart TouchDesigner if needed.
- Restart Hermes so the MCP server is discovered.

4. Verify MCP readiness:

```bash
nc -z 127.0.0.1 40404 && echo "twozero MCP: READY"
```

Health endpoint documented by Hermes/twozero:

```text
http://localhost:40404/mcp
```

## Environment constraints

TouchDesigner/twozero is a GUI desktop dependency. The twozero docs list supported systems as:

- Windows 10+ modern gaming-class machine
- macOS M1 or higher, macOS 10.14+
- TouchDesigner Free/Commercial/Pro, minimum build `2025.32280`

If Hermes is running on Linux server/Termux, do not imply TouchDesigner can run there directly. The likely setup is:

- Hermes and TouchDesigner on the same Windows/Mac machine, or
- TouchDesigner on Windows/Mac with Hermes able to reach the MCP server via localhost forwarding, SSH tunnel, or Tailscale-style private network.

## Reporting checklist

When reporting back to Travis, include:

- The exact skill name: `touchdesigner-mcp`.
- Install command: `hermes skills install official/creative/touchdesigner-mcp`.
- Setup command: `bash "${HERMES_HOME:-$HOME/.hermes}/skills/creative/touchdesigner-mcp/scripts/setup.sh"`.
- Manual TouchDesigner/twozero steps.
- Port/endpoint: `40404`, `http://localhost:40404/mcp`.
- Current local status: whether the skill is installed, whether setup was run, and whether port `40404` is reachable.
- Any OS mismatch: TouchDesigner requires Windows/macOS; server-side Linux alone is not enough.

## Pitfalls

- Do not confuse generic third-party `touchdesigner-mcp` GitHub projects with the Hermes official optional skill unless comparing alternatives.
- Do not claim the MCP is working until port `40404` or the `/mcp` endpoint verifies.
- Do not guess TouchDesigner operator parameter names when using the actual skill. The official skill says to call `td_get_par_info` first because TD 2025.32 parameter names may differ from training data.
- Prefer native MCP tools over arbitrary TD Python once the MCP is active.

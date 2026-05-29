---
name: agentic-platform-planning
description: "Plan agent-native platforms/workspaces: messaging-to-command-center transitions, human-agent orchestration, MCP/tool governance, desktop/mobile scope, evidence-first UX, and wiki/spec generation."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [product-strategy, agentic-workspace, messaging, mcp, desktop, android, orchestration]
    related_skills: [seven-profiles, android-app-architecture, android-background-work-notifications]
---

# Agentic Platform Planning

## Overview

Use this skill when Travis asks to design, evaluate, or document an agent-native platform, workspace, messaging replacement, command center, or collaboration system for humans + AI agents. The class includes product strategy, architecture framing, MVP scope, security/tool governance, desktop/mobile UX boundaries, and durable wiki/spec creation.

The preferred framing is usually not "build another chat app." For agentic systems, messaging is a module; orchestration is the product.

## When to Use

- Designing a platform beyond Telegram/Slack/Discord for Hermes, Sayeeda, The Seven, or agent teams.
- Comparing Canopy/CanopyKit, Matrix, Slack, Telegram, Discord, or similar collaboration substrates.
- Planning an agentic command center, local-first workspace, task/objective system, or agent runtime dashboard.
- Defining MCP/tool permission models, approval flows, evidence packets, runtime health, or human-agent handoff workflows.
- Designing first-class slash/skill command systems, command palettes, compact notifications, and tool/MCP activity streams.
- Designing realtime human+agent collaboration primitives: typing indicators, in-chat popups, structured tool/skill streaming, @mention routing, group response modes, and loop prevention.
- Turning strategy conversations and generated docs into a wiki/spec package.
- Creating a prototype handoff prompt for agents/builders.

## Strategic Default

Start from this thesis unless the user explicitly chooses a different product direction:

> Build an owned, agent-native workspace and command center, not a generic messaging clone.

Telegram/Slack/Discord can remain bridge, notification, and lightweight reply surfaces during early versions. The new platform should win on structured, auditable agentic work:

- objectives
- tasks
- handoffs
- approvals
- agent runs
- tool calls
- evidence packets
- runtime health
- costs/budgets
- decisions and dissent
- artifacts and source references

## Framing Guardrails

- Prefer "move beyond Telegram/Slack as limiting surfaces" over "build a Telegram replacement" unless Travis explicitly asks for a replacement.
- Treat Canopy/CanopyKit as references and pattern sources, not default fork targets.
- Do not reduce Android to a notification sidecar. Preserve Android as a first-class mobile client/daily-driver while still assigning heavy execution to host/server/desktop.
- Separate chat messages from activity cards, popups/toasts, audit logs, evidence artifacts, and debug traces. Do not force every operational event into the transcript.

## Discovery Checklist

Before proposing a build plan, identify:

1. First daily workflow: Buildroom ops, research, trading bot monitoring, development, council management, etc.
2. First user: Travis alone, trusted small team, public users, internal ops team.
3. First bridge: Telegram, GitHub, cron/jobs, email, Slack/Discord, webhooks.
4. First client: local web, Tauri desktop, CLI/TUI, existing Hermes dashboard, Android companion.
5. First data model: files, SQLite, Postgres event store, hybrid.
6. First safe tools: task creation, local artifact writing, draft replies, read-only diagnostics, doc search.
7. Approval boundaries: external sends, shell, provider/auth/env changes, gateway restarts, spend, file writes outside workspace.
8. Privacy model: local-only, agent-readable workspace, private/no-agent labels, encrypted backup later.

## Product Principles

1. **Objectives over channels**
   - Organize primary navigation around objectives, tasks, decisions, and evidence, not endless rooms.

2. **Agents as first-class principals**
   - Agents need identities, mandates, current work, health, permissions, budget, outputs, blockers, and audit trails.

3. **Evidence-first completion**
   - Completed work requires a completion reference and evidence packet, not just an agent saying "done."

4. **Verdict-first UX**
   - Default to concise executive verdicts with expandable evidence. Raw logs belong behind evidence/debug views.

5. **Tool/MCP governance is a security boundary**
   - The LLM proposes; policy decides; the human approves risky actions; the gateway executes; the audit log records.

6. **Desktop is the command center**
   - Fast searchable workspace, objective views, agent roster, runtime health, evidence browser, command bar.

7. **Android is first-class mobile UX**
   - Do not minimize Android as an afterthought or weak sidecar. For Travis, phone usage is dominant, so Android should directly connect to the host platform and provide the mobile form of the core experience: channels/DMs, approvals, capture, concise status, command palette, activity cards, pause/kill controls, and realtime collaboration cues. Heavy/long-running execution can remain host/server/desktop-side.

8. **Bridge before replacing**
   - Use existing messaging systems during validation. Add native messaging only where bridges block the agentic workflow.

## Realtime Collaboration Primitives

For human+agent messaging/workspace products, treat these as core platform primitives rather than optional polish:

1. In-chat/system popups for operational events: memory/user updates, skill created/patched/loaded, context compaction count, tool permission requested/completed, model/provider changes, agent pause/resume, and cost thresholds.
2. Typing/presence states for humans and agents. Agent states should include reading context, thinking, typing, using tool, waiting on tool, waiting on human, streaming output, and blocked.
3. Structured tool/skill streaming as activity cards with actor, action, tool/skill, status, elapsed time, approval requirement, output artifact, and expandable details.
4. Streaming verbosity modes: quiet, compact, detailed, debug; configurable per workspace/channel/thread/user.
5. @mention routing and group response modes so every agent does not answer every group message.
6. Loop prevention: origin classification, eligibility checks, trace IDs, TTL/max-depth, dedupe keys, cooldowns, quoted-text separation, and hard silence when ineligible.

Important pitfall: if an agent is not eligible to respond, emit nothing. No "ignored," no blank message, no suppression marker, and no copied runtime/platform warning.

## Command Layer Requirements

Do not inherit Telegram's command-list cap in owned platforms. Make commands unlimited, searchable, contextual, permission-aware, mobile-friendly, and connected to Hermes skills/tools/MCP where appropriate.

Minimum command surfaces:

- slash autocomplete
- universal command palette
- skill commands
- media generation commands
- model/provider/status commands
- cron/job commands
- tool/MCP commands
- notification and stream controls
- approval commands

Useful controls:

```text
/agents on|off|mention_only|coordinator
/stream quiet|compact|detailed|debug
/popups on|off|compact
/typing on|off
/loop_guard status
/loop_guard mode mention_only
```

## Recommended Wiki / Spec Shape

For a substantial planning session, create a local wiki instead of leaving the answer trapped in chat. Recommended directory shape:

```text
<project>-wiki/
  README.md
  01-executive-verdict.md
  02-reference-findings.md
  03-product-ux-strategy.md
  04-technical-architecture.md
  05-agent-runtime-orchestration.md
  06-mcp-tool-governance.md
  07-security-privacy.md
  08-desktop-client.md
  09-android-companion.md
  10-mvp-build-plan.md
  11-risks-anti-goals.md
  12-open-questions-decisions.md
  13-prototype-build-handoff.md
  source-documents/
    README.md
    <original-generated-docs>.md
```

Include a prototype handoff prompt in a fenced code block because Travis prefers reusable prompts with copy-code affordance on Telegram.

## Wiki Creation Workflow

1. Gather source docs and prior answer content.
2. Preserve original docs under `source-documents/`.
3. Synthesize class-level pages rather than dumping one huge transcript.
4. Include an executive README with reading order.
5. Add open questions and proposed ADRs.
6. Add a prototype build handoff prompt.
7. Verify files exist and count them before reporting completion.

### Timeout Pitfall

Large wiki writes can time out if handled as one sprawling operation or if a tool wrapper returns a shape different from expected. Prefer deterministic file IO and verify quickly:

- Use direct file reads when available inside the scripting environment for known paths.
- Write many smaller Markdown files, not one giant blob.
- Preserve source docs separately.
- Run a final file listing/assertion.
- Report the exact path and file list.

## UI/UX Sketching Workflow

When the task moves from strategy into visual/product design:

- Use `sketch` for quick throwaway HTML desktop/mobile UI variants and interaction layout exploration.
- Use `android-premium-ui-design-gate` for Android-first/premium mobile UX discipline before implementation.
- Use `baoyu-infographic` for visual summaries, feature maps, onboarding graphics, and wireframe-style explanatory visuals; do not treat it as the primary interaction mockup tool.

High-value first prototype screen for this product class: a mobile channel view showing human+agent chat, activity cards, popups, @mention routing, typing indicator, tool/skill stream, loop-mode badge, and command palette.

## Architecture Pattern

Recommended layers for agentic workspace prototypes:

1. Bridge/input layer: Telegram, GitHub, cron/jobs, email/webhooks.
2. Event store: append-only normalized events.
3. Workspace model: objectives, channels, threads, tasks, runs, artifacts, approvals, tools, agents.
4. Agent runtime: watcher, router, inbox supervisor, claim worker, evidence validator, cost tracker.
5. Tool/MCP gateway: policy, sandbox, receipts, secrets, approvals.
6. Clients: desktop primary, Android companion, web/admin optional.

## MCP / Tool Governance Minimums

Never present "MCP support" as just connecting arbitrary servers. Minimum design:

- tool registry
- per-agent scopes
- per-workspace/channel data boundaries
- approval policy
- dry-run previews where possible
- sandbox tiers
- invocation receipts
- secret broker with short-lived scoped grants
- audit log
- revocation and kill switch

## Android Scope Guardrail

Use Android professional guidance when implementation starts. For this user's platform planning, Android is a first-class daily-driver client, not merely a sidecar. Scope it around mobile-appropriate depth rather than reduced importance:

- channels, DMs, and group DMs with human+agent routing
- push decisions/blockers/completions
- Today digest
- approve/deny risky actions
- quick replies
- text/voice/share capture
- command palette and slash autocomplete
- tool/skill activity cards and compact streaming
- memory/skill/compaction popups
- typing/presence indicators
- status view
- emergency pause/kill switch

Avoid initially:

- full source/code review
- all settings/MCP administration
- arbitrary background local agents on-device
- desktop-grade multi-pane observability
- custom mobile-only divergence from the host platform

## Anti-Goals for MVP

Usually defer:

- full chat replacement
- custom E2E protocol
- full mobile offline messaging
- arbitrary MCP marketplace
- public social graph
- open federation
- voice/video
- rich social features
- autonomous high-risk actions
- full enterprise admin/compliance suite

## Verification Checklist

Before final answer:

- [ ] Did you separate verdict, rationale, evidence, caveats, and next action?
- [ ] Did you avoid overbuilding into a chat clone?
- [ ] Did you name security boundaries for tool/MCP use?
- [ ] Did you define desktop vs Android roles clearly?
- [ ] If creating a wiki, did you preserve source documents?
- [ ] If creating files, did you verify paths and counts?
- [ ] Did you include a copyable handoff prompt when useful?

## References

- `references/canopy-inspired-agentic-command-center-2026-05-27.md` — session-specific synthesis from Travis's Canopy/CanopyKit inspired platform discussion.
- `references/realtime-human-agent-messaging-primitives-2026-05-27.md` — session-specific detail on popups, compaction notices, typing/presence, tool/skill streaming, @mention routing, loop prevention, command modes, and UI sketching workflow.

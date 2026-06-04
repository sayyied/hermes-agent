---
name: build-ready-repo-artifacts
description: Use when converting concept docs or product plans into a build-ready open-source repository foundation with ADRs, schemas, API/event contracts, verification hooks, handoff docs, and a first vertical-slice plan before implementation begins.
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [repo-bootstrap, architecture, adr, schemas, open-source, verification, handoff, vertical-slice]
    related_skills: [adr-build-ready-development-workflow, karpathy-guidelines, code-verify-after-write, spike, hermes-agent-skill-authoring]
---

# Build-Ready Repo Artifacts

## Overview

Use this skill when a project has strong planning docs but needs to become a repository that humans or agents can safely build from. The goal is not to implement every feature immediately. The goal is to create enough structure, contracts, decisions, seed data, and verification that implementation work does not drift.

Build-ready means a fresh contributor can understand the product, run the local foundation checks, see the architecture decisions, inspect schemas/API/event contracts, and pick up a bounded first vertical slice.

## When to Use

Use for:

- turning a wiki/spec/product plan into a real repo foundation
- preparing an open-source project for community development
- bootstrapping Python/FastAPI/Postgres projects with clients planned later
- creating ADRs, schemas, event contracts, seed examples, and handoff docs
- preventing premature UI/app implementation before contracts exist
- producing build cards for multiple agents or future sessions

Do not use for:

- small one-file scripts
- already-mature repos with established structure
- pure design mockups with no implementation path
- production deployment hardening after the app already exists

## Core Principle

Do not jump from concept docs directly into app code.

Recommended order:

1. Product scope lock
2. Architecture decision records
3. Data contracts and schemas
4. API/event contracts
5. Repo skeleton
6. Phase/status tracking artifacts
7. Prototype UI artifacts
8. First vertical slice / spine proof
9. Verification gates
10. Packaging/onboarding
11. Public/open-source hardening

For cross-session or multi-agent builds, also use the phase-tracking pattern in `references/phase-tracking-and-orchestration.md`: maintain `docs/status/current.md`, `docs/phases/`, and `docs/handoffs/` so future sessions resume from repo truth rather than chat memory.

For human+agent messaging/workspace platforms, also apply `references/messaging-platform-boundaries.md`: document the boundary between product actors/membership/routing and external agent profiles/runtimes, and document Android/host connectivity with HTTPS/WSS, pairing, LAN/Tailscale/public modes, and device-scoped sessions.

After the foundation is created, or when asked to audit whether docs/features/files are lacking, apply `references/foundation-audit-hardening.md`: inventory artifact classes, compare docs against implementation reality, patch maturity/verification gaps, and record a durable audit report.

For Eternal Speak drift-restart work, apply `references/eternal-speak-restart-foundation.md`: pause implementation, inspect the actual repo/Wiki, check git status before edits, create ADR/status/phase/handoff/build-ready anchors, add safe verification, and explicitly avoid Compose/backend/provider/Kanban implementation until the foundation is approved.

## Required Artifact Classes

### 1. Open-source project shell

Create:

```text
README.md
LICENSE
CONTRIBUTING.md
CODE_OF_CONDUCT.md
SECURITY.md
ROADMAP.md
.gitignore
.env.example
docker-compose.yml
Makefile
pyproject.toml
.github/workflows/
```

README must state what the project is, what it is not, current status, local dev path, architecture summary, and contribution expectations.

### 2. ADRs

Create `docs/adr/` with one ADR per major architectural decision.

Each ADR includes:

- status
- context
- decision
- consequences
- alternatives considered
- verification needed

Good ADR candidates:

- backend/runtime language
- primary database
- storage model
- realtime/event stream
- actor/identity model
- client source-of-truth rules
- permission/tool gateway
- message/activity separation
- open-source constraints
- user/agent onboarding boundary for messaging platforms
- Android/host connectivity, pairing, and transport security for host-client mobile apps

### 3. Database/schema artifacts

Create concrete schema files, not only prose:

```text
schemas/sql/0001_initial_schema.sql
backend/<pkg>/models/
backend/alembic/versions/0001_initial_schema.py
```

First schema should prove the hardest product invariants, not every future feature. Include IDs, timestamps, relationship constraints, and enough tables for the first vertical slice.

### 4. API contracts

Create:

```text
docs/api/rest.md
schemas/openapi/openapi.json
backend/<pkg>/api/
```

Use stable IDs, cursor pagination, explicit mutation rules, and no direct client access to privileged host tools unless the project explicitly allows it.

### 5. Event contracts

Create typed JSON event schemas under `schemas/events/` with a stable envelope:

```json
{
  "id": "evt_...",
  "type": "message.created",
  "workspace_id": "...",
  "channel_id": "...",
  "topic_id": "...",
  "actor_id": "...",
  "trace_id": "...",
  "created_at": "...",
  "payload": {}
}
```

Do this before building realtime UI so clients render a contract, not improvised payloads.

### 6. Design artifacts

Create design directories even if high-fidelity mockups come later:

```text
design/sketches/
design/tokens/
design/references/
design/screenshots/
docs/design/
```

For UI-heavy projects, add 2-3 placeholder or actual sketch variants and a design brief. Production UI should follow inspected sketches, not freehand implementation.

### 7. Client skeletons

Create placeholder client directories with README files and minimal build config only after API/event contracts are clear.

Avoid deep client implementation before backend contracts exist.

### 8. Verification

Create a deterministic verification script before declaring the foundation done:

```text
scripts/verify.py
scripts/verify.sh
Makefile targets
```

Verify:

- required files exist
- JSON schemas/examples parse
- schema text includes required invariants
- Python files compile
- no obvious secret markers
- tests pass where possible

Run targeted tests and `git diff --check` after writing.

### 9. Seed examples

Create deterministic fake/demo examples under `schemas/examples/`.

Rules:

- no real credentials
- no real private paths
- no production IDs
- include examples for the first vertical slice

### 10. Handoff docs

Create `docs/handoffs/` with implementation packets.

Each packet includes:

- objective
- exact files to create/edit
- constraints
- acceptance criteria
- verification commands
- stop conditions
- non-goals

This prevents agent wandering in future sessions.

### 11. Phase and status tracking

For projects that will span long sessions, context compaction, or multiple agents, add explicit continuity artifacts:

```text
docs/status/current.md
docs/phases/phase-XX-<name>.md
docs/operations/phase-tracking-and-orchestration.md
```

`docs/status/current.md` should be the short session-resume anchor: repo path, current phase, last verification, next handoff, blockers, invariants, and recommended execution mode.

Each phase doc should include goal, scope, excluded scope, source contracts, acceptance criteria, verification commands, stop conditions, result/evidence, and next phase.

See `references/phase-tracking-and-orchestration.md` for a reusable pattern.

## First Vertical Slice Pattern

Pick one thin end-to-end slice that proves the architecture spine.

Example for a messaging/workspace system:

1. Start backend locally.
2. Create workspace.
3. Create channel/topic.
4. Send message.
5. Emit activity event.
6. Request approval.
7. Stream event over WebSocket.
8. Client skeleton displays connection/status/message stream.

The first slice should validate the hardest structural assumptions before broad feature work.

## Verification Checklist

- [ ] Fresh repo path is explicit.
- [ ] Existing non-empty directories are not overwritten without user approval.
- [ ] README states what the project is and is not.
- [ ] License/contributing/security/roadmap exist.
- [ ] ADRs capture all major decisions.
- [ ] SQL/schema artifacts exist and include core invariants.
- [ ] API docs and OpenAPI placeholder/export path exist.
- [ ] Event schemas exist and parse as JSON.
- [ ] Seed examples exist and contain fake data only.
- [ ] Client skeletons exist without pretending to be finished apps.
- [ ] Design sketch/token/reference directories exist.
- [ ] Handoff docs define next build steps and stop conditions.
- [ ] Verification script passes.
- [ ] Python files compile.
- [ ] Targeted tests pass if tests exist.
- [ ] Generated OpenAPI is fresh against the app.
- [ ] Event examples validate against their schemas where examples exist.
- [ ] Next handoff contains concrete acceptance criteria, files, stop conditions, and verification commands.
- [ ] ADR statuses match how decisions are used in status/phase docs.
- [ ] Security and design docs contain enough baseline guidance to prevent implementation drift.
- [ ] `git diff --check` passes.
- [ ] Final report includes exact paths, verification commands, results, residual risks, and next build slice.

## Common Pitfalls

1. **Building UI before contracts.** This creates attractive drift. Define schema/API/event contracts first.
2. **Writing prose-only architecture.** Convert decisions into ADRs, migrations, schemas, and tests.
3. **Overbuilding v0.** The first repo foundation proves invariants; it should not implement every future feature.
4. **No verification script.** A skeleton without checks decays immediately.
5. **Secret leakage in examples.** Use fake IDs and redacted placeholders only.
6. **Missing stop conditions.** Handoff docs need explicit non-goals and blockers.
7. **Client direct-tool access.** Privileged actions should go through server policy unless explicitly designed otherwise.
8. **No first vertical slice.** Without a thin end-to-end slice, teams build disconnected parts.

### Phase/status tracking pitfall

A build-ready foundation does not automatically prevent drift across new sessions. Add a short `docs/status/current.md`, explicit `docs/phases/` documents, and phase handoffs. New sessions should inspect these files and run the repo verification script before continuing.

### Team orchestration pitfall

A well-structured repo gives agents rails; it does not replace orchestration when work is parallel, risky, or review-gated. For foundational slices, use an implementer plus an independent quality gate, and require the board/card body to reference repo paths, phase docs, ADRs, and verification commands rather than chat summaries.

### Messaging platform boundary pitfall

For human+agent messaging/workspace platforms, do not leave actor onboarding or mobile-host connectivity implicit. Add concrete ADRs/docs/schema for:

- human users as product accounts plus actor/membership rows
- agents as product actors bound to external profile/runtime handles, not profile directories owned by the platform
- non-secret agent profile binding/routing metadata
- explicit Android-to-host transport: HTTPS/WSS by default, HTTP only for local dev/trusted LAN
- QR/code pairing with device-scoped revocable sessions
- LAN, Tailscale/private network, and public HTTPS deployment modes

See `references/messaging-platform-boundaries.md` for the compact pattern.

## Reporting Pattern

Final report should include:

- repo path
- major artifacts created
- verification commands run
- pass/fail results
- known limitations
- next concrete build slice

Do not claim production readiness. Say `build-ready foundation` unless runtime features are actually implemented and tested.

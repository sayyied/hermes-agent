---
name: repo-first-command-brief-orchestration
description: "Use Travis's preferred B+G orchestration model: repo-first source-of-truth docs plus command brief/run ledger execution packets, with Kanban only as bounded dispatch/review support."
version: 1.0.0
metadata:
  hermes:
    tags: [orchestration, workflow, repo-first, run-ledger, command-brief, kanban]
    related_skills: [kanban-orchestrator, build-ready-repo-artifacts]
---

# Repo-First + Command Brief Orchestration

Use this skill when planning or executing serious builds for Travis, especially when work risks Kanban/card sludge, boardroom disruption, project drift, review-gate ambiguity, or context-compaction loss.

This is Travis's preferred B+G model:

- B = repo-first phase ledger / source-of-truth docs.
- G = command brief + run ledger execution discipline.
- Kanban = optional bounded dispatch/review backend, not the project brain.

## 1. Core law

Repo truth wins over chat memory, Kanban status, boardroom UI, and informal summaries.

Every serious lane should leave the project better organized than before:
- capability ledger updated
- acceptance-to-verification map updated
- ADRs added when decisions change
- command brief written before implementation
- run ledger/proofs captured during execution
- handoff created at lane close
- explicit PASS/PARTIAL/BLOCKED/VETOED status based on evidence

## 2. Option B — Repo-first source of truth

Use repo docs as canonical authority.

Recommended structure:

```text
docs/
  status/current.md
  product/*.md
  verification/*.md
  adr/*.md
  briefs/*.md
  handoffs/*.md
  proofs/<lane-id>/
state/
  runs/<lane-id>/
schemas/
```

Repo truth should answer:
- What is the product/capability target?
- What is in scope / out of scope / prohibited?
- What acceptance criteria map to what verification?
- Which decisions are locked by ADR?
- What artifacts/proofs exist?
- What is current status and what remains?

## 3. Option G — Command brief + run ledger

Use one command brief for each serious work lane.

Recommended command brief template:

```text
# Command Brief: <lane-id> — <title>

Status:
Owner:
Reviewer:
Date:
Source-of-truth refs:

## Objective
## Why this lane exists
## In scope
## Out of scope
## Forbidden actions
## Allowed paths
## Required artifacts
## Acceptance criteria
## Verification commands
## Stop conditions
## Review gate
## Handoff requirements
## Definition of done
```

Recommended run ledger JSON shape:

```json
{
  "run_id": "<lane-id>-run-001",
  "lane_id": "<lane-id>",
  "started_at": "...",
  "ended_at": "...",
  "executor": "sayeeda/default or named profile/tool",
  "status": "PASS|PARTIAL|BLOCKED|VETOED|SUPERSEDED",
  "objective": "...",
  "commands": [],
  "files_changed": [],
  "artifacts": [],
  "verification": [],
  "blockers": [],
  "decisions": [],
  "forbidden_actions_touched": false,
  "boardroom_touched": false,
  "live_io_performed": false,
  "next_handoff": "..."
}
```

## 4. Kanban usage rule

Use Kanban less, not never.

Use Kanban only for:
- real product lanes needing worker dispatch
- bounded specialist tasks
- explicit Adila/reviewer gates
- durable parallel workstreams
- long-running autonomous work that must outlive chat

Do not use Kanban for:
- every preflight/check/test
- closeout bookkeeping
- passive monitor theater
- tracking-only records on an active dispatch board
- source-of-truth status
- proof ledger
- review semantics by card status alone

If Kanban is used, the card body must point to the command brief and source-of-truth docs. The run/proof still belongs in repo docs/state.

## 5. Boardroom safety

When working near Research Agent/boardroom surfaces:
- do not modify boardroom routes/state/storage unless explicitly authorized
- treat boardroom as a later read-only cockpit over safe summaries
- never feed raw candidate claims/sensitive source material into boardroom
- require a dedicated boardroom bridge lane before integration
- if Travis explicitly forbids boardroom work in the current lane, include boardroom routes/state/storage/delivery paths in the command brief's forbidden actions and verify no boardroom paths appear in changed files before closeout

Reference: `references/buildroom-guardrail-lane-pattern.md` captures the Buildroom-specific guardrail lane pattern for cases where B+G is selected but no concrete implementation objective has been authorized yet.

Reference: `references/council-memory-core-bg-contract-hardening.md` captures the Council Memory Core pattern for benchmark/open-source/Hermes-overflow contract hardening: create the command brief first, add B+G operation docs plus schema/source/recall/Hermes markdown overflow contracts, patch canonical ledgers and verifier anchors, and report PASS only as foundation/contract hardening until runtime code proves behavior.

## 6. Completion standard

## 6. Completion standard

Never report PASS from mood, local files only, or card status alone.

If Travis selects B+G discipline or a target repo but does not provide a concrete implementation objective, do not invent a feature lane. Create a narrow guardrail/preflight command brief first, limit allowed paths to the brief and run/proof artifacts, verify those artifacts, and report `PARTIAL` by design until Travis names the implementation lane. This prevents chat-memory drift and unauthorized code/runtime changes while still leaving repo truth better organized.


PASS requires:
- required artifacts exist
- acceptance map satisfied
- verifier/tests run with captured output
- proofs linked
- review gate decision inspected when applicable
- explicit gaps documented if PARTIAL
- handoff/next lane updated

If promised capability is missing, unverified, unreachable, undocumented, or only scaffolded, report PARTIAL with gaps.

## 7. Default recommendation

For Travis's serious builds:

1. Start from repo truth.
2. Write/update source-of-truth docs.
3. Create a command brief for the lane.
4. Execute with a run ledger.
5. Verify and capture proof.
6. Use Kanban only if actual dispatch/review requires it.
7. Close with a concise handoff and process lesson.

---
name: development-workflow-recovery
description: Recover software work after repeated partial closeouts, audit fatigue, packet churn, or owner frustration by switching to a short, product-real execution path without manufacturing PASS.
version: 1.0.0
author: Sayeeda
tags: [development, workflow, recovery, closeout, execution]
---

# Development Workflow Recovery

## Trigger

Use when the owner says development is exhausting, “always partial,” too ceremonial, or asks for the short path. Also use when repeated audits, status reports, packets, or proof loops are displacing implementation.

## Core correction

Treat frustration as workflow evidence. Do not respond with another long denominator lecture. State the short-path constraints once, execute immediately, and communicate observed outcomes.

The short path is not permission to fake completion. Preserve the canonical denominator and backend authority while removing process that does not improve the product.

## Short-path sequence

1. Freeze new phases, packets, architecture rewrites, broad re-audits, and release ceremony.
2. Inspect current reachable behavior; stale `NOT IMPLEMENTED` metadata is not itself a coding backlog.
3. Identify the first observed normal-entrypoint failure and fix it through real runtime interaction.
4. Distinguish implementation defects from fixture/navigation defects using request logs and state transitions.
5. Repair silent no-ops and unreachable controls. Missing context must yield a recoverable user state or be supplied by a realistic fixture.
6. Verify each coherent capability with the smallest real client→backend→client journey.
7. Run focused regressions once, reconcile canonical truth once, and create one closeout commit only at a terminal denominator.

## Communication rules

- Do not repeatedly headline `PARTIAL` while actively executing.
- Do not restate the entire gap list after every fix.
- Do not defend prior workflow or soften a real implementation failure into “proof missing.”
- Report concrete observed behavior and exact blockers.
- Keep private counsel direct and compressed.
- Never convert compilation, source strings, backend-only tests, or status cards into UI completion claims.

## Debugging pattern

When a normal-entrypoint harness fails:

- no backend mutation request after a click → inspect missing selected context and silent early returns;
- successful mutation but missing refreshed control → inspect hydration, lazy-list composition, and stale snapshots;
- native action succeeds but teardown fails → assert product behavior first, then isolate harness lifecycle/task semantics;
- static test fails after refactoring → update only legitimate source boundaries and add behavior proof.

## Mobile/native guidance

For native media, prove pair → record/pick/share → real upload → backend refresh → byte download/playback → lifecycle action. For notifications, prove permission → channel → deterministic delivery/dedupe → exact context tap-through → cancellation on read/logout/revoke. Add recorder/player cleanup even when a full architecture refactor is deliberately deferred.

## Supporting detail

- `references/short-path-mobile-closeout-recovery.md` — Android/Compose-specific techniques and failure diagnosis from a real paired-backend recovery.

## Stop conditions

Stop only at a protected-action boundary, an evidenced external blocker affecting the remaining rows, or a terminal denominator. A blocker on one row is not permission to abandon independent executable rows.
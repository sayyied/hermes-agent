---
name: recurring-autonomy-activation
description: Activate, verify, and burn in recurring autonomous operation from a locally verified one-shot pipeline using scheduled source production, scheduled autonomy ticks, burn-in watchers, and synchronized status docs.
---

# Recurring Autonomy Activation

Use this skill when a project must move from manual/local autonomous execution to scheduled recurring operation. The goal is production reality: fresh-source production, recurring autonomy ticks, truthful watcher output, scheduled proof, and docs that match code/tests/cron state.

## Core principle

Manual proof is not scheduled proof. A single wrapper run can prove the pipeline can execute, but it does not prove recurring autonomy. Mark the phase PASS only after a real scheduled or explicitly cron-triggered cycle is verified, or document the exact blocker as PARTIAL/BLOCKED.

## Required sequence

1. Lock repo truth first
   - Locate the actual repo root and confirm whether it is a Git worktree.
   - Inspect status/source-of-truth docs, active phase doc, handoff doc, autonomy policy/checklists, cron/watcher/producer docs, verifier scripts, and active code paths.
   - Identify producer, recurring tick wrapper, watcher, controller/autonomy state machine, approval receipt generation/validation, and tests.
   - Record mismatches before editing.

2. Documentation freshness gate before scheduling
   - Update docs only where stale against actual repo/code/test/cron reality.
   - Active docs must state objective, inclusions, exclusions, forbidden actions, delivery target, producer contract, tick contract, watcher contract, PASS/FAIL criteria, stop conditions, and verification commands.
   - Do not mark the phase complete before scheduled evidence exists.

3. Pre-cron verification
   - Run focused tests for fresh snapshot creation, duplicate/no-fresh-source behavior, approval ordering, approval hash matching, authority preservation, operator truth, and watcher truth.
   - Run project verifier scripts and `git diff --check` when the repo is a Git worktree.
   - If tests fail, fix the smallest real issue and rerun.

4. Manual rehearsal
   - Run source producer manually.
   - Run recurring autonomy tick manually.
   - Confirm a real pipeline run completed or a truthful skip/fail-closed condition occurred.
   - Run a second follow-up tick or inspect state to prove authority did not drift back into maintenance mode.
   - Capture output paths: snapshots, receipts, status files, operator summary, broker artifact, and authority state.

5. Cron activation
   - Inspect existing cron jobs first; do not create duplicates blindly.
   - Verify/update producer, recurring tick, and burn-in watcher jobs.
   - Use repo-controlled wrappers/scripts where possible.
   - Ensure reporting/status jobs deliver to the required target/topic.
   - Jobs must be self-contained and must not recursively schedule cron jobs.
   - Never use direct application/controller Telegram sends to manufacture delivery proof.

6. Scheduled burn-in
   - Trigger cron through the scheduler if policy allows, or wait/inspect actual scheduled output artifacts.
   - If direct cron trigger is policy-denied, document the denial and keep status PARTIAL/BLOCKED unless an actual scheduled cycle is observed.
   - Watcher output must report actual state/errors and must not pretend success when outputs are missing, stale, timed out, or policy-blocked.

7. Final sync
   - Update phase doc, current status, handoff, policy/checklist/status files, and source-of-truth index if present.
   - Include cron job IDs/names, delivery target, verification commands/results, manual rehearsal result, scheduled burn-in status, residual blockers, and next step.

## Producer readiness rules

- Fresh-source producers must use real deterministic allowed inputs or fail closed.
- Add bounded external fetch timeouts/budgets so cron cannot hang indefinitely across slow sources.
- Timeout or source unavailability should produce observable status/error output, not fake snapshots.
- Duplicate/no-fresh-source behavior should skip or block cleanly with truthful status.

## Authority and approval invariants

- Completed, skipped, or failed recurring runs must preserve autonomous authority unless an explicit stop condition is met.
- Do not reset the controller into maintenance mode merely because a run completed.
- Main approval must precede Auto-build approval when downstream gates/hash references depend on Main's receipt/source_ref.
- Auto-build approval receipt hash matching must be enforced, not inferred.

## PASS/PARTIAL/BLOCKED rubric

PASS requires:
- Docs agree with code/tests/cron reality.
- Producer, tick, and watcher are implemented, tested, and schedulable.
- Cron jobs exist or are correctly updated with the required delivery target.
- At least one scheduled or explicitly cron-triggered cycle is verified.
- Authority preservation and approval receipt invariants remain intact.
- Operator truth reflects actual state.
- Focused tests/verifiers pass, and `git diff --check` passes when applicable.

PARTIAL/BLOCKED when:
- Cron direct trigger is policy-denied and no scheduled post-fix output has been observed.
- The repo is not a Git worktree, preventing Git hygiene checks.
- Producer hangs, times out, or cannot create/fail-closed truthfully.
- Watcher reports optimistic status despite missing/stale/error state.

## References

- `references/phase-g-recurring-autonomy-activation.md` — session-derived checklist and blocker-reporting pattern from a Phase G activation run.

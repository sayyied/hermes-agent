---
name: repo-closeout-verification
description: "Verify repository implementation closeout when done requires tests, proof docs, commit, push, and local/remote HEAD parity."
version: 1.0.0
author: Sayeeda
tags: [git, verification, closeout, proof, release-discipline]
---

# Repo Closeout Verification

## Trigger

Use this skill after a repository implementation when the user's definition of done includes any of:

- write implementation proof or run ledger
- commit
- push
- prove local and remote HEAD match
- claim PASS, lane closeout, phase closeout, or ready status

This complements `code-verify-after-write`; load both for serious coding tasks. This skill focuses on the final repo closeout sequence, not general test selection.

## Core rule

Do not claim PASS when commit/push/remote parity are required unless those steps actually completed and were verified. A locally implemented and tested change is only `LOCAL VERIFIED` until the commit is made, pushed, and upstream parity is proven.

## Required sequence

1. Confirm scope before coding or closeout:
   - active lane/task only
   - no conditional/future lanes unless explicitly authorized
   - no forbidden side effects
2. Run focused tests for the implemented capability.
3. Run touched predecessor regressions.
4. Run required static/compile/verifier commands.
5. Run targeted collapse/safety scans when the lane has authority boundaries.
6. Write or update proof artifacts with observed command output, not invented summaries.
7. Write or update run ledgers/status/capability/acceptance docs required by the packet.
8. Run `git diff --check` after final doc edits.
9. Stage all intended files:
   - `git add ...`
   - use `git add -f <path>` only for intentionally ignored proof/ledger artifacts required by the task
10. Review staged state:
   - `git status --short --branch --untracked-files=all`
   - optionally `git diff --cached --stat`
11. Commit with a clear task/lane message.
12. Push to the intended upstream.
13. Prove parity:
   - `git rev-parse HEAD`
   - `git rev-parse origin/main` or the relevant upstream ref
   - `git status --short --branch`
14. Only then report PASS if every required verification passed and local/remote HEAD match.

## Tool-budget discipline

When tool calls, context window, or time are constrained, protect the closeout path. Do not spend the final calls repeatedly re-running checks that already passed if commit/push/parity remain mandatory. One clean final verification pass is valuable; endless duplicate verification that prevents remote closeout is failure.

## If interrupted before commit/push

Use precise wording:

`Implemented and verified locally, staged, but not yet committed or pushed. I cannot claim PASS until local and remote HEAD match.`

Then list the exact remaining commands.

## Pitfalls

- PASS is an evidence claim, not a mood label.
- `git diff --check` passing does not prove remote closeout.
- A forced-added ignored ledger may be correct when the user explicitly required a run ledger; do not omit it silently.
- Do not claim remote parity from memory. Run the git commands.
- Do not collapse candidate/local verification into release/public readiness unless the task explicitly authorized that higher authority.

## References

- `references/tool-budget-closeout.md` — session-derived pattern for preserving commit/push/local-remote HEAD parity under tool-call limits.

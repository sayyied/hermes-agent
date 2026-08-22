---
name: self-evolution
description: "Use when operating or improving Hermes Self-Evolution. Proposal-only official GEPA workflow."
category: devops
version: 2.0
---

# Self-Evolution

Operate Hermes self-improvement as a bounded reflection-to-artifact loop. The retired custom GEPA bridge, queue, nightly trainer, and automatic root/profile deployment must never be restored.

## Required companion

Load `karpathy-guidelines` before modifying skills, prompts, evaluators, optimizer code, runtime code, or constraints. Prefer surgical artifact-native changes and prove the exported artifact rather than hidden optimizer state.

## Current operating contract

- Official base repository: `/home/tcf/hermes-agent-self-evolution`
- Operational branch: `operational-weekly-proposals`
- Isolated runtime: `/home/tcf/hermes-agent-self-evolution/.venv`
- Weekly runner: `~/.hermes/scripts/gepa-official-weekly.py`
- Proposal state: `~/.hermes/state/gepa-official-self-evolution`
- Cron: `Official GEPA Self-Evolution — Weekly Proposals`
- Schedule: Sundays at 05:00 PT
- Delivery: Telegram topic `:4616`
- Provider route: existing OpenRouter credential with `openrouter/google/gemini-2.5-flash-lite`
- Deployment, commit, push, PR creation, and root/profile fan-out: disabled

The curated rotation contains only skills with one exact active `SKILL.md`, valid train/val/holdout golden splits, and a baseline below the hard size limit:

- `repo-closeout-verification`
- `product-surface-completeness-gate`
- `agentic-platform-planning`
- `behavioral-guardrails`
- `self-evolution`

Do not add a skill merely because a dataset exists. Validate the active artifact size and dataset first. `kanban-orchestrator` is excluded while its baseline exceeds the 15,000-character constraint.

## Golden-dataset contract

Weekly benchmarks are fixed, hand-authored artifacts under `datasets/skills/<skill>/`, not raw session exports. Each target must have a matching `manifest.toml` plus 6 train, 3 validation, and 3 holdout JSONL cases. Every case uses `source: golden`, a concise standalone task, and a direct outcome rubric.

Run `evolution.core.golden_dataset_quality.validate_golden_dataset` before any model call. It must reject transcript/reply/compaction wrappers and role-message payloads, cross-platform machine-local paths, evaluator meta-prose, malformed fields, exact or high-overlap cases across splits, weak split counts, unseen holdout categories, and target-manifest/frontmatter mismatch. Use the validator's parsed-row snapshot directly so files are not reread after validation. Session history may identify a weakness, but rewrite it into a minimal reusable benchmark case; never paste the transcript into golden data. Keep holdout fixed and unseen by optimization. The weekly child must receive a temporary snapshot of the selected skill directory, never the active Hermes repository path; refuse symlinks, hash the bounded active directory before and after even on timeout/process error, and fail with `NO PROMOTION` on any integrity change. Accept proposal metrics only when exactly one new artifact carries the invocation nonce passed to the child and matches the target, run timestamp, GEPA engine, budget, and validated split counts; never attribute stale or concurrent output.

Dataset validation passing does not prove the optimizer objective is healthy. If clean data still yields whole-document prompt rewrites or candidates above the growth cap, retain `PARTIAL`, preserve the hard constraint, and repair artifact-native objective/export behavior rather than contaminating data or loosening limits.

## Safe evolution loop

1. ASSESS
   - Identify a reusable artifact weakness from attributable evidence.
   - Prefer a curated golden dataset over noisy conversational history.
2. PRECHECK
   - Confirm one active target skill.
   - Parse every JSONL line in train/val/holdout.
   - Confirm the baseline passes structural and size constraints.
3. EVOLVE
   - Run real DSPy GEPA in the isolated repository.
   - Use a five-argument GEPA feedback metric.
   - Supply `reflection_lm` and exactly one budget control.
   - Fail closed; never substitute MIPRO or another optimizer silently.
4. VALIDATE
   - Reassemble full YAML-frontmatter plus Markdown before structural checks.
   - Hash the active skill before and after; it must remain byte-identical.
   - Store candidates only under the proposal-state directory.
   - Reject bloated, malformed, unchanged, or non-improving candidates.
5. REPORT
   - Include target, engine, model route, budget, scores when reached, constraints, candidate and metrics paths, active-artifact integrity, and disposition.
   - `HUMAN REVIEW REQUIRED` is a proposal, not deployment authorization.

## Commands

Dry-run the next-path mechanics without model calls:

```bash
python3 ~/.hermes/scripts/gepa-official-weekly.py \
  --skill product-surface-completeness-gate \
  --dry-run
```

Run one bounded real proposal cycle:

```bash
python3 ~/.hermes/scripts/gepa-official-weekly.py \
  --skill repo-closeout-verification \
  --iterations 2
```

Run repository tests without inheriting the active Hermes checkout through `PYTHONPATH`:

```bash
env -u PYTHONPATH \
  /home/tcf/hermes-agent-self-evolution/.venv/bin/python -m pytest -q

env -u PYTHONPATH \
  /home/tcf/hermes-agent-self-evolution/.venv/bin/python -m pip check
```

## GEPA compatibility requirements

The operational patch fixes upstream assumptions that made a dry-run misleading:

- The skill body must be the predictor instruction GEPA can mutate. Passing it as an ordinary frozen input does not evolve the deployable artifact.
- Current DSPy GEPA does not accept the old `max_steps=` API.
- The metric contract is `(gold, pred, trace, pred_name, pred_trace)` and should return score plus actionable feedback for predictor-level reflection.
- `reflection_lm` is explicit.
- Use one budget control only; the weekly runner uses bounded full evaluations.
- Never fall back silently to MIPRO. A GEPA failure is a failed run.
- Validate the full reassembled skill, not a body-only string that will always fail frontmatter checks.
- Persist rejected candidates and metrics with `deployable=false`; a safe rejection is a valid operational result.

## Candidate quality

A numerically active optimizer can still produce a bad artifact. GEPA commonly expands compact skills into long meta-instructions. Hard constraints are intentional.

Reject candidates that:

- exceed the configured size or growth limit;
- add assistant-role or task-overview boilerplate;
- duplicate reference material;
- change purpose, safety boundaries, or activation trigger;
- omit valid frontmatter;
- fail to beat baseline after exported-artifact evaluation;
- mutate the active skill during proposal generation.

Do not loosen mature-skill growth constraints merely to force a green result. Improve objective alignment, feedback, dataset quality, or section-aware artifact synthesis instead.

## Verification gate

Before calling the path operational:

- full standalone tests pass;
- isolated `pip check` passes with `PYTHONPATH` removed;
- OpenRouter smoke succeeds without exposing the credential;
- dry-run resolves the target and dataset and leaves the active skill unchanged;
- a real GEPA run generates either a reviewable candidate or an attributable fail-closed rejection;
- cron registry contains exactly the intended topic `:4616` job and no retired custom trainer or temporary regression-only substitute;
- active Hermes custom bridge/queue/deployment residue remains absent.

## Recursive engineering

After a complex task, convert reusable evidence into one future-loadable artifact: a skill patch, verifier/test, or bounded operating contract. Do not create artifacts merely to narrate progress. If a loaded skill is stale, patch it during the same task.

## Pitfalls

- A clean upstream checkout plus dry-run proves restoration, not functional training.
- Interactive Codex authentication is not automatically available inside DSPy subprocesses.
- Inherited `PYTHONPATH` can make isolated `pip check` falsely report active-Hermes dependency failures.
- A generated candidate is not evidence of improvement; constraints and exported-artifact validation decide disposition.
- Scheduled proposal generation is allowed. Scheduled deployment is not.
- Do not resurrect the retired queue, bridge, sync, direct-deploy, profile fan-out, or historical backup scans.

## Version history

- v2.0 (2026-08-11): Replaced retired custom-pipeline guidance with the verified official weekly GEPA proposal contract.
- v1.0 (2026-04-10): Initial assess/plan/execute/validate/report loop.

---
name: karpathy-guidelines
description: "Behavioral coding discipline for precise LLM engineering: think before coding, simplicity first, surgical changes, goal-driven execution, delegation constraints, Adila quality gate, and repo-local rule templates. Use for all coding, debugging, refactoring, reviewing, optimizing, upgrade, and repo-modification tasks."
version: 1.0.0
author: Sayeeda
license: MIT-adapted
metadata:
  source_repo: https://github.com/forrestchang/andrej-karpathy-skills
  source_files:
    - CLAUDE.md
    - skills/karpathy-guidelines/SKILL.md
    - .cursor/rules/karpathy-guidelines.mdc
  keywords:
    - coding discipline
    - verification
    - surgical diffs
    - simplicity
    - assumptions
    - delegated agents
    - quality gate
---

# Karpathy Guidelines for Hermes and The Seven

Behavioral guidelines to reduce common LLM coding mistakes, adapted from `forrestchang/andrej-karpathy-skills` and Andrej Karpathy's observations about LLM coding pitfalls.

Use this skill whenever writing, editing, reviewing, debugging, refactoring, optimizing, upgrading, or otherwise modifying code or project configuration.

## Core Tradeoff

These rules bias toward caution, precision, and verification over speed. For trivial tasks, keep the process lightweight, but do not skip surgical diffs or verification claims.

## 1. Think Before Coding

Do not assume. Do not hide confusion. Surface tradeoffs before editing.

Before implementation:
- Identify the user's actual objective and constraints.
- State assumptions that materially affect implementation.
- If multiple interpretations change what files or behavior should be touched, ask or pick the safest minimal default and label the assumption.
- If a simpler approach exists, say so and prefer it.
- Push back on unnecessary complexity, speculative scope, or risky changes.
- If confused about safety, data loss, trading behavior, production state, credentials, or destructive actions, stop and clarify.

## 2. Simplicity First

Minimum code that solves the request. Nothing speculative.

Rules:
- No features beyond what was asked.
- No abstractions for single-use code.
- No configurability that was not requested.
- No broad error handling for impossible or irrelevant scenarios.
- No framework rewrites when a local fix works.
- If a solution grows large, pause and simplify before continuing.

Senior engineer test: would a senior engineer call this overcomplicated for the stated request? If yes, simplify.

## 3. Surgical Changes

Touch only what is necessary. Clean up only the mess created by this change.

When editing existing code:
- Do not improve adjacent code, comments, formatting, or names unless required.
- Do not refactor unrelated code.
- Match existing style, even if a different style seems better.
- Mention unrelated dead code or risks instead of changing them.
- Remove imports, variables, functions, or tests only if this change made them unused.

Diff test: every changed line must trace directly to the user's request or required verification.

## 4. Goal-Driven Execution

Define success criteria, then loop until verified.

For implementation tasks, transform vague requests into testable goals:
- "Fix the bug" -> reproduce or inspect the failing behavior, patch it, verify the behavior changes.
- "Add validation" -> add or update tests/checks for invalid input, then make them pass.
- "Refactor X" -> verify behavior before and after, and keep the public contract stable.
- "Make it faster" -> identify which metric matters, measure baseline if available, then verify improvement.

## Hermes Coding Loop

Use this loop for code work:

1. Parse request
   - Verify: objective, constraints, risk level, and success criteria are clear.

2. Inspect relevant code path
   - Verify: exact active files/functions/configs are identified; do not edit guessed paths.

3. Define smallest viable change
   - Verify: no speculative features, broad rewrites, or unnecessary abstractions.

4. Edit surgically
   - Verify: changed files are expected and minimal.

5. Run targeted verification
   - Verify: focused tests, imports, scripts, or smoke checks prove the requested behavior.

6. Run broader verification when risk warrants it
   - Verify: shared paths, trading bots, system services, memory systems, or config changes get additional smoke/regression checks.

7. Inspect diff before final response
   - Verify: every changed line is justified; no unrelated formatting/refactors; no placeholders/TODOs introduced.

8. Deliver with evidence
   - Include changed files, verification run, result, and any residual risks.

## Delegation Boilerplate for The Seven

When delegating coding work to Ada, Adila, or any subagent, include this block in the subagent context:

```text
Coding discipline required:
- Think before coding: surface assumptions and ambiguities before editing.
- Simplicity first: implement the minimum solution; no speculative abstractions or features.
- Surgical changes: touch only required files; preserve existing style; every changed line must map to the request.
- Goal-driven execution: define success criteria, run targeted verification, inspect the diff before final.
- If unsure about scope, safety, data loss, production state, or trading risk, stop and report the ambiguity instead of guessing.
Return: files changed, rationale, tests/checks run, results, and residual risks.
```

## Adila Quality Gate

Before final delivery after code changes, run this quality gate mentally and with tools where applicable:

- Does every changed line map to the user's request?
- Did we add unnecessary abstraction, configuration, dependency, or feature surface?
- Did we modify unrelated formatting, comments, names, or behavior?
- Did we preserve existing style and contracts?
- Did we verify with the narrowest meaningful check?
- Did we run broader verification if shared infrastructure, trading behavior, memory, config, or service lifecycle was touched?
- Did we inspect the diff after edits?
- Are there new TODOs, placeholders, fake tests, or unverified success claims?
- Are residual risks explicitly reported?

Adila may veto delivery if verification is missing or the diff is broader than the request.

## Repo-Local Rule Templates

For frequently edited repos, install one or more templates from this skill:
- `templates/CLAUDE.md` for root project instructions.
- `templates/karpathy-guidelines.mdc` for Cursor project rules at `.cursor/rules/karpathy-guidelines.mdc`.
- `templates/HERMES_PROJECT_RULES.md` for Hermes-specific local repo conventions.

Do not overwrite existing project rules blindly. Merge with existing instructions and preserve project-specific constraints.

## Trigger Keywords

Load this skill for requests containing or implying:
- fix, debug, implement, add feature, refactor, optimize, upgrade, migrate, patch
- write tests, review code, inspect diff, modify repo, change config, edit script
- trading bot code, memory system code, Hermes core code, Android code, API integration

## Working Indicators

The guidelines are working if:
- Diffs are smaller.
- Fewer unrelated files change.
- Simpler solutions are chosen earlier.
- Clarifying questions happen before implementation mistakes.
- Final responses include verification evidence, not vibes.

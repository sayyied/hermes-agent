---
name: codex-responses-recovery
category: devops
description: Safe backporting of upstream null-output recovery fixes for the codex_responses / OpenAI Responses API streaming layer when the local tree has extra logging and retry wrappers
tags: [codex, responses-api, streaming, null-output, pr-backport]
---

# Codex Responses API Stream Recovery

When the codex_responses path (used by OpenAI Codex, xAI Grok, and similar) throws `TypeError: 'NoneType' object is not iterable` on `response.output`, apply the recovery pattern from upstream PRs that add event collection + backfill helpers.

## Core Pattern

1. Always fetch the full `.patch` first and compare against the current local file (the workspace frequently has extra logging, retry loops, and `_client_log_context()` calls).
2. There are two distinct recovery sites:
   - `agent/auxiliary_client.py` — the auxiliary Responses client used for background/review turns.
   - `agent/codex_runtime.py` — the main `run_codex_stream` path used for primary model turns.
3. Add the two helpers (`_responses_null_output_iterable_error` and `_*_backfilled_response`) near the top of the file.
4. Wrap the `responses.stream()` iteration + `get_final_response()` in try/except TypeError.
5. Update the post-`get_final_response()` backfill to handle `_output is None`.
6. In `codex_runtime.py`, also add an outer `except TypeError` after the network-error block that falls back to `_run_codex_create_stream_fallback` when recovery is not possible.

## User Workflow Rule

When the user says "report back before doing anything" (or equivalent), pause after research, summarize findings, and wait for explicit "fix it" / "proceed" before editing.

## Pitfalls

- Applying the PR diff verbatim usually fails because local context (retry logic, logging, client wrappers) differs.
- Only the auxiliary path being fixed is not enough — the main `run_codex_stream` must also receive the outer except + fallback.
- Model switches between OpenAI Codex and xAI exercise both paths; test both after the change.

## References

- references/pr-32890-notes.md — condensed diff highlights and local divergence points (created on first successful application)

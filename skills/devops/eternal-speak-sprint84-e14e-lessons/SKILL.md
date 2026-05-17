---
name: eternal-speak-sprint84-e14e-lessons
description: Eternal Speak Sprint 84 / E14-E privacy incident support path validator closeout lessons — metadata-key preservation, sparse handoff corrections, closeout verification, and Sprint 85 autostart.
version: 1.0.0
tags: [eternal-speak, kanban, rolling-sprint, privacy, closeout]
---

# Eternal Speak Sprint 84 / E14-E lessons

## Scope

Session-specific lessons from Sprint 84 / E14-E privacy incident support path contract validator closeout and Sprint 85 planning start.

## What happened

- Sprint 84 planning fan-out completed: Makeda `t_60420431`, Ada `t_5e2d85cd`, Lakshmi `t_18585d74`, Shifa `t_ba80f270`.
- Adila planning gate `t_7d62b39e` returned `APPROVED_NARROW_SLICE` for a three-file local/offline/read-only/stdout-only/non-authorizing privacy incident support path contract validator.
- Adila metadata used new flat keys: `approved_future_file_scope`, `approved_constraints`, `must_fail_closed_on`, `required_future_review_probes`, and `blocked_lanes_preserved`.
- Operator patched the rolling autopilot to preserve those keys before running the approved-gate handoff.
- Rolling autopilot created Ada implementation `t_b1fed478` and Adila review `t_e88313ba`.
- Generated card still had sparse sections for forbidden scope/hard veto/acceptance, so operator added a binding correction comment preserving no support_packet aliases/docs alternatives, no execution routes, no evidence substitution, no private echo, and no readiness/legal/compliance/support claims.
- Ada implemented the approved three-file envelope; Adila approved `APPROVED_FOR_OPERATOR_CLOSEOUT`.
- Operator copied only the approved files from `/home/tcf/eternal-speak/.worktrees/t_b1fed478`, removed/pruned the nested worktree before validation, ran full local verification, committed `c89df38b69712c97ae9e16d99cdcc5c3233c1038`, pushed, and verified CI success at `https://github.com/sayyied/eternal-speak/actions/runs/25712085523`.
- Autopilot state recorded review `t_e88313ba` under `closed_out_implementation_reviews` and set `last_closed_sprint` to `Sprint 84 / E14-E`.

## Durable workflow lessons

1. Preserve Sprint 84 flat metadata keys in implementation handoffs.
   - Treat `approved_future_file_scope` as allowed file scope.
   - Treat `approved_constraints` as allowed behavior/constraints.
   - Treat `must_fail_closed_on` as redaction/fail-closed requirements.
   - Treat `required_future_review_probes` as required tests/probes.
   - Treat `blocked_lanes_preserved` as status/wording constraints.

2. Sparse generated sections still need operator correction.
   - Even after key preservation, if forbidden scope, acceptance criteria, or hard veto triggers are `None specified`, add a correction comment before Ada completes.
   - For E14-E, bind: no support_packet aliases/docs alternatives, no backend/Android/audio/cron/dashboard/report/ticket/notification/support-system routes, no support/legal/privacy incident execution path, no E10-C/E15 evidence substitution, no private echo, and no legal/compliance/support/readiness claims.

3. Privacy validator probes should use actual exported keys.
   - Sprint 84 output uses keys such as `e10_c_content_qa_board_state`, `network_access_allowed`, `deletion_execution_allowed`, `export_generation_allowed`, `ticket_creation_allowed`, `legal_advice_allowed`, and `incident_response_authorization_allowed`.
   - Operator probes should inspect the real clean fixture output before asserting guessed flag names.

4. Closeout sequence remains strict.
   - Copy only approved files.
   - Remove nested `.worktrees/<task>` before final validation.
   - Run targeted, adjacent regression, full pytest, strict/skip project validation, CLI/static/privacy/no-write probes, Android compile/unit/lint, commit/push, and matching headSha CI success.

## Verification bundle used

- `python3 -m py_compile tools/privacy_incident_support_path_contract_validator.py tests/test_privacy_incident_support_path_contract_validator.py`
- targeted pytest: 158 passed
- adjacent E14 regression: 378 passed
- full pytest: 2488 passed + 116 subtests
- strict project validation
- external-docs-skip project validation
- direct clean fixture CLI invocation
- CLI missing/unknown/missing-valued/private flag no-echo probes
- help public-surface probe
- static AST/public-flag scan
- fixture concrete hostile-marker scan
- no-write probe
- Android `:app:compileDebugKotlin :app:testDebugUnitTest :app:lintDebug`
- matching GitHub Actions run-level success

## Pitfalls

- Do not treat the validator as legal/privacy/compliance advice, incident-response execution, support readiness evidence, runbook rehearsal evidence, dashboard evidence, launch evidence, or E10-C/E15 Content QA evidence.
- Do not guess validator output flag names in operator probes; run the clean fixture once and assert the actual exported contract keys.
- Keep privacy scans semantic: allow safe negative policy labels, reject concrete private/provider/learner/support/incident/ticket/audio/transcript/device/path/credential/billing/legal-SLA/URL/raw markers.

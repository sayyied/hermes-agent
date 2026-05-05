---
name: hermes-curator-hardening
description: Safely harden and roll out Hermes Curator without accidental skill mutation — phased containment, read-only audit, dry-run, protected policy, manual approval, and verification.
category: devops
tags: [hermes, curator, safety, approval, skills, rollout]
---

# Hermes Curator Hardening

Use this when configuring, modifying, auditing, testing, or rolling out Hermes Curator. Curator can archive or mutate skills if insufficiently guarded; treat it as a high-risk subsystem until proven safe.

## Non-negotiables

- Do not enable Curator in production until the current phase explicitly allows it and Travis approves.
- Back up code/config before edits.
- No gateway restarts unless Travis explicitly approves.
- No deletions, archives, patches, moves, or skill mutations on real homes during audit/dry-run/manual-approval phases.
- Main Sayeeda is root `/home/tcf/.hermes`, not `/home/tcf/.hermes/profiles/sayeeda`.
- Real profile homes are isolated: `ada`, `adila`, `amara`, `lakshmi`, `makeda`, `shifa` each need their own config checks.
- Never claim Ada/Adila/The Seven consultation unless real profile/gateway consultation occurred; generic delegation is not council consultation.

## Phase order

1. Containment/profile safety
   - Verify `curator.enabled: false` or effective disabled in root and every real profile.
   - Check for default-enabled risk when `curator:` block or `enabled` key is missing.
2. Read-only audit
   - Read config, manifests, hub lock, skill dirs/frontmatter, existing usage/state only.
   - Do not call `run_curator_review()`, `apply_automatic_transitions()`, `archive_skill()`, `skill_manage`, terminal mutation paths, or write state.
3. Dry-run engine
   - Produce a plan from lifecycle projections without setting state or archiving skills.
   - Keep automatic Curator triggers disabled from applying changes.
4. Protected policy enforcement
   - Enforce allowlist, denylist, protected names, protected prefixes, protected path parts, configured `protected_paths`, pinned, bundled, and hub-installed safety at every mutation-adjacent layer.
   - Empty allowlist means no mutable candidates.
   - Denylist and protected paths win over allowlist.
5. Manual approval mode
   - Plan generation writes structured approval artifacts only.
   - Apply is a separate explicit CLI path; background gateway ticker must never apply.
   - Apply with no selected action ids is a no-op.
   - High-risk/archive actions require per-action approval and selected action id.
   - Revalidate current plan and protected policy at apply time to defeat hand-edited stale plans.
6. Limited apply prep (Phase 5A)
   - Implement guardrails before any real-home apply: `require_approval`, `allow_terminal`, `max_actions_per_run`, `max_archives_per_run`, and `first_run_archive_block`.
   - Expose those limits in both plan JSON and audit JSON so smoke checks can assert them.
   - Refuse apply if `require_approval` is false or `allow_terminal` is true.
   - Enforce action caps across selected action ids, not just proposed plan length.
   - Treat `max_archives_per_run: 0` as first-run archive block by default.
   - Test one disposable metadata action (mark_stale) and rollback (reactivate) in a temp `HERMES_HOME`; do not mutate real homes.
7. Limited apply and production enablement
   - Only after all previous phases pass and Travis approves.
   - Use disposable/low-risk allowlist, action caps, no terminal, no archive at first.

## Implementation pattern

### Plan shape

Prefer `curator-approval-plan` with:

```json
{
  "mode": "curator-approval-plan",
  "plan_id": "<timestamp-or-stable-id>",
  "dry_run": true,
  "home": "<HERMES_HOME>",
  "approved_action_ids": [],
  "proposed_actions": [
    {
      "action_id": "<stable-hash>",
      "action": "archive|mark_stale|reactivate|patch|create|write_file|remove_file",
      "skill": "<name>",
      "name": "<name>",
      "path": "<path>",
      "reason": "<short reason>",
      "risk": "low|medium|high",
      "diff_preview": "<what would change>",
      "rollback": "<how to undo>",
      "approved": false
    }
  ]
}
```

Write plans to `logs/curator/<timestamp>/PLAN.json` and `PLAN.md`. The compatibility wrapper can keep older function names, but emitted files should use the structured plan shape.

### Apply semantics

- New plans require explicit `--action-id`; no ids means no-op.
- Archive/high-risk actions require both selected action id and action-level `approved: true`.
- Recompute the current dry-run plan at apply time.
- Require `(skill, action)` still exists in the current proposed plan.
- Run `_validate_action_allowed()` or equivalent final guard immediately before each write.
- Return detailed skipped reasons instead of raising for individual unsafe actions.

### Limited apply guardrails

Before actual Phase 5 apply, add and test these config gates:

```yaml
curator:
  require_approval: true
  allow_terminal: false
  max_actions_per_run: 1
  max_archives_per_run: 0
  first_run_archive_block: true
```

Implementation notes:

- Parse limits from the active `HERMES_HOME` config and include them in both `generate_dry_run_plan()` and `generate_read_only_audit()` output.
- `apply_approved_plan()` must refuse globally unsafe configs (`require_approval: false`, `allow_terminal: true`) before iterating actions.
- Enforce `max_actions_per_run` after action-id selection so a hand-edited plan cannot bypass the cap by including extra actions.
- Archive writes should be skipped when `first_run_archive_block` is true. Default that block on when `max_archives_per_run: 0` is configured.
- First limited apply should be a metadata/state action such as `mark_stale` on `disposable-curator-test-skill`, followed by a rollback/reactivation test. Never use archive as the first limited apply.

## Verification checklist

Run after every Curator phase:

```bash
cd /home/tcf/.hermes/hermes-agent
venv/bin/python -m py_compile agent/curator.py hermes_cli/curator.py tests/test_curator_read_only_audit.py
venv/bin/python -m pytest -q tests/test_curator_read_only_audit.py
git diff --check -- agent/curator.py hermes_cli/curator.py tests/test_curator_read_only_audit.py
```

Also run real-home smoke checks for root and profiles:

```bash
for home in /home/tcf/.hermes /home/tcf/.hermes/profiles/{ada,adila,amara,lakshmi,makeda,shifa}; do
  HERMES_HOME="$home" venv/bin/hermes curator audit --format json >/tmp/curator-audit.json
  HERMES_HOME="$home" venv/bin/hermes curator plan --format json >/tmp/curator-plan.json
  # Assert effective_enabled=false, plan dry_run=true, proposed_actions=0 unless an approved test home is being used.
done
```

- For Phase 4+, smoke-test apply no-op with a temp PLAN.json and no action ids; it must report checked=0 and perform no archive/state/skill writes.
- For Phase 5A, use temp-home tests to prove: `require_approval:false` refuses apply, `allow_terminal:true` refuses apply, action caps skip excess selected actions, `max_archives_per_run:0` blocks archive, disposable `mark_stale` succeeds, and rollback via `reactivate` succeeds.
- For real homes during Phase 5A, assert Curator remains disabled, plan mode is `curator-approval-plan`, `dry_run=true`, `proposed_actions=0`, `mutable_candidates=0`, and no-action-id apply is still a no-op.

## Tests to include

- Read-only audit writes nothing except deliberate report files.
- Dry-run skips protected skills and does not write state/usage/archive.
- Empty allowlist blocks otherwise eligible actions.
- Denylist wildcard beats allowlist.
- Protected path config beats allowlist.
- Pinned skills are not mutable.
- Bundled and hub-installed skills are not mutable candidates.
- LLM review/candidate prompt excludes protected skills from mutable section.
- PLAN.json/PLAN.md creation has no skill mutation side effects.
- Apply with no action ids is no-op.
- Archive/high-risk action requires per-action approval.
- Manually edited protected/stale plan action is refused by current-plan/policy revalidation.
- Limited apply config refuses `require_approval:false` and `allow_terminal:true`.
- `max_actions_per_run` caps selected action ids.
- `max_archives_per_run:0` / first-run archive block prevents archive even when action id and per-action approval are present.
- Disposable metadata action (`mark_stale`) succeeds in temp home and rollback (`reactivate`) succeeds.
- Plan and audit expose `apply_limits` so real-home smoke checks can assert current guard settings.

## References

- `references/curator-phase2-4-hardening-2026-05-02.md` — session-derived details from implementing dry-run, protected policy, and manual approval mode on Travis's Hermes install.
- `references/curator-phase5a-limited-apply-2026-05-02.md` — limited-apply guardrails, disposable metadata action, rollback test, and real-home no-op smoke pattern.
- `references/curator-phase5b-sandbox-apply-2026-05-02.md` — CLI-only sandbox limited apply, rollback/reactivation, and real-home disabled/no-op smoke workflow.
- `references/curator-phase5c-fail-closed-2026-05-02.md` — fail-closed default, env kill switch, bounded review iterations, conservative no-quota prompt, and real-home smoke results.
- `references/curator-phase5d-scheduler-config-hardening-2026-05-02.md` — scheduler idleness fail-closed behavior, safe config defaults/migration notes, safe missing-config apply limits, and real-home smoke results.
- `references/curator-phase5e-escape-hatch-parsing-hardening-2026-05-02.md` — removal of hidden unsafe auto-apply bypass, manual-apply kill-switch enforcement, fail-closed hand-edited config parsing, and real-home smoke results.
- `references/curator-phase5f-explicit-selection-enabled-parsing-2026-05-02.md` — conservative `curator.enabled` parsing, explicit CLI/call action-id selection for new plans, embedded plan id bypass prevention, and real-home smoke results.
- `references/curator-phase5g-legacy-approval-cli-exit-hardening-2026-05-02.md` — legacy approval-file fail-closed behavior, removal of implicit all-actions legacy apply, non-zero CLI refusal exits, and real-home smoke results.

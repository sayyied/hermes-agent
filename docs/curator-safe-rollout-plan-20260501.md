# Hermes v0.12 Curator Safe Rollout Plan

Date: 2026-05-01
Owner: Travis / Sayeeda
Repo: `/home/tcf/.hermes/hermes-agent`
Branch at audit: `main-v012`
HEAD at audit: `62a30be6f`
Hermes version: `0.12.0` / `v2026.4.30`

## Purpose

Curator in Hermes v0.12 is useful but currently too aggressive for Travis's customized Hermes installation. This plan defines the exact phased path to make Curator safe before enabling it.

The goal is not merely to prevent deletion. The goal is to prevent unapproved archiving, moving, consolidating, rewriting, pruning, or indirect damage to the custom skill/memory/learning systems that Travis relies on.

## Non-negotiable rules

1. Report before changing behavior.
2. Do not enable Curator until its mutation path is understood and guarded.
3. Do not allow Curator to archive, delete, consolidate, rewrite, move, or prune custom skills until safeguards exist and Travis approves the exact action.
4. Main Sayeeda is the root Hermes profile under `/home/tcf/.hermes`; Sayeeda is not a profile member under `/home/tcf/.hermes/profiles`.
5. The valid profile gateway members are: `ada`, `adila`, `amara`, `lakshmi`, `makeda`, `shifa`.
6. Any stray `/home/tcf/.hermes/profiles/sayeeda` directory is obsolete profile residue and should be removed during a dedicated profile-hygiene phase, after backup and verification.
7. Profile homes are isolated. Main `/home/tcf/.hermes/config.yaml` does not protect `/home/tcf/.hermes/profiles/<name>/config.yaml`.
8. Tests and verification must pass before declaring any phase complete.
9. Full Curator apply mode is last, not first.

## Current verified facts from read-only audit

Main home:

- Config: `/home/tcf/.hermes/config.yaml`
- `curator.enabled: false`
- Runtime check showed `is_enabled=False` and `should_run_now=False` for the main home.
- Main `.curator_state` was absent.
- Main `.usage.json` was absent.
- Main `logs/curator` had no run reports.
- No direct Hermes cron job invoked Curator.

Profile homes:

- Active profile services use separate `HERMES_HOME` values under `/home/tcf/.hermes/profiles/<name>`.
- The six real profile configs did not have explicit `curator:` sections at audit time.
- Source default is enabled when config is missing: `cfg.get("enabled", True)`.
- Therefore profile configs must be explicitly disabled before any gateway restart or Curator work.

Curator behavior:

- Source files:
  - `agent/curator.py`
  - `hermes_cli/curator.py`
  - `tools/skill_usage.py`
  - `tools/skill_manager_tool.py`
  - `cli.py`
  - `gateway/run.py`
  - `hermes_cli/config.py`
  - `website/docs/user-guide/features/curator.md`
- Automatic triggers are CLI startup and gateway ticker, not a user cron job.
- Gateway ticker polls Curator hourly, with internal interval gates.
- Gateway/CLI currently pass `idle_for_seconds=float("inf")`, which makes `min_idle_hours` ineffective as a real idle measurement.
- Automatic transition phase can mark skills stale or archive them before LLM review.
- LLM review can patch/create/write/archive skills using tool access.
- Prompt currently pressures aggressive umbrella consolidation and says fewer than 10 archives means it stopped too early.
- Source uses `max_iterations=9999` for the Curator review agent.
- No audited dry-run, allowlist, denylist, manual approval, action cap, or Curator-specific terminal sandbox exists yet.

## Custom assets to protect

### Core skills explicitly named by Travis

- `/home/tcf/.hermes/skills/devops/hermes-upgrade-safe`
- `/home/tcf/.hermes/skills/two-way-memory-overflow-v2`
- `/home/tcf/.hermes/skills/devops/integration-guardrails`
- `/home/tcf/.hermes/skills/devops/thermal-mass-vault`

### Additional skill families to protect by default

- `behavioral-guardrails`
- `self-evolution`
- `als-*`
- `gepa-*`
- `honcho-*`
- `memory-*`
- `cron-*`
- `hermes-*`
- `profile-*`
- `seven-profiles`
- `soul-md-design`
- `integration-*`
- `thermal-*`
- `trading-bot-*`
- `polymarket-*`
- `hyperliquid-*`
- `dqn-*`
- `rl-trading/*`
- `code-verify-after-write`
- `karpathy-guidelines`
- `approval-hard-block`
- `infra-guardrails`
- `integration-guardrails`

### Custom code and system files

- `/home/tcf/.hermes/hermes-agent/agent/behavioral_guardrails.py`
- `/home/tcf/.hermes/hermes-agent/agent/learning_hooks.py`
- `/home/tcf/.hermes/hermes-agent/agent/reflection_engine.py`
- `/home/tcf/.hermes/hermes-agent/agent/council_learning_orchestrator.py`
- `/home/tcf/.hermes/hermes-agent/agent/tool_metrics_tracker.py`
- `/home/tcf/.hermes/hermes-agent/agent/dead_code_detector.py`
- `/home/tcf/.hermes/hermes-agent/agent/gepa_bridge.py`
- `/home/tcf/.hermes/hermes-agent/agent/integration_guardrails.py`
- `/home/tcf/.hermes/hermes-agent/agent/meta_cognitive_gate.py`
- `/home/tcf/.hermes/hermes-agent/agent/thermal_mass.py`
- `/home/tcf/.hermes/hermes-agent/tools/memory_tool.py`
- `/home/tcf/.hermes/hermes-agent/tools/pattern_detector.py`
- `/home/tcf/.hermes/scripts/`
- `/home/tcf/.hermes/cron/`
- `/home/tcf/.hermes/custom/`
- `/home/tcf/.hermes/profiles/`
- `/home/tcf/.hermes/config.yaml`
- `/home/tcf/.hermes/.env`

## Phase 0 — Containment and profile hygiene

Objective: ensure Curator cannot run anywhere accidentally while we design controls.

### Tasks

1. Back up the root config and all profile configs.
2. Confirm main Curator remains disabled.
3. Add explicit `curator.enabled: false` to each real profile config:
   - `ada`
   - `adila`
   - `amara`
   - `lakshmi`
   - `makeda`
   - `shifa`
4. Do not add or maintain a `sayeeda` profile config. Sayeeda is root/main.
5. Inventory `/home/tcf/.hermes/profiles/sayeeda` if present.
6. If `/home/tcf/.hermes/profiles/sayeeda` contains no unique needed artifacts, remove it in a separate, explicit cleanup step after Travis approval.
7. Confirm no `.curator_state`, `.usage.json`, or run report exists unexpectedly in root or profile homes.
8. Confirm all active systemd services remain `Restart=always`.

### Commands for discovery only

```bash
cd /home/tcf/.hermes/hermes-agent

printf 'MAIN\n'
venv/bin/python - <<'PY'
from agent import curator
print('is_enabled=', curator.is_enabled())
print('should_run_now=', curator.should_run_now())
PY

for p in ada adila amara lakshmi makeda shifa; do
  echo "PROFILE $p"
  HERMES_HOME="$HOME/.hermes/profiles/$p" venv/bin/python - <<'PY'
from agent import curator
print('is_enabled=', curator.is_enabled())
print('should_run_now=', curator.should_run_now())
PY
done
```

### Completion criteria

- Root main: `is_enabled=False`.
- Each real profile: `is_enabled=False`.
- No profile named `sayeeda` is treated as a council member.
- No Curator reports exist except deliberate test artifacts.
- No gateway restart is performed unless Travis approves.

## Phase 1 — Read-only Curator audit mode

Objective: produce Curator reports without creating any Curator state, usage telemetry, archives, or skill edits.

### Tasks

1. Add a read-only inspection script or command path that does not call `run_curator_review()`.
2. It must only read:
   - configs
   - `.bundled_manifest`
   - `.hub/lock.json`
   - skill directory names/frontmatter
   - existing `.usage.json`, if present
   - existing `.curator_state`, if present
3. It must report:
   - Curator enabled/disabled status per home
   - source default risk if missing config
   - agent-created candidates
   - protected candidates accidentally considered mutable
   - pinned status
   - stale/archive threshold projections
   - whether terminal/skill_manage would be available in current code
4. It must not call:
   - `apply_automatic_transitions()`
   - `run_curator_review()`
   - `archive_skill()`
   - `skill_manage`
   - terminal mutations

### Suggested output path

- Root: `/home/tcf/.hermes/logs/curator-audits/`
- Profiles: `/home/tcf/.hermes/profiles/<profile>/logs/curator-audits/`

### Completion criteria

- A read-only audit report can be generated for root and all real profile homes.
- File diff shows only report files created.
- No `.curator_state` created.
- No `.usage.json` created unless it already existed and was untouched.
- No `.archive/` changes.
- No skill file changes.

## Phase 2 — Dry-run engine

Objective: allow Curator logic to compute proposed changes without applying them.

### Required design

Add config:

```yaml
curator:
  enabled: false
  mode: dry_run
  mutate: false
  allow_terminal: false
  require_approval: true
  max_actions_per_run: 0
  max_archives_per_run: 0
```

Add code paths:

1. `apply_automatic_transitions(now=None, dry_run=False)`
   - When `dry_run=True`, compute `would_mark_stale`, `would_archive`, and `would_reactivate`.
   - Do not call `set_state()`.
   - Do not call `archive_skill()`.
2. `run_curator_review(..., dry_run=False)`
   - In dry-run, do not persist `.curator_state` as a real run.
   - If a report is written, clearly label it `dry_run: true`.
3. `_render_candidate_list()`
   - Include protected status and reason.
   - Exclude hard-protected skills or label them as excluded, depending on mode.
4. `_run_llm_review()`
   - In dry-run, do not give the review agent mutation tools.
   - Prefer a plan-only prompt with no `skill_manage` write access and no terminal.

### Completion criteria

- Dry-run can predict stale/archive candidates.
- Dry-run report can be generated repeatedly without changing state.
- Tests prove no files move and no skill files are modified.
- Dry-run remains disabled from automatic gateway/CLI triggers unless explicitly invoked by a new safe command.

## Phase 3 — Allowlist / denylist / protected-name enforcement

Objective: define which skills Curator is allowed to see and mutate.

### Required config

```yaml
curator:
  allowlist: []
  denylist:
    - hermes-*
    - honcho-*
    - memory-*
    - als-*
    - gepa-*
    - thermal-*
    - behavioral-guardrails
    - integration-guardrails
    - two-way-memory-overflow-v2
  protected_paths:
    - /home/tcf/.hermes/skills/devops/hermes-upgrade-safe
    - /home/tcf/.hermes/skills/two-way-memory-overflow-v2
    - /home/tcf/.hermes/skills/devops/integration-guardrails
    - /home/tcf/.hermes/skills/devops/thermal-mass-vault
```

### Enforcement points

Hard protection must be enforced in all of these places:

1. Candidate list construction.
2. Automatic transitions.
3. `archive_skill()` safety check or a Curator wrapper around it.
4. LLM prompt construction.
5. Report generation.
6. Any proposed application layer.

### Semantics

- Empty `allowlist` in `apply` mode means no skills are mutable.
- `denylist` always wins over `allowlist`.
- `protected_paths` always wins over name matching.
- Pinned skills always remain protected.
- Bundled/hub-installed skills remain protected.

### Completion criteria

- Protected skills are not listed as mutable candidates.
- Protected skills cannot be archived by automatic transitions.
- Protected skills cannot be included in an LLM mutation prompt.
- Tests cover exact protected names and wildcard families.

## Phase 4 — Manual approval mode

Objective: Curator may propose changes but cannot apply them until Travis approves.

### Required behavior

1. Curator produces a plan object:

```json
{
  "mode": "approval",
  "dry_run": true,
  "proposed_actions": [
    {
      "action": "archive|patch|create|write_file|remove_file|mark_stale|reactivate",
      "skill": "name",
      "path": "path",
      "reason": "short reason",
      "risk": "low|medium|high",
      "diff_preview": "...",
      "rollback": "how to restore"
    }
  ]
}
```

2. The plan is saved under `logs/curator/<timestamp>/PLAN.json` and `PLAN.md`.
3. No action is applied during plan generation.
4. Applying a plan requires a separate explicit command, not the background gateway ticker.
5. Application should accept a specific plan id and action ids.
6. High-risk actions require per-action approval.
7. Archiving any skill requires explicit approval even if otherwise allowlisted.

### Completion criteria

- The gateway ticker can never apply a plan.
- Plan generation has no mutation side effects.
- Applying a plan with no approved action ids does nothing.
- Applying a plan refuses protected skills even if the plan file is manually edited.

## Phase 5 — Limited apply mode

Objective: allow tightly bounded Curator changes only on intentionally disposable or low-risk skills.

### Initial safe config

```yaml
curator:
  enabled: true
  mode: apply
  mutate: true
  allow_terminal: false
  require_approval: true
  interval_hours: 720
  min_idle_hours: 12
  stale_after_days: 365
  archive_after_days: 9999
  max_actions_per_run: 1
  max_archives_per_run: 0
  allowlist:
    - disposable-curator-test-skill
  denylist:
    - '*'
```

Note: if `denylist: ['*']` is used, add a separate `allowlist_overrides_global_deny: true` only if explicitly implemented. Otherwise use an empty mutable set and apply action ids manually.

### Required limits

- No terminal tool in Curator review agent.
- Low max iterations, configurable. Suggested initial cap: 8 to 20, not 9999.
- No archive action in first limited apply run.
- Only one action per run.
- Full report before and after.
- Backup before applying.

### Completion criteria

- One harmless approved patch or metadata action succeeds on a disposable skill.
- No protected skills appear in before/after changes.
- Rollback is tested.
- Tests and integration guardrails pass.

### Phase 5E hardening status — 2026-05-02

Implemented as continued hardening, without enabling Curator in any real home and without gateway restarts:

- `apply_automatic_transitions()` is permanently read-only. The prior hidden `curator.unsafe_auto_apply: true` escape hatch is ignored and reported via `unsafe_auto_apply_ignored`.
- Manual apply now honors the global `HERMES_CURATOR_ENABLED=0|false|no|off` kill switch and refuses before any write.
- Apply-limit config parsing is fail-closed for hand-edited values:
  - string `'false'` for `allow_terminal` parses as false instead of Python-truthy true;
  - invalid `require_approval` falls back to true;
  - invalid action/archive caps fall back to `1` and `0`;
  - invalid `first_run_archive_block` falls back to true.
- Added regression tests for unsafe auto-apply ignore, kill-switch manual-apply refusal, and fail-closed parsing.

Observed verification: `31 passed, 4 warnings`; real-home smoke confirmed root and six real profiles still disabled, with zero mutable/proposed actions and no-op apply.

### Phase 5F hardening status — 2026-05-02

Implemented as continued hardening, without enabling Curator in any real home and without gateway restarts:

- `curator.enabled` now uses conservative boolean parsing instead of Python truthiness, so hand-edited `enabled: 'false'` remains disabled.
- New `curator-approval-plan` applies now ignore any `approved_action_ids` embedded inside `PLAN.json`; selected actions must come from the explicit apply call / CLI `--action-id` argument.
- Added regression tests for string-false enabled parsing and embedded-plan action-id bypass prevention.

Observed verification: `33 passed, 4 warnings`; real-home smoke confirmed root and six real profiles still disabled, with zero mutable/proposed actions, no-op apply, and embedded plan ids ignored.

### Phase 5G hardening status — 2026-05-02

Implemented as continued hardening, without enabling Curator in any real home and without gateway restarts:

- Legacy `curator-approval-file` payloads now fail closed after approval validation; they are recognized only to return a clear refusal and must be regenerated as structured `PLAN.json` files.
- The old legacy path can no longer mutate via `approve_exact_actions` without action ids/per-action approval.
- `hermes_cli.main` now propagates integer subcommand return codes via `SystemExit`, so Curator apply refusals exit non-zero for scripts and smoke checks instead of printing an error while returning 0.
- Updated the empty-allowlist regression to use a hand-edited new `curator-approval-plan`, preserving coverage of current-plan revalidation without relying on legacy mutation semantics.

Observed verification: `33 passed, 4 warnings`; real-home smoke confirmed root and six real profiles still disabled, with zero mutable/proposed actions, no-op apply, and legacy approval files refused with non-zero exit.

## Phase 6 — Production enabled mode

Objective: make Curator useful while keeping Travis in control.

This phase is not allowed until Phases 0-5 are complete and Travis approves.

### Candidate production config

```yaml
curator:
  enabled: true
  mode: approval
  mutate: false
  allow_terminal: false
  require_approval: true
  interval_hours: 168
  min_idle_hours: 12
  stale_after_days: 180
  archive_after_days: 9999
  max_actions_per_run: 3
  max_archives_per_run: 0
  allowlist: []
  denylist:
    - hermes-*
    - honcho-*
    - memory-*
    - als-*
    - gepa-*
    - thermal-*
    - behavioral-guardrails
    - integration-guardrails
    - two-way-memory-overflow-v2
```

Recommended production stance:

- Let Curator propose consolidation plans.
- Do not allow automatic archive by default.
- Require approval for all writes.
- Use reports to guide manual skill cleanup.

## Required code changes checklist

### Config layer

- Add new Curator defaults to `hermes_cli/config.py`.
- Consider changing missing-config default from enabled to disabled.
- Add optional global env kill switch, e.g. `HERMES_CURATOR_ENABLED=0`.
- Ensure config migration seeds safe defaults without enabling on existing customized installs.

### Curator scheduler

- Make real idle measurement possible.
- Do not pass `float("inf")` from CLI/gateway as fake idleness.
- Provide a safe startup behavior when `curator.enabled` is missing.
- Ensure profile homes do not inherit unsafe defaults.

### Curator engine

- Add mode parser:
  - `off`
  - `report_only`
  - `dry_run`
  - `approval`
  - `apply`
- Add dry-run support to automatic transitions.
- Add candidate filtering.
- Add protected-name/path checks.
- Add action caps.
- Add archive caps.
- Add report-only and plan-only report writers.

### LLM review agent

- Remove terminal by default.
- Restrict toolsets by mode.
- Use a plan-only prompt in report/dry-run/approval modes.
- Remove archive pressure from the prompt.
- Lower `max_iterations` and make it configurable.
- Ensure `skip_memory=True` remains set.
- Ensure no recursive Curator/review nudges.

### Skill mutation layer

- Reuse pinned guard.
- Add Curator protected guard independent of pinning.
- Block protected mutations even if called outside Curator by a Curator-labeled session.
- Refuse terminal-based archive paths in Curator mode.

### Reporting layer

- Add `mode`, `dry_run`, `mutate`, `allow_terminal`, and config snapshot to reports.
- Add excluded/protected candidate counts.
- Add proposed vs applied action distinction.
- Add rollback instructions for every applied action.

## Required tests

Add or update tests under `tests/agent/` and `tests/hermes_cli/`.

### Unit tests

- Missing config defaults safe or profile-safe.
- `curator.enabled: false` prevents `should_run_now`.
- `mode: report_only` never mutates.
- `mode: dry_run` computes but never writes/moves.
- `allowlist` includes only expected skills.
- `denylist` excludes wildcard families.
- `protected_paths` blocks exact path even if name allowlisted.
- Pinned skills remain untouchable.
- Bundled/hub skills remain untouchable.
- `max_actions_per_run` enforced.
- `max_archives_per_run` enforced.
- `allow_terminal: false` removes terminal from review agent tools.
- LLM prompt does not contain aggressive archive pressure.
- Review agent max iterations uses config cap.

### Integration tests

- Root home disabled, profile home missing config does not accidentally run if fail-closed is implemented.
- Dry-run creates only dry-run report files.
- Approval plan creates `PLAN.json` and applies nothing.
- Applying a plan refuses modified plan entries targeting protected skills.
- Restore path works for an intentionally archived disposable skill.

### Regression tests

- Existing Curator status command still works.
- Existing pin/unpin/restore commands still work.
- `skill_manage` still refuses pinned writes.
- Bundled manifest still prevents bundled skills from telemetry and archive.

## Verification checklist per phase

Before phase:

```bash
cd /home/tcf/.hermes/hermes-agent
git status --short
venv/bin/python -m py_compile agent/curator.py tools/skill_usage.py tools/skill_manager_tool.py hermes_cli/curator.py hermes_cli/config.py cli.py gateway/run.py
```

After code changes:

```bash
cd /home/tcf/.hermes/hermes-agent
venv/bin/python -m pytest -q tests/agent/test_curator.py tests/agent/test_curator_activity.py tests/agent/test_curator_classification.py tests/agent/test_curator_reports.py tests/hermes_cli/test_curator_status.py tests/tools/test_skill_usage.py tests/tools/test_skill_manager_tool.py
venv/bin/python -m agent.integration_guardrails
```

Before enabling any Curator mode:

```bash
cd /home/tcf/.hermes/hermes-agent
for home in "$HOME/.hermes" "$HOME/.hermes/profiles/ada" "$HOME/.hermes/profiles/adila" "$HOME/.hermes/profiles/amara" "$HOME/.hermes/profiles/lakshmi" "$HOME/.hermes/profiles/makeda" "$HOME/.hermes/profiles/shifa"; do
  echo "HOME=$home"
  HERMES_HOME="$home" venv/bin/python - <<'PY'
from agent import curator
print('enabled=', curator.is_enabled())
print('should_run_now=', curator.should_run_now())
PY
done
```

After any enabled test:

- Check `logs/curator` report.
- Check no protected skills changed.
- Check no `.archive` changes except approved disposable test skill.
- Check `git status --short`.
- Check root and profile configs still have intended Curator mode.

## Explicit no-go conditions

Stop immediately if any of these are true:

- Any real profile config lacks explicit Curator config.
- `/home/tcf/.hermes/profiles/sayeeda` is being treated as a real Sayeeda profile.
- Curator can access terminal in dry-run/report/approval mode.
- Curator can archive without approval.
- Protected skills appear in mutable candidate list.
- `max_iterations=9999` remains in apply path.
- Gateway/CLI idle gate still uses fake infinity for enabled apply mode.
- Tests are missing for protected skills.
- Reports cannot distinguish proposed vs applied actions.

## Recommended next action

Perform Phase 0 only:

1. Back up profile configs.
2. Add explicit `curator.enabled: false` to the six real profile configs.
3. Inventory the stray `/home/tcf/.hermes/profiles/sayeeda` directory.
4. Report before removing it.
5. Do not enable Curator.
6. Do not run Curator.

After Phase 0, implement Phases 1-4 as code hardening before any limited enablement.

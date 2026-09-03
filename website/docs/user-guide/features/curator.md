---
sidebar_position: 3
title: "Curator"
description: "Fail-closed skill inventory, audit, approval planning, and bounded apply"
---

# Curator

Curator is Hermes' fail-closed maintenance layer for local skills. It does not automatically archive, prune, consolidate, or rewrite skills. Instead it follows one explicit chain:

1. **Canonical inventory** — read every configured skill source and build stable, source-qualified identities.
2. **Read-only audit** — report ownership, provenance, protection, collisions, usage aliases, cron references, and source health.
3. **Dry-run approval plan** — project lifecycle changes without writing skill state.
4. **Explicit apply** — execute exactly one approved `mark_stale` or `reactivate` action after revalidation and backup.

The defaults are intentionally inert. A fresh installation performs no autonomous skill mutation.

## Safety defaults

```yaml
curator:
  enabled: false
  require_approval: true
  allow_terminal: false
  max_actions_per_run: 1
  max_archives_per_run: 0
  first_run_archive_block: true
  stale_after_days: 30
  archive_after_days: 9999
  prune_builtins: false
  allowlist: []
```

These are enforced boundaries, not suggestions:

- `allowlist: []` means no executable candidates.
- Archive proposals can appear in a plan for operator visibility, but archive execution is disabled.
- `auto_apply`, `unsafe_auto_apply`, `allow_terminal: true`, `require_approval: false`, and attempts to raise archive limits do not widen the apply boundary.
- Bundled, Hub-installed, external, plugin, pinned, cron-referenced, protected-name, protected-prefix, denylisted, colliding, malformed, or uncertain-provenance skills cannot become mutable candidates.
- Unknown idleness is not treated as infinite idleness.

The `HERMES_CURATOR_ENABLED=0` environment variable is a kill switch. It blocks apply even when a plan already exists.

## Canonical inventory

```bash
hermes curator inventory
hermes curator inventory --json
hermes curator inventory --json --output /tmp/inventory.json
```

Inventory IDs are source-qualified, such as `local:custom/my-skill`. The report preserves evidence for:

- source and ownership;
- provenance and content hashes;
- canonical and usage aliases;
- collision groups;
- pin, cron, built-in, and path protection;
- bundled, Hub, external, and plugin source health.

The inventory command is read-only. Exactly one existing raw usage source key is required for lifecycle eligibility; zero or multiple matching aliases fail closed without count inflation or migration writes. Explicit `--output` writes only the requested report file and refuses overwrite.

## Audit and plan

```bash
hermes curator audit
hermes curator audit --json
hermes curator audit --write

hermes curator plan
hermes curator plan --json
hermes curator plan --write
```

`audit` and `plan` are pure unless `--write` is supplied. They do not seed usage, write Curator state, create backups, touch logs, or mutate skills. `--write` creates a unique report directory under `~/.hermes/logs/curator/`; existing output is never overwritten.

A plan binds every action to:

- a canonical inventory ID;
- the exact content hash;
- exactly one usage-source key and its full-record fingerprint;
- configuration and profile-scope fingerprints;
- a full-length action digest and plan digest;
- current and projected lifecycle state;
- explicit risk, reason, and rollback metadata.

No private absolute skill path is included in a plan action.

## Explicit bounded apply

```bash
hermes curator apply \
  --plan ~/.hermes/logs/curator/<plan-id>/PLAN.json \
  --action-id action:<64-hex-digest>
```

Passing no action ID is a valid no-op. Passing more than one is refused. Before any state write, apply validates:

1. the strict plan schema and digest;
2. the current profile scope;
3. current config and kill-switch posture;
4. a fresh canonical inventory projection;
5. content and complete usage-record fingerprints;
6. canonical candidate membership and action eligibility;
7. real-path confinement and symlink safety;
8. action-count and action-type bounds;
9. a successful, readable backup manifest and non-empty archive.

The write occurs under the usage-store lock with atomic replacement and compare-after-write verification. Unrelated records must remain byte-semantically unchanged. If a post-write verification fails, Curator restores the exact pre-apply usage bytes and reports rollback status.

Only these actions are executable:

- `mark_stale`: `active → stale`
- `reactivate`: `stale → active`

Archive is report-only in this capability version. Direct `hermes curator archive` and `hermes curator prune` commands fail closed and direct the operator to the plan/apply workflow.

## Scheduled behavior

When Curator is enabled and both interval and measured-idle gates pass, CLI/gateway scheduling uses plan generation only and writes an approval plan. It does not apply actions and does not invoke the historical LLM consolidation pass. On first observation, scheduler metadata may be seeded so the first scheduled plan waits one full interval. Manual `audit` and `plan` remain pure.

```bash
hermes curator run
hermes curator run --dry-run
```

Both forms generate an approval plan only. `--dry-run` is retained for CLI compatibility; it does not select a less-safe path because there is no automatic mutation path.

## Policy and recovery commands

```bash
hermes curator status
hermes curator pause
hermes curator resume
hermes curator pin <skill>
hermes curator unpin <skill>
hermes curator adopt <skill>
hermes curator list-unmanaged
hermes curator backup
hermes curator rollback --list
hermes curator rollback --id <backup-id>
hermes curator restore <legacy-archived-skill>
```

Pin/adopt commands manage explicit operator policy. Backup/rollback and restore are recovery surfaces for existing libraries and legacy archives; they are not automatic Curator lifecycle transitions.

## Backups

Apply requires backups to be enabled. Snapshots live under `~/.hermes/skills/.curator_backups/` and include a manifest plus a non-empty `skills.tar.gz`. If backup creation or verification fails, apply refuses before changing usage state.

```yaml
curator:
  backup:
    enabled: true
    keep: 5
```

## Usage sidecar

Lifecycle and policy state is stored in `~/.hermes/skills/.usage.json`. Candidate identity never comes from a display name alone: Curator first resolves the canonical inventory record, then requires exactly one matching usage alias before it can propose an executable action.

## Disabling Curator


Curator is disabled by default. Keep `curator.enabled: false` to suppress scheduled plan generation. Audit and plan commands remain available for read-only inspection. Use `HERMES_CURATOR_ENABLED=0` as an environment-level emergency stop for apply.

## See also

- [Skills System](/user-guide/features/skills)
- [CLI Commands](/reference/cli-commands)

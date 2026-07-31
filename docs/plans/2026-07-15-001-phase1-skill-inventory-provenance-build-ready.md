# Phase 1 Build-Ready Packet — Canonical Skill Inventory and Provenance

Status: BUILD-READY / IMPLEMENTATION NOT STARTED  
Date: 2026-07-15  
Repo: `/home/tcf/.hermes/hermes-agent`  
Repo HEAD at packet creation: `bcbb64fa1c497881a40cbe0f715d94f61731bfa9`  
Current checkout branch: `main-dashboard-upgrade-20260603-181132`  
Wiki program plan: `/home/tcf/.hermes/obsidian/vault/wiki/projects/hermes-agent/skill-library-cleanup-and-curator-recovery-plan-2026-07-14.md`

## 1. Authority and purpose

This packet is the implementation authority for Phase 1 of the five-phase skill-library cleanup and Curator recovery program.

Phase 1 establishes a deterministic, read-only inventory and provenance model that later Curator audit, planning, cleanup, and monitoring can trust. It does not repair or enable Curator, mutate the live skill library, rewrite the live usage sidecar, or create a cron job.

The packet converts the Wiki objective into code-level contracts, file boundaries, fixtures, commands, and acceptance evidence so an implementation agent can begin without rediscovery.

## 2. Verified baseline

At packet creation:

- Active imports resolve to this checkout:
  - `tools.skill_usage` → `/home/tcf/.hermes/hermes-agent/tools/skill_usage.py`
  - `agent.skill_utils` → `/home/tcf/.hermes/hermes-agent/agent/skill_utils.py`
  - `agent.prompt_builder` → `/home/tcf/.hermes/hermes-agent/agent/prompt_builder.py`
  - `hermes_cli.curator` → `/home/tcf/.hermes/hermes-agent/hermes_cli/curator.py`
  - `cron.jobs` → `/home/tcf/.hermes/hermes-agent/cron/jobs.py`
- `cron.jobs.referenced_skill_names()` exists, but its dependency `load_jobs()` may create directories or auto-repair/rewrite malformed job stores. Phase 1 read-only scans must not call it on an audited home.
- `tools.skill_usage.py` keys `.usage.json` by a display/lookup name, not a stable source-qualified identity.
- `usage_report()` classifies every local non-bundled/non-Hub skill as `agent`, even when the skill is manual and lacks `created_by: agent`.
- `list_agent_created_skill_names()` correctly requires explicit agent-created provenance for non-bundled skills, but aliases and path-qualified records can still split telemetry.
- `agent.skill_utils.extract_skill_description()` truncates the system-prompt description to 60 characters using `desc[:57] + "..."`.
- `agent.prompt_builder.build_skills_system_prompt()` owns the real prompt catalog and may write `.skills_prompt_snapshot.json` on a cold path. Phase 1 must not invoke that write-capable path against the audited live home.
- Existing focused baseline:
  - `tests/tools/test_skill_usage.py`
  - `tests/hermes_cli/test_curator_usage.py`
  - result: **53 passed** on 2026-07-15.
- The checkout has pre-existing untracked skill directories under repo `skills/`. Do not add, delete, stage, rename, or normalize them as part of Phase 1.

Relevant historical hardening donor for later Curator work: `66e17c3aa`. It is context only for Phase 1; do not restore Curator code in this phase.

## 3. Phase 1 scope decision

The Wiki says to merge usage aliases and backfill missing records. Persisting those changes to the live `.usage.json` would violate the read-only Phase 1 gate and would couple this phase to approval/rollback machinery that belongs later.

Therefore Phase 1 implements:

1. canonical identity in memory;
2. deterministic alias projection without count inflation;
3. explicit proposed migration actions;
4. read-only baseline output;
5. temporary-fixture proof that a future migration could be applied safely.

It does **not** persist the proposed migration to a real home. Physical sidecar migration is an approval-gated Phase 4 action after Curator policy and rollback are restored.

## 4. Objective and definition of done

Phase 1 is complete when:

- every discovered skill receives one stable canonical ID or an explicit collision/error disposition;
- provenance is separated into `agent`, `manual`, `bundled`, `hub`, `external`, and `plugin` rather than conflating local manual content with agent sediment;
- usage aliases are projected into one canonical read-only record without summing duplicate counters;
- missing usage records, orphan usage keys, ambiguous aliases, malformed metadata, cron uncertainty, and protected ownership are explicit;
- hygiene metrics needed by Phase 3 are deterministic;
- `hermes curator inventory --format text|json` works without importing or invoking the broken Curator engine;
- repeated scans produce identical semantic JSON and do not change any file under the audited `HERMES_HOME`;
- existing skill discovery, telemetry, and Curator CLI tests remain green.

## 5. Non-goals

Do not perform any of the following:

- edit, merge, compact, archive, delete, move, pin, or unpin a real skill;
- rewrite live `.usage.json`;
- create `.curator_state`, `.archive`, logs, reports, snapshots, or `.skills_prompt_snapshot.json` under an audited home;
- modify `agent/curator.py` or restore audit/plan/apply behavior;
- change Curator defaults or `config.yaml`;
- create or modify cron jobs;
- restart a gateway or service;
- add an LLM call, embedding dependency, network call, package, core model tool, background hook, or automatic migration;
- treat low usage as retirement authority;
- push, publish, or release.

## 6. Scope denominator

The inventory must classify all discovered sources, even when lifecycle ownership is protected:

1. local skill roots under `<HERMES_HOME>/skills`;
2. bundled skills named by `.bundled_manifest`;
3. Hub skills named or path-resolved by `.hub/lock.json`;
4. configured `skills.external_dirs` roots;
5. plugin-provided skills discoverable through the installed plugin manager, if plugin discovery is available without side effects;
6. inactive/archive/support-package `SKILL.md` files as excluded counts, not active skills;
7. usage records with no unambiguous active owner as orphans;
8. cron references from the raw cron jobs store, including disabled and paused jobs.

If plugin discovery cannot be performed without runtime activation or mutation, emit a top-level `source_status.plugins = "unavailable"` issue. Do not silently omit the source and do not block the rest of the inventory.

## 7. Implementation surface

### Required new module

`tools/skill_inventory.py`

This module owns the pure/read-only inventory model. It may import lightweight parsing and path helpers from `agent.skill_utils`, but it must not import `agent.curator`.

Required public functions:

```python
def canonical_skill_id(root_kind: str, relative_skill_dir: str, *, root_id: str | None = None) -> str:
    """Return a deterministic source-qualified skill identity."""


def scan_skill_inventory(
    hermes_home: Path | None = None,
    *,
    include_plugins: bool = True,
) -> dict:
    """Return a deterministic inventory without writing to the audited home."""


def project_usage_aliases(
    skill_records: list[dict],
    raw_usage: dict,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Return canonical usage projections, alias conflicts, and orphan records."""


def render_inventory_text(payload: dict) -> str:
    """Render an operator-readable inventory summary."""
```

Private helpers should isolate:

- side-effect-free raw YAML/JSON reads;
- active `SKILL.md` traversal using `iter_skill_index_files()`;
- provenance resolution;
- alias candidate construction;
- usage merge policy;
- raw cron reference parsing;
- support-file and link metrics;
- deterministic hashing and sorting.

### CLI integration

Extend `hermes_cli/curator.py` with:

```text
hermes curator inventory --format text
hermes curator inventory --format json
```

Contract:

- default format: `text`;
- stdout only;
- no `--write` in Phase 1;
- no Curator-enabled check;
- no import of `agent.curator`;
- non-zero exit only for a fatal inability to inspect the local skills root or serialize output;
- partial source failures are represented in `source_status` and `issues` while the command exits zero if the local inventory remains usable.

### Existing files permitted for narrow edits

- `hermes_cli/curator.py` — register/render only the new read-only command.
- `agent/skill_utils.py` — only if a genuinely shared pure helper prevents duplicate discovery/parsing logic.
- `tools/skill_usage.py` — only if extracting a pure record-normalization helper is necessary; existing mutation and lifecycle semantics must not change.
- tests named below.

### Files forbidden in Phase 1

- `agent/curator.py`
- `hermes_cli/config.py`
- `gateway/run.py`
- `cli.py`
- `cron/jobs.py`
- `cron/scheduler.py`
- root/profile `config.yaml`
- any real `SKILL.md`
- any real `.usage.json`, `.curator_state`, `.archive`, `.hub/lock.json`, `.bundled_manifest`, cron store, or prompt snapshot

If the design appears to require a forbidden file, stop and document the blocker rather than crossing the boundary.

## 8. Canonical identity contract

Canonical IDs are machine identities, not user-facing skill names.

Required forms:

```text
local:<relative-posix-skill-dir>
external:<root-fingerprint>:<relative-posix-skill-dir>
plugin:<namespace>:<skill-name>
```

Examples:

```text
local:devops/hermes-upgrade-safe
local:social-media/x-account-cleanup
external:a13f529bd2c4:productivity/getnote
plugin:superpowers:writing-plans
```

Rules:

- normalize separators to `/`;
- strip leading `/` and redundant `.` segments;
- reject `..` traversal;
- preserve category nesting;
- use the relative skill directory, not only frontmatter `name`;
- external root fingerprint is the first 12 hex characters of SHA-256 over the resolved root path; do not emit the absolute root path in normal JSON output;
- plugin IDs use the plugin namespace plus skill name;
- canonical IDs must be stable across process restarts and independent of filesystem iteration order;
- display name, lookup aliases, provenance, ownership, and lifecycle eligibility remain separate fields.

## 9. Provenance and ownership contract

Allowed `provenance` values:

- `agent` — explicit `.usage.json` marker `created_by == "agent"` or legacy `agent_created == true`, and not overridden by a stronger upstream owner;
- `manual` — local skill without bundled/Hub/external/plugin ownership and without an agent-created marker;
- `bundled` — matched by bundled manifest identity;
- `hub` — matched by Hub lock name or install path;
- `external` — located under configured external root;
- `plugin` — provided by an installed plugin namespace;
- `unknown` — contradictory or unreadable evidence; always protected.

Ownership precedence:

```text
plugin/external > hub > bundled > explicit agent > manual
```

If evidence conflicts, preserve every evidence item in `provenance_evidence`, add an issue, select the stronger external owner, and set `curator_managed: false`.

Required independent flags/reasons:

- `curator_managed`
- `pinned`
- `cron_referenced`
- `disabled`
- `platform_compatible`
- `environment_visible`
- `protected_reasons[]`

Any `unknown`, external, plugin, Hub, bundled-with-pruning-off, pinned, disabled, cron-referenced, malformed, or identity-collision record must be protected from future mutation.

## 10. Alias and usage projection contract

Candidate aliases for a local skill may include:

- frontmatter name;
- directory basename;
- relative path (`devops/foo`);
- slash-prefixed relative path (`/devops/foo`);
- category-qualified name (`devops:foo`) when unambiguous;
- trusted absolute path under the active skill root;
- already canonical ID.

Rules:

1. An alias maps only when it resolves to exactly one canonical skill.
2. Ambiguous aliases are reported in `alias_conflicts`; they are never guessed.
3. Unknown usage keys become `usage_orphans`.
4. Counters use `max`, not `sum`, across aliases to avoid inflating mirrored telemetry:
   - `use_count`
   - `view_count`
   - `patch_count`
5. Activity timestamps use the latest valid timestamp per field.
6. `created_at` uses the earliest valid timestamp.
7. `pinned` is logical OR, but a conflict is recorded.
8. Explicit agent-created provenance is logical OR unless stronger ownership overrides it.
9. State disagreements are reported; installed active content must not be silently classified archived.
10. Unknown fields are preserved in migration-plan evidence, not silently discarded.

The output includes a proposal-only migration plan with actions such as:

- `create_canonical_record`
- `merge_alias_records`
- `backfill_observability_record`
- `quarantine_ambiguous_alias`
- `preserve_orphan_for_review`

Every action must have stable `action_id`, source keys, target canonical ID, reason, risk, and projected record. No action is applied in Phase 1.

## 11. Read-only cron-reference contract

Do not call `cron.jobs.load_jobs()` or `referenced_skill_names()` during the audited scan because `load_jobs()` calls `ensure_dirs()` and may rewrite malformed stores.

Instead:

- resolve the configured/default jobs file path without creating directories;
- if missing, report `source_status.cron = "absent"` and an empty reference set;
- parse expected `{ "jobs": [...] }` and legacy bare list in memory;
- never auto-repair;
- normalize both `skill` and `skills` fields;
- include paused and disabled jobs;
- on malformed/unreadable content, report `source_status.cron = "error"`, add a blocking issue, and mark cron-reference certainty unknown for every otherwise mutable local skill.

A cron read failure must never be interpreted as proof that no skills are referenced.

## 12. Hygiene metrics required in Phase 1

Per skill:

- primary `SKILL.md` bytes and SHA-256;
- source description characters;
- 60-character prompt description from `extract_skill_description()`;
- `description_truncated`;
- support-file count and bytes under `references/`, `templates/`, `assets/`, and `scripts/`;
- top-level linked-file names/count without loading support content into the prompt;
- exact duplicate primary-content hash groups;
- malformed/missing frontmatter fields;
- broken relative Markdown links that target files inside the skill package;
- project/date/session-like support filename count as a review signal, not an archive decision;
- projected usage/activity metrics.

Top level:

- active skill count by source/provenance/category;
- excluded/archive/support-package counts;
- total source-description characters;
- total rendered 60-character description characters;
- deterministic catalog token estimate when an already-installed tokenizer is available;
- explicit tokenizer name/status; never install or download one;
- primary/support bytes;
- exact duplicate groups;
- alias conflicts and usage orphans;
- source status for local, bundled, Hub, external, plugin, usage, cron, and tokenizer.

Token metrics are diagnostic. Their absence must not make the inventory nondeterministic or fail the scan.

## 13. Output schema

Required top-level shape:

```json
{
  "schema_version": 1,
  "mode": "read_only_inventory",
  "scan_fingerprint": "sha256...",
  "source_status": {},
  "summary": {},
  "skills": [],
  "exact_duplicate_groups": [],
  "alias_conflicts": [],
  "usage_orphans": [],
  "migration_plan": {
    "mode": "proposal_only",
    "actions": []
  },
  "issues": []
}
```

Determinism requirements:

- no wall-clock timestamp in the semantic payload;
- sorted keys in CLI JSON;
- skills sorted by canonical ID;
- issues/actions sorted by stable IDs;
- `scan_fingerprint` computed from the semantic source manifest, not mtimes;
- absolute private paths omitted from standard output;
- an identical fixture scanned twice yields byte-identical JSON.

## 14. Test fixtures and required tests

### New tests

- `tests/tools/test_skill_inventory.py`
- `tests/hermes_cli/test_curator_inventory.py`

### Required fixture cases

1. flat manual local skill;
2. category-nested explicit agent skill;
3. bundled skill;
4. Hub skill with `install_path` and frontmatter name differing from lock key;
5. external skill;
6. plugin skill when a side-effect-free fake plugin manager is injected;
7. duplicate frontmatter names in different roots;
8. duplicate primary content under different canonical IDs;
9. support-package `SKILL.md` excluded from active discovery;
10. archived skill excluded but counted;
11. malformed frontmatter;
12. broken relative link;
13. over-60-character description with exact prompt truncation;
14. aliases using bare, slash, colon, relative, absolute, and canonical forms;
15. ambiguous alias collision;
16. orphan usage key;
17. divergent alias counters proving `max`, not `sum`;
18. conflicting lifecycle/pin/provenance fields;
19. missing `.usage.json`;
20. malformed `.usage.json` reported rather than silently treated as clean;
21. missing cron store;
22. valid paused/disabled cron references;
23. malformed cron store causing unknown/protected posture;
24. tokenizer unavailable;
25. repeated scan byte identity;
26. before/after filesystem fingerprint identity;
27. CLI JSON parseability and stable ordering;
28. CLI text includes verdict, counts, source degradation, and proposal-only status;
29. CLI command succeeds while Curator is disabled and broken audit/plan APIs remain untouched;
30. standard output contains no temporary absolute path.

### Existing regression envelope

At minimum:

```bash
venv/bin/python -m pytest -q \
  tests/tools/test_skill_inventory.py \
  tests/hermes_cli/test_curator_inventory.py \
  tests/tools/test_skill_usage.py \
  tests/hermes_cli/test_curator_usage.py \
  tests/agent/test_prompt_builder.py
```

If shared discovery helpers change, add the relevant `skills_tool`, external-skill, platform, environment, and prompt-snapshot tests discovered by test collection.

## 15. Read-only verification protocol

Use a temporary `HERMES_HOME` first.

```bash
TMP_HOME="$(mktemp -d)"
trap 'rm -rf "$TMP_HOME"' EXIT
mkdir -p "$TMP_HOME/skills"

# Populate only deterministic fixtures through test helpers or explicit fixture files.
HERMES_HOME="$TMP_HOME" venv/bin/python -m pytest -q \
  tests/tools/test_skill_inventory.py \
  tests/hermes_cli/test_curator_inventory.py
```

Before any live read-only smoke, compute a semantic filesystem manifest of:

- `skills/` excluding lock files created by unrelated active processes only when explicitly documented;
- `.usage.json`;
- `.skills_prompt_snapshot.json`;
- `.curator_state`;
- `.archive/`;
- cron jobs store;
- root `config.yaml`.

Then run:

```bash
HERMES_HOME="$HOME/.hermes" venv/bin/hermes curator inventory --format json > /tmp/hermes-skill-inventory.json
HERMES_HOME="$HOME/.hermes" venv/bin/hermes curator inventory --format text
```

Recompute the manifest. Before/after hashes and path sets must be identical. `/tmp/hermes-skill-inventory.json` is outside the audited home and is an explicit shell redirection, not an implicit scanner write.

Do not run the live smoke until the temporary-home no-write tests pass.

## 16. Acceptance map

| ID | Capability | Evidence |
|---|---|---|
| P1-01 | Canonical ID | Stable source-qualified ID for every unambiguous discovered skill |
| P1-02 | Provenance | Agent/manual/bundled/Hub/external/plugin/unknown separated with evidence |
| P1-03 | Usage projection | Aliases projected with max-counter policy and no inflation |
| P1-04 | Ambiguity safety | Collisions, orphan keys, malformed sources, and unknown cron posture explicit |
| P1-05 | Protection inputs | Pin, cron, source owner, disabled, platform/environment, and protected reasons surfaced |
| P1-06 | Hygiene metrics | Description, body, support, duplicate, link, and token-status metrics deterministic |
| P1-07 | Migration proposal | Stable proposal-only actions; no application function or CLI flag |
| P1-08 | CLI | `hermes curator inventory --format text|json` works independently of Curator engine |
| P1-09 | Read-only proof | Byte/path-identical audited home before and after repeated scans |
| P1-10 | Regression | New tests and existing discovery/usage/prompt tests pass |
| P1-11 | Live baseline | Root inventory generated after temporary proof, with no live mutation |
| P1-12 | Scope truth | Unsupported plugin/tokenizer/source coverage marked degraded, never silently omitted |

Phase 1 PASS requires P1-01 through P1-12. Any unmet row yields PARTIAL with the exact gap.

## 17. Implementation sequence

1. Create an isolated worktree from packet HEAD.
2. Re-run the 53-test baseline.
3. Write fixtures and failing tests for canonical identity, provenance, alias projection, cron corruption, determinism, and no-write behavior.
4. Implement `tools/skill_inventory.py` with no CLI wiring.
5. Run focused unit tests.
6. Add the thin `hermes curator inventory` CLI.
7. Run CLI and regression tests.
8. Inspect `git diff --check`, imports, placeholders, and the complete diff.
9. Run temporary-home no-write proof twice.
10. Only after that passes, run the live root read-only smoke with before/after manifest verification.
11. Update this packet’s implementation-evidence section or create one concise closeout note; do not create a new phase or successor packet.
12. Stop before Phase 2.

## 18. Worktree and repository isolation

The current checkout is dirty with pre-existing untracked skill directories. Work in an isolated worktree:

```bash
cd /home/tcf/.hermes/hermes-agent
git worktree add \
  /home/tcf/.hermes/worktrees/skill-inventory-phase1 \
  -b fix/skill-inventory-provenance-phase1 \
  bcbb64fa1c497881a40cbe0f715d94f61731bfa9
cd /home/tcf/.hermes/worktrees/skill-inventory-phase1
```

If that branch or path already exists, inspect it; do not delete or overwrite it blindly. Do not stage unrelated files. Local commits are allowed for implementation history; do not push or publish.

## 19. Stop conditions

Stop and report PARTIAL if:

- the active code path differs from the paths recorded above;
- the packet HEAD is unavailable or the worktree cannot be created safely;
- a scan creates or changes any audited-home file;
- canonical alias resolution has more than one target and code attempts to guess;
- cron/plugin/usage corruption is silently converted to an empty clean state;
- implementing the inventory requires changing a forbidden file;
- a test requires package installation or network access;
- existing prompt/discovery/usage behavior regresses;
- live inventory exposes absolute private paths or raw secrets;
- any request arises to modify cron, config, skills, gateways, profiles, Curator mutation paths, or external systems.

## 20. Completion report format

Report:

1. verdict: PASS or PARTIAL;
2. exact changed files;
3. canonical identity/provenance decisions implemented;
4. new tests and regression counts;
5. temporary-home before/after no-write proof;
6. live-home before/after no-write proof, if reached;
7. inventory summary and degraded sources;
8. Git diff/status and local commit, if made;
9. explicit statement that Curator remains disabled and no skills, usage state, cron jobs, configs, gateways, or profiles were mutated.

Do not claim Phase 2 readiness from unit tests alone. Phase 2 begins only after Phase 1’s full acceptance map is reconciled.

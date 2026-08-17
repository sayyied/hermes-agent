# Council Development Orchestration and Evidence — Integrated Implementation Plan

Status: IMPLEMENTED / CANDIDATE-BOUND CLOSURE EXTERNALIZED TO EVIDENCE REGISTRY

Date: 2026-08-15

Repository: `/home/tcf/.hermes/hermes-agent`

Baseline branch: `main-dashboard-upgrade-20260603-181132`

Baseline HEAD: `5d0b063dd65f7de4ad4d884acfa428c9238b5566`

Implementation starting commit: `ed34b24f8daeda0406f1ac77042ba66c96f611ac`

Implementation branch: `council-development-orchestration-v1`

Wiki synthesis: `/home/tcf/.hermes/obsidian/vault/wiki/projects/hermes-agent/council-development-orchestration-and-evidence-2026-08-15.md`

## 1. Decision and authority

This document is the single repository implementation authority for upgrading Travis's existing continuous development workflow with shallow specialist-led delegation and evidence-backed completion gates.

It extends the current workflow; it does not replace it with a second project-management system.

Authority order:

1. A product repository's capability register and acceptance map define what must be built and observed.
2. This plan defines how Sayeeda, named Council profiles, generic subagents, evidence receipts, and Adila gates cooperate across repositories.
3. Root/profile `SOUL.md` files carry short behavioral invariants only.
4. The shared workflow skill carries the reusable operating procedure and templates.
5. Machine-readable receipts index evidence; they never become the requirements authority and never prove completion by self-attestation.
6. The Wiki page is navigation and durable synthesis, not implementation authority.

No new phase stack, Kanban board, command-brief series, or duplicate status ledger is authorized by this plan. Existing project continuation remains the default.

## 2. Verified current baseline

### 2.1 Hermes delegation already supplies the required substrate

The active checkout already provides:

- isolated child context and terminal/file state;
- parent-context protection: the parent receives the task and compact result, not the child's full trajectory;
- blocked leaf tools for recursive delegation, user clarification, memory writes, messaging, and cron creation;
- asynchronous completion delivery with durable SQLite records and session routing;
- progress-based stale-worker handling;
- configurable concurrency and depth;
- explicit leaf versus orchestrator roles;
- self-report warnings requiring the parent to verify external side effects.

Observed active configuration on 2026-08-15:

```yaml
delegation:
  max_concurrent_children: 3
  max_spawn_depth: 1
  orchestrator_enabled: true
  subagent_auto_approve: false
```

This is already the correct safety posture for the proposed workflow: shallow trees, bounded fan-out, and no dangerous-command auto-approval.

The baseline checkout was the unrelated historical branch `main-dashboard-upgrade-20260603-181132`. The repository plan is committed from that exact baseline on the dedicated `council-development-orchestration-v1` branch so implementation does not accumulate on the historical branch. No workflow implementation, profile mutation, merge, or release is part of this planning commit.

### 2.2 Existing process doctrine is strong but incomplete

Sayeeda and the named specialist SOULs already require:

- continuous product-complete execution;
- one capability register and acceptance map per product;
- proportional verification;
- real profile attribution;
- product-surface evidence rather than paperwork;
- explicit veto and protected-action boundaries.

The missing contract is narrower:

- when named specialists should use generic subagents;
- what authority remains with the named specialist;
- how path ownership prevents overlapping writers;
- what compact handoff a generic worker must return;
- when evidence receipts are generated;
- how stale evidence is invalidated;
- when Adila reviews without becoming a bottleneck.

### 2.3 Existing evidence systems must not be duplicated

The repository already publishes E2E screenshots through a trusted default-branch GitHub workflow. Local skills already define exact-candidate review and Council consultation evidence. The new mechanism must reference those surfaces where applicable, not create a competing release-proof or B2B evidence system.

## 3. Target operating model

```text
Travis
  -> Sayeeda: accountable orchestrator and integrated-candidate owner
       -> named specialist profile: domain owner and decision authority
            -> zero to three bounded generic leaf subagents
       -> Sayeeda: cross-domain integration and end-to-end acceptance
       -> Adila: independent risk/final-candidate veto gate
```

### 3.1 Sayeeda responsibilities

Sayeeda must:

- identify the complete product denominator before delegation;
- choose direct execution for trivial/local work;
- consult real named profiles for consequential specialist judgment;
- pin repository, baseline/candidate, allowed paths, acceptance IDs, interfaces, protected boundaries, and verification expectations;
- assign one mutable owner per path at a time;
- integrate all work into one candidate;
- independently reproduce decisive checks;
- reconcile the canonical capability register and acceptance map;
- preserve unresolved vetoes and blockers;
- issue the final integrated status.

Delegation does not transfer Sayeeda's integration accountability.

### 3.2 Named specialist responsibilities

A named specialist may delegate bounded reconnaissance, research, isolated implementation, test creation, test execution, or artifact inspection to generic subagents.

The specialist remains responsible for:

- domain decisions and trade-offs;
- worker scope and allowed paths;
- inspection of worker output and diffs;
- reproduction of decisive checks;
- domain-local limitations and residual risks;
- the attributable specialist recommendation or veto.

Generic workers never become Ada, Zaha, Makeda, Lakshmi, Amara, Shifa, or Adila by prompt label.

### 3.3 Generic subagent responsibilities

A generic worker receives only the minimum relevant context:

- objective;
- repository/worktree and candidate identity;
- allowed and forbidden paths;
- acceptance IDs;
- input/interface contracts;
- expected deliverable;
- exact checks to run;
- stop conditions.

Its compact return contains:

- files inspected or changed;
- findings or patch reference;
- assumptions;
- commands actually run and results;
- artifact references;
- unresolved risks or blockers.

A worker may report observations. It may not declare the whole domain, capability, product, or phase complete.

### 3.4 Adila responsibilities

Adila remains independent. She reviews:

- hard-to-reverse architecture decisions;
- security, privacy, destructive migration, finance, health, legal, or reputational risk;
- material cross-domain integration;
- the final candidate;
- remediation of her own prior vetoes.

Adila does not review every edit. Her review is read-only against a frozen candidate or disposable copy where practical. She does not repair the candidate she is judging and then approve her own repair. A prior veto remains active until an attributable re-review lifts it for the applicable candidate.

## 4. Collaboration controls

### 4.1 Complexity gate

Use direct Sayeeda/specialist execution when the work is local, sequential, or cheaper to perform than explain.

Use generic subagents only when at least one is true:

- independent searches or inspections can run in parallel;
- a narrow implementation unit has non-overlapping paths and a stable contract;
- a long test or artifact-review task would flood the specialist's context;
- separate adversarial or alternative analysis has material value.

Before adding a worker, ask: will it reduce critical-path time or context load more than it adds handoff and synthesis work? If not, do not delegate.

### 4.2 Fan-out and depth

- Default: zero or one generic worker per named specialist.
- Maximum without an explicit exception: three concurrent children, matching current configuration.
- Default depth: one child level, matching current configuration.
- Do not raise `max_spawn_depth` for this workflow.
- Do not increase concurrency merely because capacity exists.
- Do not run overlapping broad builds, emulators, or test suites when system contention would make evidence unreliable.

### 4.3 Path and interface ownership

Before parallel writes:

- list mutable paths by owner;
- identify shared schemas/interfaces;
- freeze or sequence shared-interface changes first;
- forbid concurrent edits to the same file;
- stop and re-coordinate when a worker discovers that it must cross an ownership boundary.

Parallel green branches do not prove the integrated candidate works.

### 4.4 Sync points

Use sync points only when information must cross a boundary:

1. contract sync before parallel implementation;
2. domain-owner inspection before handoff to Sayeeda;
3. integration sync after merge/application;
4. risk/final-candidate review when triggered.

Do not create recurring progress meetings, phase packets, or acknowledgement loops.

## 5. Evidence receipt contract

### 5.1 Purpose

JSON is the transport and indexing format for evidence. It is not completion proof by itself.

Receipts are generated for meaningful state transitions:

- `capability_checkpoint`;
- `domain_review`;
- `integration_review`;
- `veto` or `veto_lift`;
- `final_candidate_review`.

Do not generate a receipt after every edit, tool call, worker, or arbitrary numbered phase.

### 5.2 Required receipt fields

The v1 schema must require:

- `schema_version`;
- `receipt_type`;
- stable `receipt_id` derived from a canonical payload;
- `created_at`;
- task/capability and acceptance IDs;
- actor kind and attributable profile when applicable;
- delegated contributors and their bounded scopes;
- repository identity;
- base commit, head commit, tree identity, and dirty-candidate identity where applicable;
- capability-register and acceptance-map references/digests;
- changed or inspected surfaces;
- observations per acceptance ID;
- commands actually run, exit codes, output digests, and timestamps;
- content-addressed artifact references;
- limitations, blockers, and unresolved risks;
- reviewer decision and superseded receipt/veto IDs where applicable;
- explicit excluded claims.

### 5.3 Status vocabulary

Allowed implementation/evidence dispositions:

- `pending`;
- `in_progress`;
- `implemented_unverified`;
- `locally_verified`;
- `domain_verified`;
- `integration_verified`;
- `blocked_with_evidence`;
- `deferred_by_travis`;
- `vetoed`;
- `final_candidate_pass`.

The schema must not define an authoritative free-standing `complete: true` field.

### 5.4 Semantic validation

Schema validity is administrative hygiene only. The validator must also fail when:

- a passing observation lacks an acceptance ID or evidence reference;
- an acceptance ID is unknown to the referenced acceptance map;
- current repository identity differs from the receipt's candidate identity;
- a dirty candidate omits modified, deleted, renamed, or relevant untracked files;
- a command record lacks exit status or output digest;
- a named-profile verdict lacks attributable profile/session or trace evidence;
- an integration/final verdict relies only on generic-worker self-report;
- a veto lift does not name the veto it supersedes;
- a final-candidate receipt omits unresolved denominator rows;
- a required UI capability has only backend/CLI/static evidence;
- the receipt attempts to imply commit, push, PR, merge, deployment, or release state without independent observed fields.

### 5.5 Storage and churn control

Default active evidence location:

```text
<repo>/.hermes-work/evidence/<capability-id>/<receipt-id>.json
```

Projects should ignore `.hermes-work/` unless they explicitly choose another local artifact root.

Durable evidence should normally be:

- attached as a CI/run artifact;
- referenced by content hash from the canonical acceptance map or status row; or
- selectively copied into an existing project proof directory when the repository contract requires it.

Do not commit every intermediate receipt. Do not create a second completion ledger from receipts.

## 6. Exact implementation changes

### Group A — Shared workflow skill

Create:

- `skills/devops/council-development-orchestration/SKILL.md`
- `skills/devops/council-development-orchestration/templates/specialist-brief.md`
- `skills/devops/council-development-orchestration/templates/generic-worker-brief.md`
- `skills/devops/council-development-orchestration/templates/capture-input.example.json`
- `skills/devops/council-development-orchestration/templates/receipt.schema-valid.example.json`
- `skills/devops/council-development-orchestration/references/evidence-receipt-contract.md`

The skill contains the operating model, complexity gate, path-ownership rules, compact handoff contract, risk triggers, receipt lifecycle, verification levels, and anti-patterns. It links instead of duplicating detailed B2B/exact-candidate doctrine from `seven-profiles`, `council-consultation-evidence`, `repo-first-command-brief-orchestration`, and `karpathy-guidelines`.

No new core model tool is justified.

### Group B — Receipt schema, validator, and focused tests

Create:

- `docs/workflows/schemas/development-evidence-receipt.v1.schema.json`
- `scripts/development_evidence.py`
- `tests/scripts/test_development_evidence.py`

The script provides only local developer commands:

```text
python scripts/development_evidence.py capture --repo <path> --input <observations.json> --output <receipt.json>
python scripts/development_evidence.py validate --repo <path> --receipt <receipt.json> --acceptance-map <path>
python scripts/development_evidence.py verify-current --repo <path> --receipt <receipt.json>
```

Constraints:

- standard library plus the repository's existing `jsonschema` dependency when available;
- no network calls;
- no new core Hermes tool;
- no config, provider, credential, gateway, cron, systemd, or autostart changes;
- no automatic command execution from receipt text;
- capture Git identity and file state from the repository rather than trusting agent-authored values;
- deterministic canonical JSON and receipt ID;
- secrets and raw private content excluded;
- output root must be explicit or default to `.hermes-work/evidence/`;
- validator is read-only.

Tests cover:

- clean and dirty candidate identity;
- modified/deleted/renamed/untracked file coverage;
- deterministic canonicalization and receipt IDs;
- stale HEAD/tree rejection;
- missing acceptance/evidence rejection;
- unknown acceptance IDs;
- generic worker attempting a named-profile verdict;
- unsupported `complete` field;
- veto supersession requirements;
- UI acceptance with backend-only evidence;
- no mutation during validation.

Do not add global CI enforcement in v1. First prove the tool on this workflow rollout and one real product capability. CI adoption is an opt-in project decision after the local contract is stable.

### Group C — SOUL invariants

Back up each active file before editing. Apply concise, role-preserving changes to:

- `/home/tcf/.hermes/SOUL.md`;
- `/home/tcf/.hermes/profiles/ada/SOUL.md`;
- `/home/tcf/.hermes/profiles/makeda/SOUL.md`;
- `/home/tcf/.hermes/profiles/amara/SOUL.md`;
- `/home/tcf/.hermes/profiles/lakshmi/SOUL.md`;
- `/home/tcf/.hermes/profiles/shifa/SOUL.md`;
- `/home/tcf/.hermes/profiles/adila/SOUL.md`;
- `/home/tcf/.hermes/profiles/zaha/SOUL.md`.

Add a short `Delegated Work and Evidence Contract` rather than duplicating the full skill:

- generic subagents are bounded workers, not named Council members;
- the named specialist retains ownership and must inspect/reproduce decisive output;
- generic workers cannot issue whole-domain, whole-product, or named-profile verdicts;
- one mutable owner per path;
- shallow fan-out by default;
- evidence receipts index observed proof and never self-certify completion;
- stale candidate evidence is invalid;
- specialist-local PASS cannot close Sayeeda's integrated acceptance;
- protected action boundaries remain unchanged.

Role-specific additions:

- Ada: integration, migration, operability, and active-path reproduction.
- Zaha: real screenshots, interaction states, responsive and accessibility proof.
- Makeda: primary-source provenance, counterevidence, source freshness, and claim-level support.
- Lakshmi: source data, calculations, assumptions, downside, and authorization separation.
- Amara: product-truth and evidence-backed public claims; no publishing authority.
- Shifa: source quality, uncertainty, escalation, and no diagnosis/medical-action authority.
- Adila: independent read-only review, exact veto/lift lineage, and no self-review after repair.

Do not modify Dreamer. Dreamer's bounded ideation authority is separate from Council specialist execution and completion gates.

Do not restart any gateway merely for SOUL changes. Verify new-session loading separately; any gateway restart remains explicitly approval-gated.

### Group D — Existing skill alignment

Patch only small cross-references/trigger notes in:

- `seven-profiles` — named specialist may use generic workers but generic output never becomes named-profile counsel;
- `repo-first-command-brief-orchestration` — use one live register plus meaningful gate receipts, not per-agent phase reports;
- `council-consultation-evidence` — distinguish a specialist's worker evidence from the specialist's attributable decision.

Do not duplicate those skills' detailed transport, exact-candidate, or closeout material into the new skill.

### Group E — Pilot and independent review

Pilot the workflow on this rollout itself:

1. Sayeeda owns the integrated candidate.
2. Ada reviews schema/validator architecture and focused tests.
3. Makeda reviews provenance/evidence semantics.
4. Zaha is consulted only if a user-facing receipt/dashboard surface is introduced; none is planned in v1.
5. Adila reviews the final candidate and can veto unsupported completion semantics or artifact churn.
6. Generate one `final_candidate_review` receipt from independently observed evidence.

Then pilot it on one real multi-surface capability in an active product before any global CI requirement.

## 7. Canonical capability register

| ID | Capability | Implementation surface | Disposition |
|---|---|---|---|
| CDO-001 | Shallow specialist-led delegation contract | workflow skill + SOUL invariants | implemented / locally verified |
| CDO-002 | Compact generic-worker brief and handoff | workflow skill templates | implemented / pilot verified |
| CDO-003 | One-owner-per-path and interface sync controls | workflow skill | implemented / locally verified |
| CDO-004 | Evidence receipt v1 schema | repo schema | implemented / locally verified |
| CDO-005 | Deterministic capture/validation CLI | repo script | implemented / locally verified |
| CDO-006 | Candidate/staleness semantic validation | script + tests | implemented / locally verified |
| CDO-007 | Named-profile attribution and veto lineage | skill + schema + SOULs | implemented / gate enforced by pinned current-candidate decisions |
| CDO-008 | Local evidence storage and churn control | skill + script | implemented / locally verified |
| CDO-009 | Exact current-setup rollout verification | profile/SOUL/skill resolution checks | implemented / locally verified |
| CDO-010 | Rollout pilot and final Adila gate | pilot receipt + attributable review | implemented / final outcome lives in candidate-bound receipts |

No row may silently disappear. It must become verified, blocked with evidence, or explicitly deferred/removed by Travis.

## 8. Acceptance-to-verification map

| Acceptance ID | Capability | Required observation |
|---|---|---|
| CDO-A01 | CDO-001 | Sayeeda and every active named specialist load the short contract while preserving role identity and protected boundaries. |
| CDO-A02 | CDO-002 | A generic worker receives a bounded brief and returns the required compact fields without claiming named authority. |
| CDO-A03 | CDO-003 | A fixture with overlapping writer paths fails preflight; non-overlapping ownership passes. |
| CDO-A04 | CDO-004 | Valid example passes Draft 2020-12 schema validation; unsupported `complete` and unknown fields fail closed. |
| CDO-A05 | CDO-005 | Capture produces deterministic canonical JSON and receipt ID from the same repository/input state. |
| CDO-A06 | CDO-006 | Candidate drift, omitted dirty paths, unknown acceptance IDs, and missing evidence are rejected by focused tests. |
| CDO-A07 | CDO-007 | Generic-worker named verdicts fail; attributable specialist decisions require profile/session or trace evidence; veto lifts name predecessors. |
| CDO-A08 | CDO-008 | Validation performs no writes; active receipts stay outside tracked source by default. |
| CDO-A09 | CDO-009 | Root and all seven named specialist profiles resolve the workflow skill and required SOUL markers in fresh profile-scoped checks. |
| CDO-A10 | CDO-010 | One integrated candidate is independently verified and receives an attributable Adila decision; any veto remains active until re-review. |
| CDO-A11 | CDO-001 | Current `delegate_task` regression tests show no new failure relative to the implementation starting commit; unchanged baseline debt remains explicit and does not justify a core delegation/config change. |
| CDO-A12 | CDO-010 | Git diff contains only authorized workflow, schema, script, test, skill, SOUL, and synchronized Wiki changes. |

### 8.1 Final implementation disposition and candidate-bound closure

The implementation remains one continuous workstream. No packet, phase, Kanban board, core delegation change, or tracked receipt ledger was added. Root and all seven named profiles have backed-up SOUL files and exact synchronized local copies of the shared skill. Fresh resolution, specialist decisions, veto supersession, Adila's final decision, and Git closeout are deliberately verified outside the tracked candidate and recorded in content-addressed receipts/session evidence; hard-coding their IDs here would mutate and invalidate the candidate they review.

| Acceptance ID | Current disposition | Candidate-bound evidence state |
|---|---|---|
| CDO-A01 | implemented / final-envelope verified | root/ada/makeda/amara/lakshmi/shifa/adila/zaha resolution probe must resolve one synchronized skill and the role-preserving SOUL contract |
| CDO-A02 | verified | real Hermes async generic-worker pilot completed with all six compact return fields, no mutable paths, and explicit non-Council/non-verdict authority |
| CDO-A03 | verified | overlap, duplicate-owner, and disjoint-path focused tests pass |
| CDO-A04 | verified | Draft 2020-12 schema and schema-valid receipt fixture pass; `lift` is consistent across schema/runtime/tests/docs; malformed statuses fail as controlled CLI errors |
| CDO-A05 | verified | repeated same-state capture produces identical canonical JSON/receipt ID |
| CDO-A06 | verified | HEAD/tree/dirty/index/mode/symlink/content and dirty-submodule drift, omitted evidence, canonical-link mismatch, weak UI proof, failed interaction laundering, and unstructured external claims fail focused tests |
| CDO-A07 | implemented / candidate gate enforced | historical Makeda veto is authority-pinned and attributable; exact decision parsing, registry attribution revalidation, required profile/status denominator, and same-profile/current-candidate lift lineage fail closed |
| CDO-A08 | verified | validation is read-only; `.hermes-work/` is ignored; review registry contains receipts, not a duplicate requirements ledger |
| CDO-A09 | implemented / final-envelope verified | every fresh profile process must resolve exactly one synchronized `council-development-orchestration` skill and required SOUL marker |
| CDO-A10 | implemented / candidate gate enforced | final PASS requires the complete denominator, current-candidate Ada PASS and Makeda LIFT, no active veto, every row passing, and attributable read-only Adila PASS |
| CDO-A11 | blocked with baseline evidence | the unchanged starting commit and current candidate both produce 92 passing and the same 2 failing delegation tests; no core delegation behavior/config was changed because this does not prove the edge-based CDO design insufficient |
| CDO-A12 | final-verifier enforced | exact changed/untracked paths and protected surfaces are inspected once after candidate freeze; post-freeze source changes invalidate review |

`CDO-A11` is not silently waived: the two failures are pre-existing baseline debt in composite blocked-tool subtraction and missing-model provider fallback. They are outside the authorized edge implementation and remain explicit until repaired in a separately justified core-delegation change.

### 8.2 Controlling predecessor evidence

The following historical Makeda veto remains part of the canonical predecessor denominator until an attributable same-profile lift on the current candidate names it exactly. Keeping this ID in repository authority makes deletion from ignored local receipt storage fail closed during final validation rather than silently erasing the blocker.

REQUIRED_VETO_RECEIPT: dev-evidence-c3e3997ffc961b45163d8526f37a8bf19b6b83faef2db6a0b3e8230b1d19da4b
REQUIRED_FINAL_DECISION: ada=pass
REQUIRED_FINAL_DECISION: makeda=lift
REQUIRED_EVIDENCE_POLICY: CDO-A01=artifact:profile-resolution
REQUIRED_EVIDENCE_POLICY: CDO-A02=artifact:generic-worker-pilot
REQUIRED_EVIDENCE_POLICY: CDO-A03=command:ownership-tests
REQUIRED_EVIDENCE_POLICY: CDO-A04=command:schema-tests
REQUIRED_EVIDENCE_POLICY: CDO-A05=command:capture-determinism-tests
REQUIRED_EVIDENCE_POLICY: CDO-A06=command:semantic-negative-tests
REQUIRED_EVIDENCE_POLICY: CDO-A07=command:attribution-veto-tests
REQUIRED_EVIDENCE_POLICY: CDO-A08=command:read-only-storage-tests
REQUIRED_EVIDENCE_POLICY: CDO-A09=artifact:profile-resolution
REQUIRED_EVIDENCE_POLICY: CDO-A10=attribution:adila-final
REQUIRED_EVIDENCE_POLICY: CDO-A11=command:delegation-current,command:delegation-baseline
REQUIRED_EVIDENCE_POLICY: CDO-A12=command:final-diff-check

## 9. Verification sequence

### Development loop

After each coherent change:

- validate affected Markdown/JSON/frontmatter;
- run focused unit tests for the receipt script;
- run the smallest profile-scoped skill/SOUL resolution probe;
- inspect the exact diff.

### Capability closeout

Run once after all groups are integrated:

```text
python -m pytest tests/scripts/test_development_evidence.py -q
python -m pytest tests/tools/test_delegate.py tests/tools/test_async_delegation.py -q
python scripts/development_evidence.py validate ...
python scripts/development_evidence.py verify-current ...
```

Also verify:

- all capability and acceptance IDs are unique and cross-resolve;
- Wiki page, index, and log agree with repository authority;
- each SOUL stays below its context-size limit and retains required safety sections;
- every named profile resolves the expected workflow skill without collisions;
- no gateway/provider/config/credential/cron/systemd/autostart mutation occurred;
- final Git status/diff matches the intended file denominator.

### Final review

Freeze the integrated candidate, provide Adila the repository plan, capability register, acceptance map, diff, focused test output, and receipt. Do not mark `final_candidate_pass` until the attributable decision is available.

Release/public-readiness matrices are out of scope unless Travis separately requests an actual release.

## 10. Protected boundaries and non-goals

This plan does not authorize:

- a gateway or profile-gateway restart;
- provider, model, credential, permission, cron, systemd, or autostart changes;
- raising delegation depth or concurrency;
- subagent dangerous-command auto-approval;
- public release, publishing, PR, merge, or deployment; the existing feature-branch commit/push is separately authorized only for this closeout;
- automatic execution of commands stored in receipts;
- a central Council database or new core Hermes model tool;
- a mandatory Kanban board;
- per-edit/per-agent proof files;
- generic subagents impersonating Council profiles;
- Dreamer execution or approval authority;
- replacement of any product's capability register or acceptance map.

## 11. Rollout and stop conditions

Implement as one continuous workstream through Groups A-E. Stop only when:

- a protected boundary requires Travis's approval;
- active profile skill resolution differs materially from the verified model;
- the repository branch contains conflicting concurrent work;
- candidate identity cannot be reproduced;
- a named specialist or Adila issues a substantive veto;
- a required real-product pilot is unavailable.

If blocked, update CDO rows with evidence. Do not create a successor packet or declare the workflow complete from schema validity alone.

---
name: kanban-orchestrator
description: "Lean Kanban orchestration playbook for Travis: board-governed product delivery, profile-safe routing, anti-theatrics closeout, and durable end-to-end execution."
version: 3.0.0
metadata:
  hermes:
    tags: [kanban, multi-agent, orchestration, routing, product-delivery]
    related_skills: [kanban-worker, hermes-agent, seven-profiles]
  key_references:
    - references/travis-kanban-product-flow-contract.md
    - references/three-project-production-autonomy-scope-drift-2026-05-25.md
    - references/kanban-closeout-and-approval-gates.md
    - references/kanban-operational-preflight-and-health.md
    - references/legacy-full-kanban-orchestrator-playbook-2026-05-19.md
    - references/three-project-no-omissions-full-feature-completion-boundary-2026-05-19.md
    - references/three-project-step15-production-live-configuration-boundary-2026-05-19.md
    - references/three-project-configuration-phase-controller-broker-lessons-2026-05-22.md
    - references/three-project-production-observation-cron-verification-2026-05-24.md
    - references/three-project-lean-real-event-gates-2026-05-25.md
    - references/three-project-real-production-use-after-cron-proof-2026-05-25.md
    - references/three-project-real-world-topic-run-boundary-2026-05-25.md
    - references/three-project-real-autonomy-expansion-handoff-2026-05-25.md
    - references/three-project-topic-to-ra-snapshot-intake-2026-05-25.md
    - references/three-project-research-product-packet-queue-2026-05-25.md
    - references/three-project-phase-h-feedback-learning-loop-2026-05-25.md
    - references/three-project-phase-i-source-intake-hardening-2026-05-25.md
    - references/three-project-phase-j-operator-decision-inbox-2026-05-25.md
    - references/three-project-phase-k-autobuild-readiness-topic-selection-2026-05-25.md
    - references/three-project-phase-k-policy-controlled-autobuild-execution-2026-05-25.md
    - references/three-project-feature-completion-boundary-after-phase-k-2026-05-25.md
    - references/three-project-full-autonomy-finish-line-2026-05-25.md
    - references/three-project-external-source-ref-final-test-2026-05-25.md
    - references/three-project-external-source-run-approval-continuation-2026-05-25.md
    - references/three-project-buildroom-article-alignment-2026-05-25.md
    - references/buildroom-source-backed-proposal-consumption-route-2026-06-04.md
    - references/three-project-autobuild-approval-surface-2026-05-25.md
    - references/three-project-autobuild-approval-race-and-consumption-2026-05-25.md
    - references/three-project-operator-decision-broker-topic-delivery-2026-05-25.md
    - references/product-ui-rescue-android-cli-lessons.md
    - references/eternal-speak-premium-ui-rescue-orchestration-2026-05-24.md
    - references/research-agent-protected-activation-lessons.md
    - references/live-ops-closeout-regression-lessons.md
---

# Kanban Orchestrator — Lean Core Playbook

For UI/client/product-surface boards or cards, also load `product-surface-completeness-gate`; board/card completion cannot substitute for tester-visible product-surface proof.

Use this skill when Travis asks to use Kanban, the board, project cards, durable multi-agent execution, sprint continuation, project closeout, or board health.

Kanban is the durable orchestration layer. It is not a vibes board, not a chat transcript, not a substitute for canonical docs, and not permission to generate engineering theater.

Important tool-fit correction: Kanban should not be asked to be source of truth, proof ledger, review semantics, operator dashboard, and dispatcher all at once. When Travis signals that Kanban feels noisy/sucky or boardroom functionality is unstable, treat that as a tool-fit/process signal, not merely user skill issue. Prefer a hybrid: repo docs/proofs as authority, run ledger for execution records, Kanban only for real product lanes/specialist dispatch/Adila gates, and boardroom as read-only safe-summary cockpit later.

## 0. Travis-specific invariants

- Main Sayeeda is `default` / root `/home/tcf/.hermes`.
- Do not assign new work to `sayeeda`; the named `sayeeda` profile was stale residue.
- Use real specialist profiles only: `ada`, `makeda`, `amara`, `lakshmi`, `shifa`, `adila`, plus `default` for root Sayeeda orchestration.
- Do not represent generic delegation as Ada/Adila/Makeda/etc. consultation. Named Seven consultation requires real profile/gateway evidence.
- Board-governed work is not complete until the named board has the required card/run record closed and verified.
- Chat approval plus local artifacts is not completion.
- Review card `status=done` is not approval; inspect the review summary/metadata decision.

## 1. Mandatory preflight before serious Kanban work

Run this before starting a next project, creating a sprint, continuing an idle board, or declaring Kanban healthy.

```bash
hermes config path
hermes profile list
test ! -d ~/.hermes/profiles/sayeeda && echo 'no stray named sayeeda profile'
hermes kanban boards list
```

For each active board that may matter:

```bash
hermes kanban --board <slug> stats
hermes kanban --board <slug> diagnostics
hermes kanban --board <slug> assignees
hermes kanban --board <slug> dispatch --dry-run --json
```

Fail closed if:

- any open card is assigned to `sayeeda`;
- any card is blocked/running/ready unexpectedly;
- diagnostics are active;
- dry-run dispatch shows work that would spawn incorrectly;
- a profile needed for the sprint is absent/broken;
- the current board is not the project Travis meant.

Historical `done` or `archived` rows assigned to `sayeeda` may remain as audit history. Do not use that as a reason to recreate or rely on the named profile.

## 2. Scope source: docs first, board second

Before creating cards, inspect the canonical project source of truth:

- repo docs / Wiki / roadmap / acceptance criteria;
- current board state;
- latest reviewer decisions;
- live artifacts / repo / CI / cron / dashboard state when relevant.

Do not card from memory, stale chat summaries, board labels alone, or the most recent project in context.

If the project is ambiguous, inspect obvious context and session history. If still ambiguous, ask Travis for the project/card/path instead of guessing.

If Travis corrects the project, stop immediately. Do not pivot to a second guess. Summarize any actions already taken and ask for the exact scope unless it is explicitly present.

## 3. What deserves a top-level card

Create top-level cards for product/project-meaningful work:

- user-visible feature;
- product capability;
- real bug/fix;
- milestone slice;
- durable blocker;
- true parallel workstream;
- material review, promotion, release, safety, or operator-approval gate.

Do not create top-level cards for ordinary internal motion:

- every agent opinion;
- every dry-run;
- every local validator;
- every no-network/no-write preflight;
- every tiny boundary check;
- closeout bookkeeping;
- CI polling;
- status shell;
- read-only preview unless the preview is the actual product slice.

Nest internal work inside product cards as checklist items, comments, artifacts, evidence links, run summaries, and metadata.

## 4. Product-app rule: no engineering theatrics

For app/product builds, a sprint must advance visible/tester-usable product reality unless explicitly labeled as infra-only and justified as blocking a product slice.

Before creating or closing product-app cards, answer:

- What will the user/tester see or touch after this sprint?
- Which canonical docs requirement does it satisfy?
- Is this a product outcome or internal engineering motion?
- Are UI/UX, copy, navigation, empty/error/loading states, and accessibility covered where relevant?
- Would Travis reasonably feel there is something real to work with?

If the answer is no, reframe around product slices first. Attach backend/infra only as supporting work.

## 5. Standard routing for Travis's Seven

- `default`: root Sayeeda orchestration, board creation, closeout, operator-facing synthesis.
- `ada`: implementation, architecture, systems/code changes.
- `makeda`: research, evidence, source verification.
- `amara`: messaging, narrative, UX copy, public-facing comms.
- `lakshmi`: finance, risk, cost, trading/economic analysis.
- `shifa`: health/wellness/domain-sensitive research.
- `adila`: quality gate, critique, veto/revise/approve decisions.

Expertise outranks convenience. Do not route everything to `default` just because it is available.

## 6. Card creation pattern

Use a dedicated board for complex workstreams. Pass `--board <slug>` on every command unless intentionally using the current board.

```bash
hermes kanban boards create <slug> \
  --name "Human Name" \
  --description "Project/workstream description" \
  --switch
```

Create product-slice cards with explicit scope, artifacts, acceptance criteria, forbidden actions, and verification requirements.

```bash
hermes kanban --board <slug> create "<product/project outcome>" \
  --assignee <profile> \
  --workspace scratch \
  --priority 100 \
  --max-runtime 3h \
  --created-by default \
  --idempotency-key <stable-key> \
  --body "<full context, canonical docs links, deliverables, acceptance criteria, verification, boundaries>" \
  --json
```

For repo-changing implementation, prefer the gated chain:

1. planning/evidence card(s);
2. Adila planning gate;
3. narrow Ada implementation card parented to approved planning gate;
4. Adila implementation review;
5. operator closeout/promotion only after approval.

If Adila returns `REVISE`, create a revision card and then a fresh Adila revision-review gate. Do not treat a completed revision as approval by itself.

## 7. Dependency discipline

Use parent links for gates. Children should not promote until parents are `done`.

Important: Kanban dependency promotion sees parent `status`, not review decision semantics. Therefore:

- a `done` Adila card with `REVISE` must not unlock promotion;
- operator closeout cards must be parented only after explicit approving decision or must verify decision metadata before acting;
- if a stale closeout already ran after a `REVISE`, treat it as invalid/no-closeout and create the missing review gate.

## 8. Dispatch and monitoring

For short/manual work:

```bash
hermes kanban --board <slug> dispatch --max <n>
hermes kanban --board <slug> stats
```

Production-motion rule: after live cron authority is verified healthy, do not keep reframing the next move as another passive cron wait if Travis explicitly says to move forward. Treat that as approval to execute the next scoped live production test or real-event continuation through the already-approved guarded path, then verify receipt/boundary evidence. Avoid engineering theatrics: one action, one receipt, one concise closeout unless a violation appears.

Post-cron production-use rule: once controller/broker cron health and broker idempotency have already been proven, do not choose more cron/idempotency/smoke observation as the next production test unless Travis explicitly requests it or a new cron-layer regression appears. Move to real pipeline use: continue the next unpassed real-event stage, or if the current run is complete through feedback/final delivery, say the pipeline is ready and ask for/consume the next real Research Agent/productized snapshot or real-world source event. Never invent a synthetic event just to make the system move. See `references/three-project-real-production-use-after-cron-proof-2026-05-25.md`.

Real-world topic boundary rule: after the autonomous stage-runner bridge is proven, distinguish clearly between "can process fresh eligible Research Agent productized snapshots" and "can autonomously research arbitrary topics into snapshots." The former is live; the latter is a missing product capability. When Travis asks for useful real-world runs, recommend the concrete next build as topic-to-Research-Agent-productized-snapshot intake, then run the stage-runner only after an eligible source-backed snapshot or explicit equivalent exists. Stop at Main approval unless Travis separately approves Auto-build. See `references/three-project-real-world-topic-run-boundary-2026-05-25.md`.

Real-autonomy handoff rule: when Travis approves moving from bridge proof into real autonomy and asks for build information/handoff, produce a durable reference document plus a concise fresh-session prompt. The document should capture production authority, completed run paths/hashes, reliable capabilities, missing autonomy features, build order, hard boundaries, and the exact next approval scope. The handoff should reference the durable document and avoid persona reminders or redundant identity framing. If verification finds state-file parity anomalies, document them for deliberate next-session resolution rather than casually mutating runtime state. See `references/three-project-real-autonomy-expansion-handoff-2026-05-25.md`.

Topic-to-RA snapshot intake rule: after bridge proof, the concrete next autonomy capability is a bounded operator-topic intake path, not another cron proof. Validate a source-ref-only topic packet, preserve Research Agent as canonical evidence owner, emit an eligible RA productized snapshot/bridge input, reject raw/private/full content without echoing payloads, verify production authority remains live, and stop at Main approval. Do not mutate RA vaults, gateways, provider/auth/env, credentials, cron schedules, or direct-send Telegram, and do not run Auto-build without fresh explicit approval. See `references/three-project-topic-to-ra-snapshot-intake-2026-05-25.md`.

Research product packet queue rule: after Phase A/B/C are live, the next autonomy kernel is a local Research Agent product packet queue, not another Auto-think or cron proof. Generate `three_project_topic_to_ra_snapshot_packet_v1` packets only from approved source-ref-only RA/local artifacts; mark stale/contradiction-active/processed items as not intake-ready; reject raw/private/source content without echo; integrate counts, blockers, processed digests, and recommended next packet into the operator status product; verify authority file hashes remain unchanged. See `references/three-project-research-product-packet-queue-2026-05-25.md`.

Research product cadence rule: after Phase D/E are live, build cadence as a production-safe local state machine over approved queue, delivery-loop, and operator-status state — not as cron mutation. Separate `cadence_due` from generation readiness: a due cadence can correctly produce `CADENCE_BLOCKED` when all packets are already processed and there is no actionable delivery blocker. Generated local product text is status context, never evidence; Research Agent remains canonical evidence owner; reject/raw-private-source content; preserve broker/controller boundary; integrate cadence state into operator status; verify focused tests and production authority hashes unchanged. See `references/three-project-phase-f-cadence-2026-05-25.md`.

Feedback learning loop rule: after Phase F/G are live, Phase H should be an advisory-only production feedback-learning layer over existing local outcomes — not a new delivery path, queue mutator, candidate promoter, cron change, Auto-build run, or Research Agent vault writer. Normalize approved local outcomes, operator decisions, Adila decisions, broker preview outcomes, and feedback receipts into source-ref/artifact-ref-only feedback events; reject raw/private/source content without echo; produce local priority/blocker recommendations; integrate the state into operator status; and verify authority hashes unchanged. Resolve relative `state_root` before artifact-ref validation to avoid false `artifact_missing` failures. See `references/three-project-phase-h-feedback-learning-loop-2026-05-25.md`.

Source intake hardening rule: after Phase H is live, Phase I should harden all source-ref intake surfaces read-only. Validate topic packets, research-product packets, eligible-source candidates, RA productized snapshots, and promotion records with a shared source-ref-only policy; reject raw/private/source content keys without echoing payloads; keep Research Agent as canonical evidence owner; do not promote candidates or mutate RA vaults; surface duplicates and intake hygiene as advisory operator recommendations; integrate source-intake-hardening state into operator status; and verify authority hashes unchanged. Missing ref/id lists should become structured validation findings, not `KeyError` crashes. See `references/three-project-phase-i-source-intake-hardening-2026-05-25.md`.

Operator decision inbox rule: after Phase I is live, Phase J should build a gated decision surface, not execute decisions. Derive decision items from pending Main approvals, broker preview/delivery state, source-intake attention, cadence blockers, and Adila blockers. Each item should be source-ref/artifact-ref-only with stable gate id, allowed decisions, blocked actions until approval, artifact sha256, `gated_surface_only=true`, and receipt-only decision capture. Integrate `operator_decision_inbox` into the operator status product. Operator-visible blockers should also be queued for the broker via safe `delivery-ready` `travis_decision_blocker` artifacts routed by delivery policy; local markdown/JSON only is insufficient for Travis-facing autonomy. Keep Auto-build framed as pipeline-native but approval-policy-controlled until Phase K; do not run Auto-build during Phase J. Verify compile, focused/full controller tests, redaction scan, and unchanged authority hashes. See `references/three-project-phase-j-operator-decision-inbox-2026-05-25.md` and `references/three-project-operator-decision-broker-topic-delivery-2026-05-25.md`.

Higher-autonomy envelope rule: after Phase J is live, Phase K should define a local policy envelope for Auto-build and broker-send eligibility, not execute either action. Normalize local status/queue/inbox/approval receipt refs into a source-ref/artifact-ref-only `higher-autonomy-envelope.json`; Auto-build is pipeline-native but eligible only when production authority is live, a pending Main approval run exists, fresh operator approval receipt authorizes `APPROVE_AUTO_BUILD`, the operator decision surface is ready, Adila has no active blocker, and source intake is not in attention. Broker send is eligible only when broker preview/delivery state is ready plus a fresh `APPROVE_BROKER_SEND` approval receipt exists. Integrate `higher_autonomy_envelope` into operator status and operator decision inbox, reject raw/private/source content without echo, and verify compile, focused/full controller tests, redaction/source-content scan, and authority hashes unchanged. Do not run Auto-build, live-send through broker, mutate cron, restart gateways, or touch provider/auth/env/credentials while defining the envelope.

Phase K next-topic selection rule: if Phase K is implemented but cadence remains blocked and the eligible-source registry is empty, do not invent a random outside topic just to create motion. Recommend a source-ref-only topic that directly unlocks the live policy blockers, such as `topic-phase-k-autobuild-readiness-unlock`, using refs to the higher-autonomy envelope, latest operator status, source-intake hardening, operator decision inbox, and cadence state. Keep the answer short and action-oriented: topic, why, evidence, source refs, expected pipeline product, and explicit approval stop before Auto-build/broker-send/cron/gateway/auth/env changes. See `references/three-project-phase-k-autobuild-readiness-topic-selection-2026-05-25.md`.

Phase K policy-controlled Auto-build execution rule: when Travis approves running the Phase K readiness topic, execute the real production chain rather than dragging into more passive checks: source-ref-only topic packet -> local RA-owned productized snapshot -> autonomous bridge -> Main approval receipt -> fresh operator `APPROVE_AUTO_BUILD` policy receipt -> rebuild operator status/inbox/envelope -> run bounded Step 7 Auto-build only after the envelope reports eligible. The envelope's Auto-build execution candidate is a run with `main_approval=PASS` and `auto_build=PENDING`; a `main_approval=PENDING` run is only an approval candidate. If source-intake attention is advisory and Travis approves proceeding, capture an `ACKNOWLEDGE` receipt rather than deleting the finding. After Auto-build PASS, the envelope should gate again because no Auto-build-pending run remains. See `references/three-project-phase-k-policy-controlled-autobuild-execution-2026-05-25.md`.

Post-Auto-build continuation rule: when a production-live Phase K run has `auto_build=PASS` and Travis says to run the next real move, continue the same run to Ada verification; do not loop back into topic selection, cron/idempotency observation, or another Auto-build eligibility cycle. Verify the Auto-build receipt, write `08-ada-verification/implementation-receipt.json` and normalized receipt, refresh the manifest to `ada_verification=PASS`, then report Adila QA as the next stage. Keep the action bounded: receipt validation, compile/focused tests, artifact/hash review, and protected-marker scans are allowed; broker live-send, cron mutation, gateway restart, provider/auth/env/credential mutation, and Research Agent vault mutation remain out of scope unless separately approved. See `references/three-project-post-autobuild-ada-continuation-2026-05-25.md`.

Auto-build approval consumption race rule: after Travis replies with the exact Auto-build approval phrase, immediately re-read the current run manifest before writing local approval or Step 7 artifacts. If the manifest hash differs from the approval prompt hash, inspect stage truth before treating it as an error: another production path may already have consumed the approval and refreshed the manifest. If `auto_build=PASS` or the run has already advanced through Ada/Adila/operator/feedback, do not duplicate receipts or rerun Step 7; validate the existing receipts, refresh operator status, report the final manifest hash/current stage truth, and preserve the pre-approval source hash as historical source_ref only. See `references/three-project-autobuild-approval-race-and-consumption-2026-05-25.md`.

Feature-completion boundary after Phase K: when Travis asks whether the buildroom is feature complete after a successful Phase K Auto-build/readiness run, give a split verdict instead of overclaiming. A single source-ref-backed run passing all stages through feedback means Phase K is complete; it does not mean whole-system real autonomy is complete while source intake/decision inbox attention remains, eligible-source registry is empty, cadence is blocked, or broker-send is ineligible. Post-consumption `auto_build_eligible=false` is expected when no `main_approval=PASS` / `auto_build=PENDING` run remains. The next feature-completion target is self-feeding real source-ref candidates/products or the separately approved broker-send lane, not more cron/idempotency observation or synthetic topic theater. See `references/three-project-feature-completion-boundary-after-phase-k-2026-05-25.md`.

Full-autonomy finish-line rule: if a later handoff says prior "final phase" plans left unplanned work, stop phase-chaining and implement the complete product-level autonomy remainder in one bounded plan: source-ref event normalizer, candidate registry/queue/cadence consumption, source-intake lineage dedupe, decision receipt closure, reusable higher-autonomy eligibility, broker preview/eligibility, and final coherent status. Treat legacy malformed source-ref artifacts as blocked registry items unless raw/private content is present; raw/private content still fails closed without echo. If all valid local source-ref candidates are already processed, report that exact external-input boundary rather than inventing a synthetic event. If Travis then explicitly demands the external run, create/consume one real external source-ref-only input, stop at policy gates, surface approval blockers through the broker path, and continue Auto-build only after a gate-specific approval receipt. After Auto-build PASS, continue Ada/Adila/operator/feedback when in scope, then report broker-send as a separate policy boundary if only a preview is ready. See `references/three-project-full-autonomy-finish-line-2026-05-25.md` and `references/three-project-external-source-run-approval-continuation-2026-05-25.md`.

External source-ref final-test rule: when the system is blocked only by missing fresh external input and Travis explicitly says to run the external/last test now, treat that as approval for one bounded production-live external source-ref intake and autonomous-stage-runner bridge to the next policy boundary. Use a real public source-ref if available; verify URL/status/hash, store metadata only, do not store/echo raw source content, write a source-ref-only topic packet, run `topic-to-ra-snapshot-intake`, run `autonomous-stage-runner-bridge`, close `cadence-blocked-next-input` with a `PROVIDE_SOURCE_REF_INPUT` receipt when Travis has authorized the fresh input, then rebuild registry/queue/source-intake/cadence/status/envelope/inbox. Stop at the new Main/Auto-build approval gate unless Travis gives the exact approval phrase; ensure the blocker is surfaced as `travis_decision_blocker` through the broker path. See `references/three-project-external-source-ref-final-test-2026-05-25.md`.

Auto-build approval surface rule: when future three-project runs need Auto-build approval, do not make Travis infer approval need from vague readiness language or local-only artifact paths. Surface: run id, gate id, topic/source, manifest path/hash, current stage truth, allowed decisions, and exact phrase `Approve Auto-build for <gate_id>`. If one pending gate exists in the same conversation, plain “I approve Auto-build” is enough, but still write a gate-specific approval receipt before execution. Approval/decision blockers must also enter the same Telegram-topic broker path as other production items by writing a broker-consumable `delivery-ready` artifact with `event_type=travis_decision_blocker` and policy-default routing; the broker, not the controller or assistant, owns actual send and receipts. After approval, rebuild status/inbox/envelope, confirm eligibility, run bounded Auto-build, and continue Ada/Adila/trust/retention/operator/feedback verification when in scope. See `references/three-project-autobuild-approval-surface-2026-05-25.md` and `references/three-project-operator-decision-broker-topic-delivery-2026-05-25.md`.

Buildroom article alignment audit rule: when Travis provides an external Hermes Buildroom / Auto-think / Auto-build article and asks whether the three-project pipeline matches it, do not answer from memory or static confidence. Fetch/preserve the article as source evidence, consult Dreamer through the real profile/board if requested, map the article's contract chain to live controller stages and artifacts, and, when valid local source refs exist, run one source-ref-only autonomous event to the correct approval boundary. Stop at Main approval unless policy/Travis approval authorizes Auto-build; report that as a healthy guardrail, not a missing phase. See `references/three-project-buildroom-article-alignment-2026-05-25.md`.

Buildroom source-backed proposal route rule: after source-depth/article ingestion is implemented, do not call the gap closed merely because a deep-source snapshot processed through the live loop. Inspect whether downstream Auto-think/Main/Auto-build preserved proposal identity. If the operator summary collapses the work into generic `repo_doc_update`, plan or implement a first-class `source_backed_upgrade_proposal` route: proposal discovery/schema validation, Auto-think proposal contract fields, Main/product-plan preservation, Step 7 proposal-specific executor, and Ada/Adila/broker summaries that expose proposal ID, verification result, Adila verdict, and changed paths/spec-only blocker. Avoid another passive 12-hour cron watch unless a fresh cron-layer regression appears. See `references/buildroom-source-backed-proposal-consumption-route-2026-06-04.md`.

Production-live language rule: once `production_live: true` and `maintenance_mode: false`, do not keep presenting the next step as "local-only" or "file-only" if it is part of the live production chain. Travis reads that as drag/regression. Use production/live phrasing while preserving exact boundary truth (for example, "approved bounded validation execution" or "guarded broker delivery" rather than flattening the facts).

Lean real-event gate rule: if Travis says not to get caught in a bunch of tests, use targeted gate verification rather than full-suite drag: inspect prerequisite artifacts, invoke the real named profile for named gates, validate the stage receipt, run controller smoke, and check board/cron boundaries. Escalate to focused tests only when a real regression appears. See `references/three-project-lean-real-event-gates-2026-05-25.md`.

Real-event production boundary rule: when advancing real events, treat controller/local-proof helpers that call old rebaseline paths as suspect against a production-live state root. Before using them, preserve live authority files or verify the code already does so; after use, immediately verify `controller-state.json`, `scheduler-authority.json`, `delivery-policy.json`, and a production controller receipt. If a protected-boundary regression is caught, broker-notify it as a real `protected_boundary_violation`, harden the runner with a regression test, and create only a non-dispatchable board record. See `references/three-project-real-event-production-boundary-lessons-2026-05-24.md`.

For rolling project work, use a quiet monitor/dispatcher only when useful. It should notify only for:

- sprint/project complete;
- Adila `REVISE` / `VETO` / blocker;
- worker crash/timed-out/provider failure;
- dirty repo / CI failure;
- operator action required;
- autostart failure.

Avoid noisy visual/status monitors. If Travis says cron monitors are taxing the system or producing noise, pause/remove the targeted monitor and switch to manual low-concurrency dispatch unless he reauthorizes it.

Do not recursively create/update cron jobs from inside cron/no-agent monitors.

## 9. Blocker handling

When Travis reports a block, immediately inspect live facts:

```bash
hermes kanban --board <slug> show <task-id> --json
hermes kanban --board <slug> runs <task-id>
hermes kanban --board <slug> log <task-id>
hermes kanban --board <slug> diagnostics
```

Separate root cause:

- scope/acceptance issue;
- test/verification failure;
- provider/auth/model crash;
- workspace/worktree path issue;
- stale lock/heartbeat issue;
- real product blocker.

Do not blindly unblock. Do not merely summarize. Recommend the next safe gated action.

## 10. Completion and closeout standard

Never claim project completion from a single local artifact or empty active board.

Completion requires, as applicable:

- all relevant board cards closed on the named board;
- reviewer/gate decisions inspected and approving;
- linked revision/remediation lineage resolved;
- artifacts exist at canonical paths;
- repo main/root contains the approved changes, not just a worker workspace;
- tests/validation run in the canonical target location;
- CI green for the pushed head when relevant;
- cron/gateway/provider/dashboard/live state checked when relevant;
- no active blockers/diagnostics/stale running work;
- docs/backlog compared so board-complete is not confused with product-vision-complete;
- for every product/app card, a visible/tester-usable outcome, canonical capability row, implementation path, verification output, and screenshot/DOM/browser/device proof where UI-facing; otherwise close only as infra-only/PARTIAL, not product complete.

Report separately:

- board completion;
- product/docs completion;
- live/production readiness;
- remaining approval-gated or future-phase work.

## 11. Reporting template

Use this shape for Travis:

- Current board: `<slug>`
- Active state: `triage/todo/ready/running/blocked/done/archived`
- Product progress: what real capability moved
- Internal/process work: what was only validation/review/evidence
- Gate status: Adila/reviewer decision, not just status
- Verification: exact commands/artifacts checked
- Blockers: exact card/runs/log cause
- Next move: concrete safe action
- Confidence: high/medium/low and why

When Travis is angry or asks for a straight answer, answer the yes/no/current blocker first. Then give evidence. If he asks whether an item is complete or what is next, do not lead with a long roadmap. Use a short completion verdict, the one concrete next action, and only then the caveats that materially affect execution.

If Travis complains that cron/status output is “not readable,” “weird output data,” or asks “what is the pipeline doing?”, inspect the live cron/status artifacts and translate machine statuses into a split verdict. Separate: board completion, core pipeline capability, current runtime state, operator-facing reporting quality, and remaining product-level gaps. Do not call the system finished merely because board cards are done or crons are `ok`; unreadable operator output and lack of fresh self-feeding source candidates are legitimate unfinished features.

## 12. Common pitfalls to avoid

- Wrong board because current board was stale: pass `--board` explicitly.
- Wrong project from memory: inspect docs/current board or ask.
- Dead profile routing: never create new `sayeeda` assignee cards.
- Local-only completion: worker workspace success is not main/root success.
- Production-live framing regression: after `production_live=true`, do not keep suggesting “local-only” next steps to Travis. Say what the live production action is, then state the actual boundaries.
- Auto-build framing regression: do not lump Auto-build with gateway/env/credential/RA-vault/cron mutations as a permanent forbidden action. Auto-build is a pipeline-native capability; frame it as approval-policy-controlled. Phase K/higher-autonomy policy defines when it can run: for execution, look for `main_approval=PASS` and `auto_build=PENDING` plus a fresh `APPROVE_AUTO_BUILD` receipt. Travis has approved Auto-build testing going forward; when a concrete buildable gate exists, materialize/verify the matching gate_id + canonical source_ref receipt and execute instead of asking again. Do not confuse `main_approval=PENDING` approval candidates with Auto-build-ready runs, and do not label `NO_READY_CANDIDATE` runs as pending Auto-build approval: a buildable candidate requires an actual `idea-contract.json`/Main-review path, not only manifest stage labels. Critical infra mutations remain out of scope.
- Cron-proof drag: after controller/broker health and idempotency are established, do not propose more cron/smoke/passive observation as the next production move unless Travis asks or a fresh cron regression exists. Continue real-event stages or request the next real production input.
- Raw cron-output theater: if Travis says cron output is unreadable, inspect live cron/state artifacts and convert the operator-facing wrapper/reporting layer to concise verdicts. Keep raw JSON in artifacts, but Telegram-facing no-agent crons should be silent on benign idle and readable on milestones/blockers.
- Source-universe overclaim: distinguish `producer implemented` from `active source breadth sufficient`. A minimal watchlist that reaches `DUPLICATE_SOURCE` is healthy but not product-complete; expand/verify source refs before claiming self-feeding autonomy.
- Kanban-as-everything failure: if a project is evidence-gated, review-gated, boardroom-sensitive, or high-context sequential, do not force the whole operating model into Kanban. Use repo-first command briefs/run ledgers as authority and create Kanban cards only for product-meaningful dispatch/review gates. Avoid micro-card sludge and tracking-only cards on active dispatch boards.
- Boardroom-sensitive work: when an existing boardroom/operator surface is unstable or under repair, do not touch its routes/state/storage while planning adjacent dashboards. Document a safe-summary-only bridge lane separately before any runtime integration.
- Review `done` mistaken for approval: inspect decision metadata.
- Product labels hiding narrowed preview scope: report label drift plainly.
- Over-carding: use nested evidence inside product cards.
- Under-carding: durable gates and true parallel workstreams still need cards.
- Forced skill crashes: verify skill names before `--skill`; otherwise put skill/context requirements in the body.
- Worktree path drift: verify workspace path before meaningful edits.
- Manual verification/live-test record state drift: if root/default Sayeeda has already performed the work and only needs a durable board record, avoid creating a normal `ready` card on a board with an active gateway dispatcher; it can auto-spawn a worker before you complete it. Prefer a non-dispatchable record path: create with `--triage`, then immediately move/complete only if the CLI supports direct manual completion without specifier promotion; otherwise create ready only when the dispatcher is paused/absent, or complete it immediately and verify no worker process spawned. If a worker spawned accidentally, kill the orphan if the record is already done and verify no side effects. See `references/manual-kanban-verification-records.md`.
- Superseded triage records: if triage contains non-dispatchable historical production-run records now superseded by a final manifest/broker receipt, do not promote them. Add a concise assessment comment and archive them; the CLI may refuse direct `complete` from `triage`. Verify triage/ready/running/diagnostics are empty afterward. See `references/three-project-lean-real-event-gates-2026-05-25.md`.
- Approval-gated operator-run cards can auto-spawn immediately if created as `ready` on a board with an active dispatcher/gateway. If the action must not be executed by a worker until Travis gives approval, create it with `--triage` or otherwise keep it non-ready until approval is captured; do not create a ready `default` card merely as a tracking record for a live-send/cron/gateway/auth gate.
- Broker-send approval receipt is not the same as live-send completion. After `APPROVE_BROKER_SEND`, verify all three separately before reporting success: approval receipt exists and source hash matches; `higher-autonomy-envelope.broker_send.eligible=true`; and a fresh broker `delivery-sent/*` receipt exists for the actual final payload, not merely the prior decision-blocker prompt. If `live_send_performed=false` or no final payload is queued, report the executor/payload seam plainly instead of saying the send completed.
- Silent monitor false health: parse `show --json` carefully; actual card may be under `task`.

## 13. Reference strategy

This SKILL.md is intentionally lean. Historical project-specific lessons were moved to references. Load targeted references only when their project/pattern matches the current task.

- `references/repo-first-orchestration-for-evidence-work.md` — hybrid orchestration pattern for evidence-gated / boardroom-sensitive work: repo docs as authority, run ledger as execution record, Kanban only for product dispatch and review gates, boardroom safe-summary-only later, plus external repo element register pattern.

- `references/legacy-full-kanban-orchestrator-playbook-2026-05-19.md` — pre-consolidation full playbook with all historical lessons.
- `references/three-project-step15-production-live-configuration-boundary-2026-05-19.md` — verify/report the approved single-controller + broker production boundary after Step 15.
- `references/three-project-cron-island-cleanup-boundary-2026-05-22.md` — remove retired split-brain stage cron islands under Kanban governance while preserving the active controller/broker authority and verifying profile-local duplicates.
- `references/three-project-production-observation-cron-verification-2026-05-24.md` — verify healthy controller/broker production observation runs: cron list, no-agent silent output files, controller-state/latest receipt, broker sent/blocked receipts, profile-local cron stores, and next non-mutating live test boundary.
- `references/three-project-real-event-production-boundary-lessons-2026-05-24.md` — move from healthy cron validation into real events while preserving production authority, broker-notifying real protected-boundary regressions, routing named-profile repairs through real profiles, and avoiding dispatchable board records for already-handled incidents.
- `references/three-project-lean-real-event-gates-2026-05-25.md` — keep production-live real-event gates moving without full-suite drag; use real named profiles for Ada/Adila gates, avoid "local-only" framing after production_live=true, execute final completion through the guarded broker, and archive superseded triage records.
- `references/three-project-real-production-use-after-cron-proof-2026-05-25.md` — after controller/broker health and broker idempotency are already proven, stop treating more cron/smoke/idempotency checks as progress; continue real-event stages or ask for the next real production input, with no synthetic event theater.
- `references/three-project-real-world-topic-run-boundary-2026-05-25.md` — after the autonomous bridge proof, answer real-world topic-run questions with the correct boundary: eligible RA productized snapshots can run; arbitrary topic-to-snapshot intake is still the missing product capability; Auto-build still requires fresh explicit approval.
- `references/three-project-real-autonomy-expansion-handoff-2026-05-25.md` — when moving from bridge proof to real autonomy, create a durable build reference plus concise handoff prompt; capture topic-to-RA-snapshot intake as the next autonomy kernel, exact boundaries, approval scope, and any authority/state-file parity anomalies without casually mutating runtime state.
- `references/three-project-topic-to-ra-snapshot-intake-2026-05-25.md` — implement the bounded Phase A intake path: source-ref-only operator topic packet -> RA-owned productized snapshot -> bridge input, with closed-fail validation, no raw/private content echo, production authority verification, no forbidden side effects, and stop at Main approval.
- `references/review-required-blocker-to-review-gate-pattern.md` — handle procedural `review-required` blockers: inspect evidence, complete implementation as `IMPLEMENTED_FOR_REVIEW`, dispatch the reviewer gate, and avoid BrokenPipe noise in JSON monitor parsing.
- `references/ui-rescue-promotion-and-next-slice-lessons-2026-05-25.md` — after an Adila-approved product UI rescue, give Travis a direct completion answer, avoid endless-test loops, promote/receipt the approved package, and only then launch the next product slice; also parent review gates at creation to avoid premature dispatcher spawns.
- `references/eternal-speak-premium-ui-progression-orchestration-2026-05-25.md` — product UI rescue sequence for Eternal Speak: competitor/curriculum-driven plan, route-specific premium surfaces, voice-first lesson loop, Academy/Missions stateful progression, review-required handoff handling, and visual-proof limitation reporting.
- `references/short-handoff-and-approved-ui-promotion-closeout-2026-05-25.md` — short handoff plus resume/promotion pattern for Adila-approved UI slices: compact prompt, detailed operations doc, bounded checks, receipt, commit, APK hash, and visual-proof limitation reporting.
- `references/three-project-phase-h-feedback-learning-loop-2026-05-25.md` — implement Phase H as advisory-only source-ref/artifact-ref feedback learning over local outcomes, operator/Adila decisions, broker previews, and feedback receipts, with operator-status integration and unchanged authority hashes.
- `references/three-project-phase-i-source-intake-hardening-2026-05-25.md` — implement Phase I read-only source-intake hardening across topic packets, research-product packets, eligible candidates, RA snapshots, and promotion records; reject raw/private/source content and surface hygiene/duplicate recommendations.
- `references/three-project-phase-j-operator-decision-inbox-2026-05-25.md` — implement Phase J as a gated operator decision inbox over Main approvals, broker previews, source-intake attention, cadence blockers, and Adila blockers; record decisions only, keep Auto-build pipeline-native but approval-policy-controlled, and verify authority hashes unchanged.
- `references/three-project-phase-k-autobuild-readiness-topic-selection-2026-05-25.md` — after Phase K is live but Auto-build/cadence remain blocked by missing approval/source-intake readiness, choose a source-ref-only readiness-unlock topic rather than a random external topic; preserve approval gates and do not execute Auto-build/broker-send.
- `references/three-project-phase-k-policy-controlled-autobuild-execution-2026-05-25.md` — execute the readiness-unlock topic through the real Phase K chain: source-ref topic packet, local RA snapshot, bridge, Main approval, fresh policy receipt, envelope eligibility, bounded Step 7 Auto-build, then tests/scans/authority checks. Captures the correction that execution eligibility requires `main_approval=PASS` and `auto_build=PENDING`, not merely `main_approval=PENDING`.
- `references/three-project-feature-completion-boundary-after-phase-k-2026-05-25.md` — answer feature-completion questions after Phase K with the correct split: Phase K chain can be complete while whole-system real autonomy remains incomplete until source-ref candidate self-feeding, source-intake/inbox blockers, and broker-send eligibility are resolved.
- `references/three-project-main-approval-production-live-boundary-2026-05-24.md` — advance real-event Auto-think into Main approval under production-live controller+broker authority, keep Auto-build explicitly approval-gated, and check Step 7 for maintenance-era zero-cron assumptions before running it.
- `references/three-project-operator-decision-broker-topic-delivery-2026-05-25.md` — queue operator decision blockers into the same Telegram-topic broker path using `delivery-ready` artifacts with policy-default routing while preserving no-direct-send/no-cron/no-gateway/no-auth boundaries.

Load project-specific references only when relevant; do not flood the prompt with unrelated project history.

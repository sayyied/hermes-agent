# 19 — Eternal Speak Next-Phase Artifact Execution Plan

Status: Execution roadmap for closing the P0/P1/P2 gaps  
Audience: product, curriculum, Android, backend, AI tutor, speech, CMS, legal/privacy, QA, growth, operations  
Source docs: `17-full-spanish-program-map.md`, `18-comprehensive-coverage-audit-and-gap-plan.md`, `product-spec-package/11-implementation-issue-set.md`, `product-spec-package/12-analytics-events-and-qa-checklist.md`  
Purpose: Convert Eternal Speak from strong strategy into enforceable build artifacts, with precise sequence, acceptance criteria, dependencies, and risk gates.  
Product invariant: Mexican-first Spanish, Android-first, speaking-first, B1+/B2 Core Graduation, optional C1/C2 Mastery Studio, privacy-first voice handling, original/licensed content only.

## 1. Executive plan

The next phase should not add more vision. It should create the machinery that makes the vision buildable.

Primary objective:

> Turn Eternal Speak’s strategy docs into canonical data, schemas, rubrics, API contracts, AI tutor contracts, speech validation plans, legal/IP controls, Android state specs, and launch gates.

Execution principle:

- Build the spine before the muscles.
- Define contracts before implementation.
- Define rubrics before claiming graduation.
- Define privacy/IP rules before authoring production content.
- Define speech validation before using speech scores for gates.
- Define dashboards before beta.

Recommended immediate sequence:

1. Canonical IDs and program YAML.
2. CMS schemas and validators.
3. MVP/A1 lesson matrix.
4. Assessment rubric pack.
5. AI tutor contracts and prompt schemas.
6. Speech validation and device test plan.
7. Privacy/IP/legal launch pack.
8. OpenAPI/backend contracts.
9. Android data/sync/audio state spec.
10. Launch go/no-go dashboard and ops runbooks.

This creates a safe build path from docs → data → schemas → content shells → tutor behavior → Android/backend contracts → beta gates.

## 2. Deliverable map

### 2.1 P0 deliverables — must exist before serious build/content production

P0.1 — Program Map and Canonical IDs

Output:

- `20-program-map-yaml-and-canonical-ids.md`
- `data/program_map.yaml`
- `data/tracks.yaml`
- `data/stages.yaml`
- `data/gates.yaml`
- `data/release_phases.yaml`
- `data/program_ids.md`

Purpose:

- Make the A→B→C→Alumni spine machine-readable.
- Give Android, backend, CMS, analytics, and content a shared ID system.

P0.2 — CMS Schema Package

Output:

- `21-cms-schema-package-spec.md`
- `schemas/program.schema.json`
- `schemas/track.schema.json`
- `schemas/stage.schema.json`
- `schemas/unit.schema.json`
- `schemas/lesson_shell.schema.json`
- `schemas/activity_template.schema.json`
- `schemas/rubric.schema.json`
- `schemas/prompt_template.schema.json`
- `schemas/scenario_card.schema.json`
- `schemas/source_record.schema.json`
- `schemas/content_pack_manifest.schema.json`
- `schemas/release_manifest.schema.json`

Purpose:

- Prevent content/model/app drift.
- Enforce source/license metadata and review states.

P0.3 — MVP/A1 Lesson Matrix

Output:

- `22-mvp-a1-lesson-matrix.md`
- Optional machine-readable matrix later:
  - `content/matrices/pre_a_soundstart.yaml`
  - `content/matrices/a1_mvp_pack.yaml`
  - `content/matrices/a1_full_shells.yaml`

Purpose:

- Convert the first speaking loop and A1 strategy into buildable lesson shells.
- Preserve IP-safe shell-only policy until rubrics, tutor contracts, and CMS are accepted.

P0.4 — Assessment Rubric Pack

Output:

- `23-assessment-rubric-pack.md`
- `rubrics/a1_oral_board.md`
- `rubrics/a2_oral_board.md`
- `rubrics/b1_oral_board.md`
- `rubrics/b2_core_graduation_defense.md`
- `rubrics/c1_capstone_defense.md`
- `rubrics/c2_mastery_defense.md`

Purpose:

- Make graduation credible, measurable, and defensible.

P0.5 — AI Tutor Contracts and Prompt Schemas

Output:

- `24-ai-tutor-contracts-and-prompt-schemas.md`
- `ai/tutor_modes.yaml`
- `ai/prompt_templates.yaml`
- `ai/scenario_cards.yaml`
- `ai/feedback_output.schema.json`
- `ai/safety_validator_spec.md`
- `ai/eval_harness_plan.md`

Purpose:

- Make the AI tutor reliable, structured, safe, and testable.

P0.6 — Speech Session Validation and Device Test Plan

Output:

- `25-speech-session-validation-and-device-test-plan.md`
- `speech/provider_evaluation_matrix.md`
- `speech/device_test_matrix.md`
- `speech/latency_slos.md`
- `speech/asr_confidence_policy.md`
- `speech/graduation_speech_evidence_policy.md`

Purpose:

- Make speech feedback trustworthy before it impacts progression.

P0.7 — Privacy/IP/Legal Launch Pack

Output:

- `26-privacy-ip-legal-launch-pack.md`
- `legal/privacy_policy_draft.md`
- `legal/terms_of_service_draft.md`
- `legal/data_inventory.md`
- `legal/retention_schedule.md`
- `legal/consent_copy.md`
- `legal/vendor_subprocessor_checklist.md`
- `legal/source_license_registry_template.md`
- `legal/content_originality_checklist.md`
- `legal/certificate_claim_review_packet.md`

Purpose:

- Protect voice data, subscriptions, content originality, and graduation claims.

### 2.2 P1 deliverables — needed for implementation-grade MVP

P1.1 — OpenAPI and Backend Contracts

Output:

- `27-openapi-and-backend-contracts.md`
- `api/openapi.yaml`
- `api/error_codes.md`
- `api/auth_session_spec.md`
- `api/signed_upload_download_spec.md`
- `api/sync_protocol_spec.md`
- `api/provider_abstraction_spec.md`

Purpose:

- Give Android/backend/AI teams shared executable API contracts.

P1.2 — Android Data, Sync, Audio State Spec

Output:

- `28-android-data-sync-audio-state-spec.md`
- `android/room_schema.md`
- `android/sync_state_machine.md`
- `android/audio_recording_lifecycle.md`
- `android/content_pack_downloader_spec.md`
- `android/ui_state_catalog.md`
- `android/device_support_matrix.md`

Purpose:

- De-risk Android speech reliability, offline behavior, and sync.

P1.3 — Launch Go/No-Go Dashboard and Ops Runbooks

Output:

- `29-launch-go-no-go-dashboard-and-ops-runbooks.md`
- `ops/go_no_go_dashboard.md`
- `ops/provider_outage_runbook.md`
- `ops/cost_spike_runbook.md`
- `ops/bad_ai_output_runbook.md`
- `ops/privacy_request_runbook.md`
- `ops/content_rollback_runbook.md`
- `ops/app_hotfix_runbook.md`
- `ops/support_macros.md`

Purpose:

- Make beta/public launch operationally safe.

### 2.3 P2 deliverables — needed for unicorn polish and scale

P2.1 — Brand and Claim-Safe Messaging System

Output:

- `30-brand-claims-and-launch-messaging-system.md`
- Play Store copy.
- Landing page copy.
- Paywall copy.
- Graduation/certificate/share-card copy.
- Influencer/creator compliance guide.

P2.2 — Competitive and Market Strategy Pack

Output:

- `31-competitive-market-and-financial-strategy.md`
- Competitor benchmark matrix.
- Market sizing.
- Moat thesis.
- Pricing experiments.
- CAC/LTV assumptions.
- AI gross margin model.

P2.3 — Content Production Operating Model

Output:

- `32-content-production-operating-model.md`
- Author/reviewer role definitions.
- Throughput model.
- Cost per lesson/audio asset.
- Contractor/IP assignment checklist.
- Release cadence.
- Content QA board.

## 3. Dependency graph

### 3.1 Hard dependencies

Program data must precede:

- CMS schema seed records.
- Lesson matrix IDs.
- Analytics stage IDs.
- Android stage rendering.
- Graduation map UI.

CMS schemas must precede:

- Lesson matrix packaging.
- Content validation.
- Source/license enforcement.
- Release manifests.
- Android content pack rendering.

Rubrics must precede:

- Oral board implementation.
- Core Graduation claims.
- Portfolio scoring summaries.
- AI examiner behavior.
- Share-card/certificate copy.

AI tutor contracts must precede:

- Roleplay engine implementation.
- Feedback UI implementation.
- Tutor evals.
- Low-confidence ASR fallback behavior.
- Speech-to-feedback pipeline.

Speech validation must precede:

- Any hard progression gate based on speech scores.
- Graduation speech evidence policy.
- Pronunciation score marketing claims.

Privacy/IP/legal pack must precede:

- Public beta.
- Production content authoring at scale.
- Public share cards.
- Human review of learner audio.
- Monetized launch.

OpenAPI must precede:

- Stable Android/backend integration.
- Provider orchestration implementation.
- Analytics ingestion.
- Billing/entitlement sync.

Android data/sync/audio state spec must precede:

- Robust offline behavior.
- Recording/upload implementation.
- Device testing.
- Portfolio storage.

Ops dashboard/runbooks must precede:

- Public beta.
- Paid launch.
- Graduation defense release.

### 3.2 Parallelizable workstreams

Can run in parallel after program IDs are drafted:

- CMS schemas.
- Rubric pack.
- AI tutor contracts.
- Privacy/IP/legal pack.
- Speech validation plan.

Should not run in parallel until contracts exist:

- Android implementation of speech loop.
- Backend provider orchestration.
- Lesson production at scale.
- Graduation/certificate public UX.

## 4. Sprint plan

### Sprint 0 — Artifact scaffolding and source of truth

Duration:

- 2–3 focused work sessions.

Deliverables:

- Directory skeleton:
  - `data/`
  - `schemas/`
  - `content/matrices/`
  - `rubrics/`
  - `ai/`
  - `speech/`
  - `legal/`
  - `api/`
  - `android/`
  - `ops/`
- Artifact naming rules.
- Canonical ID conventions.
- Update index.

Acceptance criteria:

- Every planned artifact has a target path.
- Numbered docs and machine-readable files have clear ownership.
- No content scripts are authored yet.
- Existing docs remain canonical references.

### Sprint 1 — Canonical program data

Duration:

- 1–2 focused work sessions.

Deliverables:

- `data/program_map.yaml`
- `data/tracks.yaml`
- `data/stages.yaml`
- `data/gates.yaml`
- `data/release_phases.yaml`
- `data/program_ids.md`
- explanatory doc.

Acceptance criteria:

- Includes Pre-A, A1, A2, B1, B2, C1, C2, Alumni.
- Preserves B1+/B2 Core Graduation boundary.
- C1/C2 marked optional post-graduation.
- Every stage has prerequisites and release batch.
- Major gates have stable IDs.
- YAML parses successfully.
- No official CEFR/ACTFL certification claim.

### Sprint 2 — CMS schemas and validation rules

Duration:

- 2–4 focused work sessions.

Deliverables:

- JSON Schemas listed in P0.2.
- Schema README/spec doc.
- Example valid/invalid records.

Acceptance criteria:

- All schema files parse as JSON.
- Lesson shell schema requires source/license status.
- Review status enum blocks production publish unless approved.
- Prompt/scenario/rubric schemas align with AI tutor/rubric plans.
- Content pack manifest includes version, hash, min app version, assets, source safety summary.

### Sprint 3 — MVP/A1 lesson matrix

Duration:

- 3–5 focused work sessions.

Deliverables:

- Pre-A/SoundStart matrix.
- A1.0/A1.1 MVP proof pack.
- Full A1 60-shell outline.

Acceptance criteria:

- Shells only; no full scripts or copied content.
- Every shell has can-do objective, grammar/vocab/pron target, speaking output, listening input spec, AI tutor mode, SRS policy, review gates, Android dependency, source/license state.
- First session includes speaking attempt, feedback, retry, portfolio save, graduation map preview.
- Mexican-first identity is visible without overloading beginners.

### Sprint 4 — Rubrics and graduation integrity

Duration:

- 3–5 focused work sessions.

Deliverables:

- A1/A2/B1/B2/C1/C2 rubric docs.
- Score bands.
- Critical failures.
- Retake/repair rules.
- Evidence rules.
- Learner-facing explanations.

Acceptance criteria:

- B2 Core Graduation has the strongest rubric detail.
- Rubrics align to CEFR-informed dimensions without claiming official certification.
- Speech evidence is required but low-confidence ASR cannot unfairly fail a learner.
- Unsafe slang/register/cultural misuse can trigger targeted repair.
- Human review triggers are explicit.

### Sprint 5 — AI tutor contracts

Duration:

- 3–5 focused work sessions.

Deliverables:

- Tutor mode registry.
- Prompt template schema.
- Scenario card schema.
- Feedback output schema.
- Safety/register validator spec.
- Drift check policy.
- Eval harness plan.

Acceptance criteria:

- AI responses must validate before display in gated flows.
- Feedback includes confidence and evidence.
- No free-form tutor can invent curriculum for assessment gates.
- B/C roleplays include drift checks and level constraints.
- Slang/register advice includes region, risk, safe alternative, and uncertainty.
- Failure modes return deterministic safe fallbacks.

### Sprint 6 — Speech validation and device plan

Duration:

- 2–4 focused work sessions.

Deliverables:

- Provider evaluation matrix.
- Device/mic/noise test matrix.
- ASR confidence policy.
- Latency SLOs.
- Pronunciation scoring calibration protocol.
- Graduation speech evidence policy.

Acceptance criteria:

- Defines MVP speech feedback limits: intelligibility, stress, rhythm, phrase/word-level guidance.
- Phoneme-level feedback is gated behind provider validation.
- Covers Android fragmentation, Bluetooth/headset, poor networks, noise, low volume, clipping.
- Defines retry-friendly low-confidence behavior.
- Defines when human review is needed.

### Sprint 7 — Privacy/IP/legal launch foundations

Duration:

- 3–5 focused work sessions.

Deliverables:

- Privacy policy draft.
- Terms draft.
- Data inventory.
- Retention schedule.
- Consent copy.
- Vendor/subprocessor checklist.
- Source/license registry template.
- Content originality checklist.
- Certificate/claim review packet.

Acceptance criteria:

- Voice/audio/transcript/portfolio data classified.
- Raw audio default retention is explicit.
- Deletion/export SLA is stated.
- Provider model-training opt-in policy is explicit.
- Minors policy is explicit.
- LearnCraft/books/PDFs are marked inspiration-only unless licensed.
- Certificate wording avoids official CEFR/ACTFL and native-fluency guarantees.

### Sprint 8 — Backend and Android implementation contracts

Duration:

- 4–7 focused work sessions.

Deliverables:

- OpenAPI spec.
- Error code catalog.
- Auth/session spec.
- Signed upload/download spec.
- Sync protocol.
- Android Room schema.
- Android sync state machine.
- Android audio lifecycle spec.
- UI state catalog.

Acceptance criteria:

- OpenAPI parses.
- Audio upload, STT, tutor feedback, portfolio, analytics, entitlements, content packs are covered.
- Android offline and sync states are deterministic.
- Permission, failure, retry, quota, offline, low-confidence, and privacy states are covered.

### Sprint 9 — Launch dashboard and runbooks

Duration:

- 2–4 focused work sessions.

Deliverables:

- Go/no-go dashboard spec.
- Provider outage runbook.
- Cost spike runbook.
- Bad AI output runbook.
- Privacy request runbook.
- Content rollback runbook.
- App hotfix runbook.
- Support macros.

Acceptance criteria:

- Public beta cannot launch unless thresholds pass.
- Covers crash-free rate, STT failure, tutor invalid output, latency, cost/session, deletion/export readiness, billing status, support load.
- Every critical incident has owner, detection, triage, mitigation, communication, and postmortem steps.

## 5. Role/owner map

Sayeeda / Product Orchestration:

- Owns sequencing, synthesis, index updates, cross-doc consistency, and release decision framing.

Ada / Architecture:

- Android data/sync/audio state spec.
- OpenAPI/backend contracts.
- Provider abstraction contracts.
- CMS schema technical validation.

Makeda / Research and Truth:

- Rubric validity.
- CEFR/ACTFL-informed claim boundaries.
- Speech validation methodology.
- AI tutor eval research.

Amara / Marketing and Growth:

- Brand/messaging guide.
- Claim-safe launch copy.
- App Store/Play Store positioning.
- Graduation/share loops.

Lakshmi / Finance and Risk:

- AI cost quotas.
- Pricing tiers.
- Gross margin model.
- Budget kill switches.
- Human review economics.

Shifa / Safety and Wellness:

- Learner encouragement.
- Non-shaming pronunciation feedback.
- Sensitive-topic boundaries.
- Privacy-respecting user trust language.

Adila / Quality Gate:

- Veto on overclaims.
- Veto on unsafe IP/source use.
- Veto on graduation rubric weakness.
- Veto on privacy/legal gaps before public launch.

Note:

- Council names above are responsibility mappings for the project plan. Do not mark any artifact as “consulted” or approved by a council member unless an actual consultation/delegation occurred.

## 6. Acceptance gate matrix

### Gate A — Build-readiness gate

Required before serious implementation:

- Program YAML parses.
- CMS schemas parse.
- MVP/A1 matrix exists.
- AI tutor output schema exists.
- Speech session policy exists.
- Privacy/IP source registry templates exist.

Decision:

- If any item is missing, implementation may proceed only for throwaway prototypes.

### Gate B — Content-production gate

Required before full A1 content authoring:

- Lesson shell schema accepted.
- Source/license registry accepted.
- Content originality checklist accepted.
- Rubric pack accepted for A1/A2.
- AI tutor prompt contract accepted for A-level.
- Speech feedback limits accepted.

Decision:

- If missing, author shells only, not final scripts/audio/SRS lists.

### Gate C — Beta gate

Required before external beta:

- Privacy policy and consent copy drafted.
- Terms drafted.
- Delete/export flow scoped.
- OpenAPI stable for first speaking loop.
- Android recording and retry failure states specified.
- Go/no-go dashboard thresholds defined.
- AI tutor golden evals exist.
- Speech device matrix exists.

Decision:

- If missing, beta must remain internal/private.

### Gate D — Paid launch gate

Required before monetization:

- Entitlement matrix with quotas.
- Billing support flows.
- Refund/cancellation copy.
- AI cost kill switches.
- Privacy/legal review packet.
- Support macros.
- Play Store compliance checklist.

Decision:

- If missing, do not take payments.

### Gate E — Core Graduation launch gate

Required before claiming graduation:

- B2 Core Graduation rubric accepted.
- Portfolio/certificate copy reviewed.
- Speech evidence confidence policy accepted.
- Human review triggers accepted.
- Certificate/share-card wording avoids official certification claims.
- Graduation defense eval set exists.

Decision:

- If missing, show graduation preview only.

## 7. Issue backlog additions

Add these to the implementation issue set after the artifact docs are created.

### Artifact Issues — Phase A0

ES-A0001 — Create canonical program data package

Labels:

- `area:cms`
- `area:curriculum`
- `phase:0-foundations`

Acceptance criteria:

- `program_map.yaml`, `tracks.yaml`, `stages.yaml`, `gates.yaml`, `release_phases.yaml`, and `program_ids.md` exist.
- YAML parses.
- B2 Core Graduation and C optional Mastery are represented correctly.

ES-A0002 — Create CMS executable schema package

Labels:

- `area:cms`
- `area:backend`
- `phase:0-foundations`

Acceptance criteria:

- All P0.2 schema files exist and parse.
- Source/license status and review state are required where needed.

ES-A0003 — Create MVP/A1 lesson matrix

Labels:

- `area:cms`
- `area:curriculum`
- `risk:ip`

Acceptance criteria:

- Pre-A and A1.0/A1.1 MVP shell matrix exists.
- No final scripts or copied content.
- Source/license state present for every shell.

ES-A0004 — Create assessment rubric pack

Labels:

- `area:assessment`
- `area:ai-tutor`
- `risk:graduation-claims`

Acceptance criteria:

- A1/A2/B1/B2/C1/C2 rubrics exist.
- B2 Core Graduation has score bands, critical failures, evidence, retake policy, and human review triggers.

ES-A0005 — Create AI tutor contract package

Labels:

- `area:ai-tutor`
- `area:backend`
- `risk:ai-quality`

Acceptance criteria:

- Prompt, scenario, feedback, safety, drift, fallback, and eval artifacts exist.

ES-A0006 — Create speech validation and device test plan

Labels:

- `area:speech`
- `area:android`
- `risk:speech-quality`

Acceptance criteria:

- Provider and device matrices exist.
- Low-confidence and graduation speech policies exist.

ES-A0007 — Create privacy/IP/legal launch pack

Labels:

- `area:privacy`
- `risk:ip`
- `risk:legal`

Acceptance criteria:

- Privacy, terms, data inventory, retention, consent, vendor, source/license, originality, and certificate review artifacts exist.

## 8. Artifact quality standard

Each artifact must include:

- Status.
- Audience.
- Scope.
- Source docs.
- Canonical IDs if applicable.
- Acceptance criteria.
- Explicit non-goals.
- Risk/guardrail section.
- Review owner.
- Verification checklist.
- Machine-readable files where applicable.

Each machine-readable artifact must:

- Parse successfully.
- Include stable IDs.
- Avoid copied third-party content.
- Include version fields where relevant.
- Include source/license metadata for content artifacts.
- Be referenced by at least one documentation index or package doc.

## 9. Execution constraints

Do not author final lesson scripts until:

- CMS schemas are accepted.
- Source/license registry exists.
- Rubrics exist.
- AI tutor contracts exist.
- Speech feedback limits are defined.

Do not claim or expose graduation publicly until:

- B2 rubric is accepted.
- Portfolio/certificate wording is reviewed.
- Speech evidence confidence policy exists.
- Human review trigger policy exists.

Do not launch public beta until:

- Privacy policy and consent copy exist.
- Voice data retention and deletion are scoped.
- Provider data-retention caveats are documented.
- Go/no-go dashboard thresholds exist.

Do not monetize until:

- Entitlement matrix and AI quotas exist.
- Billing/cancellation/refund flows are specified.
- AI cost kill switches are specified.

## 10. Recommended immediate next action

Create P0.1 and P0.2 first:

1. `data/program_map.yaml` and canonical ID files.
2. CMS schema package.

Why:

- Every later artifact depends on stable IDs and schemas.
- Lesson matrices, rubrics, AI tutor prompts, analytics, Android rendering, and backend contracts all need the same object model.

Recommended command center order:

- Session 1: create `program_map.yaml`, `tracks.yaml`, `stages.yaml`, `gates.yaml`, `release_phases.yaml`, `program_ids.md`.
- Session 2: create JSON schemas for program/track/stage/unit/lesson_shell/source_record/content_pack_manifest/release_manifest.
- Session 3: validate schemas and create sample seed records.
- Session 4: create Pre-A/A1 MVP lesson matrix from those schemas.
- Session 5: create A1/A2/B1/B2 rubrics, then C1/C2.

## 11. Success definition for this next phase

The next phase is successful when Eternal Speak has:

- A machine-readable program spine.
- Executable CMS schemas.
- A buildable MVP/A1 shell matrix.
- Credible assessment rubrics.
- Structured AI tutor contracts.
- Speech validation plans.
- Privacy/IP/legal launch controls.
- Backend/API and Android implementation contracts.
- Launch dashboard and runbooks.

At that point, Eternal Speak moves from:

> “Great strategy.”

To:

> “A product system ready to build with discipline.”

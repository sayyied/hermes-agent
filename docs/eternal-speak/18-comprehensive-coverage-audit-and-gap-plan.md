# 18 — Eternal Speak Comprehensive Coverage Audit and Gap Plan

Status: Coverage audit and execution-readiness gap plan  
Audience: product, curriculum, engineering, AI/speech, design, legal/compliance, growth, QA, operations  
Scope: All Eternal Speak docs under `docs/eternal-speak`, including product strategy, curriculum, Android/backend/AI architecture, CMS, monetization, risks, testing, and full A→B→C→Alumni program map.  
Audit method: inventory of all current markdown docs plus three independent specialist audits: product/curriculum, Android/backend/AI, and compliance/growth/testing/ops.  
Bottom line: The strategy is strong. The next risk is not vision. The next risk is missing execution-grade artifacts.

## 1. Executive verdict

Eternal Speak now has an unusually strong strategic and curriculum foundation.

Covered very well:

- Mexican-first Spanish positioning.
- Android-first product direction.
- Speaking-first learning loop.
- AI tutor as mentor/coach, not generic chatbot.
- A→B→C→Alumni curriculum architecture.
- B1+/B2 Core Graduation boundary.
- C1/C2 optional Mastery Studio.
- Alumni maintenance and specialization loop.
- Original-content/IP guardrails.
- Slang/register safety philosophy.
- Privacy-first treatment of learner voice data.
- Graduation/portfolio/capstone concept.
- MVP vs post-MVP release sequencing.
- Analytics and cost-awareness principles.

Not yet complete enough for a unicorn-level build:

- Execution-grade schemas.
- Canonical YAML/data files.
- OpenAPI/backend contracts.
- Android state/data/sync specs.
- Prompt/output JSON schemas.
- Production rubrics with score bands.
- Privacy/legal launch artifacts.
- Source/license registry implementation.
- QA datasets and red-team suites.
- Ops runbooks.
- Financial/modeling artifacts.
- Launch go/no-go dashboards.

Strategic interpretation:

> The docs have the soul, map, and guardrails. Now we need the machinery.

## 2. Current documentation inventory

Current docs audited: 29 markdown files.

Top-level docs:

- `index.md`
- `01-product-strategy.md`
- `02-curriculum-and-graduation.md`
- `03-android-technical-architecture.md`
- `04-roadmap-and-moscow.md`
- `05-monetization-and-marketing.md`
- `06-risks-resources-timeline-testing.md`
- `07-source-and-ip-notes.md`
- `08-mexican-first-curriculum-matrix.md`
- `09-ai-tutor-speech-pronunciation-spec.md`
- `13-lessons-best-practices-report.md`
- `14-a-level-lesson-structure.md`
- `15-b-level-lesson-structure.md`
- `16-c-level-and-alumni-mastery-lesson-structure.md`
- `17-full-spanish-program-map.md`

Product spec package:

- `product-spec-package/README.md`
- `product-spec-package/00-package-index.md`
- `product-spec-package/01-prd.md`
- `product-spec-package/02-mvp-scope-and-release-gates.md`
- `product-spec-package/03-user-experience-and-navigation.md`
- `product-spec-package/04-ai-tutor-spec.md`
- `product-spec-package/05-android-backend-architecture.md`
- `product-spec-package/06-curriculum-cms-content-model.md`
- `product-spec-package/07-assessment-graduation-portfolio.md`
- `product-spec-package/08-monetization-growth-viral-loops.md`
- `product-spec-package/09-build-backlog-and-phases.md`
- `product-spec-package/10-lessons-deferred-brief.md`
- `product-spec-package/11-implementation-issue-set.md`
- `product-spec-package/12-analytics-events-and-qa-checklist.md`

Observation:

The top-level strategic/curriculum docs are much richer than some product-spec-package execution docs. The package should eventually be refreshed so the implementation-facing specs inherit the full A/B/C/Alumni rigor.

## 3. Coverage scorecard

### 3.1 Product strategy

Readiness: high strategic readiness, medium execution readiness.

Covered:

- Clear north star.
- Strong differentiation: “the Spanish app you graduate from.”
- Mexican-first wedge.
- AI mentor plus structured academy.
- Core Graduation vs Alumni/Mastery separation.
- MVP objective and release gates.
- Roadmap and MoSCoW prioritization.

Missing:

- Market sizing.
- Competitor benchmark matrix.
- Moat thesis.
- Pricing experiments.
- CAC/channel plan.
- LTV/gross margin assumptions.
- Retention model by cohort.
- Investor-style narrative and metrics pack.

Unicorn risk:

A strong product thesis can still underperform if the market/monetization proof plan is not quantified.

### 3.2 Curriculum and graduation

Readiness: very high architecture readiness, medium content-production readiness.

Covered:

- Full Pre-A→A1→A2→B1→B2→C1→C2→Alumni map.
- Lesson count ranges.
- A/B/C learning outcomes.
- CEFR/ACTFL-informed can-do approach.
- arXiv/SLA/TBLT/MALL research grounding for lessons and AI tutor risks.
- Speaking-first lesson loops.
- A1 first 30 shells.
- A/B/C checkpoint and capstone concepts.
- Core Graduation defense structure.
- Mastery Defense concept.
- Portfolio ladder.

Missing:

- Canonical `program_map.yaml`.
- Complete unit-by-unit shell inventory for A1–B2.
- Complete C1/C2 shell inventory beyond sample IDs.
- Objective taxonomy with stable IDs.
- Grammar/vocabulary/pronunciation controlled inventory by level.
- Scope firewall by level: what cannot appear before each stage.
- Full analytic rubrics with score bands and descriptors.
- Retake/appeal/human-review policy.
- Calibration samples for oral boards.
- Learner-facing “I can…” catalog.
- Authored scripts, audio scripts, SRS items, dialogues, activities.

Unicorn risk:

Graduation is the brand. If rubrics, evaluator calibration, and evidence requirements are not rigorous, the differentiator can feel fake.

### 3.3 Android app architecture

Readiness: medium concept readiness, low-to-medium production readiness.

Covered:

- Kotlin/Jetpack Compose direction.
- Room, DataStore, WorkManager, Media3, AudioRecord, Hilt.
- Offline-first principle.
- Feature modules.
- Recording/playback/feedback loop.
- Academy, roleplays, portfolio, graduation map.
- Accessibility principles.

Missing:

- Exact Room schema and migrations.
- Local data retention/cache policy.
- Offline sync state machine.
- Content pack downloader behavior.
- Recording lifecycle spec.
- Audio formats, sample rate, bitrate, max durations.
- Permission, interruption, headset/Bluetooth handling.
- Compose navigation graph.
- UI state catalog for offline, low-confidence ASR, tutor failure, quota limits.
- Min/target SDK and device support matrix.
- Performance budgets.
- Encrypted storage and logging policy.

Unicorn risk:

Speech apps live or die on first-session reliability. Android audio fragmentation must be treated as a first-class risk.

### 3.4 Backend/API architecture

Readiness: medium concept readiness, low production readiness.

Covered:

- Backend owns AI provider calls.
- Core services identified.
- Major endpoints listed.
- PostgreSQL/Redis/object storage/CDN/analytics warehouse direction.
- Cost and provider abstraction principles.

Missing:

- OpenAPI spec.
- Request/response JSON schemas.
- Error envelope and error code catalog.
- Auth/session model.
- Anonymous-to-account migration.
- Idempotency and sync conflict rules.
- Rate limiting and quota behavior.
- Signed audio upload/download flow.
- Streaming/WebSocket/SSE decision.
- Provider timeout/fallback routing table.
- API versioning/deprecation policy.
- Deployment environments and observability.

Unicorn risk:

If API contracts remain vague, Android, backend, AI, and CMS teams will drift during implementation.

### 3.5 AI tutor and prompt architecture

Readiness: high product behavior readiness, medium-to-low implementation readiness.

Covered:

- Tutor modes.
- Structured feedback philosophy.
- Speech pipeline concept.
- Safety/trust principles.
- Level control and drift warnings.
- Advanced C-level cultural/pragmatic risk warnings.
- AI should execute reviewed shells, not invent curriculum live.

Missing:

- Prompt template schema.
- Tutor mode registry schema.
- Scenario card schema.
- Structured output JSON Schema.
- Prompt versioning and rollout process.
- LLM routing and token budget policy.
- Tutor session state machine.
- Learner memory schema and write/read rules.
- Alignment drift validator implementation.
- Cultural/register/safety validator implementation.
- Correction budget algorithm.
- Difficulty adaptation algorithm.
- Eval harness and golden conversations.
- Deterministic fallback templates.

Unicorn risk:

An AI tutor that is 90% good but occasionally culturally wrong, overconfident, or inconsistent can destroy trust.

### 3.6 Speech, STT, TTS, and pronunciation

Readiness: strong principles, low-to-medium validation readiness.

Covered:

- Voice recording/playback.
- STT/TTS/pronunciation provider abstraction.
- Cloud-first for complex AI, on-device where possible.
- Audio privacy principles.
- Phrase/word/stress/rhythm feedback emphasis.
- Phoneme-level feedback only after validation.
- Avoid accent shaming.
- Fairness across accents/devices/noise environments.

Missing:

- Provider evaluation matrix.
- Speech session technical spec.
- Recording/upload/streaming decision.
- Latency SLOs.
- ASR confidence thresholds.
- VAD details.
- Word timestamp/alignment schema.
- Pronunciation scoring calibration protocol.
- Human-labeled benchmark dataset plan.
- Device/mic/noise test matrix.
- Heritage speaker and accent fairness plan.
- Graduation scoring policy for low-confidence speech evidence.
- Provider data-retention comparison.

Unicorn risk:

Speech feedback quality is a core promise. It must be validated empirically before being used for gate decisions.

### 3.7 CMS and content operations

Readiness: high concept readiness, medium implementation readiness.

Covered:

- Program/track/stage/unit/lesson shell hierarchy.
- Source/license records.
- Activity templates.
- Rubrics.
- Release manifests.
- Human review workflows.
- Offline Android bundle needs.
- Content scripts intentionally deferred.

Missing:

- Executable JSON Schema/YAML schema package.
- Entity relationship diagram.
- Database schema.
- Content pack manifest schema.
- Release manifest schema.
- Review state machine and RBAC.
- Asset pipeline spec.
- Transcript alignment and audio normalization workflow.
- Publishing/rollback workflow.
- Validation CLI/CI checks.
- Prompt template approval workflow.
- Source/license registry populated with actual source records.

Unicorn risk:

Without executable schemas and validation, “original and reviewable” remains a policy rather than a production guarantee.

### 3.8 Privacy, legal, and compliance

Readiness: strong principle readiness, low launch readiness.

Covered:

- Privacy-first audio principles.
- Raw audio/transcripts excluded from analytics by default.
- Portfolio private by default.
- No provider training without explicit opt-in.
- Delete/export requirement.
- GDPR/CCPA awareness.
- No official CEFR/ACTFL certification claims.
- Minors excluded unless compliance implemented.

Missing:

- Privacy policy draft.
- Terms of Service draft.
- Data inventory and data classification table.
- Retention schedule.
- Consent UX copy.
- Delete/export implementation SLA.
- Vendor/subprocessor list.
- DPA checklist.
- Biometric/voice-data classification memo.
- Age gate/minors policy artifact.
- Incident response/breach notification runbook.
- Human reviewer access/audit policy.
- Google Play policy checklist.
- Subscription/consumer-protection legal checklist.

Unicorn risk:

Voice data is sensitive. Privacy cannot remain conceptual before public launch.

### 3.9 IP/source hygiene

Readiness: high policy readiness, medium operational readiness.

Covered:

- Original or licensed content only.
- LearnCraft/books only for high-level inspiration.
- Prohibition on copied text, examples, lists, sequencing, worksheets, audio, UI.
- CMS source/license metadata required.
- Review gates include IP/legal.

Missing:

- Source/license registry template populated.
- Prohibited-source registry.
- Content originality checklist.
- Similarity/plagiarism review process.
- Contractor work-for-hire/assignment checklist.
- AI-generated asset provenance policy.
- Trademark review checklist.
- Attribution policy for open-license/public-domain material.

Unicorn risk:

The docs are careful; the operating system to enforce that care still needs to be built.

### 3.10 Safety, slang, register, and cultural risk

Readiness: high philosophy readiness, medium operational readiness.

Covered:

- Slang/register safety ladder.
- Risk metadata concept.
- Human review for slang/humor/regional/cultural/sensitive topics.
- AI cannot be sole authority for cultural truth.
- Mexican-first without treating Mexico as a monolith.

Missing:

- Concrete safety taxonomy artifact.
- “Who can say this?” register matrix.
- Sensitive-topic policy.
- Harassment/sexual/violent/identity content boundaries.
- Dating/social content policy if enabled.
- Medical/legal/professional disclaimer checklist.
- Red-team prompt set for unsafe slang, stereotypes, and boundary violations.
- AI unsafe-output escalation workflow.

Unicorn risk:

Advanced Mexican slang/humor/social nuance can delight users — or backfire badly without review discipline.

### 3.11 Monetization and growth

Readiness: medium strategic readiness, low financial readiness.

Covered:

- Freemium.
- Premium core.
- Mastery/Alumni add-ons.
- AI quotas/cost awareness.
- Graduation/share loops.
- Viral positioning.
- ASO/content/community direction.

Missing:

- Concrete pricing table.
- Entitlement matrix with exact feature limits.
- AI usage quotas by tier.
- Fair-use/abuse policy.
- Financial model.
- Gross margin model by AI usage.
- LTV/CAC assumptions.
- Channel plan with metrics.
- Growth experiment backlog.
- Launch calendar.
- Play Store metadata copy.
- Creator/influencer compliance checklist.
- Referral mechanics spec.
- Customer support/billing flows.

Unicorn risk:

The product can be beloved and still fail if AI margins and acquisition economics are not modeled early.

### 3.12 Testing, QA, and operations

Readiness: good category coverage, low operational readiness.

Covered:

- Product QA categories.
- AI tutor QA categories.
- Speech testing categories.
- Android testing categories.
- Accessibility testing categories.
- Monetization/privacy/security testing categories.
- MVP release gates.

Missing:

- Concrete test cases and thresholds.
- Device matrix.
- Golden eval dataset.
- Red-team scenario list.
- ASR/pronunciation calibration plan.
- Accessibility criteria mapped to WCAG/mobile standards.
- Load/performance testing plan.
- CI/regression ownership.
- Launch go/no-go dashboard.
- SLOs and error budgets.
- Incident runbooks.
- Provider outage playbook.
- Cost spike playbook.
- Content rollback playbook.
- App hotfix/release rollback process.
- Support macros.

Unicorn risk:

A voice-first AI app needs operational excellence from the start because failures are emotionally visible to users.

## 4. P0 gap plan — must create before serious build/content production

These are the highest-priority artifacts. If we skip these, we risk building fast but crooked.

### P0.1 Canonical program data package

Create:

- `program_map.yaml`
- `tracks.yaml`
- `stages.yaml`
- `gates.yaml`
- `release_phases.yaml`
- `program_ids.md`

Must include:

- `spanish_en_mx_core`
- `core_graduation`
- `mastery_studio`
- `alumni_mastery`
- all A/B/C/Alumni stages;
- all major gates;
- prerequisites;
- release batch mapping.

Why P0:

The full program map exists as prose. Engineering and CMS need canonical data.

### P0.2 CMS executable schema package

Create:

- `schemas/program.schema.json`
- `schemas/track.schema.json`
- `schemas/stage.schema.json`
- `schemas/unit.schema.json`
- `schemas/lesson_shell.schema.json`
- `schemas/activity_template.schema.json`
- `schemas/rubric.schema.json`
- `schemas/prompt_template.schema.json`
- `schemas/source_record.schema.json`
- `schemas/content_pack_manifest.schema.json`
- `schemas/release_manifest.schema.json`

Why P0:

Without schemas, review, content authoring, Android rendering, and backend delivery can diverge.

### P0.3 MVP/A1 lesson matrix

Create:

- Pre-A/SoundStart full matrix.
- A1.0/A1.1 MVP proof pack matrix.
- Full A1 60-shell matrix soon after.

Must include:

- shell ID;
- objective ID;
- grammar target;
- vocabulary concept set;
- pronunciation target;
- listening input spec;
- speaking output spec;
- AI tutor mode;
- SRS policy;
- review gates;
- Android dependencies;
- source/license state.

Why P0:

The first product experience must be content-complete enough to test real learning trust.

### P0.4 Assessment rubric pack

Create:

- `rubrics/a1_oral_board.md`
- `rubrics/a2_oral_board.md`
- `rubrics/b1_oral_board.md`
- `rubrics/b2_core_graduation_defense.md`
- `rubrics/c1_capstone_defense.md`
- `rubrics/c2_mastery_defense.md`

Must include:

- dimensions;
- score bands;
- pass/fail threshold;
- critical failures;
- evidence required;
- retake/repair policy;
- AI/human review rules;
- calibration notes;
- learner-facing explanation.

Why P0:

Graduation credibility depends on assessment rigor.

### P0.5 AI tutor contract package

Create:

- tutor mode registry;
- prompt template schema;
- scenario card schema;
- structured output JSON Schema;
- low-confidence ASR handling;
- drift check policy;
- safety/register validator policy;
- fallback response templates;
- eval harness plan.

Why P0:

The AI tutor must behave consistently and safely, especially for feedback and roleplay.

### P0.6 Privacy/IP/legal launch foundations

Create:

- privacy policy draft;
- terms of service draft;
- data inventory;
- data retention schedule;
- consent UX copy;
- vendor/subprocessor checklist;
- source/license registry;
- content originality checklist;
- certificate/claim review packet.

Why P0:

Voice data, subscriptions, and graduation claims create legal/compliance exposure.

### P0.7 Speech validation and device test plan

Create:

- STT provider evaluation matrix;
- pronunciation provider evaluation matrix;
- TTS voice evaluation matrix;
- device/mic/noise test matrix;
- latency SLOs;
- ASR confidence thresholds;
- fairness test plan;
- graduation scoring confidence policy.

Why P0:

The app’s emotional trust depends on speech feedback feeling fair and helpful.

## 5. P1 gap plan — needed for implementation-grade MVP

### P1.1 OpenAPI and backend contracts

Create:

- OpenAPI for all `/v1` endpoints.
- Auth/session spec.
- Signed upload/download spec.
- Sync protocol spec.
- Error code catalog.
- Rate/quota behavior.
- Provider abstraction schemas.

### P1.2 Android data/sync/audio spec

Create:

- Room schema.
- Migration policy.
- Offline sync state machine.
- Audio recording lifecycle.
- Content pack downloader spec.
- UI state catalog.
- Device support matrix.

### P1.3 UX flow and screen specs

Create:

- Onboarding/diagnostic flow.
- First recording/feedback/retry flow.
- Roleplay mission flow.
- Academy/progress flow.
- Graduation map flow.
- Portfolio/privacy/share flow.
- Paywall/entitlement flow.
- Failure/empty/offline states.

### P1.4 Analytics and launch dashboard

Create:

- event property schemas;
- event versioning;
- privacy validation;
- dashboard definitions;
- MVP success thresholds;
- launch go/no-go dashboard.

### P1.5 Cost/quota/rate-limit spec

Create:

- tier quotas;
- per-session limits;
- daily/monthly caps;
- provider routing table;
- cache strategy;
- budget kill switches;
- graceful degradation behavior.

## 6. P2 gap plan — needed for unicorn polish and scale

### P2.1 Brand and claim-safe messaging system

Create:

- brand voice guide;
- Play Store copy;
- landing page copy;
- paywall copy;
- certificate/share-card copy;
- influencer/script compliance guide.

### P2.2 Competitive and market strategy pack

Create:

- competitor benchmark matrix;
- market sizing;
- wedge/moat thesis;
- pricing experiment plan;
- channel strategy;
- growth experiment backlog.

### P2.3 Content production operating model

Create:

- author/reviewer roles;
- reviewer checklists;
- throughput model;
- cost per lesson/audio asset;
- release cadence;
- content QA board;
- contractor/IP assignment checklist.

### P2.4 Operations and incident runbooks

Create:

- provider outage runbook;
- cost spike runbook;
- bad AI output runbook;
- privacy request runbook;
- content rollback runbook;
- app hotfix runbook;
- billing outage runbook;
- support macros;
- status/comms plan.

## 7. Proposed next 10 docs/artifacts to create

Recommended order:

1. `19-program-map-yaml-and-canonical-ids.md` plus `program_map.yaml`.
2. `20-cms-schema-package-spec.md` plus initial schema files.
3. `21-mvp-a1-lesson-matrix.md`.
4. `22-assessment-rubric-pack.md`.
5. `23-ai-tutor-contracts-and-prompt-schemas.md`.
6. `24-speech-session-validation-and-device-test-plan.md`.
7. `25-privacy-ip-legal-launch-pack.md`.
8. `26-openapi-and-backend-contracts.md`.
9. `27-android-data-sync-audio-state-spec.md`.
10. `28-launch-go-no-go-dashboard-and-ops-runbooks.md`.

If building immediately, create 19–25 before major implementation and content production. Create 26–28 before public beta.

## 8. Risk register update

### R1 — Fake graduation perception

Severity: high.  
Cause: Graduation promise without detailed rubric/calibration.  
Mitigation: Rubric pack, calibration samples, portfolio evidence, human review option, learner-facing explanation.

### R2 — Speech feedback unfairness

Severity: high.  
Cause: ASR/pronunciation model errors across devices, accents, noise, heritage speech.  
Mitigation: Speech validation plan, confidence thresholds, multi-signal scoring, no hard blocks on low-confidence scores.

### R3 — AI cultural hallucination

Severity: high for B2/C/Alumni.  
Cause: Fluent AI can invent or misjudge cultural/register/slang guidance.  
Mitigation: Human-reviewed cultural packs, safety/register validator, uncertainty language, red-team suite.

### R4 — IP contamination

Severity: high.  
Cause: Inspiration sources accidentally leak into examples/lists/sequence.  
Mitigation: Source registry, originality checklist, similarity review, author training, CI/content validation.

### R5 — Privacy/voice-data launch risk

Severity: high.  
Cause: Sensitive audio/transcripts without concrete policy and deletion mechanics.  
Mitigation: Privacy policy, retention schedule, deletion/export SLA, vendor DPA checklist, consent logs.

### R6 — AI cost blowout

Severity: medium-high.  
Cause: Open-ended speech/LLM/TTS usage without hard limits.  
Mitigation: quotas, tier limits, budget kill switches, provider routing, caching, cost dashboards.

### R7 — MVP overbuild

Severity: medium-high.  
Cause: Full A→C vision distracts from proving first speaking loop.  
Mitigation: MVP proof pack, 50–200 learner beta thresholds, ruthless phase gates.

### R8 — Android speech reliability

Severity: high.  
Cause: Audio capture, permissions, devices, noisy environments.  
Mitigation: device matrix, audio lifecycle spec, fallback states, latency budgets, robust QA.

## 9. Coverage conclusion

We are not missing the big idea.

We have:

- the product thesis;
- the curriculum spine;
- the graduation promise;
- the AI tutor philosophy;
- the Mexican-first differentiation;
- the IP/privacy/safety awareness;
- the roadmap and release logic.

What remains is the execution layer:

- canonical data;
- schemas;
- rubrics;
- contracts;
- policies;
- validation plans;
- runbooks;
- dashboards.

The correct next move is not more vision. It is converting the vision into enforceable artifacts.

If Eternal Speak is going to be a unicorn, this is the transition point:

> From beautiful strategy to operational inevitability.

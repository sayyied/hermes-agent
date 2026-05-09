# 23 — Eternal Speak Assessment Rubric Pack

Status: P0.4 schema-valid rubric package created  
Audience: curriculum, AI tutor, speech validation, Android, backend/CMS, portfolio, QA, review ops  
Source docs: `07-assessment-graduation-portfolio.md`, `14-a-level-lesson-structure.md`, `22-mvp-a1-lesson-matrix.md`  
Scope: Pre-A/A1 MVP assessment rubrics plus B2 Core Graduation scaffold.  
Product invariant: speaking-first assessment, private portfolio by default, AI-assisted but auditable, no official CEFR/ACTFL certification claim.

## 1. Purpose

This artifact completes P0.4 from the next-phase plan.

P0.3 created lesson shells with seeded rubric IDs. P0.4 turns those seeds into schema-valid assessment records so Eternal Speak can evaluate progress without pretending that multiple-choice completion equals speaking ability.

Rubrics must support:

- learner coaching;
- retry/repair loops;
- checkpoint gating;
- private portfolio artifacts;
- future graduation readiness;
- AI/human review separation;
- claim-safe certificate language.

## 2. Files created

Rubric directory:

`data/rubrics/`

Created records:

- `rub_pre_a_0_v1.yaml`
- `rub_a1_0_soundstart_first_contact_v1.yaml`
- `rub_a1_1_identity_politeness_repair_v1.yaml`
- `rub_a1_2_numbers_time_needs_ordering_directions_v1.yaml`
- `rub_a1_3_family_routine_preferences_plans_v1.yaml`
- `rub_a1_4_a1_integration_mexico_survival_v1.yaml`
- `rub_a1_portfolio_readiness_v1.yaml`
- `rub_b2_core_graduation_defense_v1.yaml`
- `rubric_pack_a1_mvp_v0_1.yaml`

Total schema-valid rubric records:

- 8

Pack manifest:

- 1 rubric pack YAML.

## 3. Rubric package map

### Pre-A baseline

Rubric:

- `rub_pre_a_0_v1`

Purpose:

- Confirm microphone/audio readiness.
- Capture baseline voice sample.
- Give first speaking win.
- Confirm learner goal profile and graduation map readiness.

Threshold:

- 0.70

Dimensions:

- audio capture and consent readiness;
- willingness to speak out loud;
- initial Spanish sound awareness;
- first repair strategy use;
- learning goal clarity.

### A1.0 mini-board

Rubric:

- `rub_a1_0_soundstart_first_contact_v1`

Purpose:

- Validate first-contact speech: greeting, identity, first repair, sound foundation.

Threshold:

- 0.80

Dimensions:

- task completion;
- beginner intelligibility;
- vowels/stress/rhythm foundation;
- interaction and repair;
- retry confidence.

### A1.1 mini-board

Rubric:

- `rub_a1_1_identity_politeness_repair_v1`

Purpose:

- Validate identity exchange, polite choices, repair behavior, short interaction turns.

Threshold:

- 0.82

Dimensions:

- identity exchange;
- basic politeness/register choice;
- repair strategy;
- pronunciation/intelligibility;
- short interactional turns.

### A1.2 checkpoint

Rubric:

- `rub_a1_2_numbers_time_needs_ordering_directions_v1`

Purpose:

- Validate survival transactions: prices, time, needs, directions, ordering, repair under pressure.

Threshold:

- 0.82

Dimensions:

- transaction task completion;
- numbers/time/quantity clarity;
- needs and polite requests;
- directions/location control;
- repair under pressure;
- pronunciation/intelligibility.

### A1.3 checkpoint

Rubric:

- `rub_a1_3_family_routine_preferences_plans_v1`

Purpose:

- Validate connected beginner sentences around family, routine, preferences, plans, and social responses.

Threshold:

- 0.82

Dimensions:

- connected sentence production;
- routine and schedule description;
- preferences and simple plans;
- invitation/refusal social response;
- pronunciation and beginner flow;
- safe register choice.

### A1 oral board / A1.4 integration

Rubric:

- `rub_a1_4_a1_integration_mexico_survival_v1`

Purpose:

- Validate A1 integrated survival ability before A2: intro, market/café scenario, directions/transport, slow listening, repair, register safety, portfolio readiness.

Threshold:

- 0.85

Dimensions:

- integrated task completion;
- survival interaction;
- slow/clear Mexican Spanish listening response;
- repair autonomy;
- pronunciation/intelligibility;
- A1 grammar and vocabulary control;
- culture/register safety;
- private portfolio readiness.

### A1 portfolio readiness

Rubric:

- `rub_a1_portfolio_readiness_v1`

Purpose:

- Verify the learner’s private A1 portfolio has the minimum evidence for later before/after growth and internal milestone recognition.

Threshold:

- 0.85

Dimensions:

- evidence completeness;
- before/after growth visibility;
- privacy and sharing controls understood;
- learner reflection quality;
- review status clear.

### B2 Core Graduation scaffold

Rubric:

- `rub_b2_core_graduation_defense_v1`

Purpose:

- Seed the later Core Graduation standard now so A1 does not drift away from the ultimate promise.

Threshold:

- 0.88

Dimensions:

- real-world task completion;
- fluency and spontaneity;
- intelligibility, pronunciation, and prosody;
- grammar accuracy under pressure;
- vocabulary range and precision;
- interaction and repair autonomy;
- listening comprehension and response;
- culture/register/slang safety;
- portfolio and maintenance-plan defense.

Important:

- This is a scaffold, not a final graduation credential.
- Public graduation/certificate-like claims require later human review, speech validation, privacy/legal wording, and go/no-go gates.

## 4. Score-band model

Each dimension uses 0–4 bands:

- 0: not yet demonstrated.
- 1: emerging control with heavy support.
- 2: developing control with noticeable support.
- 3: meets target for this checkpoint.
- 4: exceeds target for this checkpoint.

Current pass thresholds are normalized target thresholds by rubric. The scoring implementation can later calculate weighted percentage from dimension weights and band scores.

## 5. Critical failure policy

Critical failures are designed to prevent false progress, unsafe claims, and unfair speech scoring.

Common critical failures include:

- no usable audio after retry and device check;
- unsafe or inappropriate register after coaching;
- progression blocked by AI-only score without rationale;
- low-confidence ASR used as sole failure reason.

A1 oral board adds:

- unsafe slang/register use after correction;
- inability to complete guided interaction with support;
- portfolio claim requested without human review.

Portfolio adds:

- raw audio shared publicly without explicit opt-in;
- public badge or claim without review;
- missing required portfolio evidence.

B2 Core Graduation adds:

- unsafe slang/register or cultural claim after correction;
- official CEFR/ACTFL certification claim;
- low-confidence speech evidence used as sole pass/fail basis;
- missing required portfolio evidence;
- public certificate requested without review.

## 6. AI vs human review policy

A1 policy:

- AI scoring is formative.
- AI must provide rationale, not only a number.
- Low-confidence ASR triggers retry/coaching, not automatic failure.
- Human review is required for appeals, public badges, certificate-like claims, or repeated scoring uncertainty.

B2 Core Graduation policy:

- AI may summarize and pre-score.
- Public claims require auditable evidence and transparent rationale.
- Human review is required for borderline scores, appeals, public certificates/share cards, or low-confidence speech evidence.
- CEFR/ACTFL language remains informed/aligned only, not official certification.

## 7. Evidence policy

Pre-A evidence:

- baseline voice sample;
- first greeting attempt;
- learner goal profile;
- graduation plan created.

A1 evidence:

- self-introduction clips;
- repair phrase use;
- transaction/ordering/directions clips;
- routine/preference/social plan clips;
- A1 board parts;
- A1 portfolio rehearsal.

Portfolio evidence:

- baseline voice sample;
- A1 portfolio clip;
- A1 oral board clip;
- AI feedback summary;
- learner reflection.

B2 scaffold evidence:

- warmup conversation;
- story across timeframes;
- real-world problem scenario;
- Mexican media/message comprehension;
- opinion defense;
- register-switch roleplay;
- slang/register safety defense;
- maintenance plan reflection.

## 8. Matrix coverage

The P0.3 matrix seeded 6 rubric IDs:

- `rub_pre_a_0_v1`
- `rub_a1_0_soundstart_first_contact_v1`
- `rub_a1_1_identity_politeness_repair_v1`
- `rub_a1_2_numbers_time_needs_ordering_directions_v1`
- `rub_a1_3_family_routine_preferences_plans_v1`
- `rub_a1_4_a1_integration_mexico_survival_v1`

Coverage check:

- all 6 seeded rubric IDs now have schema-valid rubric records.

Additional rubrics created:

- `rub_a1_portfolio_readiness_v1`
- `rub_b2_core_graduation_defense_v1`

## 9. Validation completed

Validation passed:

- 8 rubric records validated against `schemas/rubric.schema.json`.
- All 6 P0.3 matrix-seeded rubric IDs are covered.
- A1 portfolio readiness rubric exists.
- B2 Core Graduation scaffold exists.
- Every rubric has dimensions.
- Every rubric has pass threshold.
- Every rubric has critical failures.
- Every rubric has evidence requirements.
- Every rubric has AI/human review policy.

Rubric summary:

- `rub_pre_a_0_v1`: 5 dimensions, threshold 0.70.
- `rub_a1_0_soundstart_first_contact_v1`: 5 dimensions, threshold 0.80.
- `rub_a1_1_identity_politeness_repair_v1`: 5 dimensions, threshold 0.82.
- `rub_a1_2_numbers_time_needs_ordering_directions_v1`: 6 dimensions, threshold 0.82.
- `rub_a1_3_family_routine_preferences_plans_v1`: 6 dimensions, threshold 0.82.
- `rub_a1_4_a1_integration_mexico_survival_v1`: 8 dimensions, threshold 0.85.
- `rub_a1_portfolio_readiness_v1`: 5 dimensions, threshold 0.85.
- `rub_b2_core_graduation_defense_v1`: 9 dimensions, threshold 0.88.

## 10. Non-goals

This artifact does not yet define:

- final speech provider scoring calibration;
- phoneme-level accuracy thresholds;
- Android scoring UI copy;
- full B1/B2 rubric package;
- full C1/C2 mastery rubrics;
- human reviewer tooling;
- certificate wording UI;
- appeals workflow UI.

Those belong to later speech validation, AI tutor contract, privacy/legal, OpenAPI, and Android data/state artifacts.

## 11. Next required artifact

Next move:

- Create `24-ai-tutor-contracts-and-prompt-schemas.md`.

Why:

- The matrix now defines lessons.
- The rubrics now define what counts.
- The AI tutor now needs enforceable contracts so it can give structured, safe, rubric-aware feedback instead of improvising the curriculum.

The next artifact should define:

- tutor mode registry;
- feedback JSON output shape;
- prompt template contracts;
- scenario card constraints;
- pronunciation feedback limits;
- register/slang safety validation;
- retry/coaching behavior;
- drift checks;
- fallback behavior when ASR/LLM confidence is low.

## 12. Bottom line

P0.4 makes assessment real enough for an MVP without overclaiming.

A learner can be coached, retried, checkpointed, and privately portfolioed — but public claims and graduation-like language remain blocked until higher-level review, speech validation, and legal/privacy gates are complete.

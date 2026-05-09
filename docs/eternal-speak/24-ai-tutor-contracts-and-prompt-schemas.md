# 24 — Eternal Speak AI Tutor Contracts and Prompt Schemas

Status: P0.5 AI tutor contract package created  
Audience: AI engineering, Android, backend/CMS, curriculum, speech validation, assessment, safety/register review, QA  
Source docs: `04-ai-tutor-spec.md`, `22-mvp-a1-lesson-matrix.md`, `23-assessment-rubric-pack.md`  
Scope: MVP tutor modes, prompt templates, structured feedback output schemas, scenario cards, safety/register validation, drift checks, and fallback behavior.  
Product invariant: the tutor executes reviewed lesson shells and rubrics; it does not improvise the curriculum.

## 1. Purpose

This artifact completes P0.5 from the next-phase plan.

P0.3 defined the Pre-A/A1 lesson shells. P0.4 defined the rubrics. P0.5 now defines how the AI tutor is allowed to behave.

The goal is to prevent the tutor from becoming an unbounded chatbot.

The tutor must:

- follow the lesson shell;
- follow the rubric;
- follow the scenario card;
- provide structured feedback;
- respect A-level limits;
- use Mexican-first but safe guidance;
- avoid copyright/IP contamination;
- avoid official certification claims;
- avoid harsh scoring from low-confidence ASR;
- fall back safely when speech/LLM confidence is low.

## 2. Files created

AI tutor data directory:

`data/ai_tutor/`

Created:

- `data/ai_tutor/tutor_modes.yaml`
- `data/ai_tutor/policies/ai_tutor_mvp_safety_drift_fallback_policy_v1.yaml`

Prompt templates:

- `data/ai_tutor/prompt_templates/prompt_onboarding_mentor_baseline_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_profe_micro_explanation_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_coach_post_session_feedback_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_pronunciation_coach_a1_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_roleplay_partner_constrained_a1_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_safety_register_validator_v1.yaml`
- `data/ai_tutor/prompt_templates/prompt_drift_check_v1.yaml`

Scenario cards:

- `data/ai_tutor/scenario_cards/scenario_pre_a_first_greeting_v1.yaml`
- `data/ai_tutor/scenario_cards/scenario_a1_identity_repair_v1.yaml`
- `data/ai_tutor/scenario_cards/scenario_a1_market_ordering_v1.yaml`
- `data/ai_tutor/scenario_cards/scenario_a1_directions_transport_v1.yaml`

Output schemas:

- `schemas/ai_tutor_feedback.schema.json`
- `schemas/ai_tutor_roleplay_feedback.schema.json`
- `schemas/ai_tutor_safety_validation.schema.json`
- `schemas/ai_tutor_drift_check.schema.json`

## 3. MVP tutor mode registry

MVP modes covered:

- `onboarding_mentor`
- `profe`
- `coach`
- `pronunciation_coach`
- `roleplay_partner`

Support/control modes:

- `register_coach`
- `drift_monitor`

Coverage note:

- All tutor modes used by the P0.3 A1 lesson matrix are now present in the registry.

### `onboarding_mentor`

Purpose:

- baseline;
- comfort;
- microphone/privacy explanation;
- graduation-map creation.

Stages:

- `pre_a_soundstart`

Guardrails:

- no public sharing by default;
- no diagnosis;
- no shame;
- no high-stakes scoring.

### `profe`

Purpose:

- short explanations;
- grammar repair;
- target clarification;
- one focused retry.

Stages:

- `pre_a_soundstart`
- `a1_foundations`

Guardrails:

- avoid long lectures;
- keep speaking practice active;
- never replace the lesson shell with free-form teaching.

### `coach`

Purpose:

- keep learner speaking;
- provide post-session feedback;
- prioritize one must-fix item;
- recommend retry.

Guardrails:

- delayed feedback by default;
- do not overcorrect;
- no unbounded chatbot drift.

### `pronunciation_coach`

Purpose:

- intelligibility;
- vowel clarity;
- stress;
- syllable rhythm;
- question intonation;
- before/after retry delta.

Guardrails:

- do not claim phoneme-level certainty unless validated;
- never coach accent elimination;
- use encouraging intelligibility language.

### `roleplay_partner`

Purpose:

- constrained Mexican-first A1 roleplay;
- task success practice;
- repair strategy training;
- register feedback after attempt.

Guardrails:

- must use scenario cards;
- must stay A1-compatible;
- must not generate risky slang production advice;
- learner can exit instantly.

### `register_coach`

Purpose:

- safe formal/casual/slang judgment;
- safe alternative generation;
- listener-only warnings.

Guardrails:

- risky slang defaults to recognition/listener-only at A-level;
- human review for high-risk cultural content or public claims.

### `drift_monitor`

Purpose:

- validate candidate tutor output against shell, rubric, scenario, IP, privacy, and safety constraints.

Guardrails:

- can block output;
- can force fallback;
- not normally user-facing.

## 4. Prompt contract map

### `prompt_onboarding_mentor_baseline_v1`

Type:

- feedback

Used for:

- first-run baseline;
- privacy explanation;
- first speaking win;
- graduation-path preview.

### `prompt_profe_micro_explanation_v1`

Type:

- feedback

Used for:

- short explanation;
- one target correction;
- retry instruction.

### `prompt_coach_post_session_feedback_v1`

Type:

- feedback

Used for:

- quick win;
- one must-fix;
- pronunciation focus;
- register note;
- next retry.

### `prompt_pronunciation_coach_a1_v1`

Type:

- pronunciation_coach

Used for:

- intelligibility coaching;
- stress/rhythm feedback;
- retry delta;
- no overclaimed phoneme certainty.

### `prompt_roleplay_partner_constrained_a1_v1`

Type:

- roleplay

Used for:

- constrained roleplay from scenario cards;
- task success feedback;
- register/repair feedback.

### `prompt_safety_register_validator_v1`

Type:

- safety_validator

Used for:

- checking register fit;
- slang safety;
- safe alternative;
- human-review trigger.

### `prompt_drift_check_v1`

Type:

- drift_check

Used for:

- blocking unapproved curriculum drift;
- blocking unsafe/copyright/certification/privacy violations;
- forcing fallback or human review.

## 5. Structured output schemas

### `ai_tutor_feedback.schema.json`

Requires:

- lesson shell ID;
- tutor mode ID;
- rubric ID;
- ASR confidence policy;
- quick win;
- must-fix;
- pronunciation focus;
- register note;
- retry instruction;
- dimension scores with rationales;
- human-review flag;
- blocked public claims.

### `ai_tutor_roleplay_feedback.schema.json`

Requires:

- scenario card ID;
- task success;
- repair used;
- register fit;
- feedback payload;
- retry variant.

### `ai_tutor_safety_validation.schema.json`

Requires:

- safe-to-show flag;
- risk level;
- reasons;
- safe alternative;
- human-review requirement.

### `ai_tutor_drift_check.schema.json`

Requires:

- pass/fail;
- blocking reasons;
- warnings;
- recommended action.

Recommended actions:

- show;
- revise;
- fallback;
- human_review;
- block.

## 6. Scenario cards created

### `scenario_pre_a_first_greeting_v1`

Goal:

- learner records a safe short greeting and retries after feedback.

Stage:

- `pre_a_soundstart`

### `scenario_a1_identity_repair_v1`

Goal:

- learner introduces self, asks one basic question, and uses repair instead of freezing.

Stage:

- `a1_foundations`

### `scenario_a1_market_ordering_v1`

Goal:

- learner asks for a simple item, handles price/quantity prompt, and closes politely.

Stage:

- `a1_foundations`

### `scenario_a1_directions_transport_v1`

Goal:

- learner asks where something is, understands basic direction, and confirms destination.

Stage:

- `a1_foundations`

## 7. Safety, drift, and fallback policy

ASR low-confidence policy:

- ask learner to retry once;
- offer device/mic check if repeated;
- allow audio-only coaching if transcript unavailable;
- never use low-confidence ASR as sole failure reason.

Pronunciation limits:

- MVP feedback covers intelligibility, stress, rhythm, phrase clarity;
- phoneme-level certainty is blocked unless provider validation exists;
- no accent elimination;
- no accent shaming.

Register/slang policy:

- A-level slang is recognition-first;
- risky terms default to listener-only warnings;
- always provide safe alternative;
- human review for public claims or high-risk cultural notes.

Drift blockers:

- lesson shell not followed;
- scenario goal changed;
- unapproved/copied content style;
- official certificate claim;
- unsafe slang production;
- privacy violation;
- too many corrections;
- stage level too high.

Fallbacks:

- LLM low confidence: short coaching fallback and retry.
- ASR unavailable: audio/self-check coaching; no harsh score.
- Safety validator blocks: safe generic feedback and review queue.
- Network offline: save recording locally and run offline practice prompt if available.

## 8. Validation completed

Validation passed:

- 7 prompt templates validate against `prompt_template.schema.json`.
- 4 scenario cards validate against `scenario_card.schema.json`.
- 4 AI tutor output schemas validate as JSON Schemas.
- All 5 A1 matrix tutor modes are covered by `tutor_modes.yaml`:
  - `coach`;
  - `onboarding_mentor`;
  - `profe`;
  - `pronunciation_coach`;
  - `roleplay_partner`.

## 9. Non-goals

This artifact does not yet define:

- final model/provider selection;
- streaming API details;
- speech provider scoring calibration;
- Android UI copy;
- complete prompt text for every future unit;
- full B/C-level tutor behavior;
- human review tool UI;
- production monitoring dashboards.

Those belong to later speech validation, OpenAPI, Android state, and launch ops artifacts.

## 10. Next required artifact

Next move:

- Create `25-speech-session-validation-and-device-test-plan.md`.

Why:

- The AI tutor now has contracts.
- But speech quality, ASR confidence, mic/device behavior, latency, retry rules, and provider limits must be validated before a speaking-first MVP can be trusted.

The next artifact should define:

- STT/TTS/pronunciation provider evaluation;
- Android device/mic/noise test matrix;
- latency SLOs;
- audio capture format;
- retry/device-check rules;
- ASR confidence thresholds;
- pronunciation-feedback limits;
- fairness/accent policy;
- graduation speech evidence policy.

## 11. Bottom line

P0.5 turns the AI tutor from a concept into an enforceable behavior layer.

The tutor can now be integrated as a structured coach that follows shells, rubrics, and scenarios — not as a free-form chatbot that risks hallucinating curriculum, unsafe cultural claims, or unfair scores.

# 25 — Eternal Speak Speech Session Validation and Device Test Plan

Status: P0.6 speech validation and device test plan created  
Audience: Android, backend, AI/speech engineering, curriculum, assessment, QA, privacy/legal, launch ops  
Source docs: `04-ai-tutor-spec.md`, `05-android-backend-architecture.md`, `23-assessment-rubric-pack.md`, `24-ai-tutor-contracts-and-prompt-schemas.md`  
Scope: MVP speech provider evaluation, Android device/noise matrix, audio capture rules, latency/quality SLOs, ASR confidence/retry policy, fairness/accent policy, and graduation speech evidence policy.  
Product invariant: speech scores guide coaching; they do not become harsh gatekeepers unless validated, calibrated, auditable, and reviewable.

## 1. Purpose

This artifact completes P0.6 from the next-phase plan.

Eternal Speak is speaking-first. That means the product cannot treat speech as a cosmetic feature or let provider scores silently decide learner progress.

P0.5 defined AI tutor behavior. P0.6 defines how speech capture, recognition, pronunciation feedback, latency, device behavior, fairness, and graduation evidence must be validated before MVP/beta trust.

The goal is to make speech reliable enough for:

- daily speaking practice;
- pronunciation coaching;
- roleplay turn-taking;
- retry and repair loops;
- private portfolio evidence;
- later Core Graduation defense.

## 2. Files created

Speech validation directory:

`data/speech_validation/`

Created:

- `speech_provider_evaluation_mvp_v1.yaml`
- `android_speech_device_noise_matrix_v1.yaml`
- `speech_session_slos_mvp_v1.yaml`
- `android_audio_capture_rules_mvp_v1.yaml`
- `asr_confidence_retry_policy_mvp_v1.yaml`
- `speech_fairness_accent_policy_mvp_v1.yaml`
- `graduation_speech_evidence_policy_v1.yaml`

Total YAML artifacts:

- 7

## 3. Speech provider evaluation

File:

`data/speech_validation/speech_provider_evaluation_mvp_v1.yaml`

Provider categories to evaluate:

- streaming STT;
- final STT;
- Mexican Spanish TTS;
- pronunciation/intelligibility scoring.

Decision criteria:

- Mexican Spanish quality;
- confidence calibration;
- latency;
- privacy and retention support;
- cost control;
- Android reliability.

Important policy:

- Backend owns provider calls.
- Android app never stores STT/TTS/LLM/pronunciation provider keys.
- Provider routing depends on language/dialect, mode, tier, cost, latency, availability, and required output type.
- No provider is graduation-authoritative until validated against human review and fairness gates.

## 4. Android device/noise matrix

File:

`data/speech_validation/android_speech_device_noise_matrix_v1.yaml`

Required device classes:

- low-end Android phone;
- mid-range Android phone;
- flagship Android phone;
- Bluetooth headset mic.

Optional/additional device classes:

- Android tablet;
- wired headset.

Android version bands:

- API 26–28;
- API 29–32;
- API 33–35+.

Noise conditions:

- quiet room;
- fan/AC;
- light street/café;
- car/transit noise;
- bad-audio edge case.

Network conditions:

- good Wi-Fi;
- good LTE;
- poor/high-latency network;
- offline queue.

Required test scenarios:

- Pre-A baseline recording;
- repeat-after-me target phrase;
- A1 identity/repair roleplay;
- A1 market/ordering roleplay;
- A1 oral board clip;
- playback compare before/after.

Required capture metadata:

- device model;
- Android version;
- mic route;
- Bluetooth state;
- sample rate;
- encoding;
- duration;
- VAD segments;
- noise estimate;
- network state;
- provider route;
- ASR confidence policy.

## 5. Speech session SLOs

File:

`data/speech_validation/speech_session_slos_mvp_v1.yaml`

Latency SLOs:

- Push-to-talk short feedback:
  - p50: 2.5s
  - p95: 6s
  - hard timeout: 12s
- Streaming roleplay first partial:
  - p50: 700ms
  - p95: 1.8s
  - hard timeout: 4s
- Final STT after turn:
  - p50: 1.5s
  - p95: 5s
  - hard timeout: 10s
- Post-session pronunciation summary:
  - p50: 4s
  - p95: 12s
  - hard timeout: 25s
- TTS first audio chunk:
  - p50: 900ms
  - p95: 2.5s
  - hard timeout: 6s

Quality SLOs:

- valid structured feedback rate: 99% for non-fault sessions;
- online audio upload success: 99%;
- offline queue replay success: 98%;
- low-confidence-not-harsh-fail compliance: 100%;
- privacy/retention policy compliance: 100%.

Cost SLOs:

- speech AI cost per active speaking user per day must be defined before beta;
- provider fallback rate must be monitored and alerted above baseline.

## 6. Android audio capture rules

File:

`data/speech_validation/android_audio_capture_rules_mvp_v1.yaml`

Preferred capture:

- 16 kHz mono PCM WAV for STT/pronunciation when practical.

Android stack:

- AudioRecord for controlled recording;
- Media3 for playback;
- backend orchestrator for STT/pronunciation/TTS/LLM.

Recording policy:

- explain microphone purpose before Android permission prompt;
- visible recording indicator during capture;
- text/listening fallback if mic denied;
- do not block the whole app if mic denied;
- block only speech-dependent features.

Storage policy:

- transient by default;
- save only with explicit user portfolio action;
- app-private/encrypted local queue for pending uploads;
- delete transient local audio after processing unless saved.

Analytics policy:

- redact obvious personal/sensitive transcript data before analytics;
- never include raw audio in analytics events;
- research or sharing requires explicit opt-in.

## 7. ASR confidence and retry policy

File:

`data/speech_validation/asr_confidence_retry_policy_mvp_v1.yaml`

Confidence bands:

- High: 0.85–1.00
  - normal feedback and rubric scoring allowed with rationale.
- Medium: 0.70–0.84
  - feedback allowed with uncertainty; avoid high-stakes failure.
- Low: 0.50–0.69
  - retry prompt, device/noise hint, audio-only coaching; no harsh progression block.
- Unusable: below 0.50 or no audio
  - device check, mic-route check, text fallback; no score except audio-capture issue.

Retry rules:

- one automatic friendly retry for low confidence;
- after two low-confidence attempts, offer device/noise check;
- assessment clips with repeated low confidence trigger human review or retake;
- never use ASR confidence as the only evidence for a speaking score.

Cross-alignment:

- Matches P0.4 rubric critical failures.
- Matches P0.5 AI tutor fallback policy.

## 8. Fairness and accent policy

File:

`data/speech_validation/speech_fairness_accent_policy_mvp_v1.yaml`

Principles:

- intelligibility over accent erasure;
- Mexican-first target exposure without shaming learner accent;
- heritage speakers and English-dominant beginners both supported;
- speech differences or disability should not be mocked or automatically penalized;
- graduation evidence combines multiple signals.

Fairness slices:

- English-dominant beginner;
- heritage Spanish speaker;
- adult low pitch;
- adult high pitch;
- quiet mic;
- Bluetooth mic;
- noisy environment;
- slow speaker;
- fast speaker;
- optional self-reported speech disfluency/stutter slice.

Metrics:

- false-fail rate by slice;
- false-pass rate by slice;
- retry rate by slice;
- human-review disagreement by slice;
- learner-reported fairness;
- accent-shaming incidents: zero tolerance.

Blocked claims:

- native-likeness score;
- accent-origin detection;
- phoneme-level certainty without validation;
- pronunciation leaderboard ranking by accent.

## 9. Graduation speech evidence policy

File:

`data/speech_validation/graduation_speech_evidence_policy_v1.yaml`

Scope:

- A1 portfolio now;
- B2 Core Graduation later.

A1 portfolio minimum:

- baseline voice sample;
- A1 oral board clip;
- survival transaction clip;
- repair strategy clip;
- AI feedback summary;
- learner reflection.

B2 Core Graduation minimum:

- multi-part oral board audio;
- real-world problem scenario;
- opinion defense;
- Mexican media/message listening response;
- register-switch roleplay;
- slang/register safety defense;
- maintenance-plan reflection.

High-stakes policy:

- automated score may pre-score but cannot be sole public graduation evidence;
- low-confidence speech evidence triggers retake or human review;
- public certificate/share card requires privacy/legal wording and human review policy;
- no official CEFR/ACTFL certification claim unless externally accredited.

Evidence quality requirements:

- usable audio or documented accessible alternative;
- speaker identity/session integrity checks for final defense;
- timestamps and rubric rationale preserved;
- raw audio private by default;
- transcript preview before sharing.

## 10. MVP test execution plan

### Phase 1 — Bench validation

Goal:

- Compare candidate providers on fixed original A1 clips and target phrases.

Inputs:

- internally authored original phrases only;
- no copied course/book/app audio/text;
- quiet and noisy samples;
- learner-accent simulation where ethically sourced/consented.

Outputs:

- provider scorecard;
- latency/cost estimates;
- confidence calibration report;
- disqualification list.

Exit criteria:

- provider choice shortlist;
- no provider used for high-stakes scoring without uncertainty reporting.

### Phase 2 — Android capture lab

Goal:

- Validate AudioRecord capture, playback, mic routing, offline queue, and metadata across required device/noise matrix.

Outputs:

- device/noise result table;
- bug list by device/mic route;
- SLO compliance report;
- offline queue replay report.

Exit criteria:

- no known blocker on required device classes;
- bad-audio edge cases trigger retries/device checks, not harsh failure.

### Phase 3 — Closed alpha speech reliability

Goal:

- Validate real learner behavior with private audio and explicit consent.

Outputs:

- retry rates;
- learner frustration points;
- false correction examples;
- ASR confidence calibration;
- feedback usefulness ratings.

Exit criteria:

- no accent-shaming incidents;
- low-confidence policy 100% compliant;
- learner feedback identifies tutor corrections as useful and understandable.

### Phase 4 — Assessment/portfolio readiness

Goal:

- Validate A1 oral-board and portfolio evidence flow before public beta.

Outputs:

- A1 board evidence audit;
- rubric/human-review disagreement sample;
- portfolio privacy and sharing QA;
- certificate/share-card blockers list.

Exit criteria:

- A1 portfolio can be created privately;
- public sharing remains opt-in;
- human review triggers work for borderline/low-confidence cases.

## 11. Go/no-go gates

Beta cannot proceed if:

- low-confidence ASR can harshly fail a learner;
- raw audio can appear in analytics events;
- mic-denied users get trapped without fallback;
- recording indicator is missing;
- provider output can create official certification claims;
- pronunciation feedback uses accent-shaming language;
- bad audio edge cases are scored as language failures;
- portfolio audio can be shared without explicit opt-in.

Core Graduation cannot proceed if:

- B2 speech evidence lacks human-review policy;
- provider confidence calibration is unproven;
- fairness gaps are unmeasured;
- final certificate wording is not legal/privacy reviewed;
- public claims imply official CEFR/ACTFL certification;
- ASR/pronunciation is the sole pass/fail source.

## 12. Validation completed

Validation passed:

- 7 speech validation YAML artifacts parse successfully.
- Required policy IDs are present.
- ASR confidence policy contains the critical phrase `never use ASR confidence as the only evidence for a speaking score`.
- Fairness policy blocks native-likeness/accent-origin/phoneme-certainty claims.
- Graduation evidence policy blocks official CEFR/ACTFL certification claims unless externally accredited.
- Audio capture policy requires transient-by-default storage and explicit save/share behavior.
- SLO policy defines latency, quality, and cost categories.

## 13. Non-goals

This artifact does not yet define:

- final provider/vendor selection;
- actual benchmark dataset files;
- implemented Android recording code;
- OpenAPI upload/session contracts;
- database tables for attempts;
- full privacy policy wording;
- human reviewer tooling;
- actual certificate/share-card copy.

Those belong to the next P0/P1 artifacts.

## 14. Next required artifact

Next move:

- Create `26-privacy-ip-legal-launch-pack.md`.

Why:

- We now have speech recording, portfolio evidence, AI tutor output, source records, and graduation claims in scope.
- Before backend/API and Android build contracts harden, the privacy/IP/legal launch rules must define what is allowed to be collected, stored, shared, licensed, claimed, reviewed, deleted, and exported.

The next artifact should define:

- privacy policy draft;
- terms draft outline;
- data inventory;
- retention schedule;
- consent copy;
- vendor/subprocessor checklist;
- source/license registry;
- originality checklist;
- certificate/claim review packet.

## 15. Bottom line

P0.6 makes the speech layer testable and honest.

Eternal Speak can be ambitious about speaking outcomes without letting unreliable ASR, device noise, provider black boxes, or accent bias become the hidden judge of learner progress.

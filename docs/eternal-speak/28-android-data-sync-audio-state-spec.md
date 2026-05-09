# 28 — Eternal Speak Android Data, Sync, Audio State Spec

Status: P1.2 Android implementation state contracts created  
Audience: Android, backend, QA, AI/speech engineering, privacy/legal, launch ops  
Source docs: `25-speech-session-validation-and-device-test-plan.md`, `26-privacy-ip-legal-launch-pack.md`, `27-openapi-and-backend-contracts.md`, `product-spec-package/05-android-backend-architecture.md`  
Scope: Room schema, sync outbox state machine, audio recording lifecycle, content pack downloader, UI/error state catalog, device support matrix.  
Product invariant: Android is offline-first for lessons/progress/review, but backend-owned for AI/STT/TTS/pronunciation providers; Android never stores provider keys and raw learner audio is transient by default unless explicitly saved or reviewed.

## 1. Purpose

P1.2 maps the OpenAPI/backend contracts into Android implementation reality.

The goal is to de-risk:

- offline-first learning and progress sync;
- audio recording reliability across real Android devices;
- consent-aware speech upload and portfolio save flows;
- content pack download integrity;
- user-visible recovery from network, provider, permission, low-confidence ASR, and privacy/legal states;
- QA coverage before beta.

## 2. Files created

Android directory:

`android/`

Created:

- `room_schema.md`
- `sync_state_machine.md`
- `audio_recording_lifecycle.md`
- `content_pack_downloader_spec.md`
- `ui_state_catalog.md`
- `device_support_matrix.md`

Total P1.2 artifacts:

- 6 Android files plus this index document.

## 3. Android architecture decisions

MVP stack:

- Kotlin.
- Jetpack Compose.
- Material 3.
- Coroutines and Flow.
- ViewModel with MVI or MVVM.
- Hilt.
- Room as local source of truth.
- DataStore for settings and lightweight preferences.
- WorkManager for background sync/download jobs.
- Retrofit or Ktor + OkHttp for API.
- Kotlinx Serialization.
- Media3 for playback.
- AudioRecord for controlled recording.

Module targets:

- `:app`
- `:core:database`
- `:core:network`
- `:core:media`
- `:core:sync`
- `:core:analytics`
- `:feature:onboarding`
- `:feature:academy`
- `:feature:tutor`
- `:feature:progress`
- `:feature:portfolio`
- `:feature:settings`

## 4. Data contract summary

Room stores:

- profile/session cache without provider keys;
- consent state and terms/privacy versions;
- content packs, units, lessons, activity shells, rubrics, prompt/scenario metadata;
- progress, attempts, SRS/review queue;
- sync outbox and analytics queue;
- speech attempt metadata and transient local audio pointers;
- saved portfolio evidence metadata;
- content asset manifest and download state;
- provider route hints with no secrets.

Android does not store:

- STT/TTS/LLM/pronunciation provider keys;
- unbounded raw audio history;
- raw audio in analytics;
- questionable/unreviewed production content packs.

## 5. Required implementation invariants

- Android never calls LLM/STT/TTS/pronunciation providers directly.
- Provider keys are server-side only.
- Raw learner audio is transient by default.
- Cloud speech processing requires consent before upload.
- Portfolio save/share requires explicit consent/action.
- Human review requires scoped consent unless legal/safety exception applies.
- Model training requires explicit opt-in.
- ASR confidence is never sole speaking-score evidence.
- Low-confidence ASR triggers retry/coaching, not automatic failure.
- Official CEFR/ACTFL certification claims are blocked unless externally accredited/legal-approved.
- Source/license review is required before content pack download/activation.

## 6. Acceptance criteria

P1.2 is accepted when:

- all six Android files exist under `android/`;
- documentation index includes `28-android-data-sync-audio-state-spec.md`;
- Room schema includes content, progress, attempts, SRS, sync outbox, analytics, consent, speech attempts, portfolio evidence, provider route hints, and content asset state;
- sync state machine includes pending, uploading, pushed, acked, conflict, blocked_by_consent, failed_retryable, failed_terminal, and tombstoned/deleted states;
- audio lifecycle includes permission rationale, mic denied fallback, preflight, recording, local quality check, signed upload, cloud processing, retry/coaching, transient deletion, portfolio save, and human review;
- content downloader includes manifest fetch, source/license gate, checksum verification, atomic activation, rollback, and offline availability;
- UI state catalog maps privacy/consent, network, provider, low-confidence ASR, content, auth, and sync failures to learner-safe copy/actions;
- device matrix covers API 26–28, 29–32, 33–35+, low/mid/flagship phones, Bluetooth and wired mics, noisy conditions, poor network, offline queue, and accessibility alternatives.

## 7. Next move

P1.3 should create the Launch Go/No-Go Dashboard and Ops Runbooks:

- `29-launch-go-no-go-dashboard-and-ops-runbooks.md`
- `ops/go_no_go_dashboard.md`
- `ops/provider_outage_runbook.md`
- `ops/cost_spike_runbook.md`
- `ops/bad_ai_output_runbook.md`
- `ops/privacy_request_runbook.md`
- `ops/content_rollback_runbook.md`
- `ops/app_hotfix_runbook.md`
- `ops/support_macros.md`

P1.3 should turn the product into an operationally launchable beta system.

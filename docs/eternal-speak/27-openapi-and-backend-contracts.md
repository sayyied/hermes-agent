# 27 — Eternal Speak OpenAPI and Backend Contracts

Status: P0.8 / P1.1 OpenAPI and backend contracts created  
Audience: Android, backend, AI/speech engineering, curriculum/CMS, privacy/legal, QA, launch ops  
Source docs: `21-cms-schema-package-spec.md`, `22-mvp-a1-lesson-matrix.md`, `23-assessment-rubric-pack.md`, `24-ai-tutor-contracts-and-prompt-schemas.md`, `25-speech-session-validation-and-device-test-plan.md`, `26-privacy-ip-legal-launch-pack.md`, `product-spec-package/05-android-backend-architecture.md`  
Scope: MVP API surface, auth/session contract, signed upload/download contract, sync protocol, provider abstraction, error taxonomy, privacy/legal enforcement fields.  
Product invariant: Android never calls LLM/STT/TTS/pronunciation providers directly; backend owns provider routing, consent enforcement, retention class, source/license checks, and claim-safe graduation evidence. Provider keys stay server-side only and are never exposed to Android clients.

## 1. Purpose

This artifact completes P0.8 / P1.1 from the next-phase execution plan.

P0.7 defined the privacy/IP/legal launch controls. P0.8 turns those controls into backend/API contracts that Android and backend teams can build against.

The API layer must enforce:

- consent state before speech capture, cloud processing, portfolio save/share, human review, and optional model training;
- retention class on speech, tutor, portfolio, logs, and support objects;
- provider routing through backend only;
- source/license status before serving content packs or tutor scenarios;
- ASR confidence is never sole speaking-score evidence;
- official CEFR/ACTFL certification claims are blocked unless externally accredited and legal-approved;
- raw learner audio is transient by default unless explicitly saved or reviewed.

## 2. Files created

API directory:

`api/`

Created:

- `openapi.yaml`
- `error_codes.md`
- `auth_session_spec.md`
- `signed_upload_download_spec.md`
- `sync_protocol_spec.md`
- `provider_abstraction_spec.md`

Total P0.8/P1.1 artifacts:

- 6 API files plus this index document.

## 3. MVP backend services

Required MVP services:

- Auth/User/Profile.
- Entitlements/Billing state.
- Content pack delivery.
- Progress and sync.
- Tutor orchestration.
- Speech session orchestration.
- Signed upload/download for audio and content assets.
- Portfolio evidence.
- Graduation/certificate evidence.
- Consent and data rights/export/delete.
- Provider abstraction and routing.
- Analytics/cost event ingestion.

## 4. OpenAPI surface summary

`api/openapi.yaml` defines these MVP endpoints:

Auth/session:

- `POST /v1/auth/session`
- `POST /v1/auth/refresh`
- `POST /v1/auth/logout`

User/privacy:

- `GET /v1/me`
- `PATCH /v1/me/consents`
- `POST /v1/privacy/export`
- `POST /v1/privacy/delete-request`

Content:

- `GET /v1/content/packs`
- `GET /v1/content/packs/{pack_id}/manifest`

Sync/progress:

- `GET /v1/sync/bootstrap`
- `POST /v1/sync/push`
- `GET /v1/sync/pull`

Tutor/speech:

- `POST /v1/tutor/session`
- `POST /v1/speech/session`
- `POST /v1/uploads/signed-url`
- `POST /v1/downloads/signed-url`

Portfolio/graduation:

- `POST /v1/portfolio/evidence`
- `GET /v1/portfolio/evidence`
- `POST /v1/graduation/review-request`
- `GET /v1/graduation/status`

Provider/ops:

- `GET /v1/providers/routes`
- `POST /v1/analytics/events`

## 5. Contract-wide required fields

Every learner-generated speech/tutor/portfolio object must carry:

- `user_id`
- `client_event_id` or `session_id`
- `lesson_shell_id` or `scenario_card_id` when applicable
- `consent_state`
- `retention_class`
- `provider_route_id` when provider processing occurs
- `source_content_pack_id` where content was used
- `portfolio_saved`
- `human_review_requested`
- `deletion_eligible_at`
- `exportable`

Every content-serving object must carry:

- `content_pack_id`
- `source_license_status`
- `review_state`
- `dialect_region`
- `min_app_version`
- `checksum`

## 6. Privacy and retention enforcement

Backend must reject or downgrade requests when:

- cloud speech processing is requested without consent;
- portfolio save is requested without explicit portfolio consent;
- model-training use is requested without explicit opt-in;
- human review is requested without scoped consent unless legally/safety required;
- content pack source/license status is missing, pending, questionable, or blocked;
- certificate claim wording requests official CEFR/ACTFL certification without accreditation/legal approval.

Raw audio rule:

> Raw learner audio is transient by default and uses retention class `R0_TRANSIENT_PROCESSING` unless saved to portfolio, submitted for human review, or retained for legally approved security/support reasons.

## 7. Android implementation constraints

Android must:

- store only backend-issued access/refresh tokens and never provider keys;
- send a stable `client_event_id` for idempotent writes;
- keep offline attempts in an outbox until sync succeeds;
- request signed upload URLs before uploading audio/assets;
- tag every speech/tutor request with current consent state and lesson/scenario context;
- surface low-confidence ASR as retry/coaching, not automatic failure;
- provide export/delete entry points from account settings;
- show cloud-processing and portfolio-save consent copy before sending or saving audio.

## 8. Backend implementation constraints

Backend must:

- validate all OpenAPI request/response payloads in integration tests;
- enforce idempotency on client writes;
- use server-side provider routing only;
- keep provider credentials off Android;
- attach retention class to stored objects;
- emit deletion/export audit events;
- log provider cost/latency/result quality without storing raw audio unnecessarily;
- block unreviewed content and unsafe graduation/certificate claims.

## 9. Acceptance criteria

P0.8/P1.1 is accepted when:

- `api/openapi.yaml` parses as YAML and declares OpenAPI `3.1.0`;
- all six API/supporting files exist under `api/`;
- documentation index includes `27-openapi-and-backend-contracts.md`;
- OpenAPI includes auth, consent, content, sync, signed upload/download, tutor, speech, portfolio, graduation, provider, analytics, export, and delete request endpoints;
- schemas include `ConsentState`, `RetentionClass`, `ProviderRoute`, `SpeechSessionRequest`, `TutorSessionRequest`, `PortfolioEvidenceRequest`, `GraduationReviewRequest`, `ContentPackSummary`, `SyncPushRequest`, and `ApiError`;
- explicit guardrails appear in the contracts: raw audio transient by default, model training explicit opt-in, ASR confidence not sole evidence, official CEFR/ACTFL claims blocked unless externally accredited/legal-approved, source/license review required, provider keys server-side only.

## 10. Next move

P1.2 should create the Android Data, Sync, Audio State Spec:

- `28-android-data-sync-audio-state-spec.md`
- `android/room_schema.md`
- `android/sync_state_machine.md`
- `android/audio_recording_lifecycle.md`
- `android/content_pack_downloader_spec.md`
- `android/ui_state_catalog.md`
- `android/device_support_matrix.md`

P1.2 should map this API surface into Room tables, sync outbox states, audio lifecycle states, download states, and user-visible UI/error states.

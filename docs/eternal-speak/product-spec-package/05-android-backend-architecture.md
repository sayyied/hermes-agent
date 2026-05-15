# 05 — Android and Backend Architecture Spec

This package document inherits the full architecture direction from `../03-android-technical-architecture.md` and constrains it for the MVP build.

## MVP Architecture Decisions

- Native Android first: Kotlin + Jetpack Compose.
- Offline-first core: Room as local source of truth.
- Background sync: WorkManager.
- Audio: Media3 for playback; controlled recording layer for voice attempts.
- Backend-owned AI orchestration: app never calls LLM/STT/TTS providers directly.
- Provider abstraction from day one: STT, TTS, LLM, pronunciation, safety.
- Content packs: versioned JSON/assets with offline manifest and checksums.
- Analytics and cost monitoring from the first beta.

## Android Module Targets

- `:app`
- `:core:designsystem`
- `:core:database`
- `:core:network`
- `:core:media`
- `:core:analytics`
- `:core:sync`
- `:feature:onboarding`
- `:feature:today`
- `:feature:academy`
- `:feature:tutor`
- `:feature:missions`
- `:feature:progress`
- `:feature:portfolio`
- `:feature:billing`

## Backend Services

- Auth/User.
- Content/CMS delivery.
- Sync.
- Tutor orchestration.
- Real-time voice session broker.
- Speech/STT.
- TTS.
- Pronunciation scoring.
- Billing/entitlements.
- Analytics ingestion.
- Config/experimentation.

## Data Stores

- PostgreSQL for users/content/progress.
- Redis for rate limits/cache.
- Object storage/CDN for audio and content bundles.
- Event tables for learning analytics.
- Optional pgvector later for semantic tutor memory/content retrieval.

## Real-Time Voice Architecture Requirement

Real-time voice is a first-class MVP architecture requirement. The Android app should include a dedicated tutor voice session client, but it must not hold provider credentials or connect directly to Google/Gemini, STT, TTS, or pronunciation providers.

Required flow:

1. Android authenticates with Eternal Speak backend.
2. Android requests a backend-brokered live voice session for a lesson/scenario/mode.
3. Backend checks entitlement, consent, retention class, provider health, and session budget.
4. Backend creates/routes the provider session server-side and returns only app-safe session handles/config.
5. Android streams microphone audio through the approved app/backend channel and renders tutor audio/transcript.
6. Backend records cost, latency, safety, retention, and quality events without storing raw audio by default.
7. Backend can downgrade or stop sessions through kill switches if cost, safety, or provider health requires it.

Default provider candidate: Google/Gemini real-time voice-capable stack, plus Google STT/TTS candidates where measured quality/cost supports them. This is a candidate architecture, not provider-readiness approval.

## Offline MVP

Offline supports:

- downloaded lesson shells/content;
- audio playback;
- review queue;
- local progress;
- queued attempts;
- cached feedback history.

Offline does not promise:

- open-ended AI conversation;
- cloud STT;
- neural TTS generation;
- advanced pronunciation scoring.

## Full Reference

# Eternal Speak — Android Technical Architecture

## 1. Architecture Thesis

Eternal Speak should be an offline-first Android learning app with cloud-enhanced AI. Core lessons, review, progress, downloaded audio, and limited practice should work offline. Open-ended AI conversation, high-accuracy speech recognition, neural TTS, and advanced pronunciation scoring should use backend orchestration with strict cost, privacy, and quality controls.

## 2. Android Stack

Recommended native Android stack:

- Kotlin.
- Jetpack Compose.
- Material 3 / Material You.
- Navigation Compose.
- Coroutines and Flow.
- ViewModel with MVI or MVVM.
- Hilt for dependency injection.
- Room as local source of truth.
- DataStore for settings.
- WorkManager for sync and background jobs.
- Media3 / ExoPlayer for audio playback.
- AudioRecord for controlled recording.
- Retrofit or Ktor client with OkHttp.
- Kotlinx Serialization.
- TensorFlow Lite or ML Kit where practical for on-device helpers.
- Sentry or Firebase Crashlytics.
- PostHog/Amplitude/Firebase/Segment-style analytics.
- Remote config/experimentation via Firebase Remote Config, GrowthBook, Statsig, or similar.

## 3. Suggested Module Structure

- app.
- core:common.
- core:designsystem.
- core:database.
- core:datastore.
- core:network.
- core:media.
- core:ml.
- core:analytics.
- core:sync.
- domain.
- data.
- feature:onboarding.
- feature:home.
- feature:academy.
- feature:lesson.
- feature:practice.
- feature:tutor.
- feature:pronunciation.
- feature:missions.
- feature:progress.
- feature:portfolio.
- feature:billing.
- feature:settings.

## 4. Offline-First Data Model

Room should store:

- User profile cache.
- Course/language metadata.
- Content packs.
- Units and lessons.
- Exercises.
- Vocabulary and phrases.
- Grammar concepts.
- Pronunciation targets.
- Audio asset manifest.
- Lesson progress.
- Exercise attempts.
- Review cards and SRS queue.
- Tutor session summaries.
- Pronunciation attempt history.
- Sync outbox.
- Analytics event queue.

Core offline features:

- Browse downloaded lessons.
- Complete core exercises.
- Listen to downloaded audio.
- Record practice attempts.
- View past feedback.
- Do spaced repetition.
- Queue progress sync.
- Queue analytics.
- Use pre-generated fallback drills.

Network-required features:

- Open-ended AI conversation.
- Cloud STT.
- Cloud neural TTS not already cached.
- Advanced pronunciation scoring.
- New content pack downloads.
- Subscription verification.
- Cross-device sync.

## 5. Content Pack Architecture

Each language/dialect pack should be versioned and server-delivered.

Content pack fields:

- Language code.
- Dialect/region tag.
- Version.
- Min app version.
- Lessons.
- Exercises.
- Grammar explanations.
- Vocabulary.
- Audio manifest.
- Pronunciation target metadata.
- Tutor prompt templates.
- Assessment rubrics.
- Cultural notes.
- Checksums.

This enables future expansion to other languages without hardcoding curriculum into the app binary.

## 6. AI Tutor Pipeline

High-level flow:

1. User speaks or types.
2. App captures audio/text.
3. If speech, app preprocesses audio.
4. STT transcribes with hints from current lesson/scenario.
5. Backend tutor orchestrator loads learner state and lesson context.
6. LLM produces structured tutor response.
7. Pedagogical and safety validator checks output.
8. TTS generates response audio if needed.
9. App plays response and displays transcript/feedback.
10. Progress and learner memory update.
11. Costs and analytics recorded.

The Android app should not call LLM/STT/TTS providers directly. Use backend orchestration to protect keys, manage prompts, control cost, enforce safety, and route providers.

## 7. AI Provider Abstractions

Backend interfaces:

- SttProvider.
- TtsProvider.
- LlmProvider.
- PronunciationProvider.
- SafetyProvider.
- ContentQualityProvider.

Routing criteria:

- Language/dialect.
- Exercise mode.
- User tier.
- Cost budget.
- Latency target.
- Provider availability.
- Required phoneme-level output.

## 8. Speech-to-Text Strategy

MVP:

- Cloud STT for open conversation.
- Provider hints for expected phrases.
- Android system recognizer or text fallback for limited offline support.

Later:

- Constrained phrase recognition for lesson drills.
- On-device acoustic helpers.
- Local Whisper/Vosk only if device performance, app size, licensing, and quality are acceptable.

STT must expose confidence. Low-confidence transcripts should not trigger harsh corrections.

## 9. Pronunciation Scoring Strategy

Important principle:

- Score intelligibility and target-specific pronunciation, not accent erasure.

MVP:

- Cloud pronunciation assessment where available.
- Word-level scores if supported.
- Phoneme-level feedback only when provider accuracy is validated.
- Local audio quality checks before upload.

Local preprocessing:

- Voice activity detection.
- Silence trimming.
- Volume normalization.
- Clipping/noise detection.
- Duration comparison.
- Waveform preview.

Feedback types:

- Overall intelligibility.
- Word stress.
- Problem sounds such as r/rr, vowels, j, ñ.
- Rhythm and pacing.
- Suggested mouth/tongue tips.
- Listen-and-compare playback.
- Retry with target phrase.

## 10. Text-to-Speech Strategy

TTS is a component inside the backend-brokered live voice experience, not a substitute for real-time spoken tutoring. A feature that only renders delayed text-to-audio without turn-taking does not satisfy the real-time voice requirement.

Fixed content:

- Use professional native speaker recordings or high-quality licensed/generated audio.
- Store via CDN and local downloads.

Dynamic tutor responses:

- Cloud neural TTS with dialect/voice choices.
- Cache common responses server-side and locally.

Offline fallback:

- Android system TTS for basic availability.

Voices:

- Start with neutral Latin American voices.
- Add Mexican, Colombian, Argentine, Caribbean, Castilian voice packs.
- Let users choose tutor voice and speed.

## 11. Backend Architecture

MVP backend components:

- Auth/User service.
- Content service.
- Sync service.
- Tutor orchestration service.
- Speech service.
- Pronunciation service.
- TTS service.
- Billing/entitlement service.
- Analytics ingestion.
- Experiment/config service.
- Admin CMS.

Suggested infrastructure:

- API: Kotlin/Ktor, Node/NestJS, Python/FastAPI, or Go.
- Database: PostgreSQL.
- Cache/rate limits: Redis.
- Object storage: S3/GCS/R2.
- CDN: Cloudflare/Fastly/CloudFront.
- Queue: SQS/Pub/Sub/Cloud Tasks/Temporal depending complexity.
- Analytics warehouse: BigQuery/ClickHouse/PostHog/warehouse.
- Vector/memory: PostgreSQL + pgvector initially if semantic retrieval is needed.

Key APIs:

- GET /v1/bootstrap.
- GET /v1/content/languages.
- GET /v1/content/packs.
- POST /v1/sync/push.
- GET /v1/sync/pull.
- POST /v1/tutor/session.
- POST /v1/tutor/message.
- POST /v1/voice/session.
- POST /v1/voice/session/{id}/end.
- POST /v1/speech/stt.
- POST /v1/speech/tts.
- POST /v1/pronunciation/score.
- POST /v1/analytics/batch.
- GET /v1/config.
- GET /v1/entitlements.

## 12. Tutor Structured Output

LLM responses should be structured, not free text only.

Fields:

- reply_text.
- target_language_text.
- native_language_explanation.
- correction type.
- pronunciation targets.
- grammar concept IDs.
- vocabulary IDs.
- next action.
- difficulty delta.
- safety flags.
- assessment scores.

This supports UI rendering, analytics, and adaptive learning.

## 13. Personalization and Learner Memory

Store compact learning state:

- Current level.
- Graduation path.
- Goals and preferred scenarios.
- Mastered vocabulary.
- Weak grammar concepts.
- Pronunciation weaknesses.
- Regional preference.
- Recent tutor summary.
- Confidence trend.

Avoid storing unlimited raw conversations and raw audio by default.

## 14. Privacy and Security

Local:

- Store tokens in Android Keystore-backed storage.
- Use app-private storage for recordings.
- Delete temporary audio after scoring by default.
- Avoid raw transcripts/audio in crash logs.
- Honor data export/delete.

Cloud:

- TLS everywhere.
- Encryption at rest.
- Vendor DPAs for speech/AI providers.
- Separate consent for using data to improve models.
- Clear retention periods for raw audio.
- GDPR/CCPA compliance.
- Age-gating and child-safety policies if minors are allowed.

## 15. Cost Controls

Speech/AI cost controls:

- Free-tier quotas.
- Premium unlimited within fair-use limits.
- Pre-generated audio for fixed content.
- TTS caching.
- STT hints/constrained recognition.
- Reject silent/noisy audio before cloud calls.
- Short structured prompts.
- Summarized tutor memory.
- Smaller models for simple correction.
- Larger models only for complex open-ended tutoring.
- Provider routing by cost/quality.
- Cost dashboards by user, feature, provider, and cohort.

Track:

- STT seconds per user.
- TTS characters per user.
- LLM input/output tokens per user.
- Pronunciation score requests per user.
- Cache hit rate.
- Cost per meaningful speaking session.
- Gross margin per subscription tier.

## 16. Accessibility and UX

Required from v1:

- Dark and light mode.
- Large tap targets.
- Dynamic type/font scaling.
- Captions/transcripts for audio.
- High contrast support.
- TalkBack labels.
- Reduced motion setting.
- Offline/error states that explain what is available.
- Clear privacy controls for microphone and recordings.

## 17. Future iOS/Web Strategy

Keep backend and content model platform-neutral.

Future iOS:

- Swift, SwiftUI, AVFoundation, Core Data/SQLite, Speech framework fallback.

Future web:

- React/Next.js or SvelteKit.
- IndexedDB for offline lessons.
- WebAudio recording.
- Same backend APIs.

Consider Kotlin Multiplatform later for domain models, SRS, content parsing, sync protocol, and analytics schemas after Android stabilizes.

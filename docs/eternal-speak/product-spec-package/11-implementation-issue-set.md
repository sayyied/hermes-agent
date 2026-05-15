# 11 — Implementation-Ready Issue Set

Status: Draft issue backlog  
Scope: pre-lesson implementation work only  
Constraint: do not author detailed lessons until Phase 6

## Label System

Recommended labels:

- `area:android`
- `area:backend`
- `area:ai-tutor`
- `area:speech`
- `area:cms`
- `area:analytics`
- `area:billing`
- `area:privacy`
- `area:ux`
- `area:qa`
- `phase:0-foundations`
- `phase:1-speaking-loop`
- `phase:2-academy-cms`
- `phase:3-roleplays`
- `phase:4-progress-portfolio`
- `phase:5-beta-hardening`
- `blocked:lessons-deferred`
- `risk:ip`
- `risk:ai-cost`
- `risk:speech-quality`

## Milestone 0 — Foundations

### ES-0001 — Create Android project skeleton

Labels: `area:android`, `phase:0-foundations`

User story:

- As the product team, we need a stable native Android foundation so all future feature work lands in a clean architecture.

Acceptance criteria:

- Kotlin + Jetpack Compose project builds.
- Material 3 theme exists.
- Navigation shell exists.
- Placeholder tabs exist: Today, Academy, Tutor, Missions, Progress, Portfolio, Profile.
- CI/local build command documented.

### ES-0002 — Define Android module boundaries

Labels: `area:android`, `phase:0-foundations`

Acceptance criteria:

- Module plan exists for app, design system, database, network, media, analytics, sync, onboarding, academy, tutor, missions, progress, portfolio, billing.
- Dependency direction is documented.
- Feature modules do not depend directly on provider SDKs.

### ES-0003 — Create backend skeleton

Labels: `area:backend`, `phase:0-foundations`

Acceptance criteria:

- Backend service starts locally.
- Health endpoint exists.
- Environment config documented.
- API version prefix exists.
- Auth placeholder strategy documented.

### ES-0004 — Define provider abstraction interfaces

Labels: `area:backend`, `area:ai-tutor`, `area:speech`, `phase:0-foundations`

Acceptance criteria:

- Interfaces defined for LLM, STT, TTS, pronunciation, safety.
- Provider responses normalize into internal schemas.
- No client-side provider keys required.
- Cost metadata can be attached to each provider call.

### ES-0005 — Create content/source policy gate

Labels: `area:cms`, `risk:ip`, `phase:0-foundations`

Acceptance criteria:

- Content source status enum exists.
- Uploaded PDFs/books are marked inspiration-only unless licensed.
- CMS blocks publish when source/license status is unsafe.
- Review checklist includes no copied text, lists, examples, exercise order, audio, or PDF material.

## Milestone 1 — First Speaking Loop

### ES-0101 — Build onboarding flow

Labels: `area:android`, `area:ux`, `phase:1-speaking-loop`

Acceptance criteria:

- User selects goals: travel, family, relationships, work, culture, heritage, general fluency.
- App explains Mexican-first positioning.
- User selects current level and speaking confidence.
- User reaches first speaking prompt within target flow.

### ES-0102 — Implement microphone consent and recording

Labels: `area:android`, `area:speech`, `area:privacy`, `phase:1-speaking-loop`

Acceptance criteria:

- Microphone permission prompt explains use clearly.
- User can record, stop, replay, and discard.
- Recording is stored in app-private storage.
- Temporary recording retention behavior is documented.

### ES-0103 — Implement backend-brokered live voice and STT request flow

Labels: `area:speech`, `area:backend`, `phase:1-speaking-loop`

Acceptance criteria:

- App requests a backend-brokered live voice session handle for the speaking loop; Android never calls provider endpoints or stores provider credentials.
- App uploads/streams audio through the approved app/backend channel.
- Backend routes configured real-time voice/STT capability server-side, or returns explicit degraded/fallback behavior when live voice is unavailable.
- Response includes transcript, confidence, timing if available, provider, cost metadata.
- Low-confidence state returns a retry-friendly UX flag.

### ES-0104 — Implement structured AI tutor feedback

Labels: `area:ai-tutor`, `area:backend`, `phase:1-speaking-loop`

Acceptance criteria:

- Tutor response follows structured feedback schema.
- Includes quick win, top correction, natural Mexican alternative, retry prompt, and next practice suggestion.
- Fails safely when LLM output is invalid.
- No lesson/book-derived examples are injected unless original/licensed.

### ES-0105 — Build feedback and retry UI

Labels: `area:android`, `area:ux`, `phase:1-speaking-loop`

Acceptance criteria:

- User sees transcript and feedback.
- User can retry immediately.
- Before/after attempts are associated.
- Retry result updates session summary.

## Milestone 2 — Academy Shell and CMS

### ES-0201 — Implement content pack schema validation

Labels: `area:cms`, `area:backend`, `phase:2-academy-cms`

Acceptance criteria:

- Program/track/stage/unit/lesson-shell schema validates.
- Source/license field is required.
- Lesson shell can exist without detailed lesson copy.
- Invalid content cannot be packaged.

### ES-0202 — Render Academy shell from content pack

Labels: `area:android`, `area:cms`, `phase:2-academy-cms`

Acceptance criteria:

- Android app downloads or loads sample pack.
- Academy shows stages, units, lesson shells, and locked/unlocked states.
- Lesson shell view shows can-do objective and status without final lesson content.

### ES-0203 — Implement Room persistence for progress shell

Labels: `area:android`, `phase:2-academy-cms`

Acceptance criteria:

- User progress persists locally.
- Lesson shell status persists.
- Speaking attempt metadata persists.
- Sync status is visible in debug/logging.

### ES-0204 — Implement WorkManager sync outbox

Labels: `area:android`, `area:backend`, `phase:2-academy-cms`

Acceptance criteria:

- Attempts/progress queue offline.
- Sync retries safely.
- Idempotency key exists.
- Conflict strategy documented.

## Milestone 3 — Roleplays and Missions

### ES-0301 — Build original scenario template engine

Labels: `area:ai-tutor`, `area:backend`, `phase:3-roleplays`, `risk:ip`

Acceptance criteria:

- Roleplays are generated from original internal templates.
- Scenario parameters include goal, setting, register, difficulty, and success criteria.
- Templates have source/license status.
- No copied book/course dialogues are used.

### ES-0302 — Implement Roleplay Partner mode

Labels: `area:ai-tutor`, `area:android`, `phase:3-roleplays`

Acceptance criteria:

- User can select a roleplay category.
- Tutor plays role and adapts to user response.
- Session ends with task completion feedback.
- Retry/harder/easier options exist.

### ES-0303 — Create Mexican-first mission map prototype

Labels: `area:ux`, `area:android`, `phase:3-roleplays`

Acceptance criteria:

- Map or journey UI starts in Mexico.
- City/stamp metaphor is visible.
- Missions can unlock by stage/progress.
- No detailed city lesson content is generated yet.

## Milestone 4 — Progress, Portfolio, Graduation Preview

### ES-0401 — Build progress dashboard

Labels: `area:android`, `area:ux`, `phase:4-progress-portfolio`

Acceptance criteria:

- Shows current stage, speaking minutes, attempts, review due, graduation percentage placeholder.
- Shows skill radar categories: speaking, listening, pronunciation, grammar, vocabulary, culture/register.
- Makes clear that detailed scores are formative unless capstone-approved.

### ES-0402 — Build private portfolio artifact storage

Labels: `area:android`, `area:privacy`, `phase:4-progress-portfolio`

Acceptance criteria:

- Baseline and milestone recordings can be saved privately.
- User can delete artifacts.
- Sharing is off by default.
- Portfolio metadata includes date, mode, rubric summary, privacy status.

### ES-0403 — Build graduation preview

Labels: `area:ux`, `area:android`, `phase:4-progress-portfolio`

Acceptance criteria:

- App shows Core Graduation requirements.
- Alumni Mastery is presented as optional continuation.
- No official CEFR/ACTFL claim is made.
- User can see what remains without needing detailed lesson catalog.

## Milestone 5 — Monetization and Beta Hardening

### ES-0501 — Implement entitlement model

Labels: `area:billing`, `area:backend`, `phase:5-beta-hardening`

Acceptance criteria:

- Free/Premium/Premium Plus capabilities are represented server-side.
- AI quotas are tied to entitlements.
- App handles entitlement refresh.

### ES-0502 — Implement AI cost dashboard inputs

Labels: `area:analytics`, `area:backend`, `risk:ai-cost`, `phase:5-beta-hardening`

Acceptance criteria:

- Each LLM/STT/TTS/pronunciation call records provider, tokens/seconds/chars, estimated cost, user/session ID, feature.
- Cost per speaking session can be computed.
- Free-tier abuse can be detected.

### ES-0503 — Privacy deletion/export workflow

Labels: `area:privacy`, `area:backend`, `area:android`, `phase:5-beta-hardening`

Acceptance criteria:

- User can request data deletion.
- Voice portfolio deletion is supported.
- Backend deletion/export behavior is documented.
- Third-party provider retention caveats are documented in privacy policy.

## Phase 6 — Lessons Package Placeholder

Do not open detailed lesson-content issues until specs above are accepted.

Phase 6 first issue should be:

### ES-0601 — Design first 30 lesson shells, not final copy

Labels: `blocked:lessons-deferred`, `area:cms`, `risk:ip`

Acceptance criteria:

- Uses approved lesson matrix.
- Creates shells only: can-do objectives, grammar/vocab/pronunciation targets, speaking/listening specs, review needs, source/license status.
- Draws inspiration from LearnCraft and the two books at category/style level only.
- Does not copy text, examples, lists, exercises, or sequencing.

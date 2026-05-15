# 13 — Full Feature Roadmap and Kanban Scope Map

Status: canonical implementation companion  
Scope: full Eternal Speak feature completion before APK/device/beta/launch claims  
Rule: Kanban is orchestration state only. Sprint cards must be created from this product-spec package and the live repo/board, not from memory or board labels alone.

## Purpose

This document consolidates the full-feature scope that is spread across the PRD, MVP gates, UX/navigation, AI tutor, Android/backend architecture, CMS/content model, assessment, monetization, backlog, implementation issues, and analytics/QA docs.

When creating Kanban sprint cards, use this roadmap to avoid under-carding product work or mistaking scaffold/validator work for feature completion.

## Feature-complete definition

“All features complete” means the documented MVP/full-build product surfaces exist in the app/backend/docs with verified local/product evidence, while honestly preserving external readiness boundaries.

Feature-complete does not mean:

- public launch ready;
- beta ready;
- device-lab validated;
- provider-readiness approved;
- real learner outcome proven;
- legal/privacy/accreditation approved;
- payment provider production-approved;
- official CEFR/ACTFL certification authorized.

Those remain release gates after feature completion.

## Non-negotiable product invariants

- Real-time backend-brokered live voice is a core MVP product feature, not an optional enhancement and not a text-chat/TTS substitute.
- Android never calls LLM/STT/TTS/pronunciation providers directly and never stores provider credentials.
- TTS is one component inside the live voice stack; delayed text-to-audio alone does not satisfy live spoken tutoring.
- Cost control must be solved through backend routing, quotas, session limits, caching, and tier design, not by downgrading the core product into a non-real-time chatbot.
- Raw learner audio is transient by default unless explicit scoped retention consent exists.
- Analytics must avoid raw audio, full transcripts, exact personal statements, private URLs, and personally identifying fields by default.
- Content must be original, licensed, or properly reviewed; LearnCraft/books/uploads may inform category-level inspiration only.
- Graduation is honest and non-accredited unless separately reviewed; no official CEFR/ACTFL or guaranteed native/C2 fluency claims.
- ASR confidence is never the sole graduation/scoring evidence.

## Canonical feature groups

### 0. Foundations

Canonical issues:

- ES-0001 — Android project skeleton
- ES-0002 — Android module boundaries
- ES-0003 — backend skeleton
- ES-0004 — provider abstraction interfaces
- ES-0005 — content/source policy gate

Feature evidence:

- Android app builds and navigates.
- Backend starts locally with health/version routes.
- Provider abstractions exist for LLM, STT, TTS, pronunciation, and safety.
- Provider keys are server-side only.
- Content/source policy blocks unsafe reuse and publish states.

### 1. First Speaking Loop

Canonical issues:

- ES-0101 — onboarding flow
- ES-0102 — microphone consent and recording
- ES-0103 — backend-brokered live voice and STT request flow
- ES-0104 — structured AI tutor feedback
- ES-0105 — feedback and retry UI

Feature evidence:

- First-run flow covers goals, level/confidence, Mexican-first explanation, mic consent, baseline/first prompt, and first speaking win.
- User can record, stop, replay, discard, and retain/delete under clear privacy posture.
- Android requests backend-brokered live voice/session handles and sends audio only through approved app/backend channels.
- Backend routes configured real-time voice/STT server-side or returns explicit degraded/fallback behavior.
- Transcript/confidence/timing/provider/cost metadata can flow back to app.
- Tutor feedback is structured, schema-validated, safe on invalid output, and includes quick win, top correction, Mexican alternative, retry prompt, and next practice suggestion.
- Retry flow saves safe metadata and analytics without raw audio/full transcript analytics by default.

### 2. Academy Shell and CMS

Canonical issues:

- ES-0201 — content pack schema validation
- ES-0202 — Academy shell rendering from content pack
- ES-0203 — Room persistence for progress shell
- ES-0204 — WorkManager/sync outbox

Feature evidence:

- Program/track/stage/unit/lesson-shell schema validates.
- Source/license/review status is required and publish-blocking when unsafe.
- Lesson shells can exist without final detailed lesson copy.
- Android loads/renders sample content pack stages, units, lesson shells, lock/unlock states, can-do objective, and status.
- Local progress, lesson shell status, attempt metadata, review/debug sync state, and outbox metadata persist locally.
- Offline sync outbox queues attempts/progress with idempotency keys, retry states, conflict strategy, and safe debug output.

### 3. Roleplays and Missions

Canonical issues:

- ES-0301 — original scenario template engine
- ES-0302 — Roleplay Partner mode
- ES-0303 — Mexican-first mission map prototype

Feature evidence:

- Scenario templates are original internal templates, not copied dialogues/scripts/sequences.
- Scenario parameters include goal, setting, register, difficulty, success criteria, safety boundaries, and source/license posture.
- User can choose roleplay category and difficulty.
- Roleplay Partner supports backend-brokered live voice turn-taking where the learning value depends on conversation, with degraded fallback only when provider/network state requires it.
- Tutor adapts to learner response while preserving objective, role, register, and realistic friction.
- Session ends with task-completion feedback, naturalness/register critique, retry/easier/harder variants, and safe analytics.
- Mexican-first mission map/city/stamp metaphor is visible and missions unlock by stage/progress.

### 4. Progress, Portfolio, Graduation Preview

Canonical issues:

- ES-0401 — progress dashboard
- ES-0402 — private portfolio artifact storage
- ES-0403 — graduation preview

Feature evidence:

- Dashboard shows current stage, speaking minutes, attempts, review due, graduation percentage placeholder, and skill radar categories.
- Progress surfaces include pronunciation trend, confidence trend, can-do statements, error patterns, and graduation readiness.
- Portfolio stores baseline/milestone recordings and roleplay/capstone artifacts privately by default.
- User can delete artifacts and control sharing.
- Share cards exclude private audio by default.
- Graduation preview shows Core Graduation requirements, remaining work, capstone path, certificate preview, and Alumni Mastery as optional continuation.
- Certificate wording remains safe and non-accredited.

### 5. Monetization and Beta Hardening

Canonical issues:

- ES-0501 — entitlement model
- ES-0502 — AI cost dashboard inputs
- ES-0503 — privacy deletion/export workflow

Feature evidence:

- Free/Premium/Premium Plus capabilities are represented server-side and in-app.
- AI quotas tie to entitlements without blocking the first speaking win.
- Entitlement refresh and no-charge/paywall foundation behave reliably in local/full-build mode.
- Each LLM/STT/TTS/pronunciation call can record provider, model, tokens/seconds/chars, estimated cost, user/session hash, feature, cache hit, and tutor mode.
- Cost per speaking session and free-tier abuse signals can be computed.
- Privacy deletion/export workflow covers user data, voice portfolio deletion, backend/export behavior, and provider retention caveats.
- Support/feedback channel and beta feedback loop exist before beta claims.

### 6. Lessons Package / First 30 Shells

Canonical issue:

- ES-0601 — first 30 lesson shells, not final copy

Feature evidence:

- First 30 lesson shells are designed from the approved lesson matrix.
- Shells include can-do objectives, grammar/vocab/pronunciation targets, listening/speaking specs, review needs, Android feature dependencies, accessibility requirements, source/license status, and reviewer roles.
- Shells draw only category/style inspiration from LearnCraft/books and do not copy text, examples, vocabulary lists, exercises, audio, art, screenshots, prompts, jokes, story beats, or sequencing.
- Detailed lesson scripts/dialogues/exercises/SRS cards/audio scripts remain deferred until CMS/review gates are approved.

### 7. Cross-cutting tutor, voice, memory, analytics, accessibility, and release-gate coherence

These requirements appear across multiple docs and must be verified before claiming feature completion.

Feature evidence:

- Core tutor modes have product surfaces and backend-compatible contracts: Profe, Conversation Coach, Roleplay Partner, Pronunciation Coach, Examinador basics, and Compadre/Comadre where in MVP scope.
- Live voice is wired as a backend-brokered spoken interaction path for core tutor modes; fallback modes are labeled degraded, not target experience.
- Learner memory basics store goal, level/path, preferred mode/correction style, confidence, recurring grammar/pronunciation issues, completed roleplay categories, graduation evidence, saved portfolio items, and privacy settings.
- Learner can view/reset/delete memory-relevant data where required by privacy docs.
- Analytics taxonomy covers onboarding, speaking loop, tutor, roleplay/missions, Academy/CMS, progress/portfolio/graduation, monetization, and AI cost events.
- Accessibility basics include TalkBack labels, high contrast, large tap targets, dynamic text, reduced motion, captions/transcripts, and clear mic/privacy status.
- Release gates remain explicit: prototype, alpha, private beta, and public MVP are not collapsed into feature-complete.

## Recommended full-build sprint sequence

Use this sequence unless newer docs intentionally supersede it:

1. FULL-S5 — First Speaking Loop: ES-0101..ES-0105.
2. FULL-S6 — Academy Shell and CMS: ES-0201..ES-0204.
3. FULL-S7 — Roleplays and Missions: ES-0301..ES-0303 plus live roleplay voice/product evidence.
4. FULL-S8 — Progress, Portfolio, Graduation Preview: ES-0401..ES-0403.
5. FULL-S9 — Monetization and Beta Hardening: ES-0501..ES-0503 plus support/feedback/cost/privacy gates.
6. FULL-S10 — Lessons Package: ES-0601 first 30 lesson shells only.
7. FULL-S11 — Cross-Wiki feature-complete coherence gate: tutor modes, live voice, memory, analytics, accessibility, privacy, release-gate honesty, docs, and stale-claim cleanup.

Each sprint should use product-flow cards:

- 3–6 product capability cards for user-visible/product-meaningful slices.
- 1 cumulative integration/evidence card.
- 1 Adila closeout review gate.
- Revision/re-review cards only when Adila returns REVISE or a worker/blocker requires durable remediation.

## Kanban creation checklist

Before creating sprint cards:

1. Inspect this file plus the relevant detailed docs for the target feature group.
2. Inspect the live Kanban board for existing active/done/revision cards.
3. Inspect the repo state and current HEAD.
4. Create cards from documented feature evidence, not from memory.
5. Keep implementation worktrees outside the repo validation root when possible.
6. Gate integration through Adila before promotion.
7. Report product-feature completion separately from board/card completion and release readiness.

# 09 — Build Backlog and Phases

## Phase 0 — Foundations

Epics:

- product repo/app scaffold;
- Android architecture skeleton;
- backend skeleton;
- analytics taxonomy;
- content schema draft;
- AI provider abstraction;
- privacy/IP policy.

Acceptance:

- app builds;
- basic navigation works;
- backend healthcheck;
- content shell can render;
- no production content copied from sources.

## Phase 1 — First Speaking Loop

Epics:

- onboarding;
- mic permission;
- record/playback;
- backend-brokered real-time voice session flow for core tutor modes;
- STT integration;
- tutor structured response;
- feedback UI;
- retry flow.

Acceptance:

- user records Spanish attempt;
- backend-brokered live voice path exists for the speaking loop, with clear fallback/degraded behavior;
- transcript/feedback returns;
- retry is saved;
- event analytics recorded.

## Phase 2 — Academy Shell and CMS

Epics:

- stage/unit/lesson shell rendering;
- content pack manifest;
- Room persistence;
- WorkManager sync;
- review queue;
- source/license metadata.

Acceptance:

- app can download/render sample content pack;
- offline shell works;
- CMS schema validates;
- source status visible.

## Phase 3 — Roleplays and Missions

Epics:

- scenario template engine;
- Roleplay Partner mode;
- task completion rubric;
- Mexican-first mission map;
- post-session critique.

Acceptance:

- user completes original roleplay;
- feedback includes task/naturalness/register;
- mission progress updates.

## Phase 4 — Progress, Portfolio, Graduation Preview

Epics:

- progress dashboard;
- skill radar;
- baseline/milestone recording portfolio;
- graduation map;
- certificate preview;
- share card privacy.

Acceptance:

- user can see graduation readiness;
- portfolio artifact saved privately;
- share card excludes private audio by default.

## Phase 5 — Monetization and Beta Hardening

Epics:

- billing/paywall;
- entitlement gating;
- AI quota/cost tracking;
- crash/latency monitoring;
- privacy deletion/export;
- beta feedback loop.

Acceptance:

- subscription state reliable;
- AI spend visible;
- deletion request path exists;
- beta readiness checklist passed.

## Phase 6 — Lessons Package

Deferred intentionally.

After product/CMS/AI/assessment architecture is approved, design the detailed lessons using the lesson matrix. This phase will draw inspiration from LearnCraft pedagogy and the two books at the category/style level only, without copying content.

# Eternal Speak Build-Ready Epic Backlog

Status: post-audit implementation backlog  
Purpose: convert completed docs into sequenced build epics with acceptance criteria.

## E1 — Repo/App Skeleton and CI Guardrails

Priority: P0.  
Owner: engineering.  
Outcome: implementation home exists and validates the docs/data spine.

Acceptance criteria:

- repo or app folder chosen;
- docs/source-of-truth path referenced;
- CI command parses JSON, YAML, and OpenAPI;
- CI checks required artifact list;
- CI scans banned claims and guardrail phrases;
- no provider keys committed.

## E2 — Schema/YAML/OpenAPI Validation CLI

Priority: P0.  
Owner: tooling/backend/content.  
Outcome: one command verifies data contracts.

Acceptance criteria:

- parses all JSON schemas;
- parses all YAML artifacts;
- validates sample data against schemas where schemas exist;
- validates OpenAPI 3.1.0;
- resolves OpenAPI refs;
- fails closed on missing source/license status.

## E3 — Content Pack Build and Validation Pipeline

Priority: P0.  
Owner: CMS/content/Android.  
Outcome: content packs can be built, checked, signed/hashed, and loaded safely.

Acceptance criteria:

- reads program/stage/unit/lesson matrix data;
- validates source records;
- builds content manifest;
- computes checksums;
- records min app version;
- supports rollback version;
- blocks unknown/questionable source/license status.

## E4 — Backend OpenAPI Stub and Contract Tests

Priority: P0/P1.  
Owner: backend.  
Outcome: API shape is executable before full provider integration.

Acceptance criteria:

- implements auth/session placeholders;
- implements content pack manifest route;
- implements sync bootstrap/push/pull skeleton;
- implements signed upload/download skeleton;
- implements tutor/speech session fake-provider routes;
- enforces consent and retention class checks;
- keeps provider keys server-side only;
- contract tests pass against OpenAPI.

## E5 — Android Offline Shell

Priority: P0/P1.  
Owner: Android.  
Outcome: Android app can load content, persist state, and queue sync offline.

Acceptance criteria:

- Jetpack Compose navigation shell;
- Room entities from spec;
- content pack downloader/loader;
- checksum verification;
- sync outbox states;
- offline lesson rendering;
- no direct provider SDK/key calls from Android.

## E6 — First Speaking Win Flow

Priority: P1.  
Owner: Android + backend + AI/speech.  
Outcome: learner completes first speaking session with feedback.

Acceptance criteria:

- mic permission rationale;
- mic denied fallback;
- local recording preflight;
- signed upload path;
- fake/local STT result;
- low-confidence retry/coaching state;
- tutor feedback renders;
- raw audio transient behavior verified.

## E7 — AI Tutor Mode Executor

Priority: P1.  
Owner: AI/backend.  
Outcome: tutor behavior follows registered modes, prompts, scenarios, and output schemas.

Acceptance criteria:

- tutor mode registry loaded;
- prompt templates loaded;
- scenario cards loaded;
- output schema validation;
- drift/safety validator path;
- fake provider for tests;
- real provider route behind server-side config only.

## E8 — Speech Provider Measurement Harness

Priority: P1/P2.  
Owner: AI/speech/QA.  
Outcome: provider selection uses measured latency, quality, cost, and fairness evidence.

Acceptance criteria:

- runs test audio set;
- logs latency and cost;
- measures low-confidence retry rates;
- tests noisy conditions;
- records device/mic matrix;
- blocks hard scoring gates until evidence threshold met.

## E9 — Go/No-Go Dashboard Implementation

Priority: P2.  
Owner: ops/product/engineering.  
Outcome: beta launch state is visible and cannot silently go green.

Acceptance criteria:

- dashboard states include green/yellow/red/waived/unknown;
- unknown is not green;
- launch gates map to ops docs;
- support macros linked;
- rollback owners named;
- cost/provider/privacy/content blockers visible.

## E10 — Content Production QA Board

Priority: P2.  
Owner: content ops.  
Outcome: production workflow exists before scaled content authoring.

Acceptance criteria:

- board lanes created;
- card template fields match P2.3;
- source/license status required;
- reviewer signoffs required;
- blocked status enforced;
- weekly ritual defined.

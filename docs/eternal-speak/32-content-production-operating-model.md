# 32 — Eternal Speak Content Production Operating Model

Status: P2.3 content production operating model created  
Audience: Travis, curriculum lead, content authors, Mexican Spanish reviewers, audio producers, legal/IP, QA, engineering, support  
Source docs: `product-spec-package/06-curriculum-cms-content-model.md`, `legal/source_license_registry_template.md`, `legal/content_originality_checklist.md`, `ops/content_rollback_runbook.md`, `31-competitive-market-and-financial-strategy.md`  
Scope: production roles, throughput model, cost per lesson/audio asset, contractor/IP assignment checklist, release cadence, and content QA board.  
Product invariant: Eternal Speak scales content only through original/licensed, reviewed, Mexican-first, speaking-first production. Speed cannot bypass IP, review, speech, privacy, or claim-safety gates.

## 1. Purpose

P2.3 turns the curriculum/CMS model into an operating system for producing content safely and repeatedly.

The goal is to answer:

- who authors, reviews, records, packages, and approves content;
- how many lesson/audio assets can be produced per sprint;
- what each content unit costs;
- how contractors assign IP and licensing rights;
- how content moves from idea to beta/public release;
- how QA tracks status, blockers, rollback risk, and release readiness.

## 2. Files created

Content operations directory:

`content_ops/`

Created:

- `author_reviewer_role_definitions.md`
- `throughput_model.md`
- `cost_per_lesson_audio_asset.md`
- `contractor_ip_assignment_checklist.md`
- `release_cadence.md`
- `content_qa_board.md`

Total P2.3 artifacts:

- 6 content operations files plus this master operating model.

## 3. Operating principle

Eternal Speak should not scale “more lessons” before it can reliably scale reviewed speaking outcomes.

The production unit is not a text lesson. The production unit is a reviewed, versioned content pack component with:

- original authoring;
- stable IDs;
- source/license records;
- Mexican Spanish authenticity review;
- pedagogy review;
- AI tutor/scenario review;
- speech/audio QA;
- Android/offline packaging checks;
- claim-safety review where learner-facing marketing/certificate text appears.

## 4. Production pipeline

1. Backlog selection: choose units/lesson shells from the approved curriculum plan.
2. Source record creation: document all references and block questionable materials.
3. Authoring: create original lesson content, examples, roleplays, activity copy, audio scripts, and assessment tasks.
4. Internal editorial review: clarity, completeness, app fit, and reading/listening burden.
5. Spanish pedagogy review: objectives, grammar, vocabulary, progression, assessment fit.
6. Mexican Spanish/native review: naturalness, register, slang safety, regional specificity.
7. IP/originality review: source/license status, copying risk, attribution requirements, contractor rights.
8. AI tutor/scenario review: registered tutor modes, prompt constraints, drift/safety, feedback schema fit.
9. Audio production: casting/TTS/native recording, consent/licensing, transcript alignment, loudness/format QA.
10. Android/offline packaging: manifest, checksums, asset size, min app version, rollback version.
11. QA board signoff: blockers closed, required reviewers complete, pack status green/yellow/red.
12. Release: internal, beta, staged public, or rollback as needed.

## 5. Role model

Minimum human roles before public content release:

- content lead;
- lesson author;
- Spanish pedagogy reviewer;
- Mexican Spanish/native reviewer;
- IP/originality reviewer;
- audio producer/reviewer;
- AI tutor/scenario reviewer;
- Android content QA;
- release manager.

A single person may hold multiple roles in early phases, but the same person should not be sole author and sole IP/native/pedagogy approver for public content.

## 6. Throughput thesis

Early production should optimize quality and pipeline learning, not raw volume.

Recommended sequence:

- pilot: 3–5 lessons end-to-end;
- alpha pack: 10–15 lessons;
- beta pack: 20–30 lessons plus required audio/assets;
- public content cadence: small weekly patch packs and larger monthly content packs.

Do not unlock high-volume contractor production until review cycle time, defect rate, and cost per accepted lesson are measured.

## 7. Cost thesis

Content cost must include more than writing:

- authoring;
- pedagogy review;
- native/cultural review;
- IP/originality review;
- audio script and recording/TTS work;
- QA and packaging;
- fixes/rework;
- management overhead.

The cost model in `content_ops/cost_per_lesson_audio_asset.md` is deliberately range-based until real production data exists.

## 8. Quality gates

A lesson or content pack cannot ship publicly unless:

- source records exist;
- content is original or properly licensed;
- contractor work-for-hire/license assignment is complete where relevant;
- Mexican Spanish/native review passes;
- pedagogy review passes;
- AI tutor/scenario behavior follows registered modes and reviewed scenario cards;
- speech/audio assets have consent/licensing and QA metadata;
- Android manifest/checksum/offline packaging passes;
- claim/certificate copy avoids official CEFR/ACTFL certification claims unless externally accredited/legal-approved;
- privacy/audio claims match implementation.

## 9. Acceptance criteria

P2.3 is accepted when:

- all six content operations files exist under `content_ops/`;
- documentation index includes `32-content-production-operating-model.md`;
- author/reviewer roles define responsibilities, artifacts, approval rights, and separation-of-duties guidance;
- throughput model defines pilot/alpha/beta/public cadence and measures cycle time, defect rate, review bottlenecks, and accepted output;
- cost model includes lesson, audio, review, QA, rework, and management cost buckets;
- contractor/IP checklist covers work-for-hire/license assignment, originality, source records, AI-use disclosure, voice consent, attribution, confidentiality, and prohibited source use;
- release cadence includes internal, beta, staged public, hotfix, rollback, and release freeze rules;
- QA board includes columns/statuses, required fields, blocker rules, and release gates;
- all docs preserve original/licensed content only, Mexican-first review, no official certification, no guaranteed fluency, raw audio privacy, and no copying third-party/competitor content.

## 10. Next move

The execution plan currently lists P2.3 as the last named artifact in the displayed sequence. Next recommended move is a post-P0/P1/P2 audit and implementation backlog consolidation:

- verify all 32-series docs and supporting folders are complete;
- create build-ready implementation epics from the artifact set;
- identify any missing schemas/runbooks before Android/backend execution;
- decide whether to start implementation or add P2.4 content-production data templates.

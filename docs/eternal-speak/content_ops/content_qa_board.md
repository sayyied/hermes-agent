# Eternal Speak Content QA Board

Status: P2.3 QA board spec  
Purpose: define the operational board for content production, review, release, and rollback readiness.

## 1. Board lanes

Recommended lanes:

- backlog;
- source records needed;
- authoring;
- author self-check;
- pedagogy review;
- Mexican Spanish/native review;
- IP/originality review;
- AI tutor/scenario review;
- audio production/review;
- Android packaging QA;
- fixes/rework;
- release candidate;
- beta released;
- public released;
- blocked;
- rollback required;
- archived.

## 2. Required card fields

Each card should include:

- content_entity_id;
- content_entity_type;
- content_pack_id;
- version;
- owner;
- stage/unit/lesson IDs;
- source_record_ids;
- review_state by role;
- IP/license status;
- Mexican Spanish/native status;
- audio rights status;
- AI tutor/scenario status;
- Android packaging status;
- claim-safety status;
- privacy/audio status;
- severity;
- blockers;
- target release channel;
- rollback version;
- due date;
- final approver.

## 3. Status values

Use explicit statuses:

- not_started;
- in_progress;
- waiting_on_author;
- waiting_on_reviewer;
- changes_requested;
- blocked;
- approved_internal;
- approved_beta;
- approved_public;
- released;
- rollback_required;
- archived.

Unknown is not approved.

## 4. Blocker rules

A card is blocked if:

- source/license record is missing;
- source/license status is unknown, questionable, pending, or blocked;
- originality review fails;
- native/cultural review fails;
- unsafe slang/register guidance appears;
- official certification or guarantee claim appears;
- audio consent/licensing is missing;
- Android packaging fails;
- AI tutor/scenario drifts from registered mode;
- raw learner audio/privacy copy conflicts with implementation.

## 5. Release gates

Internal alpha requires:

- stable IDs;
- source records started;
- author self-check;
- Android package smoke test.

Closed beta requires:

- pedagogy pass;
- Mexican Spanish/native pass;
- IP/originality pass;
- audio rights pass where applicable;
- AI tutor/scenario pass where applicable;
- Android packaging pass;
- support macro available.

Public release requires:

- all beta gates;
- no red blockers;
- release manager approval;
- rollback plan verified;
- claim-safety pass;
- privacy/audio copy verified.

## 6. Weekly operating ritual

Weekly review:

1. Triage blockers first.
2. Review IP/source unknowns.
3. Review native/cultural defects.
4. Review Android packaging failures.
5. Review audio production queue.
6. Confirm next release candidate.
7. Update cost and throughput metrics.
8. Archive released/obsolete cards.

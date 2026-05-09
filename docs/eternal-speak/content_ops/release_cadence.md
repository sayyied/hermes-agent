# Eternal Speak Content Release Cadence

Status: P2.3 release cadence  
Purpose: define how content moves from internal draft to public release or rollback.

## 1. Release channels

### Internal draft

Audience: team only.  
Purpose: author/reviewer iteration.  
Requirements: stable IDs, source records started, no public learner exposure.

### Internal alpha

Audience: internal testers.  
Purpose: end-to-end content/app validation.  
Requirements: pedagogy/native/IP review at least provisionally complete; Android package test passes.

### Closed beta

Audience: invited external users.  
Purpose: learner feedback and analytics.  
Requirements: all required reviews complete, privacy/consent behavior verified, support macros ready.

### Staged public

Audience: public subset.  
Purpose: safe rollout.  
Requirements: go/no-go green or explicitly waived, rollback plan ready, analytics monitored.

### Full public

Audience: all eligible users.  
Purpose: stable content release.  
Requirements: staged rollout stable, no SEV0/SEV1 blockers.

## 2. Cadence

Recommended cadence:

- weekly patch releases for fixes and safe small additions;
- monthly content packs for new units and scenarios;
- quarterly graduation/capstone calibration review;
- immediate hotfix/rollback for SEV0/SEV1 content risk.

## 3. Release freeze rules

Freeze release when:

- IP/source status is blocked/questionable/pending for included assets;
- native reviewer flags serious cultural/slang issue;
- official CEFR/ACTFL certification claim appears without accreditation/legal approval;
- speech/audio consent or licensing is missing;
- Android manifest/checksum/offline rollback test fails;
- privacy/audio copy does not match implementation;
- bad AI output is reproducible in included scenario/prompt.

## 4. Rollback readiness

Every public content pack must include:

- previous safe version;
- rollback flag/server-side block path;
- manifest/cache invalidation plan;
- support macro;
- affected lesson_shell_ids/assets/scenarios/rubrics;
- progress preservation check;
- offline blocked-pack reactivation prevention.

## 5. Release checklist

Before release:

- QA board has no red blockers;
- all required role signoffs complete;
- source/license records complete;
- content originality checklist complete;
- audio rights complete;
- Android packaging passes;
- support macro prepared;
- analytics/cost monitoring enabled;
- rollback owner named.

# Eternal Speak Author and Reviewer Role Definitions

Status: P2.3 role model  
Purpose: define who creates, reviews, approves, and blocks content.

## 1. Separation-of-duties rule

For public release, one person may not be the sole author and sole approver for pedagogy, Mexican Spanish authenticity, and IP/originality. Early team members may cover multiple roles, but at least one independent review pass must exist before beta and public release.

## 2. Core roles

### Content Lead

Responsibilities:

- selects content backlog;
- owns lesson-pack scope;
- resolves reviewer conflicts;
- ensures source/license records exist;
- accepts final release readiness.

Artifacts:

- content pack brief;
- release manifest notes;
- QA board status;
- blocker decisions.

Approval rights:

- can approve internal alpha after required checks;
- cannot override legal/IP block without legal review.

### Lesson Author

Responsibilities:

- writes original lesson content, examples, activity copy, roleplays, scripts, and assessment tasks;
- links stable IDs and source records;
- avoids copying third-party text, examples, lists, sequence, exercises, or UI/brand language.

Artifacts:

- lesson content draft;
- audio script draft;
- activity payloads;
- source notes;
- author self-check.

Approval rights:

- can submit to review;
- cannot approve own public content alone.

### Spanish Pedagogy Reviewer

Responsibilities:

- validates can-do objective, grammar, vocabulary, progression, assessment, and mastery threshold;
- checks CEFR-aligned/ACTFL-informed framing without implying official certification.

Artifacts:

- pedagogy review task;
- correction notes;
- pass/block decision.

Approval rights:

- can block pedagogically weak content.

### Mexican Spanish / Native Reviewer

Responsibilities:

- checks natural Mexican Spanish usage, register, politeness, slang risk, cultural specificity, and regional caveats;
- prevents “all Mexico/Latin America speaks this way” overgeneralization.

Artifacts:

- native review checklist;
- slang/register risk notes;
- pronunciation/audio notes.

Approval rights:

- can block unnatural, unsafe, or overgeneralized content.

### IP / Originality Reviewer

Responsibilities:

- validates source/license registry;
- checks contractor rights;
- flags copied or too-close third-party/competitor material;
- confirms original or properly licensed content only.

Artifacts:

- source/license approval;
- originality checklist;
- attribution requirements;
- blocked source notes.

Approval rights:

- can block release for IP risk.

### AI Tutor / Scenario Reviewer

Responsibilities:

- confirms tutor mode is registered;
- validates prompt/scenario behavior against contracts;
- blocks off-curriculum improvisation, unsafe claims, and unreviewed cultural guidance.

Artifacts:

- scenario review;
- prompt validation notes;
- drift/safety notes.

Approval rights:

- can block content that produces unsafe or off-contract AI behavior.

### Audio Producer / Audio Reviewer

Responsibilities:

- records or generates licensed audio;
- stores speaker/TTS consent and usage rights;
- checks transcript alignment, loudness, duration, region, and format.

Artifacts:

- audio asset metadata;
- voice consent/license record;
- transcript alignment check;
- QA pass/fail.

Approval rights:

- can block unusable or unlicensed audio assets.

### Android Content QA

Responsibilities:

- validates manifest, checksum, asset size, offline packaging, min app version, rollback version, and low-end device behavior.

Artifacts:

- content pack QA report;
- Android cache/offline test notes;
- rollback validation.

Approval rights:

- can block broken content packs.

### Release Manager

Responsibilities:

- moves packs through internal, beta, staged public, hotfix, and rollback releases;
- checks go/no-go dashboard;
- coordinates support macros and rollback readiness.

Artifacts:

- release checklist;
- staged rollout notes;
- rollback decision log.

Approval rights:

- can pause, stage, or rollback release.

## 3. Public-release minimum signoffs

Required before public release:

- content lead;
- Spanish pedagogy reviewer;
- Mexican Spanish/native reviewer;
- IP/originality reviewer;
- audio reviewer for audio assets;
- AI tutor/scenario reviewer for tutor-driven tasks;
- Android content QA;
- release manager.

# Eternal Speak Retention Schedule

Status: MVP draft; must match implemented backend, Android local storage, vendors, and legal requirements.

## 1. Retention principles

- Raw audio is transient by default.
- Keep the minimum data needed for learning, safety, billing, reliability, support, and legal obligations.
- Separate raw content from derived learning signals.
- Make saved portfolio evidence learner-controlled.
- Model training, research use, and public sharing require explicit opt-in.
- Deletion/export must be testable before beta.

## 2. Retention classes

### R0 — transient processing

Applies to:

- raw speech audio for normal speech sessions;
- temporary provider payloads;
- streaming buffers;
- temporary TTS/STT intermediates.

Default retention:

- delete after processing as soon as technically feasible;
- operational target: minutes to hours, not days;
- hard maximum must be set before beta.

### R1 — short operational diagnostics

Applies to:

- provider latency/error logs;
- failed upload diagnostics;
- crash-linked speech metadata without raw audio;
- redacted tutor/speech error traces.

Default retention:

- limited operational window, e.g. 7–30 days pending legal/ops review.

### R2 — learning progress

Applies to:

- lesson progress;
- mastery state;
- SRS state;
- rubric outcomes;
- gate status.

Default retention:

- account lifetime or until deletion request, subject to legal exceptions.

### R3 — saved portfolio evidence

Applies to:

- learner-saved audio clips;
- learner-saved transcripts;
- portfolio reflections;
- graduation evidence.

Default retention:

- account lifetime or until learner deletes item/account;
- explicit save required;
- share/export controls required.

### R4 — support/human review

Applies to:

- support tickets;
- learner-submitted audio/screenshots;
- human assessment notes;
- privacy request records.

Default retention:

- support/legal window set by counsel;
- minimize attachments;
- scoped reviewer access.

### R5 — billing/legal/security

Applies to:

- payment entitlement records;
- fraud/security logs;
- legal notices;
- dispute records.

Default retention:

- legal/tax/security requirement period.

## 3. Android local retention

Android must:

- delete transient recordings after successful upload/processing unless saved;
- clearly mark queued offline audio as pending cloud processing;
- let learners delete saved portfolio clips;
- avoid storing provider keys;
- encrypt or platform-protect sensitive local records where feasible;
- clear caches on logout/account deletion according to policy.

## 4. Provider retention controls

Before launch, each provider must document:

- whether it stores submitted audio/text;
- whether it trains models by default;
- whether data retention can be disabled or shortened;
- deletion request path;
- region controls if any;
- subprocessor list;
- DPA/security terms.

## 5. Required verification

Before beta:

- automated deletion job exists for R0/R1;
- saved portfolio clips are not deleted by transient cleanup;
- account deletion removes or anonymizes user data according to policy;
- export includes saved portfolio and progress where applicable;
- provider retention settings match the policy;
- support macros do not encourage unnecessary audio collection.

# Eternal Speak Data Inventory

Status: MVP draft; must be reconciled with actual Android/backend schemas and vendors before launch.

## 1. Inventory rules

Every data element must have:

- owner/team;
- system of record;
- purpose;
- consent/legal basis;
- retention class;
- processor/subprocessor path;
- export/delete behavior;
- security level;
- product surface where collected.

## 2. Data classes

### Account identity

Examples:

- user_id;
- display_name;
- email/phone/login identifier;
- authentication tokens/session IDs;
- subscription entitlement.

Purpose: account access, sync, support, billing entitlement.  
Retention: account lifetime plus legal/security exceptions.  
Export/delete: included in account export/delete where applicable.

### Learning progress

Examples:

- track_id;
- stage_id;
- unit_id;
- lesson_shell_id;
- activity attempts;
- SRS state;
- streak/goal state if implemented;
- gate pass/fail/in_review status.

Purpose: personalization, progress, graduation evidence.  
Retention: account lifetime unless deleted/exported.  
Export/delete: included in learning export/delete.

### AI tutor interactions

Examples:

- prompt_template_id;
- scenario_card_id;
- tutor_mode_id;
- learner message;
- tutor response;
- safety validation result;
- drift check result;
- fallback route.

Purpose: provide tutor interaction, safety, quality, debugging.  
Retention: minimize; separate raw conversation retention from derived learning signals.  
Export/delete: include in export/delete if retained.

### Speech session raw audio

Examples:

- raw_audio_object;
- recording duration;
- sample rate;
- mic route;
- noise estimate;
- VAD segments.

Purpose: STT, pronunciation feedback, roleplay turn-taking, portfolio if saved.  
Retention: transient by default.  
Explicit consent required for: portfolio save, share, human review, research/model training.  
Export/delete: saved portfolio clips exportable/deletable.

### Speech derived signals

Examples:

- transcript;
- ASR confidence;
- pronunciation/intelligibility score;
- stress/rhythm/phrase clarity feedback;
- retry reason;
- human-review flag.

Purpose: coaching, feedback, assessment evidence.  
Retention: shorter than progress unless saved as portfolio evidence.  
Guardrail: ASR confidence is never sole speaking-score evidence.

### Device, diagnostics, analytics

Examples:

- device_model;
- Android version;
- app version;
- crash trace;
- network type;
- provider latency;
- cost events;
- session success/failure.

Purpose: reliability, QA, cost control, support, analytics.  
Retention: operationally limited.  
Export/delete: aggregate analytics may be non-identifying; identifiable diagnostics should delete/export where required.

### Payment/subscription data

Examples:

- app store/customer entitlement ID;
- transaction status;
- plan;
- renewal/cancellation state.

Purpose: subscription access and support.  
Retention: legal/tax/payment requirements.  
Processor: payment platform, e.g. Google Play Billing or payment processor.

### Support and human review

Examples:

- support ticket;
- user-provided screenshots/audio;
- human reviewer notes;
- privacy/delete/export requests;
- escalation tags.

Purpose: user support, assessment review, legal/privacy handling.  
Retention: policy-specific; minimize sensitive attachments.  
Consent: scoped consent for human review unless required for safety/legal/security.

## 3. Required backend tags

Every stored speech/tutor object should carry:

- user_id;
- session_id;
- lesson_shell_id or scenario_card_id;
- consent_state;
- retention_class;
- provider_route;
- source_content_pack_id;
- review_state;
- portfolio_saved flag;
- human_review flag;
- deletion_eligible_at timestamp;
- exportable flag.

## 4. Open mapping tasks

- Map each data class to actual OpenAPI schemas in P1.1.
- Map each local Android store to Room/Datastore/cache specs in P1.2.
- Map each vendor path to `vendor_subprocessor_checklist.md`.
- Map each retention class to executable deletion jobs.

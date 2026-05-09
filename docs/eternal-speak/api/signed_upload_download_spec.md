# Eternal Speak Signed Upload and Download Spec

Status: MVP contract  
Scope: signed URLs for speech audio uploads, saved portfolio clips, content pack assets, and controlled downloads.

## 1. Why signed URLs

Android uploads learner audio and downloads content assets without receiving provider/storage credentials. Backend issues short-lived signed URLs after checking auth, consent, retention class, entitlement, and content review state.

## 2. Upload request requirements

Signed upload requests must include:

- `object_type`: `speech_audio`, `portfolio_audio`, `support_attachment`, or `content_authoring_asset`.
- `retention_class`: usually `R0_TRANSIENT_PROCESSING` for raw speech audio.
- `consent_state`: current client-known consent state.
- `lesson_shell_id` or `scenario_card_id` when applicable.
- `source_content_pack_id` when content prompted the recording.
- `checksum_sha256` if known.
- `duration_ms`, `mime_type`, and `size_bytes` when available.

## 3. Consent/retention gates

Backend must reject:

- raw speech upload requiring cloud processing when cloud speech consent is missing;
- portfolio upload/save when portfolio save consent is missing;
- human review attachment when human review consent is missing, unless legal/safety exception applies;
- model-training/research route unless explicit opt-in exists.

Raw learner audio is transient by default and should be assigned `R0_TRANSIENT_PROCESSING` unless explicitly saved or reviewed.

## 4. Download gates

Signed download requests for content assets must check:

- user entitlement;
- app version;
- content pack `review_state`;
- source/license status;
- release channel;
- asset checksum.

Signed downloads for saved portfolio clips must check:

- user ownership;
- export/delete state;
- consent/saved evidence state;
- legal hold if any.

## 5. Expiry and retry

- Upload URLs should be short-lived.
- Download URLs should be short-lived and single-purpose where feasible.
- Android should treat expired signed URLs as retryable by requesting a fresh URL.
- Duplicate upload metadata must be idempotent by `client_event_id`.

## 6. Audit events

Backend should emit audit events for:

- signed upload issued;
- upload finalized;
- transient object deleted;
- portfolio object saved/deleted/exported;
- support/human-review object accessed;
- content asset download issued.

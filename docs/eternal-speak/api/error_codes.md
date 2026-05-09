# Eternal Speak API Error Codes

Status: MVP contract  
Scope: shared Android/backend error taxonomy for OpenAPI responses.

## 1. Error envelope

Every non-2xx response uses `ApiError`:

- `code`: stable machine-readable code.
- `message`: short human-readable developer message.
- `user_message`: optional localized-safe learner-facing copy.
- `retryable`: whether Android may retry automatically.
- `request_id`: backend trace ID.
- `field_errors`: optional field-level validation errors.
- `policy_reference`: optional policy/guardrail ID.

## 2. Auth/session

- `AUTH_REQUIRED`: missing/expired access token; retry after refresh when possible.
- `AUTH_INVALID_REFRESH`: refresh token invalid; user must sign in again.
- `AUTH_DEVICE_REVOKED`: device/session revoked.
- `ENTITLEMENT_REQUIRED`: feature requires active entitlement.

## 3. Consent/privacy/legal

- `CONSENT_REQUIRED_CLOUD_SPEECH`: cloud speech processing requested without consent.
- `CONSENT_REQUIRED_PORTFOLIO_SAVE`: portfolio save requested without explicit save consent.
- `CONSENT_REQUIRED_HUMAN_REVIEW`: human review requested without scoped consent.
- `CONSENT_REQUIRED_MODEL_TRAINING`: model training or research use requires explicit opt-in.
- `PRIVACY_DELETE_PENDING`: account/delete workflow already pending.
- `PRIVACY_EXPORT_PENDING`: export workflow already pending.
- `MINOR_SCOPE_BLOCKED`: children/minors are out of initial scope unless child-specific compliance exists.

## 4. Speech/tutor/provider

- `AUDIO_UPLOAD_REQUIRED`: speech session requires a valid uploaded audio object.
- `AUDIO_TRANSIENT_EXPIRED`: transient raw audio no longer exists; learner must retry.
- `ASR_LOW_CONFIDENCE_RETRY`: low-confidence ASR result; retry/coaching path, not automatic failure.
- `PROVIDER_ROUTE_UNAVAILABLE`: selected provider route unavailable; backend may fallback.
- `PROVIDER_KEYS_SERVER_ONLY`: client attempted direct provider access or included provider secret.
- `TUTOR_MODE_NOT_REGISTERED`: requested tutor mode missing from registry.
- `TUTOR_DRIFT_BLOCKED`: generated tutor output failed drift validation.
- `SAFETY_VALIDATION_BLOCKED`: generated tutor output failed safety/register validation.

## 5. Content/IP/source licensing

- `CONTENT_PACK_NOT_FOUND`: requested pack does not exist.
- `CONTENT_PACK_VERSION_UNSUPPORTED`: app version cannot use pack.
- `SOURCE_LICENSE_REQUIRED`: content source/license metadata missing.
- `SOURCE_LICENSE_BLOCKED`: content source/license status is blocked, questionable, pending, or not approved.
- `CONTENT_REVIEW_REQUIRED`: content pack not approved for requested release channel.
- `CHECKSUM_MISMATCH`: content asset checksum failed.

## 6. Sync/idempotency

- `IDEMPOTENCY_CONFLICT`: same client event ID has conflicting payload.
- `SYNC_CURSOR_INVALID`: cursor expired or invalid; Android should bootstrap.
- `SYNC_CONFLICT`: server has newer conflicting state.
- `OFFLINE_QUEUE_REPLAY_REQUIRED`: request must be replayed through sync push.

## 7. Graduation/certificate claims

- `CLAIM_REVIEW_REQUIRED`: certificate/share claim needs review.
- `OFFICIAL_CERTIFICATION_CLAIM_BLOCKED`: official CEFR/ACTFL certification claims are blocked unless externally accredited and legal-approved.
- `GRADUATION_EVIDENCE_INSUFFICIENT`: required multi-signal evidence missing.
- `ASR_NOT_SOLE_EVIDENCE`: ASR confidence is never sole speaking-score evidence.

## 8. General

- `VALIDATION_ERROR`: request schema validation failed.
- `RATE_LIMITED`: request rate limited.
- `SERVER_ERROR`: unexpected backend error.
- `SERVICE_UNAVAILABLE`: temporary service outage.

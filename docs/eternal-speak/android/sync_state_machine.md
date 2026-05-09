# Eternal Speak Android Sync State Machine

Status: MVP sync contract  
Scope: WorkManager, Room outbox, idempotent API push/pull, consent-aware offline replay.

## 1. Core sync model

Android records local events immediately, then pushes them through `POST /v1/sync/push` or specialized endpoints when online/authenticated. Every server-write event carries `client_event_id` for idempotency.

## 2. Sync states

Required states:

- `local_only`: created locally; not yet queued.
- `pending`: ready for sync.
- `blocked_by_auth`: user must sign in or refresh token.
- `blocked_by_consent`: queued action requires consent that is missing or revoked.
- `blocked_by_entitlement`: action requires paid/active entitlement.
- `uploading_asset`: signed upload in progress.
- `pushing`: metadata/event push in progress.
- `pushed`: server accepted but local ack/update pending.
- `acked`: local and server state reconciled.
- `conflict`: server rejected due to newer/conflicting state.
- `failed_retryable`: temporary network/server/provider failure.
- `failed_terminal`: permanent validation/policy failure.
- `tombstoned`: local delete marker waiting for server ack.
- `deleted`: local state removed after ack or retention cleanup.

## 3. State transitions

Normal progress event:

`local_only -> pending -> pushing -> pushed -> acked`

Speech upload:

`local_only -> pending -> uploading_asset -> pending -> pushing -> pushed -> acked -> deleted transient audio`

Consent revoked while offline:

`pending -> blocked_by_consent -> delete transient local audio or request reconfirmation`

Portfolio save:

`local_only -> pending -> uploading_asset -> pushing -> acked`, only if portfolio save consent exists.

Conflict:

`pushing -> conflict -> user-visible resolution or server wins according to rule`

Retryable failure:

`pushing/uploading_asset -> failed_retryable -> pending after backoff`

Terminal policy failure:

`pushing -> failed_terminal`, with mapped UI copy/action.

## 4. Consent-aware replay rules

Before replaying queued events, Android must compare current consent state with queued consent snapshot.

If cloud speech consent is false:

- do not upload queued cloud speech audio;
- delete transient audio if no lawful/saved reason exists;
- show text/listening fallback.

If portfolio save consent is false:

- do not save or upload portfolio evidence;
- keep local draft only if user explicitly reconfirms.

If human review consent is false:

- do not submit clips for review;
- allow normal private practice flow.

If model training opt-in is false:

- never route events to model-training/research flags.

## 5. Idempotency rules

- `client_event_id` must be stable across retries.
- Duplicate accepted IDs are no-ops.
- Duplicate IDs with different payloads become `IDEMPOTENCY_CONFLICT`.
- Android must not regenerate event IDs during WorkManager retry.

## 6. Pull/bootstrap rules

Use `GET /v1/sync/bootstrap` for:

- first sign-in;
- invalid/expired cursor;
- major app upgrade;
- account restore;
- suspected local corruption.

Use `GET /v1/sync/pull` for regular deltas by cursor.

## 7. WorkManager constraints

Use separate workers for:

- sync push worker;
- content download worker;
- signed upload worker;
- privacy export/delete status poller;
- analytics batch worker.

Constraints:

- respect battery/network constraints for content downloads;
- allow learner-initiated speech upload to run immediately;
- retry with exponential backoff for network/provider failures;
- never retry terminal privacy/legal errors automatically.

## 8. Error mapping

- `CONSENT_REQUIRED_CLOUD_SPEECH` -> blocked_by_consent.
- `CONSENT_REQUIRED_PORTFOLIO_SAVE` -> blocked_by_consent.
- `SOURCE_LICENSE_BLOCKED` -> failed_terminal and block pack activation.
- `ASR_LOW_CONFIDENCE_RETRY` -> acked with retry/coaching UI, not failure.
- `AUTH_REQUIRED` -> blocked_by_auth then refresh.
- `SYNC_CONFLICT` -> conflict.
- `RATE_LIMITED` -> failed_retryable.

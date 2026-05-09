# Eternal Speak Sync Protocol Spec

Status: MVP contract  
Scope: offline-first Android sync, progress, attempts, portfolio metadata, consent updates, analytics queue, conflict handling.

## 1. Sync goals

- Room remains Android local source of truth for downloaded content and offline progress.
- Backend is authoritative for account, entitlement, cross-device progress, consent, portfolio evidence, and graduation status.
- Sync must be idempotent, replay-safe, and privacy-aware.

## 2. Bootstrap

`GET /v1/sync/bootstrap` returns:

- server time;
- profile;
- consent state;
- entitlements;
- active content packs;
- current progress snapshot;
- portfolio evidence metadata;
- sync cursor;
- provider route hints without provider keys.

## 3. Push model

Android pushes a batch of client events:

- lesson started/completed;
- activity attempt;
- speech attempt metadata;
- tutor session summary;
- SRS review;
- portfolio save/delete metadata;
- consent update;
- analytics event summaries.

Every event must include:

- `client_event_id`;
- `occurred_at`;
- `schema_version`;
- `event_type`;
- payload;
- optional `retention_class`;
- optional `consent_state` snapshot.

## 4. Pull model

Android pulls updates by cursor:

- progress deltas;
- content pack availability;
- entitlement changes;
- review status;
- deletion/export request state;
- provider route config hints;
- graduation status.

## 5. Conflict handling

Rules:

- `client_event_id` provides idempotency.
- Server rejects conflicting duplicate IDs with `IDEMPOTENCY_CONFLICT`.
- Progress completion is monotonic unless reset/review workflow explicitly changes it.
- Consent revocation wins over queued offline actions that require consent.
- Portfolio delete wins over stale share/review attempts.

## 6. Privacy-aware sync

If consent is revoked before offline queue replay:

- queued cloud speech uploads must not be sent;
- queued portfolio saves must be blocked or re-confirmed;
- queued model-training/research use is deleted unless explicitly re-consented;
- local transient audio should be deleted according to audio lifecycle rules.

## 7. Sync SLOs

MVP targets:

- small push batch p95 under 2s on good LTE/Wi-Fi;
- bootstrap p95 under 5s excluding content asset downloads;
- idempotent replay success 99%;
- privacy consent conflict enforcement 100%.

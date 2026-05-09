# Eternal Speak Android Content Pack Downloader Spec

Status: MVP downloader contract  
Scope: content pack manifest fetch, review/source-license gate, asset download, checksum verification, atomic activation, offline availability, rollback.

## 1. Downloader goals

- Make lessons available offline.
- Avoid shipping unreviewed/questionable-source content.
- Preserve Mexican-first content pack identity for MVP Spanish.
- Guarantee checksum-verified asset integrity.
- Support safe rollback if pack activation fails.

## 2. Content pack states

Required states:

- `not_available`
- `available_remote`
- `manifest_fetching`
- `manifest_ready`
- `blocked_source_license`
- `blocked_app_version`
- `blocked_entitlement`
- `queued_for_download`
- `downloading_assets`
- `verifying_checksums`
- `ready_to_activate`
- `active`
- `failed_retryable`
- `failed_terminal`
- `rollback_required`
- `rolled_back`
- `deleted`

## 3. Manifest gate

Before download/activation, manifest must include:

- `content_pack_id`
- `version`
- `language_code`
- `dialect_region`
- `review_state`
- `source_license_status`
- `min_app_version`
- asset list
- checksums
- lesson shell IDs

Blocked statuses:

- source/license pending;
- questionable;
- blocked;
- inspiration-only/not shippable;
- review state not approved for current channel;
- app version unsupported.

Source/license review is required before content pack activation.

## 4. Download flow

1. Fetch pack list.
2. Fetch manifest.
3. Validate review/source/license/app version/entitlement.
4. Queue asset downloads via WorkManager.
5. Request signed download URLs.
6. Download to temporary location.
7. Verify checksum.
8. Insert/update Room content tables in transaction.
9. Atomically mark pack active.
10. Remove temp files.

## 5. Atomic activation

Activation transaction must ensure:

- all required assets verified;
- content tables inserted consistently;
- old active version remains usable until new version is ready;
- progress links remain valid;
- rollback marker exists before replacing active pack.

## 6. Rollback rules

Rollback when:

- checksum fails after partial install;
- migration fails;
- pack lacks required lessons/assets;
- source/license status is revoked;
- app hotfix marks pack blocked.

Rollback must preserve:

- learner progress;
- sync outbox;
- saved portfolio evidence;
- downloaded previous safe pack if available.

## 7. Offline behavior

Offline can support:

- downloaded lesson shells/content;
- audio playback for downloaded assets;
- SRS/review;
- local progress;
- queued attempts;
- cached feedback history.

Offline does not promise:

- open-ended AI conversation;
- cloud STT;
- neural TTS not cached;
- advanced pronunciation scoring;
- new content pack downloads.

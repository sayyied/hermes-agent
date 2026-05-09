# Eternal Speak Android Room Schema

Status: MVP Room schema contract  
Scope: local source of truth for offline-first Android learning, sync, audio, portfolio, and content packs.

## 1. Schema principles

- Room is the local source of truth for downloaded content, progress, review queue, offline attempts, and cached feedback history.
- Backend is authoritative for cross-device sync, entitlements, provider routing, deletion/export, and graduation review status.
- Every local write that must sync gets a stable `client_event_id`.
- Sensitive data is minimized. Raw learner audio is transient by default.
- Provider keys are never stored in Room or bundled into Android.

## 2. Core tables

### user_profile_cache

Fields:

- `user_id` primary key
- `display_name`
- `active_track_id`
- `entitlement_state_json`
- `last_bootstrap_at`
- `sync_cursor`
- `updated_at`

### consent_state

Fields:

- `user_id` primary key
- `privacy_policy_version`
- `terms_version`
- `microphone_acknowledged`
- `cloud_speech_processing`
- `portfolio_save`
- `human_review`
- `model_training_opt_in`
- `updated_at`
- `pending_sync_client_event_id`

Invariant: model training requires explicit opt-in; queued speech actions blocked if required consent is false.

### content_pack

Fields:

- `content_pack_id` primary key
- `version`
- `language_code`
- `dialect_region`, default `es-MX` for MVP Spanish
- `release_channel`
- `review_state`
- `source_license_status`
- `min_app_version`
- `checksum`
- `download_state`
- `activated_at`

Invariant: source/license review is required before activation.

### content_asset

Fields:

- `asset_id` primary key
- `content_pack_id`
- `kind`
- `remote_url_ref`
- `local_path`
- `checksum_sha256`
- `size_bytes`
- `download_state`
- `verified_at`

### lesson_shell

Fields:

- `lesson_shell_id` primary key
- `content_pack_id`
- `stage_id`
- `unit_id`
- `sequence`
- `title`
- `can_do_objective`
- `tutor_mode_ids_json`
- `rubric_id`
- `offline_available`

### activity_shell

Fields:

- `activity_id` primary key
- `lesson_shell_id`
- `activity_type`
- `prompt_ref`
- `expected_input_mode`
- `requires_network`
- `requires_microphone`
- `rubric_id`

### progress_state

Fields:

- `progress_id` primary key
- `user_id`
- `lesson_shell_id`
- `status`: not_started, in_progress, completed, review_needed, blocked
- `mastery_score`
- `last_attempt_at`
- `updated_at`
- `pending_sync_client_event_id`

### activity_attempt

Fields:

- `attempt_id` primary key
- `client_event_id` unique
- `user_id`
- `activity_id`
- `lesson_shell_id`
- `input_mode`
- `result_state`
- `rubric_result_json`
- `asr_confidence`
- `retention_class`
- `created_at`
- `sync_state`

Invariant: ASR confidence is never sole speaking-score evidence.

### srs_review_item

Fields:

- `review_item_id` primary key
- `user_id`
- `content_pack_id`
- `prompt`
- `answer`
- `next_due_at`
- `ease_factor`
- `interval_days`
- `source_lesson_shell_id`

### tutor_session_summary

Fields:

- `tutor_session_id` primary key
- `client_event_id` unique
- `user_id`
- `lesson_shell_id`
- `scenario_card_id`
- `tutor_mode_id`
- `provider_route_id`
- `safety_validation_state`
- `drift_check_state`
- `summary_text`
- `retention_class`
- `sync_state`

### speech_attempt

Fields:

- `speech_attempt_id` primary key
- `client_event_id` unique
- `user_id`
- `lesson_shell_id`
- `scenario_card_id`
- `local_audio_path`
- `uploaded_audio_object_id`
- `mic_route`
- `duration_ms`
- `sample_rate_hz`
- `encoding`
- `noise_estimate`
- `asr_confidence`
- `retry_recommended`
- `retention_class`
- `portfolio_saved`
- `human_review_requested`
- `deletion_eligible_at`
- `sync_state`

Invariant: transient local audio must be deleted after processing unless saved/reviewed.

### portfolio_evidence

Fields:

- `evidence_id` primary key
- `client_event_id` unique
- `user_id`
- `evidence_type`
- `source_session_id`
- `lesson_shell_id`
- `rubric_result_json`
- `local_preview_path`
- `remote_object_id`
- `exportable`
- `share_enabled`
- `deletion_eligible_at`
- `sync_state`

### sync_outbox

Fields:

- `client_event_id` primary key
- `event_type`
- `payload_json`
- `retention_class`
- `consent_snapshot_json`
- `state`
- `attempt_count`
- `next_retry_at`
- `last_error_code`
- `created_at`
- `updated_at`

### analytics_event_queue

Fields:

- `client_event_id` primary key
- `event_type`
- `payload_json_redacted`
- `state`
- `created_at`

Invariant: raw audio never appears in analytics events.

### provider_route_hint

Fields:

- `provider_route_id` primary key
- `capability`
- `language_code`
- `dialect_region`
- `quality_status`
- `privacy_mode`
- `expires_at`

Invariant: route hints contain no secrets/provider keys.

## 3. Indexing requirements

Required indexes:

- `client_event_id` on all syncable event tables.
- `lesson_shell_id` on progress, attempts, speech attempts, tutor summaries.
- `sync_state` on sync outbox and syncable tables.
- `content_pack_id` on content assets and lessons.
- `next_due_at` on SRS review queue.
- `download_state` on content assets.

## 4. Migration rules

- Migrations must preserve sync outbox and consent state.
- On schema errors, never delete unsynced user attempts without explicit recovery/export path.
- Content pack tables may be cleared and re-downloaded only after preserving progress links.
- Raw transient audio may be cleaned according to retention policy, but saved portfolio evidence must not be silently lost.

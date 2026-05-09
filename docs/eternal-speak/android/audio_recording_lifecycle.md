# Eternal Speak Android Audio Recording Lifecycle

Status: MVP audio lifecycle contract  
Scope: microphone permission, AudioRecord capture, local preprocessing, signed upload, cloud speech processing, retry/coaching, portfolio save, human review, deletion.

## 1. Core rules

- Use AudioRecord for controlled recording.
- Use Media3 for playback and listen-and-compare flows.
- Preferred capture for STT/pronunciation: 16 kHz mono PCM WAV when practical.
- Raw learner audio is transient by default.
- Android never sends audio directly to STT/TTS/LLM/pronunciation providers.
- Backend owns signed uploads, provider routing, STT/pronunciation/TTS/LLM, and retention enforcement.

## 2. Lifecycle states

Required states:

- `idle`
- `permission_rationale`
- `permission_requested`
- `permission_denied_fallback`
- `preflight_check`
- `recording_countdown`
- `recording_active`
- `recording_paused`
- `recording_stopped`
- `local_quality_check`
- `needs_retry_local_quality`
- `requesting_signed_upload`
- `uploading_transient_audio`
- `cloud_processing`
- `feedback_ready`
- `low_confidence_retry_prompt`
- `portfolio_save_prompt`
- `portfolio_saved`
- `human_review_prompt`
- `human_review_submitted`
- `transient_audio_deleted`
- `failed_retryable`
- `failed_terminal`

## 3. Permission and fallback

Before Android permission prompt:

- explain microphone purpose;
- explain that non-speaking lessons remain available;
- explain cloud processing before upload, not necessarily before permission prompt.

If mic denied:

- do not block whole app;
- block only speech-dependent features;
- offer text/listening fallback, replay, reading/writing activity, or device settings link.

## 4. Local preflight and quality checks

Preflight checks:

- mic permission granted;
- mic route selected;
- available storage;
- network state if cloud processing required;
- consent state for cloud speech;
- lesson/scenario context loaded.

Local quality checks:

- duration too short/long;
- silence detected;
- clipping;
- extreme low volume;
- noise estimate;
- Bluetooth route mismatch;
- sample rate/encoding availability.

Local failures should produce coaching copy, not shame.

## 5. Upload and processing flow

Normal cloud speech flow:

1. Create speech_attempt row with `R0_TRANSIENT_PROCESSING`.
2. Record local app-private file.
3. Run local quality checks.
4. Request signed upload URL.
5. Upload transient audio to backend-controlled object storage.
6. Call `/v1/speech/session` with uploaded object ID, consent state, lesson/scenario, retention class.
7. Receive transcript, ASR confidence, feedback, retry recommendation, provider route ID, deletion eligibility.
8. Delete transient local audio after successful processing unless user explicitly saves/requests review.

## 6. ASR confidence behavior

- High confidence: normal feedback allowed.
- Medium confidence: feedback with uncertainty.
- Low confidence: retry/coaching prompt; no harsh progression block.
- Unusable: device/noise/mic route help; no speaking score.

ASR confidence is never sole speaking-score evidence.

## 7. Portfolio save and human review

Portfolio save requires explicit user action/consent.

Human review requires scoped consent unless a legal/safety exception applies.

Saved portfolio evidence uses `R3_SAVED_PORTFOLIO_EVIDENCE` and must be exportable/deletable.

Human review evidence uses `R4_SUPPORT_HUMAN_REVIEW` and must be access-controlled.

## 8. Deletion and cleanup

Android must:

- delete transient local audio after processing;
- delete failed/expired transient audio after retention window;
- preserve saved portfolio clips until user deletes/account deletion applies;
- never include raw audio in analytics;
- clear transient audio on logout if not sync-required or saved.

## 9. Accessibility alternatives

Provide accessible alternatives for learners who cannot or do not want to speak:

- typed response mode;
- listening-only comprehension;
- slower prompt playback;
- waveform-independent UI labels;
- optional human/accommodation review path for graduation evidence.

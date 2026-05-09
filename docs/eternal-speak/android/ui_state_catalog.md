# Eternal Speak Android UI State Catalog

Status: MVP UI/error state contract  
Scope: learner-visible state mapping for auth, consent, network, provider, speech, sync, content, privacy, graduation, and accessibility.

## 1. UI copy principles

- Never shame accents, speech differences, or low-confidence ASR.
- Turn errors into next best actions.
- Distinguish offline-supported from network-required features.
- Make cloud processing and portfolio save explicit.
- Keep legal/certificate claims conservative.

## 2. Consent/privacy states

`mic_permission_needed`:

- Copy: “Practice speaking out loud with feedback. Non-speaking lessons still work if you skip this.”
- Actions: Continue, Not now.

`cloud_speech_consent_needed`:

- Copy: “Speech feedback may send your recording and transcript to secure cloud processors. Raw audio is transient by default unless you save it.”
- Actions: Allow for this feature, Use text/listening fallback.

`portfolio_save_consent_needed`:

- Copy: “Save this clip to your private portfolio? You can delete saved clips later.”
- Actions: Save, Do not save.

`human_review_consent_needed`:

- Copy: “Send this selected clip for human review?”
- Actions: Send selected clip, Cancel.

`model_training_opt_in_optional`:

- Copy: “Optional: help improve Eternal Speak. Saying no will not affect your lessons.”
- Actions: No, Yes I opt in.

## 3. Speech states

`recording_ready`: prompt and record button.

`recording_active`: visible recording indicator and stop button.

`local_audio_too_quiet`: “I could barely hear that. Try moving closer or checking your mic.”

`background_noise_high`: “There’s a lot of background noise. Try again somewhere quieter or continue with text.”

`asr_low_confidence_retry`: “I’m not fully confident I heard that correctly. Try once more, or use the coaching hint.”

`asr_unusable`: “I couldn’t get a usable speech result. Let’s check your mic route or use text/listening fallback.”

Invariant: low-confidence ASR triggers retry/coaching, not automatic failure.

## 4. Network/provider states

`offline_core_available`:

- Copy: “You’re offline. Downloaded lessons, review, and saved feedback still work.”

`network_required_for_ai`:

- Copy: “This AI conversation needs the network. Keep practicing with downloaded drills for now.”

`provider_route_unavailable`:

- Copy: “Speech feedback is temporarily unavailable. Your progress is saved; try again soon.”

`provider_fallback_used`:

- Copy: “Using a backup speech route. Feedback may be simpler this time.”

## 5. Content states

`pack_downloading`: show progress, Wi-Fi hint, pause/cancel.

`pack_checksum_failed`: “The download did not verify. We’ll retry safely.”

`pack_source_license_blocked`: “This content pack is unavailable while content review is completed.”

`pack_update_ready`: show version, size, offline impact.

## 6. Sync states

`sync_pending`: “Saved on this device. Will sync when online.”

`sync_conflict`: “Your progress changed elsewhere. Review the latest version.”

`blocked_by_consent`: “This queued action needs consent before it can continue.”

`privacy_delete_pending`: “Account deletion request received. Some legal/security records may take longer.”

## 7. Graduation/certificate states

`evidence_collecting`: “Keep adding speaking evidence to your portfolio.”

`review_requested`: “Your graduation evidence is in review.”

`claim_blocked`: “This wording needs review. Eternal Speak certificates are internal unless externally accredited.”

Required copy rule: official CEFR/ACTFL certification claims are blocked unless externally accredited/legal-approved.

## 8. Accessibility states

`speech_alternative_available`: “Prefer not to speak right now? Use text, listening, or an accommodation path.”

`slow_playback_available`: offer slower playback without penalty.

`human_accommodation_review`: offer a scoped review path for final evidence where automated speech is unreliable.

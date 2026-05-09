# 12 — Analytics Events and QA Checklist

Status: Draft implementation companion  
Scope: MVP instrumentation and verification before detailed lessons

## Analytics Principles

Track actions that prove learning, trust, and graduation progress. Avoid collecting raw transcripts/audio in analytics by default.

## Event Naming Convention

Use snake_case. Include common fields:

- `event_id`
- `user_id_hash`
- `anonymous_id`
- `session_id`
- `device_id_hash`
- `app_version`
- `content_pack_version`
- `network_state`
- `entitlement_tier`
- `timestamp`

## Core Product Events

### Onboarding

- `onboarding_started`
- `goal_selected`
- `dialect_positioning_viewed`
- `microphone_permission_prompted`
- `microphone_permission_granted`
- `microphone_permission_denied`
- `placement_started`
- `placement_completed`
- `graduation_plan_created`

### Speaking Loop

- `speaking_prompt_viewed`
- `recording_started`
- `recording_completed`
- `recording_discarded`
- `stt_requested`
- `stt_completed`
- `stt_low_confidence`
- `tutor_feedback_requested`
- `tutor_feedback_received`
- `retry_started`
- `retry_completed`
- `before_after_delta_computed`

### Tutor

- `tutor_mode_selected`
- `tutor_session_started`
- `tutor_session_completed`
- `tutor_rescue_hint_used`
- `tutor_structured_output_invalid`
- `tutor_safety_filter_triggered`
- `natural_phrase_suggestion_viewed`

### Roleplay / Missions

- `roleplay_started`
- `roleplay_turn_completed`
- `roleplay_completed`
- `roleplay_abandoned`
- `roleplay_retry_selected`
- `mission_unlocked`
- `mission_completed`
- `city_stamp_awarded`

### Academy / CMS

- `content_pack_checked`
- `content_pack_downloaded`
- `content_pack_failed`
- `academy_stage_viewed`
- `lesson_shell_viewed`
- `review_item_due`
- `review_item_completed`

### Progress / Portfolio / Graduation

- `progress_dashboard_viewed`
- `portfolio_artifact_saved`
- `portfolio_artifact_deleted`
- `share_card_generated`
- `graduation_map_viewed`
- `graduation_requirement_viewed`
- `capstone_preview_viewed`

### Monetization

- `paywall_viewed`
- `trial_started`
- `subscription_started`
- `subscription_renewed`
- `subscription_cancelled`
- `entitlement_refreshed`
- `ai_quota_reached`

## AI Cost Events

- `llm_call_completed`
- `stt_call_completed`
- `tts_call_completed`
- `pronunciation_score_completed`

Common cost fields:

- `provider`
- `model`
- `input_tokens`
- `output_tokens`
- `audio_seconds`
- `tts_characters`
- `estimated_cost_usd`
- `cache_hit`
- `feature_area`
- `tutor_mode`

## Privacy Rules

Do not send by default:

- raw audio;
- full transcripts;
- exact personal statements;
- personally identifying fields;
- private portfolio URLs.

Allowed by default:

- score buckets;
- event counts;
- mode IDs;
- content IDs;
- generic error categories;
- cost metadata.

## MVP QA Checklist

### Product QA

- Mexican-first positioning is visible in onboarding.
- First speaking win happens in first session.
- Graduation map is understandable.
- Alumni Mastery is optional, not required.
- App does not imply guaranteed native/C2 fluency.

### AI Tutor QA

- Tutor feedback follows structured schema.
- Invalid LLM output fails gracefully.
- Tutor does not invent official certification claims.
- Tutor provides safe alternatives for risky slang/register.
- Tutor never uses unlicensed book/PDF content as source text.

### Speech QA

- Recording works on target Android devices.
- Low-confidence STT triggers retry/fallback.
- Pronunciation feedback is framed as guidance.
- User can replay, retry, delete.
- No raw audio appears in crash logs or analytics.

### CMS/IP QA

- Every content shell has source/license status.
- Unsafe source status blocks publish.
- Review checklist includes IP, Mexican authenticity, pedagogy, safety/register, Android QA.
- Lesson scripts remain deferred until Phase 6.

### Android QA

- App builds.
- Navigation works.
- Offline shell behavior works where promised.
- Room migrations tested once schema exists.
- WorkManager retry path works.
- Accessibility basics: TalkBack labels, contrast, captions/transcripts, font scaling.

### Backend QA

- Health endpoint works.
- Provider keys are server-side only.
- Rate limits exist.
- AI cost events emit.
- Error responses are user-safe.
- Data deletion/export plan exists before public launch.

### Monetization QA

- Entitlements map to AI quotas.
- Paywall does not block first speaking win.
- Subscription state refreshes.
- Free tier still demonstrates value.

## Beta Readiness Definition

Private beta can start when:

- first speaking loop is stable;
- analytics events fire;
- AI cost is visible;
- privacy controls exist;
- no direct copied content is present;
- lesson content remains shell-level or original sample-only;
- users can provide feedback from inside the app.

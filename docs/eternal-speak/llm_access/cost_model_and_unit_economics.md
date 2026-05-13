# Eternal Speak LLM Cost Model and Unit Economics

Status: LLM access cost model  
Purpose: prevent AI spend from silently breaking paid-user margin.

## 0. Voice-first margin principle

Real-time voice is the core product, not an optional luxury. The cost model exists to make live speaking practice economically scalable, not to remove live voice from the product.

Every paid plan should map to a voice-minute/session budget that can support margin after app-store/payment fees, provider spend, storage/bandwidth, support, and human review where applicable.

## 1. Cost drivers

Track these separately:

- real-time voice session minutes and session creation events;
- LLM input tokens;
- LLM output tokens;
- cached input tokens;
- STT audio seconds/minutes;
- TTS characters/audio seconds;
- pronunciation scoring calls;
- escalation calls;
- high-stakes review calls;
- retries caused by low confidence or bad audio;
- provider fallback route usage;
- storage/bandwidth for saved portfolio audio;
- human review labor.

## 2. Pricing source policy

Do not hardcode public pricing into Android or client apps.

Store provider prices in server-side route config and update them when vendor pricing changes.

Directional public anchors at planning time:

- Gemini 2.5 Flash-Lite: around $0.10 / 1M input tokens and $0.40 / 1M output tokens in public listings.
- Gemini 2.5 Flash: around $0.30 / 1M input tokens and $2.50 / 1M output tokens in public comparison listings.
- Other providers change frequently; verify directly before launch.

## 3. Per-session cost formula

For every AI session:

`session_cost = realtime_voice_minutes * realtime_voice_rate + input_tokens * input_rate + output_tokens * output_rate + stt_minutes * stt_rate + tts_chars * tts_rate + pronunciation_calls * pronunciation_rate + storage_bandwidth_cost + review_labor_cost`

The backend should compute estimated cost immediately after each provider call and emit a cost event.

## 4. Cost event fields

Required fields:

- event_id;
- user_id_hash or privacy-safe user bucket;
- subscription_tier;
- route_id;
- provider;
- model;
- capability;
- tutor_mode;
- lesson_shell_id;
- scenario_card_id;
- realtime_voice_session_id;
- realtime_voice_seconds;
- input_tokens;
- output_tokens;
- cached_input_tokens;
- stt_audio_seconds;
- tts_chars;
- pronunciation_calls;
- estimated_cost_usd;
- latency_ms;
- cache_hit;
- retry_count;
- fallback_used;
- validation_result;
- consent_state;
- retention_class;
- created_at.

Do not include raw audio or full transcript in cost events by default.

## 5. Margin guardrails

Alert when:

- free-user AI cost exceeds target;
- premium user monthly AI cost exceeds plan margin;
- escalation rate exceeds baseline;
- retry rate spikes;
- real-time voice minutes/session creation rate exceeds tier budget;
- dynamic TTS usage spikes;
- provider fallback route is sustained;
- one user hits suspicious cost velocity;
- average cost per first speaking win rises.

## 6. Cost reduction without quality loss

Use:

- prompt compression;
- short structured outputs;
- schema validation instead of verbose prose;
- measured live voice quotas by tier;
- cheap default route for non-live structured work;
- selective escalation;
- TTS cache;
- static/pre-generated lesson audio;
- batch jobs for non-urgent reviews;
- delayed/asynchronous feedback when real-time is unnecessary, while preserving real-time voice for core tutor conversation;
- content-pack context IDs instead of resending full docs.

Do not reduce cost by:

- bypassing safety/register validation;
- bypassing consent;
- sending raw learner data to training without opt-in;
- removing low-confidence retry/coaching;
- using ASR as sole speaking evidence;
- hiding uncertainty from learners.

## 7. Pricing and quotas connection

Before scaling paid acquisition, measure:

- AI cost per activated free user;
- AI cost per Premium Core user;
- AI cost per Premium Plus user;
- cost per completed speaking session;
- cost per retained D30 subscriber;
- cost per graduation review request;
- gross margin after app-store/payment fees and support.

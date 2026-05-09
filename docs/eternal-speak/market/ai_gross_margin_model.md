# Eternal Speak AI Gross Margin Model

Status: P2.2 planning model  
Purpose: define AI cost drivers, scenario math, margin guardrails, and measurement plan.

## 1. AI cost drivers

Primary cost drivers:

- LLM tutor calls;
- streaming/final STT minutes;
- TTS characters/audio generation;
- pronunciation/intelligibility scoring;
- safety/register/drift validators;
- retries caused by low-confidence ASR or bad audio;
- provider fallback route cost;
- saved portfolio storage and signed download bandwidth;
- human review add-ons later.

## 2. Planning scenarios

Illustrative monthly AI cost per active user:

- Free controlled: about $0.11/month.
- Premium typical: about $0.58/month.
- Premium heavy: about $1.70/month.

Illustrative gross margin impact:

- Premium typical at $12.99/month: about 95.5% before non-AI costs in simplified model.
- Premium heavy at $12.99/month: about 86.9% before non-AI costs.
- Premium heavy at $19.99/month: about 91.5% before non-AI costs.

Assumptions used:

- STT: placeholder $0.006/min.
- TTS: placeholder $0.015/1K chars.
- LLM call cost: placeholder $0.002–$0.004/call depending scenario.
- Pronunciation scoring monthly allowance: $0.02–$0.35 depending scenario.

Replace all placeholders with real provider pricing and observed usage.

## 3. Cost controls

Free tier:

- cap AI tutor turns;
- cap speech minutes;
- use short responses;
- prefer cached/static audio where possible;
- make first speaking win high value but bounded.

Premium:

- generous but finite quotas;
- fair-use policy;
- route selection by mode/latency/cost;
- cache repeated TTS/tutorial explanations;
- degrade gracefully during provider/cost spikes.

Premium Plus / Alumni:

- price for heavier AI use;
- optional human review priced separately;
- advanced media/register tasks budgeted explicitly.

## 4. Margin guardrails

Alert thresholds:

- AI cost per free active user above target;
- AI cost per premium active speaking user above target;
- retry rate causing cost increase;
- fallback provider route sustained above baseline;
- TTS chars per session spike;
- LLM tokens per tutor turn spike;
- pronunciation scoring called on low-value sessions.

Hard controls:

- daily quota per tier;
- route to cheaper validated provider;
- disable expensive mode temporarily;
- text-only fallback;
- cached TTS fallback;
- push-to-talk instead of streaming;
- delayed batch feedback for non-real-time use.

## 5. Product quality constraints

Never reduce cost by:

- bypassing safety/register/drift validation;
- sending learner voice/text to model training without explicit opt-in;
- using unreviewed providers with unknown retention;
- making ASR confidence sole speaking evidence;
- removing low-confidence retry/coaching;
- exposing provider keys to Android.

## 6. Measurement plan

Every AI call should emit privacy-safe cost events:

- provider_route_id;
- capability;
- tutor_mode;
- lesson_shell_id;
- latency;
- estimated_cost_usd;
- tokens/audio_seconds/tts_chars;
- cache_hit;
- retry_reason;
- output_validation_result;
- retention_class;
- consent state bucket.

Do not include raw audio or full transcripts in analytics by default.

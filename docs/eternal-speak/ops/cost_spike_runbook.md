# Eternal Speak AI Cost Spike Runbook

Status: MVP runbook  
Scope: LLM, STT, TTS, pronunciation scoring, provider fallback, cache, quota, abuse and runaway loops.

## 1. Triggers

Open this runbook when:

- daily AI cost exceeds threshold;
- cost per active speaking user exceeds target;
- fallback provider cost is materially higher;
- tutor retry loops spike;
- STT/TTS/pronunciation calls spike without matching learning sessions;
- cache hit rate drops unexpectedly.

## 2. Metrics to inspect

- `llm_call_completed`
- `stt_call_completed`
- `tts_call_completed`
- `pronunciation_score_completed`
- estimated_cost_usd
- audio_seconds
- tts_characters
- input/output tokens
- tutor_mode
- provider_route_id
- cache_hit
- retry count
- app version
- content pack version

Privacy rule: analytics must not include raw audio or full transcripts by default.

## 3. Immediate controls

Allowed controls:

- reduce daily speech/tutor quota per user/tier;
- route to cheaper validated provider;
- disable expensive tutor modes temporarily;
- shorten max tutor response length;
- turn off dynamic TTS and use text/cached audio;
- require push-to-talk instead of streaming for affected flows;
- increase caching for common responses;
- block suspected abuse/rate-limit excessive sessions.

Never do:

- use unreviewed provider with unknown retention/training policy;
- send learner voice/text to model training without explicit opt-in;
- bypass safety/drift validation to save cost;
- silently degrade high-stakes graduation evidence.

## 4. Triage questions

- Is this usage growth, abuse, bug, provider price change, retry loop, fallback, or cache regression?
- Which capability caused the spike: LLM, STT, TTS, pronunciation?
- Which tutor mode or lesson generated it?
- Is latency/error causing retries?
- Did a release change prompt length, TTS usage, or streaming behavior?

## 5. Recovery and postmortem

After mitigation:

- confirm cost returns under threshold;
- confirm learning loop still works;
- check support tickets for degraded experience;
- adjust budget alerts;
- add regression test if caused by code/content/config;
- document owner and prevention.

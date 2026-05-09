# Eternal Speak Provider Fallback and Degradation Runbook

Status: LLM access ops runbook  
Purpose: keep Eternal Speak usable during provider outages, quality regressions, or cost spikes.

## 1. Triggers

Open this runbook when:

- provider outage;
- latency p95 exceeds SLO;
- cost spike;
- output validation failure spike;
- bad AI output incident;
- STT/TTS/pronunciation degradation;
- quota exhaustion;
- route injection abuse;
- provider policy/retention concern.

## 2. Severity

SEV0:

- provider keys exposed;
- privacy/consent breach;
- official certification/guaranteed-fluency claim generated at scale;
- harmful tutor output at scale.

SEV1:

- speech/tutor unavailable for paid users;
- cost spike threatens budget;
- high validation failure rate.

SEV2:

- one provider degraded with fallback available;
- feature-specific outage.

## 3. Degradation ladder

1. Retry same route if safe and transient.
2. Switch to fallback provider route.
3. Disable dynamic TTS and use text response.
4. Switch to delayed feedback.
5. Use cached/static explanations.
6. Pause pronunciation scoring.
7. Cap free-tier usage temporarily.
8. Pause expensive advanced roleplays.
9. Disable affected tutor mode/scenario.
10. Communicate with support macro if user-visible.

## 4. Rules during degradation

Never:

- expose provider keys;
- bypass consent;
- send data to model training without opt-in;
- give fake confidence;
- make ASR confidence sole evidence;
- issue official CEFR/ACTFL certification claims;
- delete portfolio data as a cost-control shortcut.

## 5. Recovery checklist

- provider health normal;
- route config restored;
- validation failure rate normal;
- cost rate normal;
- affected sessions identified;
- support macro updated;
- postmortem recorded;
- thresholds adjusted if needed.

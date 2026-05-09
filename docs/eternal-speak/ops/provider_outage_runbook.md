# Eternal Speak Provider Outage Runbook

Status: MVP runbook  
Scope: STT, TTS, LLM tutor, pronunciation, safety validation, analytics, storage/CDN provider incidents.

## 1. Triggers

Open this runbook when:

- provider error rate exceeds baseline;
- speech/tutor latency breaches SLO;
- provider route unavailable errors spike;
- signed upload/download failures spike;
- tutor/speech features fail across users;
- provider status page reports incident.

## 2. Severity

SEV0:

- provider key leak;
- provider sends/retains data against policy;
- privacy/security incident.

SEV1:

- core speech/tutor unusable for broad beta population;
- safety validator unavailable without safe fallback;
- content download/storage outage blocks onboarding.

SEV2:

- degraded latency or partial provider outage;
- backup route available.

## 3. Immediate triage

Check:

- provider status page;
- backend provider route metrics;
- API error codes: `PROVIDER_ROUTE_UNAVAILABLE`, `SERVICE_UNAVAILABLE`, `RATE_LIMITED`;
- p50/p95 latency for STT/TTS/LLM/pronunciation;
- cost anomalies;
- fallback route success rate;
- affected app versions/platform bands.

## 4. Mitigation actions

Allowed actions:

- switch provider route server-side;
- degrade from open-ended tutor to scripted drills;
- disable neural TTS and use text response or cached audio;
- disable pronunciation scoring and use intelligibility self-check/coaching;
- pause high-cost or high-latency tutor modes;
- show network/provider degraded UI state;
- queue attempts for later when safe.

Never do:

- expose provider keys to Android;
- bypass consent/retention policy;
- let unavailable safety validation pass unsafe tutor output;
- silently make ASR confidence graduation-authoritative.

## 5. Communication

Internal update template:

- Incident:
- Started at:
- Affected provider/capability:
- User impact:
- Current mitigation:
- Next check-in:
- Owner:

User-facing copy:

“Speech feedback is temporarily unavailable. Your progress is saved. You can continue downloaded lessons and try speech again soon.”

## 6. Recovery checklist

- Provider error rate back below threshold.
- Latency SLO recovered.
- Fallback route disabled or kept intentionally.
- Queued attempts replay safely.
- No privacy/retention violation occurred.
- Cost impact reviewed.
- Incident notes logged.

# Eternal Speak App Hotfix Runbook

Status: MVP runbook  
Scope: Android hotfix, backend config/kill switches, staged rollout, rollback, emergency release, crash/sync/audio/provider incidents.

## 1. Triggers

Open this runbook when:

- crash-free users drop below threshold;
- audio recording lifecycle broken on target API/device band;
- sync outbox loses/duplicates data;
- consent enforcement bug appears;
- provider keys/route hints mishandled;
- content pack activation corrupts local state;
- Play Store release causes SEV0/SEV1 issue.

## 2. Immediate actions

- Freeze rollout or halt staged rollout.
- Use remote config/kill switch to disable affected feature if available.
- Notify support with macro.
- Capture app version, device/API band, logs, crash traces, affected flow.
- Verify privacy impact.
- Decide: remote config mitigation, backend fix, content rollback, or app binary hotfix.

## 3. Kill switches / remote config

Required feature flags:

- disable open-ended tutor;
- disable pronunciation scoring;
- disable dynamic TTS;
- disable speech upload;
- force text/listening fallback;
- block affected content pack;
- reduce AI quotas;
- force provider fallback;
- disable share cards/certificate copy;
- disable human review submission.

Never use flags to bypass consent, retention, source/license, safety, or claim policies.

## 4. Hotfix release path

1. Reproduce issue.
2. Identify minimal safe fix.
3. Add regression test or manual verification checklist.
4. Build signed hotfix.
5. QA on required device/API slices.
6. Stage rollout gradually.
7. Monitor crash, sync, audio, support, cost, provider metrics.
8. Expand or rollback.
9. Postmortem if SEV0/SEV1.

## 5. Rollback path

- Halt rollout.
- Roll back server config/content if possible.
- Keep previous app version compatible with current API/content packs.
- Preserve user progress and sync outbox.
- Avoid deleting unsynced attempts unless privacy/retention requires it.

## 6. Verification gates

Before closing:

- crash-free sessions recovered;
- affected flow passes on API 26–28, 29–32, 33–35+;
- no provider keys exposed;
- raw audio retention unaffected;
- support volume stabilizes;
- analytics/cost normal;
- rollback/hotfix notes documented.

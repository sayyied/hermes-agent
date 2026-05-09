# 29 — Eternal Speak Launch Go/No-Go Dashboard and Ops Runbooks

Status: P1.3 launch operations package created  
Audience: product, engineering, Android, backend, AI/speech, privacy/legal, support, QA, growth, launch ops  
Source docs: `26-privacy-ip-legal-launch-pack.md`, `27-openapi-and-backend-contracts.md`, `28-android-data-sync-audio-state-spec.md`, `product-spec-package/12-analytics-events-and-qa-checklist.md`  
Scope: beta/public launch gates, operational dashboard, provider outage, cost spike, bad AI output, privacy request, content rollback, app hotfix, and support macro runbooks.  
Product invariant: no beta/public launch unless speech, AI, privacy, content, Android sync/audio, provider cost, support, and rollback controls are observable, actionable, and rehearsed.

## 1. Purpose

P1.3 turns Eternal Speak from buildable specs into an operationally launchable beta system.

Launch readiness is not just feature completeness. The product must be able to detect, triage, mitigate, and recover from:

- provider outages;
- speech latency/quality failures;
- AI tutor bad output or drift;
- AI cost spikes;
- privacy/export/delete requests;
- content/IP rollback;
- Android sync/audio failures;
- support escalations;
- app hotfixes.

## 2. Files created

Ops directory:

`ops/`

Created:

- `go_no_go_dashboard.md`
- `provider_outage_runbook.md`
- `cost_spike_runbook.md`
- `bad_ai_output_runbook.md`
- `privacy_request_runbook.md`
- `content_rollback_runbook.md`
- `app_hotfix_runbook.md`
- `support_macros.md`

Total P1.3 artifacts:

- 8 ops files plus this index document.

## 3. Launch policy

Beta launch requires all P0/P1 gates to be green or explicitly waived by owner:

- curriculum/content integrity;
- AI tutor safety/drift;
- speech reliability/fairness;
- privacy/legal readiness;
- OpenAPI/backend contracts;
- Android data/sync/audio behavior;
- observability/cost controls;
- support and escalation readiness;
- rollback/hotfix paths.

Public launch requires beta evidence, not just checklist completion.

## 4. Required go/no-go states

Each launch gate has one of these states:

- `green`: verified and launch-safe;
- `yellow`: known issue with accepted mitigation and owner;
- `red`: launch blocked;
- `waived`: explicitly accepted risk with date, owner, and rollback plan;
- `unknown`: launch blocked until measured.

Unknown is not green.

## 5. Severity model

- SEV0: privacy/security/legal/certification breach, harmful AI output at scale, provider key leak, widespread data loss. Stop launch or disable feature immediately.
- SEV1: major speech/tutor/core learning outage, content/IP rollback required, bad AI output affecting users, cost runaway. Mitigate within hours.
- SEV2: degraded provider, elevated latency/cost, sync failures, support surge. Mitigate within one business day.
- SEV3: isolated bugs, copy issues, non-critical UX friction. Track in normal release process.

## 6. Acceptance criteria

P1.3 is accepted when:

- all eight ops files exist under `ops/`;
- documentation index includes `29-launch-go-no-go-dashboard-and-ops-runbooks.md`;
- go/no-go dashboard covers product, Android, backend/API, AI tutor, speech, privacy/legal, content/IP, analytics/cost, support, and rollback gates;
- provider outage runbook includes detection, triage, fallback/degrade, communication, and recovery;
- cost spike runbook includes budget thresholds, quota/rate actions, provider fallback, feature degradation, and postmortem;
- bad AI output runbook includes containment, prompt/scenario disabling, safety/drift validation, affected-user review, and public/internal escalation;
- privacy request runbook covers export, delete, saved portfolio clips, raw audio retention, vendors/subprocessors, and legal exceptions;
- content rollback runbook covers source/license block, checksum/pack rollback, app cache invalidation, and learner progress preservation;
- app hotfix runbook covers staged rollout, kill switches/remote config, rollback, crash/provider metrics, and Play Store path;
- support macros avoid over-claiming, raw-audio overcollection, official CEFR/ACTFL claims, accent shaming, and legal promises.

## 7. Next move

P2.1 should create the Brand and Claim-Safe Messaging System:

- `30-brand-claims-and-launch-messaging-system.md`
- Play Store copy.
- Landing page copy.
- Paywall copy.
- Graduation/certificate/share-card copy.
- Influencer/creator compliance guide.

P2.1 should turn the launch-safe product into claim-safe market-facing messaging.

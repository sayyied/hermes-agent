# Eternal Speak Go/No-Go Dashboard

Status: launch dashboard contract  
Scope: beta/public readiness gates and operational metrics.

## 1. Dashboard rule

Unknown is not green. Any red SEV0/SEV1 gate blocks beta/public launch unless explicitly waived by Travis/product/legal/engineering owner with documented mitigation and rollback.

## 2. Gate state model

- `green`: verified.
- `yellow`: risk accepted with owner/mitigation.
- `red`: launch blocked.
- `waived`: explicit risk acceptance.
- `unknown`: launch blocked until measured.

## 3. Product/curriculum gates

- Mexican-first positioning visible in onboarding: green/yellow/red/unknown.
- First speaking win in first session: measured completion rate.
- B1+/B2 Core Graduation positioning: no C2/native guarantee.
- Alumni Mastery optional and not required for completion.
- Source/license registry complete for all MVP content.
- Originality and native Mexican Spanish review complete.

Red blockers:

- copied/questionable-source content in production;
- official CEFR/ACTFL certification claims without accreditation/legal approval;
- native-like accent guarantee or accent elimination claim.

## 4. Android gates

- Room schema migration tested.
- Sync outbox replay tested.
- Consent revocation blocks queued cloud speech/portfolio actions.
- Audio lifecycle tested on API 26–28, 29–32, 33–35+.
- Mic denied fallback does not block non-speaking lessons.
- Transient local audio deletion verified.
- Content pack checksum/rollback tested.

## 5. Backend/API gates

- OpenAPI contract tests pass.
- Auth/session refresh/logout tested.
- Consent enforcement server-side.
- Provider keys server-side only.
- Signed upload/download expiry tested.
- Privacy export/delete endpoints tested.
- Rate limiting and idempotency tested.

## 6. AI tutor gates

- Tutor modes registered.
- Prompt templates and scenario cards validated.
- Structured output validation in place.
- Safety/register validation in place.
- Drift checks in place.
- Bad AI output kill switch exists.
- Tutor cannot improvise unreviewed curriculum.

## 7. Speech gates

- Provider route quality measured.
- Speech latency SLOs monitored.
- Low-confidence ASR retry/coaching verified.
- ASR confidence is never sole speaking-score evidence.
- Fairness/accent policy validated across required slices.
- No native-likeness/accent-origin detection claims.

## 8. Privacy/legal gates

- Privacy policy/terms reviewed against actual implementation.
- Consent copy implemented.
- Raw learner audio is transient by default.
- Model training requires explicit opt-in.
- Export/delete support path rehearsed.
- Vendor/subprocessor checklist complete.
- Children/minors out of initial scope unless compliance exists.

## 9. Analytics/cost gates

- Raw audio and full transcripts excluded from analytics by default.
- Cost events emitted for LLM/STT/TTS/pronunciation.
- Daily/user/session budget thresholds configured.
- Cost spike alert tested.
- Provider fallback/degradation path tested.

## 10. Support/ops gates

- Provider outage runbook rehearsed.
- Cost spike runbook rehearsed.
- Bad AI output runbook rehearsed.
- Privacy request runbook rehearsed.
- Content rollback runbook rehearsed.
- App hotfix runbook rehearsed.
- Support macros approved.

## 11. Launch decision record

Launch type: internal / closed beta / public beta / public launch  
Decision: go / no-go / go-with-waivers  
Date:  
Owners:  
Red gates:  
Waivers:  
Rollback plan:  
Support staffing:  
Post-launch review date:  

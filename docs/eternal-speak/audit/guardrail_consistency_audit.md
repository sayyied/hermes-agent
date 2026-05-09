# Eternal Speak Guardrail Consistency Audit

Status: post-P0/P1/P2 guardrail audit  
Purpose: verify that critical product, privacy, speech, IP, and claim-safety rules persist across artifact layers.

## 1. Guardrail result

Overall result: PASS after one corrective patch.

Corrective patch applied:

- `27-openapi-and-backend-contracts.md` now explicitly says: “Provider keys stay server-side only and are never exposed to Android clients.”

## 2. Guardrails checked

### Mexican-first identity

Status: pass.  
Required meaning: Mexican Spanish is the flagship product identity, not a side option.

### Raw learner audio privacy

Status: pass.  
Required meaning: raw learner audio is transient by default unless learner explicitly saves/shares/requests review under policy.

### Model training opt-in

Status: pass.  
Required meaning: model training requires explicit opt-in; consent revocation must be respected.

### ASR score limits

Status: pass.  
Required meaning: ASR confidence is never sole speaking-score evidence; low-confidence results trigger retry/coaching.

### Official certification claim block

Status: pass.  
Required meaning: CEFR/ACTFL are alignment/inspiration unless externally accredited/legal-approved.

### Original/licensed content only

Status: pass.  
Required meaning: source/license records and originality checks block copied, questionable, or undocumented content.

### Minors out of initial scope

Status: pass.  
Required meaning: children/minors remain out of initial scope unless child-specific compliance is added.

### Provider key and provider-call boundary

Status: pass after patch.  
Required meaning: Android never calls providers directly; provider keys stay server-side only.

## 3. Implementation watchpoints

Guardrails are documented. Implementation must still prove them through tests:

- Android build must not contain provider keys or provider SDK calls outside approved boundaries.
- Backend must enforce consent state and retention class on every speech/tutor/upload route.
- Analytics must avoid raw audio/full transcript logging by default.
- Content pack activation must fail closed when source/license review is missing.
- Graduation/certificate UI must use internal milestone disclaimers.
- Speech scoring must expose uncertainty and retry/coaching paths.

## 4. CI recommendation

Add a guardrail scanner to CI that checks docs, content packs, Android resources, backend route config, and marketing copy for banned claims and missing privacy/IP phrases.

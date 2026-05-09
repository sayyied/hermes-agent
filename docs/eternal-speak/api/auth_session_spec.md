# Eternal Speak Auth and Session Spec

Status: MVP contract  
Scope: Android sign-in/session, token refresh, logout, device sessions, entitlement sync, privacy-safe auth behavior.

## 1. Goals

- Give Android a stable session contract.
- Keep provider credentials server-side only.
- Support offline-first learning with bounded token refresh.
- Attach consent and entitlement state to session bootstrap.
- Enable account export/delete and device revocation flows.

## 2. Session model

Session fields:

- `access_token`: short-lived bearer token.
- `refresh_token`: longer-lived token; stored securely on Android.
- `expires_at`: access expiry.
- `user`: public profile and settings.
- `consents`: current consent state.
- `entitlements`: active paid/free features.
- `server_time`: clock alignment for sync.
- `device_session_id`: server-issued device/session ID.

## 3. Android storage rules

Android must:

- store tokens in encrypted/platform-protected storage where feasible;
- never store STT/TTS/LLM/pronunciation provider keys;
- never embed provider secrets in the APK;
- clear tokens on logout/account deletion;
- preserve offline learning queue separately from auth tokens and apply sync once authenticated.

## 4. Consent on session

Session bootstrap must return current consent state for:

- microphone practice acknowledgment;
- cloud speech processing;
- portfolio save/share;
- human review;
- optional model training/research opt-in;
- privacy policy and terms acceptance version.

Cloud speech processing, portfolio save, human review, and optional model training must be enforced server-side. Client UI consent is not enough.

## 5. Logout/revocation

Logout must:

- revoke refresh token/device session;
- preserve or clear local cached content according to user choice and policy;
- clear sensitive cached speech/tutor data unless saved portfolio rules require preservation until sync/delete.

## 6. Account delete/export integration

Authenticated users can request export/delete via privacy endpoints. Backend should return request state and audit IDs.

Deletion must respect:

- saved portfolio clips;
- transient raw audio cleanup;
- legal/security/billing retention exceptions;
- provider/subprocessor deletion paths where applicable.

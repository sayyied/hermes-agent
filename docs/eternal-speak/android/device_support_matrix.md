# Eternal Speak Android Device Support Matrix

Status: MVP QA/device coverage contract  
Scope: Android versions, device classes, mic routes, network conditions, noise conditions, accessibility alternatives, speech/session QA.

## 1. Required Android version bands

MVP coverage bands:

- API 26–28: legacy low-end compatibility band.
- API 29–32: mainstream compatibility band.
- API 33–35+: modern permissions/foreground behavior band.

## 2. Required device classes

- Low-end Android phone: constrained CPU/RAM/storage.
- Mid-range Android phone: default MVP target.
- Flagship Android phone: high-performance baseline.
- Android tablet: optional but recommended before broad beta.

## 3. Required mic routes

- Built-in phone microphone.
- Bluetooth headset mic.
- Wired headset mic where available.
- No mic / permission denied fallback.

## 4. Required noise conditions

- Quiet room.
- Fan/AC background noise.
- Light street/café noise.
- Car/transit noise.
- Bad-audio edge case: clipping, low volume, or wrong mic route.

## 5. Required network conditions

- Good Wi-Fi.
- Good LTE/5G.
- Poor/high-latency network.
- Offline mode.
- Network drops during signed upload.
- Network drops after upload but before metadata push.

## 6. Required test scenarios

Speech/audio:

- microphone permission rationale and deny path;
- Pre-A baseline recording;
- repeat-after-me target phrase;
- A1 identity/repair roleplay;
- A1 market/ordering roleplay;
- A1 oral board clip;
- playback compare before/after;
- low-confidence ASR retry/coaching;
- local quality failure: silence, clipping, low volume, high noise;
- transient audio deletion after processing;
- portfolio save explicit consent;
- human review explicit consent.

Sync/offline:

- complete downloaded lesson offline;
- queue progress and attempt;
- queue speech attempt with consent then replay online;
- revoke consent before replay and verify block/delete behavior;
- idempotent retry with same `client_event_id`;
- conflict resolution;
- privacy export/delete request state.

Content:

- download content pack;
- checksum failure retry;
- source/license blocked pack;
- app version blocked pack;
- atomic activation;
- rollback.

## 7. Required capture metadata

- device model;
- Android API level;
- app version;
- mic route;
- Bluetooth state;
- sample rate;
- encoding;
- duration;
- VAD segments;
- noise estimate;
- network state;
- provider route hint;
- retention class;
- consent state;
- source content pack ID.

## 8. Pass/fail gates

MVP beta cannot launch if:

- Android stores provider keys;
- raw audio persists unexpectedly after transient processing;
- mic denied blocks non-speaking lessons;
- low-confidence ASR causes harsh automatic failure;
- content pack checksum failure can activate corrupted content;
- source/license blocked content can activate;
- sync replay ignores consent revocation;
- no tested path exists for API 33–35+ microphone and notification/storage behavior;
- portfolio clips cannot be deleted/exported.

## 9. Accessibility and fairness coverage

Test slices:

- English-dominant beginner;
- heritage Spanish speaker;
- slow speaker;
- fast speaker;
- low pitch;
- high pitch;
- quiet mic;
- Bluetooth mic;
- noisy room;
- optional self-reported speech disfluency/stutter path.

Required fairness rule:

- intelligibility over accent erasure;
- no native-likeness score;
- no accent-origin detection;
- no pronunciation leaderboard ranking by accent.

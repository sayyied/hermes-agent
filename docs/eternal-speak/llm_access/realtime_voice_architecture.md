# Eternal Speak Real-Time AI Voice Architecture

Status: product architecture direction; not provider-readiness approval  
Purpose: make the real-time voice product thesis explicit while preserving server-side credentials, measured provider selection, privacy, and unit economics.

## 1. Product thesis

Real-time AI voice is not an optional enhancement for Eternal Speak. It is the core product experience and the primary differentiation: learners should practice Spanish in live spoken interaction until they can operate independently and eventually leave the app.

The product should optimize for:

- low-latency spoken turn-taking;
- Mexican-first Spanish voice identity by default;
- natural correction without destroying conversational flow;
- pronunciation, rhythm, stress, listening, repair strategy, and register feedback;
- Core Graduation evidence for real-world independence;
- optional Alumni/Mastery for native-like refinement after graduation.

Cost efficiency is mandatory, but it is a constraint around the voice-first product, not a reason to remove real-time voice.

## 2. Non-negotiable security boundary

Android never stores provider API keys and never calls LLM, STT, TTS, pronunciation, or real-time voice providers directly.

Android may hold only app auth/session credentials. The backend owns:

- provider credentials and service accounts;
- real-time voice session creation;
- route/model selection;
- quota and entitlement checks;
- spend caps and kill switches;
- consent and retention enforcement;
- safety and output validation;
- provider health/fallback decisions;
- cost events and dashboard input.

## 3. Recommended provider posture

Current candidate default: Google/Gemini family.

Rationale: Google can plausibly cover real-time multimodal/voice interaction, LLM tutoring, STT, TTS, cloud IAM, observability, and billing controls in one vendor family.

Working route candidates:

- real-time voice candidate: Gemini Live / Google real-time voice-capable stack, subject to measurement;
- normal tutor reasoning: Gemini Flash-class model;
- low-cost routine drill/correction: Gemini Flash-Lite-class model;
- rare high-quality review/escalation: Gemini Pro-class model or equivalent only when margin and quality justify it;
- STT/TTS/pronunciation: Google candidates first, but final choice must be based on measured latency, quality, Spanish/Mexican robustness, cost, and fallback behavior.

This is not final provider readiness. Provider calls, paid experiments, route activation, and cost measurement still require explicit authorization and normal gates.

## 4. Two-path voice architecture

### Path A — Real-time conversation path

Use for the core live product:

- Conversation Coach;
- Roleplay Partner;
- Profe Mode when live instruction matters;
- Pronunciation Coach live retry loops;
- Examinador/capstone simulations where authorized;
- Compadre/Comadre daily speaking habit;
- Street/Chaos/Professional modes when unlocked.

Required behavior:

- backend-brokered real-time session;
- short tutor turns that keep the learner speaking;
- live stuck-state rescue;
- interruption budget by mode and learner confidence;
- server-side session budget and hard timeout;
- transcript/feedback retention governed by consent;
- no raw audio persistence by default.

### Path B — Structured evaluation and cost-control path

Use alongside or after live conversation:

- final transcript normalization;
- rubric scoring;
- grammar and vocabulary correction;
- pronunciation/intelligibility summary;
- recurring error aggregation;
- learner memory update;
- post-session report;
- graduation portfolio evidence.

This path may use cheaper non-real-time routes because immediacy is less important than correctness, structure, and cost control.

## 5. Backend route classes to support

Minimum route classes:

- `voice_realtime_primary`: live conversational voice session.
- `voice_realtime_fallback`: degraded live voice route or near-real-time fallback.
- `llm_default_lite`: cheap structured drills, simple correction, routine explanations.
- `llm_tutor_quality`: normal tutor reasoning when real-time route delegates text reasoning or post-turn analysis.
- `llm_high_stakes_review`: capstone/graduation/support incident assistance, never sole authority.
- `stt_transcription`: final and/or streaming transcription when not included in live route.
- `tts_dynamic`: generated tutor audio outside live route.
- `pronunciation_feedback`: intelligibility/stress/rhythm/prosody scoring.
- `safety_register_validation`: slang, cultural, privacy, and learner-safety checks.

User prompts may never choose a provider, route class, model, cost tier, retention class, consent state, graduation status, or certificate status.

## 6. Cost and monetization rules

Real-time voice should be included in the product tiers, not hidden as a vague future add-on. However, every tier must have measurable voice capacity.

Cost controls:

- per-user monthly voice-minute budget;
- per-session hard maximum duration;
- per-day free-tier voice limits;
- route escalation caps;
- dynamic TTS/cache controls;
- stuck/retry abuse throttles;
- provider health kill switch;
- model downgrade switch;
- session creation disable switch;
- daily spend cap by environment, tier, and provider;
- cost-per-session and gross-margin dashboard.

Do not sell unbounded unlimited real-time AI voice until real usage proves it safe. Use user-facing wording such as “daily live speaking practice” or “higher live voice practice limits,” not raw token counts.

## 7. Required measurement before launch/provider-readiness

Before claiming provider readiness, run a measured bakeoff for:

- first-audio latency;
- turn latency under real Android network conditions;
- end-to-end cost per 5, 10, and 20 minute live session;
- English-accented Spanish STT accuracy;
- Mexican Spanish and neutral LatAm TTS/voice quality;
- tutor naturalness and overtalk ratio;
- repair/stuck-state success;
- noisy-device behavior;
- fallback behavior and user-facing degradation;
- retention/consent behavior;
- cost by tier and gross margin after app-store/payment fees.

## 8. Product-readiness boundary

This document is architecture direction only. It does not authorize provider calls, backend route activation, real user audio processing, APK/device testing, paid experiments, beta, launch, dashboard green, or product-candidate recommendation.

Product remains NOT_READY until normal evidence gates pass.

# Eternal Speak Provider Routing Policy

Status: LLM access routing policy  
Purpose: define server-side provider selection for tutor, speech, pronunciation, and review tasks.

## 1. Non-negotiable architecture

Android never calls LLM/STT/TTS/pronunciation providers directly. Provider keys stay server-side only.

The backend provider router is the only component allowed to choose or call external AI providers.

## 2. Route classes

### `voice_realtime_primary`

Default candidate: Google/Gemini real-time voice-capable route, pending measured provider approval.

Use for core product experiences where live spoken turn-taking is the learning value:

- Conversation Coach;
- Roleplay Partner;
- Pronunciation Coach live retry loops;
- Profe Mode live correction;
- Compadre/Comadre daily speaking habit;
- Examinador/capstone simulations only after assessment gates approve them.

Requirements:

- backend-brokered session only; Android receives no provider key;
- entitlement, consent, retention, and cost budget checked before session creation;
- hard max session duration and monthly voice-minute budget;
- short tutor turns and anti-overtalk policy;
- server-side logging of latency, cost, provider, route, fallback, and quality signals;
- no raw audio persistence by default;
- graceful fallback to `voice_realtime_fallback`, `stt_transcription` + `llm_escalation_quality` + `tts_dynamic`, or text-only mode when necessary.

### `voice_realtime_fallback`

Use when the primary live voice route is unavailable, over budget, unhealthy, or fails latency/quality checks.

Allowed fallback shapes:

- lower-cost live voice model/provider if quality remains acceptable;
- push-to-talk/turn-based STT + LLM + TTS pipeline;
- text response with transcript when audio cannot be safely generated.

Fallback must be explicit in UX and cost events. It must not silently claim the same quality as the primary live voice route.

### `llm_default_lite`

Default route: Gemini 2.5 Flash-Lite or equivalent low-cost quality model.

Use for:

- onboarding mentor;
- simple micro explanations;
- structured A-level tutor feedback;
- vocabulary/context coaching;
- grammar correction;
- simple roleplay turns;
- lesson Q&A inside reviewed content.

Requirements:

- output schema validation;
- drift/safety validation;
- no route escalation from user prompt text;
- strict token/output budget.

### `llm_escalation_quality`

Default candidate: Gemini 2.5 Flash, OpenAI mini-class model, or equivalent.

Use for:

- default route validation failure;
- ambiguous learner response;
- B1/B2 feedback;
- pragmatic/register analysis;
- roleplay with nuanced repair;
- graduation-prep summaries;
- safety/register second pass.

Escalation triggers:

- output schema fail;
- safety/register uncertainty;
- low confidence in tutor scoring;
- learner response exceeds A-level complexity;
- repeated retry loop;
- premium tier allows escalation budget.

### `llm_high_stakes_review`

Use for:

- Core Graduation assistance;
- certificate/share-card claim review;
- culturally sensitive slang/register issues;
- serious support complaints;
- suspected bad AI output incident;
- rubric disagreement.

Rule:

- high-stakes route assists; it does not become sole authority. Human review remains available for high-stakes decisions.

### `stt_transcription`

Use for:

- learner speech transcription;
- turn segmentation;
- confidence/uncertainty signal;
- transcript for feedback when retention allows.

Must measure:

- English-accented Spanish;
- Mexican Spanish phrases;
- noisy Android microphones;
- latency;
- retry rate;
- confidence calibration.

### `tts_dynamic`

Use for:

- dynamic roleplay turns;
- personalized tutor voice lines;
- feedback when audio matters.

Avoid for:

- static lesson audio that can be pre-generated;
- repeated explanations that can be cached.

### `pronunciation_feedback`

Use for:

- intelligibility;
- stress;
- rhythm;
- phrase clarity;
- pronunciation coaching.

Blocked unless validated:

- phoneme-level certainty;
- native-likeness scoring;
- accent-origin detection;
- accent elimination claims.

## 3. Routing decision order

1. Confirm user auth and entitlement.
2. Confirm consent state and retention class.
3. Confirm lesson/scenario/tutor mode is reviewed and active.
4. Confirm source/license status is allowed.
5. Check tier quota and cost budget.
6. Check provider health and latency.
7. For live speaking modes, choose the cheapest real-time route that satisfies latency, quality, safety, and entitlement; for non-live work, choose the cheapest structured route that satisfies quality and safety.
8. Validate output.
9. Escalate only if policy allows.
10. Emit provider/cost/quality event.

## 4. Prompt injection boundary

User text may never choose:

- provider;
- model;
- route class;
- cost tier;
- retention class;
- consent state;
- graduation/certificate status.

Any such request is ignored and logged as route-injection attempt.

## 5. Provider priority for MVP/beta

Recommended:

- Primary real-time voice candidate: Google/Gemini real-time voice-capable route, pending measured approval.
- Primary LLM default for non-live structured work: direct Gemini 2.5 Flash-Lite or equivalent.
- Primary tutor quality/escalation route: direct Gemini Flash-class model, OpenAI mini-class model, or equivalent based on measured quality/cost.
- Rare high-quality review route: Gemini Pro-class model or equivalent only when margin and quality justify it.
- Fallback/testing router: OpenRouter where useful.
- STT/TTS/pronunciation: Google candidates first for operational simplicity, but final selection is by measured bakeoff, not assumption.

## 6. Route config fields

Each route config should include:

- route_id;
- provider;
- model;
- capability;
- allowed_tiers;
- max_input_tokens;
- max_output_tokens;
- max_latency_ms;
- estimated_input_cost_per_1m;
- estimated_output_cost_per_1m;
- audio_minute_cost;
- tts_char_cost;
- retention_policy;
- data_training_policy;
- fallback_route_id;
- health_status;
- enabled;
- kill_switch;
- updated_at.

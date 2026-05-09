# Eternal Speak Provider Abstraction Spec

Status: MVP contract  
Scope: backend-owned STT, TTS, LLM, pronunciation, safety, content and analytics provider routing.

## 1. Core rule

Android never calls LLM/STT/TTS/pronunciation providers directly and never stores provider keys. Backend owns provider routing, credentials, prompts, cost controls, fallback, logging, retention, and safety gates.

## 2. Provider route object

A provider route includes:

- `provider_route_id`;
- `capability`: `stt_streaming`, `stt_final`, `tts`, `llm_tutor`, `pronunciation_scoring`, `safety_validation`;
- `language_code`;
- `dialect_region`, defaulting Mexican-first for MVP Spanish;
- `mode`: tutor/speech/session mode;
- `release_channel`;
- `privacy_mode`;
- `retention_class_allowed`;
- `cost_tier`;
- `latency_slo_ref`;
- `fallback_route_id`;
- `quality_status`: `candidate`, `validated`, `limited`, `blocked`.

## 3. Routing inputs

Backend selects routes based on:

- learner language and dialect;
- tutor mode;
- lesson/scenario/rubric context;
- consent state;
- retention class;
- saved portfolio/human review/model-training flags;
- provider availability;
- cost budget;
- latency SLO;
- provider validation status;
- fairness/accent policy.

## 4. Speech provider limits

Provider scores are coaching signals unless validated.

Hard rules:

- ASR confidence is never sole speaking-score evidence.
- Low-confidence ASR triggers retry/coaching, not automatic failure.
- Phoneme-level certainty is blocked unless provider validation exists.
- Native-likeness, accent-origin detection, and accent elimination claims are blocked.
- No provider is graduation-authoritative without multi-signal evidence and human review policy.

## 5. AI tutor provider limits

The tutor executes reviewed lesson shells, rubrics, prompt templates, and scenario cards; it does not improvise the curriculum.

Backend must run:

- structured output validation;
- safety/register validation;
- drift checks;
- source/license checks for generated content references;
- fallback when output is invalid or unsafe.

## 6. Privacy/provider gates

Provider route is blocked if:

- provider data retention is unknown for production;
- provider trains on learner voice/text by default and cannot be controlled;
- required consent is missing;
- DPA/security review is missing for production;
- route would violate retention class;
- route would expose provider keys to Android.

## 7. Observability

Backend logs should include:

- route selected;
- fallback reason;
- latency;
- cost estimate;
- output validation result;
- ASR confidence bucket;
- retry/coaching reason;
- retention class;
- consent state;
- no unnecessary raw audio in logs.

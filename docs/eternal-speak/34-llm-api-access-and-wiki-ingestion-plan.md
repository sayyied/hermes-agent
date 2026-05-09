# 34 — Eternal Speak LLM API Access, Provider Routing, and LLM Wiki Ingestion Plan

Status: LLM access and wiki ingestion plan created  
Audience: Travis, backend, Android, AI tutor/speech, finance, privacy/legal, ops, content/CMS  
Source docs: `24-ai-tutor-contracts-and-prompt-schemas.md`, `25-speech-session-validation-and-device-test-plan.md`, `27-openapi-and-backend-contracts.md`, `31-competitive-market-and-financial-strategy.md`, `33-post-p0-p1-p2-audit-and-implementation-backlog.md`  
Scope: production LLM/STT/TTS/pronunciation access, provider routing, customer tiers/quotas, cost controls, security, evaluation, fallback modes, API contract additions, and local Markdown LLM Wiki ingestion.  
Product invariant: Android never calls LLM/STT/TTS/pronunciation providers directly. Provider keys stay server-side only. Paid scale must preserve quality, privacy, speech reliability, and claim safety.

## 1. Executive decision

Eternal Speak should use a backend-owned provider router, not direct Android provider access.

Recommended MVP/beta default:

- Default LLM: Gemini 2.5 Flash-Lite for high-volume constrained tutor work.
- Escalation LLM: Gemini 2.5 Flash or OpenAI mini-class model for harder roleplay, B-level feedback, and validation failures.
- High-stakes review: stronger model plus optional human review for Core Graduation, certificate/share-card risk, culturally sensitive slang/register, and support incidents.
- STT/TTS/pronunciation: separate measured provider routes, not bundled blindly into one LLM choice.
- OpenRouter: useful for benchmarking/fallback; direct provider APIs should be the production primary route when stability, privacy, and support matter.

## 2. Files created

LLM access directory:

`llm_access/`

Created:

- `provider_routing_policy.md`
- `customer_tiers_and_quotas.md`
- `cost_model_and_unit_economics.md`
- `key_management_and_security.md`
- `model_evaluation_harness.md`
- `stt_tts_pronunciation_strategy.md`
- `fallback_and_degradation_runbook.md`
- `api_contract_additions.md`
- `llm_wiki_ingestion_plan.md`

Total LLM access artifacts:

- 9 LLM access files plus this master plan.

## 3. Architecture

Request flow:

1. Android sends tutor/speech request to Eternal Speak backend.
2. Backend authenticates user and resolves entitlement tier.
3. Backend checks consent state and retention class.
4. Backend loads tutor mode, lesson shell, scenario card, and rubric context.
5. Backend selects provider route using policy, budget, latency, quality, safety, and availability.
6. Backend calls LLM/STT/TTS/pronunciation provider with server-side credentials.
7. Backend validates output schema, safety/register, drift, and cost event.
8. Backend returns structured response to Android.
9. Backend stores only allowed artifacts by retention class.

Forbidden:

- provider API keys in Android;
- Android selecting paid/expensive provider directly;
- prompt injection causing route escalation;
- model-training use without explicit opt-in;
- raw audio/full transcripts in analytics by default;
- ASR confidence as sole speaking-score evidence.

## 4. Customer tiers

Initial commercial tiers should map to usage quotas, not vague “unlimited AI.”

Recommended tiers:

- Free: first speaking win, limited A1 preview, strict tutor/speech caps, cheapest validated routes only.
- Premium Core: full Core Graduation path, normal tutor/speech quotas, default Lite route with limited escalations.
- Premium Plus / Alumni: higher speech/tutor quotas, more advanced roleplays, more escalations, advanced Mexican media/slang/register labs.
- Human Review Add-on: optional paid review for capstones, pronunciation samples, or graduation defenses.
- Team/Institution Later: admin controls, managed seats, stricter privacy/compliance, invoicing, higher support burden.

Do not offer unlimited AI or unlimited speech until real production cost data proves it safe.

## 5. Cost strategy

Use cheap model first, escalate only when needed.

Known directional pricing anchor from current public references:

- Gemini 2.5 Flash-Lite appears around $0.10 per 1M input tokens and $0.40 per 1M output tokens in public model listings.
- Gemini 2.5 Flash appears around $0.30 per 1M input tokens and $2.50 per 1M output tokens in public comparison listings.
- OpenAI current flagship/mini pricing varies by generation; use direct pricing page at implementation time and do not bake stale prices into code.

Policy:

- price values live in server config, not Android;
- cost estimates are logged per provider call;
- monthly quotas and fair-use controls are tier-specific;
- non-urgent review jobs may use batch/async routes;
- common explanations and TTS should be cached;
- static lesson audio should be pre-generated, not generated live per user.

## 6. Implementation additions

Add these to implementation backlog:

- E16: provider router service and route config.
- E17: customer tier quota ledger and budget enforcement.
- E18: LLM/STT/TTS/pronunciation provider evaluation harness.
- E19: cost event schema and finance dashboard.
- E20: server-side key/secret management.
- E21: provider fallback/degradation controls.
- E22: LLM Wiki ingestion and maintenance workflow.

## 7. LLM Wiki decision

Yes, ingest the full Eternal Speak project into local Markdown/Obsidian-style LLM Wiki.

Correct ingestion pattern:

- raw immutable source mirror of the docs stack;
- compiled wiki pages for product, architecture, AI tutor, speech, privacy, content, API, Android, ops, market, implementation, and decisions;
- cross-links between critical guardrails;
- no API keys, credentials, learner raw audio, learner transcripts, private customer data, or unreleased third-party licensed materials.

Use local Markdown/Obsidian first. Push to Honcho later only if needed. Do not use Cognee for this workflow.

## 8. Acceptance criteria

This plan is accepted when:

- all 9 LLM access files exist under `llm_access/`;
- `index.md` includes this artifact;
- provider router policy names default, escalation, high-stakes, STT, TTS, pronunciation, and fallback routes;
- customer tiers define quotas, entitlements, fair-use rules, and hard stops;
- cost model defines tokens, audio minutes, TTS chars, escalations, caching, batch jobs, and measurement;
- security doc blocks Android provider keys and prompt-based route escalation;
- model eval harness measures Spanish/Mexican-first quality, speech reliability, latency, cost, safety, and drift;
- API additions specify route IDs, quota ledger, provider events, cost events, and admin controls;
- LLM Wiki ingestion is performed into local Markdown/Obsidian with raw source mirror and compiled pages.

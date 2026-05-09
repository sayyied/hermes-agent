# Eternal Speak API Contract Additions for LLM Access

Status: LLM access API additions  
Purpose: extend backend contracts for provider routing, quotas, cost events, and admin controls.

## 1. New service concepts

Add backend concepts:

- ProviderRouteConfig;
- UserQuotaLedger;
- ProviderCallEvent;
- ProviderCostEvent;
- ProviderHealthStatus;
- RouteDecisionLog;
- ModelEvaluationRun;
- FallbackDecision;
- TierEntitlementPolicy.

## 2. Suggested endpoints

Provider/admin:

- `GET /v1/providers/routes`
- `GET /v1/providers/health`
- `POST /v1/admin/providers/routes/{route_id}/disable`
- `POST /v1/admin/providers/routes/{route_id}/enable`
- `POST /v1/admin/providers/routes/{route_id}/fallback`

Quota/user:

- `GET /v1/me/quotas`
- `GET /v1/me/usage`

Analytics/cost:

- `POST /v1/analytics/events`
- `POST /v1/provider-events`
- `POST /v1/cost-events`

Evaluation:

- `POST /v1/admin/model-evals/runs`
- `GET /v1/admin/model-evals/runs/{run_id}`

Admin endpoints are server/admin only, never public Android endpoints unless specifically scoped.

## 3. Required request metadata

Tutor/speech requests should include:

- user session;
- lesson_shell_id;
- scenario_card_id;
- tutor_mode;
- client_event_id;
- consent_state;
- retention_class;
- requested_capability;
- portfolio_save_requested;
- human_review_requested.

Server derives:

- provider route;
- model;
- quota decision;
- cost budget;
- fallback decision;
- retention enforcement.

## 4. Quota ledger fields

- user_id;
- tier;
- period_start;
- period_end;
- tutor_turns_used;
- speech_seconds_used;
- dynamic_tts_chars_used;
- escalation_calls_used;
- pronunciation_calls_used;
- high_stakes_reviews_used;
- estimated_cost_usd;
- hard_limit_reached;
- grace_state;
- updated_at.

## 5. Provider event fields

- provider_call_id;
- route_id;
- provider;
- model;
- capability;
- tutor_mode;
- latency_ms;
- input_tokens;
- output_tokens;
- audio_seconds;
- tts_chars;
- cost_estimate;
- validation_status;
- safety_status;
- fallback_used;
- retry_count;
- error_code;
- created_at.

## 6. Android response fields

Return safe user-facing fields:

- feedback;
- uncertainty;
- retry_or_coaching_required;
- quota_remaining_label;
- degradation_notice if needed;
- portfolio_save_status;
- next_action.

Do not return provider keys, raw provider config, internal route secrets, or hidden scoring weights.

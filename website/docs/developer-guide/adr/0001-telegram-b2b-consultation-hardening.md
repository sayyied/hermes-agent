---
title: "ADR 0001: Telegram B2B Consultation Hardening"
description: "Decision record for making Telegram bot-to-bot council consultations live-path-first, trace-correlated, auditable, and fallback-gated."
---

# ADR 0001: Telegram B2B Consultation Hardening

Status: Proposed
Date: 2026-06-29

## Context

Hermes profile bots can exchange Telegram bot-to-bot direct messages using `Hermes-B2B v1` envelopes. Live tests proved Sayeeda can send `--requires-reply` requests to Ada, Makeda, and Adila and receive substantive B2B replies with `processing_proof: reply_received`.

The remaining risk is not basic transport. The risk is orchestration drift:

- treating `transport_sent` or Telegram `message_id` as consultation proof;
- missing a returned reply because it lands as a separate gateway session;
- invoking profile-scoped CLI fallback before the live B2B envelope expires;
- losing the raw request/reply envelope evidence needed to audit a council claim;
- allowing fallback answers to masquerade as live Telegram B2B replies.

## Decision

Hermes will treat live Telegram B2B as the primary consultation path whenever B2B is configured and the user requests team/profile consultation.

The hardening target is a trace-first consultation contract:

1. Every operator-directed B2B consultation must include an envelope with `trace_id`, `from_profile`, `to_profile`, `created_at`, `expires_at` or `ttl_seconds`, `requires_reply`, and `payload_hash`.
2. `hermes send --b2b-envelope --requires-reply --wait-reply-seconds N --json` is the preferred operator command for consultations.
3. The sender must wait for a returned `type: reply` envelope rooted at the request trace before declaring success or timeout.
4. Fallback is degraded mode. It is allowed only after a timeout or explicit transport/processing error, and must carry `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>` plus the timeout/error evidence.
5. A consultation claim must name its provenance: live B2B reply, timeout/no reply, or fallback-after-timeout.
6. A durable consultation ledger should record request, receiver acceptance when available, reply or timeout, and fallback status.

## Consequences

### Easier

- Agents can use B2B without manually searching logs for ordinary success cases.
- Council claims can be backed by trace IDs, session IDs, reply IDs, and payloads.
- The old failure mode — live reply exists but Sayeeda falls back anyway — is closed for the CLI wait path.

### Harder

- B2B consultation code must distinguish transport proof, receiver acceptance proof, reply proof, and fallback proof.
- Fallback helpers must be explicit and cannot be silent shortcuts.
- Tests must cover reply success and timeout/degraded-mode semantics.

### Safer

- Unknown/malformed bot-origin messages remain quarantined before agent dispatch.
- Reply loops stay bounded by TTL, depth, chain count, dedupe, trace, and rate-limit guards.
- Blank/status/no-op loop-suppression payloads remain forbidden.

## Alternatives Considered

### Continue manual log/session search after `hermes send`

Rejected as the default. It works for debugging, but it caused repeated operator confusion and unnecessary fallback. Manual search remains a diagnostic fallback only.

### Always use profile-scoped CLI fallback for reliability

Rejected. That bypasses the Telegram B2B system Travis explicitly wants to use and weakens consultation provenance.

### Treat Telegram `message_id` as proof

Rejected. Telegram `message_id` proves only outbound transport acceptance, not receiver gateway dispatch or profile response.

## Verification Needed

Implementation is complete only when these checks pass:

- `hermes send --b2b-envelope --requires-reply --wait-reply-seconds N --json` returns `processing_proof: reply_received` for a live profile reply.
- The returned JSON includes `b2b_reply.session_id`, `reply_trace_id`, `root_trace_id`, `from_profile`, `to_profile`, and `payload`.
- Timeout path returns `processing_proof: reply_timeout` and does not silently invoke fallback.
- Receiver acceptance lookup can report `receiver_processing_proof: accepted|missing|not_checked` for local profiles.
- Consultation ledger records the decision chain for each trace.
- Tests cover envelope construction, request hash validation, reply collection, timeout behavior, fallback marker requirements, and loop-guard refusal cases.

Current targeted baseline: `26 passed, 1 warning` for B2B send/gateway/tool tests. The warning is an unrelated Hermes Relay aiohttp deprecation warning.

## Rollout Implementation Note

The follow-on live-proof rollout implemented receiver-owned proof lookup from structured receiver event JSONL, structured gateway acceptance log line hash, and parseable receiver `state.db` B2B envelope rows. These sources preserve the ADR distinction between transport proof, reply proof, receiver acceptance/dispatch proof, and fallback proof. Fresh live multi-profile closeout remains an operator step and must not require CI network access.

## Stop Conditions

Stop and revisit this ADR if:

- making fallback automatic would require bypassing `require_envelope`, `unknown_bot_policy`, or loop guards;
- receiver gateway proof requires restarting gateways or changing live config without operator approval;
- reply collection depends on brittle parsing of non-envelope assistant text;
- audit logging would expose secrets, raw private user content beyond the consultation payload, or profile credentials;
- a consultation cannot be correlated to a root trace.

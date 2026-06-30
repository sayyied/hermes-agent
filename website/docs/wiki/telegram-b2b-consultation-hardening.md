---
title: "Wiki Checkpoint: Telegram B2B Consultation Hardening"
description: "Repo-wiki checkpoint for future sessions working on Telegram bot-to-bot council consultation hardening."
---

# Wiki Checkpoint: Telegram B2B Consultation Hardening

This page mirrors the current repo truth for Telegram B2B consultation hardening. Repo docs remain authoritative if this page drifts.

## Current verdict

- Live Telegram B2B request/reply works for council/profile bots.
- The preferred command is `hermes send --b2b-envelope --requires-reply --wait-reply-seconds N --json`.
- Profile-scoped CLI fallback is degraded mode only after live B2B timeout or explicit transport/processing error; `hermes send` itself does not automatically run fallback.
- Do not claim named Seven/profile consultation from `transport_sent` or Telegram `message_id` alone.

## Canonical repo docs

- ADR: `website/docs/developer-guide/adr/0001-telegram-b2b-consultation-hardening.md`
- Plan: `website/docs/developer-guide/telegram-b2b-consultation-hardening-plan.md`
- Build-ready packet: `website/docs/developer-guide/build-ready/telegram-b2b-consultation-hardening-packet.md`
- User guide: `website/docs/user-guide/messaging/telegram-bot-to-bot.md`

## Working command

```bash
hermes send \
  --to 'telegram:@ada_engineering_bot' \
  --b2b-envelope \
  --from-profile sayeeda \
  --to-profile ada \
  --purpose real-topic-consultation \
  --requires-reply \
  --wait-reply-seconds 90 \
  --ttl-seconds 180 \
  --file /tmp/brief.md \
  --json
```

Expected success shape:

```json
{
  "transport_sent": true,
  "processing_proof": "reply_received",
  "envelope_trace_id": "...",
  "receiver_processing_proof": "accepted|missing|not_checked",
  "receiver_evidence": {"source": "gateway_log|state_db", "trace_id": "..."},
  "b2b_reply": {
    "session_id": "...",
    "reply_trace_id": "...",
    "root_trace_id": "...",
    "from_profile": "ada",
    "to_profile": "sayeeda",
    "payload_hash": "sha256:...",
    "payload": "..."
  }
}
```

## Hard rules

- Live B2B is primary until TTL/timeout expires.
- Every consultation needs trace evidence.
- Replies must correlate to the original root trace.
- Fallback must be marked: `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>`.
- Raw request/reply evidence outranks summaries; `transport_sent` and Telegram `message_id` are transport proof only, not consultation proof.
- No fallback answer may silently masquerade as a live B2B reply.

## Implemented hardening

The hardening and rollout implementation covers:

1. receiver acceptance proof lookup with sanitized `accepted|missing|not_checked` classification;
2. append-only `~/.hermes/state/b2b_consultations.jsonl` consultation ledger;
3. timeout/no-fallback behavior for `hermes send`;
4. symmetric reply payload hash serialization and parser validation;
5. receiver-owned proof discovery from structured receiver event JSONL, structured gateway log line hash, or parseable receiver `state.db` B2B envelope evidence;
6. docs sync and targeted verification.

## Successor phase

The next build-ready phase is `website/docs/developer-guide/build-ready/telegram-b2b-live-proof-rollout-packet.md`. Its objective is not to re-prove basic request/reply; that already works. Its objective is to make receiver-side acceptance proof reliably discoverable so live output can show `receiver_processing_proof=accepted` from sanitized receiver-owned evidence.

## Forbidden shortcuts

- Do not disable `require_envelope`.
- Do not set `unknown_bot_policy` to `allow`.
- Do not bypass loop guards.
- Do not restart profile gateways without operator approval.
- Do not mutate providers/auth/credentials.
- Do not use generic delegated subagents as proof of Seven consultation.

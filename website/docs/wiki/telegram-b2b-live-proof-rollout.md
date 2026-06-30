---
title: "Wiki Checkpoint: Telegram B2B Live Proof Rollout"
description: "Repo-wiki checkpoint for the successor phase after Telegram B2B consultation hardening."
---

# Wiki Checkpoint: Telegram B2B Live Proof Rollout

Repo docs remain authoritative if this page drifts.

## Current verdict

- Telegram B2B hardening predecessor phase is locally implemented and committed at `6b210c8e1`.
- Repeated live Ada B2B smokes returned `processing_proof=reply_received`.
- The second live arbitrary-topic smoke returned a reply `payload_hash`, proving rich reply hash is live.
- The rollout implementation now makes Ada receiver-side acceptance proof discoverable from receiver-owned local gateway log/state evidence for the supplied latest trace.
- Fresh post-change live smoke and multi-profile Ada/Makeda/Adila closeout were not run in this implementation checkpoint; until then the live rollout verdict remains PARTIAL for the full target profile set.

## Canonical repo docs

- Predecessor ADR: `website/docs/developer-guide/adr/0001-telegram-b2b-consultation-hardening.md`
- Predecessor hardening plan: `website/docs/developer-guide/telegram-b2b-consultation-hardening-plan.md`
- Successor rollout plan: `website/docs/developer-guide/telegram-b2b-live-proof-rollout-plan.md`
- Successor build-ready packet: `website/docs/developer-guide/build-ready/telegram-b2b-live-proof-rollout-packet.md`
- User guide: `website/docs/user-guide/messaging/telegram-bot-to-bot.md`

## Proof hierarchy

1. `transport_sent` / Telegram `message_id`: transport only.
2. `processing_proof=reply_received`: live consultation proof when reply root trace matches the request.
3. Reply `payload_hash`: integrity metadata for the reply payload.
4. `receiver_processing_proof=accepted`: receiver-side acceptance/dispatch evidence from sanitized receiver-owned local log/state proof.
5. `reply_timeout`: degraded/no-live-reply proof; not permission to silently synthesize.
6. Fallback: degraded mode only, with `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>` and explicit provenance.

## Successor phase objective

Make receiver proof discovery reliable enough that live operator output can show:

```json
{
  "processing_proof": "reply_received",
  "receiver_processing_proof": "accepted",
  "b2b_reply": {
    "root_trace_id": "...",
    "payload_hash": "sha256:..."
  },
  "fallback": {
    "used": false
  }
}
```

## Receiver evidence sources

The rollout implementation checks receiver-owned local profile homes only. Accepted proof can come from:

- `state/b2b_receiver_proofs.jsonl` structured receiver event with exact trace/profile match;
- structured receiver gateway log evidence with a returned `line_hash`, not a raw line;
- receiver `state.db` message content that parses as a B2B envelope for the receiver profile and exact trace/root.

Returned evidence remains sanitized: `source`, `trace_id`, optional `timestamp`, and log `line_hash` only.

## Required next-session discipline

- Load the rollout plan and build-ready packet first.
- Do not restart gateways unless Travis explicitly authorizes that operational action.
- Do not mutate live profile configs, provider/auth state, systemd, cron, or secrets.
- Do not weaken `require_envelope`, unknown-bot policy, or loop guards.
- Do not claim receiver-proof PASS unless `receiver_processing_proof=accepted` is actually observed from receiver-owned evidence.
- If live B2B works but receiver proof remains `missing`, report PARTIAL, not PASS.

## Verification checklist

- Targeted B2B tests pass.
- `py_compile` passes.
- `git diff --check` passes.
- Docusaurus build passes if docs changed.
- Optional live Ada/Makeda/Adila smokes run only when live bot use is acceptable.
- Ledger tail confirms redacted entry, `reply.status=received`, and `fallback.used=false`.

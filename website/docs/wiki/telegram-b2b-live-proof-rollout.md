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
- The rollout implementation makes receiver-side acceptance proof discoverable from receiver-owned local gateway log/state evidence.
- Final live closeout passed for Ada, Makeda, Amara, Shifa, Lakshmi, and Adila: each returned `reply_received`, reply `payload_hash`, `receiver_processing_proof=accepted`, and ledger `fallback.used=false`.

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

Final live smoke matrix:

| Profile | Request trace | Reply trace | Receiver proof | Reply hash | Fallback |
|---|---|---|---|---|---|
| Ada | `adf0139b1e7a41b0a73b074cda6e40d0` | `2187914051c84a7ca1d30762ce2b0a71` | `accepted` | `sha256:a757020f9c86d91c1bcbefa97809885b3834503647bbc2023f57210a7abc5352` | `used=false` |
| Makeda | `32d5443b6a294900985063c6cf017338` | `12a1c7820fe14d5099e3f1162346d9d2` | `accepted` | `sha256:748262a60a1927d4f35ea3c03b00ce8836f825952e2d9412d62e2a2fc4af14cb` | `used=false` |
| Amara | `b2aa3ed29e024d11b0e2a658235aa717` | `7da995ae3f4242d3a1a545d9ae78bb16` | `accepted` | `sha256:b187386d97767a77c65989cbe758325c01a6014df1e47b63ded0761cba76ebbc` | `used=false` |
| Shifa | `9fa0e89e67bd4fa18e0b65408485be57` | `ca96c85ae5384933a9dd253e019da7f7` | `accepted` | `sha256:2f77344017d4e2bee1522980157597a93d1e91effda025620d6cf4ad6dd9be64` | `used=false` |
| Lakshmi | `cb2b764aa6724f4ba065e72a8fd70f2d` | `214bb4a3119240368153f76343f30082` | `accepted` | `sha256:b8765a93231a5d735ddd56d2bb3db80dd99c85e5f04c0b602b17454b8a21a4cf` | `used=false` |
| Adila | `88fa75bea98c4d179daa8100e42c1518` | `621a8178aaf14b3bac2c177b4b18dc66` | `accepted` | `sha256:92977c209522842be30028cd3c7bf29c2117aa64e373b81e0cc702ec455a517a` | `used=false` |

- Targeted B2B tests pass.
- `py_compile` passes.
- `git diff --check` passes.
- Docusaurus build passes if docs changed.
- Optional live Ada/Makeda/Adila smokes run only when live bot use is acceptable.
- Ledger tail confirms redacted entry, `reply.status=received`, and `fallback.used=false`.

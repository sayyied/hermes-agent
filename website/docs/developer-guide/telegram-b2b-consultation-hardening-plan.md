---
title: "Telegram B2B Consultation Hardening Plan"
description: "Build plan for reliable, auditable Telegram bot-to-bot council consultations with trace-first proof and fallback gating."
---

# Telegram B2B Consultation Hardening Plan

## Verdict

Implementation status: **IMPLEMENTED / TARGETED TESTS PASS**.

Live B2B request/reply has been proven. The extended hardening work now makes the proof path first-class and prevents `hermes send` from silently reverting to profile-scoped CLI fallback.

## Source recommendations

This plan incorporates live Telegram B2B recommendations from Ada, Makeda, and Adila:

- live B2B is primary until TTL/timeout expires;
- every request/reply must be trace-correlated;
- fallback must be explicit degraded mode after timeout/error;
- raw request/reply evidence must be preserved as the canonical consultation artifact;
- no “consulted X” claim without live-path proof or explicit fallback proof.

## In scope

### 1. CLI proof collection

Enhance `hermes send --b2b-envelope` so consultation sends can collect proof without manual log scraping.

Required behavior:

- `--wait-reply-seconds N` waits for a returned reply envelope rooted at `envelope_trace_id`.
- Success returns `processing_proof: reply_received` and `b2b_reply` details.
- Timeout returns `processing_proof: reply_timeout` and no fallback is invoked.
- JSON output is machine-readable and stable enough for future orchestration.

Implemented in `hermes_cli/send_cmd.py`: success returns `reply_received`; timeout returns `reply_timeout` and states that no fallback was run.

### 2. Receiver acceptance proof

Add local receiver proof lookup for configured profile bots.

Required behavior:

- For local profiles, scan the receiver gateway log and/or session DB for the request trace.
- Add `receiver_processing_proof: accepted|missing|not_checked`.
- Include sanitized `receiver_profile` plus `receiver_evidence` metadata (`source`, `trace_id`, `timestamp` when available, and `line_hash` for log-based proof). Do not include raw log lines or local paths in JSON output.
- Never expose bot tokens, env values, or unrelated log content.

### 3. Consultation ledger

Add a durable local JSONL ledger for operator-directed B2B consultations.

Proposed path:

```text
~/.hermes/state/b2b_consultations.jsonl
```

Each entry should include:

```json
{
  "schema": "hermes_b2b_consultation_v1",
  "trace_id": "...",
  "from_profile": "sayeeda",
  "to_profile": "ada",
  "target_bot": "@ada_engineering_bot",
  "purpose": "audit",
  "sent_at": "...",
  "expires_at": "...",
  "transport": {"sent": true, "telegram_message_id": "..."},
  "receiver_processing_proof": "accepted|missing|not_checked",
  "reply": {"status": "received|timeout", "reply_trace_id": "...", "session_id": "..."},
  "fallback": {"used": false, "reason": null, "session_id": null}
}
```

### 4. Fallback gate

Fallback must be opt-in degraded mode, not the normal path.

Required behavior:

- No automatic profile-scoped CLI fallback during an unexpired B2B request.
- If a helper is added later, require an observed `reply_timeout` or explicit transport/receiver error.
- Fallback prompts must include `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>` and the original envelope summary.
- Final output must label fallback as lower-provenance than live B2B.

### 5. Symmetric reply integrity

Requests currently carry `payload_hash`; replies should carry integrity metadata too.

Required behavior:

- Rich reply envelopes include `payload_hash` for the reply payload.
- Parser validates reply hash like request hash.
- Tests cover mismatch quarantine.

### 6. Documentation and wiki mirror

Repo docs and wiki checkpoint must both warn future sessions:

- `transport_sent` is not consultation proof;
- `reply_received` is preferred proof;
- profile-scoped fallback is degraded mode after timeout/error only;
- named Seven consultation claims require live B2B or explicit fallback evidence.

## Out of scope

- Restarting gateways or changing systemd units.
- Changing live profile config, credentials, provider auth, or Telegram tokens.
- Disabling `require_envelope`.
- Setting `unknown_bot_policy: allow`.
- Relaxing loop guards.
- Public release claims.

## Acceptance-to-verification map

| Acceptance criterion | Implementation path | Verification |
|---|---|---|
| CLI waits for reply | `hermes_cli/send_cmd.py` | Unit test with temp `state.db`; live B2B smoke optional |
| Timeout does not fallback | `hermes_cli/send_cmd.py` | Unit test timeout path asserts no fallback fields |
| Receiver proof is reported | new helper in `hermes_cli/send_cmd.py` or module | Unit test with temp log/session proof |
| Consultation ledger records chain | new ledger writer module/helper | Unit test JSONL schema and redaction |
| Reply payload hash exists | `gateway/telegram_b2b.py` | Unit tests for reply serialization/parse/hash mismatch |
| Fallback is degraded and marked | CLI/helper docs plus tests | Unit test requires marker after timeout |
| Docs prevent drift | website docs + wiki mirror | link/build or grep verification |

## Implementation order

1. Add receiver proof lookup and JSON fields.
2. Add consultation ledger writer and schema tests.
3. Add timeout/no-fallback tests.
4. Add reply payload hash metadata and parser validation.
5. Update docs and wiki mirror.
6. Run targeted tests and `git diff --check`.
7. Live smoke test Ada/Makeda/Adila with `--wait-reply-seconds` if operator approves using live bots.

## Status matrix

| Capability | Status |
|---|---|
| B2B transport | VERIFIED live |
| B2B reply collection | PARTIAL implemented; targeted tests pass |
| Receiver acceptance proof | IMPLEMENTED; local profile log/state lookup |
| Consultation ledger | IMPLEMENTED; append-only JSONL |
| Timeout fallback gate | IMPLEMENTED for `hermes send`; helper validates future fallback marker |
| Symmetric reply hash | IMPLEMENTED; rich reply envelopes include and validate payload hash |
| Repo docs | UPDATED |
| Wiki mirror | UPDATED |

## Stop conditions

Report `BLOCKED` instead of forcing completion if:

- a change requires gateway restart or live config mutation without operator approval;
- receiver proof cannot be collected without exposing secrets;
- tests require real Telegram network access in CI;
- fallback would happen before TTL/timeout expiry;
- B2B reply cannot be correlated to root trace.

---
title: "Build-Ready Packet: Telegram B2B Consultation Hardening"
description: "Implementation packet for trace-first, fallback-gated Telegram B2B council consultations."
---

# Build-Ready Packet: Telegram B2B Consultation Hardening

Packet status: **IMPLEMENTED / TARGETED TESTS PASS**
Date: 2026-06-29
Owner lane: Hermes Telegram B2B consultation reliability

## Objective

Turn Telegram B2B council consultations from “transport plus manual proof inspection” into a first-class, auditable workflow that waits for live replies, records proof, and blocks silent fallback.

## Current baseline

Verified live:

- Sayeeda → Ada B2B substantive reply: `processing_proof: reply_received`.
- Sayeeda → Makeda B2B substantive reply: `processing_proof: reply_received`.
- Sayeeda → Adila B2B substantive reply: `processing_proof: reply_received`.

Targeted tests currently pass for B2B send/gateway/tool behavior: `26 passed, 1 warning`.

The warning is unrelated to B2B: `DeprecationWarning: Inheritance class _PatchedApplication from web.Application is discouraged` from Hermes Relay bootstrap.

## Canonical docs

- ADR: `website/docs/developer-guide/adr/0001-telegram-b2b-consultation-hardening.md`
- Plan: `website/docs/developer-guide/telegram-b2b-consultation-hardening-plan.md`
- User-facing B2B doc: `website/docs/user-guide/messaging/telegram-bot-to-bot.md`
- Wiki checkpoint: `website/docs/wiki/telegram-b2b-consultation-hardening.md`

## Code paths

Primary implementation files:

- `hermes_cli/send_cmd.py`
- `gateway/telegram_b2b.py`
- `gateway/platforms/telegram.py`
- `gateway/platforms/base.py`
- `tools/send_message_tool.py`

Tests:

- `tests/hermes_cli/test_send_cmd_b2b.py`
- `tests/tools/test_send_message_telegram_b2b.py`
- `tests/gateway/test_telegram_bot_to_bot.py`

## Required changes

### A. Receiver proof lookup

Add a helper for local profile receiver proof.

Suggested function:

```python
def _lookup_b2b_receiver_proof(trace_id: str, to_profile: str) -> dict:
    ...
```

Output shape:

```json
{
  "receiver_processing_proof": "accepted|missing|not_checked",
  "receiver_profile": "ada",
  "receiver_evidence": {
    "source": "gateway_log|state_db",
    "timestamp": "...",
    "trace_id": "...",
    "line_hash": "sha256:..."
  }
}
```

Rules:

- Only inspect local profile paths under `~/.hermes/profiles/<profile>/`. JSON output includes sanitized metadata only, not raw log content or local paths.
- Sanitize log output; do not return raw unrelated log lines.
- If the profile path/log does not exist, return `not_checked`, not error.

### B. Consultation ledger

Add append-only JSONL ledger.

Suggested path:

```text
~/.hermes/state/b2b_consultations.jsonl
```

Suggested helper:

```python
def _record_b2b_consultation(entry: dict) -> None:
    ...
```

Rules:

- Append only.
- JSON serializable.
- No bot tokens, env vars, raw secrets, or unrelated log content.
- Include both success and timeout entries.

### C. Timeout path and fallback marker

Extend tests and output semantics:

- `processing_proof: reply_timeout` when no reply appears before wait deadline.
- No automatic fallback in `hermes send`.
- If a future fallback helper is added, require:
  - `reply_timeout` or explicit transport/receiver error;
  - original `trace_id`;
  - `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>` marker.

### D. Symmetric reply hash

Update `build_b2b_reply()` so replies carry rich envelope metadata like requests:

- `from_bot_username`
- `to_bot_username`
- `trace_id`
- `parent_trace_id`
- `purpose`
- `reply_to`
- `payload_hash`

Ensure parser validates the reply payload hash.

### E. Docs sync

Update:

- `website/docs/user-guide/messaging/telegram-bot-to-bot.md`
- `website/docs/developer-guide/telegram-b2b-consultation-hardening-plan.md`
- `website/docs/wiki/telegram-b2b-consultation-hardening.md`

Docs must say:

- `transport_sent` is not proof;
- `reply_received` is preferred live proof;
- fallback is degraded mode only after timeout/error;
- named Seven/profile consultation claims require proof.

## Acceptance criteria

- [x] `hermes send --b2b-envelope --requires-reply --wait-reply-seconds 60 --json` returns `reply_received` when a live reply arrives (live-proven baseline; unit path covered with temp state DB).
- [x] Timeout returns `reply_timeout` and does not run fallback.
- [x] Receiver proof field is present and classified.
- [x] Consultation ledger appends one redacted entry per send.
- [x] Reply envelopes include and validate payload hash.
- [x] Tests cover success, timeout, receiver proof, ledger write, reply hash, and fallback marker requirements.
- [x] Docs and wiki mirror are updated.

## Verification commands

Run from repo root:

```bash
python -m pytest \
  tests/hermes_cli/test_send_cmd_b2b.py \
  tests/tools/test_send_message_telegram_b2b.py \
  tests/gateway/test_telegram_bot_to_bot.py \
  -q -o 'addopts='

python -m py_compile \
  hermes_cli/send_cmd.py \
  gateway/telegram_b2b.py \
  tests/hermes_cli/test_send_cmd_b2b.py

git diff --check
```

Optional live smoke, only when live bot use is acceptable:

```bash
hermes send \
  --to 'telegram:@ada_engineering_bot' \
  --b2b-envelope \
  --from-profile sayeeda \
  --to-profile ada \
  --purpose b2b-hardening-smoke \
  --requires-reply \
  --wait-reply-seconds 60 \
  --ttl-seconds 180 \
  --file /tmp/brief.md \
  --json
```

## Non-goals

- Do not restart gateways.
- Do not mutate live profile configs.
- Do not change provider/auth/credential state.
- Do not weaken `require_envelope`.
- Do not allow unknown bot-origin dispatch.
- Do not make live Telegram network tests mandatory in CI.

## Handoff prompt

Use the handoff prompt requested by Travis in the chat deliverable or copy it from this packet.

---
title: "Build-Ready Packet: Telegram B2B Live Proof Rollout"
description: "Implementation packet for receiver-side proof discovery and multi-profile live closeout of Telegram B2B consultations."
---

# Build-Ready Packet: Telegram B2B Live Proof Rollout

Packet status: **PASS / LIVE PROOF VERIFIED**
Date: 2026-06-29
Implementation date: 2026-06-30
Predecessor phase: Telegram B2B Consultation Hardening
Predecessor commit: `6b210c8e1 feat: harden telegram b2b consultations`

## Mission

Make Telegram B2B consultation proof operationally complete across live profile bots. The predecessor phase proved live request/reply and reply hashing. This packet closes the remaining receiver-side evidence gap so operator output can show both:

- live consultation proof: `processing_proof=reply_received`; and
- receiver-side acceptance proof: `receiver_processing_proof=accepted` when local receiver evidence exists.

## Current proof baseline

Known-good local checks:

```bash
python -m pytest \
  tests/hermes_cli/test_send_cmd_b2b.py \
  tests/tools/test_send_message_telegram_b2b.py \
  tests/gateway/test_telegram_bot_to_bot.py \
  -q -o 'addopts='
# 34 passed, 1 warning

python -m py_compile \
  hermes_cli/send_cmd.py \
  gateway/telegram_b2b.py \
  tests/hermes_cli/test_send_cmd_b2b.py

git diff --check

cd website && npm run build
# [SUCCESS] Generated static files in "build".
# [SUCCESS] Generated static files in "build/zh-Hans".
```

Known-good live smoke:

```json
{
  "processing_proof": "reply_received",
  "envelope_trace_id": "f03b89dbed67401fb5f87321e127225a",
  "reply_trace_id": "52df90233be249aab76e413887e563bb",
  "reply_payload_hash": "sha256:109dd29c7255eeee59d9187a0ec23a5a6522600cfb052c52bdec61539c9d67b1",
  "fallback_used": false,
  "receiver_processing_proof": "missing"
}
```

Interpretation: live B2B is working; receiver-side proof discovery is the remaining gap.

## Canonical docs

- ADR: `website/docs/developer-guide/adr/0001-telegram-b2b-consultation-hardening.md`
- Predecessor hardening plan: `website/docs/developer-guide/telegram-b2b-consultation-hardening-plan.md`
- This rollout plan: `website/docs/developer-guide/telegram-b2b-live-proof-rollout-plan.md`
- This packet: `website/docs/developer-guide/build-ready/telegram-b2b-live-proof-rollout-packet.md`
- Wiki checkpoint: `website/docs/wiki/telegram-b2b-live-proof-rollout.md`
- User guide: `website/docs/user-guide/messaging/telegram-bot-to-bot.md`

## Primary files

Expected implementation files:

- `hermes_cli/send_cmd.py`
- `gateway/telegram_b2b.py`
- `gateway/platforms/telegram.py` only if receiver-side event emission must be made explicit
- `tools/send_message_tool.py` only if JSON output propagation needs adjustment

Expected tests:

- `tests/hermes_cli/test_send_cmd_b2b.py`
- `tests/gateway/test_telegram_bot_to_bot.py`
- `tests/tools/test_send_message_telegram_b2b.py`

Docs to update if behavior changes:

- `website/docs/developer-guide/telegram-b2b-live-proof-rollout-plan.md`
- `website/docs/developer-guide/build-ready/telegram-b2b-live-proof-rollout-packet.md`
- `website/docs/wiki/telegram-b2b-live-proof-rollout.md`
- `website/docs/user-guide/messaging/telegram-bot-to-bot.md`

## Required work

### 1. Receiver evidence discovery

Create a redacted discovery pass that answers:

- Where does each local receiver profile write gateway logs?
- Where does each local receiver profile write `state.db`?
- Does the receiver evidence include the original B2B trace id?
- Is evidence available to the sender process without crossing unsafe path boundaries?

Rules:

- Inspect only local profile-owned paths under `~/.hermes/profiles/<profile>/` unless a repo-documented Hermes state convention says otherwise.
- Do not print raw log lines.
- Do not print tokens, env vars, API keys, authorization headers, bot tokens, or secrets.
- Record source classes and sanitized proof shape only.

### 2. Receiver proof lookup hardening

Enhance `_lookup_b2b_receiver_proof(trace_id, to_profile)` only as needed.

Required output remains stable:

```json
{
  "receiver_processing_proof": "accepted|missing|not_checked",
  "receiver_profile": "ada",
  "receiver_evidence": {
    "source": "gateway_log|state_db",
    "trace_id": "...",
    "timestamp": "...",
    "line_hash": "sha256:..."
  }
}
```

Acceptance proof is allowed when:

- receiver evidence contains the exact root trace id; and
- evidence is from a receiver-owned local profile path/state row; and
- returned metadata is sanitized.

Do not classify `accepted` from sender-side reply alone. `reply_received` already proves live consultation; `receiver_processing_proof=accepted` must mean receiver-side evidence was found.

### 3. Structured receiver proof event if necessary

If existing receiver logs/state do not include durable trace evidence, add a minimal structured event at the receiver acceptance/dispatch point.

Constraints:

- Event must include trace id, receiver profile, source, timestamp.
- Event must not include raw prompt payload unless already intentionally stored as a normal message body.
- Event must not include credentials or config values.
- Event must not weaken loop guard behavior.

### 4. Multi-profile smoke matrix

When live bot use is acceptable, run smokes for:

| Profile | Bot | Required result |
|---|---|---|
| Ada | `@ada_engineering_bot` | `reply_received`, reply hash, ledger append, receiver proof classified |
| Makeda | configured Makeda bot | `reply_received`, reply hash, ledger append, receiver proof classified |
| Adila | configured Adila bot | `reply_received`, reply hash, ledger append, receiver proof classified |

If a bot is offline or gateway reload is required, report that row as `BLOCKED`, not failed implementation.

### 5. Docs and build

Update the user guide and Wiki only for behavior that actually changes. Then run Docusaurus build.

Keep these semantics unchanged:

- `transport_sent` is not consultation proof.
- `reply_received` is preferred live proof.
- `receiver_processing_proof=accepted` is receiver-side acceptance/dispatch evidence.
- `reply_timeout` is degraded/no-live-reply proof and does not authorize silent synthesis.
- Profile-scoped CLI fallback is degraded mode only after timeout/error and must carry the explicit fallback marker.

## Implementation checkpoint

Implemented on 2026-06-30:

- `_lookup_b2b_receiver_proof()` now accepts only receiver-owned local proof under `~/.hermes/profiles/<profile>/`.
- Gateway log proof requires a structured `B2B_RECEIVER_PROOF` line or legacy accepted-dispatch line with exact trace; returned metadata is limited to `source`, `trace_id`, optional `timestamp`, and `line_hash`.
- Receiver `state.db` proof requires a parseable B2B envelope for the receiver profile with exact trace/root match.
- Receiver gateways now append a minimal profile-local structured event (`state/b2b_receiver_proofs.jsonl`) at accepted dispatch; the event includes only schema/proof/trace/profile/source/timestamp and no payload/config/secret values.
- Invalid or traversal profile keys return `not_checked`; missing proof remains `missing`.

Redacted source audit for the latest supplied Ada trace found sanitized Ada gateway-log proof and receiver `state.db` proof. Fresh live smokes for Ada, Makeda, Amara, Shifa, Lakshmi, and Adila then returned `reply_received`, reply `payload_hash`, `receiver_processing_proof=accepted`, and ledger `fallback.used=false`. No live gateway was restarted or reloaded in this phase.

## Acceptance criteria

- [x] Receiver proof source audit is documented in the handoff without secrets.
- [x] `_lookup_b2b_receiver_proof()` returns `accepted` from a receiver log proof with line hash.
- [x] `_lookup_b2b_receiver_proof()` returns `accepted` from a receiver state DB proof.
- [x] `_lookup_b2b_receiver_proof()` rejects invalid/traversal profile keys as `not_checked`.
- [x] Missing receiver evidence remains `missing`, not a crash.
- [x] B2B targeted tests remain green.
- [x] Live Ada smoke returns `processing_proof=reply_received` and reply `payload_hash` when live tests are authorized.
- [x] At least one live smoke returns `receiver_processing_proof=accepted`, or the phase is closed as PARTIAL with an exact operational blocker.
- [x] Ledger appends redacted entries with `fallback.used=false` for synthetic send/timeout coverage.
- [x] Ledger appends redacted entries with `fallback.used=false` for live smokes.
- [x] `npm run build` succeeds if docs/sidebars changed.
- [x] No gateway restart/systemd/cron/provider/config mutation occurs without explicit Travis authorization.

## Verification commands

From repo root:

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

If docs changed:

```bash
cd website && npm run build
```

Optional live smoke template:

```bash
cat > /tmp/b2b-live-proof-rollout-smoke.md <<'EOF'
Telegram B2B live proof rollout smoke: reply with concise confirmation that request/reply, payload hash, and consultation ledger remain healthy. Include token B2B_LIVE_PROOF_ROLLOUT_OK.
EOF

hermes send \
  --to 'telegram:@ada_engineering_bot' \
  --b2b-envelope \
  --from-profile sayeeda \
  --to-profile ada \
  --purpose b2b-live-proof-rollout-smoke \
  --requires-reply \
  --wait-reply-seconds 60 \
  --ttl-seconds 180 \
  --file /tmp/b2b-live-proof-rollout-smoke.md \
  --json
```

## Closeout requirements

Final report must include:

- changed files;
- exact verification command outputs;
- live smoke trace IDs if run;
- ledger proof tail with secrets redacted;
- receiver proof classification by profile;
- whether gateway restart/reload was needed but not authorized;
- residual gaps;
- commit hash if committed.

## Non-claims

This packet does not claim:

- all Seven bots are live;
- receiver proof is accepted before implementation/live proof;
- profile gateways have been restarted;
- fallback is safe to run silently;
- CI should depend on live Telegram network access.

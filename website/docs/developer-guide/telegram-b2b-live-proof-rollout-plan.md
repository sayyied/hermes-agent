---
title: "Phase Plan: Telegram B2B Live Proof Rollout"
description: "Successor phase plan for turning Telegram B2B hardening into profile-wide live proof with receiver evidence, rich reply hashes, and operator closeout gates."
---

# Phase Plan: Telegram B2B Live Proof Rollout

Phase status: **PASS / LIVE PROOF VERIFIED**
Date: 2026-06-29
Implementation date: 2026-06-30
Predecessor commit: `6b210c8e1 feat: harden telegram b2b consultations`
Owner lane: Hermes Telegram B2B consultation reliability

## Objective

Close the remaining operational proof gap after Telegram B2B consultation hardening: repeated live `reply_received` already proves request/reply works, and the second live smoke proved reply `payload_hash` is now present. This phase makes receiver-side acceptance proof reliably discoverable across profile homes and turns the live proof path into a documented operator closeout gate for all enabled Seven/profile bots.

## Current baseline

Verified in the predecessor lane:

- `hermes send --b2b-envelope --requires-reply --wait-reply-seconds N --json` returns `processing_proof: reply_received` for live Ada smoke.
- Repeated live arbitrary-topic smoke returned a rich reply payload hash:
  - request trace: `f03b89dbed67401fb5f87321e127225a`
  - reply trace: `52df90233be249aab76e413887e563bb`
  - reply payload hash: `sha256:109dd29c7255eeee59d9187a0ec23a5a6522600cfb052c52bdec61539c9d67b1`
- Consultation ledger appended `schema: hermes_b2b_consultation_v1` with `fallback.used: false`.
- Targeted B2B tests pass: `34 passed, 1 warning`.
- Docusaurus build succeeds after sidebar doc-id fix.

Remaining gap:

- Live reply proof is strong, but `receiver_processing_proof` still reports `missing` for Ada from the sender/root profile lookup. That means the sender could not discover a receiver-local gateway log/state-db acceptance record under its current local proof search paths. This is not a request/reply failure, but it is an observability/proof completeness gap.

## Hard boundaries

This phase does **not** authorize:

- restarting gateways;
- mutating systemd units;
- mutating cron;
- changing provider/auth/credential state;
- disabling `require_envelope`;
- setting `unknown_bot_policy` to `allow`;
- bypassing loop guards;
- making live Telegram network tests mandatory in CI;
- treating generic delegated subagents as Seven/profile consultation proof.

Gateway restart/reload is an explicit operator side effect. If live profile gateways need reload to pick up new code, stop and ask Travis unless he has already authorized that operational step in the current session.

## Phase scope

### In scope

1. Discover actual receiver evidence locations for local profile gateways without exposing secrets.
2. Extend receiver proof lookup so it can classify acceptance as `accepted` when receiver evidence exists in approved local profile state/log paths.
3. Add structured/sanitized receiver-side proof events if existing logs/state do not expose a reliable trace marker.
4. Add tests for every accepted/missing/not_checked path and for path traversal/secret redaction.
5. Add an operator live-proof checklist for Ada, Makeda, and Adila, plus optional additional Seven profiles when configured.
6. Update docs and Wiki with the proof hierarchy:
   - `reply_received` is live consultation proof;
   - receiver proof is receiver-side acceptance/dispatch evidence;
   - `transport_sent` alone is not consultation proof;
   - fallback remains degraded and explicit only.

### Out of scope

- New profile configuration schema unless discovery proves current state/log paths cannot support receiver proof.
- Live CI network tests.
- Gateway supervision/systemd changes.
- Any credential/provider changes.
- General Seven orchestration redesign.

## Capability ledger

| Capability | Status | Implementation path | Verification |
|---|---:|---|---|
| Live request/reply proof | VERIFIED baseline | `hermes_cli/send_cmd.py`, `gateway/telegram_b2b.py` | live Ada smoke with `processing_proof=reply_received` |
| Rich reply payload hash live | VERIFIED baseline | `build_b2b_reply()`, parser hash validation | repeated Ada smoke produced reply `payload_hash` |
| Receiver proof lookup | IMPLEMENTED | `_lookup_b2b_receiver_proof()` | synthetic log/state/event tests pass; Ada historical trace now classifies `accepted` |
| Receiver evidence discovery | VERIFIED | local profile path/state/log audit; no secrets | source classes only: profile gateway log, profile `state.db`, optional receiver proof JSONL |
| Receiver proof accepted live | VERIFIED | proof lookup and structured receiver-side event | Ada/Makeda/Amara/Shifa/Lakshmi/Adila live smokes returned `receiver_processing_proof=accepted`, `reply_received`, reply `payload_hash`, and ledger `fallback.used=false` |
| Multi-profile closeout | REQUIRED | operator smoke matrix | Ada/Makeda/Amara/Shifa/Lakshmi/Adila rows with trace IDs, reply status, receiver proof status |
| Fallback guard | VERIFIED baseline | `validate_b2b_fallback_marker()` | targeted tests |
| Ledger redaction | VERIFIED baseline | `_record_b2b_consultation()` | unit tests + live ledger tail |
| Docs build | VERIFIED baseline | `website/sidebars.ts`, docs | `npm run build` exit 0 |

### Implementation checkpoint: 2026-06-30

Receiver proof lookup now checks only receiver-owned local profile evidence under `~/.hermes/profiles/<profile>/`:

| Source class | Sanitized shape | Acceptance rule |
|---|---|---|
| Structured receiver proof JSONL | `trace_id`, `receiver_profile`, `source`, `timestamp` | `proof=accepted` and exact trace/profile match |
| Receiver gateway log | `trace_id`, `timestamp`, `line_hash` | structured `B2B_RECEIVER_PROOF` line or legacy accepted-dispatch log with exact trace |
| Receiver `state.db` | `trace_id`, `timestamp` | message content parses as a B2B envelope for the receiver and exact trace/root match |

Redacted discovery for target trace `f03b89dbed67401fb5f87321e127225a` found Ada receiver-owned evidence in gateway log and `state.db`; the final live closeout then proved Ada, Makeda, Amara, Shifa, Lakshmi, and Adila with fresh trace IDs, `reply_received`, reply `payload_hash`, `receiver_processing_proof=accepted`, and ledger `fallback.used=false`. No raw log lines, local path details, tokens, env vars, bot tokens, API keys, authorization headers, credentials, or secrets are required for classification. No gateway restart/reload was performed.

## Acceptance-to-verification map

| Acceptance criterion | Required proof |
|---|---|
| Receiver evidence locations are discovered without leaking secrets | Redacted audit note in the phase handoff; no raw tokens/env values in output |
| Receiver proof helper classifies local proof correctly | Unit tests for `accepted`, `missing`, `not_checked`, path traversal, log hash, state DB source |
| Existing B2B request/reply behavior remains intact | Targeted pytest command remains green |
| Live B2B still returns `reply_received` | At least one live smoke after changes, if live bot use is approved |
| Rich reply hash remains present | Live smoke output includes reply `payload_hash`, or if a gateway is not reloaded, report as operational blocker |
| Receiver proof accepted is proven or explicitly blocked | Live smoke returns `receiver_processing_proof=accepted`; otherwise document exact evidence path blocker and do not claim full receiver-proof PASS |
| Docusaurus docs remain buildable | `npm run build` exit 0; unrelated pre-existing warnings may remain |
| No fallback is run silently | Timeout test and ledger record keep `fallback.used=false` unless explicit degraded marker is used |

## Product Surface Coverage Matrix

This is an operator/CLI/docs lane, not a UI product lane.

| Surface / flow | Required states | Proof artifact | Status |
|---|---|---|---|
| `hermes send --b2b-envelope --json` success output | transport sent, reply received, receiver proof, reply hash, ledger | CLI JSON + pytest | PARTIAL: receiver proof live accepted missing |
| Timeout/no-fallback output | reply timeout, warning, no fallback | pytest timeout case | VERIFIED baseline |
| Consultation ledger | received, timeout, redacted fallback state | unit test + live JSONL tail | VERIFIED baseline |
| Docs website | English + zh-Hans static build | `npm run build` | VERIFIED baseline |
| Operator closeout checklist | profile rows and proof hierarchy | this plan + packet | BUILD-READY |

## Implementation order

1. **Audit receiver proof sources**
   - Inspect only local `~/.hermes/profiles/<profile>/` paths and known state/log patterns.
   - Do not print raw log lines or secrets.
   - Record candidate source classes, not sensitive values.

2. **Patch receiver proof lookup if needed**
   - Prefer structured receiver-side events or state DB rows keyed by trace id.
   - Keep `accepted|missing|not_checked` stable.
   - Include only sanitized metadata: profile, source, timestamp, trace id, line hash.

3. **Add/extend tests**
   - Tests must use temp `HERMES_HOME` and synthetic logs/DBs.
   - Include negative cases: invalid profile key, traversal attempt, absent profile, unrelated log content, secret-looking strings.

4. **Run local verification**
   - Targeted B2B tests.
   - `py_compile`.
   - `git diff --check`.
   - `npm run build` if docs changed.

5. **Run live smoke only if acceptable**
   - Use Ada first.
   - Then Makeda and Adila if profile bots are live and this session authorizes live checks.
   - Do not restart gateways unless explicitly authorized.

6. **Closeout**
   - Update the build-ready packet and Wiki checkpoint with actual proof.
   - Commit only this lane’s files.
   - Report exact command outputs and residual gaps.

## Stop conditions

Stop and report PARTIAL/BLOCKED if:

- receiver evidence requires a gateway restart and Travis has not authorized restart;
- receiver evidence exists only outside local profile paths and would require cross-profile config mutation;
- proof lookup would need raw log content or secrets to pass;
- live reply degrades to `reply_timeout` unexpectedly;
- any change weakens `require_envelope`, unknown bot policy, loop guards, or fallback provenance.

## Closeout verdict language

Use this exact shape:

`Phase PASS for live Telegram B2B proof rollout only if reply_received, reply payload hash, ledger append, and receiver_processing_proof=accepted are proven for the target profile set. If receiver proof remains missing, report PARTIAL: live consultation works, but receiver-side acceptance evidence remains undiscovered or operationally blocked.`

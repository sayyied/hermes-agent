---
sidebar_position: 2
title: "Telegram Bot-to-Bot Messaging"
description: "Configure Telegram bot-to-bot DMs safely, with Hermes envelope, trust, dedupe, TTL, depth, trace, and rate-limit guards to prevent autonomous reply loops"
---

# Telegram Bot-to-Bot Messaging

Telegram can deliver private messages from one bot to another bot, but Hermes must treat that transport as high-risk. Two autonomous agents that can both reply can create an infinite loop unless Hermes owns identity, trust, message envelopes, deduplication, chain lifetime, depth, trace, and rate limits before dispatching anything to an agent.

This page documents the safe configuration and implementation contract for Hermes profile/council bots that need to message each other over Telegram direct messages.

## Status and safety posture

Bot-to-bot messaging should be enabled in stages:

1. **Transport-only send**: allow an operator-directed Hermes send to `telegram:@TargetBotUsername`.
2. **Bot-origin detection**: mark inbound Telegram messages from bots as `source.is_bot=true` and capture the sender bot id and username.
3. **Trust gate**: drop or quarantine messages from unknown bots before agent dispatch.
4. **Envelope gate**: require a `Hermes-B2B v1` envelope for autonomous bot-to-bot turns.
5. **Loop guard**: dedupe, TTL, depth, trace, root lifetime, chain-count, and pair-rate-limit checks must pass before agent dispatch.
6. **Safe reply wrapper**: autonomous replies must go through a wrapper that creates the next envelope and enforces policy. Raw bot-username sends remain operator-directed only.

Default posture: keep bot-to-bot autonomous replies disabled until transport, bot detection, envelope parsing, and loop guard tests pass.

## Telegram requirements

For private bot DMs:

- Enable **Bot-to-Bot Communication Mode** in BotFather for both the sending bot and the receiving bot.
- Send via Bot API `sendMessage` with `chat_id` set to the recipient bot username, for example `@ada_engineering_bot`.
- A bot username target is a string, not an integer chat id. Do not cast `@username` through `int(...)`.
- Do not attach `message_thread_id`, `direct_messages_topic_id`, `business_connection_id`, or `allow_paid_broadcast` to ordinary `@username` bot DMs unless a separate Telegram context explicitly proves one is required.

For group bot-to-bot interactions:

- Use explicit addressing such as `/command@TargetBot` or direct replies.
- Whether bots receive broader bot-origin group traffic depends on Bot-to-Bot mode plus group permissions, privacy mode, and admin status.
- Group behavior must remain separate from private bot DM routing. Do not reuse private-DM username routing rules for forum topics or private topics.

## Hermes target syntax

Hermes should accept explicit Telegram bot username targets in this shape:

```text
telegram:@ada_engineering_bot
telegram:@makeda_research_bot
```

Expected send behavior:

- Preserve existing numeric chat id routing for human DMs, groups, supergroups, topics, and home channels.
- Parse `telegram:@username` as a Telegram username target.
- Pass `chat_id='@username'` to Telegram `sendMessage`.
- Reject or clearly fail closed on `telegram:@username:<thread>` unless Telegram documents a valid thread/topic shape for bot username DMs.
- Omit Telegram topic parameters for ordinary username DMs.

## Operator B2B envelope sends

Plain `hermes send --to telegram:@ada_engineering_bot --file brief.md` proves Telegram transport only. It does not prove the receiving Hermes gateway accepted or dispatched the brief when `bot_to_bot.require_envelope: true`.

Use the envelope wrapper for council/profile consultations:

```bash
hermes send \
  --to telegram:@ada_engineering_bot \
  --b2b-envelope \
  --from-profile sayeeda \
  --to-profile ada \
  --purpose audit \
  --requires-reply \
  --wait-reply-seconds 60 \
  --file /tmp/brief.md \
  --json
```

The command resolves `--to-profile` through `gateway.platforms.telegram.extra.bot_to_bot.trusted_bots`, wraps the body in a `Hermes-B2B v1` envelope with `envelope_type: hermes_bot_to_bot_v1`, profile/bot identities, `trace_id`, TTL/expiry, purpose, reply requirement, and `payload_hash`, then sends via Bot API `sendMessage(chat_id='@target_bot')`.

JSON output reports transport and proof status separately:

- `transport_sent`: whether Telegram accepted the outbound send.
- `telegram_message_id`: Telegram message id when available.
- `envelope_trace_id`: request trace id.
- `target_profile` / `target_bot`: resolved receiver.
- `processing_proof`: `reply_received`, `reply_timeout`, or `unknown` when no wait was requested.
- `receiver_processing_proof`: `accepted`, `missing`, or `not_checked` from sanitized local receiver profile proof when available. Accepted proof requires receiver-owned evidence under the receiver profile home: a structured receiver proof event, a structured gateway acceptance log line (returned only as `line_hash`), or a receiver `state.db` B2B envelope row with the exact trace.
- `receiver_evidence`: sanitized receiver metadata (`source`, `trace_id`, optional `timestamp`, and log `line_hash`), never raw log content, local paths, payload bodies, config values, or secrets.
- `b2b_reply`: returned reply envelope proof when `processing_proof=reply_received`, including the reply payload hash when present.
- `warning`: present only for transport-only or timeout states where consultation proof is incomplete.

A valid live council consultation prefers a structured B2B reply envelope rooted at the request trace (`processing_proof=reply_received`). Receiver proof is useful acceptance evidence, but `transport_sent` and Telegram `message_id` alone are not consultation proof.

If the send returns a Telegram message id but receiver logs show `missing_envelope`, the verdict is PARTIAL/BLOCKED, not PASS. If no reply arrives before `--wait-reply-seconds`, `hermes send` returns `processing_proof=reply_timeout` and does not run fallback. A profile-scoped CLI fallback is degraded mode only after timeout or explicit transport/receiver error; it must include `FALLBACK_AFTER_B2B_TIMEOUT trace_id=<id>`, report the timeout/error evidence, profile, command, and session id, and never synthesize a Seven agent response as if it were live B2B.

## Configuration shape

Configure policy under the Telegram platform config. Keep `enabled: false` until the implementation and tests are in place.

```yaml
gateway:
  platforms:
    telegram:
      extra:
        bot_to_bot:
          enabled: false
          default_policy: notify_only
          require_envelope: true
          unknown_bot_policy: quarantine
          max_depth: 3
          max_chain_messages: 8
          max_chain_seconds: 120
          pair_rate_limit_seconds: 5
          # Optional. Omit for profile-scoped persistent loop state under ~/.hermes/state/.
          # Set to "" only for isolated tests or deliberate volatile state.
          state_path: ~/.hermes/state/telegram_b2b_sayeeda.json
          trusted_bots:
            ada:
              username: "@ada_engineering_bot"
              profile: "ada"
              allow_inbound: true
              allow_outbound: true
            makeda:
              username: "@makeda_research_bot"
              profile: "makeda"
              allow_inbound: true
              allow_outbound: true
```

Recommended policy meanings:

- `enabled`: turns bot-to-bot policy handling on. It should not imply autonomous replies are globally allowed unless the loop guard is active.
- `default_policy`: default handling for bot-origin messages that are trusted but not explicitly actionable. Use `notify_only` or `quarantine` as the conservative default.
- `require_envelope`: requires a valid Hermes B2B envelope for autonomous bot-to-bot messages.
- `unknown_bot_policy`: `drop`, `quarantine`, or `notify_only`; never dispatch unknown bots directly to the agent.
- `max_depth`: maximum autonomous reply depth for a chain.
- `max_chain_messages`: maximum number of messages accepted under one root chain id.
- `max_chain_seconds`: maximum age of a root chain.
- `pair_rate_limit_seconds`: minimum delay between accepted autonomous turns for the same sender/receiver pair.
- `state_path`: optional JSON state file for bounded dedupe/root/rate state across restarts. Omit for the default profile-scoped path; set to an empty string only when deliberate volatile state is required.
- `trusted_bots`: allowlist by stable profile key, Telegram username, and inbound/outbound direction.

## Envelope format

Autonomous bot-to-bot messages should include a visible plain-text envelope before the human/model payload. The exact serialization can evolve, but the required fields should be stable.

```text
Hermes-B2B v1
id: 01HYEXAMPLEMESSAGEID
root: 01HYEXAMPLEROOTID
from: ada
to: makeda
type: request
depth: 1
ttl: 2
trace: sayeeda,ada
requires_reply: true
created_at: 2026-05-26T12:00:00Z
expires_at: 2026-05-26T12:02:00Z

Payload:
Please verify this source claim and respond with citations only.
```

Required semantics:

- `id`: globally unique message id used for dedupe.
- `root`: chain id shared by all messages in the interaction.
- `from`: sending Hermes profile key.
- `to`: receiving Hermes profile key.
- `type`: `request`, `reply`, `notify`, `handoff`, or another explicit policy-known type.
- `depth`: current autonomous depth; increment on every autonomous reply.
- `ttl`: remaining autonomous reply budget; decrement on every autonomous reply.
- `trace`: ordered list of profile keys that have handled this chain.
- `requires_reply`: whether the receiver is allowed/requested to reply.
- `created_at`: message creation timestamp.
- `expires_at`: hard expiry; expired messages are dropped or quarantined before agent dispatch.
- `payload_hash`: SHA-256 integrity hash for rich request and reply envelopes; parsers reject mismatches.

Rich reply envelopes also carry `message_type=reply`, `trace_id`, `parent_trace_id`, `purpose`, optional bot usernames, optional `reply_to`, and `payload_hash` so reply integrity is symmetric with request integrity.

## Inbound loop guard

Run the loop guard before creating or dispatching an agent turn. A bot-origin message must not reach the model just because Telegram delivered it.

Drop or quarantine before agent dispatch when any condition is true:

- Sender is a bot and bot-to-bot handling is disabled.
- Sender is a bot but not present in `trusted_bots`.
- Trusted sender has `allow_inbound: false`.
- Envelope is required but missing.
- Envelope is malformed or signed/serialized incorrectly once signatures are added.
- Envelope `id` was already seen.
- Chain `root` is closed.
- Chain `root` is expired or older than `max_chain_seconds`.
- Chain `root` already reached `max_chain_messages`.
- `depth` exceeds `max_depth`.
- `ttl <= 0` and `requires_reply` is true.
- Current profile key already appears in `trace`.
- `to` does not match the receiving profile key.
- Sender/receiver pair violates `pair_rate_limit_seconds`.
- Message type is unknown or disallowed by policy.

True suppression means **no send**. Never suppress loops by sending blank messages, zero-width characters, whitespace-only text, `(empty)`, `No response needed`, `Going silent`, heart/presence markers, runtime banners, or status payloads. Every relayable payload can become loop fuel.

## Safe reply wrapper

Autonomous bot-to-bot replies must go through a dedicated wrapper. The wrapper owns the policy mutation; individual agents should not handcraft raw envelopes.

Wrapper responsibilities:

1. Verify the inbound envelope passed the guard.
2. Refuse to reply if `requires_reply` is false.
3. Refuse to reply if `ttl <= 0` or max depth would be exceeded.
4. Create a new message `id`.
5. Preserve `root`.
6. Set `from` to the current profile key and `to` to the next trusted target.
7. Increment `depth`.
8. Decrement `ttl`.
9. Append current profile key to `trace`.
10. Set fresh `created_at` and bounded `expires_at`.
11. Send using the Telegram username target only if outbound is allowed for that target.
12. Record the dedupe id and chain counter before or atomically with sending when possible.

## Pseudo-flow

```python
def handle_telegram_update(message):
    source = build_session_source(message)
    source.is_bot = bool(message.from_user and message.from_user.is_bot)
    source.bot_username = message.from_user.username if source.is_bot else None

    if not source.is_bot:
        return dispatch_human_message(message, source)

    policy = load_telegram_bot_to_bot_policy()
    decision = evaluate_bot_to_bot_guard(message, source, policy)

    if decision.action == "drop":
        return None
    if decision.action == "quarantine":
        record_quarantine(message, decision.reason)
        return None
    if decision.action == "notify_only":
        record_operator_notification(message, decision.reason)
        return None

    return dispatch_agent_message(message, source, b2b_envelope=decision.envelope)
```

```python
def send_b2b_reply(inbound_envelope, target_key, payload):
    outbound = build_next_envelope(
        root=inbound_envelope.root,
        from_key=current_profile_key(),
        to_key=target_key,
        depth=inbound_envelope.depth + 1,
        ttl=inbound_envelope.ttl - 1,
        trace=[*inbound_envelope.trace, current_profile_key()],
    )
    assert_loop_policy_allows_send(outbound)
    return telegram_send_message(chat_id=trusted_bot_username(target_key), text=serialize(outbound, payload))
```

## Rollout checklist

### Slice 1: Transport only

- Add `telegram:@username` target parsing.
- Ensure username targets are not cast to integers.
- Ensure topic parameters are omitted for username DMs.
- Add parser and sender tests.
- Manually smoke-test one operator-directed message from one bot to another.

### Slice 2: Bot-origin detection

- Set `SessionSource.is_bot` from `message.from_user.is_bot`.
- Capture bot id and username on the source metadata.
- Add tests for human messages and bot messages.
- Keep autonomous bot replies disabled.

### Slice 3: Trust policy

- Add `extra.bot_to_bot` config parsing.
- Implement trusted bot lookup by username/profile key.
- Drop or quarantine unknown bots before agent dispatch.
- Add tests for disabled mode, unknown bot, trusted bot, inbound disallowed, and notify-only policy.

### Slice 4: Envelope and loop guard

- Implement `Hermes-B2B v1` parse/serialize.
- Implement dedupe store, root chain state, TTL, depth, trace, expiry, chain count, and pair-rate-limit checks.
- Add guard tests for every hard stop.
- Verify drops occur before agent construction/dispatch.

### Slice 5: Safe reply wrapper

- Add a dedicated autonomous B2B send path.
- Ensure it mutates envelope fields correctly.
- Ensure raw `send_message` to `telegram:@username` remains operator-directed unless explicitly called by the B2B wrapper.
- Add one-way, ttl=1 request/reply smoke tests for each trusted pair before enabling broader council routing.

### Slice 6: Council enablement

- Add trusted bot entries profile by profile.
- Start with one pair and `max_depth: 1` or `ttl: 1`.
- Expand only after logs show no duplicate/replay/loop warnings.
- Keep a kill switch: `enabled: false` must immediately stop bot-origin autonomous dispatch.

## Test matrix

Required tests:

- Parser accepts `telegram:@botname`.
- Parser keeps numeric `telegram:<chat_id>` and `telegram:<chat_id>:<thread_id>` behavior unchanged.
- Parser rejects or fails closed on `telegram:@botname:<thread>`.
- Sender passes `chat_id='@botname'` without integer casting.
- Sender omits `message_thread_id` and `direct_messages_topic_id` for username DMs.
- Human Telegram messages set `source.is_bot=false`.
- Bot Telegram messages set `source.is_bot=true` and capture bot metadata.
- Disabled bot-to-bot mode drops or quarantines bot-origin messages.
- Unknown bot is dropped or quarantined before agent dispatch.
- Trusted bot with `allow_inbound: false` is not dispatched.
- Missing envelope is rejected when `require_envelope: true`.
- Malformed envelope is rejected.
- Duplicate `id` is rejected.
- Expired root is rejected.
- Over-age root is rejected.
- Max chain message count is enforced.
- Over-depth message is rejected.
- TTL-exhausted message requesting a reply is rejected.
- Self in trace is rejected.
- Pair rate limit is enforced.
- Safe reply wrapper increments depth, decrements ttl, preserves root, and appends trace.
- Ordinary human Telegram DMs still work.
- Telegram group mention gates still work.
- `/command@botname` still works.
- Reply-to-bot triggers still work.
- Forum topics and private topics still route with existing logic.
- `send_message(action='list')` still works.

## Operational diagnostics

When verifying a live setup, collect evidence without exposing secrets:

```bash
hermes config path
hermes config env-path
hermes gateway status
grep -i "bot_to_bot\|Hermes-B2B\|telegram:@\|is_bot\|quarantine\|dedupe\|rate" ~/.hermes/logs/gateway.log | tail -100
```

Do not restart a live gateway merely to inspect configuration. Restart only when the operator explicitly approves and a code/config change requires it.

## Common failure modes

### Username target cast to int

Symptom: `telegram:@target_bot` fails before Telegram send.

Fix: route username targets as strings and only cast numeric chat ids.

### Topic parameters attached to username DMs

Symptom: Telegram rejects a bot DM with topic/thread errors.

Fix: omit `message_thread_id` and `direct_messages_topic_id` for `chat_id='@username'` sends.

### Unknown bot reaches the model

Symptom: a bot-origin message creates a normal Hermes agent turn.

Fix: run trusted-bot policy before session dispatch and fail closed.

### Reply loop is suppressed with visible filler

Symptom: blank-looking messages, zero-width characters, hearts, `No response needed`, or runtime/status text keep getting quoted and reprocessed.

Fix: suppression must produce no outbound message at all.

### Trace/self-loop not enforced

Symptom: the same profile appears twice in a chain and keeps replying.

Fix: reject any inbound envelope whose `trace` already contains the current profile key.

## Minimal safe example

A conservative first live test uses ttl=1 and one trusted pair:

```yaml
gateway:
  platforms:
    telegram:
      extra:
        bot_to_bot:
          enabled: true
          default_policy: quarantine
          require_envelope: true
          unknown_bot_policy: quarantine
          max_depth: 1
          max_chain_messages: 2
          max_chain_seconds: 60
          pair_rate_limit_seconds: 10
          trusted_bots:
            ada:
              username: "@ada_engineering_bot"
              profile: "ada"
              allow_inbound: true
              allow_outbound: true
```

Expected result:

- A human/operator can send one directed request to the trusted bot.
- The receiving bot may produce at most one guarded reply if the envelope permits it.
- Any duplicate, expired, over-depth, ttl-exhausted, unknown-bot, or self-trace message is dropped or quarantined with no reply.

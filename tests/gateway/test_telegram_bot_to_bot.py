from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from gateway.config import Platform, PlatformConfig
from gateway.platforms.base import MessageEvent, MessageType
from plugins.platforms.telegram.adapter import TelegramAdapter
from gateway.session import SessionSource
from gateway.telegram_b2b import (
    BotToBotEnvelope,
    BotToBotLoopGuard,
    BotToBotPolicy,
    build_b2b_request,
    build_b2b_reply,
    parse_b2b_envelope,
    serialize_b2b_envelope,
)


def _envelope(
    *,
    msg_id="msg-1",
    root="root-1",
    from_key="ada",
    to_key="sayeeda",
    depth=1,
    ttl=2,
    trace="ada",
    requires_reply="true",
    created_at=None,
    expires_at=None,
):
    now = datetime.now(timezone.utc)
    created_at = created_at or now
    expires_at = expires_at or now + timedelta(seconds=60)
    return "\n".join(
        [
            "Hermes-B2B v1",
            f"id: {msg_id}",
            f"root: {root}",
            f"from: {from_key}",
            f"to: {to_key}",
            "type: request",
            f"depth: {depth}",
            f"ttl: {ttl}",
            f"trace: {trace}",
            f"requires_reply: {requires_reply}",
            f"created_at: {created_at.isoformat().replace('+00:00', 'Z')}",
            f"expires_at: {expires_at.isoformat().replace('+00:00', 'Z')}",
            "",
            "Payload:",
            "check this",
        ]
    )


def _policy(*, autonomous=False, max_depth=3, max_chain_messages=8, pair_rate_limit_seconds=0, state_path=""):
    return BotToBotPolicy.from_extra(
        {
            "bot_to_bot": {
                "enabled": True,
                "autonomous_replies_enabled": autonomous,
                "profile": "sayeeda",
                "max_depth": max_depth,
                "max_chain_messages": max_chain_messages,
                "pair_rate_limit_seconds": pair_rate_limit_seconds,
                "state_path": state_path,
                "trusted_bots": {
                    "ada": {
                        "username": "@ada_engineering_bot",
                        "profile": "ada",
                        "allow_inbound": True,
                        "allow_outbound": True,
                    },
                    "makeda": {
                        "username": "@makeda_research_bot",
                        "profile": "makeda",
                        "allow_outbound": True,
                    },
                    "adila": {
                        "username": "@adila_quality_bot",
                        "profile": "adila",
                        "allow_outbound": False,
                    },
                },
            }
        }
    )


def test_parse_b2b_envelope_extracts_required_fields():
    env = parse_b2b_envelope(_envelope())
    assert env.id == "msg-1"
    assert env.root == "root-1"
    assert env.from_key == "ada"
    assert env.to_key == "sayeeda"
    assert env.depth == 1
    assert env.ttl == 2
    assert env.trace == ("ada",)
    assert env.requires_reply is True
    assert env.payload == "check this"


def test_build_and_parse_rich_b2b_request_envelope_with_payload_hash():
    outbound = build_b2b_request(
        target_key="ada",
        payload="review this safely",
        policy=_policy(autonomous=True),
        purpose="audit",
        requires_reply=True,
        from_bot_username="@sayy_herm_bot",
        now_fn=lambda: datetime.fromtimestamp(1000.0, timezone.utc),
        id_fn=lambda: "trace-rich-1",
    )

    assert outbound.target_username == "@ada_engineering_bot"
    assert "Hermes-B2B v1" in outbound.text
    assert "hermes_bot_to_bot_v1" in outbound.text
    parsed = parse_b2b_envelope(outbound.text)
    assert parsed.trace_id == "trace-rich-1"
    assert parsed.from_key == "sayeeda"
    assert parsed.from_bot_username == "@sayy_herm_bot"
    assert parsed.to_key == "ada"
    assert parsed.to_bot_username == "@ada_engineering_bot"
    assert parsed.purpose == "audit"
    assert parsed.requires_reply is True
    assert parsed.payload == "review this safely"
    assert parsed.payload_hash and parsed.payload_hash.startswith("sha256:")


def test_telegram_trigger_cleaner_preserves_b2b_protocol_mentions():
    outbound = build_b2b_request(
        target_key="ada",
        payload="review this safely",
        policy=_policy(autonomous=True),
        purpose="audit",
        requires_reply=False,
        from_bot_username="@sayy_herm_bot",
        now_fn=lambda: datetime.fromtimestamp(1000.0, timezone.utc),
        id_fn=lambda: "trace-rich-cleaner",
    )
    adapter = TelegramAdapter.__new__(TelegramAdapter)
    adapter._bot = SimpleNamespace(username="ada_engineering_bot")

    cleaned = adapter._clean_bot_trigger_text(outbound.text)

    assert cleaned == outbound.text
    assert cleaned is not None
    parsed = parse_b2b_envelope(cleaned)
    assert parsed.to_bot_username == "@ada_engineering_bot"


def test_guard_drops_when_bot_to_bot_disabled():
    guard = BotToBotLoopGuard(now_fn=lambda: time.time())
    decision = guard.evaluate(
        text=_envelope(),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=BotToBotPolicy.from_extra({"bot_to_bot": {"enabled": False}}),
    )
    assert decision.action == "drop"
    assert decision.reason == "bot_to_bot_disabled"


def test_guard_quarantines_unknown_bot_before_dispatch():
    decision = BotToBotLoopGuard().evaluate(
        text=_envelope(),
        source_username="@unknown_bot",
        source_bot_id="222",
        policy=_policy(),
    )
    assert decision.action == "quarantine"
    assert decision.reason == "unknown_bot"


def test_guard_quarantines_missing_envelope_for_trusted_bot():
    decision = BotToBotLoopGuard().evaluate(
        text="ordinary text",
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(),
    )
    assert decision.action == "quarantine"
    assert decision.reason == "missing_envelope"


def test_guard_suppresses_valid_envelope_until_autonomous_replies_enabled():
    decision = BotToBotLoopGuard().evaluate(
        text=_envelope(),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=False),
    )
    assert decision.action == "notify_only"
    assert decision.reason == "autonomous_replies_disabled"
    assert decision.should_dispatch is False


def test_guard_allows_valid_envelope_only_when_autonomous_enabled():
    decision = BotToBotLoopGuard().evaluate(
        text=_envelope(),
        source_username="ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True),
    )
    assert decision.action == "allow"
    assert decision.should_dispatch is True


def test_guard_rejects_duplicate_ttl_depth_trace_root_lifetime_chain_count_and_rate_limit():
    base_policy = _policy(autonomous=True, pair_rate_limit_seconds=5)
    guard = BotToBotLoopGuard(now_fn=lambda: 1000.0)
    first = guard.evaluate(
        text=_envelope(
            msg_id="dup-1",
            root="root-a",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=base_policy,
    )
    assert first.action == "allow"

    duplicate = guard.evaluate(
        text=_envelope(
            msg_id="dup-1",
            root="root-a",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=base_policy,
    )
    assert duplicate.reason == "duplicate_message_id"

    ttl = BotToBotLoopGuard(now_fn=lambda: 1000.0).evaluate(
        text=_envelope(
            msg_id="ttl",
            ttl=0,
            requires_reply="true",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True),
    )
    assert ttl.reason == "ttl_exhausted"

    depth = BotToBotLoopGuard(now_fn=lambda: 1000.0).evaluate(
        text=_envelope(
            msg_id="deep",
            depth=4,
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True, max_depth=3),
    )
    assert depth.reason == "max_depth_exceeded"

    trace = BotToBotLoopGuard(now_fn=lambda: 1000.0).evaluate(
        text=_envelope(
            msg_id="trace",
            trace="ada,sayeeda",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True),
    )
    assert trace.reason == "self_in_trace"

    reply_with_self_trace = BotToBotEnvelope(
        id="reply-self-trace",
        root="request-root",
        from_key="ada",
        to_key="sayeeda",
        type="reply",
        depth=1,
        ttl=1,
        trace=("sayeeda", "ada"),
        requires_reply=False,
        created_at=datetime.fromtimestamp(1000.0, timezone.utc),
        expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        payload="reply payload",
    )
    reply_allowed = BotToBotLoopGuard(now_fn=lambda: 1000.0).evaluate(
        text=serialize_b2b_envelope(reply_with_self_trace),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True),
    )
    assert reply_allowed.action == "allow"

    stale = BotToBotLoopGuard(now_fn=lambda: 1000.0).evaluate(
        text=_envelope(
            msg_id="stale",
            created_at=datetime.fromtimestamp(800.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=_policy(autonomous=True),
    )
    assert stale.reason == "root_lifetime_exceeded"

    chain_guard = BotToBotLoopGuard(now_fn=lambda: 1000.0)
    chain_policy = _policy(autonomous=True, max_chain_messages=1, pair_rate_limit_seconds=0)
    chain_first = chain_guard.evaluate(
        text=_envelope(
            msg_id="chain-1",
            root="root-c",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=chain_policy,
    )
    assert chain_first.action == "allow"
    chain_second = chain_guard.evaluate(
        text=_envelope(
            msg_id="chain-2",
            root="root-c",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=chain_policy,
    )
    assert chain_second.reason == "max_chain_messages_exceeded"

    rate = guard.evaluate(
        text=_envelope(
            msg_id="rate-2",
            root="root-b",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
        ),
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=base_policy,
    )
    assert rate.reason == "pair_rate_limited"


def _make_adapter(extra):
    from plugins.platforms.telegram.adapter import TelegramAdapter

    adapter = object.__new__(TelegramAdapter)
    adapter.platform = Platform.TELEGRAM
    adapter.config = PlatformConfig(enabled=True, token="tok", extra=extra)
    adapter._bot = None
    adapter._message_handler = AsyncMock(return_value="should not send")
    adapter._active_sessions = {}
    adapter._pending_messages = {}
    adapter._busy_session_handler = None
    adapter._pending_text_debounce = {}
    adapter._bot_to_bot_policy = BotToBotPolicy.from_extra(extra)
    adapter._bot_to_bot_guard = BotToBotLoopGuard(state_path=adapter._bot_to_bot_policy.state_path)
    return adapter


def test_telegram_event_marks_bot_origin_with_username_and_id():
    from plugins.platforms.telegram.adapter import TelegramAdapter

    adapter = _make_adapter({})
    adapter._dm_topics = {}
    msg = SimpleNamespace(
        message_id=42,
        text="hello",
        caption=None,
        chat=SimpleNamespace(id=777, type="private", full_name="Ada Bot", title=None, is_forum=False),
        from_user=SimpleNamespace(
            id=111,
            full_name="Ada Bot",
            username="ada_engineering_bot",
            is_bot=True,
        ),
        message_thread_id=None,
        is_topic_message=False,
        reply_to_message=None,
        date=None,
    )
    event = TelegramAdapter._build_message_event(adapter, msg, MessageType.TEXT)
    assert event.source.is_bot is True
    assert event.source.bot_username == "@ada_engineering_bot"
    assert event.source.bot_id == "111"


def test_receiver_proof_event_writer_is_profile_local_and_sanitized(tmp_path, monkeypatch):
    import json
    from gateway.telegram_b2b import record_b2b_receiver_proof_event

    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "ada-profile-home"))
    envelope = parse_b2b_envelope(
        _envelope(
            msg_id="receiver-proof-trace",
            root="receiver-proof-trace",
            from_key="sayeeda",
            to_key="ada",
            trace="sayeeda",
        )
    )

    record_b2b_receiver_proof_event(envelope=envelope, receiver_profile="ada", now_fn=lambda: 1000.0)

    proof_path = tmp_path / "ada-profile-home" / "state" / "b2b_receiver_proofs.jsonl"
    rows = proof_path.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1
    event = json.loads(rows[0])
    assert event == {
        "schema": "hermes_b2b_receiver_proof_v1",
        "proof": "accepted",
        "trace_id": "receiver-proof-trace",
        "receiver_profile": "ada",
        "source": "telegram_gateway_dispatch",
        "timestamp": "1970-01-01T00:16:40Z",
    }
    assert str(tmp_path) not in rows[0]

def test_telegram_bot_guard_dispatches_allowed_envelope_with_metadata():
    async def _run():
        extra = {
            "bot_to_bot": {
                "enabled": True,
                "autonomous_replies_enabled": True,
                "profile": "sayeeda",
                "state_path": "",
                "trusted_bots": {
                    "ada": {
                        "username": "@ada_engineering_bot",
                        "profile": "ada",
                        "allow_inbound": True,
                    }
                },
            }
        }
        adapter = _make_adapter(extra)
        adapter._start_session_processing = MagicMock()
        event = MessageEvent(
            text=_envelope(msg_id="allowed-1"),
            message_type=MessageType.TEXT,
            source=SessionSource(
                platform=Platform.TELEGRAM,
                chat_id="777",
                user_id="111",
                is_bot=True,
                bot_username="@ada_engineering_bot",
                bot_id="111",
            ),
            message_id="99",
        )

        await adapter.handle_message(event)

        adapter._start_session_processing.assert_called_once()
        assert event.bot_to_bot_envelope.id == "allowed-1"
        assert event.bot_to_bot_envelope.from_key == "ada"

    asyncio.run(_run())


def test_telegram_bot_guard_returns_without_dispatch_or_send_for_unknown_bot():
    async def _run():
        adapter = _make_adapter({"bot_to_bot": {"enabled": True, "unknown_bot_policy": "drop"}})
        adapter._send_with_retry = AsyncMock()
        event = MessageEvent(
            text="ordinary text",
            message_type=MessageType.TEXT,
            source=SessionSource(
                platform=Platform.TELEGRAM,
                chat_id="777",
                user_id="222",
                is_bot=True,
                bot_username="@unknown_bot",
                bot_id="222",
            ),
            message_id="99",
        )

        await adapter.handle_message(event)

        adapter._message_handler.assert_not_awaited()
        adapter._send_with_retry.assert_not_awaited()

    asyncio.run(_run())



def test_build_b2b_reply_mutates_envelope_and_serializes_contract():
    inbound = parse_b2b_envelope(
        _envelope(
            msg_id="inbound-1",
            root="root-reply",
            depth=1,
            ttl=2,
            trace="ada",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1120.0, timezone.utc),
        )
    )
    outbound = build_b2b_reply(
        inbound=inbound,
        target_key="makeda",
        payload="Please verify the citation.",
        policy=_policy(autonomous=True, max_depth=3),
        now_fn=lambda: datetime.fromtimestamp(1010.0, timezone.utc),
        id_fn=lambda: "reply-1",
    )

    assert outbound.target_username == "@makeda_research_bot"
    assert outbound.envelope.id == "reply-1"
    assert outbound.envelope.root == "root-reply"
    assert outbound.envelope.from_key == "sayeeda"
    assert outbound.envelope.to_key == "makeda"
    assert outbound.envelope.depth == 2
    assert outbound.envelope.ttl == 1
    assert outbound.envelope.trace == ("ada", "sayeeda")
    assert outbound.envelope.requires_reply is False
    reparsed = parse_b2b_envelope(outbound.text)
    assert reparsed.payload == "Please verify the citation."
    assert reparsed.trace == ("ada", "sayeeda")


def test_build_b2b_reply_refuses_unsafe_or_untrusted_replies():
    inbound = parse_b2b_envelope(_envelope(depth=1, ttl=1, trace="ada"))

    cases = [
        (dict(policy=_policy(autonomous=False), payload="real", target_key="makeda"), "autonomous_replies_disabled"),
        (dict(policy=_policy(autonomous=True), payload="No response needed", target_key="makeda"), "empty_or_status_payload"),
        (dict(policy=_policy(autonomous=True), payload="real", target_key="unknown"), "unknown_outbound_bot"),
        (dict(policy=_policy(autonomous=True), payload="real", target_key="adila"), "trusted_bot_outbound_disallowed"),
    ]
    for kwargs, reason in cases:
        try:
            build_b2b_reply(inbound=inbound, **kwargs)
        except ValueError as exc:
            assert str(exc) == reason
        else:
            raise AssertionError(f"expected {reason}")

    no_reply = parse_b2b_envelope(_envelope(requires_reply="false"))
    try:
        build_b2b_reply(
            inbound=no_reply,
            target_key="makeda",
            payload="real",
            policy=_policy(autonomous=True),
        )
    except ValueError as exc:
        assert str(exc) == "reply_not_requested"
    else:
        raise AssertionError("expected reply_not_requested")


def test_loop_guard_persists_dedupe_state_across_instances(tmp_path):
    state_path = tmp_path / "b2b-state.json"
    policy = _policy(autonomous=True, state_path=str(state_path), pair_rate_limit_seconds=0)
    envelope = _envelope(
        msg_id="persistent-1",
        root="persistent-root",
        created_at=datetime.fromtimestamp(1000.0, timezone.utc),
        expires_at=datetime.fromtimestamp(1100.0, timezone.utc),
    )

    first = BotToBotLoopGuard(now_fn=lambda: 1000.0, state_path=str(state_path)).evaluate(
        text=envelope,
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=policy,
    )
    assert first.action == "allow"

    duplicate = BotToBotLoopGuard(now_fn=lambda: 1001.0, state_path=str(state_path)).evaluate(
        text=envelope,
        source_username="@ada_engineering_bot",
        source_bot_id="111",
        policy=policy,
    )
    assert duplicate.reason == "duplicate_message_id"


def test_telegram_safe_reply_wrapper_sends_username_dm_without_topic_params():
    async def _run():
        extra = {
            "bot_to_bot": {
                "enabled": True,
                "autonomous_replies_enabled": True,
                "profile": "sayeeda",
                "state_path": "",
                "trusted_bots": {
                    "makeda": {
                        "username": "@makeda_research_bot",
                        "profile": "makeda",
                        "allow_outbound": True,
                    }
                },
            }
        }
        adapter = _make_adapter(extra)
        adapter._bot = SimpleNamespace(
            send_message=AsyncMock(return_value=SimpleNamespace(message_id=321))
        )
        inbound = parse_b2b_envelope(_envelope(from_key="ada", to_key="sayeeda", trace="ada", ttl=2))

        result = await adapter.send_bot_to_bot_reply(
            inbound_envelope=inbound,
            target_key="makeda",
            payload="Verified with citation.",
        )

        assert result.success is True
        adapter._bot.send_message.assert_awaited_once()
        kwargs = adapter._bot.send_message.await_args.kwargs
        assert kwargs["chat_id"] == "@makeda_research_bot"
        assert kwargs["parse_mode"] is None
        assert "message_thread_id" not in kwargs
        assert "direct_messages_topic_id" not in kwargs
        assert "Hermes-B2B v1" in kwargs["text"]
        assert "Payload:\nVerified with citation." in kwargs["text"]

    asyncio.run(_run())


def test_autonomous_b2b_response_uses_guarded_wrapper_and_consumes_normal_send():
    async def _run():
        adapter = _make_adapter({})
        adapter._send_with_retry = AsyncMock()
        adapter.send_bot_to_bot_reply = AsyncMock(return_value=SimpleNamespace(success=True, message_id="321"))
        inbound = parse_b2b_envelope(_envelope(from_key="ada", to_key="sayeeda", trace="ada", ttl=2))
        event = MessageEvent(
            text=_envelope(),
            message_type=MessageType.TEXT,
            source=SessionSource(
                platform=Platform.TELEGRAM,
                chat_id="777",
                user_id="111",
                is_bot=True,
                bot_username="@ada_engineering_bot",
                bot_id="111",
            ),
            message_id="99",
        )
        event.bot_to_bot_envelope = inbound

        consumed = await adapter._send_bot_to_bot_reply_if_applicable(event, "Guarded answer.")

        assert consumed is True
        adapter.send_bot_to_bot_reply.assert_awaited_once_with(
            inbound_envelope=inbound,
            target_key="ada",
            payload="Guarded answer.",
        )
        adapter._send_with_retry.assert_not_awaited()

    asyncio.run(_run())


def test_unwrapped_bot_origin_response_is_consumed_without_send():
    async def _run():
        adapter = _make_adapter({})
        adapter._send_with_retry = AsyncMock()
        adapter.send_bot_to_bot_reply = AsyncMock()
        event = MessageEvent(
            text="ordinary bot text",
            message_type=MessageType.TEXT,
            source=SessionSource(
                platform=Platform.TELEGRAM,
                chat_id="777",
                user_id="111",
                is_bot=True,
                bot_username="@ada_engineering_bot",
                bot_id="111",
            ),
            message_id="99",
        )

        consumed = await adapter._send_bot_to_bot_reply_if_applicable(event, "raw reply")

        assert consumed is True
        adapter.send_bot_to_bot_reply.assert_not_awaited()
        adapter._send_with_retry.assert_not_awaited()

    asyncio.run(_run())


def test_invalid_b2b_payload_is_refused_without_raw_fallback():
    async def _run():
        extra = {
            "bot_to_bot": {
                "enabled": True,
                "autonomous_replies_enabled": True,
                "profile": "sayeeda",
                "state_path": "",
                "trusted_bots": {
                    "ada": {
                        "username": "@ada_engineering_bot",
                        "profile": "ada",
                        "allow_outbound": True,
                    }
                },
            }
        }
        adapter = _make_adapter(extra)
        adapter._send_with_retry = AsyncMock()
        adapter._bot = SimpleNamespace(send_message=AsyncMock(return_value=SimpleNamespace(message_id=321)))
        inbound = parse_b2b_envelope(_envelope(from_key="ada", to_key="sayeeda", trace="ada", ttl=2))
        event = MessageEvent(
            text=_envelope(),
            message_type=MessageType.TEXT,
            source=SessionSource(
                platform=Platform.TELEGRAM,
                chat_id="777",
                user_id="111",
                is_bot=True,
                bot_username="@ada_engineering_bot",
                bot_id="111",
            ),
            message_id="99",
        )
        event.bot_to_bot_envelope = inbound

        consumed = await adapter._send_bot_to_bot_reply_if_applicable(event, "No response needed")

        assert consumed is True
        adapter._bot.send_message.assert_not_awaited()
        adapter._send_with_retry.assert_not_awaited()

    asyncio.run(_run())


def test_build_b2b_reply_serializes_rich_metadata_and_payload_hash():
    inbound = parse_b2b_envelope(
        _envelope(
            msg_id="inbound-rich-reply",
            root="root-rich-reply",
            depth=1,
            ttl=2,
            trace="ada",
            created_at=datetime.fromtimestamp(1000.0, timezone.utc),
            expires_at=datetime.fromtimestamp(1120.0, timezone.utc),
        )
    )
    outbound = build_b2b_reply(
        inbound=inbound,
        target_key="makeda",
        payload="Verified with source.",
        policy=_policy(autonomous=True, max_depth=3),
        now_fn=lambda: datetime.fromtimestamp(1010.0, timezone.utc),
        id_fn=lambda: "reply-rich-1",
    )

    assert "payload_hash" in outbound.text
    assert "message_type" in outbound.text
    parsed = parse_b2b_envelope(outbound.text)
    assert parsed.type == "reply"
    assert parsed.trace_id == "reply-rich-1"
    assert parsed.parent_trace_id == "root-rich-reply"
    assert parsed.purpose == inbound.purpose
    assert parsed.reply_to == (inbound.trace_id or inbound.id)
    assert parsed.to_bot_username == "@makeda_research_bot"
    assert parsed.payload_hash and parsed.payload_hash.startswith("sha256:")
    assert parsed.payload == "Verified with source."


def test_parse_b2b_reply_rejects_payload_hash_mismatch():
    inbound = parse_b2b_envelope(_envelope(msg_id="inbound-hash", root="root-hash", trace="ada", ttl=2))
    outbound = build_b2b_reply(
        inbound=inbound,
        target_key="makeda",
        payload="Original reply payload.",
        policy=_policy(autonomous=True, max_depth=3),
        id_fn=lambda: "reply-hash-1",
    )
    tampered = outbound.text.replace("Original reply payload.", "Tampered reply payload.")

    try:
        parse_b2b_envelope(tampered)
    except ValueError as exc:
        assert str(exc) == "payload_hash_mismatch"
    else:
        raise AssertionError("expected payload_hash_mismatch")

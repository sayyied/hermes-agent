from __future__ import annotations

import asyncio
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from gateway.config import Platform, PlatformConfig
from gateway.platforms.base import MessageEvent, MessageType
from gateway.session import SessionSource
from gateway.telegram_b2b import BotToBotLoopGuard, BotToBotPolicy, parse_b2b_envelope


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


def _policy(*, autonomous=False, max_depth=3, max_chain_messages=8, pair_rate_limit_seconds=0):
    return BotToBotPolicy.from_extra(
        {
            "bot_to_bot": {
                "enabled": True,
                "autonomous_replies_enabled": autonomous,
                "profile": "sayeeda",
                "max_depth": max_depth,
                "max_chain_messages": max_chain_messages,
                "pair_rate_limit_seconds": pair_rate_limit_seconds,
                "trusted_bots": {
                    "ada": {
                        "username": "@ada_engineering_bot",
                        "profile": "ada",
                        "allow_inbound": True,
                    }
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
    from gateway.platforms.telegram import TelegramAdapter

    adapter = object.__new__(TelegramAdapter)
    adapter.platform = Platform.TELEGRAM
    adapter.config = PlatformConfig(enabled=True, token="tok", extra=extra)
    adapter._message_handler = AsyncMock(return_value="should not send")
    adapter._active_sessions = {}
    adapter._pending_messages = {}
    adapter._busy_session_handler = None
    adapter._pending_text_debounce = {}
    adapter._bot_to_bot_policy = BotToBotPolicy.from_extra(extra)
    adapter._bot_to_bot_guard = BotToBotLoopGuard()
    return adapter


def test_telegram_event_marks_bot_origin_with_username_and_id():
    from gateway.platforms.telegram import TelegramAdapter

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

from __future__ import annotations

import asyncio
import sys
import types
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from tools.send_message_tool import _parse_target_ref, _send_telegram


@pytest.fixture(autouse=True)
def _restore_telegram_adapter_import():
    original_modules = {
        name: module
        for name, module in sys.modules.items()
        if name == "telegram" or name.startswith("telegram.") or name == "gateway.platforms.telegram"
    }
    parent = sys.modules.get("gateway.platforms")
    original_parent_attr = getattr(parent, "telegram", None) if parent is not None else None
    had_parent_attr = bool(parent is not None and hasattr(parent, "telegram"))
    yield
    # _send_telegram imports gateway.platforms.telegram to reuse formatting.
    # Remove any adapter module imported against this test's lightweight fake
    # telegram package so later tests can install their own richer fake SDK.
    for name in list(sys.modules):
        if name == "telegram" or name.startswith("telegram.") or name == "gateway.platforms.telegram":
            sys.modules.pop(name, None)
    sys.modules.update(original_modules)
    parent = sys.modules.get("gateway.platforms")
    if parent is not None:
        if had_parent_attr:
            setattr(parent, "telegram", original_parent_attr)
        elif hasattr(parent, "telegram"):
            delattr(parent, "telegram")


def _install_telegram_mock(monkeypatch, bot_factory):
    parse_mode = SimpleNamespace(MARKDOWN_V2="MarkdownV2", HTML="HTML")
    constants_mod = SimpleNamespace(
        ParseMode=parse_mode,
        ChatType=SimpleNamespace(GROUP="group", SUPERGROUP="supergroup", CHANNEL="channel", PRIVATE="private"),
    )
    request_mod = SimpleNamespace(HTTPXRequest=MagicMock())
    ext_mod = SimpleNamespace(
        Application=object,
        CommandHandler=object,
        CallbackQueryHandler=object,
        MessageHandler=object,
        ContextTypes=SimpleNamespace(DEFAULT_TYPE=object),
        filters=object,
    )
    telegram_mod = SimpleNamespace(
        Bot=bot_factory,
        Update=object,
        Message=object,
        InlineKeyboardButton=object,
        InlineKeyboardMarkup=object,
        LinkPreviewOptions=object,
        constants=constants_mod,
        request=request_mod,
        ext=ext_mod,
    )
    monkeypatch.setitem(sys.modules, "telegram", telegram_mod)
    monkeypatch.setitem(sys.modules, "telegram.constants", constants_mod)
    monkeypatch.setitem(sys.modules, "telegram.request", request_mod)
    monkeypatch.setitem(sys.modules, "telegram.ext", ext_mod)

    adapter_mod = types.ModuleType("gateway.platforms.telegram")

    class _FakeTelegramAdapter:
        def format_message(self, message):
            # Simulate the real Telegram adapter mutating protocol-looking text
            # when the send path incorrectly routes it through MarkdownV2.
            return message.replace("-", "\\-").replace("_", "\\_").replace("{", "\\{").replace("}", "\\}")

    setattr(adapter_mod, "TelegramAdapter", _FakeTelegramAdapter)
    setattr(adapter_mod, "_strip_mdv2", lambda text: text)
    monkeypatch.setitem(sys.modules, "gateway.platforms.telegram", adapter_mod)


def _make_bot():
    bot = MagicMock()
    bot.send_message = AsyncMock(return_value=SimpleNamespace(message_id=123))
    bot.send_photo = AsyncMock(return_value=SimpleNamespace(message_id=124))
    return bot


def test_telegram_username_target_is_explicit_without_thread():
    assert _parse_target_ref("telegram", "@ada_engineering_bot") == (
        "@ada_engineering_bot",
        None,
        True,
    )


def test_telegram_username_with_thread_is_not_explicit():
    assert _parse_target_ref("telegram", "@ada_engineering_bot:123") == (
        None,
        None,
        False,
    )


def test_telegram_numeric_topic_target_remains_unchanged():
    assert _parse_target_ref("telegram", "-100123:456") == ("-100123", "456", True)


def test_send_telegram_username_uses_string_chat_id_and_omits_topic(monkeypatch):
    bot = _make_bot()
    bot_factory = MagicMock(return_value=bot)
    _install_telegram_mock(monkeypatch, bot_factory)
    monkeypatch.setattr("gateway.run._gateway_runner_ref", lambda: None)
    for var in ("TELEGRAM_PROXY", "HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")

    result = asyncio.run(
        _send_telegram("tok", "@ada_engineering_bot", "hello", thread_id="999")
    )

    assert result["success"] is True
    bot.send_message.assert_awaited_once()
    kwargs = bot.send_message.await_args.kwargs
    assert kwargs["chat_id"] == "@ada_engineering_bot"
    assert "message_thread_id" not in kwargs
    assert kwargs["parse_mode"] == "MarkdownV2"


def test_send_telegram_b2b_envelope_is_sent_as_plain_protocol_text(monkeypatch):
    bot = _make_bot()
    bot_factory = MagicMock(return_value=bot)
    _install_telegram_mock(monkeypatch, bot_factory)
    monkeypatch.setattr("gateway.run._gateway_runner_ref", lambda: None)
    for var in ("TELEGRAM_PROXY", "HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    envelope = "\n".join(
        [
            "Hermes-B2B v1",
            'envelope: {"envelope_type":"hermes_bot_to_bot_v1","trace_id":"abc"}',
            "",
            "Payload:",
            "includes <angle_brackets> and snake_case that must not trigger HTML or MarkdownV2",
        ]
    )

    result = asyncio.run(_send_telegram("tok", "@ada_engineering_bot", envelope))

    assert result["success"] is True
    kwargs = bot.send_message.await_args.kwargs
    assert kwargs["text"] == envelope
    assert kwargs["parse_mode"] is None

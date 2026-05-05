from unittest.mock import MagicMock

import pytest

from gateway.config import Platform
from gateway.platforms.base import MessageEvent
from gateway.run import GatewayRunner
from gateway.session import SessionSource


def _make_source(user_id="user-1", chat_id="chat-1", thread_id="thread-1"):
    return SessionSource(
        platform=Platform.TELEGRAM,
        chat_id=chat_id,
        chat_type="dm",
        user_id=user_id,
        user_name="tester",
        thread_id=thread_id,
    )


def _make_event(text="/restart", source=None):
    return MessageEvent(
        text=text,
        message_id="m1",
        source=source or _make_source(),
        platform_update_id=123,
    )


def _make_runner(tmp_path, monkeypatch):
    import gateway.run as run_mod

    monkeypatch.setattr(run_mod, "_hermes_home", tmp_path)
    runner = object.__new__(GatewayRunner)
    runner._restart_requested = False
    runner._draining = False
    runner._restart_confirm_pending = {}
    runner._running_agents = {}
    runner.request_restart = MagicMock()
    return runner


@pytest.mark.asyncio
async def test_restart_first_request_requires_typed_confirmation(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)

    result = await runner._handle_restart_command(_make_event("/restart"))

    assert "Restart requested for hermes-gateway.service" in result
    assert "restart hermes-gateway" in result
    runner.request_restart.assert_not_called()
    assert runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_restart_correct_confirmation_executes_restart(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_restart_command(_make_event("/restart", source))
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_called_once()
    assert "Restarting gateway" in str(result)
    assert not runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_restart_wrong_confirmation_denies_and_clears_pending(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_restart_command(_make_event("/restart", source))
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert "phrase did not match exactly" in result
    assert not runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_restart_expired_confirmation_denies(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_restart_command(_make_event("/restart", source))
    pending = next(iter(runner._restart_confirm_pending.values()))
    pending["expires_at"] = 0
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert "confirmation expired" in result


@pytest.mark.asyncio
async def test_restart_confirmation_context_mismatch_denies(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()
    other_source = _make_source(user_id="user-2")

    key = runner._restart_confirmation_key(other_source)
    runner._restart_confirm_pending[key] = {
        "phrase": "restart hermes-gateway",
        "expires_at": 9999999999,
        "platform": source.platform.value,
        "chat_id": source.chat_id,
        "thread_id": source.thread_id,
        "user_id": source.user_id,
    }
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", other_source)
    )

    runner.request_restart.assert_not_called()
    assert "same user/chat/thread" in result


@pytest.mark.asyncio
async def test_restart_denies_when_audit_logging_fails(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    monkeypatch.setattr(runner, "_audit_restart_guardrail", lambda *_args: False)

    result = await runner._handle_restart_command(_make_event("/restart"))

    runner.request_restart.assert_not_called()
    assert "audit logging failed" in result
    assert not runner._restart_confirm_pending

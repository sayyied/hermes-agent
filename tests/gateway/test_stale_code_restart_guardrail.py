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


def _make_event(text="hello", source=None):
    return MessageEvent(
        text=text,
        message_id="m1",
        source=source or _make_source(),
        platform_update_id=123,
    )


def _make_runner(tmp_path, monkeypatch, *, boot_sha=None, current_sha=None):
    import gateway.run as run_mod

    monkeypatch.setattr(run_mod, "_hermes_home", tmp_path)
    runner = object.__new__(GatewayRunner)
    runner._restart_requested = False
    runner._draining = False
    runner._restart_confirm_pending = {}
    runner._running_agents = {}
    runner._boot_git_sha = boot_sha or ("a" * 40)
    runner._boot_wall_time = 1.0
    runner._stale_code_restart_triggered = False
    runner.request_restart = MagicMock()
    runner._current_git_sha_cached = lambda: current_sha or ("b" * 40)
    return runner


@pytest.mark.asyncio
async def test_stale_code_detection_prompts_instead_of_restarting(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)

    result = await runner._handle_stale_code_detected(_make_event())

    runner.request_restart.assert_not_called()
    assert "Gateway code changed since this gateway booted" in result
    assert "guardrails require your explicit approval" in result
    assert "restart hermes-gateway" in result


@pytest.mark.asyncio
async def test_stale_code_prompt_records_exact_policy_context(tmp_path, monkeypatch):
    boot_sha = "a" * 40
    current_sha = "b" * 40
    runner = _make_runner(tmp_path, monkeypatch, boot_sha=boot_sha, current_sha=current_sha)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))

    pending = next(iter(runner._restart_confirm_pending.values()))
    assert pending["kind"] == "stale_code_restart"
    assert pending["action_name"] == "gateway.restart.stale_code"
    assert pending["phrase"] == "restart hermes-gateway"
    assert pending["boot_git_sha"] == boot_sha
    assert pending["current_git_sha"] == current_sha
    assert pending["platform"] == source.platform.value
    assert pending["chat_id"] == source.chat_id
    assert pending["thread_id"] == source.thread_id
    assert pending["user_id"] == source.user_id


@pytest.mark.asyncio
async def test_stale_code_confirmation_executes_restart_once(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_called_once()
    assert "Restarting gateway" in str(result)
    assert not runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_stale_code_wrong_confirmation_denies_without_restart(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert "phrase did not match exactly" in result
    assert not runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_stale_code_expired_confirmation_denies_without_restart(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))
    pending = next(iter(runner._restart_confirm_pending.values()))
    pending["expires_at"] = 0
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert "confirmation expired" in result


@pytest.mark.asyncio
async def test_stale_code_confirmation_context_mismatch_denies_without_restart(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()
    other_source = _make_source(user_id="user-2")

    await runner._handle_stale_code_detected(_make_event(source=source))
    pending = next(iter(runner._restart_confirm_pending.values()))
    other_key = runner._restart_confirmation_key(other_source)
    runner._restart_confirm_pending = {other_key: pending}
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", other_source)
    )

    runner.request_restart.assert_not_called()
    assert "same user/chat/thread" in result


@pytest.mark.asyncio
async def test_stale_code_prompt_audit_failure_denies_without_restart(tmp_path, monkeypatch):
    import agent.policy as policy

    runner = _make_runner(tmp_path, monkeypatch)
    monkeypatch.setattr(policy, "audit_policy_decision", lambda *_args, **_kwargs: False)

    result = await runner._handle_stale_code_detected(_make_event())

    runner.request_restart.assert_not_called()
    assert "audit logging failed" in result
    assert not runner._restart_confirm_pending


@pytest.mark.asyncio
async def test_stale_code_confirmation_audit_failure_denies_without_restart(tmp_path, monkeypatch):
    import agent.policy as policy

    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))
    monkeypatch.setattr(policy, "audit_policy_decision", lambda *_args, **_kwargs: False)
    result = await runner._handle_restart_confirmation_reply(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert "audit logging failed" in result


@pytest.mark.asyncio
async def test_stale_code_pending_reply_reaches_confirmation_handler(tmp_path, monkeypatch):
    runner = _make_runner(tmp_path, monkeypatch)
    source = _make_source()

    await runner._handle_stale_code_detected(_make_event(source=source))
    result = await runner._handle_stale_code_detected(
        _make_event("restart hermes-gateway", source)
    )

    runner.request_restart.assert_not_called()
    assert result is None
    assert runner._restart_confirm_pending

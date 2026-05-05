from copy import copy
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from gateway.config import GatewayConfig, Platform, PlatformConfig
from gateway.platforms.base import MessageEvent
from gateway.run import GatewayRunner
from gateway.session import SessionSource
from hermes_cli import commands as command_mod
from hermes_cli.commands import COMMAND_REGISTRY, GATEWAY_COMMAND_POLICIES, get_gateway_command_policy


REQUIRED_ACTION_CLASSES = {
    "safe_read",
    "low_risk_write",
    "sensitive",
    "service_control",
    "destructive",
    "break_glass",
}
REQUIRED_AUDIT_LEVELS = {"none", "normal", "high", "critical"}


def _gateway_commands():
    return [cmd for cmd in COMMAND_REGISTRY if not cmd.cli_only or cmd.gateway_config_gate]


def _make_event(text="/restart", *, internal=False, is_bot=False):
    return MessageEvent(
        text=text,
        source=SessionSource(
            platform=Platform.TELEGRAM,
            chat_id="chat-1",
            user_id="user-1",
            user_name="tester",
            chat_type="dm",
            is_bot=is_bot,
        ),
        internal=internal,
    )


def _make_runner():
    return object.__new__(GatewayRunner)


def _make_dispatch_runner(monkeypatch):
    monkeypatch.setenv("TELEGRAM_ALLOWED_USERS", "*")
    config = GatewayConfig(platforms={Platform.TELEGRAM: PlatformConfig(enabled=True)})
    runner = object.__new__(GatewayRunner)
    runner.config = config
    runner.adapters = {Platform.TELEGRAM: SimpleNamespace(send=AsyncMock())}
    runner.pairing_store = MagicMock()
    runner.session_store = MagicMock()
    runner.session_store._generate_session_key.return_value = "test-session"
    runner._running_agents = {}
    runner._running_agents_ts = {}
    runner._pending_messages = {}
    runner._update_prompt_pending = {}
    runner._restart_confirm_pending = {}
    runner._detect_stale_code = lambda: False
    runner._is_telegram_topic_root_lobby = lambda _source: False
    return runner


def test_every_gateway_command_has_policy_metadata():
    missing = [cmd.name for cmd in _gateway_commands() if get_gateway_command_policy(cmd.name) is None]
    assert missing == []


def test_gateway_command_policy_metadata_fields_are_valid():
    for cmd in _gateway_commands():
        policy = get_gateway_command_policy(cmd.name)
        assert policy is not None, cmd.name
        assert policy.action_class in REQUIRED_ACTION_CLASSES, cmd.name
        assert policy.resource_type, cmd.name
        assert isinstance(policy.side_effects, tuple), cmd.name
        assert policy.allowed_platforms, cmd.name
        assert policy.audit_level in REQUIRED_AUDIT_LEVELS, cmd.name


def test_aliases_resolve_to_canonical_policy():
    for cmd in _gateway_commands():
        canonical_policy = get_gateway_command_policy(cmd.name)
        for alias in cmd.aliases:
            assert get_gateway_command_policy(alias) == canonical_policy


def test_policy_denies_missing_metadata(monkeypatch):
    patched = copy(GATEWAY_COMMAND_POLICIES)
    patched.pop("restart")
    monkeypatch.setattr(command_mod, "GATEWAY_COMMAND_POLICIES", patched)

    cmd_def = command_mod.resolve_command("restart")
    result = _make_runner()._gateway_command_policy_denial(_make_event("/restart"), cmd_def)

    assert "missing gateway policy metadata" in result


def test_policy_denies_model_originated_high_risk_command():
    cmd_def = command_mod.resolve_command("restart")
    result = _make_runner()._gateway_command_policy_denial(
        _make_event("/restart", internal=True),
        cmd_def,
    )

    assert "direct user-originated text is required" in result


def test_policy_allows_direct_user_safe_command():
    cmd_def = command_mod.resolve_command("status")
    result = _make_runner()._gateway_command_policy_denial(_make_event("/status"), cmd_def)

    assert result is None


@pytest.mark.asyncio
async def test_gateway_dispatch_denies_missing_metadata(monkeypatch):
    patched = copy(GATEWAY_COMMAND_POLICIES)
    patched.pop("status")
    monkeypatch.setattr(command_mod, "GATEWAY_COMMAND_POLICIES", patched)

    result = await _make_dispatch_runner(monkeypatch)._handle_message(_make_event("/status"))

    assert "missing gateway policy metadata" in result

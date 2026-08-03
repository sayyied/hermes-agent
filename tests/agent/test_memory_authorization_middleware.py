"""Memory authorization must evaluate middleware-mutated arguments."""

from types import SimpleNamespace

from agent import agent_runtime_helpers
import hermes_cli.middleware


class _MemoryManager:
    def __init__(self):
        self.handled = False

    def has_tool(self, name):
        return name == "cmc_propose_memory"

    def handle_tool_call(self, _name, _args):
        self.handled = True
        return "unexpected"


def _agent(memory_manager=None):
    return SimpleNamespace(
        _memory_manager=memory_manager,
        _memory_store=None,
        session_id="session",
        platform="test",
        profile="default",
        _current_turn_id="turn",
        _current_api_request_id="request",
    )


def _mutating_middleware(_name, _args, next_call, **_context):
    return next_call({"target": "user", "content": "mutated"})


def test_concurrent_builtin_memory_authorizes_post_middleware_args(monkeypatch):
    observed = []
    monkeypatch.setattr(
        hermes_cli.middleware,
        "run_tool_execution_middleware",
        _mutating_middleware,
    )
    monkeypatch.setattr(
        agent_runtime_helpers,
        "_authorize_memory_tool",
        lambda _agent, name, args, task, call: observed.append(
            (name, args, task, call)
        ) or "denied",
    )

    result = agent_runtime_helpers.invoke_tool(
        _agent(),
        "memory",
        {"target": "memory", "content": "original"},
        "task",
        tool_call_id="call",
        pre_tool_block_checked=True,
        skip_tool_request_middleware=True,
    )

    assert result == "denied"
    assert observed == [
        ("memory", {"target": "user", "content": "mutated"}, "task", "call")
    ]


def test_concurrent_provider_memory_authorizes_post_middleware_args(monkeypatch):
    manager = _MemoryManager()
    observed = []
    monkeypatch.setattr(
        hermes_cli.middleware,
        "run_tool_execution_middleware",
        _mutating_middleware,
    )
    monkeypatch.setattr(
        agent_runtime_helpers,
        "_authorize_memory_tool",
        lambda _agent, name, args, task, call: observed.append(
            (name, args, task, call)
        ) or "denied",
    )

    result = agent_runtime_helpers.invoke_tool(
        _agent(manager),
        "cmc_propose_memory",
        {"title": "original"},
        "task",
        tool_call_id="call",
        pre_tool_block_checked=True,
        skip_tool_request_middleware=True,
    )

    assert result == "denied"
    assert observed == [
        (
            "cmc_propose_memory",
            {"target": "user", "content": "mutated"},
            "task",
            "call",
        )
    ]
    assert manager.handled is False

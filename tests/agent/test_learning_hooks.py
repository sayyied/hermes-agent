"""Behavioral regression coverage for the custom learning/guardrail hooks."""

from types import SimpleNamespace

import pytest

from agent import learning_hooks


@pytest.fixture(autouse=True)
def _reset_learning_hook_singletons(monkeypatch):
    monkeypatch.setattr(learning_hooks, "_guardrails", None)
    monkeypatch.setattr(learning_hooks, "_reflection_engine", None)
    monkeypatch.setattr(learning_hooks, "_dead_code_detector", None)
    monkeypatch.setattr(learning_hooks, "_thermal_vault", None)


def test_response_guardrail_returns_corrected_text(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    result = SimpleNamespace(
        passed=False,
        violations=[SimpleNamespace(rule_name="quality")],
        corrections_applied=True,
        corrected_response="corrected",
    )
    guardrails = SimpleNamespace(check_response=lambda text, calls: result)
    monkeypatch.setattr(learning_hooks, "_get_guardrails", lambda: guardrails)
    monkeypatch.setattr(learning_hooks, "_notify_learning_event", lambda *args: None)

    assert learning_hooks.on_response_generate(None, "original", {"tool_calls": []}) == "corrected"


def test_response_guardrail_failure_is_non_fatal(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    def fail(*_args):
        raise RuntimeError("guardrail unavailable")

    monkeypatch.setattr(
        learning_hooks,
        "_get_guardrails",
        lambda: SimpleNamespace(check_response=fail),
    )

    assert learning_hooks.on_response_generate(None, "original", {}) == "original"


def test_corrected_response_reconciles_resumable_history():
    messages = [
        {"role": "assistant", "content": "older"},
        {"role": "user", "content": "request"},
        {"role": "assistant", "content": "original"},
    ]

    changed = learning_hooks.reconcile_corrected_response(messages, "original", "corrected")

    assert changed is True
    assert messages[-1]["content"] == "corrected"
    assert messages[0]["content"] == "older"


def test_tool_completion_forwards_real_payload(monkeypatch):
    calls = []
    detector = SimpleNamespace(
        on_post_tool_call=lambda **kwargs: calls.append(kwargs) or "warning"
    )
    monkeypatch.setattr(learning_hooks, "_get_dead_code_detector", lambda: detector)

    warning = learning_hooks.on_tool_complete("write_file", {"path": "x.py"}, "ok")

    assert warning == "warning"
    assert calls == [
        {
            "tool_name": "write_file",
            "function_args": {"path": "x.py"},
            "result": "ok",
        }
    ]


@pytest.mark.asyncio
async def test_conversation_reflection_triggers_at_threshold(monkeypatch):
    import hermes_cli.config

    monkeypatch.setattr(
        hermes_cli.config,
        "load_config",
        lambda: {"learning": {"auto_evolve": True, "reflection_min_tool_calls": 2}},
    )
    monkeypatch.setattr(learning_hooks, "_build_skill_index", lambda: "")
    calls = []

    class Engine:
        async def reflect_on_task(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(skill_candidate=False, what_went_wrong=[])

    monkeypatch.setattr(learning_hooks, "_get_reflection_engine", lambda: Engine())
    messages = [
        {"role": "assistant", "tool_calls": [{"id": "call-1"}]},
        {"role": "tool", "content": "ok"},
    ]

    await learning_hooks.on_conversation_complete(
        agent_instance=None,
        user_message="request",
        final_response="done",
        messages=messages,
        api_calls=2,
        completed=True,
    )

    assert len(calls) == 1
    assert calls[0]["tool_calls"] == [{"id": "call-1"}]
    assert messages[0]["tool_calls"] == [{"id": "call-1"}]


@pytest.mark.asyncio
async def test_conversation_reflection_disabled_is_noop(monkeypatch):
    import hermes_cli.config

    monkeypatch.setattr(
        hermes_cli.config,
        "load_config",
        lambda: {"learning": {"auto_evolve": False}},
    )
    monkeypatch.setattr(
        learning_hooks,
        "_get_reflection_engine",
        lambda: pytest.fail("reflection engine must not be loaded"),
    )

    await learning_hooks.on_conversation_complete(
        agent_instance=None,
        user_message="request",
        final_response="done",
        messages=[],
        api_calls=99,
        completed=True,
    )

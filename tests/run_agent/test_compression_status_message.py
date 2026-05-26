from types import SimpleNamespace

from run_agent import AIAgent


def _agent_with_compression_count(count: int) -> AIAgent:
    agent = AIAgent.__new__(AIAgent)
    agent.context_compressor = SimpleNamespace(compression_count=count)
    return agent


def test_compression_status_message_includes_first_attempt_number():
    agent = _agent_with_compression_count(0)

    message = agent._format_compression_status_message()

    assert message == (
        "🗜️ Compacting context #1 — "
        "summarizing earlier conversation so I can continue..."
    )


def test_compression_status_message_uses_next_attempt_number():
    agent = _agent_with_compression_count(2)

    message = agent._format_compression_status_message()

    assert message == (
        "🗜️ Compacting context #3 — "
        "summarizing earlier conversation so I can continue..."
    )

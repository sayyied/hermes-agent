from types import SimpleNamespace

from agent.conversation_compression import compress_context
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


def test_compress_context_emits_numbered_status_message():
    events = []

    class AbortingCompressor:
        compression_count = 2
        _last_compress_aborted = False
        _last_summary_error = None

        def compress(self, messages, *, current_tokens=None, focus_topic=None, force=False):
            self._last_compress_aborted = True
            self._last_summary_error = "synthetic abort"
            return messages

    agent = SimpleNamespace(
        context_compressor=AbortingCompressor(),
        _compression_feasibility_checked=True,
        session_id="session",
        model="model",
        _memory_manager=None,
        _last_compression_summary_warning=None,
        _cached_system_prompt="system",
        _emit_status=events.append,
        _emit_warning=lambda message: None,
        _build_system_prompt=lambda system_message=None: "system",
        _format_compression_status_message=lambda: (
            "🗜️ Compacting context #3 — "
            "summarizing earlier conversation so I can continue..."
        ),
    )

    compress_context(agent, [{"role": "user", "content": "hello"}], "system")

    assert events == [
        "🗜️ Compacting context #3 — "
        "summarizing earlier conversation so I can continue..."
    ]

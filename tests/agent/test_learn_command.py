"""Tests for the /learn prompt dispatcher."""

from agent.learn_command import LEARN_USAGE, build_learn_invocation_message


def test_learn_usage_mentions_required_payload():
    assert LEARN_USAGE == "Usage: /learn <what to learn from>"


def test_build_learn_invocation_message_preserves_request_and_boundaries():
    msg = build_learn_invocation_message("docs/foo.md and the workflow we just used")

    assert "The user invoked `/learn`" in msg
    assert "docs/foo.md and the workflow we just used" in msg
    assert "Prefer patching an existing relevant skill" in msg
    assert "create a new skill only when the reusable workflow is distinct" in msg
    assert "do not delete skills" in msg
    assert "restart services" in msg


def test_build_learn_invocation_message_strips_outer_whitespace():
    msg = build_learn_invocation_message("  https://example.com/guide  ")

    assert "https://example.com/guide" in msg
    assert "  https://example.com/guide  " not in msg

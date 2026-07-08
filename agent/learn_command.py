"""Shared prompt builder for the /learn slash command.

/learn is intentionally a thin dispatcher: it does not create skills itself.
It turns an operator slash command into an ordinary agent task so the existing
skill tools, source-gathering tools, approval policy, and verification loop stay
in one place for CLI, gateway, TUI, and dashboard callers.
"""

from __future__ import annotations


LEARN_USAGE = "Usage: /learn <what to learn from>"


def build_learn_invocation_message(learning_request: str) -> str:
    """Return the model-facing task text for a /learn invocation."""
    request = (learning_request or "").strip()
    return f"""The user invoked `/learn` with this learning request:

{request}

Task:
- Distill reusable Hermes skill/procedural knowledge from the request, not temporary task progress.
- Gather only the minimum necessary context with available tools (files, URLs, docs, or session context implied by the request).
- Load `hermes-agent-skill-authoring` if skill-writing conventions are needed.
- Prefer patching an existing relevant skill when the lesson belongs there; create a new skill only when the reusable workflow is distinct.
- Keep the skill compact, source-grounded, and operational: trigger conditions, exact steps/commands, pitfalls, and verification.
- Do not save stale artifacts such as PR numbers, issue numbers, one-off task status, or transient session outcomes.
- If the request is too ambiguous to identify what should be learned, ask one clarifying question instead of guessing.

The `/learn` command is the user's explicit request to prepare the skill update from the supplied material. Still follow normal safety boundaries: do not delete skills, overwrite unrelated content, restart services, change credentials/providers/gateways/cron/systemd/autostart, or publish/send externally without separate explicit approval."""

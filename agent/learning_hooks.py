"""Learning System Hooks - Integration with AIAgent

Wires the Autonomous Learning System into the agent's conversation flow.
Triggers reflection after task completion based on configured criteria.
"""

import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Global learning system instance
_learning_system = None
_reflection_engine = None
_guardrails = None

def _get_learning_system():
    """Lazy init learning system."""
    global _learning_system
    if _learning_system is None:
        try:
            from agent.autonomous_learning import get_learning_system
            _learning_system = get_learning_system()
        except Exception as e:
            logger.debug(f"Learning system not available: {e}")
    return _learning_system

def _get_reflection_engine():
    """Lazy init reflection engine."""
    global _reflection_engine
    if _reflection_engine is None:
        try:
            from agent.reflection_engine import get_reflection_engine
            _reflection_engine = get_reflection_engine()
        except Exception as e:
            logger.debug(f"Reflection engine not available: {e}")
    return _reflection_engine

def _get_guardrails():
    """Lazy init guardrails."""
    global _guardrails
    if _guardrails is None:
        try:
            from agent.behavioral_guardrails import get_guardrails
            _guardrails = get_guardrails()
        except Exception as e:
            logger.debug(f"Guardrails not available: {e}")
    return _guardrails


async def on_conversation_complete(
    agent_instance,
    user_message: str,
    final_response: str,
    messages: list,
    api_calls: int,
    completed: bool,
    iteration_budget_used: int = 0,
    error_count: int = 0,
    **kwargs
):
    """Hook called after conversation completes.
    
    Triggers reflection if:
    - Task used >5 tool calls
    - Task had errors
    - User made corrections
    - High complexity detected
    """
    try:
        # Load config
        from hermes_cli.config import load_config
        cfg = load_config()
        learning_cfg = cfg.get("learning", {})
        
        if not learning_cfg.get("auto_evolve", False):
            return
        
        # Check if we should reflect
        min_tool_calls = learning_cfg.get("reflection_min_tool_calls", 5)
        should_reflect = api_calls >= min_tool_calls
        
        if error_count > 0:
            should_reflect = True
        
        if not should_reflect:
            return
        
        # Get reflection engine
        engine = _get_reflection_engine()
        if engine is None:
            return
        
        logger.info(f"Triggering reflection: {api_calls} tool calls, {error_count} errors")
        
        # Extract tool calls from messages for reflection
        tool_calls = []
        for msg in messages:
            if msg.get("role") == "assistant" and msg.get("tool_calls"):
                tool_calls.extend(msg["tool_calls"])
        
        # Find first error message
        error_message = None
        for msg in messages:
            if msg.get("role") == "tool" and "error" in str(msg.get("content", "")).lower():
                error_message = str(msg.get("content", ""))[:500]
                break
        
        # Run reflection (async) with correct signature
        reflection = await engine.reflect_on_task(
            user_message=user_message,
            final_response=final_response,
            tool_calls=tool_calls,
            success=completed,
            error_message=error_message
        )
        
        if reflection and reflection.skill_candidate:
            # Notify about skill candidate
            _notify_learning_event(
                "🧠 Skill Candidate Detected",
                f"Task: {reflection.task_summary[:100]}...\n"
                f"Reflection: {len(reflection.what_worked)} things worked, "
                f"{len(reflection.what_went_wrong)} issues found"
            )
        
        if reflection and reflection.what_went_wrong:
            # Notify about lessons learned
            _notify_learning_event(
                "📚 Lesson Learned",
                f"Issues: {', '.join(reflection.what_went_wrong[:3])}"
            )
            
    except Exception as e:
        logger.debug(f"Learning hook failed: {e}")


def on_response_generate(
    agent_instance,
    response_text: str,
    context: Dict[str, Any]
) -> str:
    """Hook called before response is delivered to user.
    
    Applies behavioral guardrails to check response quality.
    """
    try:
        guardrails = _get_guardrails()
        if guardrails is None:
            return response_text
        
        # Extract tool_calls from context (agent passes a context dict,
        # but check_response expects List[Dict] of tool calls)
        tool_calls = context.get("tool_calls", []) if isinstance(context, dict) else context
        
        # Check response against guardrails
        result = guardrails.check_response(response_text, tool_calls)
        
        if not result.passed:
            violation_names = [v.rule_name for v in result.violations]
            logger.warning(f"Guardrail violations: {violation_names}")
            _notify_learning_event(
                "🛡️ Guardrail Triggered",
                f"Violations: {', '.join(violation_names)}\n"
                f"Corrections applied: {result.corrections_applied}"
            )
            return result.corrected_response or response_text
            
    except Exception as e:
        logger.debug(f"Guardrail check failed: {e}")
    
    return response_text


def _notify_learning_event(title: str, details: str):
    """Send learning event notification to Telegram."""
    try:
        import os
        from tools.send_message_tool import send_message
        
        # Only notify if Telegram is configured
        chat_id = os.getenv("TELEGRAM_HOME_CHANNEL")
        if not chat_id:
            return
        
        message = f"{title}\n{'─' * 30}\n{details}"
        
        # Async send in background
        asyncio.create_task(
            send_message(
                platform="telegram",
                chat_id=chat_id,
                content=message
            )
        )
    except Exception as e:
        logger.debug(f"Learning notification failed: {e}")


# Hook registration
LEARNING_HOOKS = {
    "on_conversation_complete": on_conversation_complete,
    "on_response_generate": on_response_generate,
}

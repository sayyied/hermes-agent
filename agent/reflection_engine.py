"""Reflection Engine - Automatic Task Analysis for Autonomous Learning

Triggers after task completion to analyze what went wrong, what worked,
and whether this workflow should become a skill.

Uses auxiliary client (cheap models) for analysis to minimize cost.
Stores reflections in Honcho (PostgreSQL) with AGENT_LEARNING workspace.
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from pathlib import Path

from hermes_cli.config import get_hermes_home, load_config

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _reflection_health_path() -> Path:
    return Path(get_hermes_home()) / "logs" / "reflection_health.json"


# Import existing infrastructure
try:
    from agent.auxiliary_client import async_call_llm, extract_content_or_reasoning
except ImportError:
    # Fallback - auxiliary client not available
    async_call_llm = None
    extract_content_or_reasoning = None
    logger.warning("auxiliary_client not available, reflection will use main LLM")

# MemoryType enum for classification
class MemoryType:
    """Memory classification types."""
    USER_PREFERENCE = "user_preference"
    ENVIRONMENT_FACT = "environment_fact"
    PROCEDURAL_KNOWLEDGE = "procedural_knowledge"
    PROJECT_CONTEXT = "project_context"
    AGENT_LEARNING = "agent_learning"
    WORKFLOW_PATTERN = "workflow_pattern"
    ERROR_LESSON = "error_lesson"
    USER_CORRECTION = "user_correction"

def classify_memory(text: str) -> tuple[MemoryType, str]:
    """Simple rule-based memory classification."""
    text_lower = text.lower()
    
    if any(w in text_lower for w in ['error', 'mistake', 'failed', 'wrong', 'bug']):
        return MemoryType.ERROR_LESSON, "Detected error pattern"
    elif any(w in text_lower for w in ['workflow', 'process', 'steps', 'how to']):
        return MemoryType.WORKFLOW_PATTERN, "Detected workflow pattern"
    elif any(w in text_lower for w in ['user said', 'user wants', 'user prefers']):
        return MemoryType.USER_CORRECTION, "Detected user correction"
    elif any(w in text_lower for w in ['learned', 'reflection', 'insight']):
        return MemoryType.AGENT_LEARNING, "Detected learning insight"
    else:
        return MemoryType.PROCEDURAL_KNOWLEDGE, "General procedural knowledge"


class ReflectionResult:
    """Result of a task reflection."""
    
    def __init__(
        self,
        reflection_id: str,
        task_summary: str,
        what_went_wrong: List[str],
        what_worked: List[str],
        user_frustration: Optional[str],
        skill_candidate: bool,
        memory_priority: str,  # high, medium, low
        raw_reflection: str,
        success: Optional[bool] = None,  # NEW: Did the task succeed?
        success_confidence: Optional[float] = None,  # NEW: 0.0-1.0 confidence
        error_rate: Optional[float] = None,  # NEW: error_count / tool_count
        tool_calls: Optional[List[str]] = None,  # NEW: Tools used in task
        skills_used: Optional[List[str]] = None  # NEW: Skills identified by reflection LLM
    ):
        self.reflection_id = reflection_id
        self.task_summary = task_summary
        self.what_went_wrong = what_went_wrong
        self.what_worked = what_worked
        self.user_frustration = user_frustration
        self.skill_candidate = skill_candidate
        self.memory_priority = memory_priority
        self.raw_reflection = raw_reflection
        self.success = success
        self.success_confidence = success_confidence
        self.error_rate = error_rate
        self.tool_calls = tool_calls or []
        self.skills_used = skills_used or []
        self.timestamp = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "reflection_id": self.reflection_id,
            "task_summary": self.task_summary,
            "what_went_wrong": self.what_went_wrong,
            "what_worked": self.what_worked,
            "user_frustration": self.user_frustration,
            "skill_candidate": self.skill_candidate,
            "skills_used": self.skills_used,
            "memory_priority": self.memory_priority,
            "success": self.success,
            "success_confidence": self.success_confidence,
            "error_rate": self.error_rate,
            "tool_calls": self.tool_calls,
            "timestamp": self.timestamp
        }


class ReflectionEngine:
    """Automatically reflects on completed tasks."""
    
    def __init__(
        self,
        min_iterations: int = 5,
        max_reflection_tokens: int = 1500,  # Increased for Gemini reasoning + JSON output
        store_reflections: bool = True,
        auxiliary_task: str = "reflection_analysis",
    ):
        self.min_iterations = min_iterations
        self.max_reflection_tokens = max_reflection_tokens
        self.store_reflections = store_reflections
        self.auxiliary_task = auxiliary_task
        self._reflection_count = 0
        self._health_path = _reflection_health_path()
    
    def should_reflect(
        self,
        iteration_count: int,
        error_occurred: bool = False,
        user_corrected: bool = False,
        tool_failures: int = 0
    ) -> bool:
        """Determine if reflection should trigger for this task."""
        # Always reflect if user corrected us
        if user_corrected:
            return True
        
        # Always reflect if errors occurred
        if error_occurred:
            return True
        
        # Reflect if multiple tool failures
        if tool_failures >= 2:
            return True
        
        # Reflect if complex task (many iterations)
        if iteration_count >= self.min_iterations:
            return True
        
        return False
    
    def _write_health_event(self, event: str, **extra: Any) -> None:
        """Persist reflection health counters for monitors and starvation detection."""
        try:
            self._health_path.parent.mkdir(parents=True, exist_ok=True)
            if self._health_path.exists():
                state = json.loads(self._health_path.read_text())
                if not isinstance(state, dict):
                    state = {}
            else:
                state = {}
        except Exception:
            state = {}

        now = _utc_now_iso()
        state.setdefault("attempts_total", 0)
        state.setdefault("successes_total", 0)
        state.setdefault("failures_total", 0)
        state.setdefault("store_honcho_success_total", 0)
        state.setdefault("store_honcho_failure_total", 0)
        state.setdefault("store_file_success_total", 0)
        state.setdefault("store_file_failure_total", 0)

        if event == "attempt":
            state["attempts_total"] += 1
            state["last_attempt_at"] = now
        elif event == "success":
            state["successes_total"] += 1
            state["last_success_at"] = now
        elif event == "failure":
            state["failures_total"] += 1
            state["last_failure_at"] = now
        elif event == "store_result":
            honcho_ok = bool(extra.get("honcho_ok"))
            file_ok = bool(extra.get("file_ok"))
            state["last_store_at"] = now
            state["last_store_honcho_ok"] = honcho_ok
            state["last_store_file_ok"] = file_ok
            if honcho_ok:
                state["store_honcho_success_total"] += 1
                state["last_store_honcho_success_at"] = now
            else:
                state["store_honcho_failure_total"] += 1
            if file_ok:
                state["store_file_success_total"] += 1
                state["last_store_file_success_at"] = now
            else:
                state["store_file_failure_total"] += 1

        if extra:
            state.update({k: v for k, v in extra.items() if v is not None})

        try:
            self._health_path.write_text(json.dumps(state, indent=2))
        except Exception as exc:
            logger.debug(f"Reflection health write failed: {exc}")

    async def reflect_on_task(
        self,
        user_message: str,
        final_response: str,
        tool_calls: List[Dict[str, Any]],
        success: bool,
        error_message: Optional[str] = None,
        max_retries: int = 3,
        skill_index: Optional[str] = None
    ) -> Optional[ReflectionResult]:
        """Generate reflection for a completed task.
        
        Args:
            user_message: Original user request
            final_response: Agent's final response
            tool_calls: List of tool calls made during task
            success: Whether task completed successfully
            error_message: Error message if task failed
            max_retries: Number of retries on JSON parse failure
            skill_index: Compact skill index for identifying skills_used
            
        Returns:
            ReflectionResult or raises exception if reflection fails
        """
        import asyncio
        
        # Build reflection prompt
        prompt = self._build_reflection_prompt(
            user_message=user_message,
            final_response=final_response,
            tool_calls=tool_calls,
            success=success,
            error_message=error_message,
            skill_index=skill_index
        )
        
        last_error = None
        self._write_health_event(event="attempt")
        
        for attempt in range(max_retries):
            try:
                if async_call_llm is None or extract_content_or_reasoning is None:
                    raise RuntimeError("auxiliary_client is unavailable for reflection analysis")

                # Use task-based auxiliary routing so reflection can inherit config
                # overrides and the provider auto-fallback chain.
                response = await async_call_llm(
                    task=self.auxiliary_task,
                    messages=[
                        {
                            "role": "system",
                            "content": "You analyze completed tasks to extract lessons learned. Output ONLY a valid JSON object. Do not explain, reason, or add any text before or after the JSON. Start your response with { and end with }."
                        },
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1,
                    max_tokens=self.max_reflection_tokens
                )
                
                content = extract_content_or_reasoning(response)
                if not content:
                    raise ValueError("Reflection analysis returned empty content")
                
                # Parse structured reflection - will raise on invalid JSON
                reflection = self._parse_reflection(content)
                
                # Store reflection in Honcho if enabled
                if self.store_reflections and reflection:
                    await self._store_reflection(reflection, user_message)
                
                self._reflection_count += 1
                self._write_health_event(
                    event="success",
                    last_reflection_id=reflection.reflection_id,
                    last_task_summary=reflection.task_summary[:200],
                    last_error=None,
                )
                logger.debug(f"Generated reflection {reflection.reflection_id}")
                
                return reflection
                
            except Exception as e:
                last_error = e
                logger.warning(f"Reflection attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5 * (attempt + 1))  # Exponential backoff
                continue
        
        # All retries failed - raise the last error
        self._write_health_event(event="failure", last_error=str(last_error)[:500] if last_error else "unknown")
        raise RuntimeError(f"Reflection failed after {max_retries} attempts: {last_error}")
    
    def _build_reflection_prompt(
        self,
        user_message: str,
        final_response: str,
        tool_calls: List[Dict[str, Any]],
        success: bool,
        error_message: Optional[str],
        skill_index: Optional[str] = None
    ) -> str:
        """Build prompt for reflection analysis."""
        
        # Truncate for token efficiency
        user_short = user_message[:200] + "..." if len(user_message) > 200 else user_message
        response_short = final_response[:300] + "..." if len(final_response) > 300 else final_response
        
        tool_summary = []
        for tc in tool_calls[-5:]:  # Last 5 tools only
            name = tc.get("name", tc.get("function", {}).get("name", "unknown"))
            tool_summary.append(name)
        
        success_str = "SUCCESS" if success else "FAILURE"
        
        # Build skills section if index provided
        skills_section = ""
        if skill_index:
            skills_section = f"""
AVAILABLE SKILLS (by category):
{skill_index}
"""
        
        prompt = f"""Analyze this completed task and extract lessons:

TASK: {user_short}

OUTCOME: {success_str}
{error_message if error_message else ""}

TOOLS USED: {', '.join(tool_summary) if tool_summary else 'none'}

RESPONSE: {response_short}
{skills_section}
Analyze and return JSON:
{{
  "task_summary": "One-line summary of what was attempted",
  "what_went_wrong": ["list", "of", "mistakes"],
  "what_worked": ["list", "of", "successful", "approaches"],
  "user_frustration": "Any frustration signals detected or null",
  "skill_candidate": true/false,
  "skills_used": ["exact", "skill", "names", "from", "index"],
  "memory_priority": "high/medium/low",
  "success": true/false/null,
  "success_confidence": 0.0-1.0,
  "error_rate": 0.0-1.0,
  "tool_calls": ["list", "of", "tool", "names", "used"]
}}

RULES for skill_candidate:
- true ONLY if: task used a reusable workflow pattern that does NOT already have a skill, AND the workflow is likely needed again
- false if: one-off task, simple fix, debugging session, or the approach already exists as a skill
- Most tasks should be false

RULES for skills_used:
- List which skill(s) from the index above were relevant to this task
- Use the exact skill name from the index (e.g. "browser-use", "polymarket-bot-debug")
- Leave empty [] if no specific skill was used or if task was purely manual"""
        
        return prompt
    
    def _parse_reflection(self, content: str) -> Optional[ReflectionResult]:
        """Parse structured reflection from LLM output.
        
        Raises JSONDecodeError if parsing fails - no graceful fallback.
        """
        import uuid
        
        # Extract JSON from response
        # Handle case where model wraps in markdown
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        # Strip any leading/trailing whitespace and newlines
        content = content.strip()

        # If content isn't pure JSON (reasoning models add verbose text),
        # extract the JSON object using regex
        if not content.startswith("{"):
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group()
            else:
                raise ValueError(f"No JSON object found in reflection output: {content[:200]}")

        # Parse JSON - will raise JSONDecodeError if invalid
        data = json.loads(content)
        
        # Validate required fields
        if not isinstance(data, dict):
            raise ValueError(f"Expected JSON object, got {type(data).__name__}")
        
        # Calculate success metrics
        success = data.get("success")
        success_confidence = data.get("success_confidence")
        error_rate = data.get("error_rate")
        tool_calls = data.get("tool_calls", [])
        
        # Extract skills_used — validate it's a list of strings
        skills_used = data.get("skills_used", [])
        if not isinstance(skills_used, list):
            skills_used = []
        skills_used = [s for s in skills_used if isinstance(s, str) and s.strip()][:5]
        
        # If success not explicitly provided, infer from what_went_wrong/what_worked
        if success is None:
            what_went_wrong = data.get("what_went_wrong", [])
            what_worked = data.get("what_worked", [])
            
            # Simple heuristic: more worked than wrong = success
            if len(what_worked) > len(what_went_wrong):
                success = True
                success_confidence = 0.7
            elif len(what_went_wrong) > len(what_worked):
                success = False
                success_confidence = 0.7
            else:
                success = None
                success_confidence = 0.5
        
        # Calculate error rate if not provided
        if error_rate is None and tool_calls:
            # This would need actual error count from tool calls
            # For now, estimate from what_went_wrong
            error_count = len(data.get("what_went_wrong", []))
            error_rate = error_count / max(len(tool_calls), 1)
        
        return ReflectionResult(
            reflection_id=f"refl_{uuid.uuid4().hex[:8]}",
            task_summary=data.get("task_summary", "Unknown task"),
            what_went_wrong=data.get("what_went_wrong", []),
            what_worked=data.get("what_worked", []),
            user_frustration=data.get("user_frustration"),
            skill_candidate=data.get("skill_candidate", False),
            memory_priority=data.get("memory_priority", "medium"),
            raw_reflection=content,
            success=success,
            success_confidence=success_confidence,
            error_rate=error_rate,
            tool_calls=tool_calls,
            skills_used=skills_used
        )
    
    async def _store_reflection(
        self,
        reflection: ReflectionResult,
        user_message: str
    ) -> bool:
        """Store reflection in Honcho PostgreSQL and file backup."""
        try:
            # Use existing classification (now imported at top)
            content = json.dumps(reflection.to_dict(), indent=2)
            mem_type, reason = classify_memory(content)
            
            # Determine importance based on content
            importance = 0.5  # Default medium importance
            if reflection.skill_candidate:
                importance = 0.8
            if reflection.what_went_wrong:
                importance = 0.7
            if reflection.memory_priority == "high":
                importance = 0.9
            
            # Only store if important enough
            if importance < 0.3:
                logger.debug("Reflection importance too low, skipping storage")
                return False
            
            # Store in Honcho PostgreSQL (primary)
            honcho_stored = await self._store_reflection_honcho(reflection, user_message, importance)
            
            # Always store to file as backup (for backwards compatibility)
            file_stored = self._store_reflection_file(reflection)
            self._write_health_event(
                event="store_result",
                honcho_ok=honcho_stored,
                file_ok=file_stored,
                last_store_reflection_id=reflection.reflection_id,
            )
            
            return honcho_stored or file_stored
                
        except Exception as e:
            logger.warning(f"Reflection storage failed: {e}")
            return False
    
    async def _store_reflection_honcho(
        self,
        reflection: ReflectionResult,
        user_message: str,
        importance: float
    ) -> bool:
        """Store reflection in Honcho PostgreSQL."""
        try:
            import os
            import requests
            
            # Get profile name from environment or default
            profile = os.environ.get("HERMES_PROFILE", "sayeeda")
            
            # Honcho API endpoint
            honcho_url = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
            
            # Prepare reflection data for Honcho
            reflection_data = {
                "profile": profile,
                "task_summary": reflection.task_summary[:500],  # Truncate for DB
                "what_went_wrong": reflection.what_went_wrong,
                "what_worked": reflection.what_worked,
                "user_frustration": reflection.user_frustration,
                "skill_candidate": reflection.skill_candidate,
                "memory_priority": reflection.memory_priority,
                "success": reflection.success if hasattr(reflection, 'success') else None,
                "success_confidence": reflection.success_confidence if hasattr(reflection, 'success_confidence') else None,
                "tool_calls": reflection.tool_calls if hasattr(reflection, 'tool_calls') else [],
                "raw_reflection": reflection.raw_reflection[:2000] if reflection.raw_reflection else None,
                "reflection_id": reflection.reflection_id
            }
            
            # Store via Honcho messages API (reuse existing overflow pattern)
            workspace_id = "learning"
            session_id = f"reflections_{profile}"
            peer_id = "hermes_learning"
            
            # Ensure session exists
            requests.post(
                f"{honcho_url}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )
            
            # Store reflection as message with metadata
            r = requests.post(
                f"{honcho_url}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
                json={"messages": [{
                    "role": "user",
                    "peer_id": peer_id,
                    "content": json.dumps(reflection_data),
                    "metadata": {
                        "type": "reflection",
                        "profile": profile,
                        "skill_candidate": reflection.skill_candidate,
                        "memory_priority": reflection.memory_priority,
                        "importance": importance
                    }
                }]},
                timeout=10,
            )
            
            if r.status_code == 201:
                logger.debug(f"Stored reflection in Honcho: {reflection.reflection_id}")
                return True
            else:
                logger.warning(f"Honcho reflection storage failed: {r.status_code} - {r.text[:100]}")
                return False
                
        except Exception as e:
            logger.debug(f"Honcho reflection storage failed: {e}")
            return False
    
    def _store_reflection_file(self, reflection: ReflectionResult) -> bool:
        """Store reflection to file as backup."""
        try:
            from pathlib import Path
            
            learning_dir = Path(get_hermes_home()) / "learning" / "reflections"
            learning_dir.mkdir(parents=True, exist_ok=True)
            
            reflection_file = learning_dir / f"{reflection.reflection_id}.json"
            with open(reflection_file, 'w') as f:
                json.dump(reflection.to_dict(), f, indent=2)
            
            logger.debug(f"Stored reflection to file: {reflection_file}")
            return True
        except Exception as e:
            logger.debug(f"File reflection storage failed: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get reflection engine statistics."""
        return {
            "reflection_count": self._reflection_count,
            "min_iterations": self.min_iterations,
            "store_reflections": self.store_reflections
        }


# Global instance (lazy initialization)
_reflection_engine: Optional[ReflectionEngine] = None


def get_reflection_engine() -> ReflectionEngine:
    """Get or create global reflection engine instance."""
    global _reflection_engine
    if _reflection_engine is None:
        config = load_config()
        learning_cfg = config.get("learning", {}) if isinstance(config, dict) else {}
        _reflection_engine = ReflectionEngine(
            min_iterations=int(learning_cfg.get("reflection_min_iterations", 5)),
            max_reflection_tokens=int(learning_cfg.get("reflection_max_tokens", 1500)),
            store_reflections=bool(learning_cfg.get("auto_reflect", True)),
            auxiliary_task="reflection_analysis",
        )
    return _reflection_engine


def reset_reflection_engine():
    """Reset global instance (for testing)."""
    global _reflection_engine
    _reflection_engine = None

"""
Meta-Cognitive Tool Gating — HDPO-Inspired Implementation.

Implements dual-channel tool evaluation inspired by the HDPO framework
from "Act Wisely" (Yan et al., 2026, arXiv 2604.08545).

Core idea: Tools should only be called when they genuinely help.
Two independent channels:
  1. Accuracy Channel — did the tool call change the outcome?
  2. Efficiency Channel — was the tool call necessary?

These are evaluated SEPARATELY (not scalarized into one reward).
This avoids the "coupled reward" problem where efficiency signals
get washed out by accuracy variance.

Usage:
    from agent.meta_cognitive_gate import get_cognitive_gate

    gate = get_cognitive_gate()

    # Pre-call: should we use this tool?
    decision = gate.should_invoke_tool(
        tool_name="web_search",
        context="User asked about today's weather",
        agent_confidence=0.9,  # Agent is 90% sure it knows
    )
    if not decision.invoke:
        print(f"Skip: {decision.reason}")

    # Post-call: did the tool help?
    score = gate.evaluate_tool_usefulness(
        tool_name="web_search",
        tool_result="Weather data...",
        response_before="I think it's sunny",
        response_after="It's 72F and sunny in NYC",
    )
"""

import json
import logging
import math
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


@dataclass
class GatingDecision:
    """Decision on whether to invoke a tool."""
    invoke: bool
    confidence: float       # How confident the gate is (0-1)
    reason: str             # Human-readable reason
    channel: str            # "accuracy" or "efficiency"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolUsefulnessScore:
    """Post-call evaluation of tool usefulness."""
    tool_name: str
    accuracy_score: float   # Did the tool change the answer? (0-1)
    efficiency_score: float # Was the tool necessary? (0-1)
    combined_score: float   # Weighted combination
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MetaCognitiveGate:
    """HDPO-inspired meta-cognitive tool gating system.

    Implements the key insight from Act Wisely:
    - Accuracy and efficiency are ORTHOGONAL objectives
    - They must be evaluated on SEPARATE channels
    - Efficiency is only meaningful within accurate trajectories
    """

    def __init__(
        self,
        accuracy_weight: float = 0.7,
        efficiency_weight: float = 0.3,
        confidence_threshold: float = 0.85,
        usefulness_threshold: float = 0.3,
        tool_necessity_decay: float = 0.5,
    ):
        """
        Args:
            accuracy_weight: Weight for accuracy channel in combined score
            efficiency_weight: Weight for efficiency channel in combined score
            confidence_threshold: Skip tool if agent confidence > this
            usefulness_threshold: Below this, tool was probably unnecessary
            tool_necessity_decay: Power-law decay for tool necessity
        """
        self.accuracy_weight = accuracy_weight
        self.efficiency_weight = efficiency_weight
        self.confidence_threshold = confidence_threshold
        self.usefulness_threshold = usefulness_threshold
        self.tool_necessity_decay = tool_necessity_decay

        # Track per-tool metrics
        self._tool_scores: Dict[str, List[ToolUsefulnessScore]] = {}
        self._tool_invocation_count: Dict[str, int] = {}
        self._tool_skip_count: Dict[str, int] = {}

        self._load()

    @property
    def _store_path(self) -> Path:
        hermes_home = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
        path = hermes_home / "learning" / "meta_cognitive_scores.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def should_invoke_tool(
        self,
        tool_name: str,
        context: str,
        agent_confidence: float = 0.0,
        tool_history: Optional[List[str]] = None,
    ) -> GatingDecision:
        """Pre-call gate: decide if a tool should be invoked.

        This implements the HDPO insight: we shouldn't scalarize the
        decision. Instead, evaluate two channels independently:
        1. Is the tool LIKELY to help? (accuracy channel)
        2. Is the tool NECESSARY? (efficiency channel)

        Args:
            tool_name: Name of the tool being considered
            context: The current reasoning context/answer draft
            agent_confidence: How confident the agent is in its current answer (0-1)
            tool_history: Recent tool calls in this conversation

        Returns:
            GatingDecision with invoke/recommendation
        """

        # Channel 1: Accuracy — will this tool help?
        accuracy_assessment = self._assess_accuracy_need(tool_name, context)

        # Channel 2: Efficiency — is this tool necessary?
        efficiency_assessment = self._assess_efficiency_need(
            tool_name, agent_confidence, tool_history or []
        )

        # Combine channels (HDPO-style: evaluate separately, combine at decision)
        if agent_confidence >= self.confidence_threshold:
            # High confidence → efficiency dominates
            if efficiency_assessment < 0.3:
                return GatingDecision(
                    invoke=False,
                    confidence=agent_confidence,
                    reason=f"High confidence ({agent_confidence:.0%}) — tool likely unnecessary",
                    channel="efficiency",
                    metadata={
                        "accuracy_need": accuracy_assessment,
                        "efficiency_need": efficiency_assessment,
                    },
                )

        if not accuracy_assessment and not efficiency_assessment:
            return GatingDecision(
                invoke=False,
                confidence=0.5,
                reason="Neither accuracy nor efficiency channel supports tool use",
                channel="combined",
                metadata={
                    "accuracy_need": accuracy_assessment,
                    "efficiency_need": efficiency_assessment,
                },
            )

        # Check tool-specific history
        tool_scores = self._tool_scores.get(tool_name, [])
        if len(tool_scores) >= 5:
            recent_avg = sum(
                s.combined_score for s in tool_scores[-10:]
            ) / min(len(tool_scores), 10)
            if recent_avg < self.usefulness_threshold:
                return GatingDecision(
                    invoke=False,
                    confidence=recent_avg,
                    reason=f"Tool '{tool_name}' has low recent usefulness ({recent_avg:.0%})",
                    channel="historical",
                    metadata={"recent_avg": recent_avg, "sample_size": len(tool_scores)},
                )

        return GatingDecision(
            invoke=True,
            confidence=max(accuracy_assessment, efficiency_assessment),
            reason="Tool use supported by accuracy/efficiency assessment",
            channel="combined",
            metadata={
                "accuracy_need": accuracy_assessment,
                "efficiency_need": efficiency_assessment,
            },
        )

    def evaluate_tool_usefulness(
        self,
        tool_name: str,
        tool_result: str,
        response_before: str,
        response_after: str,
        task_completed: bool = True,
    ) -> ToolUsefulnessScore:
        """Post-call evaluation: did the tool actually help?

        Implements HDPO's dual-channel scoring:
        - Accuracy channel: Did the response change meaningfully?
        - Efficiency channel: Was the change necessary for correctness?

        Args:
            tool_name: Tool that was called
            tool_result: What the tool returned
            response_before: What the agent would have said without tool
            response_after: What the agent said with the tool result
            task_completed: Whether the task was completed successfully

        Returns:
            ToolUsefulnessScore with accuracy/efficiency breakdown
        """

        # Accuracy channel: did the tool change the response?
        accuracy = self._compute_accuracy_impact(
            response_before, response_after, task_completed
        )

        # Efficiency channel: was the change necessary?
        # Key HDPO insight: efficiency is ONLY meaningful if task was completed
        if not task_completed:
            efficiency = 0.0  # Incorrect trajectory → no efficiency credit
        else:
            efficiency = self._compute_efficiency(
                tool_name, tool_result, response_before, response_after
            )

        # Combined score (decoupled until final combination)
        combined = (
            self.accuracy_weight * accuracy +
            self.efficiency_weight * efficiency
        )

        score = ToolUsefulnessScore(
            tool_name=tool_name,
            accuracy_score=accuracy,
            efficiency_score=efficiency,
            combined_score=combined,
        )

        # Store for historical tracking
        if tool_name not in self._tool_scores:
            self._tool_scores[tool_name] = []
        self._tool_scores[tool_name].append(score)

        # Keep last 100 per tool
        self._tool_scores[tool_name] = self._tool_scores[tool_name][-100:]

        self._save()

        return score

    def record_invocation(self, tool_name: str, invoked: bool):
        """Track whether a tool was invoked or skipped."""
        if invoked:
            self._tool_invocation_count[tool_name] = (
                self._tool_invocation_count.get(tool_name, 0) + 1
            )
        else:
            self._tool_skip_count[tool_name] = (
                self._tool_skip_count.get(tool_name, 0) + 1
            )

    def get_tool_efficiency_report(self) -> Dict[str, Any]:
        """Generate an efficiency report for all tracked tools."""
        report = {}

        for tool_name, scores in self._tool_scores.items():
            if not scores:
                continue

            recent = scores[-20:]
            invoked = self._tool_invocation_count.get(tool_name, 0)
            skipped = self._tool_skip_count.get(tool_name, 0)

            report[tool_name] = {
                "total_evaluations": len(scores),
                "avg_accuracy": round(
                    sum(s.accuracy_score for s in recent) / len(recent), 3
                ),
                "avg_efficiency": round(
                    sum(s.efficiency_score for s in recent) / len(recent), 3
                ),
                "avg_combined": round(
                    sum(s.combined_score for s in recent) / len(recent), 3
                ),
                "invocation_rate": round(
                    invoked / max(invoked + skipped, 1), 3
                ),
                "invoked": invoked,
                "skipped": skipped,
                "verdict": self._verdict(
                    sum(s.combined_score for s in recent) / len(recent)
                ),
            }

        return report

    def _assess_accuracy_need(self, tool_name: str, context: str) -> float:
        """Accuracy channel: does this tool potentially help with correctness?"""
        # Heuristic-based assessment
        context_lower = context.lower()

        tool_accuracy_signals = {
            "web_search": ["search", "find", "look up", "latest", "current", "today"],
            "terminal": ["run", "execute", "command", "script", "install", "build"],
            "read_file": ["read", "check", "look at", "examine", "file", "code"],
            "write_file": ["write", "create", "save", "generate", "output"],
            "browser_navigate": ["browse", "website", "url", "page", "online"],
            "execute_code": ["calculate", "compute", "test", "verify", "python"],
            "delegate_task": ["research", "complex", "multiple", "parallel"],
            "session_search": ["remember", "before", "previous", "last time"],
        }

        signals = tool_accuracy_signals.get(tool_name, [])
        if not signals:
            return 0.5  # Unknown tool, neutral assessment

        matches = sum(1 for signal in signals if signal in context_lower)
        return min(matches / len(signals) * 2, 1.0)  # Scale to 0-1

    def _assess_efficiency_need(
        self,
        tool_name: str,
        agent_confidence: float,
        tool_history: List[str],
    ) -> float:
        """Efficiency channel: is this tool NECESSARY right now?"""
        # If we've called this tool recently, probably redundant
        if tool_name in tool_history[-3:]:
            return 0.2

        # Higher confidence → less need for tools
        efficiency = 1.0 - agent_confidence

        # Penalize if many tool calls already
        if len(tool_history) > 10:
            efficiency *= 0.5

        return max(efficiency, 0.0)

    def _compute_accuracy_impact(
        self,
        before: str,
        after: str,
        task_completed: bool,
    ) -> float:
        """Did the tool change the response meaningfully?"""
        if not task_completed:
            return 0.1  # Tool didn't help complete the task

        if not before or not after:
            return 0.5

        # Simple text similarity (Jaccard on words)
        words_before = set(before.lower().split())
        words_after = set(after.lower().split())

        if not words_before or not words_after:
            return 0.5

        intersection = len(words_before & words_after)
        union = len(words_before | words_after)

        similarity = intersection / union if union > 0 else 0

        # High similarity = low impact (tool didn't change much)
        # Low similarity = high impact (tool changed the answer)
        impact = 1.0 - similarity

        return round(impact, 3)

    def _compute_efficiency(
        self,
        tool_name: str,
        tool_result: str,
        before: str,
        after: str,
    ) -> float:
        """Was the tool call efficient/necessary?"""
        # If the tool result was empty or error, not efficient
        if not tool_result or "error" in tool_result.lower()[:50]:
            return 0.1

        # If the response barely changed, probably unnecessary
        words_before = set(before.lower().split()) if before else set()
        words_after = set(after.lower().split()) if after else set()
        if words_before and words_after:
            similarity = len(words_before & words_after) / max(
                len(words_before | words_after), 1
            )
            if similarity > 0.95:
                return 0.2  # Response barely changed

        # If tool result was used (words from result appear in after)
        result_words = set(tool_result.lower().split()[:50])
        after_words = set(after.lower().split())
        overlap = len(result_words & after_words) / max(len(result_words), 1)

        return min(overlap * 2, 1.0)  # Scale overlap to efficiency

    def _verdict(self, combined_score: float) -> str:
        """Human-readable verdict on tool usefulness."""
        if combined_score >= 0.7:
            return "highly_useful"
        elif combined_score >= 0.4:
            return "moderately_useful"
        elif combined_score >= 0.2:
            return "marginally_useful"
        else:
            return "unnecessary"

    def _save(self):
        """Persist scores to disk."""
        try:
            data = {
                "tool_scores": {
                    tool: [s.to_dict() for s in scores[-50:]]  # Keep last 50 per tool
                    for tool, scores in self._tool_scores.items()
                },
                "invocation_count": self._tool_invocation_count,
                "skip_count": self._tool_skip_count,
                "config": {
                    "accuracy_weight": self.accuracy_weight,
                    "efficiency_weight": self.efficiency_weight,
                    "confidence_threshold": self.confidence_threshold,
                    "usefulness_threshold": self.usefulness_threshold,
                },
            }
            self._store_path.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.error(f"Failed to save meta-cognitive scores: {e}")

    def _load(self):
        """Load scores from disk."""
        try:
            if not self._store_path.exists():
                return
            data = json.loads(self._store_path.read_text())

            for tool, score_dicts in data.get("tool_scores", {}).items():
                self._tool_scores[tool] = [
                    ToolUsefulnessScore(**sd) for sd in score_dicts
                ]

            self._tool_invocation_count = data.get("invocation_count", {})
            self._tool_skip_count = data.get("skip_count", {})

            logger.info(
                f"Loaded meta-cognitive scores: "
                f"{sum(len(s) for s in self._tool_scores.values())} evaluations, "
                f"{len(self._tool_scores)} tools"
            )
        except Exception as e:
            logger.error(f"Failed to load meta-cognitive scores: {e}")


# ─── Global Instance ─────────────────────────────────────────────────

_gate: Optional[MetaCognitiveGate] = None


def get_cognitive_gate() -> MetaCognitiveGate:
    """Get or create global meta-cognitive gate instance."""
    global _gate
    if _gate is None:
        _gate = MetaCognitiveGate()
    return _gate


def reset_cognitive_gate():
    """Reset global instance (for testing)."""
    global _gate
    _gate = None

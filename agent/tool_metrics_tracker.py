"""
Tool Metrics Tracker - Tracks tool-level performance.

Monitors:
- Success rate per tool
- Average latency
- Error patterns
- Last failure timestamp

Integrates with the agent loop to track every tool call.
"""

import json
import logging
import os
import time
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field

logger = logging.getLogger(__name__)

HONCHO_URL = os.environ.get("HONCHO_API_URL", "http://localhost:8001")


@dataclass
class ToolCall:
    """A single tool call record."""
    tool_name: str
    profile: str
    success: bool
    latency_ms: float
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ToolMetrics:
    """Aggregated metrics for a tool."""
    tool_name: str
    profile: Optional[str]
    success_count: int = 0
    failure_count: int = 0
    total_calls: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    last_success: Optional[str] = None
    last_failure: Optional[str] = None
    error_patterns: Dict[str, int] = field(default_factory=dict)
    # HDPO-inspired usefulness tracking
    avg_usefulness: float = 0.0
    avg_accuracy_impact: float = 0.0
    avg_efficiency: float = 0.0
    invocation_count: int = 0
    skip_count: int = 0
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ToolMetricsTracker:
    """Tracks tool performance metrics."""
    
    def __init__(self):
        self.metrics: Dict[str, ToolMetrics] = {}
        self.recent_calls: List[ToolCall] = []
        self.max_recent_calls = 1000
        self.profile = os.environ.get("HERMES_PROFILE", "sayeeda")
    
    def record_tool_call(
        self,
        tool_name: str,
        success: bool,
        latency_ms: float,
        error: Optional[str] = None
    ):
        """Record a tool call for metrics tracking."""
        
        # Create tool call record
        call = ToolCall(
            tool_name=tool_name,
            profile=self.profile,
            success=success,
            latency_ms=latency_ms,
            error=error
        )
        
        # Add to recent calls
        self.recent_calls.append(call)
        if len(self.recent_calls) > self.max_recent_calls:
            self.recent_calls.pop(0)
        
        # Update metrics
        self._update_metrics(call)
        
        # Store to Honcho periodically, but avoid flooding the deriver queue.
        # Default every 100 calls; set HERMES_TOOL_METRICS_HONCHO_INTERVAL=0 to disable.
        try:
            honcho_interval = int(os.environ.get("HERMES_TOOL_METRICS_HONCHO_INTERVAL", "100"))
        except ValueError:
            honcho_interval = 100
        if honcho_interval > 0 and len(self.recent_calls) % honcho_interval == 0:
            self._store_to_honcho()
    
    def _update_metrics(self, call: ToolCall):
        """Update aggregated metrics for a tool."""
        key = f"{call.tool_name}:{call.profile}"
        
        if key not in self.metrics:
            self.metrics[key] = ToolMetrics(
                tool_name=call.tool_name,
                profile=call.profile
            )
        
        metrics = self.metrics[key]
        
        # Update counts
        metrics.total_calls += 1
        if call.success:
            metrics.success_count += 1
            metrics.last_success = call.timestamp
        else:
            metrics.failure_count += 1
            metrics.last_failure = call.timestamp
            
            # Track error patterns
            if call.error:
                error_key = self._categorize_error(call.error)
                metrics.error_patterns[error_key] = (
                    metrics.error_patterns.get(error_key, 0) + 1
                )
        
        # Update success rate
        metrics.success_rate = metrics.success_count / metrics.total_calls
        
        # Update latency (rolling average)
        if metrics.total_calls == 1:
            metrics.avg_latency_ms = call.latency_ms
        else:
            # Exponential moving average
            alpha = 0.1
            metrics.avg_latency_ms = (
                alpha * call.latency_ms + 
                (1 - alpha) * metrics.avg_latency_ms
            )
        
        # Update P95 latency (simplified - use recent calls)
        latencies = [
            c.latency_ms for c in self.recent_calls
            if c.tool_name == call.tool_name and c.profile == call.profile
        ]
        if latencies:
            latencies.sort()
            p95_idx = int(len(latencies) * 0.95)
            metrics.p95_latency_ms = latencies[p95_idx]
        
        metrics.updated_at = datetime.now().isoformat()
    
    def _categorize_error(self, error: str) -> str:
        """Categorize error into pattern."""
        error_lower = error.lower()
        
        if "timeout" in error_lower:
            return "timeout"
        elif "permission" in error_lower or "denied" in error_lower:
            return "permission_denied"
        elif "not found" in error_lower:
            return "not_found"
        elif "connection" in error_lower:
            return "connection_error"
        elif "rate limit" in error_lower:
            return "rate_limited"
        else:
            return "other"
    
    def _store_to_honcho(self):
        """Store metrics to Honcho."""
        try:
            workspace_id = "learning"
            session_id = f"tool_metrics_{self.profile}"
            peer_id = "hermes_metrics"
            
            # Ensure session exists
            requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )
            
            # Store metrics summary
            metrics_summary = {
                "profile": self.profile,
                "timestamp": datetime.now().isoformat(),
                "tools": {
                    key: metrics.to_dict()
                    for key, metrics in self.metrics.items()
                },
                "recent_calls_count": len(self.recent_calls)
            }
            
            r = requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
                json={"messages": [{
                    "role": "user",
                    "peer_id": peer_id,
                    "content": json.dumps(metrics_summary),
                    "metadata": {
                        "type": "tool_metrics",
                        "profile": self.profile,
                        "tool_count": len(self.metrics)
                    }
                }]},
                timeout=10,
            )
            
            if r.status_code == 201:
                logger.debug(f"Stored tool metrics to Honcho")
            else:
                logger.warning(f"Failed to store tool metrics: {r.status_code}")
                
        except Exception as e:
            logger.debug(f"Error storing tool metrics: {e}")
    
    def get_tool_metrics(self, tool_name: Optional[str] = None) -> Dict[str, ToolMetrics]:
        """Get metrics for tools."""
        if tool_name:
            return {
                key: metrics for key, metrics in self.metrics.items()
                if metrics.tool_name == tool_name
            }
        return self.metrics.copy()
    
    def get_tool_stats(self, tool_name: str) -> Dict[str, Any]:
        """Get stats for a specific tool."""
        tool_metrics = [
            metrics for key, metrics in self.metrics.items()
            if metrics.tool_name == tool_name
        ]
        
        if not tool_metrics:
            return {"error": f"No metrics for tool: {tool_name}"}
        
        # Aggregate across profiles
        total_calls = sum(m.total_calls for m in tool_metrics)
        total_success = sum(m.success_count for m in tool_metrics)
        total_failure = sum(m.failure_count for m in tool_metrics)
        
        avg_latency = sum(
            m.avg_latency_ms * m.total_calls for m in tool_metrics
        ) / max(total_calls, 1)
        
        return {
            "tool_name": tool_name,
            "total_calls": total_calls,
            "success_count": total_success,
            "failure_count": total_failure,
            "success_rate": total_success / max(total_calls, 1),
            "avg_latency_ms": avg_latency,
            "profiles": len(tool_metrics),
            "error_patterns": self._merge_error_patterns(tool_metrics)
        }
    
    def _merge_error_patterns(
        self,
        metrics_list: List[ToolMetrics]
    ) -> Dict[str, int]:
        """Merge error patterns from multiple metrics."""
        merged = {}
        for metrics in metrics_list:
            for error, count in metrics.error_patterns.items():
                merged[error] = merged.get(error, 0) + count
        return merged
    
    def get_all_stats(self) -> Dict[str, Any]:
        """Get stats for all tools."""
        tool_names = set(m.tool_name for m in self.metrics.values())
        
        stats = {}
        for tool_name in tool_names:
            stats[tool_name] = self.get_tool_stats(tool_name)
        
        return stats
    
    def get_health_report(self) -> Dict[str, Any]:
        """Get overall tool health report."""
        if not self.metrics:
            return {"status": "no_data"}

        # Find problematic tools
        problematic = []
        for key, metrics in self.metrics.items():
            if metrics.success_rate < 0.8:
                problematic.append({
                    "tool": metrics.tool_name,
                    "profile": metrics.profile,
                    "success_rate": metrics.success_rate,
                    "failure_count": metrics.failure_count
                })

        # Find slow tools
        slow = []
        for key, metrics in self.metrics.items():
            if metrics.avg_latency_ms > 5000:  # > 5 seconds
                slow.append({
                    "tool": metrics.tool_name,
                    "profile": metrics.profile,
                    "avg_latency_ms": metrics.avg_latency_ms,
                    "p95_latency_ms": metrics.p95_latency_ms
                })

        # Find inefficient tools (HDPO-inspired)
        inefficient = []
        for key, metrics in self.metrics.items():
            if metrics.avg_usefulness < 0.3 and metrics.total_calls >= 5:
                inefficient.append({
                    "tool": metrics.tool_name,
                    "profile": metrics.profile,
                    "avg_usefulness": metrics.avg_usefulness,
                    "avg_accuracy_impact": metrics.avg_accuracy_impact,
                    "avg_efficiency": metrics.avg_efficiency,
                    "invocation_rate": (
                        metrics.invocation_count /
                        max(metrics.invocation_count + metrics.skip_count, 1)
                    ),
                })

        return {
            "status": "healthy" if not problematic else "degraded",
            "total_tools": len(set(m.tool_name for m in self.metrics.values())),
            "total_calls": sum(m.total_calls for m in self.metrics.values()),
            "overall_success_rate": (
                sum(m.success_count for m in self.metrics.values()) /
                max(sum(m.total_calls for m in self.metrics.values()), 1)
            ),
            "problematic_tools": problematic,
            "slow_tools": slow,
            "inefficient_tools": inefficient,
            "timestamp": datetime.now().isoformat()
        }

    def record_usefulness(
        self,
        tool_name: str,
        accuracy_score: float,
        efficiency_score: float,
        combined_score: float,
    ):
        """Record HDPO-style usefulness score for a tool call."""
        key = f"{tool_name}:{self.profile}"
        if key not in self.metrics:
            self.metrics[key] = ToolMetrics(
                tool_name=tool_name,
                profile=self.profile,
            )

        metrics = self.metrics[key]

        # Rolling average (exponential moving average like latency)
        alpha = 0.15
        if metrics.total_calls <= 1:
            metrics.avg_usefulness = combined_score
            metrics.avg_accuracy_impact = accuracy_score
            metrics.avg_efficiency = efficiency_score
        else:
            metrics.avg_usefulness = alpha * combined_score + (1 - alpha) * metrics.avg_usefulness
            metrics.avg_accuracy_impact = alpha * accuracy_score + (1 - alpha) * metrics.avg_accuracy_impact
            metrics.avg_efficiency = alpha * efficiency_score + (1 - alpha) * metrics.avg_efficiency

        metrics.updated_at = datetime.now().isoformat()


# Global instance
_tracker: Optional[ToolMetricsTracker] = None


def get_tool_tracker() -> ToolMetricsTracker:
    """Get or create global tracker instance."""
    global _tracker
    if _tracker is None:
        _tracker = ToolMetricsTracker()
    return _tracker


def reset_tool_tracker():
    """Reset global instance (for testing)."""
    global _tracker
    _tracker = None


# Convenience function for easy integration
def track_tool_call(
    tool_name: str,
    success: bool,
    latency_ms: float,
    error: Optional[str] = None
):
    """Track a tool call (convenience function)."""
    tracker = get_tool_tracker()
    tracker.record_tool_call(tool_name, success, latency_ms, error)

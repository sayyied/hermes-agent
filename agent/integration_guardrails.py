"""
Integration Guardrails - Meta-Validation of System Wiring

Hardcoded checks that critical components are actually connected.
Prevents silent failures where modules exist but aren't wired in.

Run standalone: python -m agent.integration_guardrails
Or import: from agent.integration_guardrails import run_all_checks
"""

import ast
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

HERMES_ROOT = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
AGENT_DIR = Path(__file__).parent.parent  # hermes-agent/


@dataclass
class CheckResult:
    name: str
    passed: bool
    severity: str  # critical, high, medium
    message: str
    fix_hint: Optional[str] = None


@dataclass
class AuditReport:
    checks: List[CheckResult] = field(default_factory=list)
    
    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)
    
    @property
    def failures(self) -> List[CheckResult]:
        return [c for c in self.checks if not c.passed]
    
    @property
    def critical_failures(self) -> List[CheckResult]:
        return [c for c in self.checks if not c.passed and c.severity == "critical"]
    
    def summary(self) -> str:
        total = len(self.checks)
        passed = sum(1 for c in self.checks if c.passed)
        failed = total - passed
        critical = len(self.critical_failures)
        
        lines = [f"Integration Audit: {passed}/{total} passed"]
        if critical:
            lines.append(f"CRITICAL: {critical} critical failures")
        
        for check in self.failures:
            icon = "🔴" if check.severity == "critical" else "🟡"
            lines.append(f"{icon} {check.name}: {check.message}")
            if check.fix_hint:
                lines.append(f"   Fix: {check.fix_hint}")
        
        return "\n".join(lines)


def _file_contains(filepath: Path, search_strings: list[str]) -> bool:
    """Check if file contains all search strings."""
    try:
        content = filepath.read_text()
        return all(s in content for s in search_strings)
    except FileNotFoundError:
        return False


def _file_imports_module(filepath: Path, module_name: str) -> bool:
    """Check if file imports a specific module."""
    try:
        content = filepath.read_text()
        # Check for `from agent.X import Y` or `import agent.X`
        return (f"from agent.{module_name}" in content or 
                f"import agent.{module_name}" in content)
    except FileNotFoundError:
        return False


def _conversation_loop_files() -> list[Path]:
    """Return active conversation-loop locations across upstream refactors."""
    return [
        AGENT_DIR / "run_agent.py",
        AGENT_DIR / "agent" / "conversation_loop.py",
    ]


def _find_hook_location(hook_name: str, require_call: bool = False) -> Optional[Path]:
    needle = f"{hook_name}(" if require_call else hook_name
    for path in _conversation_loop_files():
        if _file_contains(path, [needle]):
            return path
    return None


def check_conversation_complete_hook() -> CheckResult:
    """Verify on_conversation_complete is wired into the active conversation loop."""
    hook_file = _find_hook_location("on_conversation_complete", require_call=True)
    if hook_file is None:
        return CheckResult(
            name="conversation-complete-hook",
            passed=False,
            severity="critical",
            message="on_conversation_complete NOT called in run_agent.py or agent/conversation_loop.py",
            fix_hint="Add on_conversation_complete() call in the active conversation response path"
        )

    return CheckResult(
        name="conversation-complete-hook",
        passed=True,
        severity="critical",
        message=f"on_conversation_complete wired into {hook_file.relative_to(AGENT_DIR)}"
    )


def check_response_generate_hook() -> CheckResult:
    """Verify on_response_generate is wired into the active conversation loop."""
    hook_file = _find_hook_location("on_response_generate")
    if hook_file is None:
        return CheckResult(
            name="response-generate-hook",
            passed=False,
            severity="critical",
            message="on_response_generate NOT imported in run_agent.py or agent/conversation_loop.py",
            fix_hint="Add import from agent.learning_hooks at the response delivery point"
        )

    return CheckResult(
        name="response-generate-hook",
        passed=True,
        severity="critical",
        message=f"on_response_generate wired into {hook_file.relative_to(AGENT_DIR)}"
    )


def check_learning_hooks_exports() -> CheckResult:
    """Verify learning_hooks.py exports both required hooks."""
    hooks_file = AGENT_DIR / "agent" / "learning_hooks.py"
    
    if not hooks_file.exists():
        return CheckResult(
            name="learning-hooks-exports",
            passed=False,
            severity="critical",
            message="learning_hooks.py does not exist",
            fix_hint="Create agent/learning_hooks.py with on_conversation_complete and on_response_generate"
        )
    
    content = hooks_file.read_text()
    missing = []
    for hook in ["on_conversation_complete", "on_response_generate"]:
        if f"def {hook}(" not in content and f"async def {hook}(" not in content:
            missing.append(hook)
    
    if missing:
        return CheckResult(
            name="learning-hooks-exports",
            passed=False,
            severity="critical",
            message=f"learning_hooks.py missing exports: {', '.join(missing)}",
            fix_hint="Add the missing function definitions to learning_hooks.py"
        )
    
    return CheckResult(
        name="learning-hooks-exports",
        passed=True,
        severity="critical",
        message="learning_hooks.py exports both hooks"
    )


def check_reflection_engine_exists() -> CheckResult:
    """Verify reflection_engine.py exists and has ReflectionEngine class."""
    engine_file = AGENT_DIR / "agent" / "reflection_engine.py"
    
    if not engine_file.exists():
        return CheckResult(
            name="reflection-engine",
            passed=False,
            severity="critical",
            message="reflection_engine.py does not exist",
            fix_hint="Create agent/reflection_engine.py with ReflectionEngine class"
        )
    
    content = engine_file.read_text()
    if "class ReflectionEngine" not in content:
        return CheckResult(
            name="reflection-engine",
            passed=False,
            severity="critical",
            message="reflection_engine.py missing ReflectionEngine class",
            fix_hint="Add ReflectionEngine class to reflection_engine.py"
        )
    
    if "reflect_on_task" not in content:
        return CheckResult(
            name="reflection-engine",
            passed=False,
            severity="high",
            message="ReflectionEngine missing reflect_on_task method",
            fix_hint="Add async reflect_on_task method to ReflectionEngine"
        )
    
    return CheckResult(
        name="reflection-engine",
        passed=True,
        severity="critical",
        message="reflection_engine.py intact with ReflectionEngine class"
    )


def check_council_orchestrator_exists() -> CheckResult:
    """Verify council_learning_orchestrator.py exists and is functional."""
    orch_file = AGENT_DIR / "agent" / "council_learning_orchestrator.py"
    
    if not orch_file.exists():
        return CheckResult(
            name="council-orchestrator",
            passed=False,
            severity="high",
            message="council_learning_orchestrator.py does not exist",
            fix_hint="Create agent/council_learning_orchestrator.py"
        )
    
    content = orch_file.read_text()
    required = ["CouncilLearningOrchestrator", "sync_council_learning", "_detect_cross_profile_patterns"]
    missing = [r for r in required if r not in content]
    
    if missing:
        return CheckResult(
            name="council-orchestrator",
            passed=False,
            severity="high",
            message=f"Council orchestrator missing: {', '.join(missing)}",
            fix_hint="Restore council_learning_orchestrator.py from backup"
        )
    
    return CheckResult(
        name="council-orchestrator",
        passed=True,
        severity="high",
        message="council_learning_orchestrator.py intact"
    )


def check_behavioral_guardrails_exists() -> CheckResult:
    """Verify behavioral_guardrails.py exists and is functional."""
    guard_file = AGENT_DIR / "agent" / "behavioral_guardrails.py"
    
    if not guard_file.exists():
        return CheckResult(
            name="behavioral-guardrails",
            passed=False,
            severity="critical",
            message="behavioral_guardrails.py does not exist",
            fix_hint="Create agent/behavioral_guardrails.py"
        )
    
    content = guard_file.read_text()
    required = ["BehavioralGuardrails", "check_response", "BUILT_IN_RULES"]
    missing = [r for r in required if r not in content]
    
    if missing:
        return CheckResult(
            name="behavioral-guardrails",
            passed=False,
            severity="critical",
            message=f"Behavioral guardrails missing: {', '.join(missing)}",
            fix_hint="Restore behavioral_guardrails.py — guardrails won't fire without it"
        )
    
    return CheckResult(
        name="behavioral-guardrails",
        passed=True,
        severity="critical",
        message="behavioral_guardrails.py intact with rules and check_response"
    )


def check_dead_code_detector_wired() -> CheckResult:
    """Verify dead_code_detector.py exists and is hooked into learning_hooks."""
    detector_file = AGENT_DIR / "agent" / "dead_code_detector.py"
    hooks_file = AGENT_DIR / "agent" / "learning_hooks.py"

    # 1. Check detector exists
    if not detector_file.exists():
        return CheckResult(
            name="dead-code-detector",
            passed=False,
            severity="critical",
            message="dead_code_detector.py does not exist",
            fix_hint="Create agent/dead_code_detector.py — dead code guardrail requires it"
        )

    detector_content = detector_file.read_text()
    required_detector = ["detect_new_definitions", "on_post_tool_call", "DeadCodeReport"]
    missing = [r for r in required_detector if r not in detector_content]
    if missing:
        return CheckResult(
            name="dead-code-detector",
            passed=False,
            severity="critical",
            message=f"dead_code_detector.py missing: {', '.join(missing)}",
            fix_hint="Restore dead_code_detector.py — integration verification guardrail requires it"
        )

    # 2. Check it's imported in learning_hooks
    if not hooks_file.exists():
        return CheckResult(
            name="dead-code-detector",
            passed=False,
            severity="critical",
            message="learning_hooks.py does not exist — cannot wire dead code detector",
            fix_hint="Create agent/learning_hooks.py and import dead_code_detector"
        )

    hooks_content = hooks_file.read_text()
    if "dead_code_detector" not in hooks_content:
        return CheckResult(
            name="dead-code-detector",
            passed=False,
            severity="critical",
            message="dead_code_detector NOT imported in learning_hooks.py — dead code will not be detected",
            fix_hint="Add: from agent.dead_code_detector import on_post_tool_call"
        )

    if "on_post_tool_call" not in hooks_content:
        return CheckResult(
            name="dead-code-detector",
            passed=False,
            severity="critical",
            message="on_post_tool_call NOT called in learning_hooks.py — dead code detector exists but never fires",
            fix_hint="Call on_post_tool_call() from the post_tool_call hook handler"
        )

    # 3. Check dead-code-claim rule exists in behavioral_guardrails
    guardrails_file = AGENT_DIR / "agent" / "behavioral_guardrails.py"
    if guardrails_file.exists():
        guard_content = guardrails_file.read_text()
        if "dead-code-claim" not in guard_content:
            return CheckResult(
                name="dead-code-detector",
                passed=False,
                severity="high",
                message="dead-code-claim rule missing from behavioral_guardrails.py",
                fix_hint="Add the dead-code-claim rule to BUILT_IN_RULES"
            )

    return CheckResult(
        name="dead-code-detector",
        passed=True,
        severity="critical",
        message="dead_code_detector.py exists, hooked into learning_hooks, guardrail rule present"
    )


def check_auto_evolve_config() -> CheckResult:
    """Verify learning.auto_evolve is true in config."""
    config_path = HERMES_ROOT / "config.yaml"
    
    if not config_path.exists():
        return CheckResult(
            name="auto-evolve-config",
            passed=False,
            severity="high",
            message="config.yaml not found",
            fix_hint="Create config.yaml with learning.auto_evolve: true"
        )
    
    content = config_path.read_text()
    
    # Simple check — look for auto_evolve: true
    if "auto_evolve: true" in content or "auto_evolve: True" in content:
        return CheckResult(
            name="auto-evolve-config",
            passed=True,
            severity="high",
            message="learning.auto_evolve is enabled"
        )
    
    return CheckResult(
        name="auto-evolve-config",
        passed=False,
        severity="high",
        message="learning.auto_evolve not set to true in config.yaml",
        fix_hint="Add 'learning:\n  auto_evolve: true' to ~/.hermes/config.yaml"
    )


def check_council_sync_cron() -> CheckResult:
    """Verify Council Learning Sync cron job exists in jobs.json."""
    import json
    
    # Cron jobs are stored in jobs.json (primary) — check main and profile cron dirs
    jobs_files = [
        HERMES_ROOT / "cron" / "jobs.json",
        AGENT_DIR / "cron" / "jobs.json",
    ]
    
    # Also check profile cron dirs
    profiles_dir = HERMES_ROOT / "profiles"
    if profiles_dir.exists():
        for p in profiles_dir.iterdir():
            candidate = p / "cron" / "jobs.json"
            if candidate.exists():
                jobs_files.append(candidate)
    
    council_job = None
    for jobs_file in jobs_files:
        if not jobs_file.exists():
            continue
        try:
            data = json.loads(jobs_file.read_text())
            jobs = data if isinstance(data, list) else data.get("jobs", [])
            for job in jobs:
                name = job.get("name", "").lower()
                if "council" in name and "learning" in name:
                    council_job = job
                    break
            if council_job:
                break
        except Exception:
            continue
    
    if not council_job:
        return CheckResult(
            name="council-sync-cron",
            passed=False,
            severity="high",
            message="Council Learning Sync cron job not found in any jobs.json",
            fix_hint="Create cron job: 0 2 * * * — runs council_learning_orchestrator"
        )
    
    if not council_job.get("enabled", True):
        return CheckResult(
            name="council-sync-cron",
            passed=False,
            severity="high",
            message="Council Learning Sync cron job exists but is disabled",
            fix_hint="Enable the Council Learning Sync cron job"
        )
    
    schedule = council_job.get("schedule", "unknown")
    last_status = council_job.get("last_status", "never run")
    return CheckResult(
        name="council-sync-cron",
        passed=True,
        severity="high",
        message=f"Council Learning Sync cron active (schedule: {schedule}, last: {last_status})"
    )


def check_tool_metrics_tracker() -> CheckResult:
    """Verify tool_metrics_tracker.py exists."""
    tracker_file = AGENT_DIR / "agent" / "tool_metrics_tracker.py"
    
    if not tracker_file.exists():
        return CheckResult(
            name="tool-metrics-tracker",
            passed=False,
            severity="medium",
            message="tool_metrics_tracker.py does not exist",
            fix_hint="Create agent/tool_metrics_tracker.py for tool performance tracking"
        )
    
    return CheckResult(
        name="tool-metrics-tracker",
        passed=True,
        severity="medium",
        message="tool_metrics_tracker.py exists"
    )


def check_gepa_bridge() -> CheckResult:
    """Verify gepa_bridge.py exists and has required functions."""
    bridge_file = AGENT_DIR / "agent" / "gepa_bridge.py"
    
    if not bridge_file.exists():
        return CheckResult(
            name="gepa-bridge",
            passed=False,
            severity="high",
            message="agent/gepa_bridge.py does not exist",
            fix_hint="Create agent/gepa_bridge.py with ALS→GEPA bridge functions"
        )
    
    content = bridge_file.read_text()
    required = ["queue_skill_for_evolution", "run_evolution_batch", "sync_new_skills_to_gepa"]
    missing = [r for r in required if r not in content]
    
    if missing:
        return CheckResult(
            name="gepa-bridge",
            passed=False,
            severity="high",
            message=f"GEPA bridge missing functions: {', '.join(missing)}",
            fix_hint="Add missing functions to agent/gepa_bridge.py"
        )
    
    return CheckResult(
        name="gepa-bridge",
        passed=True,
        severity="high",
        message="GEPA bridge module intact with queue, batch, and sync functions"
    )


def check_gepa_installed() -> CheckResult:
    """Verify DSPy + GEPA packages are installed."""
    try:
        import dspy
        import gepa
        return CheckResult(
            name="gepa-installed",
            passed=True,
            severity="high",
            message=f"DSPy {dspy.__version__} + GEPA installed"
        )
    except ImportError as e:
        return CheckResult(
            name="gepa-installed",
            passed=False,
            severity="high",
            message=f"GEPA not installed: {e}",
            fix_hint="pip install -e ~/.hermes/hermes-agent-self-evolution[dev]"
        )


def check_gepa_evolution_cron() -> CheckResult:
    """Verify GEPA evolution cron job exists."""
    import json
    
    jobs_files = [
        HERMES_ROOT / "cron" / "jobs.json",
        AGENT_DIR / "cron" / "jobs.json",
    ]
    
    for jobs_file in jobs_files:
        if not jobs_file.exists():
            continue
        try:
            data = json.loads(jobs_file.read_text())
            jobs = data if isinstance(data, list) else data.get("jobs", [])
            for job in jobs:
                name = job.get("name", "").lower()
                if "gepa" in name and "evolution" in name:
                    schedule = job.get("schedule", {})
                    if isinstance(schedule, dict):
                        sched_display = schedule.get("display", "unknown")
                    else:
                        sched_display = str(schedule)
                    return CheckResult(
                        name="gepa-evolution-cron",
                        passed=True,
                        severity="high",
                        message=f"GEPA evolution cron active (schedule: {sched_display})"
                    )
        except Exception:
            continue
    
    return CheckResult(
        name="gepa-evolution-cron",
        passed=False,
        severity="high",
        message="GEPA evolution cron job not found",
        fix_hint="Create cron job: 0 4 * * * — runs gepa_bridge.run_evolution_batch()"
    )


def check_pattern_detector() -> CheckResult:
    """Verify pattern_detector.py exists in tools/."""
    detector_file = AGENT_DIR / "tools" / "pattern_detector.py"
    
    if not detector_file.exists():
        return CheckResult(
            name="pattern-detector",
            passed=False,
            severity="medium",
            message="tools/pattern_detector.py does not exist",
            fix_hint="Create tools/pattern_detector.py for session pattern detection"
        )
    
    return CheckResult(
        name="pattern-detector",
        passed=True,
        severity="medium",
        message="tools/pattern_detector.py exists"
    )


def run_all_checks() -> AuditReport:
    """Run all integration checks and return audit report."""
    report = AuditReport()
    
    # Critical checks — learning pipeline
    report.checks.append(check_conversation_complete_hook())
    report.checks.append(check_response_generate_hook())
    report.checks.append(check_learning_hooks_exports())
    report.checks.append(check_reflection_engine_exists())
    report.checks.append(check_behavioral_guardrails_exists())
    report.checks.append(check_dead_code_detector_wired())

    # High checks — council learning
    report.checks.append(check_council_orchestrator_exists())
    report.checks.append(check_auto_evolve_config())
    report.checks.append(check_council_sync_cron())
    
    # High checks — GEPA evolution pipeline
    report.checks.append(check_gepa_installed())
    report.checks.append(check_gepa_bridge())
    report.checks.append(check_gepa_evolution_cron())

    # Medium checks — supporting systems
    report.checks.append(check_tool_metrics_tracker())
    report.checks.append(check_pattern_detector())
    
    return report


def main():
    """CLI entry point — run audit and print results."""
    report = run_all_checks()
    
    print("=" * 60)
    print("  INTEGRATION GUARDRAIL AUDIT")
    print("=" * 60)
    print()
    
    for check in report.checks:
        icon = "✅" if check.passed else ("🔴" if check.severity == "critical" else "🟡")
        print(f"  {icon} [{check.severity.upper():8s}] {check.name}")
        print(f"     {check.message}")
        if not check.passed and check.fix_hint:
            print(f"     Fix: {check.fix_hint}")
        print()
    
    print("-" * 60)
    total = len(report.checks)
    passed = sum(1 for c in report.checks if c.passed)
    print(f"  Result: {passed}/{total} checks passed")
    
    if report.critical_failures:
        print(f"  🔴 {len(report.critical_failures)} CRITICAL FAILURES — system learning is broken")
        sys.exit(2)
    elif report.failures:
        print(f"  🟡 {len(report.failures)} non-critical warnings")
        sys.exit(1)
    else:
        print("  ✅ All integration wiring verified — system is solid")
        sys.exit(0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()

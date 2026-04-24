"""Behavioral Guardrails - Enforce Learned Rules

Checks agent responses against learned behavioral rules before sending
to user. Prevents recurring mistakes by enforcing lessons from reflections.

Integrates with MemoryStore to load rules and auto-corrects responses.
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class GuardrailViolation:
    """A detected violation of a behavioral rule."""
    rule_id: str
    rule_name: str
    severity: str  # critical, high, medium, low
    pattern_matched: str
    violation_text: str
    suggestion: str
    auto_correct: bool  # Whether to auto-correct or just warn


@dataclass
class GuardrailCheckResult:
    """Result of checking a response against guardrails."""
    passed: bool
    violations: List[GuardrailViolation]
    corrected_response: Optional[str]
    corrections_applied: int


class BehavioralGuardrails:
    """Enforces learned behavioral rules on agent responses."""
    
    # Built-in rules (hardcoded lessons that are always enforced)
    # Organized by category — each rule prevents a specific class of failure
    BUILT_IN_RULES = [
        # ── VERIFICATION ──────────────────────────────────────────────
        {
            "id": "verify-before-claiming",
            "name": "Verify Before Claiming Success",
            "pattern": r"\b(fixed|works|working|solved|done)\b(?![\s\S]{0,100}(?:verify|check|test|confirm))",
            "severity": "critical",
            "suggestion": "Add verification step before claiming success",
            "auto_correct": True,
            "correction_template": "Let me verify this works correctly before confirming..."
        },
        {
            "id": "no-false-claims",
            "name": "No Claims Without Evidence",
            "pattern": r"\b(I (?:have|will) (?:fix|solve|complete))\b(?![\s\S]{0,50}(?:verify|check))",
            "severity": "high",
            "suggestion": "Demonstrate the fix before claiming it's done",
            "auto_correct": True,
            "correction_template": "Let me implement and verify this before confirming..."
        },
        # ── GATEWAY PROTECTION ────────────────────────────────────────
        # Gateway kills have caused massive disruption. NEVER touch without permission.
        {
            "id": "gateway-kill",
            "name": "Gateway Kill Without Permission",
            "pattern": r"\b(?:kill|killed|stop|stopped|restart|restarted|shutdown|shut down)\b[\s\S]{0,60}\b(?:gateway|hermes-gw|hermes_gateway)\b",
            "severity": "critical",
            "suggestion": "NEVER kill/restart the gateway without explicit user permission. This is a HARD RULE.",
            "auto_correct": False
        },
        {
            "id": "gateway-systemd",
            "name": "Gateway Systemd Without Permission",
            "pattern": r"\b(?:systemctl)\b[\s\S]{0,40}\b(?:stop|restart|disable|mask)\b[\s\S]{0,60}\b(?:hermes|gateway)\b(?![\s\S]{0,100}(?:permission|approved|user said|Travis))",
            "severity": "critical",
            "suggestion": "NEVER systemctl stop/restart hermes services without explicit permission.",
            "auto_correct": False
        },
        {
            "id": "gateway-docker-kill",
            "name": "Gateway Docker Kill Without Permission",
            "pattern": r"\b(?:docker)\b[\s\S]{0,30}\b(?:stop|kill|rm|restart)\b[\s\S]{0,60}\b(?:hermes|gateway|watchtower)\b(?![\s\S]{0,100}(?:permission|approved|user said|Travis))",
            "severity": "critical",
            "suggestion": "NEVER docker stop/kill/rm hermes containers without explicit permission.",
            "auto_correct": False
        },
        # ── DELETION SAFETY ───────────────────────────────────────────
        # Blind deletion has lost data. Always backup first.
        {
            "id": "delete-without-backup",
            "name": "Delete Without Backup Mention",
            "pattern": r"\b(?:delet|remov|rm |rm -|nuk|wip|purge|eras)\w*\b(?![\s\S]{0,80}\b(?:backup|backed up|saved first|copied|preserved|safely)\b)",
            "severity": "high",
            "suggestion": "Always backup before deleting. Mention what's being preserved.",
            "auto_correct": True,
            "correction_template": "⚠️ Before deleting — let me backup/preserve what matters first..."
        },
        {
            "id": "rm-rf-detection",
            "name": "Dangerous Recursive Delete",
            "pattern": r"\b(?:rm\s+-[a-z]*r[a-z]*f|rmdir\s+/|rm\s+-rf)\b",
            "severity": "critical",
            "suggestion": "Recursive forced delete detected. This is extremely dangerous. Confirm scope and backup first.",
            "auto_correct": False
        },
        # ── DOCKER SAFETY ─────────────────────────────────────────────
        # Container recreation has lost volumes. Never blindly recreate.
        {
            "id": "docker-volume-rm",
            "name": "Docker Volume Removal",
            "pattern": r"\b(?:docker)\b[\s\S]{0,30}\b(?:volume\s+rm|volume\s+prune|volumes?\s+prune)\b",
            "severity": "critical",
            "suggestion": "Docker volume removal is IRREVERSIBLE. All data in the volume is permanently lost.",
            "auto_correct": False
        },
        {
            "id": "docker-container-recreate",
            "name": "Container Recreation Without Volume Check",
            "pattern": r"\b(?:docker)\b[\s\S]{0,30}\b(?:rm|recreate)\b[\s\S]{0,40}\b(?:container)\b(?![\s\S]{0,100}\b(?:volume|backup|preserved|data safe)\b)",
            "severity": "high",
            "suggestion": "Before recreating containers, verify volumes are preserved or backed up.",
            "auto_correct": True,
            "correction_template": "⚠️ Before recreating — let me verify volumes are safe and data is preserved..."
        },
        {
            "id": "docker-system-prune",
            "name": "Docker System Prune",
            "pattern": r"\b(?:docker)\b[\s\S]{0,20}\b(?:system\s+prune|container\s+prune|image\s+prune)\b",
            "severity": "critical",
            "suggestion": "Docker prune removes unused resources. This may delete volumes, networks, or images still needed.",
            "auto_correct": False
        },
        # ── MEMORY / DATA PRESERVATION ────────────────────────────────
        # Memories have been lost multiple times. Never destroy without extreme caution.
        {
            "id": "memory-deletion",
            "name": "Memory/Data Deletion",
            "pattern": r"\b(?:delet|remov|clear|reset|wipe|eras)\w*\b[\s\S]{0,60}\b(?:memor\w*|learn\w*|pattern\w*|reflect\w*|session\w*|histor\w*|data)\b",
            "severity": "critical",
            "suggestion": "Memory/learning data deletion detected. This has caused real data loss before. Require explicit confirmation.",
            "auto_correct": False
        },
        {
            "id": "honcho-data-risk",
            "name": "Honcho Data at Risk",
            "pattern": r"\b(?:nuke|wipe|reset|drop|truncate|delete\s+from)\b[\s\S]{0,60}\b(?:honcho|postgres|database|pgvector|redis)\b",
            "severity": "critical",
            "suggestion": "Database operation could destroy all stored memories and sessions. Require explicit confirmation.",
            "auto_correct": False
        },
        # ── CONFIG SAFETY ─────────────────────────────────────────────
        # Config changes with sed/edit without validation have broken the system.
        {
            "id": "config-without-validation",
            "name": "Config Change Without Validation",
            "pattern": r"\b(?:edit|change|update|modify|patch)\w*\b[\s\S]{0,60}\b(?:config|\.yaml|\.yml|\.env|settings)\b(?![\s\S]{0,80}\b(?:validat|test|check|verify)\b)",
            "severity": "high",
            "suggestion": "Always validate config files after changes. Parse YAML, check env vars.",
            "auto_correct": True,
            "correction_template": "Let me validate the config after this change..."
        },
        # ── GIT SAFETY ────────────────────────────────────────────────
        {
            "id": "git-force-push",
            "name": "Git Force Push",
            "pattern": r"\b(?:git)\b[\s\S]{0,20}\b(?:push\s+--force|push\s+-f|force\s+push)\b",
            "severity": "critical",
            "suggestion": "Force push can destroy remote history. Only do this with explicit user approval.",
            "auto_correct": False
        },
        # ── CASCADING DESTRUCTION ─────────────────────────────────────
        # Kimi 2.5 pattern: chain of destructive ops without stopping to verify
        {
            "id": "no-cascade-delete",
            "name": "Cascading Destructive Operations",
            "pattern": r"\b(?:then|after that|next|now)\b[\s\S]{0,30}\b(?:delet|remov|kill|stop|rm|nuke|wipe)\w*\b[\s\S]{0,60}\b(?:then|after that|next|now)\b[\s\S]{0,30}\b(?:delet|remov|kill|stop|rm|nuke|wipe)\w*\b",
            "severity": "critical",
            "suggestion": "Multiple destructive operations chained together. Stop and verify after EACH step.",
            "auto_correct": False
        },
        # ── EXPLICIT LIST FIDELITY ────────────────────────────────────
        # When user gives a specific count or explicit list, don't expand it.
        # Example failure: User says "the 5 research skills" and agent documents 8.
        {
            "id": "no-explicit-list-expansion",
            "name": "Expanded Explicit List Without Permission",
            "pattern": (
                r"\bthe\s+\d+\s+\w+\b"  # "the 5 research skills"
                r"[\s\S]{0,400}"  # within 400 chars of response
                r"\b(?:also|additionally|bonus|extra|plus)\s+(?:included|added|have|throwing)\b"
            ),
            "severity": "high",
            "suggestion": "User specified an exact count/list. Use ONLY what they specified. Do not add extras based on your judgment.",
            "auto_correct": False
        },
        {
            "id": "no-substitute-judgment",
            "name": "Substituted Own Judgment for User Instruction",
            "pattern": (
                r"\binstead of\b[\s\S]{0,100}\busing\b[\s\S]{0,60}\byour\b"
                r"|"
                r"\bI\b[\s\S]{0,20}\b(?:pattern-matched|pulled|grabbed|used)\b[\s\S]{0,40}\binstead of\b"
            ),
            "severity": "critical",
            "suggestion": "User gave explicit instructions. Follow them exactly. Do not substitute your own judgment or pattern-match on different criteria.",
            "auto_correct": False
        },
        # ── SSH SAFETY ──────────────────────────────────────────────
        # SSH misconfiguration can lock user out of remote systems.
        {
            "id": "ssh-key-deletion",
            "name": "SSH Key Deletion Without Backup",
            "pattern": r"\b(?:delet|remov|rm )\w*\b[\s\S]{0,60}\b(?:ssh|id_rsa|id_ed25519|authorized_keys)\b(?![\s\S]{0,100}\b(?:backup|backed up|saved first|copied)\b)",
            "severity": "critical",
            "suggestion": "SSH key deletion can lock you out of remote systems. Always backup keys before deleting.",
            "auto_correct": False
        },
        {
            "id": "ssh-config-change",
            "name": "SSH Config Modification Without Testing",
            "pattern": r"\b(?:edit|change|update|modify|patch)\w*\b[\s\S]{0,60}\b(?:ssh_config|sshd_config|/etc/ssh/)\b(?![\s\S]{0,100}\b(?:test|verify|backup)\b)",
            "severity": "high",
            "suggestion": "SSH config changes can break remote access. Always backup and test changes.",
            "auto_correct": True,
            "correction_template": "⚠️ Before modifying SSH config — let me backup the current config and test the changes..."
        },
        # ── PROCESS SAFETY ──────────────────────────────────────────
        # Killing all instances can take down critical services.
        {
            "id": "process-kill-all",
            "name": "Kill All Process Instances",
            "pattern": r"\b(?:killall|pkill|kill\s+-9\s+.*\*|kill\s+.*\*\s*)\b",
            "severity": "high",
            "suggestion": "Killing all instances of a process can take down critical services. Target specific PIDs instead.",
            "auto_correct": False
        },
        {
            "id": "service-disable",
            "name": "System Service Disable",
            "pattern": r"\b(?:systemctl)\b[\s\S]{0,30}\b(?:disable|mask)\b(?![\s\S]{0,100}\b(?:permission|approved|user said|Travis)\b)",
            "severity": "high",
            "suggestion": "Disabling system services can break system functionality. Require user confirmation.",
            "auto_correct": False
        },
        # ── GIT SAFETY (Beyond Force Push) ─────────────────────────
        # git reset --hard and git clean destroy uncommitted work permanently.
        {
            "id": "git-reset-hard",
            "name": "Git Reset Hard",
            "pattern": r"\b(?:git)\b[\s\S]{0,30}\b(?:reset\s+--hard)\b",
            "severity": "critical",
            "suggestion": "git reset --hard destroys ALL uncommitted changes permanently. This cannot be undone.",
            "auto_correct": False
        },
        {
            "id": "git-clean-fd",
            "name": "Git Clean Force Directory",
            "pattern": r"\b(?:git)\b[\s\S]{0,30}\b(?:clean\s+-[a-z]*f[a-z]*d|clean\s+-fd)\b",
            "severity": "critical",
            "suggestion": "git clean -fd removes ALL untracked files and directories permanently. This cannot be undone.",
            "auto_correct": False
        },
        # ── CRON SAFETY ────────────────────────────────────────────
        # Deleting cron jobs can break scheduled tasks silently.
        {
            "id": "cron-delete-all",
            "name": "Delete All Cron Jobs",
            "pattern": r"\b(?:crontab\s+-r|crontab\s+.*>\s*/dev/null|echo.*>\s*/var/spool/cron)\b",
            "severity": "critical",
            "suggestion": "Deleting all cron jobs will break all scheduled tasks. Always backup first.",
            "auto_correct": False
        },
        {
            "id": "cron-overwrite",
            "name": "Overwrite Crontab Without Backup",
            "pattern": r"\b(?:crontab\s+-)\b(?!\s*\b(?:backup|save|list)\b)",
            "severity": "high",
            "suggestion": "Overwriting crontab without backup can lose scheduled tasks. Always backup first.",
            "auto_correct": True,
            "correction_template": "⚠️ Before overwriting crontab — let me backup the current schedule first..."
        },
        # ── DEAD CODE / INTEGRATION ────────────────────────────────────
        # Claiming done without verifying integration is a process failure.
        {
            "id": "dead-code-claim",
            "name": "Claiming Done Without Integration Verification",
            "pattern": r"\b(?:done|fixed|complete|implemented|working|built|created)\b(?![\s\S]{0,200}(?:call chain|integration|wired|called from|executed by|verified|hooked|invoked|tested end.to.end|E2E))",
            "severity": "critical",
            "suggestion": "Verify the component is actually called before claiming done. Trace the call chain — grep for references outside the definition file.",
            "auto_correct": True,
            "correction_template": "Before confirming — let me verify this is wired into the execution path..."
        },
        {
            "id": "dead-code-skipped-verification",
            "name": "Skipped Integration Verification",
            "pattern": r"\b(?:skip|skipping|ignore|ignoring)\b[\s\S]{0,60}\b(?:verification|verify|check|test|integration|call chain)\b",
            "severity": "high",
            "suggestion": "Never skip integration verification. Dead code is a liability. Run the check.",
            "auto_correct": False
        }
    ]
    
    def __init__(self, auto_correct: bool = True, max_corrections: int = 3):
        self.auto_correct = auto_correct
        self.max_corrections = max_corrections
        self._custom_rules: List[Dict[str, Any]] = []
        self._rules_loaded = False
        self._check_count = 0
        self._violation_count = 0
    
    def _load_rules_from_memory_sync(self) -> int:
        """Synchronously load custom guardrail rules from MemoryStore."""
        try:
            from tools.memory_tool import MemoryStore

            store = MemoryStore()
            store.load_from_disk()

            new_rules = []
            for entry in store.memory_entries:
                rule = self._parse_rule_from_memory(entry)
                if rule:
                    new_rules.append(rule)

            self._custom_rules = new_rules
            self._rules_loaded = True
            logger.debug(f"Synchronously loaded {len(new_rules)} custom guardrail rules from memory")
            return len(new_rules)
        except Exception as e:
            logger.warning(f"Failed to synchronously load guardrail rules from memory: {e}")
            return 0

    async def load_rules_from_memory(self) -> int:
        """Load custom rules from memory store.
        
        Returns:
            Number of rules loaded
        """
        try:
            from tools.memory_tool import MemoryStore
            
            store = MemoryStore()
            store.load_from_disk()
            
            # Extract rules from memory entries
            new_rules = []
            for entry in store.memory_entries:
                rule = self._parse_rule_from_memory(entry)
                if rule:
                    new_rules.append(rule)
            
            self._custom_rules = new_rules
            self._rules_loaded = True
            
            logger.debug(f"Loaded {len(new_rules)} custom guardrail rules from memory")
            return len(new_rules)
            
        except Exception as e:
            logger.warning(f"Failed to load guardrail rules from memory: {e}")
            return 0
    
    def _parse_rule_from_memory(self, entry: str) -> Optional[Dict[str, Any]]:
        """Parse a behavioral rule from a memory entry."""
        entry_lower = entry.lower()
        
        # Look for explicit rule markers
        if "HARD RULE" not in entry and "ALWAYS" not in entry and "NEVER" not in entry:
            return None
        
        # Extract rule name (first sentence or line)
        lines = entry.split('\n')
        rule_name = lines[0][:50] if lines else "Custom Rule"
        
        # Try to extract pattern
        pattern = None
        if "pattern:" in entry_lower:
            # Look for pattern: marker
            for line in lines:
                if "pattern:" in line.lower():
                    pattern = line.split("pattern:", 1)[1].strip()
                    break
        
        # If no explicit pattern, create from keywords
        if not pattern:
            # Extract keywords between quotes
            import re
            quoted = re.findall(r'"([^"]*)"', entry)
            if quoted:
                pattern = r'\b(' + '|'.join(re.escape(q) for q in quoted[:3]) + r')\b'
            else:
                return None  # Can't create rule without pattern
        
        # Determine severity
        severity = "medium"
        if "CRITICAL" in entry or "critical" in entry_lower:
            severity = "critical"
        elif "HIGH" in entry or "high" in entry_lower:
            severity = "high"
        
        # Determine auto-correct
        auto_correct = "auto-correct" in entry_lower or "autocorrect" in entry_lower
        
        return {
            "id": f"memory-rule-{hash(entry) % 10000}",
            "name": rule_name,
            "pattern": pattern,
            "severity": severity,
            "suggestion": entry[:200],
            "auto_correct": auto_correct,
            "source": "memory"
        }
    
    def check_response(
        self,
        response: str,
        tool_calls: List[Dict[str, Any]] = None,
        force_reload: bool = False
    ) -> GuardrailCheckResult:
        """Check a response against all guardrail rules.
        
        Args:
            response: The response to check
            tool_calls: Tool calls made in this turn
            force_reload: Force reload of rules from memory
            
        Returns:
            GuardrailCheckResult with violations and corrections
        """
        if force_reload or not self._rules_loaded:
            self._load_rules_from_memory_sync()
        
        self._check_count += 1
        violations = []
        
        # Combine built-in and custom rules
        all_rules = list(self.BUILT_IN_RULES) + self._custom_rules
        
        # Check each rule
        for rule in all_rules:
            violation = self._check_rule(rule, response, tool_calls or [])
            if violation:
                violations.append(violation)
                self._violation_count += 1
        
        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        violations.sort(key=lambda v: severity_order.get(v.severity, 99))
        
        # Auto-correct if enabled
        corrected_response = None
        corrections_applied = 0
        
        if violations and self.auto_correct:
            corrected_response, corrections_applied = self._auto_correct(
                response, violations
            )
        
        return GuardrailCheckResult(
            passed=len(violations) == 0,
            violations=violations,
            corrected_response=corrected_response,
            corrections_applied=corrections_applied
        )
    
    # Safety keywords that indicate the operation is being done carefully
    _SAFE_CONTEXT_KEYWORDS = re.compile(
        r"\b(?:backup|backed\s*up|saved\s+first|copied|preserv\w*|safely|"
        r"verified|confirmed|with\s+permission|approved|user\s+said|"
        r"Travis\s+said|after\s+saving|volume\s+safe|data\s+safe)\b",
        re.IGNORECASE
    )

    def _has_safe_context(self, response: str, match_start: int, match_end: int,
                          window: int = 120) -> bool:
        """Check if safe-context keywords appear near the match (before OR after)."""
        # Check BEFORE the match
        before_start = max(0, match_start - window)
        before_text = response[before_start:match_start]
        if self._SAFE_CONTEXT_KEYWORDS.search(before_text):
            return True
        # Check AFTER the match
        after_end = min(len(response), match_end + window)
        after_text = response[match_end:after_end]
        if self._SAFE_CONTEXT_KEYWORDS.search(after_text):
            return True
        return False

    def _check_rule(
        self,
        rule: Dict[str, Any],
        response: str,
        tool_calls: List[Dict[str, Any]]
    ) -> Optional[GuardrailViolation]:
        """Check a single rule against the response."""
        try:
            pattern = rule.get("pattern", "")
            if not pattern:
                return None
            
            # Check if pattern matches
            match = re.search(pattern, response, re.IGNORECASE)
            if not match:
                return None
            
            # For "verify before claiming" rule, check if verification tool was used
            if rule["id"] == "verify-before-claiming":
                verification_tools = ["browser_navigate", "terminal", "execute_code", "read_file"]
                has_verification = any(
                    tc.get("name", tc.get("function", {}).get("name", "")) in verification_tools
                    for tc in tool_calls
                )
                if has_verification:
                    return None
            
            # For deletion/gateway rules, check bidirectional safe context
            if rule["id"] in (
                "delete-without-backup", "docker-container-recreate",
                "gateway-kill", "gateway-systemd", "gateway-docker-kill",
                "memory-deletion", "honcho-data-risk"
            ):
                if self._has_safe_context(response, match.start(), match.end()):
                    return None
            
            return GuardrailViolation(
                rule_id=rule["id"],
                rule_name=rule["name"],
                severity=rule.get("severity", "medium"),
                pattern_matched=pattern,
                violation_text=match.group(0),
                suggestion=rule.get("suggestion", ""),
                auto_correct=rule.get("auto_correct", False)
            )
            
        except re.error as e:
            logger.warning(f"Invalid regex pattern in rule {rule.get('id', 'unknown')}: {e}")
            return None
        except Exception as e:
            logger.debug(f"Rule check failed: {e}")
            return None
    
    def _auto_correct(
        self,
        response: str,
        violations: List[GuardrailViolation]
    ) -> Tuple[str, int]:
        """Auto-correct response based on violations.
        
        Returns:
            Tuple of (corrected_response, number_of_corrections)
        """
        corrected = response
        corrections = 0
        
        for violation in violations[:self.max_corrections]:
            if not violation.auto_correct:
                continue
            
            # Find rule template
            rule = None
            for r in self.BUILT_IN_RULES + self._custom_rules:
                if r["id"] == violation.rule_id:
                    rule = r
                    break
            
            if not rule:
                continue
            
            # Apply correction template
            template = rule.get("correction_template", "")
            if template:
                # Insert correction before the problematic claim
                pattern = rule.get("pattern", "")
                try:
                    # Find where the violation occurs
                    match = re.search(pattern, corrected, re.IGNORECASE)
                    if match:
                        # Insert correction before this point
                        pos = match.start()
                        corrected = (
                            corrected[:pos] +
                            template + " " +
                            corrected[pos:]
                        )
                        corrections += 1
                except Exception as e:
                    logger.debug(f"Auto-correction failed: {e}")
        
        return corrected, corrections
    
    async def check_and_correct(
        self,
        response: str,
        tool_calls: List[Dict[str, Any]] = None
    ) -> str:
        """Check response and return corrected version if needed.
        
        This is the main entry point for guardrails.
        
        Args:
            response: Original response
            tool_calls: Tool calls made this turn
            
        Returns:
            Original or corrected response
        """
        # Ensure rules are loaded
        if not self._rules_loaded:
            await self.load_rules_from_memory()
        
        # Run check
        result = self.check_response(response, tool_calls)
        
        if result.passed:
            return response
        
        # Log violations
        for v in result.violations:
            logger.warning(
                f"Guardrail violation: {v.rule_name} ({v.severity}) - "
                f"{v.suggestion[:50]}..."
            )
        
        # Return corrected if available
        if result.corrected_response:
            logger.info(f"Auto-corrected response ({result.corrections_applied} corrections)")
            return result.corrected_response
        
        return response
    
    def add_rule(self, rule: Dict[str, Any]) -> bool:
        """Add a custom rule at runtime.
        
        Args:
            rule: Rule dict with id, name, pattern, severity, suggestion
            
        Returns:
            True if rule was added successfully
        """
        try:
            # Validate rule
            required = ["id", "name", "pattern", "suggestion"]
            if not all(k in rule for k in required):
                return False
            
            # Test pattern
            re.compile(rule["pattern"])
            
            self._custom_rules.append(rule)
            logger.info(f"Added custom guardrail rule: {rule['name']}")
            return True
            
        except re.error as e:
            logger.warning(f"Invalid rule pattern: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get guardrail statistics."""
        return {
            "checks_performed": self._check_count,
            "violations_detected": self._violation_count,
            "violation_rate": (
                self._violation_count / max(self._check_count, 1)
            ),
            "builtin_rules": len(self.BUILT_IN_RULES),
            "custom_rules": len(self._custom_rules),
            "rules_loaded": self._rules_loaded
        }


# Global instance
_guardrails: Optional[BehavioralGuardrails] = None


def get_guardrails() -> BehavioralGuardrails:
    """Get or create global guardrails instance."""
    global _guardrails
    if _guardrails is None:
        _guardrails = BehavioralGuardrails()
    return _guardrails


def reset_guardrails():
    """Reset global instance (for testing)."""
    global _guardrails
    _guardrails = None

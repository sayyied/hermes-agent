"""
Pattern Detector for Autonomous Learning System (ALS)

Scans reflections to detect recurring patterns and trigger:
- Skill creation (for skill candidates)
- Guardrail suggestions
- Memory entries

This bridges the gap between reflections (Phase 1) and skill creation (Phase 3).
"""

import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

HERMES_HOME = get_hermes_home()
REFLECTIONS_DIR = HERMES_HOME / "learning" / "reflections"
PATTERNS_FILE = HERMES_HOME / "learning" / "detected_patterns.json"


@dataclass
class DetectedPattern:
    """A detected pattern from reflections."""
    pattern_id: str
    theme: str
    frequency: int
    confidence: float
    last_seen: str
    examples: List[Dict[str, Any]]
    suggested_action: str  # "create_skill", "add_guardrail", "add_memory"
    severity: str  # "low", "medium", "high", "critical"
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PatternReport:
    """Report from pattern detection scan."""
    scan_time: str
    period_hours: int
    patterns: List[DetectedPattern]
    reflections_scanned: int
    skill_candidates_found: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "scan_time": self.scan_time,
            "period_hours": self.period_hours,
            "patterns": [p.to_dict() for p in self.patterns],
            "reflections_scanned": self.reflections_scanned,
            "skill_candidates_found": self.skill_candidates_found
        }


class PatternDetector:
    """Detects patterns from reflections for skill creation."""
    
    def __init__(self):
        self.min_occurrences = 3  # Minimum times a pattern must appear
        self.min_confidence = 0.6  # Minimum confidence to trigger action
        self.keyword_min_length = 4  # Minimum keyword length for grouping
    
    def scan_for_patterns(
        self,
        force: bool = False,
        hours: int = 168  # Default: last 7 days
    ) -> Optional[PatternReport]:
        """Scan reflections for patterns.
        
        Args:
            force: Force scan even if recently scanned
            hours: How far back to look for reflections
            
        Returns:
            PatternReport or None if no patterns found
        """
        try:
            # Check if we should scan (unless forced)
            if not force and self._recently_scanned():
                logger.debug("Pattern scan skipped - recently scanned")
                return None
            
            logger.info(f"Starting pattern detection scan (last {hours} hours)")
            
            # Load reflections
            reflections = self._load_recent_reflections(hours)
            if not reflections:
                logger.info("No reflections found for pattern detection")
                return None
            
            logger.info(f"Scanning {len(reflections)} reflections")
            
            # Extract skill candidates
            skill_candidates = [
                r for r in reflections 
                if r.get("skill_candidate", False)
            ]
            
            # Group by theme/keywords
            patterns = self._detect_patterns_from_reflections(reflections)
            
            # Create report
            report = PatternReport(
                scan_time=datetime.now().isoformat(),
                period_hours=hours,
                patterns=patterns,
                reflections_scanned=len(reflections),
                skill_candidates_found=len(skill_candidates)
            )
            
            # Save report
            self._save_report(report)
            
            logger.info(
                f"Pattern detection complete: {len(patterns)} patterns found, "
                f"{len(skill_candidates)} skill candidates"
            )
            
            return report
            
        except Exception as e:
            logger.error(f"Pattern detection failed: {e}")
            return None
    
    def _load_recent_reflections(self, hours: int) -> List[Dict[str, Any]]:
        """Load reflections from the last N hours."""
        reflections = []
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        if not REFLECTIONS_DIR.exists():
            return reflections
        
        for refl_file in REFLECTIONS_DIR.glob("*.json"):
            try:
                # Check file modification time
                mtime = datetime.fromtimestamp(refl_file.stat().st_mtime)
                if mtime < cutoff_time:
                    continue
                
                # Load reflection
                with open(refl_file, 'r') as f:
                    data = json.load(f)
                
                reflections.append(data)
                
            except Exception as e:
                logger.debug(f"Error loading {refl_file.name}: {e}")
                continue
        
        return reflections
    
    def _detect_patterns_from_reflections(
        self,
        reflections: List[Dict[str, Any]]
    ) -> List[DetectedPattern]:
        """Detect patterns from reflections using keyword clustering."""
        patterns = []
        
        # Group skill candidates by keywords
        skill_candidates = [
            r for r in reflections
            if r.get("skill_candidate", False)
        ]
        
        if not skill_candidates:
            return patterns
        
        # Extract keywords from task summaries AND what_worked (for skill creation)
        keyword_groups = self._group_by_keywords(skill_candidates)
        
        # Also group by what_worked for successful approaches
        success_groups = self._group_by_success_patterns(skill_candidates)
        
        # Convert keyword groups to patterns
        for keyword, group_reflections in keyword_groups.items():
            if len(group_reflections) < self.min_occurrences:
                continue
            
            # Find most recent reflection in group
            last_seen = None
            for r in group_reflections:
                try:
                    ts = r.get("timestamp")
                    if ts:
                        refl_time = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                        if last_seen is None or refl_time > last_seen:
                            last_seen = refl_time
                except:
                    pass
            
            # Calculate confidence based on frequency and consistency with temporal decay
            confidence = self._calculate_confidence(group_reflections, last_seen)
            
            if confidence < self.min_confidence:
                continue
            
            # Determine severity
            severity = self._determine_severity(group_reflections)
            
            # Create pattern
            pattern = DetectedPattern(
                pattern_id=f"pat_{keyword[:20]}_{datetime.now().strftime('%Y%m%d')}",
                theme=f"Recurring pattern: {keyword}",
                frequency=len(group_reflections),
                confidence=confidence,
                last_seen=datetime.now().isoformat(),
                examples=[
                    {
                        "task_summary": r.get("task_summary", "")[:100],
                        "what_went_wrong": r.get("what_went_wrong", [])[:2],
                        "what_worked": r.get("what_worked", [])[:2]
                    }
                    for r in group_reflections[:3]  # First 3 examples
                ],
                suggested_action="create_skill",
                severity=severity
            )
            
            patterns.append(pattern)
        
        # Convert success groups to skill creation patterns
        for success_key, group_reflections in success_groups.items():
            if len(group_reflections) < self.min_occurrences:
                continue
            
            # Find most recent reflection in group
            last_seen = None
            for r in group_reflections:
                try:
                    ts = r.get("timestamp")
                    if ts:
                        refl_time = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                        if last_seen is None or refl_time > last_seen:
                            last_seen = refl_time
                except:
                    pass
            
            confidence = self._calculate_confidence(group_reflections, last_seen)
            
            if confidence < self.min_confidence:
                continue
            
            pattern = DetectedPattern(
                pattern_id=f"skill_{success_key[:20]}_{datetime.now().strftime('%Y%m%d')}",
                theme=f"Successful approach: {success_key}",
                frequency=len(group_reflections),
                confidence=confidence,
                last_seen=datetime.now().isoformat(),
                examples=[
                    {
                        "task_summary": r.get("task_summary", "")[:100],
                        "what_worked": r.get("what_worked", [])[:3]
                    }
                    for r in group_reflections[:3]
                ],
                suggested_action="create_skill",
                severity="medium"
            )
            
            patterns.append(pattern)
        
        # Also detect guardrail patterns (from what_went_wrong)
        guardrail_patterns = self._detect_guardrail_patterns(reflections)
        patterns.extend(guardrail_patterns)
        
        return patterns
    
    def _group_by_keywords(
        self,
        reflections: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group reflections by significant keywords."""
        keyword_groups = {}
        
        for reflection in reflections:
            summary = reflection.get("task_summary", "").lower()
            
            # Extract significant words
            words = re.findall(r'\b[a-z]{4,}\b', summary)
            
            # Filter out common words
            stop_words = {
                "this", "that", "with", "from", "have", "been", "were",
                "their", "which", "would", "there", "their", "what",
                "when", "will", "more", "some", "about", "into", "only",
                "other", "new", "first", "could", "after", "back", "also"
            }
            
            significant_words = [
                w for w in words
                if w not in stop_words and len(w) >= self.keyword_min_length
            ]
            
            # Group by first significant word (or use multiple words)
            if significant_words:
                # Use first 2 significant words as key
                key = "_".join(significant_words[:2])
                
                if key not in keyword_groups:
                    keyword_groups[key] = []
                keyword_groups[key].append(reflection)
        
        return keyword_groups
    
    def _group_by_success_patterns(
        self,
        reflections: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group reflections by successful approaches (what_worked)."""
        success_groups = {}
        
        for reflection in reflections:
            # Extract from what_worked
            what_worked = reflection.get("what_worked", [])
            
            for success_item in what_worked:
                if not success_item or len(success_item) < 10:
                    continue
                
                # Normalize success text
                success_lower = success_item.lower()
                
                # Extract key phrases (4+ letter words)
                words = re.findall(r'\b[a-z]{4,}\b', success_lower)
                
                # Filter stop words
                stop_words = {
                    "this", "that", "with", "from", "have", "been", "were",
                    "their", "which", "would", "there", "their", "what",
                    "when", "will", "more", "some", "about", "into", "only",
                    "other", "new", "first", "could", "after", "back", "also",
                    "using", "used", "using", "created", "fixed", "working"
                }
                
                significant_words = [
                    w for w in words
                    if w not in stop_words and len(w) >= 4
                ]
                
                if significant_words:
                    # Use first 2 significant words as key
                    key = "_".join(significant_words[:2])
                    
                    if key not in success_groups:
                        success_groups[key] = []
                    success_groups[key].append(reflection)
        
        return success_groups
    
    def _calculate_confidence(
        self,
        reflections: List[Dict[str, Any]],
        last_seen: Optional[datetime] = None
    ) -> float:
        """Calculate confidence score for a pattern with temporal decay."""
        if not reflections:
            return 0.0
        
        # Base confidence from frequency
        frequency = len(reflections)
        frequency_score = min(1.0, frequency / 10.0)  # Max at 10 occurrences
        
        # Consistency score (how similar are the what_went_wrong lists)
        all_issues = []
        for r in reflections:
            all_issues.extend(r.get("what_went_wrong", []))
        
        if all_issues:
            # Check if issues are similar (simple word overlap)
            unique_issues = set(all_issues)
            consistency_score = 1.0 - (len(unique_issues) / len(all_issues))
        else:
            consistency_score = 0.5  # Neutral if no issues
        
        # Priority score
        priorities = [r.get("memory_priority", "medium") for r in reflections]
        priority_scores = {"high": 1.0, "medium": 0.7, "low": 0.4}
        priority_score = sum(
            priority_scores.get(p, 0.5) for p in priorities
        ) / len(priorities)
        
        # Combined base confidence
        base_confidence = (
            frequency_score * 0.4 +
            consistency_score * 0.3 +
            priority_score * 0.3
        )
        
        # Apply temporal decay
        # confidence = base_confidence * (0.95 ** days_since_last_seen)
        if last_seen:
            days_since = (datetime.now() - last_seen).days
            decay_factor = 0.95 ** days_since
            confidence = base_confidence * decay_factor
        else:
            confidence = base_confidence
        
        return min(1.0, confidence)
    
    def _determine_severity(
        self,
        reflections: List[Dict[str, Any]]
    ) -> str:
        """Determine severity based on reflection content."""
        # Check for critical keywords
        critical_keywords = [
            "gateway", "kill", "delete", "destroy", "lost", "corrupt",
            "crash", "failure", "error", "broken"
        ]
        
        for reflection in reflections:
            summary = reflection.get("task_summary", "").lower()
            issues = " ".join(reflection.get("what_went_wrong", [])).lower()
            
            combined = summary + " " + issues
            
            for keyword in critical_keywords:
                if keyword in combined:
                    return "critical"
        
        # Check if high priority
        high_priority_count = sum(
            1 for r in reflections
            if r.get("memory_priority") == "high"
        )
        
        if high_priority_count > len(reflections) * 0.5:
            return "high"
        
        return "medium"
    
    def _detect_guardrail_patterns(
        self,
        reflections: List[Dict[str, Any]]
    ) -> List[DetectedPattern]:
        """Detect patterns in what_went_wrong that suggest guardrails."""
        patterns = []
        
        # Collect all issues
        issue_groups = {}
        
        for reflection in reflections:
            for issue in reflection.get("what_went_wrong", []):
                # Normalize issue text
                issue_lower = issue.lower()
                
                # Extract key phrases
                key_phrases = re.findall(r'\b[a-z]{4,}\b', issue_lower)
                
                if key_phrases:
                    # Use first significant phrase as key
                    key = key_phrases[0]
                    
                    if key not in issue_groups:
                        issue_groups[key] = []
                    issue_groups[key].append({
                        "issue": issue,
                        "reflection": reflection
                    })
        
        # Find recurring issues
        for key, issues in issue_groups.items():
            if len(issues) >= self.min_occurrences:
                # Create guardrail pattern
                pattern = DetectedPattern(
                    pattern_id=f"guardrail_{key}_{datetime.now().strftime('%Y%m%d')}",
                    theme=f"Recurring issue: {key}",
                    frequency=len(issues),
                    confidence=min(0.9, 0.5 + (len(issues) * 0.1)),
                    last_seen=datetime.now().isoformat(),
                    examples=[
                        {
                            "issue": i["issue"][:100],
                            "task_summary": i["reflection"].get("task_summary", "")[:80]
                        }
                        for i in issues[:3]
                    ],
                    suggested_action="add_guardrail",
                    severity="high"
                )
                
                patterns.append(pattern)
        
        return patterns
    
    def _recently_scanned(self, hours: int = 6) -> bool:
        """Check if we've scanned recently."""
        if not PATTERNS_FILE.exists():
            return False
        
        try:
            with open(PATTERNS_FILE, 'r') as f:
                data = json.load(f)
            
            scan_time = datetime.fromisoformat(data.get("scan_time", ""))
            cutoff = datetime.now() - timedelta(hours=hours)
            
            return scan_time > cutoff
            
        except Exception:
            return False
    
    def _save_report(self, report: PatternReport) -> bool:
        """Save pattern report to file."""
        try:
            PATTERNS_FILE.parent.mkdir(parents=True, exist_ok=True)
            
            with open(PATTERNS_FILE, 'w') as f:
                json.dump(report.to_dict(), f, indent=2)
            
            logger.debug(f"Pattern report saved to {PATTERNS_FILE}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save pattern report: {e}")
            return False


# Global instance
_detector: Optional[PatternDetector] = None


def get_pattern_detector() -> PatternDetector:
    """Get or create global pattern detector instance."""
    global _detector
    if _detector is None:
        _detector = PatternDetector()
    return _detector


def reset_pattern_detector():
    """Reset global instance (for testing)."""
    global _detector
    _detector = None

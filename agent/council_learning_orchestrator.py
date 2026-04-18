"""
Council Learning Orchestrator - Sayeeda's Learning Coordinator

Coordinates learning across The Seven profiles:
- Receives high-priority learnings from all profiles
- Cross-validates patterns (2+ profiles hit same pattern)
- Creates council-wide guardrails
- Distributes validated learnings to all profiles
"""

import json
import logging
import os
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

PROFILES = ["sayeeda", "ada", "makeda", "amara", "lakshmi", "shifa", "adila"]
HONCHO_URL = os.environ.get("HONCHO_API_URL", "http://localhost:8001")


@dataclass
class CouncilPattern:
    """A pattern validated across multiple profiles."""
    pattern_id: str
    theme: str
    frequency: int
    confidence: float
    source_profiles: List[str]
    source_reflections: List[str]
    suggested_action: str  # "create_skill", "add_guardrail", "add_memory"
    validated: bool
    validation_count: int
    severity: str
    created_at: str
    last_seen: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CouncilGuardrail:
    """A guardrail distributed across all profiles."""
    rule_id: str
    name: str
    pattern: str
    severity: str
    suggestion: str
    auto_correct: bool
    source_pattern_id: str
    distributed_to: List[str]
    created_at: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class CouncilLearningOrchestrator:
    """Sayeeda's learning coordinator for The Seven."""
    
    def __init__(self):
        self.min_validation_count = 2  # Need 2+ profiles to validate
        self.min_confidence = 0.6
        self.council_patterns: List[CouncilPattern] = []
        self.distributed_guardrails: Set[str] = set()
    
    async def sync_council_learning(self) -> Dict[str, Any]:
        """Main sync function - called by cron job."""
        logger.info("Starting council learning sync")
        
        results = {
            "reflections_processed": 0,
            "patterns_detected": 0,
            "patterns_validated": 0,
            "guardrails_created": 0,
            "profiles_synced": 0,
            "errors": []
        }
        
        try:
            # 1. Collect recent reflections from all profiles
            all_reflections = await self._collect_all_reflections()
            results["reflections_processed"] = sum(
                len(reflections) for reflections in all_reflections.values()
            )
            
            # 2. Detect cross-profile patterns
            patterns = self._detect_cross_profile_patterns(all_reflections)
            results["patterns_detected"] = len(patterns)
            
            # 3. Validate patterns (need 2+ profiles)
            validated_patterns = self._validate_patterns(patterns)
            results["patterns_validated"] = len(validated_patterns)
            
            # 4. Create council guardrails from validated patterns
            guardrails = self._create_council_guardrails(validated_patterns)
            results["guardrails_created"] = len(guardrails)
            
            # 5. Distribute to all profiles
            synced = await self._distribute_to_profiles(guardrails)
            results["profiles_synced"] = synced
            
            # 6. Store patterns in Honcho
            await self._store_council_patterns(validated_patterns)
            
            logger.info(
                f"Council sync complete: {results['patterns_validated']} patterns validated, "
                f"{results['guardrails_created']} guardrails created"
            )
            
        except Exception as e:
            logger.error(f"Council sync failed: {e}")
            results["errors"].append(str(e))
        
        return results
    
    async def _collect_all_reflections(self) -> Dict[str, List[Dict[str, Any]]]:
        """Collect recent reflections from all profiles."""
        all_reflections = {}
        
        for profile in PROFILES:
            reflections = await self._get_profile_reflections(profile)
            all_reflections[profile] = reflections
            logger.debug(f"Collected {len(reflections)} reflections from {profile}")
        
        return all_reflections
    
    async def _get_profile_reflections(
        self,
        profile: str,
        hours: int = 168  # 7 days — wider window to capture batch reflections
    ) -> List[Dict[str, Any]]:
        """Get recent reflections for a profile from Honcho (with pagination)."""
        try:
            workspace_id = "learning"
            session_id = f"reflections_{profile}"

            # Ensure session exists
            requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )

            # Paginate through all messages from Honcho
            all_messages = []
            page = 1
            while True:
                r = requests.post(
                    f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages/list",
                    json={"limit": 50, "page": page},
                    timeout=15,
                )

                if r.status_code not in (200, 201):
                    logger.warning(f"Failed to get reflections for {profile}: {r.status_code}")
                    break

                data = r.json()
                messages = data.get("items", data.get("messages", []))
                all_messages.extend(messages)

                # Check if more pages exist
                total_pages = data.get("pages", 1)
                if page >= total_pages:
                    break
                page += 1

            reflections = []
            for msg in all_messages:
                try:
                    content = json.loads(msg.get("content", "{}"))
                    if "task_summary" in content:
                        reflections.append(content)
                except:
                    pass

            # Filter by time — keep reflections within window
            cutoff = datetime.now() - timedelta(hours=hours)
            recent_reflections = []

            for refl in reflections:
                try:
                    ts = refl.get("timestamp")
                    if ts:
                        refl_time = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                        if refl_time >= cutoff:
                            recent_reflections.append(refl)
                except:
                    recent_reflections.append(refl)  # Include if can't parse time

            return recent_reflections

        except Exception as e:
            logger.debug(f"Error getting reflections for {profile}: {e}")
            return []
    
    def _detect_cross_profile_patterns(
        self,
        all_reflections: Dict[str, List[Dict[str, Any]]]
    ) -> List[CouncilPattern]:
        """Detect patterns that appear across multiple profiles."""
        patterns = []
        
        # Group skill candidates by keywords across profiles
        keyword_to_profiles: Dict[str, Dict[str, List[Dict]]] = {}
        
        for profile, reflections in all_reflections.items():
            for refl in reflections:
                if not refl.get("skill_candidate", False):
                    continue
                
                # Extract keywords from task summary
                summary = refl.get("task_summary", "").lower()
                words = self._extract_keywords(summary)
                
                for word in words[:2]:  # Top 2 keywords
                    if word not in keyword_to_profiles:
                        keyword_to_profiles[word] = {}
                    
                    if profile not in keyword_to_profiles[word]:
                        keyword_to_profiles[word][profile] = []
                    
                    keyword_to_profiles[word][profile].append(refl)
        
        # Create patterns for keywords seen in multiple profiles
        for keyword, profile_reflections in keyword_to_profiles.items():
            if len(profile_reflections) < self.min_validation_count:
                continue
            
            # Collect all reflections for this keyword
            all_keyword_reflections = []
            for profile, refls in profile_reflections.items():
                all_keyword_reflections.extend(refls)
            
            # Calculate confidence
            confidence = self._calculate_pattern_confidence(
                all_keyword_reflections,
                len(profile_reflections)
            )
            
            if confidence < self.min_confidence:
                continue
            
            # Determine severity
            severity = self._determine_severity(all_keyword_reflections)
            
            pattern = CouncilPattern(
                pattern_id=f"council_{keyword}_{datetime.now().strftime('%Y%m%d')}",
                theme=f"Cross-profile pattern: {keyword}",
                frequency=len(all_keyword_reflections),
                confidence=confidence,
                source_profiles=list(profile_reflections.keys()),
                source_reflections=[
                    r.get("task_summary", "")[:80]
                    for r in all_keyword_reflections[:5]
                ],
                suggested_action="create_skill",
                validated=len(profile_reflections) >= self.min_validation_count,
                validation_count=len(profile_reflections),
                severity=severity,
                created_at=datetime.now().isoformat(),
                last_seen=datetime.now().isoformat()
            )
            
            patterns.append(pattern)
        
        # Also detect guardrail patterns (from what_went_wrong)
        guardrail_patterns = self._detect_cross_profile_guardrails(all_reflections)
        patterns.extend(guardrail_patterns)
        
        return patterns
    
    def _detect_cross_profile_guardrails(
        self,
        all_reflections: Dict[str, List[Dict[str, Any]]]
    ) -> List[CouncilPattern]:
        """Detect guardrail patterns across profiles."""
        patterns = []
        
        # Group issues by keyword across profiles
        issue_to_profiles: Dict[str, Dict[str, List[str]]] = {}
        
        for profile, reflections in all_reflections.items():
            for refl in reflections:
                for issue in refl.get("what_went_wrong", []):
                    keywords = self._extract_keywords(issue.lower())
                    
                    for keyword in keywords[:1]:  # Top keyword
                        if keyword not in issue_to_profiles:
                            issue_to_profiles[keyword] = {}
                        
                        if profile not in issue_to_profiles[keyword]:
                            issue_to_profiles[keyword][profile] = []
                        
                        issue_to_profiles[keyword][profile].append(issue)
        
        # Create guardrail patterns for issues seen in multiple profiles
        for keyword, profile_issues in issue_to_profiles.items():
            if len(profile_issues) < self.min_validation_count:
                continue
            
            all_issues = []
            for profile, issues in profile_issues.items():
                all_issues.extend(issues)
            
            confidence = self._calculate_pattern_confidence(
                [{"what_went_wrong": [issue]} for issue in all_issues],
                len(profile_issues)
            )
            
            if confidence < self.min_confidence:
                continue
            
            pattern = CouncilPattern(
                pattern_id=f"council_guardrail_{keyword}_{datetime.now().strftime('%Y%m%d')}",
                theme=f"Recurring issue: {keyword}",
                frequency=len(all_issues),
                confidence=confidence,
                source_profiles=list(profile_issues.keys()),
                source_reflections=all_issues[:5],
                suggested_action="add_guardrail",
                validated=len(profile_issues) >= self.min_validation_count,
                validation_count=len(profile_issues),
                severity="high",
                created_at=datetime.now().isoformat(),
                last_seen=datetime.now().isoformat()
            )
            
            patterns.append(pattern)
        
        return patterns
    
    def _validate_patterns(
        self,
        patterns: List[CouncilPattern]
    ) -> List[CouncilPattern]:
        """Validate patterns that meet criteria."""
        validated = []
        
        for pattern in patterns:
            if (pattern.validated and 
                pattern.validation_count >= self.min_validation_count and
                pattern.confidence >= self.min_confidence):
                validated.append(pattern)
                logger.info(
                    f"Validated pattern: {pattern.theme} "
                    f"({pattern.validation_count} profiles)"
                )
        
        return validated
    
    def _create_council_guardrails(
        self,
        validated_patterns: List[CouncilPattern]
    ) -> List[CouncilGuardrail]:
        """Create guardrails from validated patterns."""
        guardrails = []
        
        for pattern in validated_patterns:
            if pattern.suggested_action != "add_guardrail":
                continue
            
            # Skip if already distributed
            if pattern.pattern_id in self.distributed_guardrails:
                continue
            
            # Create guardrail
            guardrail = CouncilGuardrail(
                rule_id=f"council_{pattern.pattern_id}",
                name=pattern.theme,
                pattern=self._pattern_to_regex(pattern),
                severity=pattern.severity,
                suggestion=f"Council-validated pattern: {pattern.theme}",
                auto_correct=False,
                source_pattern_id=pattern.pattern_id,
                distributed_to=[],
                created_at=datetime.now().isoformat()
            )
            
            guardrails.append(guardrail)
            self.distributed_guardrails.add(pattern.pattern_id)
        
        return guardrails
    
    async def _distribute_to_profiles(
        self,
        guardrails: List[CouncilGuardrail]
    ) -> int:
        """Distribute guardrails to all profiles."""
        if not guardrails:
            return 0
        
        synced_count = 0
        
        for profile in PROFILES:
            try:
                # Store in profile's learning sync log
                await self._store_sync_log(profile, guardrails)
                synced_count += 1
                logger.debug(f"Synced {len(guardrails)} guardrails to {profile}")
            except Exception as e:
                logger.warning(f"Failed to sync to {profile}: {e}")
        
        return synced_count
    
    async def _store_sync_log(
        self,
        profile: str,
        guardrails: List[CouncilGuardrail]
    ):
        """Store sync log for a profile."""
        try:
            workspace_id = "learning"
            session_id = f"sync_log_{profile}"
            peer_id = "hermes_council"
            
            # Ensure session exists
            requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )
            
            # Store sync log
            sync_data = {
                "profile": profile,
                "guardrails": [g.to_dict() for g in guardrails],
                "synced_at": datetime.now().isoformat()
            }
            
            r = requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
                json={"messages": [{
                    "role": "user",
                    "peer_id": peer_id,
                    "content": json.dumps(sync_data),
                    "metadata": {
                        "type": "learning_sync",
                        "profile": profile,
                        "guardrail_count": len(guardrails)
                    }
                }]},
                timeout=10,
            )
            
            if r.status_code != 201:
                logger.warning(f"Failed to store sync log for {profile}: {r.status_code}")
                
        except Exception as e:
            logger.debug(f"Error storing sync log for {profile}: {e}")
    
    async def _store_council_patterns(
        self,
        patterns: List[CouncilPattern]
    ):
        """Store council patterns in Honcho."""
        try:
            workspace_id = "learning"
            session_id = "council_patterns"
            peer_id = "hermes_council"
            
            # Ensure session exists
            requests.post(
                f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )
            
            # Store each pattern
            for pattern in patterns:
                r = requests.post(
                    f"{HONCHO_URL}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
                    json={"messages": [{
                        "role": "user",
                        "peer_id": peer_id,
                        "content": json.dumps(pattern.to_dict()),
                        "metadata": {
                            "type": "council_pattern",
                            "theme": pattern.theme,
                            "profiles": pattern.source_profiles,
                            "validated": pattern.validated,
                            "confidence": pattern.confidence
                        }
                    }]},
                    timeout=10,
                )
                
                if r.status_code == 201:
                    logger.debug(f"Stored council pattern: {pattern.theme}")
                    
        except Exception as e:
            logger.debug(f"Error storing council patterns: {e}")
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract significant keywords from text."""
        import re
        
        # Extract words 4+ chars
        words = re.findall(r'\b[a-z]{4,}\b', text.lower())
        
        # Filter stop words
        stop_words = {
            "this", "that", "with", "from", "have", "been", "were",
            "their", "which", "would", "there", "what", "when",
            "will", "more", "some", "about", "into", "only",
            "other", "first", "could", "after", "back", "also",
            "using", "used", "created", "fixed", "working", "attempted"
        }
        
        return [w for w in words if w not in stop_words]
    
    def _calculate_pattern_confidence(
        self,
        reflections: List[Dict[str, Any]],
        profile_count: int
    ) -> float:
        """Calculate confidence for a cross-profile pattern."""
        if not reflections:
            return 0.0
        
        # Frequency score
        frequency_score = min(1.0, len(reflections) / 10.0)
        
        # Cross-profile score (more profiles = higher confidence)
        profile_score = min(1.0, profile_count / 4.0)  # Max at 4 profiles
        
        # Combined confidence
        confidence = (
            frequency_score * 0.4 +
            profile_score * 0.6
        )
        
        return min(1.0, confidence)
    
    def _determine_severity(
        self,
        reflections: List[Dict[str, Any]]
    ) -> str:
        """Determine severity based on content."""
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
        
        return "high"
    
    def _pattern_to_regex(self, pattern: CouncilPattern) -> str:
        """Convert pattern theme to regex for guardrails."""
        keywords = self._extract_keywords(pattern.theme.lower())
        
        if keywords:
            return r'\b(?:' + '|'.join(keywords[:3]) + r')\b'
        else:
            return r'\b' + pattern.theme.lower().replace(' ', r'\s+') + r'\b'
    
    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        return {
            "council_patterns": len(self.council_patterns),
            "distributed_guardrails": len(self.distributed_guardrails),
            "profiles": PROFILES,
            "min_validation_count": self.min_validation_count
        }


# Global instance
_orchestrator: Optional[CouncilLearningOrchestrator] = None


def get_council_orchestrator() -> CouncilLearningOrchestrator:
    """Get or create global orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = CouncilLearningOrchestrator()
    return _orchestrator


def reset_council_orchestrator():
    """Reset global instance (for testing)."""
    global _orchestrator
    _orchestrator = None

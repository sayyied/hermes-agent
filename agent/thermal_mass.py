"""
Thermal-Mass-Vault — Weighted Decay Learning Signal Store.

Implements slow-decay weighted attention for learning signals.
Recent signals "hold heat" (high weight), old signals cool down
(exponential decay) but don't vanish instantly. Signals must
accumulate sufficient thermal mass before triggering action.

Inspired by Graeme's @gkisokay thermal-mass-vault concept:
"Not everything should react instantly. Some things should sit,
hold heat, and release it slowly."

Usage:
    from agent.thermal_mass import get_thermal_vault

    vault = get_thermal_vault()

    # Deposit a learning signal
    vault.deposit(signal_type="lesson", source="reflection",
                  content="web_search returned irrelevant results for crypto queries",
                  base_weight=1.0)

    # Check what's hot (above threshold)
    hot = vault.get_hot_signals()

    # Get a structured thermal snapshot for learning consumers
    snapshot = vault.thermal_snapshot()

    # Consolidate retained learning signals
    vault.consolidate()
"""

import json
import logging
import math
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────
DEFAULT_HALF_LIFE_HOURS = 48.0       # Signal weight halves every 48 hours
DEFAULT_ACCUMULATION_THRESHOLD = 2.5 # Min thermal mass to trigger action
DEFAULT_MIN_WEIGHT = 0.05            # Signals below this are pruned
DEFAULT_MAX_SIGNALS = 500            # Max signals before forced pruning
CONSOLIDATION_INTERVAL_HOURS = 1.0   # Min time between consolidations


@dataclass
class ThermalSignal:
    """A single learning signal with thermal properties."""
    id: str
    signal_type: str              # "lesson", "skill_candidate", "error", "success"
    source: str                   # "reflection", "tool_call", "cron", "user"
    content: str                  # What was learned
    base_weight: float            # Original weight (0-1)
    timestamp: str                # ISO timestamp when signal was created
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Thermal properties (computed)
    @property
    def age_hours(self) -> float:
        """Age of signal in hours."""
        try:
            created = datetime.fromisoformat(self.timestamp)
            return (datetime.now() - created).total_seconds() / 3600.0
        except (ValueError, TypeError):
            return 0.0

    def current_weight(self, half_life_hours: float = DEFAULT_HALF_LIFE_HOURS) -> float:
        """Compute current weight using exponential decay.

        W(t) = base_weight * e^(-ln(2) * age / half_life)

        At age = half_life: weight = base_weight * 0.5
        At age = 2*half_life: weight = base_weight * 0.25
        """
        decay_rate = math.log(2) / half_life_hours
        return self.base_weight * math.exp(-decay_rate * self.age_hours)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["age_hours"] = round(self.age_hours, 2)
        d["current_weight"] = round(self.current_weight(), 4)
        return d


class ThermalVault:
    """The Thermal-Mass-Vault: weighted decay learning signal store."""

    def __init__(
        self,
        half_life_hours: float = DEFAULT_HALF_LIFE_HOURS,
        accumulation_threshold: float = DEFAULT_ACCUMULATION_THRESHOLD,
        min_weight: float = DEFAULT_MIN_WEIGHT,
        max_signals: int = DEFAULT_MAX_SIGNALS,
    ):
        self.half_life_hours = half_life_hours
        self.accumulation_threshold = accumulation_threshold
        self.min_weight = min_weight
        self.max_signals = max_signals

        # Storage
        self._signals: Dict[str, ThermalSignal] = {}
        self._clusters: Dict[str, List[str]] = {}  # topic -> signal IDs
        self._last_consolidation: Optional[datetime] = None

        # Load existing signals
        self._load()

    @property
    def _store_path(self) -> Path:
        hermes_home = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
        path = hermes_home / "learning" / "thermal_vault.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def deposit(
        self,
        signal_type: str,
        source: str,
        content: str,
        base_weight: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None,
        signal_id: Optional[str] = None,
    ) -> str:
        """Deposit a new learning signal into the vault.

        Args:
            signal_type: Category (lesson, skill_candidate, error, success)
            source: Origin (reflection, tool_call, cron, user)
            content: The learning content
            base_weight: Initial weight (0-1)
            metadata: Additional context
            signal_id: Optional custom ID

        Returns:
            Signal ID
        """
        if signal_id is None:
            signal_id = f"tmv_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self._signals)}"

        signal = ThermalSignal(
            id=signal_id,
            signal_type=signal_type,
            source=source,
            content=content[:500],  # Cap content length
            base_weight=base_weight,
            timestamp=datetime.now().isoformat(),
            metadata=metadata or {},
        )

        self._signals[signal_id] = signal

        # Auto-cluster by content similarity (simple keyword matching)
        self._cluster_signal(signal)

        # Save
        self._save()

        logger.info(
            f"Deposited signal: {signal_id} "
            f"(type={signal_type}, weight={base_weight:.2f})"
        )

        return signal_id

    def get_hot_signals(
        self,
        min_weight: Optional[float] = None,
        signal_type: Optional[str] = None,
        limit: int = 20,
    ) -> List[ThermalSignal]:
        """Get signals currently above the thermal threshold.

        Args:
            min_weight: Override minimum weight filter
            signal_type: Filter by signal type
            limit: Max results

        Returns:
            List of hot signals, sorted by current weight (descending)
        """
        threshold = min_weight or self.min_weight
        hot = []

        for signal in self._signals.values():
            weight = signal.current_weight(self.half_life_hours)
            if weight < threshold:
                continue
            if signal_type and signal.signal_type != signal_type:
                continue
            hot.append(signal)

        # Sort by current weight descending
        hot.sort(key=lambda s: s.current_weight(self.half_life_hours), reverse=True)
        return hot[:limit]

    def get_cluster_mass(self, topic: str) -> float:
        """Get the total thermal mass for a topic cluster.

        Signals on the same topic accumulate mass together.
        This is the "thermal mass" concept — individual signals
        may be weak, but clustered signals create sufficient
        heat to trigger action.
        """
        signal_ids = self._clusters.get(topic, [])
        if not signal_ids:
            return 0.0

        total_mass = 0.0
        for sid in signal_ids:
            signal = self._signals.get(sid)
            if signal:
                total_mass += signal.current_weight(self.half_life_hours)

        return total_mass

    def get_triggered_clusters(self) -> List[Tuple[str, float, List[ThermalSignal]]]:
        """Get topic clusters that have accumulated enough thermal mass.

        Returns:
            List of (topic, total_mass, signals) tuples where
            total_mass >= accumulation_threshold
        """
        triggered = []

        for topic, signal_ids in self._clusters.items():
            mass = self.get_cluster_mass(topic)
            if mass >= self.accumulation_threshold:
                signals = [
                    self._signals[sid]
                    for sid in signal_ids
                    if sid in self._signals
                ]
                signals.sort(
                    key=lambda s: s.current_weight(self.half_life_hours),
                    reverse=True,
                )
                triggered.append((topic, mass, signals))

        triggered.sort(key=lambda x: x[1], reverse=True)
        return triggered

    def thermal_snapshot(self) -> Dict[str, Any]:
        """Generate a thermal snapshot for learning consumers.

        Returns a structured view of the vault's current state.
        """
        now = datetime.now()

        # Categorize signals by temperature
        hot = []      # weight > 0.5
        warm = []     # 0.2 < weight <= 0.5
        cooling = []  # 0.05 < weight <= 0.2
        cold = []     # weight <= 0.05

        for signal in self._signals.values():
            w = signal.current_weight(self.half_life_hours)
            entry = {
                "id": signal.id,
                "type": signal.signal_type,
                "content": signal.content[:100],
                "weight": round(w, 4),
                "age_hours": round(signal.age_hours, 1),
            }
            if w > 0.5:
                hot.append(entry)
            elif w > 0.2:
                warm.append(entry)
            elif w > self.min_weight:
                cooling.append(entry)
            else:
                cold.append(entry)

        # Sort each tier by weight
        for tier in [hot, warm, cooling, cold]:
            tier.sort(key=lambda x: x["weight"], reverse=True)

        # Cluster summary
        cluster_summary = {}
        for topic, signal_ids in self._clusters.items():
            mass = self.get_cluster_mass(topic)
            if mass > 0.1:  # Only include non-trivial clusters
                cluster_summary[topic] = {
                    "mass": round(mass, 3),
                    "signal_count": len(signal_ids),
                    "triggered": mass >= self.accumulation_threshold,
                }

        return {
            "timestamp": now.isoformat(),
            "total_signals": len(self._signals),
            "half_life_hours": self.half_life_hours,
            "accumulation_threshold": self.accumulation_threshold,
            "temperature_distribution": {
                "hot": len(hot),
                "warm": len(warm),
                "cooling": len(cooling),
                "cold": len(cold),
            },
            "signals": {
                "hot": hot[:10],
                "warm": warm[:10],
            },
            "clusters": dict(
                sorted(cluster_summary.items(), key=lambda x: x[1]["mass"], reverse=True)[:10]
            ),
            "triggered_clusters": [
                {"topic": t, "mass": round(m, 3)}
                for t, m, _ in self.get_triggered_clusters()
            ],
        }

    def consolidate(self) -> Dict[str, Any]:
        """Consolidate stored signals: decay, cluster, prune.

        Performs:
        1. Prune cold signals (weight < min_weight)
        2. Re-cluster remaining signals
        3. Report thermal snapshot

        Returns:
            Consolidation report
        """
        now = datetime.now()

        # Rate limit consolidation
        if self._last_consolidation:
            hours_since = (now - self._last_consolidation).total_seconds() / 3600
            if hours_since < CONSOLIDATION_INTERVAL_HOURS:
                return {"status": "skipped", "reason": "too_soon"}

        before_count = len(self._signals)

        # Prune cold signals
        pruned = []
        for sid, signal in list(self._signals.items()):
            if signal.current_weight(self.half_life_hours) < self.min_weight:
                pruned.append(sid)
                del self._signals[sid]

        # Clean clusters
        for topic in list(self._clusters.keys()):
            self._clusters[topic] = [
                sid for sid in self._clusters[topic] if sid in self._signals
            ]
            if not self._clusters[topic]:
                del self._clusters[topic]

        # Force prune if over max
        if len(self._signals) > self.max_signals:
            sorted_signals = sorted(
                self._signals.items(),
                key=lambda x: x[1].current_weight(self.half_life_hours),
            )
            excess = len(self._signals) - self.max_signals
            for sid, _ in sorted_signals[:excess]:
                pruned.append(sid)
                del self._signals[sid]

        self._last_consolidation = now
        self._save()

        snapshot = self.thermal_snapshot()

        report = {
            "status": "consolidated",
            "timestamp": now.isoformat(),
            "before_count": before_count,
            "after_count": len(self._signals),
            "pruned_count": len(pruned),
            "clusters": len(self._clusters),
            "triggered": len(snapshot["triggered_clusters"]),
            "snapshot": snapshot,
        }

        logger.info(
            f"Consolidation complete: {before_count} → {len(self._signals)} signals, "
            f"{len(pruned)} pruned, {len(snapshot['triggered_clusters'])} triggered"
        )

        return report

    def _cluster_signal(self, signal: ThermalSignal):
        """Assign signal to a topic cluster using keyword matching."""
        content_lower = signal.content.lower()

        # Extract significant words (3+ chars, not stopwords)
        stopwords = {
            "the", "and", "for", "with", "that", "this", "from", "was",
            "were", "been", "have", "has", "had", "not", "but", "its",
            "can", "will", "should", "could", "would", "may", "might",
        }
        words = set()
        for word in content_lower.split():
            cleaned = "".join(c for c in word if c.isalnum())
            if len(cleaned) >= 3 and cleaned not in stopwords:
                words.add(cleaned)

        # Match to existing clusters or create new
        best_cluster = None
        best_overlap = 0

        for topic in self._clusters:
            topic_words = set(topic.lower().split("_"))
            overlap = len(words & topic_words)
            if overlap > best_overlap:
                best_overlap = overlap
                best_cluster = topic

        if best_cluster and best_overlap >= 2:
            self._clusters[best_cluster].append(signal.id)
        else:
            # Create new cluster from top keywords
            if words:
                topic = "_".join(sorted(list(words))[:3])
                self._clusters[topic] = [signal.id]

    def _save(self):
        """Persist vault to disk."""
        try:
            data = {
                "signals": {
                    sid: asdict(s) for sid, s in self._signals.items()
                },
                "clusters": self._clusters,
                "config": {
                    "half_life_hours": self.half_life_hours,
                    "accumulation_threshold": self.accumulation_threshold,
                    "min_weight": self.min_weight,
                },
                "last_consolidation": (
                    self._last_consolidation.isoformat()
                    if self._last_consolidation else None
                ),
            }
            self._store_path.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.error(f"Failed to save thermal vault: {e}")

    def _load(self):
        """Load vault from disk."""
        try:
            if not self._store_path.exists():
                return
            data = json.loads(self._store_path.read_text())

            for sid, sdata in data.get("signals", {}).items():
                self._signals[sid] = ThermalSignal(**sdata)

            self._clusters = data.get("clusters", {})

            lc = data.get("last_consolidation")
            if lc:
                self._last_consolidation = datetime.fromisoformat(lc)

            logger.info(
                f"Loaded thermal vault: {len(self._signals)} signals, "
                f"{len(self._clusters)} clusters"
            )
        except Exception as e:
            logger.error(f"Failed to load thermal vault: {e}")


# ─── Global Instance ─────────────────────────────────────────────────

_vault: Optional[ThermalVault] = None


def get_thermal_vault() -> ThermalVault:
    """Get or create global thermal vault instance."""
    global _vault
    if _vault is None:
        _vault = ThermalVault()
    return _vault


def reset_thermal_vault():
    """Reset global instance (for testing)."""
    global _vault
    _vault = None

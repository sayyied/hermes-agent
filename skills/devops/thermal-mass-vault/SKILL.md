---
name: thermal-mass-vault
description: "Weighted decay learning signal store — recent signals hold heat, old signals cool down. Prevents noise from triggering premature learning."
version: 1.0.0
author: Hermes Agent (inspired by @gkisokay)
metadata:
  hermes:
    tags: [learning, evolution, signal-processing, geothermal]
    related_skills: [self-evolution, behavioral-guardrails]
---

# Thermal-Mass-Vault

Slow-decay weighted attention for learning signals. Recent signals "hold heat" (high weight), old signals cool down (exponential decay) but don't vanish instantly. Signals must accumulate sufficient thermal mass before triggering action.

## Core Concept

W(t) = base_weight × e^(-ln(2) × age_hours / half_life)

- **Half-life**: Signal weight halves every N hours (default: 48h)
- **Accumulation threshold**: Signals must cluster to trigger action (default: 2.5)
- **Minimum weight**: Signals below this are pruned (default: 0.05)

## Files

- `agent/thermal_mass.py` — Core implementation (ThermalVault, ThermalSignal)
- `agent/learning_hooks.py` — Deposits signals from reflections/lessons
- `agent/gepa_bridge.py` — Uses thermal mass to prioritize evolution candidates

## Integration Points

### learning_hooks.py
Deposits signals on:
- Skill candidates (weight 0.8)
- Lessons learned (weight 0.6 per lesson)
- Error patterns

### gepa_bridge.py
- Sorts evolution candidates by thermal weight
- Runs consolidation after each batch
- Reports thermal stats in batch results

### Cron (Nightly GEPA)
Consolidation runs automatically during the 4 AM GEPA skill evolution job:
- Prunes cold signals
- Re-clusters remaining signals
- Reports thermal snapshot

## Usage

```python
from agent.thermal_mass import get_thermal_vault

vault = get_thermal_vault()

# Deposit a signal
vault.deposit(signal_type="lesson", source="reflection",
              content="web_search returned irrelevant results",
              base_weight=1.0)

# Get hot signals
hot = vault.get_hot_signals(min_weight=0.2)

# Get triggered clusters (enough mass to act on)
triggered = vault.get_triggered_clusters()

# Thermal snapshot for GEPA
snapshot = vault.thermal_snapshot()

# Nightly consolidation
report = vault.consolidate()
```

## Configuration

Edit `agent/thermal_mass.py` constants:
- `DEFAULT_HALF_LIFE_HOURS` — Decay rate (default: 48)
- `DEFAULT_ACCUMULATION_THRESHOLD` — Trigger threshold (default: 2.5)
- `DEFAULT_MIN_WEIGHT` — Pruning threshold (default: 0.05)

## Pitfalls

- Don't set half-life too short (< 12h) — signals cool too fast, learning stalls
- Don't set accumulation threshold too low (< 1.0) — triggers on noise
- Clustering uses keyword matching — will be improved with embeddings later

---
name: proactive-autonomy
description: "L0-L4 proactivity framework: build autonomous agent behavior on systems with measurable outcomes. Observer (clarify) → Advisor (suggest) → Sentinel (auto-adjust) → Evolver (optimize)."
category: devops
version: 1.0
---

# Proactive Autonomy Framework

Build progressive autonomous behavior for agents managing systems with measurable outcomes.

Proven on: Polymarket trading bot (Lakshmi monitoring TDQN agent with 15 config parameters).

## The Levels

| Level | Name | Behavior | Approval Needed? |
|-------|------|----------|-----------------|
| L0 | Reactive | Agent waits for instructions | Always |
| L1 | Clarifying | Flags issues, asks before acting | Yes (every time) |
| L2 | Suggestive | Proposes changes with evidence | Yes |
| L3 | Anticipatory | Detects early warnings, auto-adjusts within bounds | Only outside envelope |
| L4 | Autonomous | GEPA evolution loop on parameters | Reports results |

## Architecture

```
Managed System (bot, service, pipeline)
     ↓
  Monitor (metrics, logs, DB)
     ↓
┌─────────────────────────────────────────┐
│  L1 Observer    │ Threshold breaches     │
│  L2 Advisor     │ Evidence suggestions   │
│  L3 Sentinel    │ Early warnings + auto  │
│  L4 Evolver     │ GEPA optimization      │
└─────────────────────────────────────────┘
     ↓
  Notifications (Telegram, Slack, etc.)
```

## Implementation Pattern

### L1 Observer
- Define 4-6 trigger checks (thresholds on key metrics)
- Each trigger → clarifying question to user
- Store observations in DB for tracking
- Wire into existing monitoring cron

```python
class Observer:
    def evaluate(self) -> List[ClarifyingQuestion]:
        checks = [self._check_metric_a, self._check_metric_b, ...]
        return [q for q in [fn() for fn in checks] if q]
```

### L2 Advisor
- Analyze historical data to suggest specific changes
- Include: current value, proposed value, reasoning, evidence, projected impact
- Approval flow: approve / reject / adjust
- Track suggestion outcomes for confidence calibration

```python
class Advisor:
    def analyze(self) -> SuggestionReport:
        # 1. Get historical performance data
        # 2. Compute what-if scenarios
        # 3. Rank by improvement potential
        # 4. Generate suggestion with evidence
```

### L3 Sentinel
- Detect early warning signs (trend detection, not just thresholds)
- Auto-adjust within safe envelope (pre-approved bounds)
- Rollback if performance degrades after adjustment
- Log all auto-actions for audit

```python
ENVELOPE = {
    "param.name": {"min": 0.01, "max": 0.03, "max_change_pct": 0.50},
}

class Sentinel:
    def scan(self) -> SentinelReport:
        # Check rollbacks first
        # Run anticipatory checks
        # Auto-apply within envelope
        # Flag outside envelope for approval
```

### L4 Evolver (GEPA)
- Generate population of config candidates
- Simulate each against historical data
- Score with composite fitness function
- Validate constraints (hard bounds, min performance)
- Select best, deploy in paper/sandbox mode first

```python
class ConfigEvolver:
    def evolve(self, param_group, days=30) -> EvolutionResult:
        # Load baseline + trades
        # Generate population
        # For each generation:
        #   Simulate → Score → Validate → Select → Mutate
        # Return winner with diff
```

## Key Patterns

### Safe Adjustment Envelope
```python
ENVELOPE = {
    "param_key": {
        "min": 0.01,           # Hard floor
        "max": 0.03,           # Hard ceiling
        "max_change_pct": 0.50 # Max % change per adjustment
    }
}
# Within envelope → auto-apply
# Outside envelope → needs approval
```

### Rollback Mechanism
```python
# After auto-adjustment:
# 1. Wait N observations/trades
# 2. Compare performance before vs after
# 3. If degraded (win rate -5%, drawdown +3%): auto-revert
# 4. Log rollback to audit trail
```

### Fitness Function (Composite)
```python
composite = (
    0.40 * sharpe_normalized +    # Risk-adjusted returns
    0.30 * win_rate +             # Consistency
    0.20 * (1 - drawdown) +       # Capital preservation
    0.10 * trade_count_score      # Activity level
)
```

### Constraint Validation
Every evolved candidate must pass ALL:
- Parameter bounds (hard min/max)
- Performance thresholds (min win rate, max drawdown)
- Change magnitude (max % change from baseline)
- Trade count bounds (50-200% of baseline)

## Data Requirements

| Level | Minimum Data | Why |
|-------|-------------|-----|
| L1 | 10+ observations | Threshold checks need baseline |
| L2 | 15+ outcomes | Suggestions need statistical backing |
| L3 | 30+ snapshots | Trend detection needs time series |
| L4 | 30+ trades | Evolution needs enough signal |

## Files Created (Polymarket Example)

```
monitoring/
├── lakshmi_observer.py    # L1: 6 trigger checks
├── lakshmi_advisor.py     # L2: 5 analysis engines
└── lakshmi_sentinel.py    # L3: 3 anticipatory + rollback

evolution/
├── simulator.py           # Trade replay with modified configs
├── fitness.py             # Composite Sharpe/win-rate/drawdown scoring
├── constraints.py         # Hard bounds validation
└── config_evolver.py      # GEPA-inspired parameter optimization
```

## Cron Integration

All levels run in the same cron job:
1. Monitor script (existing metrics)
2. Observer (L1 alerts)
3. Advisor (L2 suggestions)
4. Sentinel (L3 auto-adjustments + rollbacks)

Separate cron for L4 (weekly evolution).

## Applicable To

Any system with:
- Measurable outcomes (trading P&L, response latency, error rate, conversion rate)
- Tunable parameters (config values, thresholds, weights)
- Historical data available (logs, DB, metrics)
- Safe experimentation possible (paper mode, sandbox, feature flags)

Examples: trading bots, ML pipelines, API rate limiters, auto-scaling systems, content recommendation engines.

---
name: polymarket-bot-risk-tuning
description: Analyze and tune risk parameters for the Polymarket TDQN trading bot. Data-driven diagnosis, graduated circuit breakers, dead zone filtering, and DQN epsilon management.
category: devops
---

# Polymarket Bot Risk Tuning

Data-driven approach to diagnosing and fixing risk parameters on the Polymarket TDQN trading bot.

## When to Use

- Bot keeps tripping circuit breaker
- Win rate is low or declining
- Need to analyze what's working and what isn't
- Tuning price filters, position sizing, or exploration

## Prerequisites

- Bot DB: `~/.hermes/projects/polymarket-bot/data/trading_bot.db`
- Config: `~/.hermes/projects/polymarket-bot/config.yaml`
- Source: `~/.hermes/projects/polymarket-bot/`

## Step 1: Diagnose — Position Performance by Price Band

Query the DB to find where money is being made/lost. Group closed positions by entry price band:

```python
import sqlite3
db = sqlite3.connect("~/.hermes/projects/polymarket-bot/data/trading_bot.db")

# Group by price band — THIS IS THE KEY QUERY
rows = db.execute("""
    SELECT 
        CASE 
            WHEN entry_price < 0.05 THEN '<5%'
            WHEN entry_price < 0.10 THEN '5-10%'
            WHEN entry_price < 0.20 THEN '10-20%'
            WHEN entry_price < 0.40 THEN '20-40%'
            WHEN entry_price < 0.60 THEN '40-60%'
            WHEN entry_price < 0.80 THEN '60-80%'
            WHEN entry_price < 0.95 THEN '80-95%'
            ELSE '95%+'
        END as price_band,
        COUNT(*) as positions,
        SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) as wins,
        SUM(realized_pnl) as total_pnl,
        AVG(realized_pnl) as avg_pnl
    FROM positions
    WHERE entry_price IS NOT NULL AND status = 'CLOSED'
    GROUP BY price_band
""").fetchall()
```

Also check side mix (YES vs NO profitability):
```python
rows = db.execute("""
    SELECT side, COUNT(*) as total,
        SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) as wins,
        SUM(realized_pnl) as total_pnl
    FROM positions WHERE status = 'CLOSED'
    GROUP BY side
""").fetchall()
```

And rejection breakdown:
```python
rows = db.execute("""
    SELECT 
        CASE 
            WHEN description LIKE '%PRICE_FILTER%' THEN 'PRICE_FILTER'
            WHEN description LIKE '%CIRCUIT_BREAKER%' THEN 'CIRCUIT_BREAKER'
            ELSE 'OTHER'
        END as type, COUNT(*) as cnt
    FROM risk_events WHERE event_type = 'TRADE_REJECTED'
    GROUP BY type ORDER BY cnt DESC
""").fetchall()
```

## Step 2: Fix — Price Filter + Dead Zone

Based on the price band analysis, set filters to only trade in profitable bands.

**Config changes** (`config.yaml` + `config/settings.py`):
```yaml
risk:
  price_filter_min: 0.08    # Skip the 5-10% band (historically -188% avg PnL)
  price_filter_max: 0.97    # Allow near-certain YES (profitable at 95%+)
  dead_zone_min: 0.15       # Reject trades where side price is 15-85%
  dead_zone_max: 0.85       # The "dead zone" — edge only exists at extremes
```

**Code** (`risk/risk_manager.py`): Add dead zone filter after existing price filter:
```python
# After the price_filter check, add:
dead_zone_min = self.config.dead_zone_min
dead_zone_max = self.config.dead_zone_max
if dead_zone_min <= trade_price <= dead_zone_max:
    reason = f"Side price {trade_price:.3f} in dead zone [{dead_zone_min:.2f}-{dead_zone_max:.2f}]"
    await self._log_rejection(market_id, "L1-DEAD_ZONE", reason)
    return RiskAssessment(allowed=False, reason=reason, layer="L1-DEAD_ZONE", risk_level="LOW")
```

**Settings** (`config/settings.py`): Add to RiskConfig:
```python
dead_zone_min: float = Field(default=0.15, ge=0.0, le=0.5)
dead_zone_max: float = Field(default=0.85, ge=0.5, le=1.0)
```

## Step 3: Fix — Graduated Circuit Breaker

Replace binary halt with 3-tier graduated response.

**Tiers** (in `risk/circuit_breakers.py`):
| Tier | Daily Loss | Action |
|------|-----------|--------|
| 0 | < 3% | Normal (size_multiplier = 1.0) |
| 1 | 3-4% | Reduced (size_multiplier = 0.5) |
| 2 | 4-5% | Severe (size_multiplier = 0.25) |
| 3 | >= 5% | Full halt (existing behavior) |

Add `current_tier` and `size_multiplier` to `CircuitBreakerState`:
```python
@dataclass
class CircuitBreakerState:
    current_tier: int = 0  # 0=normal, 1=warning, 2=severe, 3=halt
    
    @property
    def size_multiplier(self) -> float:
        return {0: 1.0, 1: 0.5, 2: 0.25, 3: 0.0}.get(self.current_tier, 1.0)
```

Wire into `RiskManager.validate_trade()`: multiply Kelly position size by `circuit_breakers.get_size_multiplier()`.

## Step 4: Fix — DQN Epsilon Reset After Retrain

**Problem:** The nightly retrain creates a fresh agent, trains it (epsilon decays to ~0), saves it. Bot loads it with epsilon ≈ 0 = pure exploitation, no exploration of new model's capabilities.

**Fix** (in `train.py`, before saving final checkpoint):
```python
# Reset epsilon for post-retrain exploration
trainer.agent.epsilon = 0.3
logger.info(f"Epsilon reset to {trainer.agent.epsilon} for post-retrain exploration")
trainer._save_checkpoint("final")
```

## Step 5: Update Sentinel Envelope

In `monitoring/lakshmi_sentinel.py`, update the `ENVELOPE` dict bounds to match new defaults:
```python
"risk.price_filter_min": {"min": 0.03, "max": 0.15, "max_change_pct": 0.50},
"risk.price_filter_max": {"min": 0.90, "max": 0.99, "max_change_pct": 0.10},
```

## Files Reference

| File | What to change |
|------|---------------|
| `config/settings.py` | RiskConfig fields, defaults |
| `config.yaml` | Runtime config values |
| `risk/risk_manager.py` | Price filter, dead zone, size multiplier wiring |
| `risk/circuit_breakers.py` | Graduated tier logic |
| `risk/position_limits.py` | Position limits (read-only reference) |
| `train.py` | Epsilon reset before save |
| `monitoring/lakshmi_sentinel.py` | Envelope bounds, default fallbacks |

## Pitfalls

- **Config reload needed:** Bot must be restarted (`sudo systemctl restart polymarket-bot`) for config changes to take effect. Code changes also require restart since they're in Python modules.
- **Sentinel may fight changes:** The sentinel auto-adjusts price_filter_min. If it relaxes below your dead_zone_min, you'll get trades in the dead zone anyway. Keep sentinel envelope bounds compatible.
- **Epsilon in checkpoint:** The agent's epsilon is saved/loaded from the checkpoint. If you load an old checkpoint, you get the old epsilon. Always reset before saving.
- **DB schema:** Tables are `positions` (not trades) for PnL analysis. `trades` table has raw trade log. Use `positions` for performance analysis.

---
name: polymarket-bot-debug
description: Debug the Polymarket trading bot — trace data flow across trade execution, DB storage, monitoring, and sentinel checks.
category: devops
---

# Polymarket Bot Debugging Guide

## Project Location
`/home/tcf/.hermes/projects/polymarket-bot/`

## Architecture — Data Flow Pipeline

```
trade_executor.py (evaluate_and_trade)
  → db.record_trade() with metadata
    → trading_bot.db (trades table, metadata JSON column)
      → scripts/monitor.py + ~/.hermes/scripts/polymarket-monitor.py (reporting)
        → monitoring/lakshmi_sentinel.py (edge checks)
```

**Upstream bugs cascade downstream.** If trade_executor doesn't save metadata, sentinel sees "no edge data" and monitor shows 0% edge.

## Key Files and Their Roles

| File | Role |
|------|------|
| `main.py` | Main loop, calls `trade_executor.evaluate_and_trade()`, also has secondary `record_trade()` call |
| `execution/trade_executor.py` | Trade execution, Kelly edge calculation, primary `record_trade()` call |
| `execution/position_manager.py` | Position lifecycle, also calls `record_trade()` for CLOSE trades |
| `utils/database.py` | DB layer — method is `record_trade()`, NOT `save_trade()` |
| `scripts/monitor.py` | Report generation, reads metadata from trades table |
| `~/.hermes/scripts/polymarket-monitor.py` | Cron version of monitor — **separate copy**, same bugs possible |
| `monitoring/lakshmi_sentinel.py` | L3 sentinel — `ProactiveAdjustment` dataclass + edge checks |
| `risk/circuit_breakers.py` | Stop loss / take profit logic |
| `config/settings.py` | `RiskConfig` dataclass — all risk parameters |

## Known Pitfalls

### Method name: `record_trade()` not `save_trade()`
`Database` class has `record_trade()`. If code calls `save_trade()`, it fails silently (caught by try/except). The DB class is async (aiosqlite).

### Metadata structure
Edge is nested: `{"kelly": {"edge": float, "confidence": str}, "market_question": str}`. Don't look for `meta["edge"]` — it's `meta["kelly"]["edge"]`.

### ProactiveAdjustment required fields (all 8)
```python
ProactiveAdjustment(
    check_name: str,      # e.g. "entry_edge"
    severity: str,        # UPPER: "LOW", "MEDIUM", "HIGH" — not lowercase
    config_key: str,
    old_value: Any,
    new_value: Any,
    reason: str,
    evidence: Dict[str, Any],  # must include relevant metrics
    within_envelope: bool,
    rollback_value: Any = None,
)
```

### Monitor is duplicated
Changes to `scripts/monitor.py` must also be applied to `~/.hermes/scripts/polymarket-monitor.py` (cron version).

### Duplicate record_trade() calls → doubled stats
Both `main.py` and `trade_executor.py` call `record_trade()`. If both are active, every trade is recorded twice — doubled trade count, inflated win rate, fake stats. The canonical call is in `trade_executor.py` (includes metadata). Remove any `record_trade()` from `main.py._process_market()`.

Also check `position_manager.py.close_position()` — it records the CLOSE trade (separate from OPEN). This is correct, not a duplicate.

### Take-profit churn loop on prediction markets
Prediction markets can have extreme price ranges (0.01 to 0.535). A low take-profit (e.g., 30%) on a position entered at 0.01 triggers instantly, closes, bot re-enters same market, repeat forever. Symptoms:
- Thousands of trades in minutes
- Win rate > 90%
- Bankroll inflating unrealistically
- All trades same market_id

Fixes (all needed):
1. **High take_profit** — 500% (5.0) minimum for prediction markets
2. **Re-entry cooldown** — 5 min after close before same market can be re-entered (in `position_manager.py`)
3. **Price filter** — reject markets < 0.05 or > 0.95 in `risk_manager.py.validate_trade()` (near-certain outcomes aren't tradeable)

### Paper trading price anomaly
Paper mode fills at `market.price_yes`. If API returns different prices for buy vs sell, positions can show 5000%+ gains instantly. The price filter (reject < 0.05) prevents entering these broken markets.

### Config.yaml overrides RiskConfig defaults
Bot loads `config.yaml` which overrides `RiskConfig` field defaults in `settings.py`. If you change a default in code but config.yaml has a different value, the YAML wins. Check `config.yaml` for any conflicting values.

### Positions get stuck open without exits
If `_check_position_exits()` only checks hard stop loss (50%), profitable positions never close. Must have at least one of: take_profit, trailing stop, or DQN close action (action 9). The DQN rarely selects action 9 — take_profit is the reliable exit.

### Risk events table grows unbounded
The `risk_events` table can accumulate 30K+ rows from repeated rejections. Periodically clean: `DELETE FROM risk_events WHERE timestamp < date('now', '-7 days')`.

## Restarting the Bot

```bash
# Find and kill existing
ps aux | grep "main.py" | grep polymarket | grep -v grep
kill <PID>

# Start new (background)
cd /home/tcf/.hermes/projects/polymarket-bot
nohup /home/tcf/.hermes/hermes-agent/venv/bin/python main.py &
```

## Common Failure Modes

1. **Trades have no metadata** → `record_trade()` not called or method name wrong (`save_trade` vs `record_trade`)
2. **Sentinel shows "no edge data"** → upstream metadata bug, or wrong key path (`meta["edge"]` vs `meta["kelly"]["edge"]`)
3. **Positions never close** → no take-profit, only 50% hard stop. Check `circuit_breakers.py`
4. **All trades rejected** → max exposure hit because positions won't close
5. **Monitor shows 0% edge** → wrong metadata key path in `get_market_metrics()`
6. **Thousands of trades in minutes, win rate > 90%** → take-profit churn loop. Fix: raise take_profit, add cooldown, add price filter
7. **Stats doubled (trade count, fees, win rate)** → duplicate `record_trade()` from main.py + trade_executor.py
8. **Bot not picking up config changes** → config.yaml overrides code defaults, or bot not restarted
9. **Bankroll inflating unrealistically in paper mode** → paper fills at anomalous prices (0.01 entry, 0.535 exit). Add price filter.
10. **Sentinel internal error "ProactiveAdjustment missing constructor args"** → missing `check_name` or `evidence` fields, or lowercase severity

## Quick Diagnostic Queries

```sql
-- Check for duplicate trades (same market, side, size, price within 1 second)
SELECT market_id, side, size_usdc, price, COUNT(*) as cnt
FROM trades GROUP BY market_id, side, size_usdc, price HAVING cnt > 1;

-- Check metadata population rate
SELECT COUNT(*) as total, SUM(CASE WHEN metadata IS NOT NULL AND metadata != '{}' THEN 1 ELSE 0 END) as with_meta FROM trades;

-- Avg edge from metadata
SELECT AVG(json_extract(metadata, '$.kelly.edge')) as avg_edge FROM trades WHERE metadata IS NOT NULL;

-- Find churn loops (same market, many trades)
SELECT market_id, COUNT(*) as cnt FROM trades GROUP BY market_id ORDER BY cnt DESC LIMIT 10;
```

## Config Changes Require Restart
Bot loads config at startup. Changes to `RiskConfig` (take_profit, hard_stop_loss, etc.) only take effect after restart.

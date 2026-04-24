---
name: trading-bot-regression-debug
description: Debug trading bot regressions without over-engineering — verify the "profitable" baseline was real before making changes, isolate variables, check config history.
category: devops
---

# Trading Bot Regression Debug Playbook

## When to Use
- Bot was "profitable" before but is now losing money
- User reports "it was working, you broke something"
- Multiple config/code changes were made and losses followed
- Need to determine if the profitable period was real or survivorship bias

## Step 0: Verify the "Profitable" Baseline Was Real

**Before touching ANY code**, check if the profitable period was systemic or one lucky trade.

```sql
-- Daily PnL with per-market breakdown
SELECT 
  date(exit_time) as date,
  market_question,
  COUNT(*) as closed,
  ROUND(SUM(realized_pnl), 2) as market_pnl
FROM positions 
WHERE status = 'CLOSED'
GROUP BY date(exit_time), market_question
ORDER BY date, market_pnl DESC;
```

**Red flag:** If one market accounts for >80% of a profitable day's PnL, the "profitable" period was survivorship bias from a single lucky trade. The bot was never consistently profitable.

**Real example:** A day showed +$5,464 but one Bitcoin market made +$6,628 while every other market was flat or losing. The "profitable day" was one trade, not systemic profitability.

## Step 1: Check Config History Before Changing Anything

```sql
-- What was the actual config during the profitable period?
SELECT config_key, old_value, new_value, changed_at, changed_by 
FROM config_history 
WHERE changed_at > 'start_of_profitable_period'
ORDER BY rowid ASC;
```

**Critical lesson:** The sentinel/optimizer may have found better values than the original config. In one incident, the original `price_filter_min` was 0.05, but the sentinel learned 0.08 was optimal through repeated rollback behavior. Changing it back to 0.05 was wrong — 0.08 was the learned winning value.

## Step 2: Check What EXCLUDED Categories Were Being Traded

The category filter might have always been broken. Check if excluded-category markets were traded during the "profitable" period too:

```sql
SELECT 
  market_question,
  SUM(CASE WHEN date(exit_time)='profitable_date' THEN 1 ELSE 0 END) as profit_day_trades,
  SUM(CASE WHEN date(exit_time)='profitable_date' THEN realized_pnl ELSE 0 END) as profit_day_pnl,
  SUM(CASE WHEN date(exit_time)='loss_date' THEN 1 ELSE 0 END) as loss_day_trades,
  SUM(CASE WHEN date(exit_time)='loss_date' THEN realized_pnl ELSE 0 END) as loss_day_pnl
FROM positions 
WHERE status = 'CLOSED'
GROUP BY market_question;
```

If excluded-category markets were traded on BOTH days, the filter was never working — the PnL difference is which specific markets the DQN selected, not the filter.

## Step 3: Isolate Variables — Change ONE Thing at a Time

**Anti-pattern (real incident):**
1. Added race condition fix to circuit_breakers.py
2. Added acquire/release to risk_manager.py and trade_executor.py
3. Changed price_filter_min from 0.03 to 0.05 to 0.08
4. Changed sentinel envelope minimums
5. Changed max_trades_per_day from 300 to 400
6. Restarted bot 4 times (resetting circuit breaker each time)

Each change introduces potential bugs. With 6 changes, you can't attribute the outcome to any specific fix.

**Correct approach:**
1. Identify ONE root cause
2. Make ONE change
3. Restart and observe for a full trading session
4. Only then proceed to the next issue

## Step 4: Don't Reset the Circuit Breaker Unnecessarily

Restarting a systemd service creates a fresh `CircuitBreakerState()` with `halt_until=None`. This resets the halt that was preventing further bad trades. If the bot was halted for a reason, restarting it unhalts it.

**Before restarting:** Ask "is the halt protecting us from something?" If the bot is halted due to daily loss limit or trade cap, the halt is a safety feature, not a bug to be fixed.

## Step 5: Check Stop-Loss Actually Fires

Large losses (500%+ price moves) with no stop-loss trigger means the stop-loss code has a bug. Check:
- Does the exit path actually call close_position()?
- Does time_stop or some other exit fire FIRST, preventing SL from running?
- Is the position's entry_price correctly set (SL uses it for PnL calc)?
- Is the SL percentage achievable given market volatility?

## Step 5.5: Verify exit_price and exit_time Are Persisted (Silent DB Bug)

Even if `close_position(exit_price=...)` is called correctly, a common bug is `_persist()` hardcoding `exit_price=0.0` instead of using the object field. This causes:
- All closed trades show `exit_price = 0` in DB
- PnL% calculations become impossible
- Exit reason analysis fails because you can't check if TP/SL actually hit

**Check:** After a trade closes, query DB:

```sql
SELECT symbol, entry_price, exit_price FROM positions 
WHERE status='CLOSED' AND exit_price = 0 LIMIT 5;
```

If any rows returned → bug in `_persist()` INSERT statement.

**Fix:** Ensure `_persist()` uses `pos.exit_price` and `pos.exit_time` (not literal 0):

```python
self.db.execute(
    "INSERT OR REPLACE INTO positions (id, symbol, side, size_usdc, entry_price, exit_price, ...) "
    "VALUES (?, ?, ?, ?, ?, ?, ...)",
    (pos.id, pos.symbol, ..., pos.entry_price, pos.exit_price, pos.exit_time, ...)
)
```

Also verify `close_position()` sets `pos.exit_price = exit_price` and `pos.exit_time` BEFORE calling `_persist()`.

## Step 6: Verify Category Detection with API Description, Not Just Question

The Polymarket Gamma API returns market descriptions that can change category detection:

```python
# Question alone might classify as "other"
# But description containing "Bitcoin" makes it "crypto"
# Always test with the FULL text the bot actually sees:
text = f"{market.question} {market.description}".lower()
```

Real example: "Finding Satoshi" question alone = "other" (excluded), but API description containing "Bitcoin" = "crypto" (allowed). The filter was working correctly — the market IS about Bitcoin's creator.

## Step 7: Check for Opposite-Side Position Bug (Both YES and NO on Same Market)

A broken DQN can open both YES and NO positions simultaneously, guaranteeing a loss regardless of outcome. Detect this with:

```sql
-- Find markets with both sides open (or recently closed)
SELECT
  market_question,
  side,
  COUNT(*) as position_count,
  ROUND(SUM(realized_pnl), 2) as total_pnl,
  ROUND(AVG(size_usdc), 2) as avg_size
FROM positions
WHERE date(entry_time) = 'loss_date'
GROUP BY market_question, side
HAVING COUNT(*) > 3  -- Threshold: both sides likely if >3 each
ORDER BY market_question, side;
```

**Or check for both sides on same market at all:**
```sql
SELECT market_question
FROM positions
WHERE date(entry_time) = 'loss_date'
GROUP BY market_question
HAVING COUNT(DISTINCT side) = 2;  -- Both YES and NO traded
```

**Real incident:** Pokrovsk market had 12 NO positions (avg $904) and 6 YES positions (avg $830) — DQN was betting both sides. Every NO lost ~$800 when price moved 0.14→0.86. Root cause: No guard in `trade_executor.py` against opening a position if opposite side already exists. Fix needed:

```python
# In evaluate_and_trade(), before opening new position:
existing = await self.positions.get_position(market.id)
if existing and existing.side != side:  # Opposite side exists
    logger.warning("Blocked opposite-side entry", market_id=market.id, existing_side=existing.side, proposed_side=side)
    return None  # Or consider closing opposite first
```

## Step 8: Circuit Breaker Race Condition Fix — The Leak Bug Pattern

**The problem:** Bot processes N markets per iteration. Circuit breaker check happens BEFORE trade recording. Multiple markets pass check before any DB writes → race condition lets M extra trades through.

**Wrong fix (introduced leak):** Added `acquire_trade_slot()` at validation, `release_trade_slot()` after `record_trade()`. But forgot release on:
- "Add to existing position" code path (line ~161-164 in trade_executor.py)
- Some failure paths before `record_trade()` is called

Result: `_pending_trades` counter incremented but never decremented → check uses `db_count + pending` where pending accumulates → circuit breaker never triggers.

**Correct implementation pattern:**

```python
class CircuitBreakers:
    def __init__(self, ...):
        self._pending_acquisitions = 0

    async def check(self, ...) -> Tuple[bool, str]:
        trade_count = await self.db.get_trade_count_today()
        if trade_count + self._pending_acquisitions >= self.config.max_trades_per_day:
            return False, "Daily trade cap reached"

    def acquire_slot(self) -> bool:
        self._pending_acquisitions += 1
        return True

    def release_slot(self) -> None:
        self._pending_acquisitions = max(0, self._pending_acquisitions - 1)

# In risk_manager.validate_trade():
#   After all layers pass, BEFORE returning RiskAssessment:
self.circuit_breakers.acquire_slot()

# In trade_executor.evaluate_and_trade():
#   On EVERY exit path after acquire_slot():
#   - Trade success: record_trade() → release_slot()
#   - Order execution failure: release_slot() → return
#   - Re-entry cooldown skip: release_slot() → return
#   - Add-to-existing-position: release_slot() (NO new position opened)
```

**Code review checklist for this pattern:**
- [ ] `acquire_slot()` called exactly once per validation success
- [ ] `release_slot()` called on EVERY path after acquire (success, failure, skip, cooldown, add-to-position)
- [ ] Exception handlers also release (use try/finally or context manager)
- [ ] `_pending_acquisitions` never goes negative (defensive max(0, ...))

**Safer alternative:** Instead of manual acquire/release, use a context manager:

```python
from contextlib import contextmanager

@contextmanager
def trade_slot(self):
    self.acquire_slot()
    try:
        yield
    finally:
        self.release_slot()

# Usage:
with self.circuit_breakers.trade_slot():
    # trade execution logic
    # auto-releases on any exit
```

## Step 9: Kelly Formula Regression — Wrong Formula Produces Micro-Positions

**Symptom:** Kelly-sized positions come out as $1-5 on a $10k bankroll, capping every trade to minimum size regardless of DQN action.

**Root cause:** Using a simplified Kelly formula `f* = edge * win_loss_ratio` instead of the classic `f* = p - q/b`.

**Math:**
- Correct: `f* = win_probability - (1 - win_probability) / (avg_win_pct / avg_loss_pct)`
- Wrong: `f* = (win_probability * avg_win_pct - (1-win_probability)*avg_loss_pct) * (avg_win_pct / avg_loss_pct)`

With realistic numbers (55% WR, 2% TP, 1.6% SL, costs ~0.08%):
- Correct formula: `f* = 0.55 - 0.45/1.25 = 0.19` → half-Kelly = 9.5% → $950
- Wrong formula: `f* = (0.55*0.02 - 0.45*0.016) * 1.25 = 0.0038 * 1.25 = 0.00475` → half = 0.24% → $24

**Also check:** `min_edge_after_costs` threshold. If set to 2% (0.02) but realistic edge is 0.3%, every trade gets rejected by Kelly minimum edge gate. Lower threshold to 0.1% (0.001) for realistic retail trading edges.

**Fix:** Update `KellyCalculator.calculate()` to use classic formula, add 1% floor to avoid useless micro-bets, and verify `min_edge_after_costs` aligns with expected edge magnitude.

## Step 10: time_stop Bars vs TP/SL Alignment — Premature Exit Problem

**Symptom:** Average win is $2 on $500 size (0.4%) even though TP is set to 2%. This means TP never fires — time_stop closes positions first.

**Root cause:** `time_stop_bars` too short for the asset's volatility and TP target. With 1-minute check intervals:
- 12 bars = 12 minutes
- BTC/ETH typically need 30-90 minutes to move 2% on average
- 12-minute time_stop cuts positions before TP can hit

**Check:**
1. What is `time_stop_bars` currently set to?
2. What is the typical 1-bar ATR for BTC/ETH? (e.g., 1-bar ATR ~0.1-0.2%)
3. Time needed for 2% move ≈ `2% / (1-bar ATR %)` bars. If that's 40+ bars, time_stop must be ≥40.

**Fix:** Set `time_stop_bars` to 2-3× the expected TP hold time. For 1m candles on BTC/ETH with 2% TP, 24-48 bars (24-48 minutes) is more realistic. Or better: make time_stop adaptive based on ATR (e.g., `time_stop_bars = max(24, int(TP_pct / atr_1m_pct))`).

## Decision Tree

```
Bot losing money
├─ Was it ever actually profitable?
│  ├─ Check per-market PnL breakdown
│  ├─ If one trade = 80%+ of profits → NOT truly profitable, skip to model fix
│  └─ If profits distributed → continue debugging
├─ What changed between profit and loss?
│  ├─ Check config_history table
│  ├─ Compare position sizes (avg, max)
│  ├─ Compare which markets were traded
│  └─ Compare category filter effectiveness
├─ Is the category filter the actual problem?
│  ├─ Check if excluded-category markets were traded during profitable period too
│  ├─ If yes → filter was always broken, PnL difference is market selection luck
│  └─ If no → filter regression is real, investigate what broke it
└─ What is the actual root cause?
   ├─ DQN model degradation (retrain needed)
   ├─ Position sizing regression (Kelly calc changed)
   ├─ Stop-loss not firing (code path bug)
   └─ Category filter regression (config/code change)
```

## Anti-Patterns

1. **Assuming "was profitable" means "system was working"** — One lucky trade can mask systemic failures
2. **Making 6 changes at once** — Can't attribute outcome, can't isolate bugs
3. **Restarting to "fix" a halted bot** — The halt is a safety feature
4. **Changing settings without checking config_history** — The sentinel may have found optimal values
5. **Testing category detection with question only** — The API description changes the classification
6. **Fixing the filter when the model is broken** — Wrong root cause, wrong fix

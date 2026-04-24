---
name: trading-bot-fix-implementation
description: Fix implementation playbook for DQN/strategy trading bots — position sizing, Kelly formula, strategy wiring, exit action wiring, config/code alignment.
category: devops
---

# Trading Bot Fix Implementation Playbook

## When to Use
- After a performance audit identifies root causes
- Implementing fixes across config, code, and database layers
- Wiring dormant strategies into the main loop
- Fixing broken DQN exit actions (CLOSE, SET STOP, DECREASE)
- Correcting position sizing and Kelly criterion

## Phase 1: Config Alignment (No Code Changes)

### TP/SL That Actually Fire
The #1 bug in trading bots: TP/SL are decorative because another exit (usually time_stop) fires first.

**Diagnosis:** Check `check_exits()` priority order in position_manager.py. If time_stop fires at N bars and TP requires X% move, verify X% is achievable in N bars.

**Fix pattern:**
```yaml
# config.yaml
time_stop_bars: 12        # Was 48 — 12 min at 1m interval
take_profit: 0.02         # Was 0.06 — 2% is achievable on BTC/ETH
trailing_stop_activation: 0.005  # Was 0.01 — activate earlier
```

**Remove "gate" conditions on time_stop:**
```python
# WRONG: Gate prevents time_stop from closing small winners
if pos.bars_in_position >= self.config.time_stop_bars:
    if pos.unrealized_pnl / pos.size_usdc < 0.005:  # Only if NOT up 0.5%
        exits.append(...)

# RIGHT: Time stop closes everything
if pos.bars_in_position >= self.config.time_stop_bars:
    exits.append(...)
```

## Phase 2: Wire DQN Exit Actions

**Common bug:** Exit actions are `return` statements (no-ops).

```python
# WRONG
if action == 7:  # CLOSE
    return  # Does nothing

# RIGHT — full close path
if action == 7:  # CLOSE
    existing = self.position_manager.get_position(symbol)
    if existing:
        closed = self.position_manager.close_position(symbol, ctx.mark_px, "agent_close")
        if closed:
            # Record trade
            insert_trade(...)
            # Store terminal experience with fee-adjusted reward
            total_fees = closed.size_usdc * fee_rate * 2
            reward = (closed.unrealized_pnl - total_fees) / closed.size_usdc
            insert_experience(..., reward=reward, done=True)
    return
```

**DECREASE must be partial, not full close:**
```python
# WRONG: DECREASE closes 100%
self.position_manager.close_position(symbol, price, "agent_decrease")

# RIGHT: Partial close
self.position_manager.reduce_position(symbol, price, fraction=0.5, reason="agent_decrease")
```

**Position Manager needs partial close + weighted add:**
```python
def reduce_position(self, symbol, exit_price, fraction=0.5, reason="agent_decrease"):
    """Partial close. Returns synthetic ManagedPosition for closed portion."""
    pos = self.positions[symbol]
    closed_size = pos.size_usdc * fraction
    remaining_size = pos.size_usdc - closed_size
    if remaining_size < 1.0:
        return self.close_position(symbol, exit_price, reason)
    # Calculate PnL on closed portion only
    # Update remaining position in-place

def add_to_position(self, symbol, additional_size, current_price):
    """Weighted entry price on add."""
    old_size = pos.size_usdc
    new_size = old_size + additional_size
    pos.entry_price = ((old_size * pos.entry_price) + (additional_size * current_price)) / new_size
    pos.size_usdc = new_size

def update_stop_loss(self, symbol, new_stop_loss):
    """Only allow tightening (moving closer to current price)."""
```

## Phase 3: Wire Dormant Strategies

**Option B architecture (recommended):** Single main loop, fetch all timeframes per symbol.

```python
# In __init__:
self.volatility_breakout = VolatilityBreakoutStrategy()
self.supertrend_ai = SupertrendAIStrategy()
self.rsi_mean_reversion = RSIMeanReversionStrategy()

# In _process_symbol:
strategy_configs = [
    ("volatility_breakout", self.volatility_breakout, "ETH", "1h", 250),
    ("supertrend_ai", self.supertrend_ai, "BTC", "4h", 100),
    ("rsi_mean_reversion", self.rsi_mean_reversion, "BTC", "15m", 70),
]

# Run all strategies, pick strongest signal
for strat_name, strat_instance, strat_symbol, timeframe, min_bars in strategy_configs:
    if strat_symbol != symbol:
        continue
    candles_tf = await self.client.get_candles(symbol, timeframe)
    signal = strat_instance.generate_signal(closes, highs, lows, volumes)
    if signal["strength"] > best_strength:
        best_signal = signal

# Signal selection logic:
# If strategy agrees with DQN → use strategy TP/SL
# If strategy strength ≥ 0.6 → override DQN direction
# Trend filter only applied to DQN-initiated shorts, not strategy signals
```

## Phase 4: Fix Kelly Criterion

**Bug #1: Wrong formula.** Common mistake:
```python
# WRONG: produces tiny positions with small edge
kelly = edge_effective * win_loss_ratio

# RIGHT: classic Kelly formula
b = avg_win_pct / avg_loss_pct  # odds ratio
q = 1.0 - win_probability
kelly_raw = win_probability - (q / b)  # f* = p - q/b
```

**Bug #2: Edge threshold too high.** With 2% min_edge threshold, Kelly rejects everything because realistic edge is 0.1-0.5%.
```yaml
min_edge_after_costs: 0.001  # 0.1%, not 0.02
```

**Bug #3: No floor.** Half-Kelly can produce $18 positions on a $10k account.
```python
kelly_adjusted = max(kelly_adjusted, 0.01)  # Floor at 1% of bankroll
```

**Bug #4: Historical data poisoned.** If old TP/SL never fired, historical avg_win/avg_loss don't reflect forward performance.
```python
# Use forward-looking defaults based on configured TP/SL
DEFAULTS = (0.55, 0.02, 0.016)  # WR, avg_win_pct, avg_loss_pct

# Filter out time_stop trades from stats (they're noise)
if reason == "time_stop":
    continue
```

**Bug #5: Kelly used as floor instead of ceiling.**
```python
# WRONG: Kelly always reduces position
final_size = min(proposed_size, kelly_size)

# This is correct IF Kelly outputs reasonable sizes (with classic formula + floor).
# With old formula, Kelly=$18 capped everything to $18.
# With classic formula + floor, Kelly=$950 which protects large positions.
```

## Phase 5: Reward + Position State

**Subtract fees from reward:**
```python
# WRONG
reward = pnl / closed.size_usdc

# RIGHT
total_fees = closed.size_usdc * fee_rate * 2  # round-trip
reward = (pnl - total_fees) / closed.size_usdc
```

**Pass position state to feature engine:**
```python
existing_pos = self.position_manager.get_symbol(symbol)
state = MarketState(
    ...,
    position_size=existing_pos.size_usdc if existing_pos else 0.0,
    unrealized_pnl=existing_pos.unrealized_pnl if existing_pos else 0.0,
    bars_in_position=existing_pos.bars_in_position if existing_pos else 0,
    margin_used=(existing_pos.size_usdc / leverage) if existing_pos else 0.0,
)
```

## Phase 6: Position Sizing

**SIZE_MAP defaults are often too conservative:**
```python
# Was: 2/5/10% → $200/$500/$1000 on $10k
# Now: 5/10/15% → $500/$1000/$1500
# Default action (5%) with 2% TP = $10 profit — meaningful
SIZE_MAP = {
    1: 0.05, 2: 0.10, 3: 0.15,   # LONG
    4: 0.05, 5: 0.10, 6: 0.15,   # SHORT
    8: 0.05, 9: 0.10,             # INCREASE
}
```

## Verification Checklist (After Each Phase)

```bash
# 1. Syntax check
python3 -c "import ast; ast.parse(open('main.py').read())"

# 2. Import check
python3 -c "from main import HyperliquidBot; print('OK')"

# 3. Config loads correctly
python3 -c "from config.settings import load_settings; s = load_settings(); print(f'time_stop: {s.risk.time_stop_bars}, TP: {s.risk.take_profit}')"

# 4. Strategy imports
python3 -c "from strategy.volatility_breakout import VolatilityBreakoutStrategy; print('OK')"

# 5. Service restart + log check
sudo systemctl restart hyperliquid-bot.service
sudo journalctl -u hyperliquid-bot.service --since "2 min ago" | grep -E "OPEN|CLOSE|error"

# 6. Watch for meaningful trades (not $1 PnL)
sudo journalctl -u hyperliquid-bot.service -f | grep -E "OPEN|CLOSE|AGENT|SL=|TP="
```

## Anti-Patterns

1. **Using old historical stats for Kelly** — If TP/SL never fired, historical data is garbage. Use forward-looking defaults.
2. **Kelly formula `edge * wl_ratio`** — Produces micro-positions. Use classic `p - q/b`.
3. **No floor on Kelly** — Half-Kelly with 0.3% edge = $18 on $10k. Floor at 1%.
4. **min(proposed, kelly) with broken Kelly** — If Kelly=$18, every trade becomes $18. Fix Kelly first.
5. **Time stop with gain gate** — Prevents closing losers, they sit until they become bigger losers.
6. **DECREASE calling close_position()** — That's a full close, not a decrease.

---
name: trading-bot-replication
description: Replicate a proven trading bot architecture to a new exchange — design decisions, state vector adaptation, risk layer additions, and commission enforcement.
version: 1.1.0
author: Sayeeda
metadata:
  hermes:
    tags: [trading, bot, architecture, replication, exchange, tdqn, backtest]
    category: devops
---

# Trading Bot Replication Pattern

Port a proven trading bot (e.g., Polymarket TDQN) to a new exchange (e.g., Hyperliquid perps). The reference bot works — the goal is to adapt, not rebuild.

## When This Skill Activates
- Building a trading bot for a new exchange/platform
- Adapting an existing bot's architecture to a different market type
- User asks to "replicate" or "port" a trading system

## Core Design Decisions (learned from Polymarket → Hyperliquid)

### 1. State Vector Adaptation
Don't just copy dimensions — redesign for the market type.

**Polymarket (binary prediction):** 15 dims — prices, spread, volume, momentum, RSI, sentiment, liquidity, position state

**Hyperliquid (perpetual futures):** 20 dims — added:
- `funding_rate` (index 10) — unique to perps, cost of holding
- `funding_rate_ma` (index 11) — trend of funding cost
- `volatility_regime` (index 13) — realized vol / historical vol
- `trend_strength` (index 14) — ADX normalized 0-1
- `trend_direction` (index 15) — sign of EMA alignment

**Rule:** Add features the new market type has that the old one doesn't. Remove features that don't apply.

### 2. Action Space Expansion
Map actions to what the new market supports.

**Polymarket:** 10 actions (HOLD, YES sizes 2/5/10/15%, NO sizes 2/5/10/15%, CLOSE)

**Hyperliquid:** 12 actions:
```
0: HOLD
1-3: LONG at 2/5/10% bankroll
4-6: SHORT at 2/5/10% bankroll
7: CLOSE
8-9: INCREASE by 2/5% (add to position)
10: DECREASE by 50% (partial close)
11: SET STOP LOSS (trigger order)
```

**Rule:** Perps need INCREASE/DECREASE (scale in/out) and SET STOP (native TP/SL). Binary markets don't.

### 3. Risk Layer Additions
New market types may need additional risk layers.

**Polymarket:** 3 layers (position limits, Kelly sizing, circuit breakers)

**Hyperliquid:** 4 layers — added Layer 0 (Leverage Guard):
- Max leverage: 5x hard cap
- Margin call threshold: 80% used
- Liquidation buffer: 20% above liq price
- Leverage penalty in reward: quadratic if margin_ratio > 0.5

**Perps-specific risk additions:**
- `max_short_exposure_pct`: 30% cap (short squeeze protection)
- `funding_rate_block_threshold`: block new shorts when funding > 0.1%/hr
- Short-only guard: trend filter must confirm bearish before any short entry

**Rule:** If the new market has leverage or asymmetric risk (like short squeezes), add dedicated risk layers.

### 4. Commission Model Enforcement
**CRITICAL:** Never run a backtest without cost modeling.

Components to model per market:
- Taker/maker fees (exact rates from exchange docs)
- Slippage (orderbook walk-through if available, fixed estimate if not)
- Funding rates (hourly for perps — skip for spot/prediction markets)
- Round-trip cost must be calculated and displayed before any strategy evaluation

**Hyperliquid base tier:**
- Taker: 0.035%
- Maker: -0.01% (rebate)
- Typical round-trip (8h hold): 0.10-0.15%

**Rule:** A strategy showing 0.15% average profit per trade is BREAK-EVEN, not profitable. Display this prominently.

### 5. Reward Function Adaptation
Keep the same structure, adapt the components.

**Polymarket reward:**
```
terminal: realized_pnl * 10
intermediate: unrealized_change + time_penalty + spread_cost + sharpe_component
```

**Hyperliquid reward (adds perps costs):**
```
terminal: realized_pnl * 10
intermediate: unrealized_change - funding_cost - commission_cost + time_penalty + sharpe_component - leverage_penalty
```

**Rule:** If the market has ongoing holding costs (funding, borrow rates), they MUST be in the reward function.

### 6. Strategy Evaluation Before Training
Don't train the RL agent until individual strategies are validated.

**Recommended order:**
1. Implement indicator library (RSI, ADX, ATR, EMA, Keltner, Bollinger, SuperTrend)
2. Backtest individual strategies with full cost modeling
3. Add regime detection meta-layer
4. THEN train the TDQN on combined strategy signals

**Perps strategies to evaluate (from Minara AI):**
- Strategy 2: Volatility Breakout (Keltner Channels) — best risk management
- Strategy 3: SuperTrend AI Adaptive — most robust (10+ year backtest)
- Strategy 1: RSI Mean Reversion — needs regime filter + dynamic thresholds
- Strategy 4: BB Short — SKIP unless rebuilt with stop loss + commission

### 7. Monitoring Adaptation
Port the monitor's metric categories, add market-specific sections.

**Polymarket monitor (4 sections):**
- TRADING: bankroll, exposure, win rate, PnL, Sharpe, fees
- DQN AGENT: experiences, epsilon, action distribution, model checkpoint
- RISK: daily PnL vs limit, rejected trades, risk events
- MARKETS: top markets, avg entry edge, feature vectors

**Hyperliquid additions:**
- TRADING: funding paid tracking, Long/Short mix, leverage avg, margin ratio
- DQN: 12 actions instead of 10, N/A resolution-based (perps don't resolve)
- RISK: daily tier display, Layer 0 leverage metrics, short exposure cap, funding alerts
- MARKETS: per-asset breakdown, regime display (TRENDING/VOLATILE/RANGING), active strategy, funding rates

## Project Structure Template
```
{exchange}-bot/
├── config/settings.py          # Pydantic settings with exchange-specific configs
├── data/
│   ├── {exchange}_client.py    # Async API client
│   ├── feature_engine.py       # State vector computation
│   ├── commission_model.py     # Fee + slippage + funding calculator
│   └── indicators/technical.py # Pure Python indicator library
├── models/tdqn_network.py      # DQN adapted for new dims
├── strategy/
│   ├── tdqn_agent.py           # Agent with adapted reward
│   ├── replay_buffer.py        # Experience replay
│   ├── kelly_calculator.py     # Fee-adjusted Kelly sizing
│   └── trend_filter.py         # Entry gating (short guard for perps)
├── risk/
│   ├── risk_manager.py         # Multi-layer orchestrator
│   ├── leverage_guard.py       # Layer 0 (if leveraged market)
│   ├── position_limits.py      # Layer 1
│   └── circuit_breakers.py     # Layer 3
├── execution/
│   ├── trade_executor.py       # Trade orchestration
│   ├── order_router.py         # Paper/live routing
│   └── position_manager.py     # Position tracking + TP/SL
├── backtest/                   # Vectorized + event-driven backtesters
├── scripts/
│   └── collect_data.py         # Historical data collection
└── monitoring/                 # Cron report scripts
```

## Pitfalls
- **Don't copy state vector dimensions blindly** — redesign for the market type
- **Never skip commission modeling** — it's the #1 source of misleading backtests
- **Short-only in crypto is inherently dangerous** — always require trend confirmation + stop loss
- **Funding rates accumulate** — a 0.01%/hr rate = 87.6% annual cost, can destroy edge
- **Backtest only from the right time** — short samples (like "since Jan 2025") inflate APR
- **Walk-forward validation is mandatory** — train on first 70%, test on last 30%
- **Monte Carlo the trade order** — randomize 1000x to check if results depend on sequence

## Bug Patterns Found During Replication (Hyperliquid build)

### 1. ADX Off-By-One in Wilder's Smoothing
Pure Python ADX implementations with Wilder's smoothing are prone to returning `len(input) + 1` elements. The initial NaN padding must be `(period * 2 - 1)`, not `(period * 2)`. Test ALL indicator lengths against input length explicitly.

### 2. Neural Network Save/Load — Eval Mode Required
PyTorch `Dropout` is stochastic in `train()` mode. When testing save/load equivalence:
```python
net.eval()
loaded.eval()
with torch.no_grad():
    out1 = net(state)
    out2 = loaded(state)
assert torch.allclose(out1, out2, atol=1e-5)
```
Without eval mode, outputs will differ even with identical weights.

### 3. Walk-Forward Signal Function — Double-Slicing Bug
When walk-forward validation passes pre-sliced data to the backtest engine, and the engine also slices for warmup, the signal_fn receives data that's too small for indicators. Fix: pass full window data to engine, use `warmup_bars` for the split, and have the signal_fn reference the ORIGINAL (unsliced) data for indicator computation:
```python
def _make_signal_fn(win_start_idx):
    def _sig(closes_window, highs_window, lows_window, volumes_window, i):
        orig_i = win_start_idx + i
        start = max(0, orig_i - 250)  # Use full history
        return signal_fn(closes[start:orig_i+1], ...)
    return _sig
```

### 4. Placeholder Detection in Code Audit
Always grep for `placeholder`, `TODO`, `FIXME`, `XXX`, `HACK` in new code before declaring it complete. The funding_rate_ma feature was a placeholder that slipped through initial implementation.

### 5. Strategy Selectivity Verification
Test strategies with random walk data — if they generate many signals on pure noise, the filters are too loose. Correct behavior: very few signals on random data, more on trending data. Verify this explicitly.

## GEPA / Genetic Algorithm Best Practices (critical — don't repeat this mistake)

The Polymarket GEPA used pop=8, gen=3 (24 evaluations) for 26 parameters. When compared against GA literature, this was **essentially random search**. Always verify GA designs against best practices BEFORE implementing.

### Population & Generations (for noisy financial fitness)
- **Rule of thumb:** pop_size ≥ 20 × n_dimensions for noisy optimization
- **For 26 parameters:** pop=50, gen=15 minimum (750 evaluations)
- **Polymarket's pop=8, gen=3 was 30× too small** — don't replicate this mistake

### Mutation Operators
- ❌ Uniform random (weakest — no landscape info)
- ✅ Gaussian with adaptive sigma: `sigma = 0.1 * (upper - lower)`, self-adapt via log-normal update
- Rate: `1/n` per gene (each gene has independent mutation probability)

### Crossover
- ❌ None (can't mix parent genes)
- ✅ Simulated Binary Crossover (SBX): eta=2, probability=0.9
- Essential for continuous parameter optimization — uniform mutation alone is insufficient

### Selection
- Tournament size 3-5 (larger = more pressure)
- Elitism: top 5 preserved unchanged
- (mu + lambda) selection: parents + offspring compete

### Noise Handling (financial data is extremely noisy)
- **Resampling:** Evaluate each individual on 3 different time windows (e.g., 3 × 30-day windows)
- Use mean fitness across windows, penalize high variance
- **Re-evaluation:** Re-evaluate top-5 on held-out test periods before final selection
- Reference: Jin & Branke (2005), IEEE Trans. Evolutionary Computation

### Overfitting Prevention
- Walk-forward: 70% train / 15% val / 15% test within each window
- Holdout: Reserve final 20% of data completely unseen during GA
- Parsimony pressure: `fitness *= (1 - 0.01 * num_active_genes / total_genes)`
- Cross-generation check: every 5 gens, evaluate best on held-out set. Stop if diverges.

### Diversity Maintenance
- Fitness sharing: penalize individuals within `sigma_share=0.1` normalized distance
- With small populations (pop<20), convergence is near-instant — sharing is essential

### Fitness Function
- ❌ Raw weighted sum with unnormalized components
- ✅ Z-score normalize each component across population BEFORE weighting
- Add stability score (inverse of variance across windows)
- Soft constraint penalties: `fitness *= 0.5` for threshold violations

### Data Requirements — DON'T OVER-GATE
- **TDQN daily training:** Starts immediately with enough experiences (~1000). Same as any bot.
- **GEPA weekly evolution:** Runs with whatever data exists. 15+ trades minimum. Window count auto-adjusts.
- **DO NOT set artificial 90-day gates.** The simulator falls back to single-window when data is insufficient. Use what you have.

### References
- Jin & Branke (2005) — noise handling survey
- Hansen & Ostermeier (2001) — adaptive mutation (CMA-ES)
- Deb et al. (2002) — NSGA-II multi-objective
- de Prado (2018) — walk-forward + purged CV
- arXiv:1504.08168 — GP overfitting: diversity + parsimony

## GEPA ↔ TDQN Relationship
They are independent systems that don't conflict:
- **TDQN** (daily): Trains the neural network on experience replay. Decides WHAT to trade.
- **GEPA** (weekly): Evolves risk/sizing/filtering config. Decides HOW MUCH and WHEN TO FILTER.
- TDQN produces actions; GEPA-optimized config gates those actions through risk layers.
- Neither modifies the other's output.

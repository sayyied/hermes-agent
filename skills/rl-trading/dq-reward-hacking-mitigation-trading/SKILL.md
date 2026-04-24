---
name: dq-reward-hacking-mitigation
description: Systematic methodology for diagnosing and fixing DQN reward hacking in trading bots — addresses extreme-price bias, asymmetric payoffs, and stale training data
---

# Skill: DQN Reward Hacking Mitigation for Trading Bots

**Domain**: Reinforcement Learning for algorithmic trading, specifically DQN-based agents in prediction market environments

**Problem**: DQN agent learns to propose extreme-price markets (near 0 or 1) due to positive skew in historical data, where rare huge wins create Q-value bias. After tightening filters (e.g., `price_filter_min=0.08`), these actions become unexecutable but still dominate the policy.

**Research Basis**: Reward hacking affects 21.3% of RL episodes (Shihab et al. 2025). Mitigation techniques reduce hacking by 32-54% while preserving performance.

---

## Methodology

### Preconditions: Verify Environment Stability

Before diagnosing DQN reward hacking, ensure the bot's execution environment is sound. Common co-occurring issues mask as DQN problems:

1. **Closed market 404s**: Gamma API may return closed/empty-token markets that cause CLOB API 404s and silent trade failures. Fix: Skip `closed=True` and empty `clobTokenIds` in `get_active_markets()`.
2. **Circuit breaker integrity**: Verify the trade-count circuit breaker is not leaking (check for acquire/release bugs). Leaks cause runaway losses before halt.
3. **Category filter validity**: Check that excluded-category markets were NOT being traded during the claimed "profitable" period. If they were, the filter was always broken and the profitable baseline is suspect.
4. **Stop-loss execution**: Verify stop-loss code actually fires (check logic path and exit_price persistence).

### Phase 1: Diagnosis
1. **Analyze historical trade distribution**: Query DB for price histogram of past trades
   ```sql
   SELECT side, price, pnl FROM trades WHERE price IS NOT NULL
   ```
   Look for clusters near 0.0 and 1.0 (extremes). >100 trades <0.08 indicates biased dataset.

2. **Inspect terminal reward distribution**: Check `experiences` table for skewed rewards
   - If rewards >2.0 common, outliers will dominate Q-learning

3. **Verify filter alignment**: Confirm current risk filters match training data regime
   - Mismatch = agent proposes filtered-out markets

4. **Check feature space**: Ensure state vector includes signals distinguishing extreme vs mid-range prices
   - Missing feature = network can't learn to avoid extremes

### Phase 2: Mitigation (apply in order)

#### A. Add Extremeness Feature
**File**: `data/feature_engine.py`

Add to `MarketFeatures` dataclass:
```python
min_prob: float  # min(price_yes, price_no) — near-zero means near-certain
```

Update `to_array()` to include as 3rd feature (index 3, shifting subsequent features):
```python
return np.array([
    self.price_yes,
    self.price_no,
    self.spread,
    self.min_prob,  # NEW
    self.volume_24h,
    ...
])
```

In `calculate_state_vector()`: set `features.min_prob = min(market.price_yes, market.price_no)`

Update `STATE_DIM` from 15→16 and `config/settings.py` `DQNConfig.state_dim` accordingly.

Also update training simulator (`train.py`):
- Add `min_prob` to simulated state dict in `_run_episode`
- Include in `_state_to_array()` at matching index

#### B. Clip Terminal Rewards
**File**: `execution/trade_executor.py` in `_close_position()`

Replace:
```python
terminal_reward = float(realized_pnl / position_size) if position_size > 0 else 0.0
```
With:
```python
raw_reward = float(realized_pnl / position_size) if position_size > 0 else 0.0
terminal_reward = float(np.clip(raw_reward, -2.0, 2.0))
```

Rationale: Caps asymmetric lottery payoffs that bias Q-values. ±2.0 = 200% return still meaningful.

#### C. Purge Replay Buffer
**SQL**: `DELETE FROM experiences`

Remove all historical experiences that taught the "lottery ticket" policy. Agent will relearn from fresh data under new filters.

#### D. Negative Experience on Rejection
**File**: `execution/trade_executor.py` in `evaluate_and_trade()`

Replace early return on `if not assessment.allowed:` with:
```python
if not assessment.allowed:
    logger.info(...)
    # Store negative reward to teach agent this action is invalid
    penalty = -1.0
    await self.db.save_experience(
        market_id=market.id,
        state=state_vector,
        action=action,
        reward=penalty,
        next_state=state_vector,
        done=False
    )
    return None
```

This gives dense learning signal that filtered actions are bad, rather than no feedback.

#### E. Reset Model Checkpoints
Move old `.pt` files to backup directory. Bot will initialize fresh random network on next restart, ensuring clean slate matching new state_dim.

---

## Deployment Order

1. **Apply code patches** (A, B, D) before restart
2. **Purge experiences** (C) via SQL
3. **Archive old checkpoints** (E)
4. **Restart bot** — loads fresh random network with new state_dim
5. **Let experience accumulate** for 24-48 hours (no immediate retrain needed — live experience fills buffer)
6. **Nightly retrain cron** will then train on clean filtered data

**Verification**:
- Check startup log: no state_dim mismatch errors
- Monitor trades: should see occasional trades in 0.25-0.75 range after ~100-200 experiences
- Histogram of selected prices should shift left (from extremes) toward center
- `experiences` table grows with negative rewards on filtered actions

---

## Pitfalls & Gotchas

- **State dimension mismatch**: Must update both `feature_engine.py` and `config/settings.py` + training simulator, or agent load will fail
- **Import ordering**: In `trade_executor.py`, ensure `import numpy as np` is present
- **Buffer purge is irreversible**: Backup first if you want to keep old data
- **Negative experience penalty**: -1.0 may be too strong; tune based on action distribution
- **Epsilon**: With fresh network, exploration (epsilon=1.0) will be high initially — expect many random trades that get filtered; this is okay for data collection
- **Reward clipping**: ±2.0 chosen empirically; adjust if terminal PnL% routinely exceeds 200%

---

## Expected Outcome

Within 24-48 hours and ~500 new experiences:
- DQN policy shifts from extreme-price proposals to mid-range tradeable markets
- Trade execution rate increases (fewer rejections)
- Historical profit patterns recover (crypto-focused, 0.25-0.75 price range)

If after 48h no trades execute, consider temporarily lowering `price_filter_min` to 0.05-0.06 to bootstrap, then retighten once model adapts.\n\n---\n\n## Real-World Case Study (2026-04-22)\n\n**Session findings**: Polymarket bot trading only crypto/geopolitics was losing despite filter config appearing correct. Diagnosis revealed:\n- Historical training data contained 517 YES trades <0.08 and 64 NO trades <0.08 from era before strict price filter\n- These extreme-price \"lottery tickets\" had asymmetric payoff: capped -100% loss, uncapped >1000% gains → positive skew in terminal rewards → DQN biased toward extremes\n- Tightened `price_filter_min=0.08` made these actions unexecutable, but model kept proposing them\n- Replay buffer full of old filtered-now-invalid experiences perpetuated the bias\n\n**Mitigation applied** (in order):\n1. Added `min_prob` feature (min(price_yes,price_no)) to state vector — explicit extremeness signal\n2. Clipped terminal rewards to [-2.0, 2.0] — caps outlier impact\n3. Purged 2139 stale experiences — forced relearn on fresh filtered data\n4. Added rejection penalties (-1.0) for filtered actions — dense learning signal\n5. Reset model checkpoint — fresh random network matching new state_dim=16\n\n**Simultaneous fixes** (environment stability):\n- Fixed closed-market 404s by skipping `closed=True` and empty `clobTokenIds` in market fetch\n- Restored circuit breaker to DB-count-based logic (no acquire/release leak)  \n- Verified opposite-side guard active\n- Confirmed `price_filter_min=0.08` (sentinel had auto-relaxed to 0.03 but config on disk was 0.08)\n\n**Result after 49 initial experiences**: Bot collecting clean data with zero 404s, zero opposite-side entries, circuit breaker at configured 300-cap. Model awaiting nightly retrain to absorb new state space and reward structure.\n\n**Key insight**: DQN reward hacking often co-occurs with environment bugs. Always verify API integrity, circuit breakers, and filter validity before model tuning. A \"broken bot\" may have multiple independent failure modes.

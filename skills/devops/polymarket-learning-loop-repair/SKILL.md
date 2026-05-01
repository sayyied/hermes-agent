---
name: polymarket-learning-loop-repair
description: Repair and verify the Polymarket DQN bot learning loop when performance is poor, terminal/resolution experiences are sparse, or training is dominated by rejection penalties.
---

# Polymarket DQN Learning Loop Repair

Use this when the Polymarket bot report shows poor performance, `Resolution-based: 0` or very low terminal experience count, reward stuck near -1, excessive rejected actions, or training silently falls back away from real saved data.

## Diagnostic workflow

1. Inspect the monitor report for:
   - `Resolution-based` terminal experience count.
   - Avg/recent reward near -1.
   - Top action skew, especially pathological low-price `Max Yes` / `Med No` dominance.
   - High rejection count.
   - Whether recent trades/markets are visible in report.

2. Query the trading DB to classify experience composition:
   - Count terminal/outcome experiences (`done=1`).
   - Count rejection penalty experiences.
   - Count positive entry/proxy experiences.
   - Break down recent closed positions by side and entry-price band.

3. Check retraining health:
   - Verify nightly retrain cron/systemd job is enabled and has recent success.
   - Run the retrain manually if the scheduled trainer is down.
   - Inspect training logs for fallback messages such as missing state keys (`min_prob`) or real-data training failure.

## Known failure modes and fixes

### 1. Rejections dominate replay

Symptom: tens of thousands of rejection experiences and only a handful of terminal experiences.

Fix:
- Downsample stored rejection penalties in live execution, e.g. keep only ~5%.
- Add a balanced DB sampler for training that targets terminal examples and caps rejection penalties.
- Log the sampled terminal/rejection composition during training.

### 2. Terminal close feedback trains the wrong action

Symptom: resolution feedback stores placeholder `action=0` or HOLD for every close.

Fix:
- Store `entry_state` and `entry_action` in position metadata when opening positions.
- On close/resolution/stop-loss/stale/not-found paths, create terminal experience using the original entry action, not a placeholder.

### 3. YES/NO resolution payout is wrong

Correct side-contract payout:

```python
if yes_wins:
    yes_payout = 1.0
    no_payout = 0.0
else:
    yes_payout = 0.0
    no_payout = 1.0
```

A winning NO contract pays 1.0 for the NO side, not 0.0.

### 4. Paper NO orders fill at YES price

Symptom: `TradeExecutor` passes `market.price_yes` into paper order routing for both YES and NO buys.

Fix:
- YES actions should use `market.price_yes`.
- NO actions should use `market.price_no`.
- Entry price affects realized PnL and therefore learning labels.

### 5. Historical closed trades not used for learning

Fix:
- Add an idempotent backfill script that creates one terminal experience per closed position.
- Track processed positions in an `experience_backfills` table or equivalent.
- Run this backfill before every retrain from `scripts/retrain.sh`.

### 6. Saved-data training crashes on missing state fields

Symptom: logs show real-data training failed, e.g. `KeyError: 'min_prob'`, then falls back to simulation.

Fix:
- Make trainer state conversion use safe neutral defaults for missing keys.
- Skip malformed DB experiences safely and log counts.

## Implementation checklist

- `main.py`
  - Add/verify correct side-contract resolution payout.
  - Add a close-experience storage helper that records terminal feedback for the original entry action.
  - Wire all close paths: resolved, force-stale, force-not-found, stop-loss.

- `execution/trade_executor.py`
  - Save `entry_state` and `entry_action` in position metadata on open.
  - Use correct side price for YES vs NO.
  - Downsample rejection penalties.
  - Avoid saving agent-close experiences with `state=None`.

- `execution/position_manager.py`
  - Position supports metadata.
  - `open_position` accepts metadata and persists it.
  - `get_open_positions` restores metadata from JSON.

- `utils/database.py`
  - Add/verify `get_training_experiences()`.
  - Balanced sampler prioritizes terminal labels and caps rejection penalties.

- `train.py`
  - Use balanced DB sampler.
  - Log terminal/rejection composition.
  - Handle missing state fields with defaults.
  - Skip malformed examples safely.

- `scripts/backfill_terminal_experiences.py`
  - Create idempotent terminal experiences from closed positions.
  - Track processed positions.

- `scripts/retrain.sh`
  - Run terminal backfill before training.

- Monitor/report:
  - Show recent trades: action, side, size, entry/exit, PnL, market question.
  - Show top markets over a recent window, not only all-time.
  - Count resolution-based experiences via `done=1`.
  - Use UTC consistently in timestamps/date filters.

## Verification

Run at minimum:

```bash
python -m compileall main.py train.py utils execution strategy
python scripts/backfill_terminal_experiences.py
bash scripts/retrain.sh
systemctl status polymarket-bot --no-pager
python scripts/monitor.py
```

Also run focused tests or smoke checks for:
- YES/NO payout correctness.
- Close-experience creation uses original entry action.
- Balanced sampler includes terminal examples and limits rejection penalties.
- Training from saved data does not fall back to simulation.
- Bot restarts and remains active.
- Report includes recent trades and market names.

## Operational notes

- If entry-price bands show severe losses below a threshold, tighten `risk.price_filter_min` and also update any sentinel/safety envelope so it does not auto-loosen the value.
- After repair, old historical action distribution may remain skewed until enough new experiences accumulate.
- Prefer conservative behavior until post-fix terminal experiences and realized PnL confirm improvement.

---
name: hyperliquid-bot-remediation-recovery
description: Remediate Hyperliquid DQN bot drawdowns, quarantine unsafe training, and restart in paper recovery mode for clean fee-adjusted data collection.
---

# Hyperliquid Bot Remediation + Recovery Mode

Use when the Hyperliquid DQN bot suffers a drawdown, win-rate collapse, churn, action concentration, misleading monitor output, or unsafe retraining risk.

## Goals

- Stop trading damage immediately.
- Verify true net performance including fees.
- Fix risk brakes before restarting.
- Prevent polluted retraining.
- Collect clean `fee_adjusted_v2` terminal experiences in small paper recovery mode.

## Immediate quarantine

1. Stop bot service:
   ```bash
   systemctl stop hyperliquid-bot || true
   systemctl is-active hyperliquid-bot || true
   ```
2. Pause retraining/evolution crons rather than deleting them:
   ```bash
   crontab -l > /tmp/hyper_cron.bak
   crontab -l | sed '/hyperliquid.*train/s/^/# PAUSED_QUARANTINE /' | crontab -
   crontab -l | sed '/hyperliquid.*evolution/s/^/# PAUSED_QUARANTINE /' | crontab -
   ```
3. Leave monitor cron active so state remains visible.

## Diagnose from DB, code, and logs

Check true damage, not only report summaries. The active DB is normally `data/trading_bot.db`. Fee attribution must be scoped by position id **plus symbol and timestamp window** because historical trade rows can share reused `position_id` values.

```bash
sqlite3 data/trading_bot.db "
WITH fee_matches AS (
  SELECT p.id AS position_id, SUM(t.fees) AS fees
  FROM positions p
  LEFT JOIN trades t
    ON t.position_id = p.id
   AND t.symbol = p.symbol
   AND t.timestamp BETWEEN p.entry_time - 1000 AND COALESCE(p.exit_time, p.entry_time) + 1000
  GROUP BY p.id
)
select p.strategy, count(*),
       sum(p.realized_pnl) as gross,
       sum(coalesce(f.fees,0)) as fees,
       sum(p.realized_pnl)-sum(coalesce(f.fees,0)) as net
from positions p
left join fee_matches f on f.position_id = p.id
where p.status in ('CLOSED','STOPPED')
group by p.strategy;"
```

Useful breakdowns:

```bash
sqlite3 data/hyperliquid_bot.db "
select exit_reason, count(*),
       avg(case when realized_pnl-fees>0 then 1.0 else 0 end) as net_wr,
       sum(realized_pnl)-sum(fees) as net
from positions
where status in ('CLOSED','STOPPED')
group by exit_reason
order by net asc;"
```

```bash
sqlite3 data/hyperliquid_bot.db "
select action, count(*) from experiences group by action order by count(*) desc;"
```

## Required code fixes

### Risk manager

- If Kelly/raw edge is invalid, zero, negative, NaN, or below minimum edge: reject the trade. Do not fall back to the agent's proposed size.
- Circuit breakers must include realized daily net PnL after fees, not only open unrealized losses.
- Production caller should pass `daily_pnl` into risk validation.

### Accounting / monitor

- Bankroll and total PnL should use net PnL: `sum(realized_pnl) - sum(fees)`.
- Still display gross PnL and fees separately for transparency.
- Per-symbol and per-strategy tables should be net-aware.
- Win rate and profit factor should preferably use net after fees.

### Learning loop

- Store terminal experiences for every terminal exit type, especially `agent_reverse`, `agent_close`, `time_stop`, TP/SL/native exits.
- Include fee drag in terminal rewards.
- Mark new fixed rewards with `reward_version='fee_adjusted_v2'` metadata.
- Ensure experience inserts commit reliably.

### Sentinel

Sentinel must fail loudly on strategy health, not just checkpoint freshness:

- service inactive/failed
- net PnL below threshold
- profit factor too low
- DQN win rate too low
- DQN net PnL negative beyond threshold
- `agent_reverse` dominating exits
- action concentration
- recent reward negative
- DB open positions while service stopped
- stale model

### Training quarantine

`train.py` should refuse to save/deploy by default when data gates fail:

- negative recent reward
- insufficient `fee_adjusted_v2` terminal rewards
- low terminal transition ratio
- action concentration / collapsed policy

It should exit non-zero, e.g. code 2, on quarantine.

## Mark stale paper positions

Before restart, close stale paper-only DB positions safely if the service was stopped and the open position is not real exchange exposure.

Example:

```sql
update positions
set status='STOPPED',
    exit_price=entry_price,
    realized_pnl=0,
    unrealized_pnl=0,
    exit_reason='manual_stale_paper_quarantine',
    closed_at=datetime('now'),
    metadata=json_set(coalesce(metadata,'{}'),
      '$.original_status','OPEN',
      '$.quarantine_note','manual stale paper quarantine before recovery restart')
where status='OPEN';
```

Verify:

```bash
sqlite3 data/hyperliquid_bot.db "select status,count(*) from positions group by status;"
```

## Recovery mode design

Use this for paper-only clean data collection after remediation.

Recommended settings:

- `recovery_mode: true`
- `recovery_max_position_usdc: 100`
- `recovery_daily_loss_limit_usdc: 50`
- disable increase actions
- disable reverse/reopen churn
- enforce minimum hold before `agent_close`, e.g. 6 bars
- keep TP/SL/trailing/time-stop active
- use forward-looking bootstrap stats for Kelly in recovery mode if polluted history would block all trades, but keep hard small-size cap and daily loss halt

Expected log signatures:

- `RECOVERY MODE ACTIVE`
- `RECOVERY BLOCK ... increase action disabled`
- risk rejections when daily recovery loss is hit

## Position ID Reuse/Data Corruption Pitfall (fixed 2026-04-25)

`PositionManager` previously initialized `_next_id = 1` and only advanced it while reloading OPEN rows. If the DB had no open rows, a restart opened new positions at IDs 1, 2, ... and `_persist()` used `INSERT OR REPLACE`, overwriting historical CLOSED positions. This also caused fee attribution contamination because `trades.position_id` values collided across eras.

Required invariant:
```python
row = db.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM positions").fetchone()
_next_id = int(row["max_id"] or 0) + 1
```
Run this before any new `open_position()`. Add/keep a regression test that seeds a CLOSED row at id 354 and verifies the next open is id 355.

If the bug has already created OPEN rows with low reused IDs, stop the service, back up the DB, remap those OPEN rows to fresh IDs above `MAX(id)`, update matching current-session trades by `old_id + symbol + timestamp window`, then restart so the in-memory position manager reloads non-colliding IDs.

## Recovery Churn Hardening (verified 2026-04-25)

When recovery mode still produces net-losing clean samples, add execution-side safeguards before any further data collection:

- Add an action mask to `TDQNAgent.select_action()` so epsilon/random exploration can only choose executable actions.
- In `main.py`, build masks from position state:
  - flat: allow HOLD + entry actions only
  - positioned: allow HOLD/SET_STOP, allow CLOSE/DECREASE only after `recovery_min_hold_bars`
  - recovery with `recovery_disable_increase`: mask INCREASE actions
  - recovery with `recovery_disable_reverse`: mask entry/reverse actions while positioned
- In recovery mode, call `select_action(..., training=False, action_mask=..., min_advantage_over_hold=...)` so the active paper bot does not perform 30% random deployment actions.
- Use a no-trade Q margin over HOLD based on reward scale: roughly `2 * taker_fee + slippage_buffer`.
- Block `DECREASE` with the same min-hold guard as `CLOSE`; otherwise partial-close churn bypasses the recovery hold rule.
- Fix n-step DQN targets to bootstrap with `gamma ** n_step`, not one-step gamma.
- Fix PER new-sample priorities so values already in tree-priority space are not alpha-scaled twice.
- Do not save deployment checkpoints with epsilon reset to 0.3; use conservative epsilon (e.g. <=0.05) or deterministic execution.

Tests to add/maintain: action mask constrains epsilon-random actions, Q margin maps low-edge trades to HOLD, recovery mask blocks CLOSE/DECREASE/INCREASE/reverse before min hold, PER priority is not double-alpha-scaled.

## Clean-data retraining criteria

Do not resume cron retraining by wall-clock time. Use data gates.

Minimum before retraining:

- at least 100 new `fee_adjusted_v2` terminal experiences

Better:

- 200–300 clean terminal experiences

Quality gates:

- recent average reward non-negative or clearly improving
- no single action >45–50% of recent actions
- `agent_reverse` <25–30% of exits, ideally near zero in recovery
- net profit factor >0.8 before exploratory retrain, >1.0 before trusting it
- DQN net WR at least ~40% in clean window
- terminal transition ratio >=30%
- all new terminal samples have `reward_version='fee_adjusted_v2'`

## Verification

Run after patching:

```bash
python3 -m compileall -q .
pytest -q
python3 train.py --steps 1 --quiet ; echo $?
python3 scripts/hyperliquid_cron_report.py
systemctl restart hyperliquid-bot
systemctl is-active hyperliquid-bot
journalctl -u hyperliquid-bot -n 100 --no-pager
```

Expected:

- tests pass
- train smoke test quarantines if gates fail
- monitor shows net PnL/gross/fees distinctly
- sentinel flags real health failures
- paper service starts with recovery guardrails
- retrain/evolution crons remain paused

## Pitfalls

- Do not restart normal mode immediately after a bad DQN policy collapse.
- Do not use gross PnL as bankroll.
- Do not allow invalid Kelly to fall back to proposed DQN size.
- Do not retrain on polluted data without reward-version tagging/filtering.
- PAPER Hyperliquid leverage in this project may be only risk/margin sizing logic; before LIVE mode, verify/set exchange-side leverage separately.

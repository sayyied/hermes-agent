---
name: trading-bot-dqn-deployment
description: Deploy and verify updated DQN trading bot with feature changes, reward modifications, and configuration updates. Includes production readiness checklist, live log verification, and recovery from common deployment failures.
triggers:
  - "deploy dqn"
  - "restart bot with new features"
  - "verify bot changes"
  - "dq n model update"
  - "trading bot deployment"
  - "circuit breaker fix deployed"
---

# DQN Trading Bot — Production Deployment & Verification

**Use this skill when:** Deploying updated DQN model weights, reward functions, feature pipelines, or configuration changes to a live trading bot. This is a production deployment pattern with safety guardrails and live verification.

## Prerequisites
- Code changes committed and working in local dev/test environment
- Target bot is running as systemd service or background process
- Access to logs directory and database
- Configuration files (`config.yaml`, `settings.py`) updated

## Phase 1 — Pre-Deployment Verification

1. **Compile check** — verify all modified Python files parse
   ```bash
   python -m py_compile feature_engine.py settings.py train.py trade_executor.py
   ```

2. **Clear Python bytecode cache** — prevent stale .pyc poisoning
   ```bash
   find /path/to/bot -name "*.pyc" -delete
   find /path/to/bot -name "__pycache__" -type d -exec rm -r {} +
   ```

3. **Verify config consistency** — cross-check state_dim values
   - `config.yaml`: `dqn.state_dim: 16`
   - `settings.py`: `STATE_DIM = 16`
   - `train.py`: state vector initialization must match
   - `agent.py` / `network.py`: first layer weight shape must match

4. **Validate feature pipeline** — ensure new features don't break
   ```python
   # Quick smoke test
   from feature_engine import MarketFeatures
   mf = MarketFeatures(market_data={}, min_prob=0.0)
   state = mf.build_state()  # should not raise
   assert len(state) == expected_dim
   ```

## Phase 2 — Safe Restart Sequence

**Why this order:** Systemd may hold file descriptors or DB locks; kill manually first to avoid race conditions.

1. **Force-kill all running bot processes** (not just systemd stop)
   ```bash
   pkill -f main.py  # or your bot's entry point
   sleep 3
   ```

2. **Reload systemd daemon** to clear cached state
   ```bash
   systemctl daemon-reload
   ```

3. **Start fresh via systemd** (preferred) OR manual run for observation
   ```bash
   # Production: systemd
   systemctl start polymarket-bot
   
   # Debug: manual observation
   python main.py 2>&1 | tee /tmp/bot.log
   ```

4. **Wait for agent initialization** (30-60s for model load)
   ```bash
   sleep 20
   ```

## Phase 3 — Live Verification in Logs

Tail the bot log and verify **in order**:

1. **Agent initialization**
   ```
   ✅ "TDQN Agent initialized" with correct state_dim
   ✅ No MarketFeatures missing parameter errors
   ```
   Check for: `"state_dim": 16, "event": "TDQN Agent initialized"`

2. **Experience buffer state**
   ```
   ✅ Old experiences purged = 0 or very low
   ✅ New experiences accumulating (non-zero count)
   ```

3. **Risk filter warnings** — ensure filter is active, not relaxed
   ```
   ❌ Avoid: "SENTINEL AUTO-APPLIED: risk.price_filter_min = 0.05 -> 0.03"
   ✅ Expected: no sentinel adjustments or aggressive filter relaxations
   ```

4. **Circuit breaker state** — should be active at configured limit
   ```
   ✅ "circuit_breaker: HALTED" at correct trade count (e.g., 300/300)
   ```

5. **Active trades count** — verify real positions vs phantom counts
   ```sql
   sqlite3 /path/to/data/trading_bot.db "SELECT COUNT(*) FROM positions WHERE status='OPEN';"
   ```
   Should match Telegram/monitor report.

## Phase 4 — Sentinel & Config Drift Check

**Critical:** Sentinel may auto-apply config changes that undo your deployment.

1. **Check recent sentinel actions** in logs:
   ```
   grep "SENTINEL" /path/to/logs/trading_bot.log | tail -20
   ```

2. **If sentinel modified config**, check if hot-reload includes your changes:
   - Some config keys (like `excluded_categories`) won't hot-reload
   - Full restart required for those keys to take effect

3. **Verify config on disk** still matches deployment intent:
   ```bash
   cat /path/to/config.yaml | grep -A5 "dqn:\|risk:\|circuit_breaker:"
   ```

## Phase 5 — Recovery from Common Failures

### Failure: `Failed to start ... Connection timed out`
**Cause:** Previous process still holding DB or network port
**Fix:**
```bash
pkill -9 -f main.py   # aggressive kill
sleep 2
systemctl daemon-reload
systemctl start polymarket-bot
```

### Failure: `state_dim` still wrong (e.g., 15 instead of 16)
**Cause:** Python bytecode cache poisoning or settings.py not imported
**Fix:**
```bash
# Step 1: clear ALL caches
find . -name "*.pyc" -delete; find . -name "__pycache__" -exec rm -r {} +

# Step 2: verify settings.py is actually imported
python -c "import sys; sys.path.insert(0, '.'); import settings; print(settings.STATE_DIM)"

# Step 3: restart with clean environment
systemctl restart polymarket-bot
```

### Failure: Sentinel keeps relaxing price filters
**Cause:** Sentinel risk manager sees many rejections and auto-relaxes thresholds
**Fix:**
1. Verify your deployed `price_filter_min` in config is correct
2. If sentinel overrides it, adjust sentinel thresholds or disable auto-relax
3. Check sentinel logs: `grep "price_filter" /path/to/sentinel.log`

## Phase 6 — Post-Deployment Monitoring

Once bot is running cleanly:

1. **Watch first 100 trades**:
   - Ensure no excluded categories (politics, sports) execute
   - Check trade prices are in 0.15-0.85 range (not near-certain)
   - Verify rejection penalties are collecting in experience buffer

2. **Monitor experience buffer growth**:
   ```sql
   -- Should see steady increase
   SELECT COUNT(*) FROM experiences WHERE timestamp > datetime('now', '-1 hour');
   ```

3. **Daily sanity check** at market close:
   - Win rate stable or improving (not crashing)
   - Sharpe ratio positive
   - Max drawdown within risk limits

## Decision Points During Deployment

| Observation | Action |
|-------------|--------|
| `state_dim` mismatch after restart | Purge cache + force kill all processes |
| Sentinel relaxed `price_filter_min` | Check sentinel config; consider disabling auto-adjust or recalibrating thresholds |
| Circuit breaker still leaks trades | Verify DB-level count check in code, not in-memory counter |
| Old trades (politics/sports) still in report | Those are pre-deployment; new trades should be clean |
| `MarketFeatures` errors about missing params | Verify feature_engine.py constructor signature matches usage |

## Expected Outcomes After Successful Deployment

- Agent initialized with correct `state_dim` and architecture
- Feature pipeline (including new features like `min_prob`) working without errors
- Sentinel not fighting your configuration
- Experience buffer accumulating clean data (rejections + actual trades)
- Circuit breaker tight at configured limit
- No excluded-category trades executing
- Price filter aggressive enough to block 0.001 / 0.999 markets

---

## Related Skills
- `trading-bot-regression-debug` — systematic debugging methodology
- `trading-bot-performance-audit` — post-deployment performance review
- `polymarket-bot-monitor` — monitoring and reporting

## Revision History
- v1.0 (2026-04-22): Initial capture after DQN deployment fixing race condition, state_dim mismatch, cache poisoning, sentinel drift

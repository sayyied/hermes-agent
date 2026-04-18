---
name: sentinel-config-hot-reload
description: Fix pattern for when a sentinel/monitor writes config changes but the running app never picks them up. Covers hot-reload wiring, parameter threading through call chains, and sentinel write verification.
category: devops
---

# Sentinel Config Hot-Reload Fix Pattern

## When to Use
When a monitoring system (sentinel) detects problems and writes config changes to YAML/JSON, but the running application loads settings **once at startup** and never re-reads them. Symptoms:
- Sentinel logs "Auto-applied" repeatedly with same values (no-op spam)
- Config file changes but behavior doesn't change
- DB `config_history` shows identical old→new entries every check interval

## Root Cause Architecture
```
Sentinel → writes config.yaml → ✅ file updated
App → Settings object created once at startup → ❌ never re-reads
```

## Fix: 4-Part Pattern

### Part 1: Config Change Detection (App Side)
Add file modification time tracking to detect when sentinel writes:

```python
# In app __init__
self.config_path = _resolve_config_path()
self._last_config_mtime = self.config_path.stat().st_mtime if self.config_path else 0.0

def _config_changed(self) -> bool:
    if not self.config_path or not self.config_path.exists():
        return False
    mtime = self.config_path.stat().st_mtime
    if mtime > self._last_config_mtime:
        self._last_config_mtime = mtime
        return True
    return False
```

Call at the start of each main loop iteration:
```python
if self._config_changed():
    await self.reload_config()
```

### Part 2: Config Reload with Propagation
Settings objects (especially Pydantic) are immutable snapshots. Reload must propagate to all components that hold config references:

```python
async def reload_config(self) -> None:
    try:
        new_settings = load_settings()
        self.settings = new_settings
        # Propagate to EVERY component that holds config refs
        if self.risk_manager:
            self.risk_manager.config = new_settings.risk
            self.risk_manager.position_limits.config = new_settings.risk
        logger.info("Config hot-reloaded", 
                    min_edge=new_settings.risk.min_edge_after_fees)
    except Exception as e:
        logger.error("Config hot-reload failed", error=str(e))
```

**Pitfall:** If you only update `self.settings` but not sub-components like `risk_manager.config`, they still hold stale values. Trace EVERY reference.

### Part 3: Sentinel Write Verification
After writing config, read it back and confirm:

```python
# Write
with open(config_path, "w") as f:
    yaml.dump(config, f)

# VERIFY: read back
with open(config_path) as f:
    verify = yaml.safe_load(f)
actual = navigate_to_key(verify, config_key)
if str(actual) != str(new_value):
    print(f"VERIFICATION FAILED: expected={new_value} actual={actual}")
    return False
```

### Part 4: No-Op Detection
Skip writes when value already matches — prevents config_history spam:

```python
if str(old_in_config) == str(new_value):
    print(f"No-op skipped: {key} already = {new_value}")
    return True
```

## Parameter Threading (Related Pattern)
When a sentinel fix requires passing data through a call chain that was never designed for it:

1. Add the parameter to the **innermost** function signature with a default
2. Thread it through **every intermediate** caller
3. Pass it from the **entry point** (where the data is available)

Example: `market_question` needed for position clustering but never passed:
```
TradeExecutor.evaluate_and_trade()  → has market.question
  → RiskManager.validate_trade()    → add market_question param
    → PositionLimits.check()        → add market_question param
      → _count_correlated_positions() → add market_question param
        → _get_market_cluster()     → already had market_question= param (never called with it!)
```

**Pitfall:** If ANY intermediate caller is missed, the data never reaches the destination. Trace the full chain with grep/AST.

## Verification Checklist
- [ ] Config file mtime changes are detected within 1 loop iteration
- [ ] ALL sub-components with config references are updated on reload
- [ ] Sentinel read-back confirms write succeeded
- [ ] No-op writes are skipped (check config_history for duplicate entries)
- [ ] Logger confirms new values in the app's reload log

## Common Pitfalls
1. **Pydantic models are immutable snapshots** — changing the YAML doesn't change the loaded object
2. **Missing propagation** — one stale component reference breaks the whole chain
3. **Race conditions** — sentinel writes while app is reading → use atomic write (write to tmp, rename)
4. **Type mismatches** — YAML `0.03` might load as float but sentinel writes string `"0.03"`

## Anti-Patterns Discovered in Production (Polymarket Bot, Apr 2026)

### Anti-Pattern A: "Hidden Default Outranks Config"
A function signature has a hardcoded default that matches the config's INITIAL value, but the caller never passes the config value — so the default is always used, even after the sentinel changes the config.

```python
# kelly_calculator.py — min_edge=0.015 is the ORIGINAL config default
def calculate(self, market_prob, our_prob, bankroll, max_position_pct=0.15, min_edge=0.015):
    if effective_edge <= min_edge:  # Always uses 0.015!
        return NO_EDGE

# risk_manager.py — calls without passing config value
kelly_result = self.kelly_calculator.calculate_for_action(
    action=action, market_prob=market_prob, our_prob=our_prob,
    bankroll=current_bankroll, max_position_pct=self.config.max_position_pct
    # ← min_edge not passed! Always uses default 0.015
)
```

**Diagnostic:** Grep for function signatures with default params that match config field names. Check if callers pass the config value or rely on the default.

### Anti-Pattern B: "Silent Fallback with Empty Default"
A function accepts a useful parameter but has an empty-string default. Callers never pass it, so the fallback path (using a hash/ID instead of text) silently misclassifies everything.

```python
# position_limits.py
def _get_market_cluster(self, market_id: str, market_question: str = "") -> str:
    text = (market_question or market_id).lower()  # Falls back to hash!
    # keyword matching fails → everything becomes "other" cluster

# Caller never passes market_question
cluster = self._get_market_cluster(market_id)  # market_question=""
```

**Diagnostic:** Grep for `param=""` or `param=None` defaults in functions that should receive meaningful data. Check if callers actually pass the value.

### Anti-Pattern C: "Dead Code in Execution Path"
A method exists (e.g., `check_time_stop()`) but is never called from any code path. The config it references (`auto_close_before_resolution_hours`) exists but is structurally unreachable.

```python
# risk_manager.py — method exists
async def check_time_stop(self, position, hours_to_resolution, current_edge):
    if hours_to_resolution <= 24 and current_edge < 0.05:
        return False  # close it
    return True

# main.py — never calls it!
async def _check_position_exits(self):
    for position in open_positions:
        # Only checks market.closed and stop_loss
        # Never calls check_time_stop()
```

**Diagnostic:** For each config field, grep for its usage. If a config is defined but only referenced in the Settings class and nowhere else, it's dead code. For methods, check if they're called anywhere.

### Anti-Pattern D: "Resolution Feedback Without Ground Truth"
DQN/ML system stores experiences but `done=True` is never set, or the reward doesn't reflect actual outcomes. The model can never learn from real results.

```python
# On trade entry: done=False (correct, trade is open)
await db.save_experience(..., reward=edge*10, done=False)

# On trade close: done=True but reward = realized_pnl (intermediate signal, not outcome)
await db.save_experience(..., reward=realized_pnl/size, done=True)

# MISSING: When market resolves (YES→1.0, NO→0.0), no experience stored
# The model never learns whether its prediction was actually right
```

**Diagnostic:** Check if `done=True` experiences have rewards reflecting actual ground-truth outcomes (0/1, win/loss) vs intermediate signals (price movement, edge).

## Full Diagnostic Checklist (6-Point Audit)

When sentinel changes don't seem to take effect:

1. **DB config_history** — Are the same old→new values repeating every interval? (no-op spam = changes not reaching runtime)
2. **Config load location** — Is `load_settings()` called once at startup or each iteration? (trace the init path)
3. **Call chain grep** — For each config field, grep for its usage beyond the Settings class. Is it passed to the function that needs it?
4. **Default param audit** — Compare function defaults against config defaults. Are they identical? If yes, the config value may be unreachable.
5. **Dead code check** — Are there methods/configs that exist but are never called?
6. **Feedback loop verification** — For ML systems, check that `done=True` experiences have ground-truth rewards, not just intermediate signals.

---
name: trading-bot-performance-audit
description: Rigorous performance audit methodology for trading bots — read every file, query real data, cross-reference config vs code vs outcomes, produce fix plan with exact references.
category: devops
---

# Trading Bot Performance Audit

## When to Use
- Bot is losing money despite positive win rate
- User asks to "analyze and report" on bot performance
- Need to identify root causes from monitor reports
- Planning fixes that require understanding the full system

## Methodology (MANDATORY — No Shortcuts)

### Step 1: Read EVERY Source File
Do NOT rely on subagent summaries or assumptions. Read every file in the project:
```python
import os
proj = "/path/to/project/"
for root, dirs, files in os.walk(proj):
    for f in files:
        if f.endswith('.py') and '__pycache__' not in root:
            print(os.path.join(root, f))
```
Then `read_file()` each one. No exceptions. The user will call you out if you miss things.

### Step 2: Query the Actual Database
Get ground truth from the trades/positions tables, not from monitor reports:
```sql
-- Exit reason distribution (most important query)
SELECT metadata FROM trades WHERE side='SELL' ORDER BY id DESC LIMIT 50;

-- Closed positions with PnL and % change
SELECT id, symbol, side, size_usdc, entry_price, exit_price, realized_pnl,
       (exit_price - entry_price) / entry_price * 100 as pct_change
FROM positions WHERE status='CLOSED' ORDER BY id;

-- By size bucket
SELECT size_usdc, COUNT(*), AVG(realized_pnl)
FROM positions WHERE status='CLOSED' GROUP BY size_usdc;

-- Hold times
SELECT AVG((exit_time - entry_time)/1000) FROM positions WHERE status='CLOSED';
```

### Step 3: Cross-Reference Config vs Code vs Outcomes
The critical step. Config values may differ from code defaults:
- Check `config.yaml` for overrides
- Check `config/settings.py` for defaults
- Check actual code for how values are USED (e.g., SL calculated as `4 * atr_val`, not from config)
- Check database for what ACTUALLY happened (e.g., all exits are time_stop, not TP/SL)

Document the chain: "Config says X → Code computes Y → Database shows Z → This means..."

### Step 4: Identify the Execution Path
Trace a single trade from entry to exit:
1. What triggers entry? (DQN action, strategy signal)
2. What determines size? (DQN SIZE_MAP, risk manager, Kelly)
3. What sets TP/SL? (config values, ATR calculation, strategy defaults)
4. What determines exit? (check_exits() priority order)
5. What gets recorded? (trades table, positions table, experiences table)

If any step is broken (e.g., CLOSE action is a `return` statement), document the exact file and line number.

### Step 5: Produce Fix Plan Document
Create a markdown doc in `docs/` with:
1. **Current State** — ground truth metrics from DB, not monitor report
2. **Root Cause** — exact mechanism, with file:line references
3. **Architecture Gaps** — code audit findings (broken actions, dead code, missing wiring)
4. **Fix Plan** — ordered by dependency, each fix specifies exact file, line, current code, new code
5. **Verification Checklist** — how to confirm each fix works
6. **Open Questions** — decisions the user needs to make

## Anti-Patterns (Things the User Will Call Out)

1. **Relying on subagent summaries** — Read the files yourself. Subagents miss things.
2. **Reporting config values without checking code** — Config might say `take_profit: 0.06` but code might calculate it differently.
3. **Claiming "X is broken" without tracing why** — Don't just say "TP never hits." Show: time_stop fires at 48 bars, TP requires 6% move, BTC doesn't move 6% in 48 bars, therefore TP unreachable.
4. **Missing that strategies exist but aren't wired** — Check imports in main.py. Files existing ≠ files being used.
5. **Creating plans without exact line numbers** — "Fix the time stop" is useless. "Change config.yaml line X from 48 to 12" is useful.

## Quality Standard
The user expects: every claim backed by file:line reference, every metric from actual DB query, every fix with before/after code. If you can't point to the exact line, you haven't done the work.

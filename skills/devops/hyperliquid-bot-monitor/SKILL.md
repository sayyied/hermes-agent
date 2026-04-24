---
name: hyperliquid-bot-monitor
description: Run the Hyperliquid DQN trading bot monitor and deliver reports. Documents DB schema, known column mismatches, and fallback queries.
category: devops
tags: [trading, hyperliquid, dqn, sqlite, monitor]
---

# Hyperliquid Bot Monitor

## Overview
Monitors the Hyperliquid DQN trading bot. Queries SQLite DB at `~/.hermes/projects/hyperliquid-bot/data/trading_bot.db`.

## Running the Script

```bash
python3 ~/.hermes/projects/hyperliquid-bot/scripts/hyperliquid_cron_report.py
```

The cron report script runs both `monitor.py` (metrics) and a basic sentinel (model checkpoint age check).

To run the monitor alone:

```bash
python3 ~/.hermes/projects/hyperliquid-bot/scripts/monitor.py
```

## DB Schema (complete — verified 2026-04-17)

### trades
```sql
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    position_id INTEGER,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,        -- BUY or SELL
    size REAL NOT NULL,
    price REAL NOT NULL,
    fees REAL DEFAULT 0,
    funding REAL DEFAULT 0,
    timestamp INTEGER NOT NULL,
    order_type TEXT DEFAULT 'market',
    metadata TEXT,             -- JSON
    FOREIGN KEY (position_id) REFERENCES positions(id)
);
```

**CRITICAL:** The `trades` table does NOT have `size_usdc` or `realized_pnl` columns. These are `positions`-only fields.

### positions
```sql
CREATE TABLE positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,          -- LONG or SHORT
    size_usdc REAL NOT NULL,
    entry_price REAL NOT NULL,
    exit_price REAL,
    entry_time INTEGER NOT NULL,
    exit_time INTEGER,
    realized_pnl REAL DEFAULT 0,
    unrealized_pnl REAL DEFAULT 0,
    fees_paid REAL DEFAULT 0,
    funding_paid REAL DEFAULT 0,
    status TEXT DEFAULT 'OPEN',  -- OPEN, CLOSED, STOPPED
    strategy TEXT,
    metadata TEXT                -- JSON
);
```

### feature_vectors
```sql
CREATE TABLE feature_vectors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    timestamp INTEGER NOT NULL,
    features TEXT NOT NULL,      -- JSON array
    price REAL,
    regime TEXT,
    metadata TEXT                -- JSON
);
```

### risk_events
```sql
CREATE TABLE risk_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,      -- INFO, WARNING, CRITICAL
    description TEXT,
    timestamp INTEGER NOT NULL,
    metadata TEXT                -- JSON
);
```

## Column Mismatch Fixes (applied 2026-04-17)

### Bug: `monitor.py` references non-existent columns in `trades` table

The `get_market_metrics()` function had two SQL errors:

1. **`size_usdc` doesn't exist on `trades`** — it's on `positions`. Compute as `size * price`.
2. **`realized_pnl` doesn't exist on `trades`** — it's on `positions`. Use a correlated subquery.

**Fix applied in `monitor.py` line 238-242:**

```sql
-- BEFORE (broken):
SELECT symbol, COUNT(*) as trades, SUM(size_usdc) as volume,
       SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) as wins
FROM trades GROUP BY symbol ORDER BY trades DESC LIMIT 5

-- AFTER (fixed):
SELECT t.symbol, COUNT(*) as trades, SUM(t.size * t.price) as volume,
       (SELECT COUNT(*) FROM positions p WHERE p.symbol = t.symbol 
        AND p.realized_pnl > 0 AND p.status = 'CLOSED') as wins
FROM trades t GROUP BY t.symbol ORDER BY trades DESC LIMIT 5
```

**NOTE:** These fixes may be overwritten if `monitor.py` is updated from upstream. Always verify schema alignment after updates.

## Key Queries (safe column references)

```sql
-- Trade volume by symbol (trades table — use size * price)
SELECT symbol, COUNT(*), SUM(size * price) as volume FROM trades GROUP BY symbol;

-- Win rate (positions table — has realized_pnl)
SELECT 
  SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
FROM positions WHERE status = 'CLOSED';

-- Open positions with exposure (positions table — has size_usdc)
SELECT symbol, side, size_usdc, entry_price FROM positions WHERE status = 'OPEN';

-- Today's realized PnL
SELECT COALESCE(SUM(realized_pnl), 0) FROM positions 
WHERE status = 'CLOSED' AND exit_time > strftime('%s', 'now', '-1 day');

-- Risk events today
SELECT COUNT(*) FROM risk_events WHERE date(timestamp, 'unixepoch') = date('now');
```

## Sentinel Checks

The cron report includes basic sentinel checks:
- **DB exists**: `data/trading_bot.db`
- **Model checkpoints**: `models/*.pt` — warns if none found or >26h old

## Config Path Resolution (CRITICAL)

`load_settings()` in `config/settings.py` searches for config.yaml in this order:
1. `config.yaml` — relative to CWD
2. `config/config.yaml` — relative to CWD
3. `~/.hyperliquid-bot/config.yaml`

The actual project config is at `~/.hermes/projects/hyperliquid-bot/config.yaml`.
When the bot runs from cron, systemd, or any directory OTHER than the project root,
`_resolve_config_path()` returns `None` and Settings falls back to defaults —
**including `use_testnet: true`**. This is a **silent failure** with no warning.

**Fix:** Symlink the project config to the expected location:
```bash
mkdir -p ~/.hyperliquid-bot
ln -sf ~/.hermes/projects/hyperliquid-bot/config.yaml ~/.hyperliquid-bot/config.yaml
```

**Verify after every bot restart:**
```python
from config.settings import load_settings
s = load_settings()
assert s.api.use_testnet == False, "Bot is on TESTNET!"
```

## Hyperliquid API Pitfalls

### candleSnapshot requires startTime/endTime
The testnet API returns 422 if startTime/endTime are omitted from candle requests.
Always provide defaults in `get_candles()`:
```python
if start_time_ms is None:
    start_time_ms = ms_ago(days=30)
if end_time_ms is None:
    end_time_ms = ms_now()
```

### Testnet volume is ~$800K for ETH
The testnet ETH perp has ~$800K daily notional volume (vs $1B+ on mainnet).
The risk manager's $1M minimum liquidity check will reject ALL ETH trades on testnet.
**Use mainnet for everything — testnet is irrelevant for trading bots.**

## Pitfalls

- `trades` table lacks `size_usdc` and `realized_pnl` — these are `positions`-only columns
- Always use `SUM(size * price)` when computing USDC volume from trades
- The `metadata` column (JSON) may contain edge/kelly data from risk events
- Bot runs in PAPER mode by default — check `config.yaml` for execution settings
- Python 3.11 is used (cpython-311 bytecodes in `__pycache__/`)
- Cron report uses bare `python3` — ensure the correct venv/interpreter is resolved
- `load_settings()` silently defaults to testnet if config.yaml is not found in CWD — always verify settings after bot start
- The `use_testnet` config field defaults to True in the Settings model — missing config = testnet mode

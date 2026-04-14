---
name: polymarket-monitor
description: Run the Polymarket trading bot monitor and deliver reports. Handles environment quirks and provides fallback DB queries.
category: devops
---

# Polymarket Bot Monitor

## Overview
Monitors the Polymarket DQN trading bot. Queries SQLite DB at `~/.hermes/projects/polymarket-bot/data/trading_bot.db`.

## Running the Script

```bash
/usr/bin/python3 ~/.hermes/scripts/polymarket-monitor.py
```

**IMPORTANT:** Do NOT use bare `python3` — it resolves to `/home/tcf/.browser-use-env/bin/python3` which lacks `pyyaml`. Always use `/usr/bin/python3`.

The script shebang is set to `#!/usr/bin/python3` but when invoked via cron/agent, pass the full path explicitly.

## Flags
- (none) — full report
- `--compact` — one-line summary
- `--json` — JSON output

## Fallback: Direct SQLite Query
If the script fails (dependency issues, schema changes), query the DB directly:

```python
import sqlite3
from pathlib import Path

DB_PATH = str(Path.home() / ".hermes" / "projects" / "polymarket-bot" / "data" / "trading_bot.db")
conn = sqlite3.connect(DB_PATH)
```

### All Tables (complete schema)
| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `positions` | Open/closed positions with PnL | `status` (OPEN/CLOSED), `realized_pnl`, `entry_price`, `exit_price` |
| `trades` | Individual trade executions with fees | `action` (OPEN_YES, OPEN_NO, CLOSE), `fees`, `pnl`, `execution_mode` (paper/live) |
| `experiences` | DQN replay buffer entries | `state`, `action`, `reward`, `done`, `timestamp` |
| `risk_events` | Risk alerts and rejections | `event_type`, `severity`, `description`, `resolved` |
| `portfolio_snapshots` | Time-series bankroll/exposure | `bankroll_usdc`, `exposure_usdc`, `unrealized_pnl`, `drawdown_pct`, `metrics` (JSON) |
| `feature_vectors` | Market feature data | `features` (JSON), `sentiment_score`, `time_to_resolution_days` |
| `market_data` | Market price snapshots | `price_yes`, `price_no`, `spread`, `volume_24h`, `liquidity_usdc` |
| `sentiment_data` | Twitter/news sentiment | `score`, `volume`, `source`, `keyword` |
| `config_history` | Config change audit log | `config_key`, `old_value`, `new_value`, `changed_by` |

### Risk Event Types (observed)
| event_type | severity | Meaning |
|------------|----------|---------|
| TRADE_REJECTED | WARNING | L1 risk check blocked a trade (max exposure, insufficient liquidity) |
| DAILY_LOSS_LIMIT | CRITICAL | Daily loss threshold breached (e.g., 7.47%) |
| HARD_STOP | CRITICAL | Hard drawdown stop triggered |

### Key Queries
```sql
-- Bankroll (latest)
SELECT bankroll_usdc FROM portfolio_snapshots ORDER BY timestamp DESC LIMIT 1;

-- Open positions
SELECT market_question, side, size_usdc, entry_price FROM positions WHERE status = 'OPEN';

-- Win rate
SELECT 
  SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
FROM positions WHERE status = 'CLOSED';

-- Today's PnL
SELECT COALESCE(SUM(realized_pnl), 0) FROM positions 
WHERE status = 'CLOSED' AND date(exit_time) = date('now');

-- Rejected trades today
SELECT COUNT(*) FROM risk_events 
WHERE event_type = 'TRADE_REJECTED' AND date(timestamp) = date('now');
```

## Gamma API Quirks (critical for market scanning)

The bot fetches markets via `https://gamma-api.polymarket.com/markets`. Several discovered issues:

### Volume field is unreliable
- The API returns `volume: "100"` as a placeholder/minimum for most markets
- `volume24hr` is more accurate but also reported as `100` for low-activity markets
- **Impact**: `min_volume_24h: 25000` in config filters out almost all markets
- **Fix**: Lower to `min_volume_24h: 500-1000` or filter on `liquidity_usdc > 0` instead

### `tag=` query parameter doesn't work
- `?tag=Crypto` returns all markets, not just crypto — ignored by the API
- Tags array is empty on individual market objects
- **Fix**: Use text-based category detection on `question` field

### Crypto market categories (text-based detection)
```
Daily Up/Down:    "Bitcoin Up or Down on April 11"          — $300K+ daily volume
Price Target:     "Will BTC be above $X on [date]"          — daily resolution
Range:            "Will SOL be between $X and $Y on [date]" — daily resolution
Monthly:          "Will BTC reach $X in April"              — end of month
Dip:              "Will BTC dip to $X in April"             — end of month
```

### Best crypto markets for rapid data collection
- **Daily BTC Up/Down**: $300K+ 24h volume, resolves daily, clean binary outcome
- **Daily BTC price targets**: High volume, multiple strike prices available
- **Daily ETH Up/Down**: $120K+ 24h volume, same structure
- **SOL price ranges**: $100K+ 24h volume, daily resolution
- As of 2026-04-10, BTC ~$64-66K range, ETH active, SOL $60-70 range

### Pagination
- `?limit=100&offset=N` for pagination — 51,354 total active markets as of 2026-04-10
- Fetching all crypto markets takes ~140 seconds

### Category keywords for text-based detection
```python
crypto = ['bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'solana', 'sol', 'xrp', 'ripple',
          'dogecoin', 'doge', 'binance', 'coinbase', 'defi', 'stablecoin', 'blockchain',
          'memecoin', 'pepe', 'zcash', 'cardano', 'avalanche', 'polygon', 'chainlink']
sports = ['win', 'match', 'game', 'score', 'championship', 'league', 'cup', 'final']
politics = ['president', 'election', 'senate', 'congress', 'governor', 'vote', 'nomination']
```

## Market Scanning Fixes (applied 2026-04-10)

### Problem: Bot only found 11 markets, zero crypto
Root causes:
1. `get_active_markets()` only fetched one page (100 limit) — Gamma API paginates
2. `min_volume_24h: 25000` filtered out everything (API returns $100 for most)
3. No time-to-resolution filtering — long-duration markets locked capital
4. `tag=Crypto` parameter ignored by API, tags array always empty
5. `max_correlated_positions: 3` blocked trades when all positions were "other" cluster

### Fix 1: Pagination in get_active_markets()
```python
# BEFORE: Single page fetch
url = f"{GAMMA_BASE}/markets?limit={limit}&active=true..."
data = await self._get(url)

# AFTER: Paginate up to 5 pages
for page in range(5):
    offset = page * 100
    url = f"{GAMMA_BASE}/markets?limit=100&offset={offset}&active=true..."
    data = await self._get(url)
    # ... filter and append ...
    if len(data) < 100:
        break
```

### Fix 2: Text-based category detection
```python
def detect_category(question, description="", category_keywords=None):
    text = f"{question} {description}".lower()
    keywords = category_keywords or DEFAULT_CATEGORY_KEYWORDS
    scores = {}
    for category, words in keywords.items():
        score = sum(1 for w in words if w in text)
        if score > 0:
            scores[category] = score
    return max(scores, key=scores.get) if scores else "other"
```

### Fix 3: Time-to-resolution filter
```python
if max_days_to_resolution and market.end_date:
    days_left = (market.end_date - now).total_seconds() / 86400
    if days_left > max_days_to_resolution:
        continue
```

### Fix 4: Config changes
```yaml
min_volume_24h: 1000           # Was 25000, now finds markets
max_time_to_resolution_days: 14  # Was 30, faster data turnover
min_liquidity_usdc: 1000       # Was 25000
max_correlated_positions: 10   # Was 3, "other" cluster fills fast
```

### Fix 5: Crypto strategy module
Created `strategy/crypto_strategy.py` with:
- **Mean reversion**: Fade 3+ consecutive up/down day streaks
- **Momentum**: Bet continuation on >3% avg daily moves
- **Implied probability edge**: Compare market odds to historical BTC distributions (52% up days)
- CoinGecko integration for real-time price data

### Results after fixes
- 61 markets scanned (vs 11 before)
- 6 crypto markets found (vs 0 before)
- 7 trades in first iteration (3 crypto + 4 general)
- Daily crypto markets resolving = rapid data accumulation

## Pitfalls
- The `config.settings` import requires `pyyaml` — ensure it's in the python env
- The `load_settings()` call reads `config.yaml` for risk limits (daily loss %, max drawdown)
- Model checkpoint loading requires `torch` — optional, script handles failure gracefully
- Do NOT rely on Gamma API `tag=` parameter or `tags` array — both are broken/empty
- Do NOT use `volume` field for liquidity filtering — use `volume24hr` or `liquidity_usdc`
- Gamma API returns only first page by default — always paginate for filtering
- `max_correlated_positions` too low blocks all trades when positions are miscategorized as "other" cluster
- Bot runs as systemd service at `/etc/systemd/system/polymarket-bot.service`, restart with `sudo systemctl restart polymarket-bot.service`
- Bot code at `~/.hermes/projects/polymarket-bot/`, config at `config.yaml` in same dir

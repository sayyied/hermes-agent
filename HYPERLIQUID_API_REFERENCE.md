# Hyperliquid Exchange API - Comprehensive Reference

## Table of Contents
1. [Base URLs & Endpoints](#1-base-urls--endpoints)
2. [/info Endpoint - All POST Body Methods](#2-info-endpoint---all-post-body-methods)
3. [/exchange Endpoint - Order Placement](#3-exchange-endpoint---order-placement)
4. [Authentication & Signing Flow](#4-authentication--signing-flow)
5. [Python SDK Usage Patterns](#5-python-sdk-usage-patterns)
6. [Rate Limits](#6-rate-limits)
7. [Testnet Setup](#7-testnet-setup)
8. [WebSocket Subscriptions](#8-websocket-subscriptions)

---

## 1. Base URLs & Endpoints

```
Mainnet:  https://api.hyperliquid.xyz
Testnet:  https://api.hyperliquid-testnet.xyz
Local:    http://localhost:3001
```

**Two primary endpoints:**
- `POST /info` — Read-only market & account data (no auth required for public data)
- `POST /exchange` — Trading actions (requires wallet signature)

All requests use `Content-Type: application/json`.

---

## 2. /info Endpoint - All POST Body Methods

Every `/info` call is a POST with a JSON body containing a `"type"` field. Below is every supported type with its request body and response structure.

### 2.1 clearinghouseState (User Perp Positions)

**Request:**
```json
{"type": "clearinghouseState", "user": "0x...", "dex": ""}
```

**Response:**
```json
{
  "assetPositions": [
    {
      "position": {
        "coin": "ETH",
        "entryPx": "2000.5",
        "leverage": {"type": "cross", "value": 10},
        "liquidationPx": "1800.0",
        "marginUsed": "100.0",
        "positionValue": "2000.0",
        "returnOnEquity": "0.05",
        "szi": "1.0",
        "unrealizedPnl": "100.0"
      },
      "type": "oneWay"
    }
  ],
  "crossMarginSummary": {
    "accountValue": "10000.0",
    "totalMarginUsed": "500.0",
    "totalNtlPos": "5000.0",
    "totalRawUsd": "10000.0"
  },
  "marginSummary": { ... same structure ... },
  "withdrawable": "9500.0"
}
```

### 2.2 spotClearinghouseState (User Spot Balances)

**Request:**
```json
{"type": "spotClearinghouseState", "user": "0x..."}
```

**Response:**
```json
{
  "balances": [
    {"coin": "USDC", "hold": "100.0", "total": "5000.0", "entryNtl": "5000.0"}
  ]
}
```

### 2.3 meta (Perp Metadata)

**Request:**
```json
{"type": "meta", "dex": ""}
```

**Response:**
```json
{
  "universe": [
    {"name": "BTC", "szDecimals": 5, "maxLeverage": 50, "onlyIsolated": false},
    {"name": "ETH", "szDecimals": 4, "maxLeverage": 50, "onlyIsolated": false}
  ]
}
```

### 2.4 spotMeta (Spot Metadata)

**Request:**
```json
{"type": "spotMeta"}
```

**Response:**
```json
{
  "universe": [
    {"tokens": [0, 1], "name": "@0", "index": 0, "isCanonical": true}
  ],
  "tokens": [
    {"name": "USDC", "szDecimals": 6, "weiDecimals": 8, "index": 0, "tokenId": "0x...", "isCanonical": true},
    {"name": "PURR", "szDecimals": 5, "weiDecimals": 8, "index": 1, "tokenId": "0x...", "isCanonical": true}
  ]
}
```

### 2.5 metaAndAssetCtxs (Perp Metadata + Live Context)

**Request:**
```json
{"type": "metaAndAssetCtxs"}
```

**Response:**
```json
[
  {
    "universe": [{"name": "BTC", "szDecimals": 5, "maxLeverage": 50, "onlyIsolated": false}]
  },
  [
    {
      "dayNtlVlm": "100000000.0",
      "funding": "0.0001",
      "impactPxs": ["60000.0", "60001.0"],
      "markPx": "60000.5",
      "midPx": "60000.25",
      "openInterest": "5000.0",
      "oraclePx": "60000.0",
      "premium": "0.00004",
      "prevDayPx": "59000.0"
    }
  ]
]
```

### 2.6 spotMetaAndAssetCtxs

**Request:**
```json
{"type": "spotMetaAndAssetCtxs"}
```

**Response:**
```json
[
  {"universe": [...], "tokens": [...]},
  [
    {
      "dayNtlVlm": "1000000.0",
      "markPx": "0.15",
      "midPx": "0.149",
      "prevDayPx": "0.14",
      "circulatingSupply": "1000000000.0",
      "coin": "PURR"
    }
  ]
]
```

### 2.7 allMids (All Mid Prices)

**Request:**
```json
{"type": "allMids", "dex": ""}
```

**Response:**
```json
{
  "BTC": "60000.25",
  "ETH": "2000.5",
  "SOL": "150.0"
}
```

### 2.8 l2Book (L2 Order Book)

**Request:**
```json
{"type": "l2Book", "coin": "BTC"}
```

**Response:**
```json
{
  "coin": "BTC",
  "levels": [
    [{"px": "59999.0", "sz": "0.5", "n": 3}, {"px": "59998.0", "sz": "1.2", "n": 5}],
    [{"px": "60001.0", "sz": "0.3", "n": 2}, {"px": "60002.0", "sz": "0.8", "n": 4}]
  ],
  "time": 1700000000000
}
```
`levels[0]` = bids (buy side), `levels[1]` = asks (sell side). `n` = number of orders.

### 2.9 candleSnapshot (OHLCV Candles)

**Request:**
```json
{
  "type": "candleSnapshot",
  "req": {
    "coin": "ETH",
    "interval": "1h",
    "startTime": 1700000000000,
    "endTime": 1700100000000
  }
}
```

**Interval values:** `"1m"`, `"3m"`, `"5m"`, `"15m"`, `"30m"`, `"1h"`, `"2h"`, `"4h"`, `"8h"`, `"12h"`, `"1d"`, `"3d"`, `"1w"`, `"1M"`

**Response:**
```json
[
  {
    "T": 1700100000000,
    "c": "2005.0",
    "h": "2010.0",
    "i": "1h",
    "l": "1990.0",
    "n": 1500,
    "o": "2000.0",
    "s": "ETH",
    "t": 1700000000000,
    "v": "50000.0"
  }
]
```
Fields: `t`=open time, `T`=close time, `o`=open, `h`=high, `l`=low, `c`=close, `v`=volume, `n`=num trades, `i`=interval, `s`=symbol

### 2.10 openOrders

**Request:**
```json
{"type": "openOrders", "user": "0x...", "dex": ""}
```

**Response:**
```json
[
  {"coin": "ETH", "limitPx": "2000.0", "oid": 123456, "side": "B", "sz": "0.5", "timestamp": 1700000000000}
]
```
`side`: `"A"` = Ask (sell), `"B"` = Bid (buy)

### 2.11 frontendOpenOrders

**Request:**
```json
{"type": "frontendOpenOrders", "user": "0x...", "dex": ""}
```

**Response:**
```json
[
  {
    "children": [],
    "coin": "ETH",
    "isPositionTpsl": false,
    "isTrigger": false,
    "limitPx": "2000.0",
    "oid": 123456,
    "orderType": "limit",
    "origSz": "1.0",
    "reduceOnly": false,
    "side": "B",
    "sz": "0.5",
    "tif": "Gtc",
    "timestamp": 1700000000000
  }
]
```

### 2.12 userFills

**Request:**
```json
{"type": "userFills", "user": "0x..."}
```

**Response:**
```json
[
  {
    "closedPnl": "10.5",
    "coin": "ETH",
    "crossed": true,
    "dir": "Open Long",
    "hash": "0xabc...",
    "oid": 123456,
    "px": "2000.0",
    "side": "B",
    "startPosition": "0.0",
    "sz": "1.0",
    "time": 1700000000000
  }
]
```

### 2.13 userFillsByTime

**Request:**
```json
{
  "type": "userFillsByTime",
  "user": "0x...",
  "startTime": 1700000000000,
  "endTime": 1700100000000,
  "aggregateByTime": false
}
```

**Response:** Same as `userFills`.

### 2.14 fundingHistory

**Request:**
```json
{"type": "fundingHistory", "coin": "ETH", "startTime": 1700000000000, "endTime": 1700100000000}
```

**Response:**
```json
[
  {"coin": "ETH", "fundingRate": "0.0001", "premium": "0.00005", "time": 1700000000000}
]
```

### 2.15 userFunding

**Request:**
```json
{"type": "userFunding", "user": "0x...", "startTime": 1700000000000, "endTime": 1700100000000}
```

### 2.16 orderStatus

**Request:**
```json
{"type": "orderStatus", "user": "0x...", "oid": 123456}
```

### 2.17 userFees

**Request:**
```json
{"type": "userFees", "user": "0x..."}
```

**Response:**
```json
{
  "activeReferralDiscount": "0.04",
  "dailyUserVlm": [{"date": "2024-01-01", "exchange": "perp", "userAdd": "1000.0", "userCross": "500.0"}],
  "feeSchedule": {
    "add": "0.0001",
    "cross": "0.00035",
    "referralDiscount": "0.04",
    "tiers": {"mm": [...], "vip": [...]}
  },
  "userAddRate": "0.0001",
  "userCrossRate": "0.00035"
}
```

### 2.18 Additional /info Types

| Type | Required Fields | Description |
|------|----------------|-------------|
| `perpDexs` | — | List of builder-deployed perp DEXs |
| `historicalOrders` | `user` | Up to 2000 most recent historical orders |
| `userNonFundingLedgerUpdates` | `user`, `startTime`, `endTime?` | Deposits, withdrawals, transfers, liquidations |
| `portfolio` | `user` | Portfolio performance data |
| `userTwapSliceFills` | `user` | TWAP slice fills |
| `userVaultEquities` | `user` | Vault equity positions |
| `userRole` | `user` | Account role/type info |
| `userRateLimit` | `user` | Rate limit config and usage |
| `delegatorSummary` | `user` | Staking summary |
| `delegations` | `user` | Staking delegations |
| `delegatorRewards` | `user` | Staking rewards history |
| `delegatorHistory` | `user` | Comprehensive staking history |
| `referral` | `user` | Referral state |
| `subAccounts` | `user` | Sub-accounts list |
| `extraAgents` | `user` | Extra API agents |
| `spotDeployState` | `user` | Spot deploy auction status |
| `userToMultiSigSigners` | `user` | Multi-sig signers |
| `perpDeployAuctionStatus` | — | Perp deploy auction status |
| `userDexAbstraction` | `user` | DEX abstraction state |
| `userAbstraction` | `user` | User abstraction state |

---

## 3. /exchange Endpoint - Order Placement

### 3.1 Order Action (Mainnet Example)

**POST /exchange payload:**
```json
{
  "action": {
    "type": "order",
    "orders": [
      {
        "a": 0,
        "b": true,
        "p": "2000.0",
        "s": "1.0",
        "r": false,
        "t": {"limit": {"tif": "Gtc"}}
      }
    ],
    "grouping": "na"
  },
  "nonce": 1700000000000,
  "signature": {
    "r": "0x...",
    "s": "0x...",
    "v": 27
  },
  "vaultAddress": null,
  "expiresAfter": null
}
```

**Wire format fields:**
- `a` = asset index (int)
- `b` = is_buy (bool)
- `p` = limit price (string, 8 decimals max)
- `s` = size (string, 8 decimals max)
- `r` = reduce_only (bool)
- `t` = order type (see below)
- `c` = cloid (optional, hex string of 16 bytes)

### 3.2 Order Types

**Limit order:**
```json
{"limit": {"tif": "Gtc"}}
```
TIF values: `"Gtc"` (Good-Til-Cancel), `"Alo"` (Add-Liquidity-Only / post-only), `"Ioc"` (Immediate-Or-Cancel)

**Trigger order (TP/SL):**
```json
{"trigger": {"triggerPx": "2100.0", "isMarket": true, "tpsl": "tp"}}
```
- `triggerPx`: trigger price (string)
- `isMarket`: true = market order when triggered, false = limit order
- `tpsl`: `"tp"` = take profit, `"sl"` = stop loss

### 3.3 Order Response

```json
{
  "status": "ok",
  "response": {
    "type": "order",
    "data": {
      "statuses": [
        {"resting": {"oid": 123456}},
        {"filled": {"totalSz": "1.0", "avgPx": "2000.5", "oid": 123457}}
      ]
    }
  }
}
```

### 3.4 Cancel Action

```json
{
  "action": {
    "type": "cancel",
    "cancels": [{"a": 0, "o": 123456}]
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27},
  "vaultAddress": null,
  "expiresAfter": null
}
```

### 3.5 Cancel by CLOID

```json
{
  "action": {
    "type": "cancelByCloid",
    "cancels": [{"asset": 0, "cloid": "0x00000000000000000000000000000001"}]
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27}
}
```

### 3.6 Modify Order (batchModify)

```json
{
  "action": {
    "type": "batchModify",
    "modifies": [
      {
        "oid": 123456,
        "order": {
          "a": 0,
          "b": true,
          "p": "2050.0",
          "s": "2.0",
          "r": false,
          "t": {"limit": {"tif": "Gtc"}}
        }
      }
    ]
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27}
}
```

### 3.7 Update Leverage

```json
{
  "action": {
    "type": "updateLeverage",
    "asset": 0,
    "isCross": true,
    "leverage": 20
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27}
}
```

### 3.8 Update Isolated Margin

```json
{
  "action": {
    "type": "updateIsolatedMargin",
    "asset": 0,
    "isBuy": true,
    "ntli": 1000000
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27}
}
```
`ntli` = amount in USD * 10^6 (int)

### 3.9 Schedule Cancel

```json
{
  "action": {
    "type": "scheduleCancel",
    "time": 1700000100000
  },
  "nonce": 1700000000000,
  "signature": {"r": "0x...", "s": "0x...", "v": 27}
}
```
Cancels all open orders at the specified UTC time. Max 10 triggers/day.

### 3.10 Market Orders

Hyperliquid has no native "market order" type. Market orders are implemented as **aggressive limit orders with IoC (Immediate-Or-Cancel)**.

The SDK's `market_open()` and `market_close()` methods:
1. Get the mid price from `allMids`
2. Apply slippage (default 5%)
3. Round price to 5 significant figures
4. Place a limit order with `{"limit": {"tif": "Ioc"}}`

---

## 4. Authentication & Signing Flow

### 4.1 Overview

Hyperliquid uses **EIP-712 typed data signing** with Ethereum wallets. There are two signing patterns:

1. **L1 Actions** (orders, cancels, leverage changes): Sign a hash of the action
2. **User-Signed Actions** (transfers, withdrawals): Sign the action directly with EIP-712

### 4.2 L1 Action Signing (Orders, Cancels, etc.)

```
Step 1: Serialize action with msgpack
Step 2: Append nonce (8 bytes, big-endian)
Step 3: Append vault_address (1 byte flag + 20 bytes if present, or just 0x00)
Step 4: Append expires_after (8 bytes if present)
Step 5: keccak256 hash the result
Step 6: Construct EIP-712 "Agent" message with the hash
Step 7: Sign the EIP-712 message with the wallet
```

**EIP-712 Domain:**
```json
{
  "name": "Exchange",
  "version": "1",
  "chainId": 1337,
  "verifyingContract": "0x0000000000000000000000000000000000000000"
}
```

**EIP-712 Types:**
```json
{
  "Agent": [
    {"name": "source", "type": "string"},
    {"name": "connectionId", "type": "bytes32"}
  ]
}
```

**EIP-712 Message:**
```json
{
  "source": "a",
  "connectionId": "0x<keccak hash>"
}
```
- `source`: `"a"` for mainnet, `"b"` for testnet

### 4.3 User-Signed Actions (Transfers, Withdrawals)

```
Step 1: Set signatureChainId = "0x66eee"
Step 2: Set hyperliquidChain = "Mainnet" or "Testnet"
Step 3: Construct EIP-712 message with action-specific types
Step 4: Sign with wallet
```

**Domain for user-signed:**
```json
{
  "name": "HyperliquidSignTransaction",
  "version": "1",
  "chainId": 421614,
  "verifyingContract": "0x0000000000000000000000000000000000000000"
}
```

**Transfer type names:**
| Action | Primary Type |
|--------|-------------|
| USD Transfer | `HyperliquidTransaction:UsdSend` |
| Spot Transfer | `HyperliquidTransaction:SpotSend` |
| Withdraw | `HyperliquidTransaction:Withdraw` |
| USD Class Transfer | `HyperliquidTransaction:UsdClassTransfer` |
| Approve Agent | `HyperliquidTransaction:ApproveAgent` |
| Token Delegate | `HyperliquidTransaction:TokenDelegate` |

### 4.4 Signature Format

All signatures are returned as:
```json
{
  "r": "0x...",
  "s": "0x...",
  "v": 27
}
```

### 4.5 API Wallet vs Main Wallet

- **Main wallet**: The EOA that owns the Hyperliquid account
- **API wallet (agent)**: A separate key authorized to trade on behalf of the main wallet

Config setup:
```json
{
  "account_address": "0x<main_wallet_address>",
  "secret_key": "0x<api_wallet_private_key>"
}
```

The `account_address` must be the main wallet address, not the API wallet address.

---

## 5. Python SDK Usage Patterns

### 5.1 Installation

```bash
pip install hyperliquid-python-sdk
```

### 5.2 Configuration (config.json)

```json
{
  "account_address": "0xYOUR_MAIN_WALLET_ADDRESS",
  "secret_key": "0xYOUR_PRIVATE_KEY",
  "keystore_path": ""
}
```

### 5.3 Basic Setup (example_utils pattern)

```python
import json
import eth_account
from eth_account.signers.local import LocalAccount
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants

def setup(base_url=None, skip_ws=False):
    config_path = "config.json"
    with open(config_path) as f:
        config = json.load(f)
    
    account: LocalAccount = eth_account.Account.from_key(config["secret_key"])
    address = config["account_address"]
    if address == "":
        address = account.address
    
    info = Info(base_url, skip_ws)
    exchange = Exchange(account, base_url, account_address=address)
    return address, info, exchange
```

### 5.4 Query Market Data

```python
from hyperliquid.info import Info
from hyperliquid.utils import constants

info = Info(constants.TESTNET_API_URL, skip_ws=True)

# All mid prices
mids = info.all_mids()
# {"BTC": "60000.25", "ETH": "2000.5", ...}

# L2 order book
book = info.l2_snapshot("ETH")
# {"coin": "ETH", "levels": [[bids], [asks]], "time": ...}

# OHLCV candles
import time
end = int(time.time() * 1000)
start = end - 86400000  # 24 hours ago
candles = info.candles_snapshot("ETH", "1h", start, end)

# Perp metadata + live contexts
meta, ctxs = info.meta_and_asset_ctxs()

# Funding history
funding = info.funding_history("ETH", start, end)
```

### 5.5 Query Account Data

```python
# User positions and margin
state = info.user_state("0xYOUR_ADDRESS")

# Open orders
orders = info.open_orders("0xYOUR_ADDRESS")

# Trade fills
fills = info.user_fills("0xYOUR_ADDRESS")

# Fills by time range
fills = info.user_fills_by_time("0xYOUR_ADDRESS", start_time_ms)

# User fees
fees = info.user_fees("0xYOUR_ADDRESS")

# Portfolio
portfolio = info.portfolio("0xYOUR_ADDRESS")

# Order status by OID
status = info.query_order_by_oid("0xYOUR_ADDRESS", 123456)
```

### 5.6 Place Orders

```python
from hyperliquid.exchange import Exchange
import eth_account

account = eth_account.Account.from_key("0xYOUR_PRIVATE_KEY")
exchange = Exchange(account, constants.TESTNET_API_URL, account_address="0xYOUR_ADDRESS")

# Limit order (buy 1 ETH at $2000, GTC)
result = exchange.order("ETH", is_buy=True, sz=1.0, limit_px=2000.0, 
                        order_type={"limit": {"tif": "Gtc"}})

# Limit order (sell, post-only / Alo)
result = exchange.order("ETH", is_buy=False, sz=1.0, limit_px=2100.0,
                        order_type={"limit": {"tif": "Alo"}})

# Market buy (IoC with slippage)
result = exchange.market_open("ETH", is_buy=True, sz=1.0)

# Market close (auto-detects position direction)
result = exchange.market_close("ETH")

# With client order ID
from hyperliquid.utils.types import Cloid
cloid = Cloid.from_int(12345)
result = exchange.order("ETH", True, 1.0, 2000.0, 
                        {"limit": {"tif": "Gtc"}}, cloid=cloid)

# Trigger orders (TP/SL)
result = exchange.order("ETH", True, 1.0, 2100.0,
                        order_type={"trigger": {"triggerPx": 2100.0, "isMarket": True, "tpsl": "tp"}})

# Cancel
result = exchange.cancel("ETH", oid=123456)

# Modify
result = exchange.modify_order(oid=123456, name="ETH", is_buy=True, sz=2.0, 
                                limit_px=2050.0, order_type={"limit": {"tif": "Gtc"}})

# Set leverage
result = exchange.update_leverage(20, "ETH", is_cross=True)

# Bulk orders
result = exchange.bulk_orders([
    {"coin": "ETH", "is_buy": True, "sz": 0.5, "limit_px": 2000.0, 
     "order_type": {"limit": {"tif": "Gtc"}}, "reduce_only": False},
    {"coin": "BTC", "is_buy": True, "sz": 0.01, "limit_px": 60000.0, 
     "order_type": {"limit": {"tif": "Gtc"}}, "reduce_only": False},
])
```

### 5.7 Transfers & Withdrawals

```python
# USD transfer between accounts
exchange.usd_transfer(amount=100.0, destination="0xDEST_ADDRESS")

# Spot transfer
exchange.spot_transfer(amount=10.0, destination="0xDEST_ADDRESS", token="USDC")

# Withdraw from bridge
exchange.withdraw_from_bridge(amount=100.0, destination="0xDEST_ADDRESS")

# USD class transfer (perp <-> spot)
exchange.usd_class_transfer(amount=1000.0, to_perp=True)

# Approve API agent
result, agent_key = exchange.approve_agent(name="My Bot Agent")
```

### 5.8 Using Cloid (Client Order ID)

```python
from hyperliquid.utils.types import Cloid

# From int
cloid = Cloid.from_int(12345)  # -> "0x00000000000000000000000000003039"

# From hex string (must be 0x + 32 hex chars = 16 bytes)
cloid = Cloid.from_str("0x00000000000000000000000000003039")

# Query order by cloid
info.query_order_by_cloid("0xYOUR_ADDRESS", cloid)

# Cancel by cloid
exchange.cancel_by_cloid("ETH", cloid)
```

---

## 6. Rate Limits

### 6.1 General Limits

- The `/info` endpoint is rate-limited per IP
- The `/exchange` endpoint is rate-limited per account
- Exact limits can be queried per-user via:
  ```json
  {"type": "userRateLimit", "user": "0x..."}
  ```

### 6.2 Best Practices

- **Use WebSocket for streaming data** instead of polling `/info` repeatedly
- **Batch orders** using `bulk_orders()` instead of multiple individual `order()` calls
- **Use `skip_ws=True`** for the Info class when you only need REST queries (avoids WebSocket connection overhead)
- **Cache metadata** (`meta()`, `spot_meta()`) — these rarely change
- **Schedule cancel** has a max of 10 triggers per day (resets at 00:00 UTC)
- **expiresAfter**: Use to set a time limit on orders (milliseconds UTC)

### 6.3 Rate Limit Query Response

```json
{
  "requestsRemaining": 95,
  "maxRequests": 100,
  "windowMs": 60000
}
```

---

## 7. Testnet Setup

### 7.1 URLs

```python
from hyperliquid.utils import constants

# Mainnet
constants.MAINNET_API_URL   # "https://api.hyperliquid.xyz"

# Testnet
constants.TESTNET_API_URL   # "https://api.hyperliquid-testnet.xyz"
```

### 7.2 Testnet Usage

```python
from hyperliquid.info import Info
from hyperliquid.utils import constants

# Read-only (no wallet needed)
info = Info(constants.TESTNET_API_URL, skip_ws=True)
mids = info.all_mids()
state = info.user_state("0xYOUR_TESTNET_ADDRESS")

# Trading (needs testnet wallet with testnet funds)
import eth_account
from hyperliquid.exchange import Exchange

account = eth_account.Account.from_key("0xYOUR_TESTNET_PRIVATE_KEY")
exchange = Exchange(account, constants.TESTNET_API_URL, 
                    account_address="0xYOUR_TESTNET_ADDRESS")
result = exchange.order("ETH", True, 0.1, 2000.0, {"limit": {"tif": "Gtc"}})
```

### 7.3 Getting Testnet Funds

1. Go to https://app.hyperliquid-testnet.xyz
2. Connect wallet
3. Use the faucet to get testnet USDC
4. Use testnet wallet private key in your config

### 7.4 Testing Signing Locally

The local URL `http://localhost:3001` is used for local development/testing with `constants.LOCAL_API_URL`.

---

## 8. WebSocket Subscriptions

### 8.1 Available Subscriptions

| Channel | Subscription Type | Fields |
|---------|------------------|--------|
| allMids | `allMids` | — |
| l2Book | `l2Book` | `coin` |
| trades | `trades` | `coin` |
| bbo | `bbo` | `coin` |
| candle | `candle` | `coin`, `interval` |
| userEvents | `userEvents` | `user` |
| userFills | `userFills` | `user` |
| orderUpdates | `orderUpdates` | `user` |
| userFundings | `userFundings` | `user` |
| userNonFundingLedgerUpdates | `userNonFundingLedgerUpdates` | `user` |
| webData2 | `webData2` | `user` |
| activeAssetCtx | `activeAssetCtx` | `coin` |
| activeAssetData | `activeAssetData` | `user`, `coin` |

### 8.2 Python SDK WebSocket Usage

```python
from hyperliquid.info import Info
from hyperliquid.utils import constants
import time

# Must NOT use skip_ws for subscriptions
info = Info(constants.MAINNET_API_URL, skip_ws=False)

def callback(data):
    print(data)

# Subscribe
sub_id = info.subscribe({"type": "trades", "coin": "ETH"}, callback)

# Later unsubscribe
info.unsubscribe({"type": "trades", "coin": "ETH"}, sub_id)

# Cleanup
info.disconnect_websocket()
```

---

## Appendix: Asset Index Mapping

- **Perp assets**: Index 0 = first perp coin, 1 = second, etc.
- **Spot assets**: Index starts at 10000 (spot index 0 → asset 10000)
- **Builder-deployed perp dexs**: Start at index 110000
- Use `info.name_to_asset("ETH")` to get the numeric asset index
- Use `info.name_to_coin["ETH"]` to get the canonical coin name

## Appendix: Price/Size Wire Format

Prices and sizes are sent as strings with at most 8 decimal places. The SDK uses `float_to_wire()` which:
1. Rounds to 8 decimal places
2. Rejects values that would lose precision
3. Normalizes `-0` to `0`
4. Removes trailing zeros after decimal normalization

## Appendix: Full Example - Trading Bot Skeleton

```python
import time
import json
import eth_account
from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
from hyperliquid.utils.types import Cloid

# Setup
TESTNET = True
base_url = constants.TESTNET_API_URL if TESTNET else constants.MAINNET_API_URL

with open("config.json") as f:
    config = json.load(f)

account = eth_account.Account.from_key(config["secret_key"])
address = config["account_address"] or account.address

info = Info(base_url, skip_ws=True)
exchange = Exchange(account, base_url, account_address=address)

# Get current price
mids = info.all_mids()
eth_price = float(mids["ETH"])
print(f"ETH mid: {eth_price}")

# Place a limit buy order 5% below market
buy_price = round(eth_price * 0.95, 1)
result = exchange.order("ETH", is_buy=True, sz=0.1, limit_px=buy_price,
                        order_type={"limit": {"tif": "Gtc"}})
print(f"Order result: {result}")

# Check open orders
orders = info.open_orders(address)
print(f"Open orders: {orders}")

# Cancel if resting
if result["status"] == "ok":
    status = result["response"]["data"]["statuses"][0]
    if "resting" in status:
        oid = status["resting"]["oid"]
        exchange.cancel("ETH", oid)
        print(f"Cancelled order {oid}")

# Set TP/SL trigger order
result = exchange.order(
    "ETH", is_buy=False, sz=0.1, limit_px=2200.0,
    order_type={"trigger": {"triggerPx": 2200.0, "isMarket": True, "tpsl": "tp"}}
)
print(f"TP order: {result}")
```

---

*Generated from Hyperliquid Python SDK source at github.com/hyperliquid-dex/hyperliquid-python-sdk*

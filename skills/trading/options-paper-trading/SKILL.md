---
name: options-paper-trading
description: Build and operate paper-trading workflows for option contracts using broker quote/contract data, especially cheap 0DTE/short-term options with liquidity filters.
version: 1.0.0
author: Sayeeda
metadata:
  tags: [options, paper-trading, robinhood, trading, risk, ledger]
---

# Options Paper Trading

Use this skill when Travis wants to test option-contract ideas without risking real money, especially cheap short-term/0DTE contracts sourced from Robinhood or another broker/data API.

## Core principle

Paper trading must use the same contract identifiers and quote fields that a real trade would use, but must write only to a local simulated ledger. Do not place, review for placement, or imply a live order unless Travis explicitly asks to move from paper to live.

## Default Travis sandbox

Initial cheap-options lane:

- Premium target: `$0.05`-`$0.20` ask, i.e. about `$5`-`$20` per contract before fees/slippage for a standard 100-share multiplier.
- Expiration: 0DTE first; expand to 1-3DTE only when same-day candidates are poor or unavailable.
- Liquidity: require current volume, meaningful open interest, nonzero bid, and a tolerable spread.
- Position size: start with one paper contract per idea unless Travis says otherwise.
- Risk framing: long options have max loss equal to premium paid; buying an option is not borrowing 100 shares, it is contract exposure controlled by the multiplier.

## Required candidate fields

Before recording a paper entry, capture as many of these as the data source exposes:

- underlying symbol and current/observed underlying price
- option instrument/contract ID
- expiration date
- strike
- call/put
- bid, ask, mark
- volume
- open interest
- implied volatility
- delta
- spread quality
- reason the contract qualified
- planned exit rule

## Cheap-contract filter

A candidate qualifies only if:

1. Ask is in the requested premium band, default `$0.05`-`$0.20`.
2. Bid is nonzero.
3. Spread is acceptable for the premium:
   - ideal: `$0.01`-`$0.03`
   - maybe: `$0.04`-`$0.05` when volume/OI/setup are strong
   - reject: spread consumes too much of the premium or bid is zero
4. Volume and OI are meaningful relative to the underlying.
5. Delta is not absurdly tiny unless explicitly tagged as a lottery contract.
6. The underlying has a real setup: momentum, breakout/breakdown, event, news, or strong intraday move.

## Recommended workflow

1. Pull option chain/expiration availability from the broker/data source.
2. Pull or infer strikes around the current underlying price, then include cheap OTM strikes that match Travis's premium band.
3. Quote candidate contracts in batches where possible.
4. Rank by liquidity first, then spread, premium fit, delta, IV, and setup quality.
5. Record selected entries in the paper ledger with the quote observed at decision time.
6. Mark positions periodically using updated quotes.
7. Close paper positions when the predeclared profit/loss/invalidated-setup condition fires.
8. Report both winners and losers. Do not silently drop contracts that went to zero.

## Ledger pattern

A local SQLite/CSV ledger is sufficient. Minimum operations:

- `init`: create schema
- `enter`: record simulated entry at observed premium
- `mark`: update current mark/bid/ask and unrealized P/L
- `close`: record simulated exit and realized P/L
- `report`: summarize open cost, open value, unrealized P/L, and realized P/L
- `export`: export rows for review

Keep the ledger broker-agnostic where possible, but store broker contract IDs so later quotes and order reviews can target the exact same contracts.

## Exit rule defaults

For cheap short-term options, paper trades should include an explicit exit rule before entry:

- Profit tests: +50%, +100%, or runner close before expiration/sellout risk.
- Loss tests: -50%, zero bid, invalidated underlying setup, spread deterioration, or sellout/expiration window approaching.
- No revenge entries: record the result first; any follow-up must be a new paper idea with its own reason.

## Robinhood MCP pattern

When using Robinhood MCP:

1. Use Robinhood tools for account-aware contract discovery and quote data.
2. Use `get_option_chains` for expirations.
3. Use `get_option_instruments` for exact contract IDs.
4. Use `get_option_quotes` for bid/ask/mark, volume, OI, IV, Greeks, and updated timestamp.
5. Write only the observed paper trade to the local ledger.
6. Only use order review/place tools after Travis explicitly asks to move from paper to live.

See `references/robinhood-mcp-cheap-contract-ledger.md` for the session-derived local ledger pattern and example commands.

## Pitfalls

- Do not equate cheap with good. Cheap 0DTE contracts are often lottery tickets.
- Do not accept zero-bid contracts as normal candidates unless Travis explicitly asks for ultra-lotto tracking.
- Do not let high OI alone pass the filter; OI can be stale. Current volume and spread quality matter.
- Do not use public website scraping when an authenticated broker/data tool already exposes the needed fields.
- Do not call a simulated entry a “trade” without labeling it paper/simulated.
- Do not report paper P/L as live account P/L.

## Verification before saying paper trading is set up

After creating or changing a ledger script, run a real smoke test:

1. syntax/import check
2. initialize a temporary ledger
3. enter a fake contract at a known premium
4. mark it higher/lower and verify unrealized P/L
5. close it and verify realized P/L
6. run a report showing expected summary totals
7. scan for placeholders/TODOs

Final response should include changed files, exact verification output summary, and residual limitations.

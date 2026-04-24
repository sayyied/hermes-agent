---
name: two-way-memory-overflow-v2
description: 2-way memory overflow with Honcho insight harvest — CLOSED loop for shared MEMORY.md across all 7 agents
category: devops
---

# Two-Way Memory Overflow (Complete)

## Architecture
```
MEMORY.md 90% → trim to 50% → Honcho vault → deriver processes
     ↑                                              ↓
     └──── harvest injects ≤2 insights ← summaries ←┘
```

## Key Design Decisions
- MEMORY.md is SHARED across all 7 agent profiles (not per-agent)
- No per-agent cap on insights — quality gate handles filtering
- Global limit: 2/cycle (overflow), 3/cycle (domain harvest)
- Quality gate: novelty 0.7, age ≤30d, capacity <70%, brevity ≤200 chars
- Insight tag format: `[HONCHO_INSIGHT 2026-04-12]`
- USER.md is one-way overflow only (insights don't inject back — protect user signal)

## Files
- `scripts/honcho-insight-harvest.py` — harvest script
- `scripts/honcho-monitor-hourly.py` — overflow metrics + learning loop status
- `tools/memory_tool.py` — overflow + summary.json updates
- `overflow_summary.json` — running overflow totals

## Cron Jobs
- `honcho-insight-harvest` — `0 */6 * * *` passthrough
- Overflow happens via memory_tool during conversations (90% trigger)

## Bug Fixes Applied
- Overflow failure timestamps now parse ISO format with microseconds
- overflow_summary.json updates on every overflow (was stale since Apr 3)
- Timestamp display normalized regardless of source format

## Known Issue
- USER.md insights don't return — intentional design choice to protect user signal

## Next Evolution: Per-Agent Domain Harvest
- Design doc: `/home/tcf/.hermes/docs/per-agent-domain-harvest-design.md`
- Learning workspace already has per-agent reflection sessions (Sayeeda: 300, Ada: 95, etc.)
- Tool metrics: Sayeeda 859, Makeda 4
- Not yet harvested — need domain-specific insight extraction per agent
- Tags would be: `[ADA_INSIGHT]`, `[MAKEDA_INSIGHT]`, `[TOOL_INSIGHT]`, `[COUNCIL_PATTERN]`

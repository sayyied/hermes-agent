---
name: two-way-memory-overflow
category: devops
description: Two-way memory overflow learning loop — agent memories overflow to Honcho, Honcho processes them, distilled insights flow back to MEMORY.md.
author: Sayeeda
version: 1.0.0
---

# Two-Way Memory Overflow Learning Loop

## Overview

The memory overflow system prevents MEMORY.md (2200 chars) and USER.md (1375 chars) from
filling up by moving oldest entries to Honcho when they exceed 90% capacity. The two-way
system adds an **insight harvest** that pulls distilled wisdom back from Honcho every 6 hours.

## Architecture

```
Agent memory → overflow (90%→50%) → Honcho vault
                                        ↓
                                   deriver processes
                                        ↓
                                   summaries generated
                                        ↓
Agent memory ← insight harvest ← distilled insights
```

## Files

| File | Purpose |
|------|---------|
| `tools/memory_tool.py` | `_try_overflow_to_honcho()` — overflow + summary update |
| `scripts/honcho-monitor-hourly.py` | `overflow_status()` — metrics with dual timestamp parsing |
| `scripts/honcho-insight-harvest.py` | Insight extraction, quality gate, injection |
| `logs/overflow.log` | Success log (space-separated timestamps) |
| `logs/overflow_failures.log` | Failure log (ISO timestamps with microseconds) |
| `logs/overflow_summary.json` | Running totals (updated on each overflow) |
| `logs/insight_harvest_state.json` | Harvest tracking (injected/rejected counts) |
| `logs/insight_harvest.log` | Harvest execution log |

## Cron Jobs

- **honcho-hermes-hourly** (`0 * * * *`, passthrough) — reports learning loop status
- **honcho-insight-harvest** (`0 */6 * * *`, passthrough) — harvests and injects insights

## Insight Quality Gate

1. **Capacity check** — skip if MEMORY.md ≥ 70%
2. **Novelty check** — fuzzy match against existing entries (threshold: 0.7)
3. **Age check** — skip insights older than 30 days
4. **Compression** — strip markdown, compress to ≤200 chars
5. **Rate limit** — max 2 insights per harvest cycle
6. **Traceability** — tag with `[HONCHO_INSIGHT YYYY-MM-DD]`

## Bug Fixes Applied

1. **Timestamp parsing** — `overflow_status()` now handles both `%Y-%m-%d %H:%M:%S`
   (success log) and `%Y-%m-%dT%H:%M:%S.%f` (failure log with microseconds)
2. **Summary updates** — `_try_overflow_to_honcho()` now updates
   `overflow_summary.json` after each successful overflow
3. **Timestamp display** — normalized to `%Y-%m-%d %H:%M:%S` regardless of source format

## Verification

```bash
# Check learning loop status
python3 scripts/honcho-monitor-hourly.py | grep -A 8 "LEARNING LOOP"

# Run insight harvest manually
python3 scripts/honcho-insight-harvest.py

# Check overflow logs
tail -5 logs/overflow.log
tail -5 logs/overflow_failures.log
cat logs/overflow_summary.json
cat logs/insight_harvest_state.json
```

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Failures show 0 | ISO timestamps not parsed | Already fixed — `_parse_overflow_ts()` |
| No insights injected | Memory above 70% | Wait for overflow to trim, or lower threshold |
| No insights found | Deriver hasn't processed | Check deriver queue status |
| Duplicate insights | Fuzzy match threshold too low | Increase `threshold` in `is_novel()` |
| Insights too verbose | Summary extraction grabs markdown bullet points | `strip_markdown()` + action-word sentence scoring picks best sentence |
| Insights contain bold/lists | Honcho summaries are raw markdown | `strip_markdown()` removes `**bold**`, `* bullets`, inline code |
| First harvest grabs wrong content | Action-word scoring picks "Major Mistakes" bullet | Scoring prioritizes action words (should, must, always, never) — can grab bullet headers. Consider weighting complete sentences higher. |

## Lessons from First Harvest (2026-04-12)

- Honcho summaries are LARGE markdown blocks (1000+ chars). The extraction pipeline
  must distill these aggressively or you inject noise.
- Action-word scoring works but can over-weight bullet headers that contain strong words
  (e.g., "**Major Mistakes:**" scores high but isn't a useful insight).
- `strip_markdown()` is essential — without it, injected entries contain `**bold**`,
  `* bullets`, and `inline code` that look wrong in MEMORY.md.
- The 2-per-cycle rate limit is critical. First harvest would have injected 3 entries
  (1100+ chars) without it.
- MEMORY.md jumped from 45.7% → 61.9% on first harvest. The 70% threshold prevented
  a second injection from causing overflow.

## Debugging Lesson: "Metrics Haven't Changed" (Timing Artifacts)

When a user reports "the metrics haven't changed all day" but the code looks correct:

**Check the timing, not the code.** Cron reports capture a snapshot at run time.
If an event happens BETWEEN reports, the earlier report shows stale values.

Example from 2026-04-12:
- 23:00 report: MEMORY.md = 1904/2200 (86.5%), overflow successes = 0
- 23:06: overflow triggered, trimmed to 1723/2200 (78.3%)
- User sees 23:00 report and thinks "metrics stuck at 86.5%"
- Reality: metrics DID change, but the report was already delivered

**The question to ask:** "Did the report run BEFORE or AFTER the event?"
Not: "Why isn't the code working?"

**Also check:** Are two different timestamp formats in play? Overflow success log uses
`%Y-%m-%d %H:%M:%S` but failure log uses `%Y-%m-%dT%H:%M:%S.%f`. If the parser only
handles one format, entire log files get silently skipped (71 failures showed as 0).

## Architecture Lesson: Shared Memory

The Seven profiles (Ada, Makeda, Amara, Lakshmi, Shifa, Adila, Sayeeda) share the
same MEMORY.md. They do NOT have isolated per-agent memory files. Only Honcho
tables may be per-agent.

This means:
- Insights injected into MEMORY.md benefit ALL agents automatically
- No cross-profile broadcast needed
- The learning loop is team-wide by default
- Don't assume isolation when designing memory features

## Context7 Research

Based on agentmemory's 4-tier consolidation model:
- **Working** → conversation context (ephemeral)
- **Episodic** → MEMORY.md entries (specific events)
- **Semantic** → Honcho deriver insights (distilled knowledge)
- **Procedural** → skills system (learned patterns)

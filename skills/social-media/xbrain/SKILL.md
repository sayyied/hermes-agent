---
name: xbrain
description: "Use and integrate VGonPa/xbrain: local X/Twitter bookmarks and own posts into an Obsidian wiki without paid X API bookmark credits."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [x, twitter, bookmarks, obsidian, wiki, xbrain, cost-saving, social-media]
    related_skills: [x-bookmarks, llm-wiki]
    source: https://github.com/VGonPa/xbrain
---

# XBrain Integration Skill

Use this when Travis asks about replacing `x-bookmarks`, reducing X API bookmark cost, extracting X/Twitter bookmarks into Obsidian, or using `VGonPa/xbrain`.

## Current Assessment

XBrain is a strong candidate to replace the expensive X API bookmark extraction backend, but it is not a one-command replacement for the full Hermes `x-bookmarks` digest workflow.

Best architecture for Travis:

1. XBrain owns extraction and durable local corpus storage.
2. XBrain generates Obsidian-compatible item/topic/index pages into a quarantine subfolder of the canonical wiki.
3. Hermes reads XBrain `data/items.json` or generated markdown to produce the existing action-first Telegram digest, recommendations, and content recycling.
4. After the verified 2026-06-05 pilot, the old paid/API `x-bookmarks` registry job is paused and XBrain runs as the local-first daily extraction backend.

Canonical wiki path: `/home/tcf/.hermes/obsidian/vault/wiki`.

Relevant wiki docs already created:

- `raw/articles/xbrain-github-analysis-2026-06-05.md`
- `concepts/xbrain-x-bookmark-obsidian-ingestion.md`
- `comparisons/x-bookmarks-current-vs-xbrain-candidate.md`
- `projects/xbrain-hermes-daily-extraction-plan-2026-06-05.md`

Detailed operational references in this skill:

- `references/hermes-daily-extraction-pilot-2026-06-05.md`
- `references/topic847-cron-cutover-and-bounded-backfill-2026-06-06.md` — topic-847 failure delivery, old x-bookmarks crontab cleanup, and bounded-vs-backfill extraction lessons.
- `references/recent100-backfill-and-rendering-policy-2026-06-06.md` — manual recent-N backfill procedure, merge/dedupe behavior, and the extraction-count vs markdown-note-count distinction.

Current verified runtime state:

- Local install: `/home/tcf/tools/xbrain`
- Travis fork branch: `https://github.com/sayyied/xbrain/tree/hermes-daily-extraction-caps`
- Cron-safe patch commit: `f6009af`
- Wrapper: `/home/tcf/.hermes/scripts/xbrain_daily.py`
- Output: `/home/tcf/.hermes/obsidian/vault/wiki/tools/xbrain/x-knowledge`
- Hermes cron registry job: `66bfbaedd383`, daily `15 7 * * *`, no-agent, delivery `telegram:-1003896236703:847`
- Direct crontab fallback: daily `15 7 * * *`, logs to `/home/tcf/.hermes/cron/output/xbrain-daily.log`, with `XBRAIN_FAILURE_TELEGRAM=1` so failures are sent to Telegram topic 847 if the Hermes scheduler path is unavailable
- Old paid/API job paused: `ae480ba76f7c`
- Old paid/API direct crontab fallback removed after verification; when stopping x-bookmarks, always check both Hermes registry and `crontab -l`, then check active processes.

Daily XBrain cron is intentionally a bounded recent-slice extractor, not a full historical backfill. Initial counts like 20 records mean “records captured from the recent/top bookmarks timeline under conservative scroll caps,” not “all bookmarks” and not necessarily “first-ever bookmarks.” For a full history pull, run a separate watched/manual backfill with higher scroll limits; do not put unbounded scrolling in the daily cron.

## What XBrain Does

Repository: `https://github.com/VGonPa/xbrain`
Inspected commit: `ea43d82` from 2026-05-23.

Pipeline:

1. `xbrain extract` — uses Playwright and authenticated X session to intercept internal GraphQL responses for `Bookmarks` and `UserTweets`.
2. `xbrain fetch` — fetches linked articles/threads, uses Trafilatura and optional Firecrawl fallback.
3. `xbrain vocab` — LLM induces a closed topic taxonomy.
4. `xbrain enrich` — LLM writes summary and topic assignments per item.
5. `xbrain topics` — LLM synthesizes topic overview pages.
6. `xbrain generate` — deterministic markdown render into Obsidian.

Key invariant: `data/items.json` is the source of truth; markdown is derived and disposable.

## Cost Advantage

Current `x-bookmarks` can hit X API v2 paid bookmark endpoint/credits. XBrain does not use the paid bookmark API by default. It uses a local logged-in browser session and internal GraphQL traffic.

LLM modes:

- `claude-code`: default worksheet mode, no separate API cost if Claude Code subscription is already available.
- `manual`: no API, hand-filled worksheet.
- `api`: Anthropic API, unattended but paid.

For Travis, default to no paid API unless explicitly approved.

## Safe Pilot Plan

Do not install directly into production cron first. Pilot in quarantine.

Recommended local path:

```bash
mkdir -p /home/tcf/tools
cd /home/tcf/tools
git clone https://github.com/VGonPa/xbrain.git
cd xbrain
```

Install:

```bash
uv venv
uv pip install -e ".[dev]" --index-url https://pypi.org/simple
uv run playwright install chromium
```

Config:

```bash
cp config.toml.example config.toml
```

Suggested config values:

```toml
[paths]
vault = "/home/tcf/.hermes/obsidian/vault/wiki"
output_subdir = "tools/xbrain/x-knowledge"
data_dir = "data"

[x]
handle = "<travis_x_handle_without_at>"

[enrich]
executor = "manual"
model = "claude-haiku-4-5-20251001"

[vocab]
target_count = 45

[topics]
resynth_threshold = 25

[output]
language = "English"
topic_style = "wikilink"
```

Authentication options:

```bash
uv pip install browser-cookie3 --index-url https://pypi.org/simple
.venv/bin/python scripts/import_chrome_session.py
```

or:

```bash
uv run xbrain login
```

Bounded pilot:

```bash
uv run xbrain extract --source bookmarks --since 2026-06-01
uv run xbrain fetch --since 2026-06-01
uv run xbrain generate --since 2026-06-01
uv run xbrain status
```

Then review generated markdown under:

`/home/tcf/.hermes/obsidian/vault/wiki/tools/xbrain/x-knowledge/`

## Manual Backfill and Count Interpretation

For daily cron, keep extraction bounded and incremental. For a one-time manual recent-N backfill, do **not** pass the existing store ids as `known_ids` into `extract_source`; otherwise the scraper stops at the already-captured top bookmark and never reaches older recent items. Instead, run a watched, bounded manual scrape with `known_ids=set()`, preserve timeline/parser order, take the first N visible records, then merge with `merge_items()` so existing ids are excluded without overwriting.

Always backup `data/items.json` and `data/state.json` before manual mutation, and create the XBrain daily lock while the manual scrape runs so cron does not overlap.

When reporting results, separate:

- Extracted/stored records: `len(/home/tcf/tools/xbrain/data/items.json)`.
- Generated individual notes: markdown files under `x-knowledge/items/`.

XBrain's current generator only writes individual notes for items with links or enrichment. Text/media-only bookmarks are still valid extracted records, but may only appear in `_index.md`/`log.md` unless generation is patched. For Travis's Obsidian use case, prefer a wrapper/patch that emits lightweight notes for every bookmark.

See `references/recent100-backfill-and-rendering-policy-2026-06-06.md` for the exact recent-100 backfill pattern and verification.

## Hermes Wrapper Direction

After pilot success, build a wrapper that:

1. Runs mechanical XBrain stages: `extract`, `fetch`, `generate`.
2. Reads new items from `data/items.json` or generated item markdown.
3. Produces the same action-first digest style as `x-bookmarks`:
   - category;
   - summary;
   - why Travis saved it;
   - agent-executable next action;
   - content recycling candidates.
4. Avoids paid X API calls.
5. Saves state after successful digest generation, not before.

## Guardrails / Risks

- XBrain uses X internal/non-public endpoints via browser session traffic. This saves money but has ToS/account-risk uncertainty.
- Cookies/session expire; plan for auth refresh.
- Requires Python 3.12+ and Playwright/Chromium.
- Generated markdown should stay in a quarantine subfolder until quality is approved.
- Do not delete existing `x-bookmarks` until at least one verified local extraction and one useful generated wiki output are produced.

## Verification Notes

2026-06-05 pilot verification in Travis's environment:

- Installed with Python 3.12 + `uv` under `/home/tcf/tools/xbrain`.
- Installed Playwright Chromium.
- Imported local Chrome X cookies with `scripts/import_chrome_session.py`; storage state has `auth_token` and `ct0`.
- Full upstream suite passed after local patch: `358 passed in 4.64s`.
- Bounded extraction smoke succeeded: `bookmark: 8 nuevos items`.
- Fetch/generate succeeded and wrote markdown under the quarantine output folder.
- Wrapper smoke succeeded: `Items: 8 -> 20 (12 new)`, initially generated 8 markdown files under the upstream link/enrichment-only note policy.
- 2026-06-06 continuity correction: Travis requires every extracted bookmark to live visibly in the Wiki vault. The local fork now patches `src/xbrain/generate.py::_has_note()` to always return `True`, so text/media-only bookmarks also get lightweight notes. After manual recent-100 extraction and regeneration, verification showed `json_items=100`, `item_notes=100`, `missing=0`, `orphans=0`, and `_index.md` reports `Con nota propia: 100`.
- Immediate second wrapper run exited 0 with empty stdout, proving healthy no-op silence.
- `py_compile`, `pytest tests/test_generate.py -q`, `git diff --check`, and marker scan passed for the patch/wrapper.

Important implementation detail: upstream extraction can hang under cron if X keeps producing GraphQL responses. Use fork branch `hermes-daily-extraction-caps` or equivalent environment caps:

```bash
XBRAIN_SETTLE_MS=3000 \
XBRAIN_SCROLL_PAUSE_MIN_MS=1000 \
XBRAIN_SCROLL_PAUSE_MAX_MS=1500 \
XBRAIN_MAX_IDLE_SCROLLS=2 \
XBRAIN_MAX_SCROLLS=8 \
XBRAIN_NAV_TIMEOUT_MS=30000 \
uv run xbrain extract --source bookmarks
```

---
name: x-bookmarks
description: >
version: 3.0.0
author: Imported from OpenClaw, enhanced by Sayeeda
license: MIT
metadata:
  hermes:
    tags: []
    related_skills: []
    source: openclaw
---

# X Bookmarks v2

Turn X/Twitter bookmarks from a graveyard of good intentions into actionable work.

**Core philosophy:** Don't just summarize — propose actions the agent can execute.

## Data Source Selection

This skill supports **two backends**. Pick the first one that works:

### 1. bird CLI (preferred if available)
- Fast, no API key needed, uses browser cookies
- Install: `npm install -g bird-cli`
- Test: `bird whoami` — if this prints a username, you're good

### 2. X API v2 (fallback)
- Works without bird CLI
- Requires an X Developer account + OAuth 2.0 app
- Setup: see [references/auth-setup.md](references/auth-setup.md) → "X API Setup"

### Auto-detection logic

```
1. Check if `bird` command exists → try `bird whoami`
2. If bird works → use bird CLI path
3. If not → check for X API tokens (~/.config/x-bookmarks/tokens.json)
4. If tokens exist → use X API path (auto-refresh)
5. If neither → guide user through setup (offer both options)
```

## Fetching Bookmarks

### Via bird CLI

```bash
# Latest 20 bookmarks (default)
bird bookmarks --json

# Specific count
bird bookmarks -n 50 --json

# All bookmarks (paginated)
bird bookmarks --all --json

# With thread context
bird bookmarks --include-parent --thread-meta --json

# With Chrome cookie auth
bird --chrome-profile "Default" bookmarks --json

# With manual tokens
bird --auth-token "$AUTH_TOKEN" --ct0 "$CT0" bookmarks --json
```

If user has a `.env.bird` file or env vars `AUTH_TOKEN`/`CT0`, source them first: `source .env.bird`

### Via X API v2

```bash
# First-time setup (opens browser for OAuth)
python3 scripts/x_api_auth.py --client-id "YOUR_CLIENT_ID" --client-secret "YOUR_SECRET"

# Fetch bookmarks (auto-refreshes token)
python3 scripts/fetch_bookmarks_api.py -n 20

# All bookmarks
python3 scripts/fetch_bookmarks_api.py --all

# Since a specific tweet
python3 scripts/fetch_bookmarks_api.py --since-id "1234567890"

# Pretty print
python3 scripts/fetch_bookmarks_api.py -n 50 --pretty
```

The API script outputs the **same JSON format** as bird CLI, so all downstream workflows work identically.

**Token management is automatic:** tokens are stored in `~/.config/x-bookmarks/tokens.json` and refreshed via the saved refresh_token. If refresh fails, the agent should guide the user to re-run `x_api_auth.py`.

### Environment variable override

If the user already has a Bearer token (e.g., from another tool), they can skip the OAuth dance:
```bash
X_API_BEARER_TOKEN="your_token" python3 scripts/fetch_bookmarks_api.py -n 20
```

## JSON Output Format (both backends)

Each bookmark returns:
```json
{
  "id": "tweet_id",
  "text": "tweet content",
  "createdAt": "2026-02-11T01:00:06.000Z",
  "replyCount": 46,
  "retweetCount": 60,
  "likeCount": 801,
  "bookmarkCount": 12,
  "viewCount": 50000,
  "author": { "username": "handle", "name": "Display Name" },
  "media": [{ "type": "photo|video", "url": "..." }],
  "quotedTweet": { "id": "..." }
}
```

## Core Workflows

### 1. Action-First Digest (Primary Use Case)

The key differentiator: don't just summarize, **propose actions the agent can execute**.

1. Fetch bookmarks (bird or API, auto-detected)
2. Parse and categorize by topic (auto-detect: crypto, AI, marketing, tools, personal, etc.)
3. For EACH category, propose specific actions:
   - **Tool/repo bookmarks** → "I can test this, set it up, or analyze the code"
   - **Strategy/advice bookmarks** → "Here are the actionable steps extracted — want me to implement any?"
   - **News/trends** → "This connects to [user's work]. Here's the angle for content"
   - **Content ideas** → "This would make a great tweet/video in your voice. Here's a draft"
   - **Questions/discussions** → "I can research this deeper and give you a summary"
4. Flag stale bookmarks (>2 weeks old) — "Use it or lose it"
5. Deliver categorized digest with actions

Format output as:
```
📂 CATEGORY (count)
• Bookmark summary (@author)
→ 🤖 I CAN: [specific action the agent can take]
```

### 2. Scheduled Digest (Cron)

Set up a recurring bookmark check. Suggest this cron config to the user:

```
Schedule: daily or weekly
Payload: "Check my X bookmarks for new saves since last check.
  Fetch bookmarks, compare against last digest, summarize only NEW ones.
  Categorize and propose actions. Deliver to me."
```

Track state by saving the most recent bookmark ID processed. Store in workspace:
`memory/bookmark-state.json` → `{ "lastSeenId": "...", "lastDigestAt": "..." }`

### 3. Content Recycling

When user asks for content ideas from bookmarks:
1. Fetch recent bookmarks
2. Identify high-engagement tweets (>500 likes) with frameworks, tips, or insights
3. Rewrite key ideas in the user's voice (if voice data available)
4. Suggest posting times based on the bookmark's original engagement

### 4. Pattern Detection

When user has enough bookmark history:
1. Fetch all bookmarks (`--all`)
2. Cluster by topic/keywords
3. Report: "You've bookmarked N tweets about [topic]. Want me to go deeper?"
4. Suggest: research reports, content series, or tools based on patterns

### 5. Bookmark Cleanup

For stale bookmarks:
1. Identify bookmarks older than a threshold (default: 30 days)
2. For each: extract the TL;DR and one actionable takeaway
3. Present: "Apply it today or clear it"
4. User can unbookmark via: `bird unbookmark <tweet-id>` (bird only)

## Error Handling

| Error | Cause | Fix |
|-------|-------|-----|
| `bird: command not found` | bird CLI not installed | Use X API path instead, or `npm i -g bird-cli` |
| "No Twitter cookies found" | Not logged into X in browser | Log into x.com in Chrome/Firefox, or use X API |
| EPERM on Safari cookies | macOS permissions | Use Chrome/Firefox or X API instead |
| Empty results | Cookies/token expired | Re-login or re-run `x_api_auth.py` |
| Rate limit (429) | Too many API requests | Wait and retry, use `--count` to limit |
| "No X API token found" | Haven't run auth setup | Run `x_api_auth.py --client-id YOUR_ID` |
| Token refresh failed | Refresh token expired | Re-run `x_api_auth.py` to re-authorize |

## Cron Implementation (Production)

The cron pipeline runs daily at 7am via `x-bookmarks-cron.sh`:
```
cron.sh (PID lock) → x-bookmarks-workflow.py → x-bookmarks-digest.py → Telegram
```

### Key Files
- `~/.hermes/cron/x-bookmarks-cron.sh` — Shell wrapper with PID lock
- `~/.hermes/cron/x-bookmarks-workflow.py` — Orchestrator (runs digest, sends to Telegram via HTML API, saves history)
- `~/.hermes/cron/x-bookmarks-digest.py` — Main analysis engine (fetch, categorize, LLM analyze, generate reports)
- `~/.hermes/cron/x_bookmarks_llm_analysis.py` — LLM module (OpenRouter MiMo, free)
- `~/.hermes/cron/state/x-bookmarks-state.json` — Dedup state (processed_ids, last_seen_id)
- `~/.hermes/docs/x-bookmarks-analysis-{date}.md` — Daily markdown reports

### LLM Backend: Nous MiMo (v3.0+)

**Model:** `xiaomi/mimo-v2-pro` via Nous inference API (not OpenRouter).
**Auth:** Reads `agent_key` from `~/.hermes/auth.json` → `providers.nous.agent_key`. Base URL: `https://inference-api.nousresearch.com/v1`. NOT from `.env`.

**Reasoning token handling (CRITICAL):** MiMo is a reasoning model. It spends tokens on "thinking" before producing output. Key gotchas:
- `max_tokens` must be 4000+ (not 1500) — need budget for reasoning AND content
- When `max_tokens` is too low, `message.content` is `null` — all tokens went to reasoning
- Solution: extract JSON from `message.reasoning` field using brace-depth matching
- Always try `content` first, fall back to reasoning extraction

```python
content = message.get('content', '') or ''
if not content.strip():
    reasoning = message.get('reasoning', '') or ''
    if '{' in reasoning and '}' in reasoning:
        start = reasoning.index('{')
        depth = 0
        for i in range(start, len(reasoning)):
            if reasoning[i] == '{': depth += 1
            elif reasoning[i] == '}':
                depth -= 1
                if depth == 0:
                    content = reasoning[start:i+1]
                    break
```

**API call pattern:**
```python
import json, urllib.request
auth = json.loads((Path.home() / '.hermes' / 'auth.json').read_text())
api_key = auth['providers']['nous']['agent_key']
base_url = auth['providers']['nous']['inference_base_url']
# POST to {base_url}/chat/completions with Bearer {api_key}
```

### Dedup System
- State file tracks `processed_ids` (list of tweet IDs already analyzed)
- Filter: `new_bookmarks = [bm for bm in bookmarks if bm['id'] not in processed_ids]`
- Cap at 500 IDs to prevent unbounded growth
- When no new bookmarks, sends minimal "no new bookmarks" message
- State file: `~/.hermes/cron/state/x-bookmarks-state.json`

### Content Recycling (v3.0+)
For bookmarks with 500+ likes from the top-5 LLM-analyzed, generates 2 tweet drafts in the user's voice. Uses a dedicated prompt that:
- Extracts the core insight, not the wording
- Adds the user's angle (their projects, their perspective)
- Keeps under 280 chars, no hashtags/emojis
- Higher temperature (0.7) for creative writing

Drafts saved to `docs/tweet-drafts-YYYY-MM-DD.md` for review. Best draft previewed inline in Telegram digest.

### Telegram Output (HTML format, v3.0+)
- Uses `parse_mode: "HTML"` via Telegram Bot API directly (not through hermes gateway)
- Clickable author links: `<a href="url">@author</a>`
- Priority indicators: 🔴 (8+), 🟡 (5-7), 🟢 (<5)
- Source tags: 🧠 LLM analysis, ⚡ rule-based
- Stale alerts: ⏳ {days}d old for bookmarks >14 days
- Agent recommendations: 🤖 **Ada:** (one per entry)
- Header shows: 📊 N analyzed | 🆕 N new
- Content recycling section: ♻️ Tweet Drafts Ready

### Dynamic Context
- `_load_travis_context()` tries `~/.hermes/USER.md` first
- Falls back to hardcoded static context if USER.md unavailable
- Keeps prompt under 2000 chars for context

## Cron Implementation (Active)

The daily cron implementation lives at:
- `~/.hermes/cron/x-bookmarks-cron.sh` — PID-locked shell wrapper
- `~/.hermes/cron/x-bookmarks-workflow.py` — Orchestrator: digest → Telegram → history
- `~/.hermes/cron/x-bookmarks-digest.py` — Main analysis engine
- `~/.hermes/cron/x_bookmarks_llm_analysis.py` — LLM analysis via Nous MiMo

### What the cron does (daily at 7am)
1. Fetches 15 latest bookmarks via X API v2
2. Dedup: skips already-analyzed IDs (tracked in state file, capped at 500)
3. Top 5 by engagement → deep LLM analysis (MiMo via Nous API, max_tokens=4000)
4. Rest → quick rule-based categorization
5. High-engagement bookmarks (500+ likes) → content recycling (2 tweet drafts each)
6. Saves markdown report to `docs/x-bookmarks-analysis-YYYY-MM-DD.md`
7. Saves tweet drafts to `docs/tweet-drafts-YYYY-MM-DD.md`
8. Sends HTML-formatted digest to Telegram (thread 847)

### LLM Backend: Nous MiMo (v3.0)
Uses `xiaomi/mimo-v2-pro` via Nous inference API. Auth from `auth.json` (`providers.nous.agent_key`), NOT from `.env` or OpenRouter. MiMo is a reasoning model — needs 4000 max_tokens, content may be in `reasoning` field not `content`. See reasoning token handling section above.

### Content Recycling
For bookmarks with 500+ likes, generates 2 tweet drafts in Travis's voice. Drafts reference his projects (vectorninja, The Seven, self-hosted). Saved to `docs/tweet-drafts-YYYY-MM-DD.md` for review before posting via `/twitter-post`.

### Telegram Output (HTML)
Uses `<b>`, `<a href>`, `<i>` tags. Shows: priority emoji (🔴🟡🟢), LLM vs rule-based indicator (🧠⚡), stale bookmark alerts (⏳), agent recommendations, and tweet draft previews.

### State Tracking
`~/.hermes/cron/state/x-bookmarks-state.json`:
```json
{
  "last_seen_id": "tweet_id",
  "last_digest_at": "ISO timestamp",
  "processed_ids": ["id1", "id2", ...]  // capped at 500
}
```

## Pitfalls (Learned the Hard Way)

1. **MiMo max_tokens too low** — Setting 1500 gives `null` content. MiMo uses reasoning tokens for "thinking" before generating output. Budget 4000+ for analysis, 2000+ for content recycling.

2. **MiMo content in reasoning field** — When `message.content` is null, the actual response JSON may be embedded in `message.reasoning`. Must extract using brace-depth matching, not string find.

3. **Nous auth is NOT in `.env`** — The `OPENROUTER_API_KEY` approach doesn't work. Nous credentials live in `~/.hermes/auth.json` at `providers.nous.agent_key`. Read from there directly.

4. **Dedup state unbounded growth** — Without capping `processed_ids`, the state file grows forever. Cap at 500 (last ~33 days of bookmarks at 15/day).

5. **Telegram HTML parsing** — `<a href="url">text</a>` must use double quotes. Single quotes or unquoted URLs break. Newlines in HTML are fine.

6. **Container name suffixes** — Docker Compose containers have `-1` suffix (e.g., `honcho-api-1`). Match exact names or use substring matching.

## Tips

- Start with `-n 20` for quick digests, `--all` for deep analysis
- bird: Use `--include-parent` for thread context on replies
- API: includes `bookmarkCount` and `viewCount` (bird may not)
- Bookmark folders supported via bird `--folder-id <id>`
- Both backends output identical JSON — workflows are backend-agnostic
- To test: `cd ~/.hermes/cron && python3 x-bookmarks-digest.py`
- To reset dedup state: delete `~/.hermes/cron/state/x-bookmarks-state.json`
- To test content recycling: `python3 -c "from x_bookmarks_llm_analysis import generate_content_recycle; print(generate_content_recycle({'author':'test','text':'...','likes':1000}))"`

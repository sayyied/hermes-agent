---
name: social-to-academic-bridge
description: Research social media claims/posts by bridging them to academic literature. Handles X/Twitter content extraction (login walls) and arXiv/Semantic Scholar search with rate-limit-aware patterns.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, twitter, arxiv, social-media, literature-review]
    category: research
    related_skills: [arxiv, research-pipeline]
---

# Social-to-Academic Bridge

Extract content from social media (especially X/Twitter) and find related academic research. Designed for the pattern: "Someone posted an interesting claim — is there peer-reviewed work on this?"

## When to Use

- User shares an X/Twitter post and asks for academic validation
- Need to fact-check or contextualize social media claims with research
- Finding papers related to an emerging topic trending on social media

## Step 1: Extract X/Twitter Content

X.com requires login. Use these fallbacks in order:

### Option A: xcancel.com (best current proxy)
```
browser_navigate(url="https://xcancel.com/i/status/{POST_ID}")
# If verification wall appears:
browser_click(ref="click here" link)
# Wait for redirect to actual content
browser_snapshot(full=true)
```

### Option B: Nitter (often down)
```
browser_navigate(url="https://nitter.net/i/status/{POST_ID}")
```

### Option C: Thread reader / article link
If the post quotes an article, extract the article URL from the post text and use `web_extract` directly.

### Pitfalls
- **nitter is frequently down** — don't spend more than 1 attempt on it
- **xcancel verification** — always click the "click here" verification link; the content loads after redirect
- **Do NOT use browser_use tool for X** — it will hit the same login wall. Use xcancel.com as intermediary
- **Thread Reader App** — if it's a long thread, `web_extract` on `threadreaderapp.com` URLs often works

## Step 2: Extract Core Concepts

From the social media post, identify 3-5 distinct research concepts. Example from a post about autonomous agent behavior:
- Self-organizing agents
- Curiosity-driven learning
- Emergent tool creation
- Agent self-curation / pruning
- Intrinsic motivation in AI

## Step 3: Search Academic Literature

### arXiv API (free, no key)

**WORKING query syntax** — use simple `all:keyword` format:
```bash
curl -s "https://export.arxiv.org/api/query?search_query=all:keyword+keyword+keyword&max_results=8&sortBy=submittedDate&sortOrder=descending"
```

**BROKEN syntax** (returns empty XML):
- Quoted phrases: `all:"self-improving" AND agent` — FAILS
- Boolean operators in search_query: `AND`, `OR`, `ANDNOT` — FAILS when combined with quoted phrases
- Complex combined queries with parentheses — FAILS

**Safe pattern**: Run separate simple queries for each concept, then deduplicate:
```bash
# Query 1: broad concept
curl -s "https://export.arxiv.org/api/query?search_query=all:self+organizing+agent+autonomous&max_results=8&sortBy=submittedDate&sortOrder=descending"
# Query 2: different angle
curl -s "https://export.arxiv.org/api/query?search_query=all:curiosity+intrinsic+motivation+agent+learning&max_results=8&sortBy=submittedDate&sortOrder=descending"
# Query 3: specific technique
curl -s "https://export.arxiv.org/api/query?search_query=all:tool+creation+LLM+agent+emergent&max_results=8&sortBy=submittedDate&sortOrder=descending"
```

**XML parsing** (Python stdlib):
```python
import sys, xml.etree.ElementTree as ET
ns = {'a': 'http://www.w3.org/2005/Atom'}
root = ET.parse(sys.stdin).getroot()
for entry in root.findall('a:entry', ns):
    title = entry.find('a:title', ns).text.strip().replace('\n', ' ')
    arxiv_id = entry.find('a:id', ns).text.strip().split('/abs/')[-1]
    summary = entry.find('a:summary', ns).text.strip()[:300]
    print(f'[{arxiv_id}] {title}\n  {summary}...')
```

### Semantic Scholar API (JSON, citation data)

**Rate limits** — stricter than documented:
- No API key: 1 req/sec in theory, but actually 429s after 2-3 rapid calls
- **Safe approach**: 3+ second delays between calls, max 2 calls before pausing
- With API key: 100/sec

```bash
# Search papers
curl -s "https://api.semanticscholar.org/graph/v1/paper/search?query=TOPIC&limit=5&fields=title,authors,year,citationCount,abstract,externalIds"

# Get specific paper by arXiv ID
curl -s "https://api.semanticscholar.org/graph/v1/paper/arXiv:ID?fields=title,citationCount,references"
```

**Rate limit mitigation**:
1. Make arXiv searches first (no rate limit, ~1 req/3s safe)
2. Use Semantic Scholar only for top 3-5 papers found on arXiv
3. Use `sleep 3` between Semantic Scholar calls
4. If 429'd, wait 30 seconds before retry

## Step 4: Synthesize Comparison

Map social media claims to academic findings:

| Social Claim | Academic Support | Gap/Caveat |
|-------------|-----------------|------------|
| Agent sets own goals | AutoAgent (2026): Evolving Cognition | Academic version has structured memory; social version is organic |
| Agent self-prunes | Act Wisely (2026): Meta-cognitive evaluation | Academic version automates pruning; social version requires human signal filter |
| Agent builds tools | Voyager (2023): Skill library | Academic version has structured retrieval; social version is fire-and-forget |

## Step 5: Evaluate Integration Potential

For each finding, assess:
- **Novelty**: Is this genuinely new or well-studied?
- **Reproducibility**: Can we replicate the approach in our system?
- **Relevance**: Does it improve our existing architecture?
- **Risk**: What could go wrong?

## Orchestration Pattern

For deep analysis, parallelize:
```
Subagent 1: Extract X post content (browser + xcancel)
Subagent 2: Search arXiv with 3-4 concept queries (terminal + curl)
Subagent 3: Fetch top papers for deeper analysis (web_extract)
Main: Synthesize all findings into comparison
```

Use `delegate_task` with `tasks=[]` for parallel work.

## Pitfalls

- **arXiv API returns empty XML on syntax errors** — always check for empty response before parsing
- **Semantic Scholar 429s cascade** — once rate-limited, ALL subsequent calls fail for 30+ seconds
- **xcancel.com blocks automated requests intermittently** — if verification fails, wait 10 seconds and retry once
- **Duplicate papers across queries** — always deduplicate by arXiv ID before analysis
- **Old papers dominate relevance** — use `sortBy=submittedDate` for recent work, `sortBy=relevance` for foundational papers (run both)

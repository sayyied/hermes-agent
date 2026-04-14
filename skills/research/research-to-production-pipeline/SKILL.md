---
name: research-to-production-pipeline
description: "Full pipeline: social media post/paper discovery → academic research → parallel production implementation → wiki ingest. Combines social-to-academic-bridge with code integration."
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [research, pipeline, implementation, wiki, production]
    related_skills: [social-to-academic-bridge, research-pipeline, arxiv, llm-wiki]
---

# Research-to-Production Pipeline

End-to-end workflow: discover research → extract implementation details → build production code → ingest into wiki. Unlike research-pipeline (which stops at wiki), this integrates findings directly into a running codebase.

## When to Use

- User shares an interesting post/paper and asks "can we use this?"
- Need to go from academic concept to running code in one session
- Parallel research + implementation (don't wait for research to finish before building)
- Paper has specific formulas/algorithms that map directly to code

## Pipeline Steps

### Step 1: Discover & Extract (Social-to-Academic Bridge)

Use `social-to-academic-bridge` skill for X post extraction + arxiv/Semantic Scholar search.

Key lessons from production use:
- **xcancel.com** is the reliable X frontend (nitter often down)
- **arxiv API**: Use simple `all:keyword` queries only — complex boolean syntax returns empty XML
- **Semantic Scholar**: 429s after 2-3 rapid calls. Space calls 3+ seconds apart, max 2 before pausing
- **Always search 3-4 concept variations** — same topic, different terminology

### Step 2: Extract Implementation Details from Papers

This is the critical step that bridges research and production.

**PDF parsing for formulas:**
```bash
pdftotext /path/to/paper.pdf - | grep -A5 "keyword"
```

Extract specifically:
- Mathematical formulas (decay functions, loss functions, reward equations)
- Algorithm pseudocode (especially numbered steps)
- Hyperparameter defaults (learning rates, thresholds, decay constants)
- Ablation study results (what worked vs what didn't)
- Specific results numbers (e.g., "reduced from 98% to 2%")

**Map to existing codebase:**
- Which files in the codebase correspond to each paper component?
- What's the integration point? (new file, patch existing, or extend?)
- What's the minimal viable implementation?

### Step 3: Build Implementation (PARALLEL with research)

**Key pattern: Don't wait for research to finish.**

Launch a subagent for deep paper analysis while you start building:
```
delegate_task(
    goal="Deep analysis of [paper] for implementation details",
    toolsets=["terminal", "file", "web"],
)
# Meanwhile, start building the implementation with what you already know
```

The subagent extracts formulas and details. You build the code structure. By the time the subagent returns, you have both the details and the skeleton — just fill in the specifics.

**Implementation checklist:**
1. Create the core module (new .py file)
2. Write unit tests inline (test immediately)
3. Integrate into existing system (patch existing files)
4. Test end-to-end
5. Save as skill if non-trivial

### Step 4: Wiki Ingest (Use research-pipeline + llm-wiki)

Follow `llm-wiki` skill for wiki operations. Specific additions for production pipelines:

**Pages to create:**
1. **Concept page** — The abstract idea (e.g., "thermal-mass-weighted learning")
2. **Entity page** — The specific paper/post (e.g., "Act Wisely / Metis")
3. **Comparison page** — vs related approaches (e.g., "TMV vs Prioritized Experience Replay")
4. **Query page** — The research-to-production pipeline itself (meta-documentation)

**Cross-reference checklist:**
- Every new page links to 2+ existing pages
- Fix any broken wikilinks in existing pages (e.g., `[[meta-cognitive-tool-use]]` → `[[actual-page]]`)
- Update SCHEMA.md if new tag categories needed
- Update index.md with all new pages
- Append to log.md

**Wiki orientation (ALWAYS first):**
```
read_file(wiki/SCHEMA.md)
read_file(wiki/index.md)
read_file(wiki/log.md) [last 30 lines]
search_files(topic) to check existing pages
```

### Step 5: Sync to Learning Systems

After implementation:
- Save skill with `skill_manage(action='create')`
- Sync to GEPA: `sync_new_skills_to_gepa()`
- Update memory with integration details
- Run tests to verify nothing broke

## Orchestration Pattern

```
Main agent (you)
├── Subagent 1: Extract X post content (browser + xcancel)
├── Subagent 2: Search arXiv + Semantic Scholar (terminal)
├── Subagent 3: Deep paper analysis + PDF parsing (terminal + file)
│
├── [PARALLEL] Build implementation #1 (you)
├── [PARALLEL] Build implementation #2 (you)
│
├── Test both implementations
├── Wiki ingest (6 pages: concept, entity, comparison, query)
├── Save skills + sync GEPA
└── Report to user
```

Time savings: Sequential ~90 min → Parallel ~50 min.

## What Makes This Different from research-pipeline

| Dimension | research-pipeline | research-to-production |
|-----------|------------------|----------------------|
| Output | Wiki pages | Wiki pages + production code |
| Research | arxiv only | Social media + arxiv + papers |
| Implementation | None | Direct code integration |
| Parallelism | Sequential steps | Research + build simultaneously |
| Integration | Wiki only | Codebase + wiki + skills + GEPA |

## Pitfalls

- **Don't over-research before building** — 80% of the value is in the first 20% of papers found
- **Build skeleton first, fill in details later** — the subagent will return formulas while you're writing tests
- **Test immediately** — don't wait until "done" to verify the math works
- **Wiki is the LAST step** — code → test → skill → wiki (not the other way around)
- **Semantic Scholar 429s cascade** — if rate-limited, switch to arxiv-only and come back later
- **PDF formulas may not parse cleanly** — `pdftotext` drops mathematical notation; use context clues from surrounding text

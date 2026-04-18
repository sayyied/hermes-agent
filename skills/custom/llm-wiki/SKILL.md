---
name: llm-wiki
description: "Karpathy's LLM Wiki pattern - build persistent knowledge bases where LLMs maintain structured markdown wikis. Works with Obsidian, Cognee, or both. Incrementally compile raw sources into interlinked knowledge."
version: 1.0.0
author: Adapted from karpathy/llm-wiki gist
license: MIT
metadata:
  hermes:
    tags: [knowledge-base, wiki, research, obsidian, cognee, markdown]
    related_skills: [obsidian, cognee-openrouter-setup, autoresearch-claw, karpathy-autoresearch]
    source: github/karpathy/gist
---

# LLM Wiki Skill

Build persistent, compounding knowledge bases using Karpathy's LLM Wiki pattern. Instead of RAG (retrieve on every query), the LLM **incrementally maintains a structured wiki** — cross-references, synthesis, and connections are built once and kept current.

## The Core Idea

**Traditional RAG:** Upload files → Query → LLM retrieves chunks → Answer (no accumulation, rediscovered every time)

**LLM Wiki:** Ingest sources → LLM compiles into wiki → Query against structured knowledge → Answers filed back → Knowledge compounds

> "The wiki is a persistent, compounding artifact. The cross-references are already there. The contradictions have already been flagged. The synthesis already reflects everything you've read."
> — Andrej Karpathy

## Architecture (Three Layers)

```
┌─────────────────────────────────────────────────────────────┐
│  RAW SOURCES (Immutable)                                     │
│  ├── papers/          - PDFs, research papers               │
│  ├── articles/        - Web articles, blog posts            │
│  ├── data/            - CSVs, JSON, datasets                │
│  └── images/          - Diagrams, screenshots               │
├─────────────────────────────────────────────────────────────┤
│  THE WIKI (LLM-Generated)                                    │
│  ├── index.md         - Catalog of all pages                │
│  ├── log.md           - Chronological operation log         │
│  ├── entities/        - People, organizations, concepts     │
│  ├── topics/          - Subject matter articles             │
│  ├── sources/         - Summaries of ingested sources       │
│  ├── comparisons/     - Side-by-side analyses               │
│  └── synthesis/       - Evolving thesis/overview            │
├─────────────────────────────────────────────────────────────┤
│  THE SCHEMA (Configuration)                                  │
│  └── AGENTS.md or CLAUDE.md - Conventions & workflows       │
└─────────────────────────────────────────────────────────────┘
```

## Storage Backends

This skill supports multiple backends (can use one or both):

### Option 1: Obsidian (Recommended for browsing)
- **Best for:** Visual exploration, graph view, daily notes
- **Location:** `~/.hermes/obsidian/vault/` (existing vault) or `~/llm-wiki/` (new)
- **IDE:** Obsidian app with plugins (Graph view, Dataview)
- **Sync:** iCloud, Git, or Obsidian Sync
- **Note:** Your existing vault was migrated from OpenClaw to `~/.hermes/obsidian/vault/`

### Option 2: Cognee (Recommended for semantic search)
- **Best for:** Vector search, knowledge graph, API access
- **Location:** Local Cognee instance (port 8000)
- **Query:** Natural language search over ingested documents
- **Graph:** Entity relationships and concept connections

### Option 3: Both (Linked)
- Use Obsidian for human browsing and editing
- Use Cognee for semantic search and API queries
- Sync between them using this skill

## Usage

### `/llm-wiki init [--backend obsidian|cognee|both]`

Initialize a new LLM wiki:

```bash
/llm-wiki init --backend obsidian
```

Creates structure:
```
~/Obsidian/llm-wiki/
├── raw/                    # Your sources
│   ├── papers/
│   ├── articles/
│   └── images/
├── wiki/                   # LLM-generated
│   ├── index.md
│   ├── log.md
│   ├── entities/
│   ├── topics/
│   ├── sources/
│   ├── comparisons/
│   └── synthesis/
└── AGENTS.md              # Schema/config
```

### `/llm-wiki ingest <source>`

Add a new source to the wiki:

```bash
/llm-wiki ingest https://arxiv.org/abs/2401.12345
/llm-wiki ingest ~/Downloads/paper.pdf
/llm-wiki ingest "Transformer Architecture Overview"  # Creates from scratch
```

**What happens:**
1. Source added to `raw/sources/`
2. LLM reads and extracts key information
3. Creates/updates:
   - `wiki/sources/<source>.md` - Full summary
   - `wiki/entities/` - People, orgs, concepts mentioned
   - `wiki/topics/` - Subject pages
   - `wiki/index.md` - Updated catalog
   - `wiki/log.md` - Entry: `## [2026-04-05] ingest | Paper Title`
4. Cross-references existing wiki pages
5. Flags contradictions with existing knowledge

### `/llm-wiki query <question>`

Ask questions against the compiled wiki:

```bash
/llm-wiki query "What are the key differences between ResNet and DenseNet?"
/llm-wiki query "Summarize the state of few-shot learning in NLP"
/llm-wiki query "Create a comparison table of attention mechanisms"
```

**Output formats (auto-selected or specified):**
- **Markdown page** - Detailed analysis (default)
- **Comparison table** - Side-by-side (`--format table`)
- **Slide deck** - Marp format for presentations (`--format slides`)
- **Chart** - Matplotlib visualization (`--format chart`)
- **Canvas** - Concept map/mind map (`--format canvas`)

**Key feature:** Results can be filed back:
```bash
/llm-wiki query "Compare transformer variants" --save wiki/comparisons/transformers.md
```

### `/llm-wiki lint`

Health check the wiki:

```bash
/llm-wiki lint
```

**Checks for:**
- Contradictions between pages
- Stale claims (newer sources contradict old)
- Orphan pages (no inbound links)
- Missing concept pages (mentioned but not created)
- Missing cross-references
- Data gaps (suggests web searches)

**Output:** `wiki/lint-report.md` with actionable fixes

### `/llm-wiki link` (Cognee + Obsidian Integration)

Bidirectional sync between Obsidian vault and Cognee knowledge graph:

```bash
# Check status
/llm-wiki link status

# Push Obsidian → Cognee (incremental)
/llm-wiki link push

# Push full refresh (clear + re-ingest)
/llm-wiki link push --full

# Pull Cognee → Obsidian (graph export)
/llm-wiki link pull

# Two-way sync
/llm-wiki link sync

# Custom paths
/llm-wiki link push --vault ~/my-vault --cognee-url http://localhost:8000
```

**What it does:**

| Direction | Action | Result |
|-----------|--------|--------|
| **Push** | Markdown → Cognee | Semantic search, knowledge graph, entity extraction |
| **Pull** | Cognee → Markdown | Graph visualization in Obsidian, relationship maps |

**Backend Comparison:**

| Feature | Obsidian | Cognee |
|---------|----------|--------|
| Browse/edit | ✓ Native | Via API |
| Graph view | ✓ Visual | ✓ Queryable |
| Semantic search | Plugins | ✓ Native |
| Entity extraction | Manual | ✓ Auto |
| API access | Limited | ✓ Full |
| Vector search | No | ✓ Yes |

**Recommended workflow:**
1. Use Obsidian for daily browsing, editing, human-friendly graph view
2. Push to Cognee: `/llm-wiki link push` (fast, just stores files)
3. Build knowledge graph: `/llm-wiki link push --cognify` (slow, 1-2 min per file)
4. Query with Cognee search after cognify completes
5. Pull from Cognee to visualize relationships in Obsidian

**Important Notes:**
- **Push only**: Stores raw files in Cognee (fast)
- **Push + cognify**: Builds embeddings and knowledge graph (slow, requires LLM)
- **Search only works after cognify** - that's when embeddings are built
- **Incremental sync**: Only changed files are pushed by default

**Technical details:**
- Vault path: `~/.hermes/obsidian/vault`
- Cognee namespace: `obsidian_wiki`
- Sync state tracked in `.cognee_sync_state.json`
- Cognee uses Ollama for embeddings (nomic-embed-text)

## Workflow Examples

### Research Deep-Dive

```bash
# 1. Initialize
/llm-wiki init --backend both

# 2. Ingest papers (one at a time, stay involved)
/llm-wiki ingest https://arxiv.org/abs/1706.03762  # Attention Is All You Need
/llm-wiki ingest https://arxiv.org/abs/1810.04805  # BERT

# 3. Query and explore
/llm-wiki query "How does BERT's attention differ from the original transformer?"
/llm-wiki query "Create a timeline of transformer architecture evolution" --format slides

# 4. File findings back
/llm-wiki query "What are the tradeoffs between BERT and GPT?" --save wiki/comparisons/bert-vs-gpt.md

# 5. Periodic lint
/llm-wiki lint
```

### Book Reading Companion

```bash
/llm-wiki init --backend obsidian

# After each chapter
/llm-wiki ingest "Chapter 3: The Fellowship" --book "Lord of the Rings"

# Build character pages automatically
/llm-wiki query "Who are the key characters introduced so far and how do they relate?"

# By the end: rich companion wiki like Tolkien Gateway
```

### Business/Team Wiki

```bash
/llm-wiki init --backend cognee

# Ingest meeting transcripts, Slack threads, docs
/llm-wiki ingest ~/meetings/q1-review.txt
/llm-wiki ingest ~/slack-exports/engineering.json

# Query institutional knowledge
/llm-wiki query "What decisions were made about the API redesign in Q1?"
/llm-wiki query "Who is the expert on payment processing?"
```

## The Schema (AGENTS.md)

This file tells the LLM how to maintain your wiki. Customize it for your domain:

```markdown
# LLM Wiki Schema

## Directory Structure
- `raw/` - Immutable sources (I manage these)
- `wiki/` - You manage everything here
  - `entities/` - People, orgs, products
  - `topics/` - Subject matter
  - `sources/` - Source summaries
  - `comparisons/` - Analyses I asked for

## Conventions
- Use [[WikiLinks]] for cross-references
- Tag pages with #status/draft or #status/complete
- Include source citations: [^source-filename]

## Ingest Workflow
1. Read source thoroughly
2. Create `wiki/sources/<name>.md`
3. Update relevant entity/topic pages
4. Update `index.md`
5. Append to `log.md`
6. Flag contradictions for my review

## Query Workflow
1. Read `index.md` to find relevant pages
2. Read those pages
3. Synthesize answer
4. Offer to save result as new wiki page
```

## Integration with Other Skills

**Works with:**
- **autoresearch-claw** - Auto-ingest papers from arXiv searches
- **karpathy-autoresearch** - Deep paper analysis → filed into wiki
- **obsidian** - Direct wiki management
- **cognee-openrouter-setup** - Knowledge graph backend
- **arxiv** - Direct paper downloads

**Example pipeline:**
```
1. /autoresearch-claw search "transformer efficiency"
2. /llm-wiki ingest <top-5-papers>
3. /karpathy-autoresearch deep-read <most-important>
4. /llm-wiki query "Synthesize findings" --save wiki/synthesis/transformer-efficiency.md
5. /llm-wiki lint  # Check for gaps
```

## Tips

- **Start small** - 5-10 sources, grow organically
- **Stay involved** - Review ingestions, guide emphasis
- **File everything** - Queries, comparisons, analyses → all go back to wiki
- **One source at a time** (initially) - Understand the pattern before batch-ingesting
- **Evolve the schema** - Update AGENTS.md as you learn what works
- **Use Obsidian Web Clipper** - Quickly capture web articles to raw/

## Why This Over RAG?

| Aspect | RAG | LLM Wiki |
|--------|-----|----------|
| Knowledge | Rediscovered every query | Compiled once, kept current |
| Cross-references | Generated on demand | Already built and maintained |
| Contradictions | May miss | Flagged during ingest |
| Synthesis | Fresh every time | Evolves, reflects all sources |
| Exploration | Ephemeral (chat history) | Compounds (filed to wiki) |
| Scale | Needs embedding infra | Works to ~100s sources without |

## Further Reading

- Original gist: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
- Karpathy's tweet thread on the concept
- Obsidian: https://obsidian.md
- Cognee: https://github.com/topoteretes/cognee

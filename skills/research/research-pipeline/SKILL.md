---
name: research-pipeline
description: "End-to-end research pipeline: arXiv search → AutoResearchClaw analysis → LLM Wiki storage. Run deep literature reviews on any topic and persist findings in a structured knowledge base."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, pipeline, arxiv, literature-review, wiki, knowledge-base]
    category: research
    related_skills: [arxiv, autoresearch-claw, llm-wiki]
    config:
      - key: wiki.path
        description: Path to the LLM Wiki knowledge base directory
        default: "~/wiki"
        prompt: Wiki directory path
---

# Research Pipeline

End-to-end research workflow: discover papers → analyze and cross-reference → store in wiki.

Combines three skills into a single orchestrated pipeline:
1. **arxiv** — Search and retrieve papers (free, no API key)
2. **autoresearch-claw** — Analyze, compare, synthesize findings
3. **llm-wiki** — Store synthesized knowledge persistently

## When to Use

- Deep literature review on a topic
- Building a knowledge base from academic sources
- Comparing approaches across multiple papers
- Tracking a research area over time

## Pipeline Steps

### Step 1: Search arXiv

Use targeted queries with the arxiv skill:

```bash
# Multiple queries for broad coverage
python scripts/search_arxiv.py "GROUP RELATIVE POLICY OPTIMIZATION" --max 20 --sort date
python scripts/search_arxiv.py "GRPO reinforcement learning LLM" --max 10
python scripts/search_arxiv.py "DeepSeek GRPO" --max 10

# For citation impact, use Semantic Scholar
curl -s "https://api.semanticscholar.org/graph/v1/paper/arXiv:ID?fields=citationCount,referenceCount,year"
```

Key parameters:
- `--sort date` for latest, `--sort relevance` for most relevant
- `--max 20-30` per query (balance coverage vs. analysis depth)
- Run 3-5 complementary queries to cover the topic

### Step 2: Analyze Papers (AutoResearchClaw)

For each paper or cluster of papers:

1. **Read abstracts** — `web_extract(urls=["https://arxiv.org/abs/ID"])`
2. **Read full papers** — `web_extract(urls=["https://arxiv.org/pdf/ID"])`
3. **Cross-reference** — Semantic Scholar references and citations
4. **Extract and compare**:
   - Key contributions
   - Methodology differences
   - Results and benchmarks
   - Limitations
   - Future directions

5. **Synthesize**:
   - Group papers by subtopic
   - Identify consensus vs. debate
   - Find research gaps
   - Track the evolution of ideas

### Step 3: Store in LLM Wiki

Follow the llm-wiki skill for wiki operations. Create:

1. **Raw sources** — Save paper content to `raw/papers/`
2. **Concept pages** — One per major idea (algorithm, technique, framework)
3. **Entity pages** — One per key organization/author/model
4. **Comparison pages** — Side-by-side analyses
5. **Literature review** — Comprehensive overview page
6. **Update index.md and log.md** — Always

## Wiki Initialization

If no wiki exists, create one:

```bash
mkdir -p ~/wiki/{raw/{papers,articles,transcripts,assets},entities,concepts,comparisons,queries}
```

Then write SCHEMA.md, index.md, log.md per the llm-wiki skill.

## Orchestration Pattern

For complex topics, use subagents for parallel work:

```
Main agent (you)
├── Subagent 1: Search arXiv + gather papers
├── Subagent 2: Read and analyze top papers
├── Subagent 3: Create wiki pages
└── Main: Synthesize final literature review
```

Use `delegate_task` with `tasks=[]` for batch parallel work.

## Quality Checks

Before considering the pipeline complete:

- [ ] At least 10 papers analyzed
- [ ] Literature review covers: origin, variants, comparisons, applications, open problems
- [ ] Wiki has cross-referenced pages (every page links to 2+ others)
- [ ] index.md and log.md updated
- [ ] SCHEMA.md defines the domain and conventions

## Pitfalls

- **arXiv API rate limits**: Wait 3 seconds between requests
- **Semantic Scholar rate limits**: 1 req/sec without API key (100/sec with key)
- **PDF parsing**: web_extract handles PDFs but large papers may truncate
- **Wiki always first**: Read SCHEMA.md + index.md + log.md before adding to an existing wiki
- **Don't skip cross-referencing**: The synthesis is what makes the wiki valuable vs. a pile of summaries

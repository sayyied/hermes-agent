---
name: autoresearch-claw
description: "Automated research paper analysis and literature review. Search arXiv, download papers, extract key findings, and generate comprehensive literature reviews with AutoResearchClaw."
version: 1.0.0
author: Adapted from aiming-lab/AutoResearchClaw
license: MIT
metadata:
  hermes:
    tags: [research, papers, arxiv, literature-review, ai, pipeline]
    category: research
    related_skills: [arxiv, llm-wiki]
    source: github/aiming-lab/AutoResearchClaw
---

# AutoResearchClaw Skill

Automated research assistant for comprehensive literature review and paper analysis. Search academic papers, download PDFs, extract key insights, and synthesize findings into structured reports.

## When to Use

**Use this skill when:**
- Need to conduct literature review on a topic
- Want to analyze multiple papers and compare findings
- Need to extract key methodologies from papers
- Want automated paper summarization
- Need to identify research gaps
- Want to track latest developments in a field

**Don't use when:**
- Need original research/analysis → do it yourself
- Working with non-academic sources
- Need human expert verification

## Capabilities

1. **Search & Discovery**
   - arXiv paper search by keywords
   - Filter by date, authors, categories
   - Find related/cited papers

2. **Download & Parse**
   - Batch PDF downloads
   - Text extraction from papers
   - Figure/table extraction

3. **Analysis**
   - Key finding extraction
   - Methodology summarization
   - Result comparison across papers
   - Research gap identification

4. **Report Generation**
   - Structured literature review
   - Comparative analysis tables
   - Citation management
   - Export to markdown/PDF

## Usage

### `/autoresearch-claw search <query>`

Search for papers on arXiv:
```
/autoresearch-claw search "transformer architecture efficiency"
```

Options:
- `--max-results 20` - Number of papers to fetch
- `--date-from 2023-01-01` - Filter by date
- `--category cs.AI` - Filter by arXiv category

### `/autoresearch-claw analyze <paper_id>`

Deep analysis of a specific paper:
```
/autoresearch-claw analyze 2401.12345
```

Extracts:
- Abstract summary
- Key contributions
- Methodology overview
- Main results
- Limitations
- Future work suggestions

### `/autoresearch-claw review <topic>`

Generate comprehensive literature review:
```
/autoresearch-claw review "attention mechanisms in vision transformers"
```

Generates:
- Overview of the field
- Key papers and their contributions
- Comparison of approaches
- Research trends
- Identified gaps

## Workflow

```
User Topic
    ↓
Search arXiv
    ↓
Filter & Rank Papers
    ↓
Download Top N Papers
    ↓
Extract & Analyze Each
    ↓
Cross-Paper Synthesis
    ↓
Generate Review Report
```

## Output Format

Literature reviews include:
- **Executive Summary** - 2-3 paragraph overview
- **Key Papers Table** - Authors, year, main contribution
- **Methodology Comparison** - Approaches side-by-side
- **Results Summary** - Key findings across papers
- **Research Gaps** - Missing areas identified
- **Future Directions** - Suggested research paths
- **Full Citations** - BibTeX format

## Best Practices

1. **Be specific in queries** - "few-shot learning NLP" vs "machine learning"
2. **Set date filters** - Focus on recent work (last 2-3 years)
3. **Review multiple papers** - 10-20 for comprehensive review
4. **Verify key findings** - Cross-check against original papers
5. **Use categories** - cs.AI, cs.CL, cs.CV for relevant fields

## Integration

Works well with:
- **arxiv skill** - Direct paper access
- **dspy skill** - For advanced querying
- **llava skill** - For figure analysis
- **notion skill** - Export reports to Notion

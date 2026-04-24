---
name: enhanced-cron-briefing
description: Create rich cron briefings with structured data collection, trend comparison, and model analysis — instead of raw metric dumps or LLM-synthesized rewrites
category: devops
---

# Enhanced Cron Briefing

Create data-rich cron reports where a Python script collects structured data and an LLM analyzes it with specific instructions. Combines raw data reliability with intelligent synthesis.

## When to Use

- Daily/weekly system health briefings that need analysis, not just numbers
- Reports where trends and correlations matter more than raw metrics
- Any cron job where you want the LLM to **analyze and recommend**, not just reformat

## Pattern

```
[Python Script: collects data → JSON] → [Cron script param: injects into prompt] → [LLM: analyzes with instructions]
```

Three components:
1. **Data collector script** — Python script that outputs structured JSON
2. **Cron job** — uses `script` parameter to run collector, model pinned to a capable model
3. **Analysis prompt** — tells the model exactly how to analyze and what to recommend

## Step 1: Create the Data Collector Script

Place in `~/.hermes/scripts/<name>-data.py`. Output valid JSON to stdout.

```python
#!/usr/bin/env python3
import json
from datetime import datetime

def collect_data():
    # Gather all data sources
    data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "metric_a": get_metric_a(),
        "metric_b": get_metric_b(),
        # ... more sources
        "previous": load_previous(),  # Yesterday's snapshot for trend comparison
    }
    
    # Save current state for tomorrow's comparison
    save_previous({
        "timestamp": data["timestamp"],
        "metric_a": data["metric_a"]["value"],
        # ... key metrics only
    })
    
    return data

if __name__ == "__main__":
    print(json.dumps(collect_data(), indent=2, default=str))
```

### Key Design Decisions

- **Output JSON, not formatted text** — LLM can parse structured data reliably
- **Include a `previous` field** — yesterday's snapshot for trend comparison
- **Save current state** — so tomorrow's run has something to compare against
- **Use `default=str`** — handles non-serializable types (Path objects, etc.)
- **Handle errors gracefully** — return `{"available": false, "error": "..."}` for failed sources

### Trend Comparison Pattern

```python
PREV_FILE = HERMES / "cron" / "state" / "my_report_prev.json"

def load_previous():
    try:
        if PREV_FILE.exists():
            return json.loads(PREV_FILE.read_text())
    except:
        pass
    return {}

def save_previous(data):
    PREV_FILE.parent.mkdir(parents=True, exist_ok=True)
    PREV_FILE.write_text(json.dumps(data, indent=2))
```

## Step 2: Create/Update the Cron Job

```python
cronjob(
    action='update',
    job_id='<job_id>',
    script='<data-collector>.py',        # relative to ~/.hermes/scripts/
    model={"provider": "openrouter", "model": "xiaomi/mimo-v2-pro"},  # capable model
    prompt=ANALYSIS_PROMPT,
)
```

### Model Choice

- **MiMo (mimo-v2-pro)**: Best for complex analysis, trend correlation, actionable recommendations. Use for daily briefings.
- **Claude 3.5 Haiku**: Best for verbatim delivery (see cron-verbatim-delivery skill). Use for raw metric dumps.
- Don't use free-tier models for analysis briefings — they're too sloppy with data interpretation.

## Step 3: Write the Analysis Prompt

The prompt should be specific about WHAT to analyze and HOW to format:

```
You are [role]. Analyze this data and produce a concise briefing.

INSTRUCTIONS:
1. Compile ALL data sources into a coherent briefing
2. COMPARE to previous day's metrics (the "previous" field) — show deltas and trends
3. For [metric]: flag any value exceeding [threshold]
4. Generate 3-5 SPECIFIC, ACTIONABLE recommendations (cite actual metrics, not generic advice)
5. End with "QUICK TAKE" — 2-3 sentences on overall health + most important concern

Format for Telegram (no markdown tables — use bullet points). Keep under 2000 chars.
```

### Prompt Design Rules

- **Be specific about thresholds** — "flag if >10%" not "flag if high"
- **Request comparisons** — the `previous` field is useless without explicit instruction to compare
- **Demand actionable recommendations** — "cite actual metrics" prevents generic advice
- **Set format constraints** — Telegram = no tables, char limit = forces concision
- **Include a QUICK TAKE** — executive summary is the most valuable part

## What NOT to Do

- **Don't mix raw and analysis** — if you want raw output, use cron-verbatim-delivery skill instead
- **Don't use inline Python in the prompt** — fragile, hard to debug, model-dependent execution
- **Don't skip the `previous` field** — trend comparison is what makes briefings valuable vs one-off snapshots
- **Don't use a cheap model for analysis** — MiMo or Sonnet for synthesis, Haiku for verbatim

## Example: Full Implementation

See `~/.hermes/scripts/agent-framework-briefing-data.py` for a complete working example with 10 data sources, trend comparison, and Honcho integration.

Cron job config:
```python
cronjob(
    action='update',
    job_id='90954f4c9df3',
    name='agent-framework-daily-briefing',
    script='agent-framework-briefing-data.py',
    model={"provider": "nous", "model": "xiaomi/mimo-v2-pro"},
    prompt='You are Sayeeda, the Orchestrator. Analyze this agent framework data...',
    schedule='0 8 * * *',
    deliver='telegram:-1003896236703',
)
```

## Debugging

```bash
# Check the data collector output directly
python3 ~/.hermes/scripts/<name>-data.py | python3 -m json.tool

# Check what the LLM received
cat ~/.hermes/cron/output/<job_id>/$(ls -t ~/.hermes/cron/output/<job_id>/ | head -1)

# Check for model artifacts
grep -c "verify\|confirm\|Let me" ~/.hermes/cron/output/<job_id>/$(ls -t ... | head -1)
```

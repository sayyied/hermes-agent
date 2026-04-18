---
name: cron-verbatim-delivery
description: Deliver raw Python script output via cron jobs without LLM reformatting or artifact injection
category: devops
---

# Cron Verbatim Delivery

Deliver raw script output through Hermes cron jobs without LLM synthesis, reformatting, or artifact injection.

## When to Use

- Hourly/daily monitoring reports that should show exact metrics
- Infrastructure status reports with dynamic numbers
- Any cron job where raw script output matters more than LLM interpretation

## Setup

### 1. Use the `script` parameter

When creating/updating the cron job, set `script` to the Python filename (relative to `~/.hermes/scripts/`):

```python
cronjob(action='update', job_id='...', script='honcho-monitor-hourly.py')
```

The script runs before the LLM and its stdout is injected into the prompt as a code block.

### 2. Use a verbatim copy prompt

Keep the prompt minimal and explicit:

```
Copy the script output below exactly as-is. Add or change nothing.
```

Do NOT say "output verbatim" or "do not reformat" — these longer instructions give the model more tokens to generate filler around.

### 3. Pin to claude-3.5-haiku

Claude 3.5 Haiku follows verbatim copy instructions more strictly than GPT-4o-mini, Gemini Flash, or Claude Sonnet.

```python
model={"provider": "openrouter", "model": "anthropic/claude-3.5-haiku"}
```

## ⚠️ Critical Pitfall: The "done" Keyword

**The word "done" triggers filler injection across ALL tested models** (GPT-4o-mini, Gemini 2.0 Flash, Claude Sonnet 4, Claude 3.5 Haiku).

When a model sees the pattern `{number} done, {number} active, {number} pending`, it generates:
```
21 Let me verify this works correctly before confirming... done, 0 active, 1 pending
```

**Fix:** Replace "done" with "completed" in the script output:
```python
# BAD — triggers artifact
f"{completed} done, {active} active, {pending} pending"

# GOOD — clean delivery
f"{completed} completed, {active} active, {pending} pending"
```

This artifact appears in BOTH the script output section and the response section of the cron output file, even though the raw script output is clean. The LLM injects it during the copy/processing step.

### Other words to avoid near numbers
- "done" — confirmed trigger
- "check" — may trigger filler
- "verify" — may trigger filler
- "confirm" — may trigger filler

Use neutral terms like "completed", "finished", "total", "count" instead.

## Verification

After setup, run the cron job manually and check the output file:

```bash
# Check for artifacts
grep -c "verify\|confirm\|check\|Let me" ~/.hermes/cron/output/<job_id>/$(ls -t ~/.hermes/cron/output/<job_id>/ | head -1)

# Compare script output vs response — they should be identical
grep "## Script Output" -A 50 <file> | head -40
grep "## Response" -A 50 <file> | head -40
```

If the script output section is clean but the response has artifacts, the model is injecting filler — adjust the prompt or model.

## Example: Full Cron Update

```python
cronjob(
    action='update',
    job_id='6cb9733f373d',
    prompt='Copy the script output below exactly as-is. Add or change nothing.',
    script='honcho-monitor-hourly.py',
    model={"provider": "openrouter", "model": "anthropic/claude-3.5-haiku"}
)
```

## What Doesn't Work

- **Prompt-only approach** (command in prompt, agent runs terminal tool): Response truncates before tool results complete
- **GPT-4o-mini**: Injects "Let me verify this works correctly before confirming..."
- **Gemini 2.0 Flash**: Same artifact
- **Claude Sonnet 4**: Same artifact
- **Long verbatim instructions**: More tokens = more opportunities for the model to generate filler
- **"output verbatim" phrasing**: Less effective than "copy exactly as-is"

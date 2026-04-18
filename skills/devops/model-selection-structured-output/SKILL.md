---
name: model-selection-structured-output
description: Model selection guide for structured output tasks — reasoning models can't do JSON
category: devops
triggers:
  - choosing model for JSON output
  - cron job model selection
  - structured data pipeline
  - verbatim copy task
---

# Model Selection for Structured Output

## Trigger
When choosing a model for any task that requires structured output (JSON, YAML, XML) or verbatim text copying — especially in cron jobs, scripts, or automated pipelines.

## What We Learned

**Reasoning models (mimo-v2-pro, deepseek-r1, etc.) CANNOT produce structured output reliably.** They "think" in natural language inside a `reasoning` field. The `content` field comes back empty or with conversational text, not JSON.

This caused failures in:
- Cron job "copy verbatim" tasks → mimo-v2-pro synthesized/paraphrased instead of copying
- Reflection engine → needed JSON output but got natural language reasoning
- Any automated pipeline expecting clean structured data

## Model Selection Guide

| Task Type | Use | Avoid |
|-----------|-----|-------|
| JSON output, structured data | `anthropic/claude-3.5-haiku` (OpenRouter, cheap) | mimo-v2-pro, deepseek-r1 |
| Verbatim copy/passthrough | passthrough mode (no LLM at all) | Any reasoning model |
| Code generation | mimo-v2-pro (Nous, free) | — |
| Creative/chat/reasoning | mimo-v2-pro (Nous, free) | — |
| Cron scripts needing LLM | Haiku (OpenRouter) or passthrough | mimo-v2-pro |

## Extraction Workaround (Fragile)

If forced to use a reasoning model for structured output, extract JSON from the `reasoning` field:
```python
import re
content = response.choices[0].message.content or ""
reasoning = getattr(response.choices[0].message, 'reasoning', '') or ""
json_match = re.search(r'\{[\s\S]*\}', reasoning)
if json_match:
    data = json.loads(json_match.group())
```
This is **unreliable** — reasoning text often contains `{` in examples or explanations, causing false matches. Use a non-reasoning model instead.

## Practical Example: Reflection Engine (2026-04-12)

The reflection engine analyzes conversation quality and outputs JSON with ratings.
It was configured to use `xiaomi/mimo-v2-pro` (Nous). Every reflection call returned
`content: None` with 2200+ chars of natural language in the `reasoning` field.
The regex extraction failed because reasoning text contains `{` in examples.

**Fix:** Switched to `anthropic/claude-3.5-haiku` via OpenRouter. Clean JSON on first call.

**Lesson:** Before choosing a model, check: does this task need structured output?
If yes → non-reasoning model. If no → reasoning model is fine (and often better quality).

## Key Rule
**Free reasoning models (Nous mimo-v2-pro) for chat/code. Paid cheap models (Haiku at ~$0.25/1M tokens) for structured output. Passthrough mode for verbatim delivery. Never mix them.**

---
name: mimo-reasoning-handler
description: Handle Xiaomi MiMo reasoning models via OpenRouter — extract content from reasoning tokens, handle null content, increase token budgets.
category: mlops
---

# MiMo Reasoning Model Handler

## The Problem
MiMo (xiaomi/mimo-v2-pro) is a reasoning model. When `max_tokens` is too low, the model spends ALL tokens on internal reasoning and returns `content: null` with the actual response buried in `reasoning` field. The OpenAI/OpenRouter response format doesn't account for this — standard code assumes `message.content` always has the answer.

## Symptoms
- `response['choices'][0]['message']['content']` is `None` or empty string
- `response['choices'][0]['message']['reasoning']` contains the actual thinking/response
- `finish_reason` is `"length"` (hit token limit)
- Completion token count is near the `max_tokens` you set
- Most completion tokens are `reasoning_tokens` (visible in `usage.completion_tokens_details`)

## Solution

### 1. Increase max_tokens
MiMo needs 2-3x more tokens than non-reasoning models because it uses reasoning tokens before producing output.

| Task | Non-reasoning model | MiMo |
|------|---------------------|------|
| Short response | 500 | 1500 |
| JSON analysis | 1500 | 4000 |
| Long content | 3000 | 8000+ |

### 2. Extract JSON from reasoning field
When `content` is null/empty, parse the `reasoning` field for JSON:

```python
message = response['choices'][0]['message']
content = message.get('content', '') or ''

if not content.strip():
    reasoning = message.get('reasoning', '') or ''
    # Find JSON object in reasoning text
    if '{' in reasoning and '}' in reasoning:
        start = reasoning.index('{')
        depth = 0
        for i in range(start, len(reasoning)):
            if reasoning[i] == '{':
                depth += 1
            elif reasoning[i] == '}':
                depth -= 1
                if depth == 0:
                    content = reasoning[start:i+1]
                    break

if not content.strip():
    raise ValueError("Empty content — model spent all tokens on reasoning")
```

### 3. Handle markdown-wrapped JSON
MiMo sometimes wraps output in ```json blocks:

```python
if "```json" in content:
    content = content.split("```json")[1].split("```")[0].strip()
elif "```" in content:
    content = content.split("```")[1].split("```")[0].strip()
```

### 4. Full pattern (OpenRouter API call)

```python
import json, urllib.request

def call_mimo(messages, max_tokens=4000, temperature=0.3):
    """Call MiMo via OpenRouter with reasoning token handling."""
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({
            "model": "xiaomi/mimo-v2-pro",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }).encode(),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {OPENROUTER_API_KEY}'
        },
        method='POST'
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        response = json.loads(resp.read())

    message = response['choices'][0]['message']
    content = message.get('content', '') or ''

    # Reasoning fallback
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

    # Strip markdown fences
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0].strip()
    elif "```" in content:
        content = content.split("```")[1].split("```")[0].strip()

    return content
```

## Debugging

Check token usage to diagnose budget issues:
```python
usage = response['usage']
reasoning = usage.get('completion_tokens_details', {}).get('reasoning_tokens', 0)
actual = usage['completion_tokens'] - reasoning
print(f"Reasoning: {reasoning}, Actual output: {actual}, Budget: {max_tokens}")
```

If `reasoning_tokens` ≈ `max_tokens`, the model never got to produce output. Increase budget.

### 5. Nous API (alternative to OpenRouter)

MiMo is also available via Nous inference API. Auth flows through `~/.hermes/auth.json` not `.env`:

```python
import json
from pathlib import Path

def load_nous_credentials():
    """Load Nous API credentials from auth.json."""
    auth = json.loads((Path.home() / ".hermes" / "auth.json").read_text())
    nous = auth.get("providers", {}).get("nous", {})
    agent_key = nous.get("agent_key", "")
    base_url = nous.get("inference_base_url", "https://inference-api.nousresearch.com/v1")
    if not agent_key:
        raise ValueError("No Nous agent_key found in auth.json")
    return agent_key, base_url

def call_mimo_nous(messages, max_tokens=4000, temperature=0.3):
    """Call MiMo via Nous API with reasoning token handling."""
    api_key, base_url = load_nous_credentials()
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps({
            "model": "xiaomi/mimo-v2-pro",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }).encode(),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}'
        },
        method='POST'
    )
    # ... same reasoning extraction logic as above
```

**Key difference from OpenRouter:** Nous returns `content` properly when tokens are sufficient, but still uses reasoning tokens first. Budget 4000 tokens minimum for JSON tasks.

## Gotchas

- **Free model, low priority** — MiMo may be slow during peak hours. Use 60s timeout minimum.
- **Temperature affects reasoning** — keep at 0.2-0.4 for structured output (JSON). Higher temps cause reasoning to wander.
- **System prompt matters** — "Always respond with valid JSON only" helps MiMo commit to output format instead of endless reasoning.
- **`reasoning_details` array** — OpenRouter returns `reasoning_details[0].text` as an alternative to `reasoning` field. Both contain the same content.
- **Nous vs OpenRouter** — Nous reads creds from `auth.json` (`providers.nous.agent_key`), OpenRouter reads from `.env` (`OPENROUTER_API_KEY`). Both use OpenAI-compatible `/chat/completions` endpoint.
- **Creative writing** — For non-JSON tasks (tweet drafts, creative content), use higher temperature (0.6-0.7). MiMo's reasoning helps it stay on-voice.

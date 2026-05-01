---
name: hermes-compression-feasibility
description: Diagnose and fix Hermes context-compression warnings when the main model context window exceeds the auxiliary compression model context window.
version: 1.0
tags: [hermes, compression, context-window, config, diagnostics]
triggers:
  - compression warning
  - compression model context is smaller than main model threshold
  - gpt-5.5 compression
  - context compressor threshold
---

# Hermes Compression Feasibility

Use this when Hermes warns that the auxiliary compression model cannot fit the main model's compression threshold, e.g. a large-context main model such as `gpt-5.5` with `compression.threshold: 0.65` and `openai/gpt-4o-mini` as the compression model.

## Goal

Determine whether the warning is real, identify the exact config causing it, and recommend a permanent fix instead of only accepting the session's auto-lowered threshold.

## Procedure

1. Load `verify-system-from-code` first for any Hermes-internals question.

2. Inspect live config, not memory:
   - `~/.hermes/config.yaml`
   - Key sections:
     - `model.provider`
     - `model.default`
     - `model.base_url`
     - `model.context_length` if present
     - `compression.enabled`
     - `compression.threshold`
     - `compression.target_ratio`
     - `auxiliary.compression.provider`
     - `auxiliary.compression.model`
     - `auxiliary.compression.context_length` if present

3. Inspect active code paths:
   - `run_agent.py`
     - context compressor initialization near the `compression` config read
     - `_check_compression_model_feasibility()`
   - `agent/model_metadata.py`
     - `get_model_context_length()`
     - `DEFAULT_CONTEXT_LENGTHS`
     - models.dev/OpenRouter lookup order
   - `agent/models_dev.py`
     - `lookup_models_dev_context()`
     - provider mapping for `openai-codex`, `openrouter`, etc.

4. Verify detected context lengths with the active venv:

   ```bash
   cd /home/tcf/.hermes/hermes-agent
   venv/bin/python - <<'PY'
   import yaml
   from agent.model_metadata import get_model_context_length
   cfg = yaml.safe_load(open('/home/tcf/.hermes/config.yaml'))
   print('main', get_model_context_length(
       cfg['model']['default'],
       base_url=cfg['model'].get('base_url',''),
       api_key=cfg['model'].get('api_key',''),
       provider=cfg['model'].get('provider',''),
       config_context_length=cfg['model'].get('context_length'),
   ))
   aux = cfg.get('auxiliary', {}).get('compression', {})
   print('aux', get_model_context_length(
       aux.get('model',''),
       base_url=aux.get('base_url') or 'https://openrouter.ai/api/v1',
       api_key=aux.get('api_key',''),
       provider=aux.get('provider',''),
       config_context_length=aux.get('context_length'),
   ))
   print('threshold', cfg.get('compression', {}).get('threshold'))
   PY
   ```

5. Compute the risk condition:

   ```text
   threshold_tokens = main_context * compression.threshold
   if aux_context < threshold_tokens:
       warning is valid
       Hermes will auto-lower only the live session threshold to aux_context
   ```

6. Explain the important behavior:
   - `run_agent.py::_check_compression_model_feasibility()` stores/emits the warning.
   - If `aux_context < threshold_tokens`, the live session sets `context_compressor.threshold_tokens = aux_context` and syncs `threshold_percent`.
   - This does not permanently update `~/.hermes/config.yaml`, so the warning repeats next session unless config changes.

## Fix Options

### Cheapest/stable fix

Lower `compression.threshold` so:

```text
compression.threshold <= auxiliary_compression_context / main_model_context
```

Example discovered in April 2026:

```text
main gpt-5.5 context: 1,050,000
aux openai/gpt-4o-mini context: 128,000
safe threshold: 128000 / 1050000 = 0.1219
recommended config: threshold: 0.12
```

Config:

```yaml
compression:
  enabled: true
  threshold: 0.12
  target_ratio: 0.2
  protect_last_n: 20
```

### Better quality / fewer compressions

Use a larger-context auxiliary compression model with context >= `main_context * threshold`, then keep the larger threshold. For a 1,050,000 context main model at `threshold: 0.65`, the compression model needs at least 682,500 tokens of context.

```yaml
auxiliary:
  compression:
    provider: openrouter
    model: <model-with-large-enough-context>
```

If provider metadata is wrong or unavailable, set:

```yaml
auxiliary:
  compression:
    context_length: <plain-integer-token-window>
```

Only do this when the override is known correct.

## Pitfalls

- Do not assume the hardcoded `DEFAULT_CONTEXT_LENGTHS` is the final answer. `get_model_context_length()` may prefer persistent cache, endpoint metadata, provider-aware models.dev, or OpenRouter metadata.
- `search_files` may fail to discover very large known files in broad paths; use direct `test -f`, `stat`, or known repo paths when AGENTS.md says the file exists.
- Do not confuse the live session auto-lowered threshold with a permanent config fix.
- The compression model must be able to summarize the pre-compression window; using a cheap 128K model with a 1M+ main context requires early compression.

## Verification

Before reporting:

1. Show main context, aux context, configured threshold, and threshold tokens.
2. State whether the warning is valid.
3. State whether the current session auto-corrects temporarily.
4. Recommend either a lower threshold or a larger compression model.
5. If editing config, re-read the YAML and re-run the context-length check.

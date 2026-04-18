---
name: hermes-delegation-provider
description: Configure provider/model for delegated subagents (The Seven or any delegated tasks)
category: hermes-system
triggers:
  - "delegation provider"
  - "switch team model"
  - "subagent provider"
  - "the seven model"
---

# Delegation Provider Configuration

## Problem
Subagents spawned via `delegate_task` can use a different provider/model than the parent agent. The `/model` command does NOT reliably set this — the alias fallback checks OpenRouter before other providers, so `/model mimo` will pick OpenRouter even if Nous has the same model.

## Solution
Set delegation provider/model directly in `~/.hermes/config.yaml`:

```yaml
delegation:
  model: xiaomi/mimo-v2-pro
  provider: nous
  base_url: ''      # leave empty unless using a custom endpoint
  api_key: ''       # leave empty — resolves from provider credentials automatically
  max_iterations: 50
```

After editing, the change takes effect on the next delegation — no restart needed (child agents are constructed fresh each time).

## How It Works (code path)
In `tools/delegate_tool.py`:
1. `_resolve_delegation_creds()` reads `delegation.provider` from config
2. If provider is set → resolves full credentials via `resolve_runtime_provider()`
3. If empty → child inherits parent's model/provider
4. `_build_child_agent()` passes `effective_provider` to `AIAgent()`

## Important: `/model` Fallback Pitfall
In `hermes_cli/model_switch.py`, `_resolve_alias_fallback()` tries providers in order `("openrouter", "nous")`. Without `--provider nous`, OpenRouter always wins for shared model names.

**Always use:** `/model mimo --provider nous`

But for delegation, prefer the config.yaml approach over `/model`.

## Verifying
After setting delegation config, delegate a quick test task and check the child's provider in logs.

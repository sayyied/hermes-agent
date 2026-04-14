---
name: integration-guardrails
description: Meta-validation of system wiring — verifies critical hooks, cron jobs, and configs are actually connected, not just present.
category: devops
version: 1.1
---

# Integration Guardrails

Hardcoded Python checks that validate system integration wiring. Prevents silent failures where modules exist but aren't connected.

**Critical lesson learned:** Files existing ≠ files wired in. The `on_conversation_complete` hook existed in `learning_hooks.py` but was never called from `run_agent.py`. Modules can exist without being integrated. Always verify the CALL SITE, not just the definition.

## What It Checks (13 total)

### Critical (system learning is broken if these fail)
- `on_conversation_complete` is wired into `run_agent.py` — checks both import AND actual call
- `on_response_generate` is wired into `run_agent.py`
- `learning_hooks.py` exports both required hooks
- `reflection_engine.py` has `ReflectionEngine` class with `reflect_on_task`
- `behavioral_guardrails.py` has `check_response` and `BUILT_IN_RULES`

### High (council learning degraded if these fail)
- `council_learning_orchestrator.py` is intact
- `learning.auto_evolve: true` in config.yaml
- Council Learning Sync cron job is enabled and scheduled
- DSPy + GEPA packages installed
- `agent/gepa_bridge.py` has required functions (queue, batch, sync)
- GEPA evolution cron job is enabled and scheduled

### Medium (supporting systems)
- `tool_metrics_tracker.py` exists
- `tools/pattern_detector.py` exists

## How the Hook Wiring Gap Happened

The learning system had three layers:
1. **Layer 1 (wired):** `on_response_generate` — behavioral guardrails on every response
2. **Layer 2 (MISSING):** `on_conversation_complete` — post-task reflection trigger
3. **Layer 3 (cron only):** Council Learning Sync — cross-profile pattern detection

The cron (Layer 3) ran daily but had nothing to sync because Layer 2 never created reflections. The guardrails (Layer 1) worked but the learning pipeline was dead. The integration guardrails check caught this by verifying the CALL SITE in run_agent.py, not just that the function existed.

## Fixing the Hook Wiring

When `on_conversation_complete` is missing from run_agent.py, add it after the behavioral guardrails check:

```python
# ── Learning Reflection Hook ────────────────────────────
if final_response and not interrupted:
    import threading
    _error_count = sum(1 for m in messages if m.get("role") == "tool" and "error" in str(m.get("content", "")).lower())
    def _run_reflection():
        import asyncio as _asyncio
        try:
            from agent.learning_hooks import on_conversation_complete
            loop = _asyncio.new_event_loop()
            _asyncio.set_event_loop(loop)
            loop.run_until_complete(on_conversation_complete(
                agent_instance=self,
                user_message=original_user_message,
                final_response=final_response,
                messages=list(messages),
                api_calls=api_call_count,
                completed=completed,
                iteration_budget_used=getattr(self, "iteration_budget", None).used if getattr(self, "iteration_budget", None) else 0,
                error_count=_error_count,
            ))
            loop.close()
        except Exception as exc:
            logger.debug("Learning reflection failed: %s", exc)
    t = threading.Thread(target=_run_reflection, daemon=True, name="learning-reflection")
    t.start()
```

Uses daemon thread (same pattern as `_spawn_background_review`) so it never blocks response delivery.

## GEPA Integration

GEPA (from NousResearch hermes-agent-self-evolution) provides evolutionary optimization. The bridge module `agent/gepa_bridge.py` connects ALS → GEPA:

- `queue_skill_for_evolution(reflection)` — queues skill candidates for optimization
- `run_evolution_batch()` — runs GEPA on queued candidates
- `sync_new_skills_to_gepa()` — copies skills from ~/.hermes/skills/ to hermes-agent/skills/

**Skills directory note:** GEPA looks in `hermes-agent/skills/`, but user skills live in `~/.hermes/skills/`. The `sync_new_skills_to_gepa()` bridge handles this. New skills created by `skill_manage` must be synced before GEPA can find them.

**Model config:** GEPA defaults to OpenAI models. For OpenRouter/Nous, pass models explicitly:
```python
run_evolution_batch(optimizer_model="openrouter/google/gemini-2.5-flash-lite", eval_model="openrouter/google/gemini-2.5-flash-lite")
```

## Usage

### CLI
```bash
cd ~/.hermes/hermes-agent
source venv/bin/activate
python -m agent.integration_guardrails
```

### Import
```python
from agent.integration_guardrails import run_all_checks
report = run_all_checks()
print(report.summary())
```

### Exit Codes
- `0`: All checks passed
- `1`: Non-critical warnings only
- `2`: Critical failures — system learning is broken

## Adding New Checks

Add a `check_*()` function that returns `CheckResult`, then add it to `run_all_checks()`. Use severity:
- `critical`: Hook wiring, core exports — system breaks without these
- `high**: Config, cron jobs, orchestrator, GEPA — degraded functionality
- `medium`: Supporting tools, trackers — nice to have

## Related
- `als-pipeline-guide` — full ALS architecture
- `self-evolution` — GEPA + ALS self-improvement skill

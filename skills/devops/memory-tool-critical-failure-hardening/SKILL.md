---
name: memory-tool-critical-failure-hardening
description: Fix and harden Hermes memory tool failures in the active runtime path, including overflow-scope bugs and durable health/failure logging.
version: 1.0
---

# Memory Tool Critical Failure Hardening

Use when the Hermes `memory` tool throws exceptions in live use, especially around overflow handling, or when a critical subsystem needs durable failure logging instead of silent breakage.

## When to use
- User reports the `memory` tool crashed during a real conversation
- Errors mention `overflow_ok`, overflow fallback, or write-path exceptions
- Memory writes succeed in direct tests but fail in the live tool path
- You need durable health signals for memory subsystem failures

## Active code path
Always work on the active file first:
- `~/.hermes/hermes-agent/tools/memory_tool.py`

Do not assume old session notes are current. Verify the live code.

## Method

### 1. Verify the active implementation
Read the live `memory_tool.py` and inspect:
- `MemoryStore.add()`
- `_try_overflow_to_honcho()`
- `_overflow_to_local_fallback()`
- `memory_tool()` dispatcher
- `run_agent.py` memory flush path if needed

### 2. Reproduce in the live runtime path
Do both:
- Direct `MemoryStore.add()` test
- Tool/dispatcher path test if possible

Important lesson: a bug may appear in live tool invocation even if a direct `MemoryStore.add()` call seems fine.

### 3. Harden `MemoryStore.add()`
Key fix pattern:
- define overflow state variables outside the lock/body so result construction cannot reference unbound locals
- wrap the entire add flow in `try/except`
- on exception, return a structured error instead of letting the tool crash

Critical vars to initialize before the main mutation logic:
- `overflow_triggered = False`
- `fallback_used = False`
- `overflow_failed = False`
- `overflow_ok = True`
- `entries_moved = []`
- `overflow_err = ""`

### 4. Add durable failure logging
For critical subsystems, stdout is not enough. Add:
- `~/.hermes/logs/memory_failures.log` — JSONL append-only failures
- `~/.hermes/logs/memory_health.json` — latest health snapshot

Recommended helpers:
- `_log_memory_failure(event, target, error, **extra)`
- `_log_memory_success(event, target, **extra)`

Minimum fields for failure logs:
- timestamp
- event
- target
- error
- extra context

Health JSON should track at least:
- `status`: `healthy` or `degraded`
- `last_failure`
- `failure_count`
- `last_success`

### 5. Also harden the dispatcher
Wrap `memory_tool()` add-dispatch in `try/except` too.
If the store unexpectedly throws, the dispatcher should:
- log with `_log_memory_failure(...)`
- return `tool_error(...)`
- never crash the conversation loop

## Verification
Run all of these:

### A. Syntax
```bash
python -m py_compile ~/.hermes/hermes-agent/tools/memory_tool.py
```

### B. Direct success path
Use `execute_code` or Python to:
- create `MemoryStore()`
- `load_from_disk()`
- `add()` a temporary entry
- `remove()` it

### C. Forced failure path
Monkeypatch `save_to_disk` to raise, then confirm:
- returned result is structured failure, not exception crash
- `memory_failures.log` exists and got a new JSON line
- `memory_health.json` shows `status: degraded`

### D. Success recovery path
Run a successful add and confirm:
- `memory_health.json` shows `status: healthy`
- `last_success` updated

### E. Test suite
```bash
cd ~/.hermes/hermes-agent
pytest -o addopts='' tests/tools/test_memory_tool.py -q
```

## Important experiential findings
- The exact original `overflow_ok` crash may not reproduce via direct `MemoryStore.add()` after code drift, but the live tool path can still fail. Harden the code anyway.
- Memory is a critical subsystem; structured failure logging is required even when you cannot perfectly reproduce the initial crash.
- Use the active code path in `~/.hermes/hermes-agent/tools/memory_tool.py`, not stale summaries.

## Outcome standard
Do not report success until all are true:
- direct add/remove works
- forced failure is logged durably
- health JSON flips degraded on failure and healthy on success
- memory tool tests pass
- live memory tool invocation no longer crashes the session

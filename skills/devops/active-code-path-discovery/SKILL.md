---
name: active-code-path-discovery
description: Systematically identify which code is actually loaded/running in a Python gateway/agent system — trace sys.path, entry points, and import resolution to distinguish active vs dead code
category: devops
version: 0.1
---

# Active Code Path Discovery

## Problem
Complex multi-profile systems (Hermes, profiles/*, hermes-agent) often have duplicate code files. It's unclear which file is "active" — changes to dead code won't affect runtime.

## When to Use
- Before modifying critical infrastructure files (memory_tool, reflection_engine, guardrails)
- When debugging a bug that might be in a duplicate/dead code path
- When auditing for security fixes or credential cleanup
- When consolidating per-profile code to a single shared module

## Methodology

### Step 1 — Find the Entry Point
Ask: *What process actually runs?*
```bash
# Find the running process
ps aux | grep -E 'hermes|gateway|agent'
systemctl --user list-units | grep hermes
```

Check the command line — is it `python -m hermes_cli.main gateway run` or a direct script?

### Step 2 — Locate the Entry Script
From the process, identify which `.py` file is the main module:
```bash
# If running via -m, find the module
# hermes_cli.main.gateway.run is typically ~/.hermes/hermes-agent/gateway/run.py
```

### Step 3 — Read the Entry Script's sys.path Manipulation
Look for lines like:
```python
import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, PROJECT_ROOT)  # THIS IS CRITICAL
```
The directory inserted FIRST (index 0) **shadows everything else** with same module name.

### Step 4 — Map Import Resolution Order
Python imports resolve: **entry script dir** → `sys.path[0]` → `sys.path[1]` → ...
If two files at different paths share the same import name (e.g., `tools.memory_tool`), the one under `sys.path[0]` **always wins**.

### Step 5 — Hunt for Duplicates
Search for same-named files across tree:
```bash
find ~/.hermes -name "memory_tool.py"
find ~/.hermes -name "reflection_engine.py"
find ~/.hermes/profiles -name "*.py" | grep -E 'memory_tool|reflection_engine'
```
If you see:
```
~/.hermes/hermes-agent/tools/memory_tool.py        ← ACTIVE (on sys.path[0])
~/.hermes/profiles/*/hermes-agent/tools/memory_tool.py  ← DEAD (never imported)
```
only the first is real; the rest are templates or per-profile stubs.

### Step 6 — Verify by Tracing Imports in Running Code
Read the entry script (`run.py`, `main.py`) and look for the actual import statements:
```python
from tools.memory_tool import get_memory_dir, add_memory  # resolves to sys.path[0]/tools/memory_tool.py
```
Cross-check: does that file exist at the resolved location? Yes → confirmed.

### Step 7 — Check for Dynamic Import Overrides
Some systems do conditional imports based on config. Search for:
```bash
grep -r "importlib" ~/.hermes/hermes-agent
grep -r "__import__" ~/.hermes/hermes-agent
```
If none, the import path is static and `sys.path` ordering is definitive.

## Case Study: Hermes Memory Tool Discovery (2026-04-21)

**Situation:** Memory overflow was failing; needed to find which `memory_tool.py` was running.

**Steps taken:**
1. Process `hermes-gateway.service` ran `python -m hermes_cli.main gateway run --replace`
2. Entry script: `~/.hermes/hermes-agent/gateway/run.py` line 797: `from tools.memory_tool import get_memory_dir`
3. `run.py` line 26: `sys.path.insert(0, PROJECT_ROOT)` where `PROJECT_ROOT = Path(__file__).parent.parent`
   → `PROJECT_ROOT = ~/.hermes/hermes-agent`
4. Therefore `tools.memory_tool` resolves to `~/.hermes/hermes-agent/tools/memory_tool.py`
5. Found duplicates at `profiles/*/hermes-agent/tools/memory_tool.py` — confirmed **dead code**
6. Active file showed `_overflow_to_cognee()` with hardcoded credentials; verified Cognee API returned 401

**Outcome:** Identified root cause (broken overflow path), enabled safe migration plan to Honcho without touching dead code.

## Common Pitfalls

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| Assuming profile dirs are active | Changing profile code has no effect | Check sys.path ordering in entry script |
| Missing sys.path.insert(0, ...) | Import picks up global site-packages instead of local code | Verify PROJECT_ROOT is first on sys.path |
| Multiple entry points | `gateway run` vs `agent run` use different paths | Trace both processes separately |
| Config-driven module swaps | Code imports `memory_backend=X` and switches modules | Search config files for `memory_backend`, `router`, `adapter` |
| Compiled bytecode (.pyc) lag | Old .pyc runs instead of new .py | Delete `__pycache__/` after changes |

## Verification Checklist
- [ ] Process command → entry module located
- [ ] Entry script read — `sys.path.insert(0, ...)` confirmed
- [ ] Import statement in entry script found and read
- [ ] Resolved file path matches expected location
- [ ] Duplicate files elsewhere marked "dead" (will never be imported)
- [ ] No dynamic import overrides found (importlib, __import__)

## Output Deliverable
Produce a one-paragraph **Active Code Path Summary**:
```
Active code lives in /path/to/hermes-agent/... The process entry is gateway/run.py, which prepends /home/user/.hermes/hermes-agent to sys.path at index 0. Therefore imports like `tools.memory_tool` resolve /home/user/.hermes/hermes-agent/tools/memory_tool.py. Duplicate files under profiles/ are dead code.
```

## Related Skills
- `two-way-memory-overflow-v2` — overflow architecture (Cognee → Honcho migration diagnosed using this method)
- `infra-guardrails` — verification of monitoring/health checks
- `trading-bot-regression-debug` — similar methodology: isolate running code vs backup/config
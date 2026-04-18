---
name: gepa-batch-diagnostics
description: Diagnose GEPA skill evolution batch failures — identify phantom queue entries, silent errors, and misaligned skill references.
category: devops
---

# GEPA Batch Diagnostics

Use when GEPA evolution batches fail with empty errors or status mismatches.

## Key Concepts

- **GEPA Repo**: `/home/tcf/hermes-agent-self-evolution` (contains `evolution.skills.evolve_skill`)
- **Skills Dir**: `~/.hermes/hermes-agent/skills` (where GEPA looks for skills)
- **Queue Dir**: `~/.hermes/learning/evolution_queue` (JSON files with `evo_*.json`)
- **Results Dir**: `~/.hermes/learning/evolution_results`
- **Bridge Code**: `~/.hermes/hermes-agent/agent/gepa_bridge.py` (queue population + batch runner)

## Root Cause History (Fully Fixed — 2026-04-14)

### Phase 0: Model Swap (2026-04-14)

Swapped reflection model from Haiku to Gemini 2.5 Flash Lite:
- **Why**: New prompt (skill index, criteria, skills_used rules) is a reasoning task, not just JSON extraction. Haiku defaulted `skill_candidate=true` for 96% of tasks and couldn't reliably match skills from a 142-item index.
- **Model**: `openrouter/google/gemini-2.5-flash-lite-preview`
- **Prompt hardening**: System prompt now says "Output ONLY a valid JSON object. Do not explain, reason, or add any text before or after the JSON. Start your response with { and end with }." — prevents Gemini's reasoning mode from producing prose instead of JSON.
- **Token budget**: Bumped from 1000 → 1500 to accommodate larger prompt + Gemini output.
- **Bug found during test**: `_build_skill_index()` was calling `iter_skill_index_files()` without required args (`skills_dir`, `filename`). Fixed to use `get_all_skills_dirs()` + `iter_skill_index_files(skills_dir, "SKILL.md")`.

### Phase 1: Quick Fix (symptom-level)

Three bugs fixed in `gepa_bridge.py`:

1. **Phantom queue entries** — `queue_skill_for_evolution()` generated skill names from session summaries that never matched real skills. Fixed: returns `None` if no match found.

2. **Silent error capture** — `run_evolution_batch()` only captured stderr but Rich console writes to stdout. Fixed: combines both streams.

3. **Missing pre-flight check** — Batch runner launched subprocesses for non-existent skills. Fixed: safety check skips unmatched candidates.

### Phase 2: Pipeline Fix (root cause-level)

The pipeline was **never functional** because:
- `skill_candidate` set for 96% of reflections (no criteria in prompt)
- No `skills_used` field — couldn't identify which skill was involved
- Name generated from summary never matched real skill directories

Full fix across 3 files:

1. **`agent/reflection_engine.py`** — Added `skills_used` field to `ReflectionResult`. Prompt now includes compact skill index, clear `skill_candidate` criteria ("true ONLY for genuinely new reusable patterns, most tasks should be false"), and `skills_used` rules ("use exact names from the index").

2. **`agent/learning_hooks.py`** — Added `_build_skill_index()` that builds `category: name, name` list from installed skills. Passed to `reflect_on_task()` on every reflection.

3. **`agent/gepa_bridge.py`** — Replaced name-from-summary generation with matching `skills_used` against real skill directories via `_find_existing_skill()`. No `skills_used` match → skip queue.

**If GEPA batches fail again, the problem is NOT these bugs — investigate new causes.**

## Diagnostic Steps

### 1. Check queue-vs-skills alignment:
```python
import json
from pathlib import Path
queue_dir = Path.home() / ".hermes" / "learning" / "evolution_queue"
skills_dir = Path.home() / ".hermes" / "hermes-agent" / "skills"
real = set(sm.parent.name for sm in skills_dir.rglob("SKILL.md"))
for f in sorted(queue_dir.glob("evo_*.json")):
    entry = json.loads(f.read_text())
    skill = entry.get("skill_name", "")
    print(f"{'✅' if skill in real else '❌'} {skill} ({f.name})")
```

### 2. Test a specific skill evolution directly:
```python
import subprocess, sys, os
GEPA_REPO = "/home/tcf/hermes-agent-self-evolution"
HERMES_AGENT = os.path.expanduser("~/.hermes/hermes-agent")
env = os.environ.copy()
env["HERMES_AGENT_REPO"] = HERMES_AGENT
env["PYTHONPATH"] = GEPA_REPO
cmd = [sys.executable, "-m", "evolution.skills.evolve_skill",
       "--skill", "<SKILL_NAME>", "--iterations", "3",
       "--eval-source", "synthetic",
       "--optimizer-model", "openrouter/google/gemini-2.5-flash-lite",
       "--eval-model", "openrouter/google/gemini-2.5-flash-lite",
       "--hermes-repo", HERMES_AGENT]
r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, env=env, cwd=GEPA_REPO)
print(f"RC={r.returncode}\nSTDOUT:\n{r.stdout[-2000:]}\nSTDERR:\n{r.stderr[-1000:]}")
```

### 3. Purge phantom entries (if any reappear):
```python
import json, shutil
from pathlib import Path
queue_dir = Path.home() / ".hermes" / "learning" / "evolution_queue"
backup = Path.home() / ".hermes" / "learning" / "evolution_queue_phantom_backup"
skills_dir = Path.home() / ".hermes" / "hermes-agent" / "skills"
real = set(sm.parent.name for sm in skills_dir.rglob("SKILL.md"))
backup.mkdir(parents=True, exist_ok=True)
for f in queue_dir.glob("evo_*.json"):
    entry = json.loads(f.read_text())
    if entry.get("skill_name", "") not in real:
        shutil.move(str(f), str(backup / f.name))
        print(f"Purged: {f.name}")
```

## How Queue Entries Are Created (Post-Fix)

The flow is:
1. Session ends → `learning_hooks.py` runs reflection
2. `_build_skill_index()` builds compact skill list → passed to reflection engine
3. Reflection prompt asks LLM to set `skill_candidate` (strict criteria) and `skills_used` (exact names from index)
4. If `skill_candidate: True` → calls `queue_skill_for_evolution(reflection)`
5. `queue_skill_for_evolution()` matches `skills_used` against `_find_existing_skill()` (checks frontmatter name + directory name)
6. Only queues if a real skill match is found
7. Nightly batch runs `evolve_skill.py --skill <matched_name>` on real skills only

**Key constraint**: Skills are loaded as system prompt text, not discrete entities. The reflection LLM must identify which skill was used from the index — there's no automatic detection from tool calls.

## Pitfalls

- **sync_new_skills_to_gepa** copies SKILL.md from `~/.hermes/skills` to `~/.hermes/hermes-agent/skills` for GEPA to find. Skills created outside the hermes-agent tree won't be found by `find_skill()` unless synced.
- **GEPA subprocess runs from `~/hermes-agent-self-evolution`** with `--hermes-repo` pointing to `~/.hermes/hermes-agent`. The `cwd` and `PYTHONPATH` must both point to the self-evolution repo.
- **Rich console errors go to stdout**, not stderr. Always capture both streams from subprocess output.
- **Phantom backup**: Purged phantom entries go to `~/.hermes/learning/evolution_queue_phantom_backup/`, not deleted.
- **Reflection LLM may hallucinate skill names**: Haiku might invent a name like "system-debug-tool" instead of matching "polymarket-bot-debug". `_find_existing_skill()` catches this, but noisy `skills_used` values are expected. The queue still stays clean because only exact matches get through.
- **`skill_candidate` rate should drop**: After the prompt fix, most reflections should have `skill_candidate: false`. If the rate stays above 50%, the LLM isn't following the criteria — check the prompt or consider a different reflection model.
- **`iter_skill_index_files()` requires args**: It needs `(skills_dir, filename)` — call via `get_all_skills_dirs()` to iterate all dirs, then `iter_skill_index_files(skills_dir, "SKILL.md")` for each. Calling without args will TypeError.
- **Gemini reasoning mode**: Gemini 2.5 models may output verbose reasoning before JSON. The system prompt must explicitly forbid non-JSON output. If Gemini still produces prose, the regex in `_parse_reflection()` will fail to extract JSON — check the system prompt is forceful enough.

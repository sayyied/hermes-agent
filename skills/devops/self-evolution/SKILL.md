---
name: self-evolution
description: "Autonomous self-improvement: analyze learning data, identify evolution opportunities, execute improvements, validate results. The Seven's evolution loop."
category: devops
version: 1.0
---

# Self Evolution

The Seven's self-improvement engine. Analyzes accumulated learning data, identifies concrete evolution opportunities, executes improvements safely, and validates nothing broke.

This is the skill that makes the council get better over time.

## When To Run

- On-demand when you want to evolve
- After accumulating 10+ new reflections
- After a council sync reveals cross-profile patterns
- Periodically as part of maintenance

## Evolution Loop

```
1. ASSESS    → Read learning data, find opportunities
2. PLAN      → Categorize improvements, prioritize
3. EXECUTE   → Make changes safely
4. VALIDATE  → Integration guardrails check
5. REPORT    → Summarize what evolved
```

## Step 1: ASSESS — Gather Evolution Data

Run this assessment script to collect all learning signals:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate && python3 ~/.hermes/scripts/evolution-assess.py
```

Or run inline:

```python
cd ~/.hermes/hermes-agent
source venv/bin/activate
python3 -c "
import json, os
from pathlib import Path

# 1. Recent reflections (last 50)
reflections_dir = Path.home() / '.hermes' / 'learning' / 'reflections'
recent = sorted(reflections_dir.glob('*.json'), key=os.path.getmtime)[-50:]
reflections = []
for f in recent:
    try:
        reflections.append(json.loads(f.read_text()))
    except: pass

# 2. Pattern analysis
skill_candidates = [r for r in reflections if r.get('skill_candidate')]
errors = [r for r in reflections if r.get('what_went_wrong')]
high_priority = [r for r in reflections if r.get('memory_priority') == 'high']

print(f'Reflections analyzed: {len(reflections)}')
print(f'Skill candidates: {len(skill_candidates)}')
print(f'Tasks with errors: {len(errors)}')
print(f'High priority learnings: {len(high_priority)}')

# 3. Error frequency analysis
from collections import Counter
error_themes = Counter()
for r in errors:
    for err in r.get('what_went_wrong', []):
        # Extract keyword from error
        words = err.lower().split()
        for w in words:
            if len(w) > 4 and w not in {'error', 'failed', 'could', 'would', 'should'}:
                error_themes[w] += 1
print(f'Top error themes: {error_themes.most_common(10)}')
"
```

## Step 2: PLAN — Categorize Improvements

Based on assessment, improvements fall into 5 categories:

### A. Skill Candidates
Tasks that were successful and repeatable → create a skill.
- Look for `skill_candidate: true` in reflections
- Check if a similar skill already exists (`/skills`)
- Draft SKILL.md from the reflection's `what_worked` and `task_summary`

### B. Guardrail Candidates
Recurring errors → add a behavioral guardrail.
- Group `what_went_wrong` entries by theme
- If 3+ profiles hit the same issue → council guardrail (already handled by sync)
- If single profile hits same issue 3+ times → local guardrail
- Add to `BUILT_IN_RULES` in `behavioral_guardrails.py`

### C. Tool Optimization
Tools with low success rates → investigate and fix.
- Check tool metrics: `python3 ~/.hermes/scripts/evolution-tool-health.py`
- Common issues: wrong parameters, missing setup, rate limiting
- Fix by updating tool configuration or adding retry logic

### D. Code Fixes
Patterns that point to code bugs → patch run_agent.py or tool files.
- Only fix if pattern is clear and fix is safe
- Always diff before and after
- Run integration guardrails after

### E. Memory Optimization
Frequently accessed memories → ensure they're in persistent storage.
- Check which memories get referenced most
- Ensure they're in the `user` or `memory` target appropriately
- Prune stale entries that inflate context

## Step 3: EXECUTE — Make Changes Safely

### Rules for Safe Evolution

1. **Never delete, only add or modify** — append to `BUILT_IN_RULES`, don't remove existing rules
2. **Diff before committing** — show the user what changed
3. **One change at a time** — don't batch multiple risky changes
4. **Validate after each change** — run integration guardrails between steps
5. **Respect the veto** — if `adila` would veto it, don't do it

### Creating a Skill from a Reflection

```
1. Load the reflection JSON
2. Extract: task_summary, what_worked, tool_calls used
3. Check existing skills for overlap
4. Write SKILL.md with:
   - Trigger conditions (when this skill applies)
   - Numbered steps with exact commands
   - Pitfalls section (from what_went_wrong)
   - Verification steps
5. Save to ~/.hermes/skills/<category>/<name>/SKILL.md
6. Test with skill_view
```

### Adding a Guardrail

```
1. Identify the pattern (regex or keyword match)
2. Write the rule dict:
   {
       "id": "descriptive-id",
       "name": "Human Readable Name",
       "pattern": r"\\b(regex_pattern)\\b",
       "severity": "critical|high|medium",
       "suggestion": "What to do instead",
       "auto_correct": True/False
   }
3. Add to BUILT_IN_RULES in behavioral_guardrails.py
4. Run integration guardrails to verify
5. Restart gateway to pick up changes
```

### Patching Code

```
1. Identify the exact file and lines
2. Write the minimal diff (use patch tool, not write_file)
3. Run: cd ~/.hermes/hermes-agent && python3 -m py_compile run_agent.py
4. Run integration guardrails
5. Document the change in memory
```

## Step 4: VALIDATE — Integration Check

After ANY evolution change, run:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate && python3 -m agent.integration_guardrails
```

All checks must pass. If any fail, revert the change.

## Step 5: REPORT — Evolution Summary

After completing evolution, generate a report:

```
🧬 Self-Evolution Report
─────────────────────────
Reflections analyzed: N
Evolution opportunities found: N

Changes made:
  ✅ [Created] skill: <name>
  ✅ [Added] guardrail: <id>
  ✅ [Fixed] <file>:<line>
  ⏭️ [Skipped] <reason>

Integration guardrails: 10/10 passed
Status: System evolved, validated, solid
```

## Quick Evolution Run

For a fast evolution cycle:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate

# 1. Assess
python3 ~/.hermes/scripts/evolution-assess.py

# 2. Check tool health
python3 -c "
from agent.tool_metrics_tracker import get_tool_tracker
tracker = get_tool_tracker()
report = tracker.get_health_report()
print(f'Success rate: {report[\"overall_success_rate\"]:.1%}')
for tool in report.get('problematic_tools', [])[:5]:
    print(f'  ⚠️ {tool[\"name\"]}: {tool[\"success_rate\"]:.1%} success')
"

# 3. Validate
python3 -m agent.integration_guardrails
```

## Evolution Safety Checklist

Before any change:
- [ ] Integration guardrails pass
- [ ] Change is additive, not destructive
- [ ] No hardcoded secrets or credentials
- [ ] No modifications to auth.json or .env
- [ ] Diff shown to user before applying
- [ ] One change at a time
- [ ] Gateway restart planned if needed

## Council Evolution (Cross-Profile)

When running as Sayeeda (orchestrator), you can also:
1. Query all profile reflections from Honcho
2. Find cross-profile patterns that aren't yet guardrails
3. Create council-level guardrails and distribute
4. The council sync cron (2 AM) handles this automatically, but you can trigger it manually:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate
python3 -c "
from agent.council_learning_orchestrator import get_council_orchestrator
import asyncio
orch = get_council_orchestrator()
results = asyncio.run(orch.sync_council_learning())
print(f'Patterns validated: {results[\"patterns_validated\"]}')
print(f'Guardrails created: {results[\"guardrails_created\"]}')
print(f'Profiles synced: {results[\"profiles_synced\"]}')
"
```

## Version History

- v1.0 (2026-04-10): Initial self-evolution skill with assess/plan/execute/validate/report loop

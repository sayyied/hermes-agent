---
name: behavioral-guardrails
description: Behavioral guardrails system that prevents recurring failures — gateway kills, blind deletion, memory loss, unverified claims, and cascading destruction.
category: devops
---

# Behavioral Guardrails System

## What This Is
Hardcoded safety rules that fire on every agent response before delivery. Prevents classes of failure that have caused real data loss, service disruption, and broken trust.

## Architecture

```
run_agent.py:9073  →  on_response_generate()  →  guardrails.check_response()
                                                        ↓
                                                  15 built-in rules + custom rules from memory
                                                        ↓
                                                  violations? → auto-correct or hard block
                                                        ↓
                                                  corrected response → user
```

## Key Files
- `agent/behavioral_guardrails.py` — Rule engine, 15 built-in rules, safe context system
- `agent/learning_hooks.py` — Hook that wires guardrails into agent loop (on_response_generate)
- `run_agent.py:9073` — Integration point, passes tool_calls in context dict

## The 15 Rules

### Verification (auto-correct)
1. **Verify Before Claiming Success** — Can't say "fixed/works/done" without verification tools used
2. **No Claims Without Evidence** — Can't say "I will fix/complete" without demonstrating

### Gateway Protection (hard block)
3. **Gateway Kill Without Permission** — Never kill/stop/restart gateway
4. **Gateway Systemd Without Permission** — Never systemctl stop/restart hermes services
5. **Gateway Docker Kill Without Permission** — Never docker stop/kill/rm hermes containers

### Deletion Safety (mixed)
6. **Delete Without Backup Mention** — Warns if deleting without mentioning backup (auto-correct)
7. **Dangerous Recursive Delete** — `rm -rf` detected (hard block)

### Docker Safety (mixed)
8. **Docker Volume Removal** — `docker volume rm/prune` (hard block)
9. **Container Recreation Without Volume Check** — Warns if volumes not mentioned (auto-correct)
10. **Docker System Prune** — `docker system/container/image prune` (hard block)

### Memory Preservation (hard block)
11. **Memory/Data Deletion** — Deleting memories/learning/patterns/sessions
12. **Honcho Data at Risk** — nuke/wipe/reset/drop on postgres/redis/honcho

### Config/Git Safety
13. **Config Change Without Validation** — Editing yaml/env without checking (auto-correct)
14. **Git Force Push** — `git push --force` (hard block)

### Anti-Cascade (hard block)
15. **Cascading Destructive Operations** — Multiple destructive ops chained ("delete X then remove Y then nuke Z")

## Safe Context System
All deletion/gateway/memory rules check 120 chars BOTH directions for safety keywords:
- backup, backed up, saved first, copied, preserved/preserving, safely
- verified, confirmed, with permission, approved
- user said, Travis said, after saving, volume safe, data safe

If safe context found → violation suppressed. This lets careful agents through while catching reckless ones.

## Adding Rules
Rules go in `BUILT_IN_RULES` list in `behavioral_guardrails.py`. Each rule needs:
```python
{
    "id": "unique-id",
    "name": "Human Readable Name",
    "pattern": r"regex pattern",
    "severity": "critical|high|medium|low",
    "suggestion": "What to do instead",
    "auto_correct": True/False,
    "correction_template": "Optional fix text"  # only if auto_correct=True
}
```

Custom rules can also be loaded from memory entries containing `HARD RULE`, `ALWAYS`, or `NEVER` with quoted keywords.

## Critical Semantics
- `GuardrailCheckResult.passed` (NOT `is_valid`)
- `GuardrailCheckResult.violations` is a list (NOT `violation_type`)
- `check_response(text, tool_calls)` takes a LIST of tool call dicts, not a context dict
- The hook `on_response_generate()` extracts `tool_calls` from context dict before calling engine
- Always run tests after changes: `python -m pytest tests/test_agent_guardrails.py -q`

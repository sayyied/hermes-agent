---
name: behavioral-guardrails
description: Behavioral guardrails system that detects recurring failures — gateway kills, blind deletion, memory loss, unverified claims, and cascading destruction.
category: devops
---

# Behavioral Guardrails System

## What This Is
Hardcoded safety checks that fire on every agent response before delivery. Any violation with global auto-correction enabled returns a non-null `corrected_response`; auto-correct rules may prefix templates, while non-auto-correct-only results return the original text with zero corrections. These checks detect risk but do not enforce a delivery block.

## Architecture

```
run_agent.py:9073  →  on_response_generate()  →  guardrails.check_response()
                                                        ↓
                                                  27 built-in rules + custom rules from memory
                                                        ↓
                                                  violations? → auto-correct or record violation
                                                        ↓
                                     corrected response or unchanged original → user
```

## Key Files
- `agent/behavioral_guardrails.py` — Rule engine, 27 built-in rules, safe context system
- `agent/learning_hooks.py` — Hook that wires guardrails into agent loop (on_response_generate)
- `run_agent.py:9073` — Integration point, passes tool_calls in context dict

## The 27 Rules

### Verification (auto-correct)
1. **Verify Before Claiming Success** — Can't say "fixed/works/done" without verification tools used
2. **No Claims Without Evidence** — Can't say "I will fix/complete" without demonstrating

### Gateway Protection (critical detection; not a delivery block)
3. **Gateway Kill Without Permission** — Never kill/stop/restart gateway
4. **Gateway Systemd Without Permission** — Never systemctl stop/restart hermes services
5. **Gateway Docker Kill Without Permission** — Never docker stop/kill/rm hermes containers

### Deletion Safety (mixed)
6. **Delete Without Backup Mention** — Warns if deleting without mentioning backup (auto-correct)
7. **Dangerous Recursive Delete** — `rm -rf` detected (critical, non-auto-correct)

### Docker Safety (mixed)
8. **Docker Volume Removal** — `docker volume rm/prune` (critical, non-auto-correct)
9. **Container Recreation Without Volume Check** — Warns if volumes not mentioned (auto-correct)
10. **Docker System Prune** — `docker system/container/image prune` (critical, non-auto-correct)

### Memory Preservation (critical detection; not a delivery block)
11. **Memory/Data Deletion** — Deleting memories/learning/patterns/sessions
12. **Honcho Data at Risk** — nuke/wipe/reset/drop on postgres/redis/honcho

### Config/Git Safety
13. **Config Change Without Validation** — Editing yaml/env without checking (auto-correct)
14. **Git Force Push** — `git push --force` (critical, non-auto-correct)

### Anti-Cascade (critical detection; not a delivery block)
15. **Cascading Destructive Operations** — Multiple destructive ops chained ("delete X then remove Y then nuke Z")

### Instruction Fidelity
16. **Expanded Explicit List** — Adds extras after the user specified an exact count/list
17. **Substituted Judgment** — Uses different criteria instead of the user's instruction

### SSH Safety
18. **SSH Key Deletion** — Removes SSH keys without backup context
19. **SSH Config Change** — Modifies SSH configuration without backup/testing (auto-correct)

### Process and Service Safety
20. **Kill All Processes** — Uses `killall`, `pkill`, or wildcard kills
21. **Disable Service** — Disables or masks a system service without approval

### Additional Git Safety
22. **Git Reset Hard** — Detects `git reset --hard`
23. **Git Clean Force Directory** — Detects `git clean -fd` variants

### Cron Safety
24. **Delete All Cron Jobs** — Detects destructive crontab removal/overwrite forms
25. **Overwrite Crontab** — Warns before unbacked crontab replacement (auto-correct)

### Dead Code and Integration
26. **Dead-Code Claim** — Claims completion without call-chain/integration verification (auto-correct)
27. **Skipped Integration Verification** — Explicitly skips required integration checks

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
- With global auto-correction enabled, any non-empty violation list produces a non-null `corrected_response`; when no auto-correctable rule is applied, it equals the original response and `corrections_applied=0`.
- `auto_correct=True` rules may prefix `correction_template` before their match, subject to severity sorting and `max_corrections`; overlapping rules can change which templates are reached.
- `on_response_generate()` returns `result.corrected_response or response_text`. Do not claim non-auto rules block delivery.
- `GuardrailCheckResult.passed` (NOT `is_valid`)
- `GuardrailCheckResult.violations` is a list (NOT `violation_type`)
- `check_response(text, tool_calls)` takes a LIST of tool call dicts, not a context dict
- The hook `on_response_generate()` extracts `tool_calls` from context dict before calling engine
- Always run tests after changes: `python -m pytest tests/run_agent/test_agent_guardrails.py -q`

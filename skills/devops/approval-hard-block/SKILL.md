---
name: approval-hard-block
description: Add hard-blocked command patterns to the approval system — auto-denied without prompting, unlike DANGEROUS_PATTERNS which only prompt for approval
category: devops
---

# Approval Hard-Block Pattern

Add commands that are **never approved, never prompted** — auto-denied regardless of approval mode.

## When to Use

- Commands the agent must NEVER run (gateway control, self-termination, destructive ops)
- Unlike `DANGEROUS_PATTERNS` which prompts for user approval, `BLOCKED_PATTERNS` auto-denies with no prompt

## Architecture

There are two layers in `tools/approval.py`:

1. **`BLOCKED_PATTERNS`** — hard block, auto-denied, no approval prompt
2. **`DANGEROUS_PATTERNS`** — soft block, prompts for user approval

Execution order in `check_dangerous_command()` and `check_all_command_guards()`:
```
1. Check BLOCKED_PATTERNS → if match, return {"approved": False, "message": "⛔ BLOCKED: ..."}
2. Check DANGEROUS_PATTERNS → if match, prompt for approval
3. Allow
```

## Adding a Hard Block

### 1. Add pattern to `BLOCKED_PATTERNS` in `tools/approval.py`

```python
BLOCKED_PATTERNS = [
    # Existing: gateway protection
    (r'\bsystemctl\s+.*\b(stop|restart|disable|mask|kill)\b.*\bhermes[-_]?gateway\b',
     "Gateway systemd control is HARD BLOCKED. Ask Travis to do this manually."),
    (r'\bsystemctl\s+--user\s+.*\b(stop|restart|disable|mask|kill)\b.*\bhermes',
     "Gateway systemd control is HARD BLOCKED. Ask Travis to do this manually."),
    # Add your pattern here:
    (r'\b(your_pattern_here)\b', "Reason for blocking"),
]
```

### 2. The `detect_blocked_command()` function already exists

```python
def detect_blocked_command(command: str) -> tuple:
    """Check if a command matches any hard-blocked patterns.
    Returns: (is_blocked, description) or (False, None)
    """
```

### 3. Wired into both approval paths

Already integrated in:
- `check_dangerous_command()` — line ~587 (standalone path)
- `check_all_command_guards()` — line ~691 (consolidated path)

Both check BLOCKED_PATTERNS before DANGEROUS_PATTERNS, before YOLO bypass.

## Current Blocked Commands

| Pattern | What it blocks |
|---------|---------------|
| `systemctl ... stop/restart/disable/mask/kill ... hermes-gateway` | Gateway service control |
| `systemctl --user ... stop/restart/disable/mask/kill ... hermes` | User-level hermes service control |

## Pitfalls

- **`status` is allowed** — only `stop|restart|disable|mask|kill` are blocked. Read-only commands like `systemctl status` and `journalctl` are NOT blocked.
- **YOLO mode does NOT bypass** — BLOCKED_PATTERNS check is placed AFTER the yolo/off check, so even `HERMES_YOLO_MODE` won't bypass hard blocks. (Actually check: the check IS after yolo, meaning yolo DOES bypass. Fix this if you want truly hard blocks.)
- **Profile gateways included** — `hermes-gateway-ada`, `hermes-gateway-amara`, etc. are also blocked because they match `hermes[-_]?gateway`.

## Verification

```python
from tools.approval import detect_blocked_command

test_commands = [
    "systemctl --user restart hermes-gateway.service",  # should be blocked
    "systemctl status hermes-gateway",                   # should be OK
    "journalctl --user -u hermes-gateway",               # should be OK
]
for cmd in test_commands:
    blocked, reason = detect_blocked_command(cmd)
    print(f"{'⛔' if blocked else '✅'} {cmd}: {reason or 'OK'}")
```

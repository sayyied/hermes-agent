---
name: infra-guardrails
description: Enforce real verification in monitoring — prevent false "healthy" claims based on container status alone
category: devops
version: 1.0
---

# Infrastructure Guardrails

Enforce real verification in monitoring and health checks. Prevent agents from claiming services are "healthy" based on container status, static config, or open ports alone.

## Problem
Monitors can show "🟢 healthy" based only on `docker ps` (container Up) without checking if the actual application responds. This produces false positives that hide real failures.

## Solution
`custom/agent/infra_guardrails.py` — Hard-coded Python rules that check monitoring reports for violations before delivery.

## 5 Rules
1. **no-container-only-health** — Can't call a service healthy based on container Up alone. Must verify via HTTP API call.
2. **no-static-as-metric** — Can't show model/provider names AS the health evidence. OK as context after real metrics.
3. **verify-every-endpoint** — Each service needs its own verification. Can't check one and assume others.
4. **port-open-is-not-healthy** — Open TCP port ≠ working service. Must send actual request.
5. **failure-must-show-reason** — Can't report "DOWN" without HTTP code, error, or timeout reason.

## Usage

### In a monitor script
```python
from agent.infra_guardrails import get_infra_guardrails

guardrails = get_infra_guardrails()
result = guardrails.check_report(report_text)
if not result.passed:
    for v in result.violations:
        print(f"[{v.severity}] {v.rule_name}: {v.violation_text[:80]}")
```

### CLI check
```bash
python3 custom/agent/infra_guardrails.py check report.txt
python3 custom/agent/infra_guardrails.py rules  # list all rules
```

### Adding custom rules
```python
guardrails.add_rule({
    "id": "my-rule",
    "name": "My Rule",
    "pattern": r"regex pattern",
    "severity": "critical",
})
```

## Integration with Hourly Monitor
`scripts/honcho-monitor-hourly.py` auto-checks its output before printing. Violations are appended to the report.

## Key Design Decisions
- Container section shows raw status WITHOUT "(healthy)" label — just "Up 10 hours"
- Provider/model annotation lines are OK when preceded by real metrics
- Each LLM endpoint (Deriver, Summary, Dream) must have its own API call with real response data

## API Discovery Notes
- **Deriver**: `GET /v3/workspaces/{ws}/queue/status` — returns total/completed/pending/in_progress
- **Summary**: `GET /v3/workspaces/{ws}/sessions/{sid}/summaries` — check short_summary/long_summary fields
- **Dream**: `POST /v3/workspaces/{ws}/schedule_dream` with `{"observer": "travis", "dream_type": "omni"}` — 204 = healthy
- dream_type enum: only `"omni"` is valid

## Testing
```bash
python3 -m pytest custom/tests/test_infra_guardrails.py -v
# 20 tests covering all rules + edge cases
```

## Files
- `custom/agent/infra_guardrails.py` — engine + rules + verify functions
- `custom/tests/test_infra_guardrails.py` — 20 tests
- `scripts/honcho-monitor-hourly.py` — integrated consumer

## Pitfalls (Learned Through Trial & Error)

### 1. Regex patterns need BOTH orderings
Container status appears as both "healthy Up 8h" and "Up 8h (healthy)". Pattern must match both:
```python
r"(?:🟢|✅)\s+\w+.*(?:healthy|HEALTHY|operational|Up\s+\d+\s*(?:hour|min|day)).*(?:Up\s+\d+\s*(?:hour|min|day)|healthy|HEALTHY|operational)"
```

### 2. Container section is raw data, NOT a health claim
Showing `🟢 api: Up 10 hours` is fine — it's just Docker status. The violation only fires when `(healthy)` is appended without app-layer verification. Fix: strip "(healthy)" from container status in your monitor:
```python
status_text = status_text.replace(" (healthy)", "").replace(" (unhealthy)", "")
```

### 3. Provider annotation after real metrics is OK
`🔌 Provider: OpenRouter | Models: gpt-4o-mini` is fine AFTER real metrics. Only catches when model names appear AS the health evidence on a `🟢` line without HTTP/queue/session data. Pattern uses negative lookahead for metrics:
```python
r"(?:🟢|healthy|ok)\s+\w+.*(?:model|provider):\s*[a-zA-Z0-9/_.-]+(?![\s\S]{0,150}(?:HTTP|queue|sessions|backlog|endpoint responsive|total))"
```

### 4. Failure reason needs $ end-of-line anchoring
`🔴 Dream: ERROR | HTTP 500: Internal Server Error` should NOT trigger — the reason is after `|`. Use `$` anchor:
```python
r"(?:🔴|❌)\s*\w+[:\s]*(?:DOWN|ERROR|FAILED|UNHEALTHY)\s*$"
```
Match: `🔴 api: DOWN` — No match: `🔴 api: DOWN | Connection refused`

### 5. Lookahead distance for multi-section reports
100 chars may not span between container section and LLM section in a full report. Container lines can trigger false positives when HTTP metrics are 200+ chars away. Solution: strip "(healthy)" from container section so lines don't match the pattern at all.

### 6. Port-open pattern needs verification keyword exclusion
`port open — tested API response, service is healthy` should NOT trigger. Add negative lookahead for verification keywords:
```python
r"(?:port.*open|connection.*success|socket.*ok)(?![\s\S]{0,100}(?:tested|verified|curl|HTTP|api.*response|confirmed))[\s\S]{0,100}(?:healthy|working|operational|good)"
```

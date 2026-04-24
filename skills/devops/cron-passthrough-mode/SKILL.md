---
name: cron-passthrough-mode
description: Deliver raw cron script output directly to Telegram without LLM processing — no synthesis, no SILENT, zero API cost
category: devops
---

# Cron Passthrough Mode

Deliver script output directly from cron jobs without LLM processing. No agent created, no synthesis, no SILENT suppression, zero API cost.

## When to Use

- Monitoring reports where raw metrics matter more than interpretation
- Any cron job with a script that already produces formatted output
- Jobs where the LLM keeps synthesizing despite "copy exactly" instructions
- Cost-sensitive recurring jobs (no API calls)

## Setup

### 1. Set passthrough on the cron job

```python
import json

jobs_file = "~/.hermes/cron/jobs.json"
with open(jobs_file) as f:
    data = json.load(f)

for job in data["jobs"]:
    if job["id"] == "YOUR_JOB_ID":
        job["passthrough"] = True
        break

with open(jobs_file, "w") as f:
    json.dump(data, f, indent=2)
```

Or via the cronjob tool (if it accepts the param):

```python
cronjob(action='update', job_id='...', passthrough=True)
```

### 2. Requirements

- `script` field must be set (passthrough only works with scripts)
- `deliver` field must be set to a target (telegram, origin, etc.)
- Gateway must be restarted after manual JSON edits: `systemctl --user restart hermes-gateway`

### 3. What it does

When `passthrough: true` is set on a job:

1. Script runs via `_run_job_script()` as normal
2. Script stdout is set as `final_response` directly
3. No `AIAgent` is created — no model, no API call, no cost
4. SILENT suppression is skipped — output always delivers
5. Output is wrapped with cron header (job name, run time, mode)
6. Delivered to configured target as-is

## How It Works

In `cron/scheduler.py`, `run_job()` checks for passthrough at the top:

```python
if job.get("passthrough") and job.get("script"):
    success, script_output = _run_job_script(script_path)
    # Deliver directly — no AIAgent created
    return True, output, script_output, None
```

In `tick()`, the SILENT check is skipped for passthrough jobs:

```python
if should_deliver and success and not job.get("passthrough") and SILENT_MARKER in deliver_content.strip().upper():
    should_deliver = False
```

## Verification

After setup, trigger the job and check output:

```bash
# Check output has passthrough mode marker
grep "passthrough" ~/.hermes/cron/output/<job_id>/$(ls -t ~/.hermes/cron/output/<job_id>/ | head -1)

# Should show: **Mode:** passthrough (no LLM)
```

## Files Modified

- `cron/scheduler.py` — passthrough execution path in `run_job()`, SILENT bypass in `tick()`
- `cron/jobs.py` — `passthrough` field in `create_job()` and job dict
- `tools/cronjob_tools.py` — `passthrough` param in handler, schema, `_format_job()`

## Pitfalls

- **Gateway restart required** after manual JSON edits — gateway caches jobs in memory. Use `systemctl --user restart hermes-gateway`.
- **Script must exist** — passthrough without a script falls through to normal LLM mode
- **No [SILENT] for passthrough** — if script outputs empty, you get empty delivery (no suppression)
- **cronjob tool update may not apply passthrough** — the tool's update action may not reliably set `passthrough` through the API. If `cronjob(action='update', passthrough=True)` doesn't take effect, edit `~/.hermes/cron/jobs.json` directly:
  ```python
  import json
  with open(os.path.expanduser("~/.hermes/cron/jobs.json")) as f:
      data = json.load(f)
  for job in data["jobs"]:
      if job["id"] == "JOB_ID":
          job["passthrough"] = True
  with open(os.path.expanduser("~/.hermes/cron/jobs.json"), "w") as f:
      json.dump(data, f, indent=2)
  ```
  Then restart the gateway.

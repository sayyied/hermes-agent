---
name: hermes-cron-registry-recovery
description: Recover and investigate Hermes cron registry loss or sudden job-count collapse while preserving scripts, outputs, profile-local stores, scheduler safety, and post-restore registry hardening.
triggers:
  - hermes cron list suddenly returns 0 jobs or far fewer jobs than expected
  - ~/.hermes/cron/jobs.json is missing, empty, corrupt, or older than cron outputs
  - scheduled jobs stopped while ~/.hermes/cron/output and ~/.hermes/scripts still exist
  - need to restore cron jobs from backup and install a registry watchdog afterward
  - need to explain why output artifacts survived while the root cron job list vanished from backups without guessing job IDs or mutating unrelated profile crons
  - need to explain why cron artifacts survived even though scheduler jobs disappeared
finality: provisional
related_skills:
  - cron-job-empty-results-debug
  - enhanced-cron-briefing
  - hermes-system-audit
---

# Hermes cron registry recovery

Use this when Hermes scheduled jobs vanish from `hermes cron list`, especially after a registry/state-file loss. The key model: root cron jobs are defined by one registry file, usually `~/.hermes/cron/jobs.json`; scripts and output directories are separate artifacts and can survive even when the scheduler has zero jobs.

## Operating rules

1. Do not recreate, remove, pause, resume, or run cron jobs by guessing.
2. First preserve evidence: current `~/.hermes/cron/`, backup candidates, job outputs, timestamps, and profile-local cron stores.
3. Restore only the intended store. Root cron and profile cron stores are separate; profile-local stores live under `~/.hermes/profiles/<profile>/cron/jobs.json`.
4. Preserve paused state from the backup. Do not convert paused jobs to active just because they are present.
5. After restore, verify both registry visibility and actual scheduler pickup. `hermes cron list` alone is necessary but not sufficient.
6. Be honest about traceability. Without auditd/inotify/process accounting, a missing `jobs.json` can usually be narrowed to a time window but not attributed to an exact command.

## Recovery workflow

### 1. Confirm the failure mode

Check whether the registry is missing/corrupt and whether artifacts survived:

```bash
hermes cron list
stat ~/.hermes/cron ~/.hermes/cron/jobs.json 2>&1 || true
find ~/.hermes/cron/output -maxdepth 2 -type f | tail -20
find ~/.hermes/scripts -maxdepth 1 -type f | grep -E 'cron|monitor|watch|producer|tick|broker' || true
```

Interpretation:
- `hermes cron list` returns 0 and `jobs.json` is missing: central registry loss.
- output dirs still present: prior job history survived.
- scripts still present: execution assets survived.
- profile cron files still present: only the root store may be affected.

### 2. Snapshot before restore

Create a timestamped recovery snapshot before writing anything:

```bash
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
SNAP="$HOME/.hermes/cron/restore-snapshots/$STAMP"
mkdir -p "$SNAP"
stat ~/.hermes/cron ~/.hermes/cron/jobs.json 2>&1 | tee "$SNAP/before-stat.txt" || true
[ -f ~/.hermes/cron/jobs.json ] && cp -a ~/.hermes/cron/jobs.json "$SNAP/jobs.json.before"
```

### 3. Locate the newest known-good registry

Search backups and compare job counts/timestamps:

```bash
find ~/.hermes -path '*/cron/jobs.json' -type f -print
python - <<'PY'
import json
from pathlib import Path
for p in Path.home().joinpath('.hermes').rglob('jobs.json'):
    if '/cron/' not in str(p):
        continue
    try:
        data=json.load(open(p)); count=len(data.get('jobs',[]))
    except Exception as e:
        count=f'ERR:{e}'
    st=p.stat()
    print(p, 'count=', count, 'mtime=', st.st_mtime, 'size=', st.st_size)
PY
```

Prefer the newest backup that is known to contain the expected jobs and expected paused/active states.

### 4. Restore the registry file, not individual jobs

If the live registry disappeared, copying the known-good `jobs.json` is safer than manually recreating jobs because it preserves IDs, schedules, delivery targets, paused states, repeats, scripts, and passthrough/no-agent flags.

```bash
SRC=/path/to/known-good/cron/jobs.json
LIVE=$HOME/.hermes/cron/jobs.json
cp -a "$SRC" "$SNAP/jobs.json.source"
install -m 600 "$SRC" "$LIVE"
```

### 5. Normalize stale next-run times if needed

After restoring an older backup, `next_run_at` may be stale. The scheduler may eventually advance it, but a controlled fast-forward avoids a thundering backlog and makes the next intended run explicit. Use Hermes cron code if available rather than hand-writing cron math:

```bash
cd ~/.hermes/hermes-agent
python - <<'PY'
import json, shutil
from pathlib import Path
from datetime import datetime
from hermes_time import now
from cron.jobs import compute_next_run
p=Path.home()/'.hermes/cron/jobs.json'
bak=p.with_name('jobs.json.bak-fastforward-' + datetime.utcnow().strftime('%Y%m%dT%H%M%SZ'))
shutil.copy2(p,bak)
data=json.loads(p.read_text())
base=now().isoformat()
for j in data.get('jobs',[]):
    if not j.get('enabled', True) or j.get('state') == 'paused':
        continue
    new=compute_next_run(j.get('schedule',{}), base)
    if new:
        j['next_run_at']=new
        j['state']='scheduled'
data['updated_at']=now().isoformat()
p.write_text(json.dumps(data, indent=2, sort_keys=False)+'\n')
print('backup', bak)
PY
```

Pitfall: only fast-forward active/scheduled jobs. Do not alter paused jobs.

### 6. Verify registry and actual scheduler pickup

Run both static and live checks:

```bash
hermes cron list
cd ~/.hermes/hermes-agent && python - <<'PY'
from cron.jobs import load_jobs
jobs=load_jobs()
print('load_jobs_count', len(jobs))
for j in jobs:
    print(j.get('id'), j.get('enabled', True), j.get('state'), j.get('name'))
PY
```

Then wait for the shortest-interval job and confirm a new output file and updated `last_run_at`:

```bash
find ~/.hermes/cron/output/<job_id> -type f -newermt '<restore-time>' -print
hermes cron list
```

For no-agent/passthrough jobs, empty stdout may produce a `silent (empty output)` record. That can be healthy; inspect the job script semantics before calling it failed.

## Trace workflow

Use this to answer “how did this happen?” without overclaiming.

1. Establish last known good cron registry:
   - session transcript where `cronjob list` showed expected jobs
   - latest output file timestamp under `~/.hermes/cron/output/<job_id>/`
   - backup `jobs.json` mtime/count
2. Establish first known bad state:
   - `hermes cron list` count 0 or missing jobs
   - `stat ~/.hermes/cron/jobs.json` missing/corrupt
3. Search for explicit destructive actions:
   - shell histories for `jobs.json`, `hermes cron remove`, `rm.*cron`
   - session DB for `cronjob remove`, `hermes cron`, `jobs.json`
   - Hermes logs for `cron`, `jobs.json`, `remove`, `unlink`, `FileNotFound`
4. Check profile stores separately:
   - `~/.hermes/profiles/*/cron/jobs.json`
   - Do not treat surviving profile crons as evidence root was healthy.
5. State confidence clearly:
   - high confidence on registry loss if `jobs.json` is absent and outputs/scripts remain
   - medium confidence on time window from output mtimes and last good transcript
   - low confidence on culprit unless audit logs or explicit command records exist

## Explanation pattern for Travis

Use this concise explanation:

- “All root crons disappeared from the scheduler because the single root registry file vanished: `~/.hermes/cron/jobs.json`.”
- “The scripts and old outputs were not deleted because they live separately under `~/.hermes/scripts/` and `~/.hermes/cron/output/`.”
- “Profile cron stores are separate, so a profile-local cron file can survive while root has zero jobs.”
- “I can prove the failure mode and time window; I cannot honestly name the exact deleting command without audit logs.”

## Hardening after recovery

Recommended after any unexplained registry loss:

- Add periodic backup/watchdog for `~/.hermes/cron/jobs.json`.
- Alert if the file disappears, becomes invalid JSON, or job count drops sharply.
- Keep rolling timestamped copies in `~/.hermes/cron/registry-backups/`.
- For high concern, enable audit/inotify monitoring on `~/.hermes/cron/jobs.json` so future deletions have process attribution.

See `references/2026-06-cron-registry-loss.md` for the session-specific restoration pattern and evidence language.

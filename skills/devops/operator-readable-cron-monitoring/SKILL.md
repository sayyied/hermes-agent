---
name: operator-readable-cron-monitoring
category: devops
description: Build and repair operator-facing cron/watchdog reports so they distinguish health, action, scope, rolling windows, and customer-readable verdicts instead of shipping ambiguous raw metrics.
author: Sayeeda
version: 1.0.0
---

# Operator-Readable Cron Monitoring

## Trigger

Use this when a scheduled Hermes cron/watchdog report is technically running but Travis says the output does not read well, is ambiguous, looks like AI slop, confuses a warning with an action, or makes historical counters look like current events. Also use when debugging script-only/no-agent cron failures where the delivered error summary may obscure the saved cron output.

## Core rule

A cron report is a product/operator surface. It must answer:

1. What is the current verdict?
2. What metric is being measured?
3. What scope does the metric cover?
4. Is this a condition, an action, or a historical event?
5. What should the operator do next, if anything?

Raw counters are not enough. Ambiguous labels are bugs.

## Diagnostic sequence

1. Inspect the saved cron output before trusting the notification summary.
   - Cron wrapper messages can say provider/fallback failure even when a no-agent script simply timed out.
   - Look under `~/.hermes/cron/output/<job_id>/` for the exact run artifact.
2. Run the script directly with timing.
   - Use `/usr/bin/time` and, if needed, a small profiler wrapper around major functions.
   - For SQLite-heavy monitors, time each query or report section separately.
3. Separate runtime health from report quality.
   - A script can be healthy while the operator-facing wording is unacceptable.
   - A pressure check can succeed while the actual mutation/action never happened.
4. Patch wording and/or collection logic, then run the script directly and inspect the rendered section.
5. If a cron run is needed to prove scheduler integration, run the job and verify a new output artifact/status.

## Wording rules

- Name the **thing** and the **scope**: `root/default trim sweep`, `all-profile pressure scan`, `delivery broker`, `source producer`.
- Label rolling windows explicitly: `0 in last 24h`, not just `0 success`.
- Pair rolling windows with absolute timestamps: `last trim ever=YYYY-MM-DD HH:MM:SS`.
- Distinguish condition from action:
  - pressure / watch / trigger = condition
  - trim / writeback / ingest / deliver = action
- Say whether the job is scan-only or mutating.
- Avoid bare `success` without saying success of what.

## CMC overflow/trim report semantics

For CMC memory-health crons:

- **Overflow pressure** means `MEMORY.md` / `USER.md` fullness.
- **Trim/writeback** means the mutation that moves oldest entries into CMC and rewrites markdown toward target capacity.
- Use the threshold language: `80% watch only → 90% trim trigger → target after trim ≈50%`.
- Root/default memory files and all-profile scans are different scopes:
  - `Root/default trim executions` = trims performed by the default profile path/log.
  - `All-profile pressure scan` = visibility across profile-local memory files.
  - If the default cron only scans member/profile files, say `scan/report only; not a per-profile trim executor`.
- A rolling 24h trim count can make yesterday's trim look like today's trim. Always render `N in last 24h` plus `last trim ever=<timestamp>`.

Good CMC report shape:

```text
3) Overflow & Writeback
• Meaning: overflow pressure = file fullness; trim = the writeback action that moves oldest entries into CMC and rewrites the file down to ≈50%.
• Thresholds: 80% watch only → 90% trim trigger → target after trim ≈50%.
• Root/default trim state: clear_below_warning | planned_action=none_required | confirmation=no_trim_needed_currently
• Root/default trim sweep: ok
• Root files:
  - MEMORY.md: 1497/2200 chars (68.0%)
  - USER.md: 959/1375 chars (69.7%)
• Last 24h operations:
  - Root/default pressure checks: 26 success / 0 failure | last check=...
  - Root/default trim executions: 0 in last 24h / 0 failure | last trim ever=...
• All-profile memory-file pressure scan (scan/report only; not a per-profile trim executor):
  - States: triggers=0 | warnings=1 | over-limit=0 | clear=15
```

## SQLite monitor performance pattern

Large local SQLite monitors can time out even when the underlying system is healthy.

- Do not count every table blindly; FTS virtual/shadow tables can be expensive.
- Count only report-relevant tables.
- Add non-destructive indexes for repeated health-window queries when needed.
- Time query groups before patching logic.

Example durable fix pattern:

```python
report_tables = [
    "raw_events", "evidence_items", "provenance_edges", "sessions",
    "sources", "source_snapshots", "memories", "memory_proposals",
    "retrieval_queries", "retrieval_results", "audit_events",
]
counts = {t: q1(conn, f"SELECT COUNT(*) FROM {t}") for t in report_tables}
```

Common indexes for CMC/Hermes monitor windows:

```sql
CREATE INDEX IF NOT EXISTS idx_raw_events_ingested_at ON raw_events(ingested_at);
CREATE INDEX IF NOT EXISTS idx_evidence_items_created_at ON evidence_items(created_at);
CREATE INDEX IF NOT EXISTS idx_raw_events_privacy_class ON raw_events(privacy_class);
CREATE INDEX IF NOT EXISTS idx_raw_events_event_type ON raw_events(event_type);
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
CREATE INDEX IF NOT EXISTS idx_messages_role_timestamp_tool ON messages(role, timestamp, tool_name);
```

Only add indexes after confirming the query path and checking disk/DB posture; indexes are non-destructive but still mutate the DB.

## Verification checklist

- Direct script run exits 0.
- Runtime fits comfortably under the cron timeout.
- Rendered output contains clear scope labels.
- Rolling-window counters cannot be misread as event dates.
- Scan-only versus mutation-capable behavior is explicit.
- Current verdict matches the evidence, not just the job exit status.

## References

- `references/cmc-overflow-trim-metric-semantics-2026-07-09.md` — session-specific CMC wording and timeout/performance repair notes.

---
name: cron-job-empty-results-debug
description: Diagnose why a scheduled cron job that processing time-windowed data returns zero empty results. Systematically trace from script location through time-filter logic to actual data timestamps to identify mismatches.
triggers:
  - cron job returns "0 processed" or all-zero metrics unexpectedly
  - scheduled script runs but finds no recent data
  - time-windowed pipeline appears inactive
  - need to distinguish between broken pipeline vs data age issues
finality: provisional
steps:
  - step: Locate script
    note: "Search across possible home directories (~/.hermes/scripts/, /home/tcf/, /home/ubuntu/) — cron envs may have different HOME than interactive shell."
    commands:
      - "find ~ -name <script_name> -maxdepth 6 2>/dev/null"
      - "ls ~/.hermes/scripts/ | grep <script_name>"
  - step: Read source to understand time window
    note: "Identify lookback period (hours/days), timestamp field used, filtering logic. Common: hours=168 (7d), timedelta(hours=...), datetime.now() - ..."
    commands:
      - "grep -n 'hours\|timedelta\|cutoff' <script_path>"
  - step: Check data store timestamps directly
    note: "Query actual data source (Honcho API, database, file system) to find most recent record timestamps. Compare against script cutoff time."
    api_patterns:
      - "POST /v3/workspaces/{ws}/sessions/{session}/messages/list with pagination"
      - "Check both message metadata timestamp and content.timestamp fields"
  - step: Cross-check local vs remote storage
    note: "If system uses both local file storage (~/.hermes/learning/reflections/) and remote stores (Honcho), verify both to understand backfill state vs real-time ingestion."
    commands:
      - "ls -lt ~/.hermes/learning/reflections/ | head -5"
      - "jq -r '.timestamp' <file>"
  - step: Validate diagnosis
    note: "Calculate: (now - latest_timestamp). If > time_window_hours, zero result is expected — pipeline waiting for new data. If ≤ time_window but still zero, investigate filtering bugs (field name mismatches, timezone issues, JSON parse errors)."
  - step: Document finding
    note: "If root cause is 'all data older than time window,' fix is: (a) adjust lookback window if legitimate, (b) restart real-time ingestion if stopped, (c) re-backfill with current timestamps if backfill used stale dates."
pitfalls:
  - "Honcho stores timestamp in both message metadata (msg.timestamp) and content JSON (content.timestamp) — orchestrators typically read content field."
  - "Pagination: Always iterate all pages (page++ until page >= total_pages) — messages reverse-chronological, page 1 is newest, but recent data might be on page N if backfilled in bulk."
  - "Home directory confusion: cron jobs often run as different users (tcf vs ubuntu). Always try both ~/.hermes and /home/{user}/.hermes paths."
  - "Timezone: datetime.fromisoformat(ts.replace('Z', '+00:00')) parses UTC 'Z' suffix — missing this can cause naive vs aware datetime comparison errors."
  - "Silent filtering: if JSON parsing fails in reflection loop (try/except pass), reflections silently dropped. Verify content is valid JSON and contains expected fields."
signs_of_healthy_pipeline:
  - "At least one reflection with timestamp within lookback window exists in Honcho for each active profile"
  - "Recent files present in ~/.hermes/learning/reflections/ with timestamps < 24h old"
  - "Orchestrator reports 'reflections_processed > 0' on multiple consecutive runs"
when_to_use: "Use BEFORE declaring cron job broken — distinguish between 'pipeline is broken' vs 'pipeline healthy but no new qualifying events.' Use when metrics show extended zeros, especially after system migrations or storage backfills."
related_skills:
  - "hermes-system-audit — broader component health checks beyond time-window issues"
  - "honcho-api-conventions — correct Honcho REST API usage and pagination patterns"
  - "integration-guardrails — verifying cron jobs are actually firing and connected"
---

---
name: honcho-feature-investigation
description: Systematic methodology to debug Honcho subsystems (deriver, dream, insight-harvest, summary). Distinguishes bugs from threshold/monitoring issues.
triggers:
  - "honcho subsystem isn't working"
  - "dream/summary/insight not running"
  - "verify feature is functional"
  - "honcho feature broken"
category: devops
---

# Skill: Honcho Feature Debug Investigation

**Purpose:** Systematically verify whether an Honcho subsystem (deriver, dream, insight-harvest, summary, etc.) is broken, misconfigured, or operating correctly but with unmet expectations.

**When to use:** User reports "X isn't working" or requests verification that a feature is functional.

**Prerequisites:** Access to Honcho containers (docker exec), database (psql), configuration files, and logs.

---

## Investigation Methodology

### 1. Confirm Feature Exists in Codebase

```bash
# Search deriver container for feature module
docker exec honcho-deriver-1 find /app/src -type d -name "*<feature>*"
# Or search files
docker exec honcho-deriver-1 grep -r "class.*Dream\|def.*dream" /app/src --include=*.py -l
```

**Why:** Many "missing" features are actually integrated into the deriver container (dream, summary processing, reconciler).

### 2. Check Container Health & Logs

```bash
# Container status
docker ps --filter name=honcho

# Recent logs for feature activity
docker logs honcho-deriver-1 --tail 1000 | grep -i "<feature>"
docker logs honcho-api-1 --tail 500 | grep -i "<feature>"
```

**Look for:**
- Performance metrics (e.g., `⚡ PERFORMANCE - dream_orchestrator_<run_id>`)
- Error messages
- Startup/shutdown events

### 3. Query Database for Feature Evidence

Identify the right tables:

```sql
-- General observation storage
SELECT COUNT(*) FROM documents WHERE level='<level>';  -- explicit, deductive, inductive
SELECT COUNT(*) FROM message_embeddings;

-- Queue tasks
SELECT task_type, COUNT(*) FROM queue GROUP BY task_type;
SELECT * FROM queue WHERE task_type='<feature>' ORDER BY created_at DESC LIMIT 5;

-- Feature-specific metadata
SELECT * FROM collections;  -- internal_metadata may have dream state
SELECT * FROM peer_cards;   -- updated by some features

-- Sessions/workspaces
SELECT * FROM llm_sessions WHERE task_type='<feature>' ORDER BY created_at DESC LIMIT 5;
```

**Key insight:** Honcho stores observations in `documents` table with `level` field. Derived observations (from dream) have `level='deductive'` or `'inductive'`.

### 4. Review Configuration Thresholds

```bash
# Deriver config
docker exec honcho-deriver-1 cat /app/config.toml | grep -A 10 "\[<feature>\]"

# Look for:
# - ENABLED = true/false
# - DOCUMENT_THRESHOLD (for dream auto-schedule)
# - MIN_HOURS_BETWEEN_DREAMS
# - MODEL settings
```

**Common pitfall:** Feature is enabled but threshold not met (e.g., dream needs 50 docs between runs).

### 5. Test API Endpoints (if applicable)

```bash
# Check OpenAPI spec for routes
curl -s http://localhost:8001/openapi.json | jq '.paths | keys[]' | grep -i <feature>

# Direct test
curl -X POST http://localhost:8001/v3/workspaces/hermes/schedule_<feature> \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"observer": "travis", "<type>": "omni"}' -v
```

**Expected:** 200/204 for success; 404 means route doesn't exist; 500 indicates server error.

### 6. Trace Execution Path

Find where the feature is triggered:

```bash
# In deriver source
docker exec honcho-deriver-1 grep -r "check_and_schedule_<feature>\|process_<feature>" /app/src --include=*.py -B 2 -A 2
```

**Typical patterns:**
- Dream: called in `crud/representation.py` after each representation batch
- Summary: likely tied to message count or time-based triggers
- Insight-harvest: separate cron job, not deriver

### 7. Check Feature State & Conditions

For dream specifically:

```sql
-- Collections store dream state in internal_metadata
SELECT workspace_name, observer_name, observed_name, 
       internal_metadata->'dream'->>'last_dream_at' as last_dream,
       internal_metadata->'dream'->>'last_dream_document_count' as last_count
FROM collections;

-- Compare to current document count
SELECT workspace_name, observer, observed, COUNT(*) as total_docs
FROM documents 
GROUP BY workspace_name, observer, observed;

-- Calculate gap: current_docs - last_dream_count
-- If gap >= DOCUMENT_THRESHOLD (50) AND hours_since_last >= 8 → should schedule
```

### 8. Distinguish Bug vs Threshold vs Monitoring Gap

**Bug:** Feature code exists but produces errors, doesn't create expected output, or crashes.

**Threshold not met:** Feature is enabled and would trigger if conditions were satisfied. Check:
- Document count accumulation rate
- Time since last run
- Configuration values

**Monitoring gap:** Feature works but reports/metrics don't show it. Need to add to:
- `memory-stack-monitor.py` (health checks)
- `hybrid-memory-daily.py` (daily metrics)
- Cron reports

---

## Example: Dream Investigation Applied

**Findings from actual case:**
- Dream module exists at `/app/src/dreamer/` (orchestrator, specialists)
- Deriver container processes dream tasks (`consumer.py` line 125-136)
- `schedule_dream` endpoint returns 204 → API works
- `documents` table shows 4 dream outputs (deductive+inductive) for `hermes/travis`
- `collections` metadata shows `last_dream_at: 2026-04-22T19:23`, `last_dream_document_count: 4`
- Current doc count = 4 → gap = 0 (< 50 threshold) → auto-schedule blocked
- Manual API call succeeded (proves feature functional)
- **Conclusion:** Dream is NOT broken. Thresholds are conservative (50 docs, 8h). Collection needs more explicit documents before next auto-dream.

**User expectation mismatch:** Expected hourly dreams. Reality: Dreams run when 50 new docs accumulate, which may take days/weeks for low-usage collections.

**Recommended fix:** Either lower thresholds or add manual cron trigger; add dream metrics to monitoring for visibility.

---

## Decision Tree

```
User says: "X isn't working"
    |
    v
Step 1: Does code/module exist? → NO: Not installed (install)
    | YES
    v
Step 2: Is container running/healthy? → NO: Container down (restart)
    | YES
    v
Step 3: Any logs/errors? → YES: Bug (fix error)
    | NO
    v
Step 4: Check threshold/conditions met? → NO: Configuration issue (adjust thresholds)
    | YES
    v
Step 5: Look for output evidence (DB rows, metrics) → YES: Feature works, monitoring gap (add metrics)
    | NO: Bug (trace processing path)
```

---

## Anti-Patterns to Avoid

- ❌ **Assume missing container** → Dream runs inside deriver, not separate container
- ❌ **Conflate messages with documents** → Dream thresholds count `documents` table, not raw messages
- ❌ **Add duplicate scheduling** → Auto-schedule already exists; don't cron both
- ❌ **Rename or重构** → Feature is correctly named; avoid renaming confusion
- ❌ **Ignore thresholds** → High thresholds are intentional, not bugs

---

## Common Configurations to Check

```toml
[dream]
ENABLED = true
DOCUMENT_THRESHOLD = 50          # New docs needed since last dream
MIN_HOURS_BETWEEN_DREAMS = 8     # Cooldown period
ENABLED_TYPES = ["omni"]
PROVIDER = "vllm"
MODEL = "openai/gpt-4o-mini"
```

---

## Metrics to Expose in Monitoring

- `dream_queue_pending`: count of `queue` items with task_type='dream' and NOT processed
- `dream_queue_processed_24h`: count of dream tasks completed in last day
- `dream_documents_created_24h`: count of `documents` with level IN ('deductive','inductive') created in last day
- `dream_collections_pending`: collections where `(current_docs - last_dream_count) >= threshold` but not yet dreamed (should be >0 if working)
- `dream_last_run_hours_ago`: time since last dream per collection

Add these to `memory-stack-monitor.py` and daily brief for full visibility.

---

## Related Skills

- `system-audit-memory-layer` (health check framework)
- `trading-bot-regression-debug` (systematic debugging methodology)
- `infra-guardrails` (monitoring validation)

---

## When to Update This Skill

After debugging a new Honcho feature, add:
- Feature-specific table names
- Threshold parameters
- Log patterns to look for
- Common misconceptions
- Example fixes

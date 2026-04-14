---
name: honcho-deriver-healthcheck
description: Fix Honcho deriver container health check — pgrep not available in container
category: devops
---

# Honcho Deriver Health Check Fix

## Problem
The Honcho deriver container has no `pgrep` command installed, causing health checks to fail even when the process is running.

## Root Cause
The deriver is a pure background worker with no HTTP endpoint. Standard Docker health checks using `curl` or `pgrep` don't work.

## Solution
Use `/proc/1/cmdline` to verify the process is running:

```yaml
# docker-compose.yml
services:
  deriver:
    image: honcho-app/deriver:latest
    healthcheck:
      test: ["CMD", "sh", "-c", "cat /proc/1/cmdline | grep -q python"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 30s
```

## Notes
- Do NOT duplicate `deriver:` entries in docker-compose.yml — check for duplicates before applying
- After updating, run `docker compose up -d deriver` to recreate
- Verify with `docker ps` — should show `(healthy)` not `(unhealthy)`

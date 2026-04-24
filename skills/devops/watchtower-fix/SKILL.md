---
name: watchtower-fix
description: Diagnose and fix Docker Watchtower containers — common pitfalls, safe deployment, and verification.
category: devops
---

# Docker Watchtower Fix & Deploy

Diagnose broken Watchtower containers and deploy safely. Trigger when: Watchtower is crash-looping, not detecting updates, or user asks about Watchtower management.

## Common Pitfall: API Version Mismatch

Watchtower's `latest` tag defaults to `--api-version 1.25`. Docker 20+ requires 1.44+, Docker 28+ requires 1.47+. The container will crash-loop silently.

**Symptoms:**
- Container status: `Restarting (1)` in a loop
- Logs show: `Error response from daemon: client version 1.25 is too old. Minimum supported API version is 1.44`

**Fix:** Pass `--api-version 1.44` (or higher) as a container argument, NOT an env var.

## Diagnosis Steps

```bash
# 1. Check container status
docker ps -a | grep watchtower

# 2. Check logs for API version error
docker logs <watchtower_container> --tail 20

# 3. Check what Docker API version the server needs
docker version --format '{{.Server.APIVersion}}'

# 4. Check what Watchtower is configured to watch
docker inspect <container> --format '{{json .Config.Env}}' | python3 -m json.tool

# 5. Check which containers have watchtower labels (if WATCHTOWER_LABEL_ENABLE=true)
docker ps -a --format '{{.Names}}' | while read c; do
  label=$(docker inspect "$c" --format '{{index .Config.Labels "com.centurylinklabs.watchtower.enable"}}' 2>/dev/null)
  [ -n "$label" ] && echo "$c → $label"
done
```

## Safe Deployment (Monitor-Only)

ALWAYS use monitor-only mode for servers with persistent data. Auto-updating database containers will destroy volumes.

```bash
docker run -d \
  --name hermes-watchtower \
  --restart always \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -e WATCHTOWER_POLL_INTERVAL=3600 \
  -e WATCHTOWER_CLEANUP=true \
  -e WATCHTOWER_INCLUDE_STOPPED=false \
  containrrr/watchtower:latest \
  --api-version 1.44 \
  --monitor-only \
  container1 container2 container3
```

**Key flags:**
- `--api-version 1.44` — REQUIRED for Docker 20+. Match to your Docker server version.
- `--monitor-only` — Check for updates but NEVER recreate containers. Remove only for stateless containers.
- `WATCHTOWER_CLEANUP=true` — Remove old images after updates.
- `WATCHTOWER_INCLUDE_STOPPED=false` — Don't touch stopped containers.
- Named containers at end — explicit list of what to watch.

## Label-Based Filtering

If `WATCHTOWER_LABEL_ENABLE=true`, Watchtower ONLY watches containers with label `com.centurylinklabs.watchtower.enable=true`. Containers without this label are ignored entirely.

To opt-in a container: add label `com.centurylinklabs.watchtower.enable=true`

## Verifying Deployment

```bash
# Check it's running (not restarting)
docker ps | grep watchtower

# Check logs for successful startup
docker logs hermes-watchtower --tail 10

# Expected:
# "Watchtower 1.7.1"
# "Scheduling first run: <timestamp>"
# "Note that the first check will be performed in 59 minutes, 59 seconds"
```

## Removing Safely

Watchtower is stateless — stopping/removing it loses nothing. All state is in the watched containers' volumes.

```bash
docker stop hermes-watchtower && docker rm hermes-watchtower
```

## Version Reference

| Docker Server | Min API Version | Watchtower flag |
|---------------|----------------|-----------------|
| 20.x | 1.41 | --api-version 1.44 |
| 24.x | 1.44 | --api-version 1.44 |
| 27.x | 1.47 | --api-version 1.47 |
| 28.x+ | 1.47 | --api-version 1.47 |
| 29.x | 1.53 | --api-version 1.44* |

*API version 1.44 is backward-compatible with newer Docker servers. The minimum required is 1.44 — you can use 1.44 for Docker 20-29 safely. Only bump higher if 1.44 stops working.

Always check: `docker version --format '{{.Server.APIVersion}}'`

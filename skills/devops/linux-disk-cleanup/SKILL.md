---
name: linux-disk-cleanup
description: Safely audit and reclaim disk space on Linux workstations/servers by measuring before/after, cleaning rebuildable caches, pruning non-running Docker data without touching volumes, and escalating destructive cleanup only with explicit approval.
---

# Linux Disk Cleanup

Use this skill when Travis asks about free disk space, large/extraneous files, cache cleanup, Docker cleanup, or reclaiming space on a Linux host.

## Operating principles

- Measure first, clean second, verify last.
- Treat caches and non-running Docker artifacts as the first cleanup tier.
- Do not delete project data, model files, profile directories, backups, Android SDKs, Docker volumes, databases, or anything under another Hermes profile unless Travis explicitly approves that exact scope.
- Prefer commands that preserve running services and data-bearing volumes.
- Report before/after numbers in plain terms: total, used, free, percent, and approximate recovered space.

## Discovery checklist

1. Measure filesystem and inode pressure:

```bash
df -hT /
df -ih /
```

2. Find top-level consumers without crossing filesystems:

```bash
du -xhd1 "$HOME" 2>/dev/null | sort -h | tail -30
```

3. Inspect likely large rebuildable areas:

```bash
du -xhd1 "$HOME/.cache" "$HOME/.gradle" "$HOME/.npm" 2>/dev/null | sort -h | tail -40
docker system df 2>/dev/null || true
du -sh /var/cache/apt /var/log 2>/dev/null || true
```

4. If Hermes is large, inspect but do not delete by default:

```bash
du -xhd1 "$HOME/.hermes" 2>/dev/null | sort -h | tail -40
du -xhd1 "$HOME/.hermes/projects" 2>/dev/null | sort -h | tail -40
```

## Safe first-pass cleanup

These are generally rebuildable and appropriate when Travis approves cache cleanup:

```bash
# Python / uv
uv cache clean 2>/dev/null || true
pip cache purge 2>/dev/null || true
pip3 cache purge 2>/dev/null || true

# Node
npm cache clean --force 2>/dev/null || true
rm -rf "$HOME/.npm/_npx" "$HOME/.npm/_prebuilds" "$HOME/.npm/_logs" 2>/dev/null || true
yarn cache clean 2>/dev/null || true

# Gradle caches: recoverable but future builds redownload
command -v gradle >/dev/null 2>&1 && gradle --stop || true
rm -rf "$HOME/.gradle/caches" "$HOME/.gradle/daemon" "$HOME/.gradle/workers" "$HOME/.gradle/.tmp" "$HOME/.gradle/wrapper/dists" 2>/dev/null || true

# User cache directory: only after confirming cache cleanup scope
find "$HOME/.cache" -mindepth 1 -maxdepth 1 -exec rm -rf {} + 2>/dev/null || true
```

## Docker cleanup without deleting data volumes

When Travis asks for non-running Docker data cleanup, use:

```bash
docker system prune -af
docker builder prune -af
docker system df
```

Important:
- Do not pass `--volumes` unless Travis explicitly approves Docker volume deletion.
- Running containers are preserved by `docker system prune`.
- Unused networks/images/build cache may be removed and may need re-pulling/rebuilding later.

## Apt cache cleanup

```bash
sudo apt-get clean
sudo apt-get autoclean -y
```

Do not truncate `/var/log` blindly. If logs are large, inspect journal/log rotation first and ask before destructive log cleanup.

## Verification

After cleanup, run:

```bash
df -hT /
docker system df 2>/dev/null || true
du -sh "$HOME/.cache" "$HOME/.npm" "$HOME/.gradle" /var/cache/apt 2>/dev/null || true
du -xhd1 "$HOME" 2>/dev/null | sort -h | tail -25
```

Report:
- Before free/used/use%.
- After free/used/use%.
- Approximate reclaimed space.
- What was cleaned.
- What was intentionally not touched.
- Remaining large candidates, separated into safe/confirm/do-not-touch categories.

## Pitfalls

- Cache cleanup can be surprisingly high-impact; do it before touching project directories or backups.
- Docker volumes often contain databases or app state. Never remove them as part of generic cleanup.
- Hermes directories may contain profiles, memories, skills, project repos, checkpoints, sessions, and backups. Inspect size, but require explicit path-level approval before deleting.
- Android SDK and Gradle caches are different: Gradle caches are rebuildable; Android SDK components are toolchain installs and should not be deleted blindly.

## References

- `references/cache-and-docker-cleanup-2026-05.md` — concrete example of a successful cache + non-running Docker cleanup that recovered about 110G while preserving volumes and project data.

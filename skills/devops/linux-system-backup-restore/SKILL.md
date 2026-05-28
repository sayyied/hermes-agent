---
name: linux-system-backup-restore
description: Set up and verify Linux bare-metal imaging, encrypted incremental backups, restoration docs, and safe scheduling without pretending same-disk backups are disaster recovery.
category: devops
version: 1.0
---

# Linux System Backup and Restore

Use this skill when asked to set up, audit, repair, or document Linux system imaging, incremental backups, disaster recovery, bare-metal restore, Restic/Borg backup automation, external backup media, restore testing, or system-state capture.

## Operating principle

Do not confuse convenience backup with disaster recovery. A backup repository on the same internal disk as `/` is not a meaningful recovery plan for disk loss, corruption, theft, ransomware, or accidental repartitioning. If external/off-host storage is not present, install the kit and safety checks, but report clearly that the system is not yet disaster-recoverable until the first external/off-host backup and image exist.

## Target architecture

Use two layers:

1. **Pristine bare-metal image**
   - Created offline from a live USB/rescue environment when possible.
   - Captures partition table, EFI/system partitions, root filesystem, and disk metadata.
   - Use Clonezilla/Rescuezilla, or a scripted `dd`/compression workflow if appropriate.
   - Do not call a live image of a mounted ext4 root “pristine.”

2. **Encrypted incremental backups**
   - Restic or Borg snapshots of the live system to external/off-host storage.
   - Covers daily drift: user home, app state, configs, project data, Docker bind data/volumes where safe, package manifests, and system metadata.
   - Use retention and periodic integrity checks.

## Discovery checklist

Before designing or installing anything, gather current state with real commands:

```bash
date -Is
uname -a
. /etc/os-release && echo "$PRETTY_NAME"
id
lsblk -o NAME,TYPE,SIZE,FSTYPE,FSVER,LABEL,UUID,MOUNTPOINTS,MODEL,SERIAL
df -hT
findmnt -no SOURCE,FSTYPE,OPTIONS /
systemctl is-active docker 2>/dev/null || true
docker ps --format '{{.Names}}\t{{.Status}}' 2>/dev/null || true
for c in restic borg borgmatic timeshift rsync partclone fsarchiver smartctl systemctl crontab apt dpkg; do command -v "$c" || true; done
```

Also inspect high-volume paths, but avoid huge raw output. Summarize what matters: root filesystem type, used space, disk model, mountpoints, Docker presence, and backup-relevant data locations.

## Tooling defaults

Preferred live incremental tool: **Restic**

Reasons:
- encrypted repository by default;
- deduplicated incremental snapshots;
- straightforward restore and check commands;
- works well with systemd timers;
- supports local, mounted, SFTP, S3, and many rclone backends.

Optional/secondary tools:
- Borg/Borgmatic when Borg repos are already standard in the environment.
- partclone/fsarchiver for filesystem-level offline imaging.
- Clonezilla/Rescuezilla for operator-friendly bare-metal imaging.
- smartmontools for disk health baselining.

## Safe setup pattern

1. Install missing packages:

```bash
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y restic borgbackup borgmatic partclone fsarchiver smartmontools pv moreutils
```

2. Create a root-owned config directory, password file, excludes file, scripts, and systemd timer.
3. Make the scheduled job refuse same-disk backups unless explicitly overridden.
4. Generate a system manifest before each backup.
5. Verify the timer and run a non-destructive dry run/status check.
6. Give the user exact physical-media next steps: attach disk, mount path, initialize repo, run first backup, run test restore.

## Same-disk guardrail

Any automated backup script should compare the mount source for the repository parent with the mount source for `/`:

```bash
repo_parent="$(dirname "$RESTIC_REPOSITORY")"
src="$(findmnt -T "$repo_parent" -no SOURCE || true)"
root_src="$(findmnt -T / -no SOURCE || true)"
if [[ "$ALLOW_SAME_DISK" != "1" && "$src" == "$root_src" ]]; then
  echo "refusing same-disk backup" >&2
  exit 1
fi
```

For scheduled systemd jobs, prefer a clean `SKIP` exit code when external storage is absent, so missed media does not look like a broken script while still avoiding false success claims.

## Manifest requirements

Capture enough state to rebuild the machine and understand what changed:

- `date -Is`
- `uname -a`
- `/etc/os-release`
- `lsblk`
- `findmnt`
- `df -hT`
- `dpkg-query` package list
- `apt-mark showmanual`
- `systemctl list-unit-files`
- `systemctl list-timers --all`
- Docker containers, volumes, networks if Docker exists
- user and root crontabs
- archive of `/etc`

Keep manifests inside both local state and the backup snapshot.

## Exclude policy

Exclude pseudo-filesystems and noisy caches by default:

```text
/dev
/proc
/sys
/run
/tmp
/var/tmp
/mnt
/media
/lost+found
/swapfile
/var/cache
/var/log/journal
/var/lib/docker/overlay2
/var/lib/docker/tmp
/var/lib/containerd
/home/*/.cache
/home/*/.local/share/Trash
```

Be careful with Docker: do not blindly backup overlay layers as if they were durable application data. Prefer backing up compose files, bind mounts, named-volume exports, databases via dumps, and service manifests when possible.

## Restore proof

A backup is not complete until restore is tested. Minimum proof:

```bash
sudo restic snapshots
sudo restic check
sudo mkdir -p /restore-test
sudo restic restore latest --target /restore-test --include /home/<user>/.hermes
```

For bare-metal proof, maintain a restore checklist with:
- how to boot live media;
- how to mount the backup disk;
- how to restore the image;
- how to restore latest incremental data;
- post-restore checks: `lsblk -f`, `systemctl --failed`, `docker ps`, app-specific smoke tests, backup status.

## Reporting standard

Be direct and do not overclaim:

- “Installed and scheduled” is not the same as “protected.”
- If no external/off-host backup target is mounted, say that plainly.
- Name verified facts: installed files, timer status, latest manifest path, safety-block result, SMART health.
- Name remaining physical steps: attach media, mount, initialize repo, run first backup, test restore, store password externally.

## Pitfalls

- Same-disk backups create a false sense of safety. Block them by default.
- Live imaging a mounted ext4 root is not pristine. Use live USB/rescue media for bare-metal images.
- Do not lose the repository password. Encrypted backups without the password are unrecoverable.
- Do not let scheduled backup failure spam the user when the only issue is absent external media; log a clear SKIP.
- Do not claim Docker services are covered unless their durable data paths/dumps are included and verified.

## References

- `references/tcf-ai-restic-imaging-setup-2026-05-25.md` — session-specific example: Linux Mint single-NVMe host, Restic kit, same-disk guardrail, systemd timer, manifest set, and next physical-media steps.

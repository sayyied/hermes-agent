---
name: linux-system-imaging-backup
description: Use when setting up, auditing, or restoring Linux workstation/server backups that require both pristine bare-metal imaging and encrypted incremental backups. Covers discovery, external/off-host repository safety, Restic scheduling, offline imaging, manifests, restore drills, and common traps like same-disk backups.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [linux, backups, imaging, restic, restore, disaster-recovery]
    related_skills: [infra-guardrails]
---

# Linux System Imaging and Backup

## Overview

Use a two-layer strategy for reliable Linux restoration:

1. **Pristine bare-metal image:** an offline image created from live/rescue media while the installed root filesystem is not mounted. This is for disk replacement, boot failure, or catastrophic system corruption.
2. **Encrypted incremental backups:** Restic/Borg snapshots to external or off-host storage for daily drift: user data, configuration, project files, Docker bind data, service manifests, package lists, and operational state.

Do not represent a same-disk backup as disaster recovery. A backup on the internal system disk is only a convenience copy and disappears with disk loss.

## When to Use

- The user asks for system imaging, restoration, backups, disaster recovery, or rollback protection.
- A workstation/server needs recoverability before major upgrades or risky infrastructure changes.
- You need to distinguish pristine offline images from live incremental backups.
- You are auditing whether an existing backup setup is real or only theatrical.

Do not use this for application-only export workflows unless they depend on host-level recovery.

## Discovery Checklist

Always gather live system facts with tools before designing the backup plan:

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

Also inspect large directories so exclusion rules are grounded in actual disk use:

```bash
du -xhd1 /home/$USER 2>/dev/null | sort -h | tail -30
sudo du -xhd1 / 2>/dev/null | sort -h | tail -30
```

## Recommended Architecture

### Layer 1 — Offline bare-metal image

Use Clonezilla/Rescuezilla or a vetted script from live media. The installed root filesystem should be unmounted. Capture:

- whole-disk image or partition-aware image,
- GPT/partition table backup,
- `lsblk`, `blkid`, `sfdisk --dump`, `smartctl -a`,
- checksums for image files.

Example live-media whole-disk workflow:

```bash
sudo mkdir -p /mnt/system-backup/images/$(hostname)
lsblk -o NAME,TYPE,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINTS,MODEL,SERIAL
sudo sgdisk --backup=/mnt/system-backup/images/$(hostname)/partition-table.gpt /dev/nvme0n1
sudo sfdisk --dump /dev/nvme0n1 > /mnt/system-backup/images/$(hostname)/sfdisk.dump
sudo blkid > /mnt/system-backup/images/$(hostname)/blkid.txt
sudo dd if=/dev/nvme0n1 bs=64M status=progress conv=noerror,sync | zstd -T0 -19 -o /mnt/system-backup/images/$(hostname)/disk.img.zst
sha256sum /mnt/system-backup/images/$(hostname)/disk.img.zst > /mnt/system-backup/images/$(hostname)/SHA256SUMS
```

### Layer 2 — Encrypted incremental backup

Restic is a strong default because it is encrypted, deduplicated, supports snapshots, and is simple to restore.

Default target pattern:

```bash
/mnt/system-backup/restic/<hostname>
```

Protect against false safety:

```bash
repo_parent=/mnt/system-backup/restic
root_src=$(findmnt -T / -no SOURCE)
repo_src=$(findmnt -T "$repo_parent" -no SOURCE)
if [ "$root_src" = "$repo_src" ]; then
  echo "Refusing same-disk backup" >&2
  exit 1
fi
```

For scheduled jobs, same-disk/no-media should be a clean skip, not a fake success with a local repo.

## Excludes Baseline

Start with conservative OS/runtime excludes:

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
/timeshift
/home/*/.cache
/home/*/.local/share/Trash
/var/cache
/var/log/journal
/var/lib/docker/overlay2
/var/lib/docker/tmp
/var/lib/containerd
```

Do not blindly exclude `/var/lib/docker` if Docker volumes or bind-mounted application data live there. Inspect first with `docker volume ls`, `docker inspect`, and `du`.

## Manifest Capture

Each backup run should write a small manifest directory and include it in the backup:

```bash
mkdir -p /var/lib/system-backup/manifests/$ts
uname -a > uname.txt
cp /etc/os-release os-release
lsblk -o NAME,TYPE,SIZE,FSTYPE,FSVER,LABEL,UUID,MOUNTPOINTS,MODEL,SERIAL > lsblk.txt
findmnt > findmnt.txt
df -hT > df-hT.txt
dpkg-query -W -f='${binary:Package}\t${Version}\t${Status}\n' > dpkg-packages.tsv
apt-mark showmanual > apt-manual.txt
systemctl list-unit-files > systemctl-unit-files.txt
systemctl list-timers --all > systemctl-timers.txt
docker ps --format '{{json .}}' > docker-ps.jsonl 2>/dev/null || true
docker volume ls --format '{{json .}}' > docker-volumes.jsonl 2>/dev/null || true
crontab -l > user-crontab.txt 2>/dev/null || true
sudo crontab -l > root-crontab.txt 2>/dev/null || true
tar -C / -czf etc.tar.gz etc 2>/dev/null || true
```

## Restic Run Pattern

```bash
export RESTIC_REPOSITORY=/mnt/system-backup/restic/$(hostname)
export RESTIC_PASSWORD_FILE=/etc/system-backup/restic-password
restic init
restic backup / --one-file-system --exclude-file /etc/system-backup/restic-excludes.txt --tag system-live --tag host:$(hostname)
restic forget --tag system-live --keep-daily 14 --keep-weekly 8 --keep-monthly 12 --prune
restic check --read-data-subset=1/100
```

For full verification after the first backup or periodically:

```bash
restic check --read-data
```

## Restore Drill

After the first successful backup, require a test restore before claiming the setup works:

```bash
sudo mkdir -p /restore-test
sudo restic --password-file /etc/system-backup/restic-password -r /mnt/system-backup/restic/$(hostname) restore latest --target /restore-test --include /home/$USER/.hermes
ls -la /restore-test/home/$USER/.hermes
```

Bare-metal restore sequence:

1. Boot live/rescue media.
2. Attach and mount backup storage.
3. Verify image checksum.
4. Restore the whole-disk image to replacement disk.
5. Reboot into restored OS.
6. Mount incremental repository.
7. Restore latest changed files if the image is older than the Restic snapshot.
8. Verify `lsblk -f`, `systemctl --failed`, Docker services, application health, and backup status.

## Common Pitfalls

1. **Same-disk backup theater.** A repo under `/mnt` is not external if `/mnt` is just a directory on `/`. Always compare `findmnt -T /` and `findmnt -T <repo-parent>`.
2. **Live image called pristine.** `dd` of a mounted ext4 root may boot, but it is not a clean pristine image. For pristine state, boot live media.
3. **No password escrow.** Encrypted backups are unrecoverable without the Restic/Borg password. Copy it to an external password manager/offline vault.
4. **No restore test.** A backup that has never been restored is an assumption, not a recovery system.
5. **Docker data blind spots.** Docker `overlay2` is usually disposable image/cache data, but volumes and bind mounts may hold real application state. Inspect before excluding.
6. **Over-broad cache exclusions.** Large caches can be excluded, but language/tool caches may contain expensive-to-recreate artifacts. Decide consciously.
7. **Timer failure hidden by success.** If no external disk is mounted, scheduled jobs should log `SKIP` clearly. Do not report that a backup occurred.

## Verification Checklist

- [ ] OS, disk layout, filesystem, mount source, and used space discovered with live commands.
- [ ] External/off-host target identified and same-disk guard tested.
- [ ] Encryption password created with `0600` root permissions and escrowed outside the host.
- [ ] Excludes file reviewed against actual large directories and Docker storage layout.
- [ ] Manifest capture works and includes package/systemd/Docker/storage metadata.
- [ ] Timer installed and logs either real backup success or explicit safe skip.
- [ ] First Restic repository initialized only on external/off-host storage.
- [ ] First backup completed and `restic snapshots` shows it.
- [ ] `restic check` passed.
- [ ] Test restore into `/restore-test` completed.
- [ ] Offline image created from live media and checksum recorded.
- [ ] Bare-metal restore procedure documented for the specific host.

---
name: nextcloud-docker-permissions-quota
description: Diagnose and fix Dockerized Nextcloud write failures caused by bind-mount ownership/ACL issues or app-level user quotas. Use when Nextcloud rename/create/delete/upload fails with permission denied, read-only behavior, or "storage quota exceeded" despite host disk space being available.
tags:
  - nextcloud
  - docker
  - permissions
  - acl
  - quota
  - webdav
  - systemd
---

# Nextcloud Docker permissions and quota repair

Use this when a Dockerized Nextcloud instance has partial write access, bind-mounted folders require repeated manual permission fixes, or the UI/WebDAV reports `storage quota exceeded` while the host disk still has space.

## Key lessons

- Nextcloud web/PHP processes usually run as `www-data` uid/gid `33` inside the official container.
- Host bind mounts owned by the host user with mode `755` are readable but not writable by container `www-data`.
- Fixing current permissions is not enough; new folders need default ACLs so future files/folders inherit write access.
- A rename/move can fail with `storage quota exceeded` if Nextcloud's internal user quota is exceeded, even when the host filesystem has plenty of free space.
- Nextcloud file cache may need `occ files:scan` after host-side changes.

## Diagnostic workflow

1. Locate deployment:

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' | grep -i nextcloud || true
systemctl list-units --type=service --all --no-pager | grep -i nextcloud || true
find ~ /opt /srv -maxdepth 4 \( -name 'docker-compose.yml' -o -name 'compose.yml' -o -name 'docker-compose.yaml' -o -name 'compose.yaml' \) 2>/dev/null | grep -i nextcloud || true
```

2. Inspect mounts and runtime users:

```bash
docker inspect nextcloud --format '{{json .Mounts}}' | python3 -m json.tool
docker exec nextcloud sh -lc 'ps -eo user,group,pid,comm | head -20; getent passwd www-data; getent group www-data'
docker exec nextcloud sh -lc 'php occ config:system:get datadirectory 2>/dev/null || true'
```

3. Check host permissions/ACLs for each writable bind source:

```bash
stat -c '%a %u:%g %U:%G %n' /path/to/bind/source
getfacl -cp /path/to/bind/source | sed -n '1,25p'
```

4. Check quota vs real disk space:

```bash
docker exec -u 33:33 nextcloud php occ user:info USERNAME
docker exec nextcloud df -h /var/www/html /var/www/html/data /tmp
df -h /var/lib/docker /home /tmp /
df -ih /var/lib/docker /home /tmp /
```

If `occ user:info` shows `free: 0`, `used` above `quota`, or a finite quota like `10737418240` while `df -h` shows plenty of space, it is an app-level Nextcloud quota issue.

## Persistent ACL repair pattern

Create a reusable script that parses the compose file for writable absolute host bind mounts, applies ACLs for both the host user and container `www-data`, and sets default ACLs on every directory.

Example script skeleton:

```bash
#!/usr/bin/env bash
set -euo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-/path/to/docker-compose.yml}"
HOST_USER="${HOST_USER:-tcf}"
NC_UID="${NC_UID:-33}"
NC_GID="${NC_GID:-33}"

command -v setfacl >/dev/null 2>&1 || { echo "Install package: acl" >&2; exit 1; }

mapfile -t SOURCES < <(python3 - "$COMPOSE_FILE" <<'PY'
import os, sys
compose = sys.argv[1]
seen = set()
for raw in open(compose, encoding='utf-8'):
    s = raw.strip()
    if not s.startswith('- '):
        continue
    item = s[2:].strip().strip('"').strip("'")
    if not item.startswith('/'):
        continue
    if item.endswith(':ro') or ':ro,' in item:
        continue
    host = item.split(':', 1)[0]
    if not host.startswith('/') or os.path.isfile(host):
        continue
    if host not in seen:
        seen.add(host)
        print(host)
PY
)

# Optional: include native Nextcloud files directory inside named Docker volume.
VOLUME_FILES="/var/lib/docker/volumes/COMPOSEPROJECT_nextcloud_data/_data/data/USERNAME/files"
[[ -d "$VOLUME_FILES" ]] && SOURCES+=("$VOLUME_FILES")

for path in "${SOURCES[@]}"; do
  [[ -e "$path" ]] || install -d -o "$HOST_USER" -g "$HOST_USER" "$path"
  [[ -d "$path" ]] || continue
  echo "Fixing ACL inheritance on: $path"
  setfacl -R -m "u:${HOST_USER}:rwx,u:${NC_UID}:rwx,g:${NC_GID}:rwx,m::rwx" "$path"
  find "$path" -type d -exec setfacl -m "d:u:${HOST_USER}:rwx,d:u:${NC_UID}:rwx,d:g:${NC_GID}:rwx,d:m::rwx" {} +
done
```

Install and run:

```bash
chmod +x ./nextcloud-fix-permissions.sh
sudo install -o root -g root -m 0755 ./nextcloud-fix-permissions.sh /usr/local/sbin/nextcloud-fix-permissions
sudo /usr/local/sbin/nextcloud-fix-permissions
```

## Make ACL repair persistent under systemd

If Nextcloud is started via a systemd service, add a drop-in before container startup:

```bash
sudo mkdir -p /etc/systemd/system/nextcloud.service.d
printf '%s\n' '[Service]' 'ExecStartPre=/usr/local/sbin/nextcloud-fix-permissions' | sudo tee /etc/systemd/system/nextcloud.service.d/10-permissions.conf >/dev/null
sudo systemctl daemon-reload
systemctl cat nextcloud.service --no-pager
```

If the original unit already has an `ExecStartPre=-docker compose down`, the new drop-in adds another `ExecStartPre`; systemd will run both in order.

## Fix app-level quota

For a personal/self-hosted admin account where unlimited storage is desired:

```bash
docker exec -u 33:33 nextcloud php occ user:setting USERNAME files quota none
docker exec -u 33:33 nextcloud php occ config:app:set files default_quota --value='none'
docker exec -u 33:33 nextcloud php occ user:info USERNAME
```

Expected signs after fix:

- `quota: none`
- `storage.free` is nonzero and roughly based on real disk space
- `storage.quota: -3` for unlimited quota in Nextcloud internals

## Cache cleanup and rescan

After permission/quota changes or host-side file changes:

```bash
docker exec -u 33:33 nextcloud php occ files:cleanup
docker exec -u 33:33 nextcloud php occ files:scan --path='USERNAME/files'
```

## Verification

1. Verify container `www-data` can write every mounted folder:

```bash
docker exec -u 33:33 nextcloud sh -lc '
set -eu
for d in "/var/www/html/data/USERNAME/files/Folder1" "/var/www/html/data/USERNAME/files/Folder2"; do
  test -d "$d" || { echo "MISSING $d"; exit 10; }
  td="$d/.nextcloud-perm-test-$$"
  mkdir "$td"
  printf ok > "$td/write-test.txt"
  rm -f "$td/write-test.txt"
  rmdir "$td"
  echo "OK $d"
done
'
```

2. Verify host-created folders inherit default ACLs:

```bash
TESTDIR=/path/to/bind/source/.host-acl-test-$$
mkdir "$TESTDIR"
getfacl -cp "$TESTDIR" | sed -n '1,25p'
rmdir "$TESTDIR"
```

Look for entries like:

```text
user:www-data:rwx
user:HOSTUSER:rwx
group:www-data:rwx
default:user:www-data:rwx
default:user:HOSTUSER:rwx
default:group:www-data:rwx
```

3. Optional WebDAV smoke test if credentials are available:

```bash
BASE='http://HOST:PORT/remote.php/dav/files/USERNAME'
TESTDIR="quota-rename-test-$(date +%s)"
curl -fsS -u "USERNAME:PASSWORD" -X MKCOL "$BASE/$TESTDIR"
printf 'hello' | curl -fsS -u "USERNAME:PASSWORD" -T - "$BASE/$TESTDIR/original.txt"
curl -fsS -u "USERNAME:PASSWORD" -X MOVE -H "Destination: $BASE/$TESTDIR/renamed.txt" "$BASE/$TESTDIR/original.txt"
curl -fsS -u "USERNAME:PASSWORD" -X DELETE "$BASE/$TESTDIR/renamed.txt"
curl -fsS -u "USERNAME:PASSWORD" -X DELETE "$BASE/$TESTDIR"
```

## Pitfalls

- Do not treat `storage quota exceeded` as disk exhaustion until both `occ user:info` and `df -h` are checked.
- Do not only run `chown -R`; host tools may need ownership to remain with the host user. ACLs are usually the safer shared-write solution.
- Do not forget default ACLs (`d:u:...`) or the problem will return for newly-created folders.
- Exclude read-only compose mounts (`:ro`) from write repair.
- WebDAV auth may fail if the stored admin env password is stale or if app passwords are required; quota verification via `occ user:info` is still reliable.
- `occ files:scan` may take minutes on large trees; use a generous timeout.
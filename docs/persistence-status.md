# Persistence Status - ALS & Learning System

## Summary: ✅ ALL PERSISTENT

All learning data is stored on persistent storage and survives restarts.

---

## Docker Volumes (Persistent)

| Service | Volume | Mount Point | Data |
|---------|--------|-------------|------|
| Honcho PostgreSQL | `honcho_pgdata` | `/var/lib/postgresql/data` | Learning tables, messages, patterns |
| Honcho Redis | `honcho_redis-data` | `/data` | Session cache, pub/sub |
| Hermes PostgreSQL | `hermes_postgres_data` | - | Legacy memory data |

### Verification

```bash
# Check volumes exist
docker volume ls | grep -E 'honcho|postgres|redis'

# Check volume details
docker volume inspect honcho_pgdata
docker volume inspect honcho_redis-data
```

---

## Learning Tables (PostgreSQL - Persistent)

| Table | Purpose | Status |
|-------|---------|--------|
| `reflections` | Task reflections with success tracking | ✅ Created |
| `council_patterns` | Cross-validated patterns | ✅ Created |
| `council_guardrails` | Guardrails distributed to profiles | ✅ Created |
| `tool_metrics` | Per-tool performance tracking | ✅ Created |
| `learning_sync_log` | Distribution tracking | ✅ Created |
| `domain_specialists` | Profile expertise by domain | ✅ Created (8 rows) |

### Verification

```bash
# Check tables exist
docker exec honcho-database-1 psql -U honcho -d honcho -c "\dt"

# Check row counts
docker exec honcho-database-1 psql -U honcho -d honcho -c "
SELECT 
    'reflections' as table_name, COUNT(*) as rows 
FROM reflections
UNION ALL
SELECT 'council_patterns', COUNT(*) FROM council_patterns
UNION ALL
SELECT 'council_guardrails', COUNT(*) FROM council_guardrails
UNION ALL
SELECT 'tool_metrics', COUNT(*) FROM tool_metrics
UNION ALL
SELECT 'learning_sync_log', COUNT(*) FROM learning_sync_log
UNION ALL
SELECT 'domain_specialists', COUNT(*) FROM domain_specialists;
"
```

---

## Local Files (Persistent - NVMe Storage)

| Path | Content | Size |
|------|---------|------|
| `~/.hermes/learning/reflections/` | 226 reflection JSON files | ~285 KB |
| `~/.hermes/learning/detected_patterns.json` | Pattern detection output | - |

### Storage Location

- **Device**: `/dev/nvme0n1p2` (NVMe SSD)
- **Mount**: `/` (root filesystem)
- **Usage**: 209G / 468G (48%)
- **Type**: Persistent local storage

---

## Data Flow

```
Reflection Generated
     ↓
┌─────────────────────────────────┐
│  Dual Storage (Redundant)       │
├─────────────────────────────────┤
│  1. Honcho PostgreSQL           │ ← Docker volume (persistent)
│     - learning tables           │
│     - messages API              │
│                                 │
│  2. Local Files                 │ ← NVMe SSD (persistent)
│     - ~/.hermes/learning/       │
└─────────────────────────────────┘
     ↓
Survives:
  ✅ Container restarts
  ✅ System reboots
  ✅ Docker daemon restarts
  ✅ Power failures (SSD)
```

---

## Persistence Guarantees

| Component | Persistence Method | Survives Reboot | Survives Docker Restart |
|-----------|-------------------|-----------------|------------------------|
| Learning Tables | Docker volume `honcho_pgdata` | ✅ Yes | ✅ Yes |
| Redis Cache | Docker volume `honcho_redis-data` | ✅ Yes | ✅ Yes |
| Reflection Files | NVMe SSD (`~/.hermes/learning/`) | ✅ Yes | ✅ Yes |
| Pattern Detection | NVMe SSD + Docker volume | ✅ Yes | ✅ Yes |

---

## Backup Recommendations

### Critical Data
1. **Honcho PostgreSQL** - Backup `honcho_pgdata` volume
2. **Learning directory** - Backup `~/.hermes/learning/`

### Backup Commands

```bash
# Backup Honcho PostgreSQL
docker exec honcho-database-1 pg_dump -U honcho honcho > ~/honcho_backup.sql

# Backup learning files
tar -czf ~/learning_backup.tar.gz ~/.hermes/learning/

# Backup Docker volumes
docker run --rm -v honcho_pgdata:/data -v $(pwd):/backup alpine tar czf /backup/honcho_pgdata.tar.gz -C /data .
```

---

## Status: ✅ FULLY PERSISTENT

All learning data is stored on persistent storage and will survive:
- Container restarts
- System reboots
- Docker daemon restarts
- Power failures (SSD)

No data loss risk for the learning system.

---

*Document created: April 9, 2026*
*Status: Verified*

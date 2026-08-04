"""Deterministic, read-only skill inventory and provenance projection.

This module deliberately avoids Curator, cron, prompt-builder, plugin activation,
and every write-capable usage helper.  It inspects source files in memory and
emits proposal-only migration actions.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote

from agent.skill_utils import (
    SKILL_SUPPORT_DIRS,
    extract_skill_description,
    iter_skill_index_files,
    skill_matches_environment,
    skill_matches_platform,
    yaml_load,
)
from hermes_constants import get_hermes_home

_SCHEMA_VERSION = 1
_USAGE_COUNTERS = ("use_count", "view_count", "patch_count")
_ACTIVITY_TIMESTAMPS = ("last_used_at", "last_viewed_at", "last_patched_at", "archived_at")
_VALID_USAGE_STATES = {"active", "stale", "archived"}
_KNOWN_USAGE_FIELDS = {
    *_USAGE_COUNTERS,
    *_ACTIVITY_TIMESTAMPS,
    "created_at",
    "pinned",
    "state",
    "created_by",
    "agent_created",
}
_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
_REVIEW_NAME_RE = re.compile(
    r"(?:\b20\d{2}[-_]?\d{2}[-_]?\d{2}\b|\b(?:session|sprint|phase|project)[-_ ]?\d+\b)",
    re.IGNORECASE,
)
_ABSOLUTE_PATH_RE = re.compile(
    r"(?<![:\w])/(?:[^\s\[\](){}<>\"']+/)*[^\s\[\](){}<>\"']+"
)
_WINDOWS_ABSOLUTE_PATH_RE = re.compile(
    r"(?i)\b[a-z]:\\(?:[^\s\[\](){}<>\"']+\\)*[^\s\[\](){}<>\"']+"
)
_SECRET_VALUE_RE = re.compile(
    r"(?i)(?:bearer\s+[a-z0-9._~+/=-]{8,}|(?:sk|ghp|github_pat)_[a-z0-9_-]{8,}|"
    r"(?:api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+)"
)


def _stable_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _stable_id(prefix: str, value: Any) -> str:
    return f"{prefix}-{_stable_hash(value)[:16]}"


def _normal_relative(value: str) -> str:
    raw = str(value or "").replace("\\", "/").strip()
    raw = raw.lstrip("/")
    parts = []
    for part in PurePosixPath(raw).parts:
        if part in ("", ".", "/"):
            continue
        if part == "..":
            raise ValueError("skill identity may not contain '..' traversal")
        parts.append(part)
    if not parts:
        raise ValueError("skill identity requires a relative skill directory")
    return "/".join(parts)


def canonical_skill_id(root_kind: str, relative_skill_dir: str, *, root_id: str | None = None) -> str:
    """Return a deterministic source-qualified skill identity."""
    kind = str(root_kind or "").strip().lower()
    relative = _normal_relative(relative_skill_dir)
    if kind == "local":
        return f"local:{relative}"
    if kind == "external":
        if not root_id or not re.fullmatch(r"[0-9a-f]{12}", str(root_id)):
            raise ValueError("external identity requires a 12-character hex root fingerprint")
        return f"external:{root_id}:{relative}"
    if kind == "plugin":
        namespace = str(root_id or "").strip()
        if not namespace or ":" in namespace or "/" in namespace:
            raise ValueError("plugin identity requires a valid namespace")
        return f"plugin:{namespace}:{relative}"
    raise ValueError(f"unsupported skill root kind: {root_kind!r}")


def _issue(kind: str, subject: str, detail: str, *, blocking: bool = False) -> dict:
    core = {"kind": kind, "subject": subject, "detail": detail, "blocking": bool(blocking)}
    return {"issue_id": _stable_id("issue", core), **core}


def _conflict(kind: str, alias: str, canonical_ids: list[str], detail: str) -> dict:
    core = {
        "kind": kind,
        "alias": alias,
        "canonical_ids": sorted(set(canonical_ids)),
        "detail": detail,
    }
    return {"conflict_id": _stable_id("alias", core), **core}


def _safe_source_key(value: str) -> str:
    text = str(value)
    if any(marker in text.lower() for marker in ("secret", "token", "password", "api_key", "apikey")):
        return f"sensitive_alias:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"
    if Path(text).expanduser().is_absolute() or re.match(r"^[A-Za-z]:[\\/]", text):
        return f"absolute_alias:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"
    return _sanitize_text(text)


def _sanitize_text(value: str) -> str:
    """Redact embedded absolute paths and credential-like values."""
    text = str(value)

    def replace_path(match: re.Match) -> str:
        start = match.start()
        if "://" in text[max(0, start - 12):start]:
            return match.group(0)
        digest = hashlib.sha256(match.group(0).encode("utf-8")).hexdigest()[:12]
        return f"<absolute-path:{digest}>"

    text = _ABSOLUTE_PATH_RE.sub(replace_path, text)
    text = _WINDOWS_ABSOLUTE_PATH_RE.sub(replace_path, text)
    return _SECRET_VALUE_RE.sub("<redacted-secret>", text)


def _sanitize_evidence(value: Any, *, key: str = "") -> Any:
    """Preserve evidence shape without emitting secrets or absolute paths."""
    lowered = key.lower()
    if any(marker in lowered for marker in ("secret", "token", "password", "api_key", "apikey")):
        return "<redacted>"
    if isinstance(value, dict):
        return {
            _safe_source_key(str(child_key)): _sanitize_evidence(child_value, key=str(child_key))
            for child_key, child_value in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, list):
        return [_sanitize_evidence(item, key=key) for item in value]
    if isinstance(value, str):
        return _sanitize_text(value)
    return value


def _read_json(path: Path) -> tuple[str, Any]:
    if not path.exists():
        return "absent", None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "error", None
    return "ok", value


def _read_config(home: Path) -> tuple[str, dict]:
    path = home / "config.yaml"
    if not path.exists():
        return "absent", {}
    try:
        value = yaml_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeError, Exception):
        return "error", {}
    return ("ok", value) if isinstance(value, dict) else ("error", {})


def _frontmatter(raw: str) -> tuple[dict, list[str]]:
    problems: list[str] = []
    match = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", raw, flags=re.DOTALL)
    if not match:
        return {}, ["missing_or_unterminated_frontmatter"]
    try:
        parsed = yaml_load(match.group(1)) or {}
    except Exception:
        return {}, ["invalid_yaml_frontmatter"]
    if not isinstance(parsed, dict):
        return {}, ["frontmatter_is_not_a_mapping"]
    if not str(parsed.get("name") or "").strip():
        problems.append("missing_name")
    if not str(parsed.get("description") or "").strip():
        problems.append("missing_description")
    return parsed, problems


def _support_metrics(
    skill_dir: Path,
) -> tuple[dict[str, list[str]], dict[str, list[str]], int, int, int, list[str]]:
    linked: dict[str, list[str]] = {}
    top_level: dict[str, list[str]] = {}
    total_count = 0
    total_bytes = 0
    review_names = 0
    errors: list[str] = []
    for support_name in sorted(SKILL_SUPPORT_DIRS):
        root = skill_dir / support_name
        if not root.is_dir():
            continue
        names: list[str] = []
        try:
            paths = sorted(
                (path for path in root.rglob("*") if path.is_file()),
                key=lambda path: path.as_posix(),
            )
        except OSError:
            errors.append(f"{support_name}:unreadable")
            continue
        for path in paths:
            rel = path.relative_to(root).as_posix()
            names.append(_sanitize_text(rel))
            total_count += 1
            try:
                total_bytes += path.stat().st_size
            except OSError:
                errors.append(f"{support_name}:stat_error")
            if _REVIEW_NAME_RE.search(path.name):
                review_names += 1
        if names:
            linked[support_name] = names
            top_level[support_name] = sorted(name for name in names if "/" not in name)
    return linked, top_level, total_count, total_bytes, review_names, sorted(set(errors))


def _broken_links(raw: str, skill_dir: Path) -> list[str]:
    broken: set[str] = set()
    try:
        root = skill_dir.resolve()
    except OSError:
        root = skill_dir.absolute()
    for match in _LINK_RE.finditer(raw):
        target = match.group(1).strip().strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:", "data:")):
            continue
        target = unquote(target.split("#", 1)[0].split("?", 1)[0]).strip()
        if not target or Path(target).is_absolute():
            continue
        candidate = skill_dir / target
        try:
            resolved = candidate.resolve()
            resolved.relative_to(root)
        except (OSError, ValueError):
            continue
        if not resolved.exists():
            broken.add(_sanitize_text(target.replace("\\", "/")))
    return sorted(broken)


def _skill_record(
    skill_md: Path,
    root: Path,
    root_kind: str,
    *,
    root_id: str | None = None,
    plugin_namespace: str | None = None,
) -> dict:
    relative_dir = skill_md.parent.relative_to(root).as_posix() if root_kind != "plugin" else skill_md.parent.name
    canonical = canonical_skill_id(root_kind, relative_dir, root_id=root_id or plugin_namespace)
    read_error = False
    try:
        raw_bytes = skill_md.read_bytes()
        raw = raw_bytes.decode("utf-8", errors="replace")
    except OSError:
        raw_bytes = b""
        raw = ""
        read_error = True
    frontmatter, malformed = _frontmatter(raw)
    if read_error:
        malformed.append("unreadable_skill_file")
    raw_display_name = str(frontmatter.get("name") or skill_md.parent.name).strip()
    raw_source_description = str(frontmatter.get("description") or "").strip().strip("'\"")
    raw_prompt_description = extract_skill_description(frontmatter)
    display_name = _sanitize_text(raw_display_name)
    source_description = _sanitize_text(raw_source_description)
    prompt_description = _sanitize_text(raw_prompt_description)
    linked, linked_top, support_count, support_bytes, review_names, support_errors = _support_metrics(
        skill_md.parent
    )
    malformed.extend(support_errors)
    broken = _broken_links(raw, skill_md.parent)
    parts = relative_dir.split("/")
    category = parts[0] if len(parts) > 1 else "uncategorized"
    aliases = {canonical, raw_display_name, skill_md.parent.name}
    if root_kind in {"local", "external"}:
        aliases.update({relative_dir, f"/{relative_dir}"})
        if len(parts) > 1:
            aliases.add(f"{parts[0]}:{raw_display_name}")
    if root_kind == "plugin" and plugin_namespace:
        aliases.add(f"{plugin_namespace}:{raw_display_name}")
    return {
        "canonical_id": canonical,
        "root_kind": root_kind,
        "relative_skill_dir": relative_dir,
        "display_name": display_name,
        "category": category,
        "lookup_aliases": sorted({_safe_source_key(a) for a in aliases if a}),
        "_private_aliases": sorted(a for a in aliases if a),
        "_raw_display_name": raw_display_name,
        "_trusted_absolute_aliases": [str(skill_md.parent), str(skill_md.parent.resolve())],
        "source_description": source_description,
        "source_description_characters": len(raw_source_description),
        "prompt_description": prompt_description,
        "prompt_description_characters": len(raw_prompt_description),
        "description_truncated": len(raw_source_description) > 60,
        "primary_bytes": len(raw_bytes),
        "primary_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "support_file_count": support_count,
        "support_bytes": support_bytes,
        "linked_files": linked,
        "linked_file_count": support_count,
        "linked_top_level_names": linked_top,
        "linked_top_level_count": sum(len(names) for names in linked_top.values()),
        "review_signal_support_filenames": review_names,
        "broken_relative_links": broken,
        "malformed_frontmatter": sorted(set(malformed)),
        "platform_compatible": skill_matches_platform(frontmatter),
        "environment_visible": skill_matches_environment(frontmatter),
        "disabled": False,
        "provenance": "unknown",
        "ownership": "unknown",
        "provenance_evidence": [],
        "curator_managed": False,
        "pinned": False,
        "cron_referenced": False,
        "protected_reasons": [],
        "usage": {},
    }


def _alias_index(skill_records: list[dict]) -> dict[str, set[str]]:
    index: dict[str, set[str]] = defaultdict(set)
    for row in skill_records:
        aliases = set(row.get("_private_aliases") or row.get("lookup_aliases") or [])
        canonical = str(row.get("canonical_id") or "")
        relative = str(row.get("relative_skill_dir") or "").replace("\\", "/").strip("/")
        display = str(row.get("_raw_display_name") or row.get("display_name") or "").strip()
        if canonical:
            aliases.add(canonical)
        if display:
            aliases.add(display)
        if relative and row.get("root_kind") in {"local", "external"}:
            aliases.update({relative, f"/{relative}", PurePosixPath(relative).name})
            parts = relative.split("/")
            if len(parts) > 1 and display:
                aliases.add(f"{parts[0]}:{display}")
        for alias in aliases:
            if alias:
                index[str(alias)].add(row["canonical_id"])
        for alias in row.get("_trusted_absolute_aliases") or []:
            if alias:
                index[str(alias)].add(row["canonical_id"])
    return index


def _parse_timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _safe_counter(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _empty_projection_record() -> dict:
    return {
        "created_by": None,
        "agent_created": False,
        "use_count": 0,
        "view_count": 0,
        "patch_count": 0,
        "activity_count": 0,
        "last_used_at": None,
        "last_viewed_at": None,
        "last_patched_at": None,
        "created_at": None,
        "state": "active",
        "pinned": False,
        "archived_at": None,
    }


def project_usage_aliases(skill_records: list[dict], raw_usage: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """Return canonical usage projections, alias conflicts, and orphan records."""
    records = sorted(skill_records, key=lambda row: row["canonical_id"])
    index = _alias_index(records)
    matched: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    invalid_sources: dict[str, list[str]] = defaultdict(list)
    conflicts: list[dict] = []
    orphans: list[dict] = []

    for raw_key, raw_record in sorted((raw_usage or {}).items(), key=lambda item: str(item[0])):
        key = str(raw_key)
        targets = sorted(index.get(key) or [])
        if len(targets) > 1:
            conflicts.append(_conflict("ambiguous_alias", _safe_source_key(key), targets, "usage alias has multiple canonical owners"))
            continue
        if not targets:
            orphans.append({
                "orphan_id": _stable_id("orphan", {"source_key": _safe_source_key(key), "record": raw_record}),
                "source_key": _safe_source_key(key),
                "record": _sanitize_evidence(raw_record),
            })
            continue
        if not isinstance(raw_record, dict):
            conflicts.append(_conflict("malformed_usage_record", _safe_source_key(key), targets, "usage value is not an object"))
            invalid_sources[targets[0]].append(key)
            continue
        invalid_fields: list[str] = []
        for field in _USAGE_COUNTERS:
            if field in raw_record:
                value = raw_record[field]
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    invalid_fields.append(field)
        for field in (*_ACTIVITY_TIMESTAMPS, "created_at"):
            if field in raw_record and raw_record[field] is not None and _parse_timestamp(raw_record[field]) is None:
                invalid_fields.append(field)
        if "pinned" in raw_record and not isinstance(raw_record["pinned"], bool):
            invalid_fields.append("pinned")
        if "agent_created" in raw_record and not isinstance(raw_record["agent_created"], bool):
            invalid_fields.append("agent_created")
        if "state" in raw_record:
            state = raw_record["state"]
            if not isinstance(state, str) or state not in _VALID_USAGE_STATES:
                invalid_fields.append("state")
        if (
            "created_by" in raw_record
            and raw_record["created_by"] is not None
            and (not isinstance(raw_record["created_by"], str) or not raw_record["created_by"].strip())
        ):
            invalid_fields.append("created_by")
        if invalid_fields:
            conflicts.append(
                _conflict(
                    "malformed_usage_field",
                    _safe_source_key(key),
                    targets,
                    "usage record has invalid field types: " + ", ".join(sorted(set(invalid_fields))),
                )
            )
            invalid_sources[targets[0]].append(key)
        matched[targets[0]].append((key, dict(raw_record)))

    projections: list[dict] = []
    for row in records:
        canonical = row["canonical_id"]
        sources = matched.get(canonical, [])
        projected = _empty_projection_record()
        unknown_fields: dict[str, dict] = {}
        for counter in _USAGE_COUNTERS:
            projected[counter] = max((_safe_counter(rec.get(counter)) for _, rec in sources), default=0)
        projected["activity_count"] = sum(projected[key] for key in _USAGE_COUNTERS)

        for field in _ACTIVITY_TIMESTAMPS:
            valid = [(dt, str(rec[field])) for _, rec in sources if (dt := _parse_timestamp(rec.get(field))) is not None]
            projected[field] = max(valid, default=(None, None), key=lambda item: item[0] or datetime.min.replace(tzinfo=timezone.utc))[1]
        created = [(dt, str(rec["created_at"])) for _, rec in sources if (dt := _parse_timestamp(rec.get("created_at"))) is not None]
        projected["created_at"] = min(created, default=(None, None), key=lambda item: item[0] or datetime.max.replace(tzinfo=timezone.utc))[1]

        pinned_values = {
            rec.get("pinned")
            for _, rec in sources
            if "pinned" in rec and isinstance(rec.get("pinned"), bool)
        }
        projected["pinned"] = True in pinned_values
        if len(pinned_values) > 1:
            conflicts.append(_conflict("pinned_conflict", canonical, [canonical], "usage aliases disagree on pinned state"))

        states = {str(rec.get("state") or "active") for _, rec in sources}
        if len(states) > 1 or "archived" in states:
            conflicts.append(_conflict("usage_state_conflict", canonical, [canonical], "installed content has conflicting lifecycle state"))
        projected["state"] = "active"

        agent_marker = any(rec.get("created_by") == "agent" or rec.get("agent_created") is True for _, rec in sources)
        projected["agent_created"] = agent_marker
        projected["created_by"] = "agent" if agent_marker else None

        for key, rec in sources:
            extras = {field: value for field, value in rec.items() if field not in _KNOWN_USAGE_FIELDS}
            if extras:
                unknown_fields[key] = extras
        projections.append({
            "canonical_id": canonical,
            "source_keys": [_safe_source_key(key) for key, _ in sources],
            "invalid_source_keys": sorted(
                {_safe_source_key(key) for key in invalid_sources.get(canonical, [])}
            ),
            "record": projected,
            "unknown_fields": {
                _safe_source_key(key): _sanitize_evidence(value)
                for key, value in sorted(unknown_fields.items())
            },
        })

    conflicts.sort(key=lambda item: item["conflict_id"])
    orphans.sort(key=lambda item: item["orphan_id"])
    return projections, conflicts, orphans


def _read_bundled(skills_root: Path) -> tuple[str, set[str], list[dict]]:
    path = skills_root / ".bundled_manifest"
    if not path.exists():
        return "absent", set(), []
    names: set[str] = set()
    issues: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return "error", set(), [_issue("bundled_source_error", "bundled", "bundled manifest is unreadable", blocking=True)]
    malformed = False
    for line in lines:
        text = line.strip()
        if not text:
            continue
        if ":" not in text or not text.split(":", 1)[0].strip():
            malformed = True
            continue
        names.add(text.split(":", 1)[0].strip())
    if malformed:
        issues.append(_issue("bundled_source_error", "bundled", "bundled manifest contains malformed entries", blocking=True))
    return ("error" if malformed else "ok"), names, issues


def _read_hub(skills_root: Path) -> tuple[str, set[str], set[str], list[dict]]:
    status, data = _read_json(skills_root / ".hub" / "lock.json")
    if status == "absent":
        return status, set(), set(), []
    if status == "error" or not isinstance(data, dict) or not isinstance(data.get("installed", {}), dict):
        return "error", set(), set(), [_issue("hub_source_error", "hub", "Hub lock is malformed or unreadable", blocking=True)]
    names: set[str] = set()
    relative_paths: set[str] = set()
    malformed = False
    for key, entry in data.get("installed", {}).items():
        if not isinstance(key, str) or not key.strip() or not isinstance(entry, dict):
            malformed = True
            continue
        names.add(key.strip())
        install_path = entry.get("install_path")
        if install_path is None:
            continue
        if not isinstance(install_path, str) or not install_path.strip():
            malformed = True
            continue
        normalized_path = install_path.replace("\\", "/").strip()
        if normalized_path.startswith("/") or re.match(r"^[A-Za-z]:/", normalized_path):
            malformed = True
            continue
        try:
            relative_paths.add(_normal_relative(normalized_path))
        except ValueError:
            malformed = True
    if malformed:
        return "error", set(), set(), [
            _issue("hub_source_error", "hub", "Hub lock contains malformed ownership entries", blocking=True)
        ]
    return "ok", names, relative_paths, []


def _external_roots(home: Path, config_status: str, config: dict) -> tuple[str, list[tuple[str, Path]], list[dict]]:
    if config_status == "error":
        return "error", [], [_issue("external_source_error", "external", "config could not be parsed for external skill roots", blocking=True)]
    raw = ((config.get("skills") or {}).get("external_dirs") if isinstance(config.get("skills"), dict) else None)
    if not raw:
        return "absent", [], []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return "error", [], [_issue("external_source_error", "external", "skills.external_dirs is not a list", blocking=True)]
    roots: list[tuple[str, Path]] = []
    missing = False
    for item in raw:
        text = str(item or "").strip()
        if not text:
            continue
        try:
            expanded = Path(os.path.expanduser(os.path.expandvars(text)))
            resolved = (home / expanded).resolve() if not expanded.is_absolute() else expanded.resolve()
        except (OSError, RuntimeError):
            missing = True
            continue
        if not resolved.is_dir():
            missing = True
            continue
        fingerprint = hashlib.sha256(str(resolved).encode("utf-8")).hexdigest()[:12]
        roots.append((fingerprint, resolved))
    roots = sorted(set(roots), key=lambda item: (item[0], str(item[1])))
    issues = [_issue("external_source_missing", "external", "one or more configured external roots are unavailable")] if missing else []
    return ("degraded" if missing else "ok"), roots, issues


def _loaded_plugin_manager():
    """Return an already-discovered plugin manager without activating plugins."""
    module = sys.modules.get("hermes_cli.plugins")
    if module is None:
        return None
    manager = getattr(module, "_plugin_manager", None)
    if manager is None or not getattr(manager, "_discovered", False):
        return None
    return manager


def _plugin_records() -> tuple[str, list[dict], list[dict]]:
    manager = _loaded_plugin_manager()
    if manager is None:
        return "unavailable", [], [_issue("plugin_source_unavailable", "plugins", "plugin registry is not already loaded; activation was not attempted")]
    entries = getattr(manager, "_plugin_skills", None)
    if not isinstance(entries, dict):
        return "error", [], [_issue("plugin_source_error", "plugins", "loaded plugin registry is unreadable", blocking=True)]
    rows: list[dict] = []
    issues: list[dict] = []
    for qualified, entry in sorted(entries.items()):
        try:
            if not isinstance(entry, dict) or ":" not in str(qualified):
                raise ValueError("malformed plugin skill metadata")
            namespace, bare = str(qualified).split(":", 1)
            path = entry.get("path")
            if not isinstance(path, Path):
                path = Path(str(path or ""))
            if not path.is_file():
                raise ValueError("plugin skill file is unavailable")
            record = _skill_record(path, path.parent, "plugin", plugin_namespace=namespace)
            record["relative_skill_dir"] = bare
            record["canonical_id"] = canonical_skill_id("plugin", bare, root_id=namespace)
            record["lookup_aliases"] = sorted({record["canonical_id"], _safe_source_key(str(qualified))})
            record["_private_aliases"] = sorted({record["canonical_id"], str(qualified)})
            rows.append(record)
        except (OSError, TypeError, ValueError):
            subject = f"plugin-entry:{_stable_hash(str(qualified))[:12]}"
            issues.append(
                _issue(
                    "plugin_source_error",
                    subject,
                    "plugin registry contains an unusable skill entry",
                )
            )
            continue
    return ("degraded" if issues else "ok"), rows, issues


def _read_usage(skills_root: Path) -> tuple[str, dict, list[dict]]:
    status, value = _read_json(skills_root / ".usage.json")
    if status == "absent":
        return status, {}, []
    if status == "error" or not isinstance(value, dict):
        return "error", {}, [_issue("usage_source_error", "usage", "usage sidecar is malformed or unreadable", blocking=True)]
    return "ok", value, []


def _read_cron(home: Path) -> tuple[str, list[str], list[dict]]:
    status, value = _read_json(home / "cron" / "jobs.json")
    if status == "absent":
        return status, [], []
    if status == "error":
        return "error", [], [_issue("cron_source_error", "cron", "cron job store is malformed or unreadable", blocking=True)]
    jobs = value.get("jobs") if isinstance(value, dict) else value
    if not isinstance(jobs, list) or any(not isinstance(job, dict) for job in jobs):
        return "error", [], [_issue("cron_source_error", "cron", "cron job store has an unsupported shape", blocking=True)]
    refs: list[str] = []
    for job in jobs:
        raw: list[Any] = []
        if job.get("skill"):
            raw.append(job.get("skill"))
        skills = job.get("skills")
        if isinstance(skills, str):
            raw.append(skills)
        elif isinstance(skills, list):
            raw.extend(skills)
        for item in raw:
            text = str(item or "").strip()
            if text and text not in refs:
                refs.append(text)
    return "ok", sorted(refs), []


def _migration_action(action: str, source_keys: list[str], target: str | None, reason: str, risk: str, projected: Any) -> dict:
    safe_keys = sorted(_safe_source_key(key) for key in source_keys)
    core = {
        "action": action,
        "source_keys": safe_keys,
        "target_canonical_id": target,
        "reason": reason,
        "risk": risk,
        "projected_record": projected,
    }
    return {"action_id": _stable_id("migration", core), **core}


def _token_metrics(catalog: str) -> tuple[str, str | None, int | None]:
    """Estimate catalog tokens from a verified local cache without network I/O."""
    vocabulary_url = "https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken"
    expected_hash = "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7"
    cache_dir = os.environ.get("TIKTOKEN_CACHE_DIR") or os.environ.get("DATA_GYM_CACHE_DIR")
    if cache_dir is None:
        cache_dir = str(Path(tempfile.gettempdir()) / "data-gym-cache")
    cache_name = hashlib.sha1(vocabulary_url.encode("utf-8")).hexdigest()
    cache_file = Path(cache_dir) / cache_name
    try:
        raw_vocabulary = cache_file.read_bytes()
    except OSError:
        return "unavailable", None, None
    if hashlib.sha256(raw_vocabulary).hexdigest() != expected_hash:
        return "unavailable", None, None
    try:
        import tiktoken

        ranks: dict[bytes, int] = {}
        for line in raw_vocabulary.splitlines():
            if not line:
                continue
            token, rank = line.split()
            ranks[base64.b64decode(token, validate=True)] = int(rank)
        encoding = tiktoken.Encoding(
            name="cl100k_base-offline",
            pat_str=(
                r"'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}++|\p{N}{1,3}+| "
                r"?[^\s\p{L}\p{N}]++[\r\n]*+|\s++$|\s*[\r\n]|\s+(?!\S)|\s"
            ),
            mergeable_ranks=ranks,
            special_tokens={
                "<|endoftext|>": 100257,
                "<|fim_prefix|>": 100258,
                "<|fim_middle|>": 100259,
                "<|fim_suffix|>": 100260,
                "<|endofprompt|>": 100276,
            },
        )
        return "ok", "tiktoken:cl100k_base", len(encoding.encode_ordinary(catalog))
    except Exception:
        return "unavailable", None, None


def _scan_root_records(
    root: Path,
    root_kind: str,
    *,
    root_id: str | None = None,
) -> tuple[str, list[dict], list[dict]]:
    """Safely scan one root without following symlinks outside it."""
    rows: list[dict] = []
    issues: list[dict] = []
    walk_errors: list[OSError] = []
    resolved_root = root.resolve()
    for current, dirs, _ in os.walk(root, followlinks=False, onerror=walk_errors.append):
        for dirname in sorted(dirs):
            candidate_dir = Path(current) / dirname
            if candidate_dir.is_symlink():
                issues.append(
                    _issue(
                        "skill_symlink_directory_excluded",
                        f"{root_kind}:{_stable_hash(str(candidate_dir))[:12]}",
                        "symlinked skill directory was not traversed",
                    )
                )
    try:
        candidates = list(
            iter_skill_index_files(
                root,
                "SKILL.md",
                followlinks=False,
                on_error=walk_errors.append,
            )
        )
    except OSError:
        return "error", [], [
            _issue(
                f"{root_kind}_source_error",
                root_kind,
                "skill root traversal failed",
                blocking=root_kind == "local",
            )
        ]
    for skill_md in candidates:
        try:
            relative_parts = skill_md.relative_to(root).parts
        except ValueError:
            relative_parts = ()
        if ".inactive" in relative_parts:
            continue
        try:
            skill_md.resolve().relative_to(resolved_root)
        except (OSError, RuntimeError, ValueError):
            issues.append(
                _issue(
                    "skill_symlink_outside_root",
                    f"{root_kind}:{_stable_hash(str(skill_md))[:12]}",
                    "skill entry resolves outside its declared root and was excluded",
                )
            )
            continue
        try:
            record = _skill_record(skill_md, root, root_kind, root_id=root_id)
            rows.append(record)
            if any(
                problem == "unreadable_skill_file"
                or problem.endswith(":unreadable")
                or problem.endswith(":stat_error")
                for problem in record["malformed_frontmatter"]
            ):
                issues.append(
                    _issue(
                        f"{root_kind}_source_error",
                        record["canonical_id"],
                        "skill or support content was unreadable",
                        blocking=root_kind == "local",
                    )
                )
        except (OSError, TypeError, ValueError):
            issues.append(
                _issue(
                    f"{root_kind}_source_error",
                    f"{root_kind}:{_stable_hash(str(skill_md))[:12]}",
                    "skill entry could not be inventoried",
                    blocking=root_kind == "local",
                )
            )
    if walk_errors:
        root_failure = any(
            getattr(error, "filename", None)
            and Path(str(error.filename)).resolve() == resolved_root
            for error in walk_errors
        )
        if root_kind == "local" and root_failure:
            raise PermissionError("local skills root is unreadable")
        issues.append(
            _issue(
                f"{root_kind}_source_error",
                root_kind,
                "one or more skill subtrees were unreadable",
                blocking=root_kind == "local",
            )
        )
    return ("degraded" if issues else "ok"), rows, issues


def scan_skill_inventory(hermes_home: Path | None = None, *, include_plugins: bool = True) -> dict:
    """Return a deterministic inventory without writing to the audited home."""
    home = Path(hermes_home) if hermes_home is not None else get_hermes_home()
    skills_root = home / "skills"
    if not skills_root.is_dir():
        raise FileNotFoundError("local skills root is unavailable")

    issues: list[dict] = []
    source_status: dict[str, str] = {}
    config_status, config = _read_config(home)

    bundled_status, bundled_names, bundled_issues = _read_bundled(skills_root)
    source_status["bundled"] = bundled_status
    issues.extend(bundled_issues)
    hub_status, hub_names, hub_paths, hub_issues = _read_hub(skills_root)
    source_status["hub"] = hub_status
    issues.extend(hub_issues)
    external_status, external_roots, external_issues = _external_roots(home, config_status, config)
    local_resolved = skills_root.resolve()
    nonoverlapping_roots: list[tuple[str, Path]] = []
    overlap_found = False
    for root_id, root in external_roots:
        resolved = root.resolve()
        overlaps_local = (
            resolved == local_resolved
            or resolved in local_resolved.parents
            or local_resolved in resolved.parents
        )
        overlaps_external = any(
            resolved == accepted.resolve()
            or resolved in accepted.resolve().parents
            or accepted.resolve() in resolved.parents
            for _, accepted in nonoverlapping_roots
        )
        if overlaps_local or overlaps_external:
            overlap_found = True
            continue
        nonoverlapping_roots.append((root_id, root))
    external_roots = nonoverlapping_roots
    if overlap_found:
        external_issues.append(
            _issue(
                "external_source_overlap",
                "external",
                "a configured external root overlaps the canonical local skills root and was excluded",
            )
        )
        if external_status == "ok":
            external_status = "degraded"
    source_status["external"] = external_status
    issues.extend(external_issues)

    local_status, skills, local_issues = _scan_root_records(skills_root, "local")
    source_status["local"] = local_status
    issues.extend(local_issues)
    for root_id, root in external_roots:
        scanned_status, scanned_rows, scanned_issues = _scan_root_records(
            root,
            "external",
            root_id=root_id,
        )
        skills.extend(scanned_rows)
        issues.extend(scanned_issues)
        if scanned_status != "ok" and external_status == "ok":
            external_status = "degraded"
            source_status["external"] = external_status

    if include_plugins:
        plugin_status, plugin_rows, plugin_issues = _plugin_records()
        skills.extend(plugin_rows)
        issues.extend(plugin_issues)
        source_status["plugins"] = plugin_status
    else:
        source_status["plugins"] = "skipped"

    skills.sort(key=lambda row: row["canonical_id"])
    canonical_counts = Counter(row["canonical_id"] for row in skills)
    for row in skills:
        if canonical_counts[row["canonical_id"]] > 1:
            row["protected_reasons"].append("identity_collision")
            issues.append(_issue("identity_collision", row["canonical_id"], "multiple skills produced the same canonical identity", blocking=True))

    usage_status, raw_usage, usage_issues = _read_usage(skills_root)
    source_status["usage"] = usage_status
    issues.extend(usage_issues)
    projections, usage_conflicts, usage_orphans = project_usage_aliases(skills, raw_usage)
    projection_by_id = {item["canonical_id"]: item for item in projections}
    usage_uncertain_ids = {
        canonical_id
        for conflict in usage_conflicts
        if conflict["kind"] in {"malformed_usage_record", "malformed_usage_field"}
        for canonical_id in conflict["canonical_ids"]
    }
    if usage_uncertain_ids and usage_status == "ok":
        usage_status = "degraded"
        source_status["usage"] = usage_status
    for conflict in usage_conflicts:
        if conflict["kind"] in {"malformed_usage_record", "malformed_usage_field"}:
            issues.append(
                _issue(
                    conflict["kind"],
                    conflict["alias"],
                    conflict["detail"],
                )
            )

    # Report all structural alias ambiguities, even when no current usage key
    # happens to exercise them.
    alias_conflicts = list(usage_conflicts)
    for alias, targets in _alias_index(skills).items():
        if len(targets) > 1 and not Path(alias).is_absolute():
            alias_conflicts.append(_conflict("ambiguous_alias", alias, sorted(targets), "alias has multiple canonical owners"))
    alias_conflicts = sorted({item["conflict_id"]: item for item in alias_conflicts}.values(), key=lambda item: item["conflict_id"])

    disabled_names: set[str] = set()
    skills_cfg = config.get("skills") if isinstance(config.get("skills"), dict) else {}
    raw_disabled = skills_cfg.get("disabled") if isinstance(skills_cfg, dict) else None
    if isinstance(raw_disabled, str):
        disabled_names.add(raw_disabled)
    elif isinstance(raw_disabled, list):
        disabled_names.update(str(v) for v in raw_disabled)

    ownership_source_error = usage_status == "error" or any(
        status == "error" for status in (bundled_status, hub_status, external_status)
    )
    local_rows = [row for row in skills if row["root_kind"] == "local"]

    ownership_uncertain_ids: set[str] = set()

    def unique_named_targets(names: set[str], source: str) -> set[str]:
        targets: set[str] = set()
        for name in sorted(name for name in names if "/" not in name and "\\" not in name):
            matches = [
                row["canonical_id"]
                for row in local_rows
                if row.get("_raw_display_name") == name
                or Path(row["relative_skill_dir"]).name == name
            ]
            if len(matches) == 1:
                targets.add(matches[0])
            elif len(matches) > 1:
                ownership_uncertain_ids.update(matches)
                issues.append(
                    _issue(
                        "ownership_name_ambiguous",
                        f"{source}:{_stable_hash(name)[:12]}",
                        f"{source} ownership name matches multiple canonical skills",
                    )
                )
        return targets

    hub_named_targets = unique_named_targets(hub_names, "hub")
    bundled_named_targets = unique_named_targets(bundled_names, "bundled")
    for row in skills:
        projection = projection_by_id[row["canonical_id"]]
        usage = projection["record"]
        row["usage"] = usage
        row["usage_source_keys"] = sorted(_safe_source_key(key) for key in projection["source_keys"])
        row["pinned"] = bool(usage.get("pinned"))
        row["disabled"] = any(alias in disabled_names for alias in row["lookup_aliases"])

        evidence: list[str] = []
        owner: str | None = None
        ownership_candidates: set[str] = set()
        if row["root_kind"] == "plugin":
            ownership_candidates.add("plugin")
            evidence.append("plugin_registry")
        elif row["root_kind"] == "external":
            ownership_candidates.add("external")
            evidence.append("configured_external_root")
        else:
            if row["relative_skill_dir"] in hub_paths or row["canonical_id"] in hub_named_targets:
                ownership_candidates.add("hub")
                evidence.append("hub_lock")
            if row["canonical_id"] in bundled_named_targets:
                ownership_candidates.add("bundled")
                evidence.append("bundled_manifest")
        for candidate in ("plugin", "external", "hub", "bundled"):
            if candidate in ownership_candidates:
                owner = candidate
                break
        agent_marked = bool(usage.get("agent_created"))
        if agent_marked:
            evidence.append("usage_agent_marker")
        if len(ownership_candidates) > 1:
            row["protected_reasons"].append("ownership_conflict")
            issues.append(
                _issue(
                    "ownership_conflict",
                    row["canonical_id"],
                    "multiple stronger ownership sources disagree: "
                    + ", ".join(sorted(ownership_candidates)),
                )
            )
        if owner and agent_marked:
            row["protected_reasons"].append("ownership_conflict")
            issues.append(_issue("ownership_conflict", row["canonical_id"], f"{owner} ownership overrides an agent-created usage marker"))
        if owner:
            provenance = owner
        elif (
            ownership_source_error
            or row["canonical_id"] in usage_uncertain_ids
            or row["canonical_id"] in ownership_uncertain_ids
        ) and row["root_kind"] == "local":
            provenance = "unknown"
            evidence.append("ownership_source_uncertain")
        elif agent_marked:
            provenance = "agent"
        else:
            provenance = "manual"
        row["provenance"] = provenance
        row["ownership"] = provenance
        row["provenance_evidence"] = sorted(evidence)
        row["curator_managed"] = provenance == "agent" and not row["malformed_frontmatter"]

        if provenance in {"manual", "bundled", "hub", "external", "plugin", "unknown"}:
            row["protected_reasons"].append(f"provenance:{provenance}")
        if provenance == "unknown":
            row["protected_reasons"].append("ownership_unknown")
        if row["canonical_id"] in ownership_uncertain_ids:
            row["protected_reasons"].append("ownership_conflict")
        if row["pinned"]:
            row["protected_reasons"].append("pinned")
        if row["disabled"]:
            row["protected_reasons"].append("disabled")
        if not row["platform_compatible"]:
            row["protected_reasons"].append("platform_incompatible")
        if not row["environment_visible"]:
            row["protected_reasons"].append("environment_hidden")
        if row["malformed_frontmatter"] or row["broken_relative_links"]:
            row["protected_reasons"].append("malformed")
            row["curator_managed"] = False
        if row["malformed_frontmatter"]:
            issues.append(
                _issue(
                    "skill_malformed",
                    row["canonical_id"],
                    "skill frontmatter is malformed or missing required fields",
                )
            )
        if row["broken_relative_links"]:
            issues.append(
                _issue(
                    "broken_relative_link",
                    row["canonical_id"],
                    f"skill has {len(row['broken_relative_links'])} broken relative link(s)",
                )
            )
        if usage_status == "error" or row["canonical_id"] in usage_uncertain_ids:
            row["protected_reasons"].append("usage_unknown")
        row["protected_reasons"] = sorted(set(row["protected_reasons"]))

    cron_status, cron_refs, cron_issues = _read_cron(home)
    source_status["cron"] = cron_status
    issues.extend(cron_issues)
    alias_index = _alias_index(skills)
    by_canonical = {row["canonical_id"]: row for row in skills}
    if cron_status == "error":
        for row in skills:
            if row["root_kind"] == "local":
                row["protected_reasons"] = sorted(set(row["protected_reasons"] + ["cron_reference_unknown"]))
    else:
        for ref in cron_refs:
            targets = sorted(alias_index.get(ref) or [])
            if len(targets) == 1:
                by_canonical[targets[0]]["cron_referenced"] = True
                by_canonical[targets[0]]["protected_reasons"] = sorted(set(by_canonical[targets[0]]["protected_reasons"] + ["cron_referenced"]))
            elif len(targets) > 1:
                issues.append(_issue("cron_reference_ambiguous", _safe_source_key(ref), "cron skill reference has multiple canonical owners", blocking=True))
                for target in targets:
                    by_canonical[target]["protected_reasons"] = sorted(set(by_canonical[target]["protected_reasons"] + ["cron_reference_unknown"]))
            else:
                issues.append(_issue("cron_reference_orphan", _safe_source_key(ref), "cron skill reference has no active canonical owner"))

    for conflict in alias_conflicts:
        if conflict["kind"] == "usage_state_conflict":
            issues.append(_issue("usage_state_conflict", conflict["alias"], conflict["detail"]))
        elif conflict["kind"] == "pinned_conflict":
            issues.append(_issue("pinned_conflict", conflict["alias"], conflict["detail"]))

    for row in skills:
        row["curator_managed"] = bool(
            row["provenance"] == "agent" and not row["protected_reasons"]
        )

    actions: list[dict] = []
    for projection in projections:
        keys = projection["source_keys"]
        canonical = projection["canonical_id"]
        projected_record = dict(projection["record"])
        if projection["unknown_fields"]:
            projected_record["migration_evidence_unknown_fields"] = {
                _safe_source_key(key): _sanitize_evidence(value)
                for key, value in sorted(projection["unknown_fields"].items())
            }
        invalid_keys = projection.get("invalid_source_keys") or []
        if invalid_keys:
            actions.append(
                _migration_action(
                    "preserve_orphan_for_review",
                    invalid_keys,
                    canonical,
                    "usage record contains malformed data and cannot be migrated safely",
                    "high",
                    {"malformed": True},
                )
            )
        elif not keys:
            actions.append(_migration_action("backfill_observability_record", [], canonical, "installed skill has no usage record", "low", projected_record))
        else:
            if canonical not in keys:
                actions.append(_migration_action("create_canonical_record", keys, canonical, "legacy aliases have no canonical usage key", "low", projected_record))
            if len(keys) > 1:
                actions.append(_migration_action("merge_alias_records", keys, canonical, "multiple aliases project to one canonical record using max counters", "medium", projected_record))
    for conflict in alias_conflicts:
        if conflict["kind"] == "ambiguous_alias":
            actions.append(_migration_action("quarantine_ambiguous_alias", [conflict["alias"]], None, "alias has multiple canonical owners and cannot be guessed", "high", conflict))
    for orphan in usage_orphans:
        actions.append(_migration_action("preserve_orphan_for_review", [orphan["source_key"]], None, "usage key has no unambiguous active owner", "medium", _sanitize_evidence(orphan["record"])))
    actions = sorted({action["action_id"]: action for action in actions}.values(), key=lambda action: action["action_id"])

    duplicate_map: dict[str, list[str]] = defaultdict(list)
    for row in skills:
        duplicate_map[row["primary_sha256"]].append(row["canonical_id"])
    duplicate_groups = [
        {"primary_sha256": digest, "canonical_ids": sorted(ids), "count": len(ids)}
        for digest, ids in sorted(duplicate_map.items()) if len(ids) > 1
    ]

    archive_count = 0
    inactive_count = 0
    support_package_count = 0
    counted_roots = {skills_root.resolve(), *(root.resolve() for _, root in external_roots)}
    for counted_root in sorted(counted_roots, key=lambda path: str(path)):
        archive_root = counted_root / ".archive"
        if archive_root.is_dir():
            archive_count += sum(1 for _ in archive_root.rglob("SKILL.md"))
        inactive_root = counted_root / ".inactive"
        if inactive_root.is_dir():
            inactive_count += sum(1 for _ in inactive_root.rglob("SKILL.md"))
        for path in counted_root.rglob("SKILL.md"):
            try:
                relative_parts = path.relative_to(counted_root).parts
            except ValueError:
                continue
            if ".archive" in relative_parts:
                continue
            if any(part in SKILL_SUPPORT_DIRS for part in relative_parts[:-1]):
                support_package_count += 1

    counts_by_provenance = Counter(row["provenance"] for row in skills)
    counts_by_category = Counter(row["category"] for row in skills)
    counts_by_source = Counter(row["root_kind"] for row in skills)
    catalog = "\n".join(f"{row['canonical_id']}\t{row['prompt_description']}" for row in skills)
    tokenizer_status, tokenizer_name, catalog_tokens = _token_metrics(catalog)
    source_status["tokenizer"] = tokenizer_status
    if tokenizer_status != "ok":
        issues.append(_issue("tokenizer_unavailable", "tokenizer", "offline deterministic tokenizer is unavailable"))

    summary = {
        "active_skill_count": len(skills),
        "counts_by_source": dict(sorted(counts_by_source.items())),
        "counts_by_provenance": dict(sorted(counts_by_provenance.items())),
        "counts_by_category": dict(sorted(counts_by_category.items())),
        "excluded": {
            "archive_skill_files": archive_count,
            "inactive_skill_files": inactive_count,
            "support_package_skill_files": support_package_count,
        },
        "total_source_description_characters": sum(row["source_description_characters"] for row in skills),
        "total_prompt_description_characters": sum(row["prompt_description_characters"] for row in skills),
        "catalog_token_estimate": catalog_tokens,
        "tokenizer_name": tokenizer_name,
        "primary_bytes": sum(row["primary_bytes"] for row in skills),
        "support_bytes": sum(row["support_bytes"] for row in skills),
        "exact_duplicate_group_count": len(duplicate_groups),
        "alias_conflict_count": len(alias_conflicts),
        "usage_orphan_count": len(usage_orphans),
        "migration_action_count": len(actions),
    }

    for row in skills:
        row.pop("_trusted_absolute_aliases", None)
        row.pop("_private_aliases", None)
        row.pop("_raw_display_name", None)
    for orphan in usage_orphans:
        orphan.pop("raw_source_key", None)
        orphan["record"] = _sanitize_evidence(orphan["record"])
    issues = sorted({item["issue_id"]: item for item in issues}.values(), key=lambda item: item["issue_id"])
    payload = {
        "schema_version": _SCHEMA_VERSION,
        "mode": "read_only_inventory",
        "scan_fingerprint": "",
        "source_status": dict(sorted(source_status.items())),
        "summary": summary,
        "skills": skills,
        "exact_duplicate_groups": duplicate_groups,
        "alias_conflicts": alias_conflicts,
        "usage_orphans": usage_orphans,
        "migration_plan": {"mode": "proposal_only", "actions": actions},
        "issues": issues,
    }
    fingerprint_source = dict(payload)
    fingerprint_source["scan_fingerprint"] = ""
    payload["scan_fingerprint"] = f"sha256:{_stable_hash(fingerprint_source)}"
    return payload


def render_inventory_text(payload: dict) -> str:
    """Render an operator-readable inventory summary."""
    summary = payload.get("summary") or {}
    source_status = payload.get("source_status") or {}
    degraded = [f"{name}={status}" for name, status in sorted(source_status.items()) if status not in {"ok", "absent", "skipped"}]
    all_issues = payload.get("issues") or []
    blocking = sum(1 for issue in all_issues if issue.get("blocking"))
    needs_attention = bool(
        all_issues
        or payload.get("alias_conflicts")
        or payload.get("usage_orphans")
        or degraded
    )
    verdict = "ATTENTION" if needs_attention else "PASS"
    provenance = summary.get("counts_by_provenance") or {}
    provenance_text = ", ".join(f"{name}={count}" for name, count in sorted(provenance.items())) or "none"
    return "\n".join([
        "Hermes skill inventory (read-only)",
        f"verdict: {verdict}",
        f"skills: {summary.get('active_skill_count', 0)}",
        f"provenance: {provenance_text}",
        f"duplicates: {summary.get('exact_duplicate_group_count', 0)}",
        f"alias conflicts: {summary.get('alias_conflict_count', 0)}",
        f"usage orphans: {summary.get('usage_orphan_count', 0)}",
        f"blocking issues: {blocking}",
        f"degraded sources: {', '.join(degraded) if degraded else 'none'}",
        f"migration: proposal-only ({summary.get('migration_action_count', 0)} actions; nothing applied)",
        f"scan fingerprint: {payload.get('scan_fingerprint', '')}",
    ])

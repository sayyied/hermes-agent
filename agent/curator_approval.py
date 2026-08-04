"""Fail-closed Curator inventory, audit, approval-plan, and apply engine.

The canonical Phase 1 inventory is the only candidate authority. Audit and plan
APIs are pure. The sole write boundary is :func:`apply_approved_plan`, which
accepts one explicit action id, revalidates the complete plan, takes a verified
backup, and may update one existing usage record's lifecycle state.
"""

from __future__ import annotations

import copy
import ctypes
import fnmatch
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from hermes_constants import get_hermes_home
from tools import skill_usage
from tools.skill_inventory import scan_skill_inventory

SCHEMA_VERSION = 1
DEFAULT_INTERVAL_HOURS = 24 * 7
DEFAULT_MIN_IDLE_HOURS = 2
DEFAULT_STALE_AFTER_DAYS = 30
DEFAULT_ARCHIVE_AFTER_DAYS = 9999
CURATOR_REVIEW_MAX_ITERATIONS = 30

PROTECTED_SKILL_NAMES = {"plan"}
PROTECTED_SKILL_PREFIXES = (
    "als-", "gepa-", "honcho-", "memory-", "cron-", "hermes-",
    "profile-", "integration-", "thermal-", "trading-bot-",
    "polymarket-", "hyperliquid-", "dqn-",
)
PROTECTED_SKILL_PATH_PARTS = {"rl-trading"}

_PLAN_FIELDS = {
    "schema_version", "mode", "plan_id", "plan_digest", "generated_at",
    "scope_fingerprint", "home_scope_fingerprint", "inventory_fingerprint",
    "source_fingerprint", "policy_fingerprint", "config_fingerprint",
    "lifecycle_fingerprint", "usage_fingerprint",
    "dry_run", "writes_allowed", "apply_limits", "thresholds", "counts",
    "candidates", "mutable_candidates", "proposed_actions",
    "skipped_blocked_actions", "issues",
}
_ACTION_FIELDS = {
    "action_id", "canonical_id", "name", "skill", "action", "projected_action",
    "source_sha256", "current_state", "projected_state",
    "usage_source_key", "usage_record_fingerprint", "reason", "risk",
    "executable", "disposition", "approved", "rollback", "blocked_reasons",
}
_NEGATIVE_ENV_VALUES = {"0", "false", "no", "off"}


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _scope_fingerprint() -> str:
    return "sha256:" + hashlib.sha256(
        str(get_hermes_home().expanduser().resolve(strict=False)).encode("utf-8")
    ).hexdigest()


def _reject_symlink_components(path: Path, label: str) -> Path:
    """Reject an existing path whose leaf or any parent component is a symlink."""
    absolute = path.expanduser().absolute()
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"{label} contains a symlink component")
    return absolute


def _normalize_now(now: Optional[datetime]) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _parse_iso(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _coerce_bool(raw: Dict[str, Any], key: str, default: bool) -> bool:
    if key not in raw:
        return default
    value = raw.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in _NEGATIVE_ENV_VALUES:
            return False
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value in {0, 1}:
        return bool(value)
    return default


def _coerce_number(raw: Dict[str, Any], key: str, default: Any, cast, *, minimum: Any = 0) -> Any:
    value = raw.get(key, default)
    if isinstance(value, bool):
        return default
    try:
        parsed = cast(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return parsed if parsed >= minimum else default


def _coerce_list(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return sorted({item.strip() for item in value if isinstance(item, str) and item.strip()})


def read_raw_config_snapshot() -> Dict[str, Any]:
    """Read config.yaml directly without invoking config bootstrap or repair."""
    path = get_hermes_home() / "config.yaml"
    result: Dict[str, Any] = {
        "exists": path.is_file(),
        "status": "missing",
        "curator_block_present": False,
        "enabled_key_present": False,
        "raw_curator": {},
        "issues": [],
    }
    if not path.exists():
        return result
    if path.is_symlink() or not path.is_file():
        result["status"] = "error"
        result["issues"].append("config-not-confined-regular-file")
        return result
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        result["status"] = "error"
        result["issues"].append("config-parse-error")
        return result
    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):
        result["status"] = "error"
        result["issues"].append("config-root-not-mapping")
        return result
    curator = loaded.get("curator")
    if curator is None:
        result["status"] = "ok"
        return result
    if not isinstance(curator, dict):
        result["status"] = "error"
        result["issues"].append("curator-config-not-mapping")
        return result
    result.update({
        "status": "ok",
        "curator_block_present": True,
        "enabled_key_present": "enabled" in curator,
        "raw_curator": curator,
    })
    return result


def effective_config(snapshot: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    snapshot = snapshot or read_raw_config_snapshot()
    raw = snapshot.get("raw_curator") if snapshot.get("status") == "ok" else {}
    raw = raw if isinstance(raw, dict) else {}
    kill_switch = str(os.environ.get("HERMES_CURATOR_ENABLED", "")).strip().lower() in _NEGATIVE_ENV_VALUES
    enabled = _coerce_bool(raw, "enabled", False) and not kill_switch
    max_actions = min(1, _coerce_number(raw, "max_actions_per_run", 1, int))
    max_archives = 0
    first_archive_block = True
    return {
        "enabled": enabled,
        "require_approval": _coerce_bool(raw, "require_approval", True),
        "allow_terminal": _coerce_bool(raw, "allow_terminal", False),
        "max_actions_per_run": max_actions,
        "max_archives_per_run": max_archives,
        "first_run_archive_block": first_archive_block,
        "max_iterations": min(
            CURATOR_REVIEW_MAX_ITERATIONS,
            max(1, _coerce_number(raw, "max_iterations", CURATOR_REVIEW_MAX_ITERATIONS, int, minimum=1)),
        ),
        "interval_hours": _coerce_number(raw, "interval_hours", DEFAULT_INTERVAL_HOURS, int),
        "min_idle_hours": _coerce_number(raw, "min_idle_hours", DEFAULT_MIN_IDLE_HOURS, float),
        "stale_after_days": _coerce_number(raw, "stale_after_days", DEFAULT_STALE_AFTER_DAYS, int),
        "archive_after_days": _coerce_number(raw, "archive_after_days", DEFAULT_ARCHIVE_AFTER_DAYS, int),
        "prune_builtins": False,
        "consolidate": False,
        "allowlist": _coerce_list(raw.get("allowlist")),
        "denylist": _coerce_list(raw.get("denylist")),
        "protected_paths": _coerce_list(raw.get("protected_paths")),
        "env_kill_switch_active": kill_switch,
        "unsafe_auto_apply_ignored": "unsafe_auto_apply" in raw,
        "source_status": snapshot.get("status", "error"),
    }


def _apply_limits(config: Dict[str, Any]) -> Dict[str, Any]:
    return {
        key: config[key]
        for key in (
            "require_approval", "allow_terminal", "max_actions_per_run",
            "max_archives_per_run", "first_run_archive_block",
        )
    }


def _public_pattern(value: str) -> str:
    return _digest(value) if Path(value).is_absolute() else value


def _policy(config: Dict[str, Any]) -> Dict[str, List[str]]:
    return {
        key: [_public_pattern(value) for value in config[key]]
        for key in ("allowlist", "denylist", "protected_paths")
    }


def _source_issues(inventory: Dict[str, Any]) -> List[str]:
    issues: List[str] = []
    status = inventory.get("source_status") or {}
    for source, value in sorted(status.items()):
        if source == "tokenizer":
            continue
        if value not in {"ok", "absent", "not_configured"}:
            issues.append(f"source-degraded:{source}:{value}")
    return issues


def _usage_raw() -> Tuple[Dict[str, Dict[str, Any]], str]:
    path = get_hermes_home() / "skills" / ".usage.json"
    if not path.exists():
        return {}, "missing"
    if path.is_symlink() or not path.is_file():
        return {}, "error"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}, "error"
    if not isinstance(data, dict):
        return {}, "error"
    records: Dict[str, Dict[str, Any]] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, dict):
            return {}, "error"
        records[key] = value
    return records, "ok"


def _hard_protection_reasons(skill: Dict[str, Any], config: Dict[str, Any]) -> List[str]:
    name = str(skill.get("display_name") or "")
    reasons: List[str] = []
    if name in PROTECTED_SKILL_NAMES:
        reasons.append("protected-name")
    reasons.extend(
        f"protected-prefix:{prefix}"
        for prefix in PROTECTED_SKILL_PREFIXES
        if name.startswith(prefix)
    )
    rel = str(skill.get("relative_skill_dir") or "")
    rel_parts = set(Path(rel).parts)
    reasons.extend(
        f"protected-path-part:{part}"
        for part in sorted(PROTECTED_SKILL_PATH_PARTS & rel_parts)
    )
    candidate_path = (get_hermes_home() / "skills" / rel).resolve(strict=False)
    for configured in config["protected_paths"]:
        configured_path = Path(configured)
        if configured_path.is_absolute():
            try:
                if candidate_path == configured_path.expanduser().resolve(strict=False):
                    reasons.append("protected-path-config")
                    break
            except OSError:
                reasons.append("protected-path-config-invalid")
                break
            continue
        configured_parts = configured_path.parts
        if configured_parts and tuple(Path(rel).parts[: len(configured_parts)]) == configured_parts:
            reasons.append("protected-path-config")
            break
    return reasons


def _matches(value: str, patterns: List[str]) -> bool:
    return any(fnmatch.fnmatchcase(value, pattern) for pattern in patterns)


def _matches_skill_policy(
    skill: Dict[str, Any],
    patterns: List[str],
    alias_counts: Dict[str, int],
    *,
    deny: bool = False,
) -> bool:
    canonical = str(skill.get("canonical_id") or "")
    if _matches(canonical, patterns):
        return True
    aliases = [str(value) for value in (skill.get("lookup_aliases") or []) if isinstance(value, str)]
    for alias in aliases:
        if _matches(alias, patterns) and (deny or alias_counts.get(alias, 0) == 1):
            return True
    return False


def _lifecycle(skill: Dict[str, Any], now: datetime, config: Dict[str, Any]) -> Dict[str, Any]:
    raw_usage = skill.get("usage")
    usage: Dict[str, Any] = raw_usage if isinstance(raw_usage, dict) else {}
    explicit = [
        _parse_iso(usage.get("last_used_at")),
        _parse_iso(usage.get("last_viewed_at")),
        _parse_iso(usage.get("last_patched_at")),
    ]
    anchors = [value for value in explicit if value is not None]
    created = _parse_iso(usage.get("created_at"))
    anchor = max(anchors) if anchors else created
    current = str(usage.get("state") or skill_usage.STATE_ACTIVE)
    if anchor is None:
        return {"current_state": current, "projected_state": current, "projected_action": "none", "reason": "activity-anchor-missing"}
    stale_cutoff = now - timedelta(days=config["stale_after_days"])
    archive_cutoff = now - timedelta(days=config["archive_after_days"])
    if anchor <= archive_cutoff and current != skill_usage.STATE_ARCHIVED:
        return {"current_state": current, "projected_state": skill_usage.STATE_ARCHIVED, "projected_action": "archive", "reason": "archive-threshold-reached"}
    if anchor <= stale_cutoff and current == skill_usage.STATE_ACTIVE:
        return {"current_state": current, "projected_state": skill_usage.STATE_STALE, "projected_action": "mark_stale", "reason": "stale-threshold-reached"}
    if anchor > stale_cutoff and current == skill_usage.STATE_STALE:
        return {"current_state": current, "projected_state": skill_usage.STATE_ACTIVE, "projected_action": "reactivate", "reason": "recent-activity-after-stale"}
    return {"current_state": current, "projected_state": current, "projected_action": "none", "reason": "no-transition-due"}


def _action_without_id(
    candidate: Dict[str, Any],
    lifecycle: Dict[str, Any],
    blocked: List[str],
) -> Dict[str, Any]:
    action = lifecycle["projected_action"]
    executable = not blocked and action in {"mark_stale", "reactivate"}
    if action == "archive":
        executable = False
        disposition = "blocked_capability"
    elif blocked:
        disposition = "blocked_evidence" if any(
            reason.startswith(("source-", "usage-", "inventory-", "config-"))
            for reason in blocked
        ) else "blocked_policy"
    else:
        disposition = "ready"
    risk = "high" if action == "archive" else "low"
    rollback = (
        "Restore the verified pre-apply backup or apply the inverse lifecycle action."
    )
    return {
        "canonical_id": candidate["canonical_id"],
        "name": candidate["name"],
        "skill": candidate["skill"],
        "action": action,
        "projected_action": action,
        "source_sha256": candidate["source_sha256"],
        "current_state": lifecycle["current_state"],
        "projected_state": lifecycle["projected_state"],
        "usage_source_key": candidate.get("usage_source_key"),
        "usage_record_fingerprint": candidate.get("usage_record_fingerprint"),
        "reason": lifecycle["reason"],
        "risk": risk,
        "executable": executable,
        "disposition": disposition,
        "approved": False,
        "rollback": rollback,
        "blocked_reasons": sorted(set(blocked)),
    }


def _bind_action_id(action: Dict[str, Any]) -> Dict[str, Any]:
    bound = copy.deepcopy(action)
    bound["action_id"] = "action:" + hashlib.sha256(_canonical_bytes(bound)).hexdigest()
    return bound


def _semantic_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    semantic = copy.deepcopy(plan)
    for key in ("generated_at", "plan_id", "plan_digest"):
        semantic.pop(key, None)
    return semantic


def _bind_plan_digest(plan: Dict[str, Any]) -> Dict[str, Any]:
    bound = copy.deepcopy(plan)
    digest = _digest(_semantic_plan(bound))
    bound["plan_digest"] = digest
    bound["plan_id"] = "plan:" + digest.split(":", 1)[1]
    return bound


def _build_projection(now: Optional[datetime] = None) -> Dict[str, Any]:
    now_value = _normalize_now(now)
    snapshot = read_raw_config_snapshot()
    config = effective_config(snapshot)
    inventory = scan_skill_inventory()
    raw_usage, usage_status = _usage_raw()
    source_issues = _source_issues(inventory)
    if usage_status != "ok":
        source_issues.append(f"usage-source-{usage_status}")
    if snapshot.get("status") == "error":
        source_issues.append("config-source-error")

    skills = [row for row in (inventory.get("skills") or []) if isinstance(row, dict)]
    alias_counts: Dict[str, int] = {}
    for skill in skills:
        for alias in skill.get("lookup_aliases") or []:
            if isinstance(alias, str):
                alias_counts[alias] = alias_counts.get(alias, 0) + 1

    candidates: List[Dict[str, Any]] = []
    mutable: List[Dict[str, Any]] = []
    proposed: List[Dict[str, Any]] = []
    blocked_actions: List[Dict[str, Any]] = []

    for skill in sorted(skills, key=lambda row: str(row.get("canonical_id") or "")):
        if skill.get("root_kind") != "local":
            continue
        canonical_id = str(skill.get("canonical_id") or "")
        display = str(skill.get("display_name") or "")
        source_keys = sorted({key for key in (skill.get("usage_source_keys") or []) if isinstance(key, str)})
        usage_key = source_keys[0] if len(source_keys) == 1 and source_keys[0] in raw_usage else None
        usage_fp = _digest(raw_usage[usage_key]) if usage_key is not None else None
        blocked: List[str] = []
        blocked.extend(str(reason) for reason in (skill.get("protected_reasons") or []))
        blocked.extend(_hard_protection_reasons(skill, config))
        # Canonical inventory attaches protection to records whose identity or
        # ownership is affected by a degraded source. Do not globally poison a
        # healthy local record merely because an unrelated optional plugin or
        # external root is unavailable.
        if usage_status != "ok":
            blocked.append(f"usage-source-{usage_status}")
        if not skill.get("curator_managed"):
            blocked.append("inventory-not-curator-managed")
        if skill.get("pinned"):
            blocked.append("pinned")
        if skill.get("cron_referenced"):
            blocked.append("cron-referenced")
        if len(source_keys) == 0 or usage_key is None:
            blocked.append("usage-source-key-missing")
        elif len(source_keys) > 1:
            blocked.append("usage-alias-migration-required")
        if _matches_skill_policy(skill, config["denylist"], alias_counts, deny=True):
            blocked.append("denylisted")
        if not config["allowlist"]:
            blocked.append("no-allowlist-configured")
        elif not _matches_skill_policy(skill, config["allowlist"], alias_counts):
            blocked.append("not-allowlisted")
        if config["source_status"] == "error":
            blocked.append("config-source-error")

        lifecycle_skill = skill
        if usage_key is not None:
            lifecycle_skill = copy.deepcopy(skill)
            lifecycle_usage = lifecycle_skill.get("usage")
            if not isinstance(lifecycle_usage, dict):
                lifecycle_usage = {}
                lifecycle_skill["usage"] = lifecycle_usage
            raw_state = raw_usage[usage_key].get("state")
            if raw_state in {
                skill_usage.STATE_ACTIVE,
                skill_usage.STATE_STALE,
                skill_usage.STATE_ARCHIVED,
            }:
                lifecycle_usage["state"] = raw_state
        lifecycle = _lifecycle(lifecycle_skill, now_value, config)
        candidate = {
            "canonical_id": canonical_id,
            "name": display,
            "skill": display,
            "provenance": skill.get("provenance"),
            "ownership": skill.get("ownership"),
            "source_sha256": str(skill.get("primary_sha256") or ""),
            "current_state": lifecycle["current_state"],
            "projected_state": lifecycle["projected_state"],
            "projected_action": lifecycle["projected_action"],
            "usage_source_keys": source_keys,
            "usage_source_key": usage_key,
            "usage_record_fingerprint": usage_fp,
            "protected_reasons": sorted(set(str(reason) for reason in blocked)),
            "blocked_reasons": sorted(set(str(reason) for reason in blocked)),
        }
        candidates.append(candidate)
        if not blocked:
            mutable.append(candidate)
        if lifecycle["projected_action"] != "none":
            action_blocked = list(blocked)
            if lifecycle["projected_action"] == "archive":
                action_blocked.append("archive-execution-disabled-in-phase-2")
            action = _bind_action_id(_action_without_id(candidate, lifecycle, action_blocked))
            if action["executable"]:
                proposed.append(action)
            else:
                blocked_actions.append(action)

    issues = sorted(set(
        [
            f"{issue.get('kind', 'inventory-issue')}:{issue.get('subject', 'unknown')}"
            if isinstance(issue, dict)
            else str(issue)
            for issue in (inventory.get("issues") or [])
        ]
        + source_issues
        + [str(issue) for issue in snapshot.get("issues", [])]
    ))
    return {
        "now": now_value,
        "snapshot": snapshot,
        "config": config,
        "inventory": inventory,
        "usage_fingerprint": _digest(raw_usage),
        "candidates": candidates,
        "mutable_candidates": mutable,
        "proposed_actions": sorted(proposed, key=lambda item: item["action_id"]),
        "skipped_blocked_actions": sorted(blocked_actions, key=lambda item: item["action_id"]),
        "issues": issues,
    }


def generate_dry_run_plan(now: Optional[datetime] = None) -> Dict[str, Any]:
    projection = _build_projection(now)
    config = projection["config"]
    inventory = projection["inventory"]
    scope_fingerprint = _scope_fingerprint()
    inventory_fingerprint = str(inventory.get("scan_fingerprint") or "")
    lifecycle_fingerprint = _digest([
        {
            "canonical_id": candidate["canonical_id"],
            "current_state": candidate["current_state"],
            "projected_state": candidate["projected_state"],
            "projected_action": candidate["projected_action"],
        }
        for candidate in projection["candidates"]
    ])
    plan = {
        "schema_version": SCHEMA_VERSION,
        "mode": "curator-approval-plan",
        "generated_at": projection["now"].isoformat(),
        "scope_fingerprint": scope_fingerprint,
        "home_scope_fingerprint": scope_fingerprint,
        "inventory_fingerprint": inventory_fingerprint,
        "source_fingerprint": inventory_fingerprint,
        "policy_fingerprint": _digest(_policy(config)),
        "config_fingerprint": _digest(projection["snapshot"].get("raw_curator") or {}),
        "lifecycle_fingerprint": lifecycle_fingerprint,
        "usage_fingerprint": projection["usage_fingerprint"],
        "dry_run": True,
        "writes_allowed": False,
        "apply_limits": _apply_limits(config),
        "thresholds": {
            "stale_after_days": config["stale_after_days"],
            "archive_after_days": config["archive_after_days"],
        },
        "counts": {
            "candidates": len(projection["candidates"]),
            "mutable_candidates": len(projection["mutable_candidates"]),
            "proposed_actions": len(projection["proposed_actions"]),
            "skipped_blocked_actions": len(projection["skipped_blocked_actions"]),
        },
        "candidates": projection["candidates"],
        "mutable_candidates": projection["mutable_candidates"],
        "proposed_actions": projection["proposed_actions"],
        "skipped_blocked_actions": projection["skipped_blocked_actions"],
        "issues": projection["issues"],
    }
    return _bind_plan_digest(plan)


def generate_read_only_audit(now: Optional[datetime] = None) -> Dict[str, Any]:
    projection = _build_projection(now)
    config = projection["config"]
    inventory = projection["inventory"]
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "read-only-audit",
        "generated_at": projection["now"].isoformat(),
        "scope_fingerprint": _scope_fingerprint(),
        "inventory_fingerprint": str(inventory.get("scan_fingerprint") or ""),
        "source_status": inventory.get("source_status") or {},
        "config": {
            "source_status": config["source_status"],
            "curator_block_present": projection["snapshot"].get("curator_block_present", False),
            "enabled_key_present": projection["snapshot"].get("enabled_key_present", False),
            "explicit_enabled_missing": not projection["snapshot"].get("enabled_key_present", False),
            "effective_enabled": config["enabled"],
            "source_default_enabled_if_missing": False,
            "default_enabled_risk": False,
            "env_kill_switch_active": config["env_kill_switch_active"],
            "unsafe_auto_apply_ignored": config["unsafe_auto_apply_ignored"],
            "review_max_iterations": config["max_iterations"],
            "review_max_iterations_cap": CURATOR_REVIEW_MAX_ITERATIONS,
            "apply_limits": _apply_limits(config),
        },
        "policy": _policy(config),
        "apply_limits": _apply_limits(config),
        "thresholds": {
            "interval_hours": config["interval_hours"],
            "min_idle_hours": config["min_idle_hours"],
            "stale_after_days": config["stale_after_days"],
            "archive_after_days": config["archive_after_days"],
        },
        "counts": {
            "candidates": len(projection["candidates"]),
            "mutable_candidates": len(projection["mutable_candidates"]),
            "proposed_actions": len(projection["proposed_actions"]),
            "blocked_actions": len(projection["skipped_blocked_actions"]),
        },
        "candidates": projection["candidates"],
        "agent_created_candidates": projection["candidates"],
        "protected_unpinned_candidates": [
            item for item in projection["candidates"]
            if item.get("protected_reasons") and "pinned" not in item.get("protected_reasons", [])
        ],
        "mutable_candidates": projection["mutable_candidates"],
        "issues": projection["issues"],
        "current_mutating_tool_surface": {
            "llm_review_prompt_mentions_skill_manage": False,
            "llm_review_prompt_mentions_terminal": False,
            "run_curator_review_max_iterations": CURATOR_REVIEW_MAX_ITERATIONS,
        },
        "scheduler_posture": {
            "plan_only": True,
            "unknown_idle_fails_closed": config["min_idle_hours"] > 0,
        },
        "llm_posture": {
            "required_for_acceptance": False,
            "mutation_tools_available": False,
            "terminal_available": False,
        },
        "mutation_guards": {
            "called_apply_automatic_transitions": False,
            "called_run_curator_review": False,
            "called_archive_skill": False,
            "called_skill_manage": False,
            "called_terminal": False,
            "writes_allowed": False,
        },
    }


def render_read_only_audit_markdown(payload: Dict[str, Any]) -> str:
    counts = payload.get("counts") or {}
    config = payload.get("config") or {}
    lines = [
        "# Curator read-only audit",
        "",
        f"- generated_at: `{payload.get('generated_at')}`",
        f"- effective_enabled: `{config.get('effective_enabled')}`",
        f"- inventory_fingerprint: `{payload.get('inventory_fingerprint')}`",
        f"- candidates: {counts.get('candidates', 0)}",
        f"- mutable_candidates: {counts.get('mutable_candidates', 0)}",
        f"- proposed_actions: {counts.get('proposed_actions', 0)}",
        f"- blocked_actions: {counts.get('blocked_actions', 0)}",
        "",
        "## Safety posture",
        "",
        "Audit and in-memory plan generation are read-only. Scheduled reviews are plan-only. Mutation requires one explicit action id through apply.",
        "",
    ]
    issues = payload.get("issues") or []
    if issues:
        lines.extend(["## Issues", ""] + [f"- {issue}" for issue in issues] + [""])
    return "\n".join(lines)


def _render_plan_markdown(plan: Dict[str, Any]) -> str:
    counts = plan.get("counts") or {}
    lines = [
        "# Curator approval plan",
        "",
        f"- plan_id: `{plan.get('plan_id')}`",
        f"- plan_digest: `{plan.get('plan_digest')}`",
        f"- proposed_actions: {counts.get('proposed_actions', 0)}",
        f"- blocked_actions: {counts.get('skipped_blocked_actions', 0)}",
        "",
        "## Proposed actions",
        "",
    ]
    actions = plan.get("proposed_actions") or []
    if not actions:
        lines.append("No executable actions proposed.")
    for action in actions:
        lines.extend([
            f"### {action['action_id']}", "",
            f"- canonical_id: `{action['canonical_id']}`",
            f"- action: `{action['action']}`",
            f"- risk: `{action['risk']}`",
            f"- reason: {action['reason']}",
            f"- rollback: {action['rollback']}", "",
        ])
    lines.extend([
        "## Apply", "",
        "Apply requires the reviewed PLAN.json and exactly one explicit action id:",
        "", "```bash", "hermes curator apply --plan PLAN.json --action-id action:<sha256>", "```", "",
        "Archive is visible as a proposal but cannot execute in this capability version.", "",
    ])
    return "\n".join(lines)


def _unique_output_dir(root: Path, identifier: str) -> Path:
    token = re.sub(r"[^A-Za-z0-9._-]+", "-", identifier).strip("-.")
    if not token:
        raise ValueError("invalid report identifier")
    target = root / token
    suffix = 1
    while target.exists():
        suffix += 1
        target = root / f"{token}-{suffix}"
    target.mkdir(parents=True, exist_ok=False)
    return target


def write_read_only_audit_report(payload: Optional[Dict[str, Any]] = None, output_dir: Optional[Path] = None) -> Path:
    payload = payload or generate_read_only_audit()
    root = output_dir or (get_hermes_home() / "logs" / "curator-audits")
    target = _unique_output_dir(root, str(payload["generated_at"]))
    (target / "audit.json").write_bytes(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8") + b"\n")
    (target / "AUDIT.md").write_text(render_read_only_audit_markdown(payload), encoding="utf-8")
    return target


def write_approval_plan(plan: Optional[Dict[str, Any]] = None, output_dir: Optional[Path] = None) -> Path:
    plan = validate_plan_payload(plan or generate_dry_run_plan())
    root = output_dir or (get_hermes_home() / "logs" / "curator")
    target = _unique_output_dir(root, str(plan["plan_id"]))
    plan_path = target / "PLAN.json"
    plan_path.write_bytes(json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8") + b"\n")
    (target / "PLAN.md").write_text(_render_plan_markdown(plan), encoding="utf-8")
    return plan_path


def write_dry_run_plan(plan: Optional[Dict[str, Any]] = None, output_dir: Optional[Path] = None) -> Path:
    return write_approval_plan(plan=plan, output_dir=output_dir)


def _validate_action_schema(action: Any) -> None:
    if not isinstance(action, dict):
        raise ValueError("plan action must be an object")
    unknown = set(action) - _ACTION_FIELDS
    missing = _ACTION_FIELDS - set(action)
    if unknown or missing:
        raise ValueError(f"invalid plan action schema: unknown={sorted(unknown)} missing={sorted(missing)}")
    claimed = str(action.get("action_id") or "")
    without = {key: copy.deepcopy(value) for key, value in action.items() if key != "action_id"}
    expected = _bind_action_id(without)["action_id"]
    if claimed != expected:
        raise ValueError("plan action id mismatch")


def validate_plan_payload(data: Any) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("plan must be an object")
    unknown = set(data) - _PLAN_FIELDS
    missing = _PLAN_FIELDS - set(data)
    if unknown or missing:
        raise ValueError(f"invalid plan schema: unknown={sorted(unknown)} missing={sorted(missing)}")
    if data.get("schema_version") != SCHEMA_VERSION or data.get("mode") != "curator-approval-plan":
        raise ValueError("unsupported curator approval plan")
    if data.get("dry_run") is not True or data.get("writes_allowed") is not False:
        raise ValueError("unsafe plan posture")
    for key in ("proposed_actions", "skipped_blocked_actions"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"{key} must be a list")
        for action in data[key]:
            _validate_action_schema(action)
    expected = _bind_plan_digest(data)
    if data.get("plan_digest") != expected.get("plan_digest") or data.get("plan_id") != expected.get("plan_id"):
        raise ValueError("plan digest mismatch")
    return data


def _target_for_candidate(candidate: Dict[str, Any]) -> Path:
    canonical_id = str(candidate.get("canonical_id") or "")
    if not canonical_id.startswith("local:"):
        raise ValueError("action target is not local")
    inventory = scan_skill_inventory()
    matches = [row for row in (inventory.get("skills") or []) if isinstance(row, dict) and row.get("canonical_id") == canonical_id]
    if len(matches) != 1:
        raise ValueError("canonical target is missing or ambiguous")
    row = matches[0]
    home = get_hermes_home()
    skills_root = home / "skills"
    _reject_symlink_components(home, "Hermes home")
    _reject_symlink_components(skills_root, "canonical skills root")
    if not skills_root.is_dir():
        raise ValueError("skills root is not a confined regular directory")
    relative = Path(str(row.get("relative_skill_dir") or ""))
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("canonical target relative path is unsafe")
    current = skills_root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("canonical target contains a symlink")
    skill_md = current / "SKILL.md"
    if skill_md.is_symlink() or not skill_md.is_file():
        raise ValueError("canonical target SKILL.md is not a regular file")
    root_resolved = skills_root.resolve(strict=True)
    resolved = skill_md.resolve(strict=True)
    if root_resolved not in resolved.parents:
        raise ValueError("canonical target escapes skills root")
    observed = hashlib.sha256(skill_md.read_bytes()).hexdigest()
    if observed != candidate.get("source_sha256"):
        raise ValueError("canonical target content changed")
    return skill_md


def _verify_backup(snapshot: Optional[Path], backup_root: Path) -> Path:
    _reject_symlink_components(backup_root, "backup root")
    if snapshot is None or snapshot.is_symlink() or not snapshot.is_dir():
        raise ValueError("curator.apply refused: verified backup unavailable")
    _reject_symlink_components(snapshot, "backup snapshot")
    root_resolved = backup_root.resolve(strict=True)
    snapshot_resolved = snapshot.resolve(strict=True)
    if snapshot_resolved.parent != root_resolved:
        raise ValueError("curator.apply refused: backup escaped confined root")
    manifest_path = snapshot / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("curator.apply refused: backup manifest unavailable")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("curator.apply refused: backup manifest invalid") from exc
    archive_name = manifest.get("archive")
    if not isinstance(archive_name, str) or Path(archive_name).name != archive_name:
        raise ValueError("curator.apply refused: backup archive invalid")
    archive = snapshot / archive_name
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size <= 0:
        raise ValueError("curator.apply refused: backup archive incomplete")
    if manifest.get("archive_bytes") != archive.stat().st_size:
        raise ValueError("curator.apply refused: backup archive verification failed")
    expected_sha256 = manifest.get("archive_sha256")
    if not isinstance(expected_sha256, str) or hashlib.sha256(archive.read_bytes()).hexdigest() != expected_sha256:
        raise ValueError("curator.apply refused: backup archive digest verification failed")
    return snapshot


class _UsageCasMismatch(ValueError):
    """The sidecar changed before our atomic replacement; no Curator write landed."""


def _exchange_paths(first: Path, second: Path) -> None:
    """Atomically exchange two paths, or fail closed when unavailable."""
    if os.name != "posix":
        raise RuntimeError("atomic usage exchange is unavailable on this platform")
    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, "renameat2", None)
    if renameat2 is None:
        raise RuntimeError("atomic usage exchange is unavailable on this platform")
    renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    renameat2.restype = ctypes.c_int
    if renameat2(-100, os.fsencode(first), -100, os.fsencode(second), 2) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def _atomic_replace_bytes(
    path: Path,
    payload: bytes,
    *,
    expected_before: Optional[bytes] = None,
) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".curator_apply_", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if expected_before is None:
            raise RuntimeError("atomic replacement requires expected bytes")
        temp_path = Path(tmp)
        _exchange_paths(temp_path, path)
        displaced = temp_path.read_bytes()
        if displaced != expected_before:
            _exchange_paths(temp_path, path)
            if path.read_bytes() != displaced:
                raise RuntimeError("usage CAS mismatch rollback verification failed")
            raise _UsageCasMismatch("usage source changed at atomic mutation boundary")
        os.unlink(tmp)
        tmp = ""
    except BaseException:
        try:
            if tmp:
                os.unlink(tmp)
        except OSError:
            pass
        raise


def _apply_usage_state(
    action: Dict[str, Any],
    expected_usage_fingerprint: str,
) -> Tuple[Dict[str, Any], bytes]:
    usage_path = get_hermes_home() / "skills" / ".usage.json"
    if usage_path.is_symlink() or not usage_path.is_file():
        raise ValueError("usage sidecar is not a regular file")
    before_bytes = usage_path.read_bytes()
    try:
        data = json.loads(before_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("usage sidecar is invalid") from exc
    if _digest(data) != expected_usage_fingerprint:
        raise ValueError("complete usage source changed after plan validation")
    key = action.get("usage_source_key")
    if not isinstance(key, str) or not isinstance(data, dict) or not isinstance(data.get(key), dict):
        raise ValueError("usage source key is missing")
    if _digest(data[key]) != action.get("usage_record_fingerprint"):
        raise ValueError("usage record changed")
    before_semantic = copy.deepcopy(data)
    expected_state = action["projected_state"]
    updated = copy.deepcopy(data)
    updated[key]["state"] = expected_state
    if expected_state == skill_usage.STATE_ACTIVE:
        updated[key]["archived_at"] = None
    after_bytes = json.dumps(updated, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
    try:
        _atomic_replace_bytes(usage_path, after_bytes, expected_before=before_bytes)
        reloaded = json.loads(usage_path.read_text(encoding="utf-8"))
        if reloaded != updated:
            raise RuntimeError("usage semantic postcondition verification failed")
    except _UsageCasMismatch:
        raise
    except Exception as apply_error:
        try:
            current_bytes = usage_path.read_bytes()
            changed = current_bytes != before_bytes
        except OSError:
            current_bytes = b""
            changed = True
        if changed:
            try:
                current = json.loads(current_bytes.decode("utf-8"))
                if not isinstance(current, dict) or current.get(key) != updated[key]:
                    raise RuntimeError("concurrent target-record change prevents safe rollback")
                if current == updated:
                    rollback_bytes = before_bytes
                else:
                    rollback = copy.deepcopy(current)
                    rollback[key] = before_semantic[key]
                    rollback_bytes = json.dumps(
                        rollback, indent=2, sort_keys=True, ensure_ascii=False
                    ).encode("utf-8")
                _atomic_replace_bytes(
                    usage_path,
                    rollback_bytes,
                    expected_before=current_bytes,
                )
                restored = json.loads(usage_path.read_text(encoding="utf-8"))
                expected_restored = copy.deepcopy(current)
                expected_restored[key] = before_semantic[key]
                if restored != expected_restored:
                    raise RuntimeError("semantic rollback verification failed")
            except Exception as rollback_error:
                raise RuntimeError(
                    f"curator apply failed and safe rollback failed: {rollback_error}"
                ) from apply_error
            raise RuntimeError(
                "curator apply failed; target state rollback completed without overwriting unrelated changes"
            ) from apply_error
        raise RuntimeError("curator apply failed before any observable usage change") from apply_error
    return reloaded[key], before_bytes


def apply_approved_plan(approval_file: Path, approved_action_ids: Optional[List[str]] = None) -> Dict[str, Any]:
    """Apply one explicit, current, executable lifecycle action."""
    path = _reject_symlink_components(Path(approval_file), "plan")
    if path.is_symlink() or not path.is_file():
        raise ValueError("plan must be a regular non-symlink file")
    try:
        data = validate_plan_payload(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("plan is unreadable or invalid JSON") from exc
    if data.get("scope_fingerprint") != _scope_fingerprint():
        raise ValueError("plan scope mismatch")

    selected = sorted(set(approved_action_ids or []))
    empty = {
        "approval_plan": data.get("plan_id"),
        "counts": {"checked": 0, "marked_stale": 0, "archived": 0, "reactivated": 0, "skipped": 0},
        "details": [],
    }
    if not selected:
        return empty
    if len(selected) != 1:
        raise ValueError("curator.apply accepts exactly one unique action id")

    def _validate_apply_config() -> None:
        config = effective_config()
        if config["env_kill_switch_active"]:
            raise ValueError("curator.apply refused: environment kill switch is active")
        if config["require_approval"] is not True:
            raise ValueError("curator.apply refused: require_approval must be true")
        if config["allow_terminal"] is not False:
            raise ValueError("curator.apply refused: allow_terminal must be false")
        if config["max_actions_per_run"] != 1 or config["max_archives_per_run"] != 0:
            raise ValueError("curator.apply refused: unsafe action limits")

    _validate_apply_config()

    usage_path = get_hermes_home() / "skills" / ".usage.json"
    _reject_symlink_components(usage_path, "usage sidecar")
    if not usage_path.is_file():
        raise ValueError("usage sidecar is not a regular file")
    backup_root = get_hermes_home() / "skills" / ".curator_backups"
    _reject_symlink_components(backup_root, "backup root")
    if backup_root.exists() and not backup_root.is_dir():
        raise ValueError("curator.apply refused: backup root is not a directory")

    validation_now = _parse_iso(data.get("generated_at"))
    if validation_now is None:
        raise ValueError("plan generated_at is invalid")
    current = generate_dry_run_plan(now=validation_now)
    if current.get("plan_digest") != data.get("plan_digest"):
        raise ValueError("plan is stale or no longer matches current inventory and policy")
    action = next((item for item in data["proposed_actions"] if item.get("action_id") == selected[0]), None)
    if action is None:
        raise ValueError("selected action is not in the current executable plan")
    if action.get("action") not in {"mark_stale", "reactivate"} or action.get("executable") is not True:
        raise ValueError("selected action is not executable")
    if action.get("action") == "archive" or action.get("projected_state") == skill_usage.STATE_ARCHIVED:
        raise ValueError("archive execution is disabled")

    def _fresh_lifecycle_member(projection: Dict[str, Any]) -> bool:
        return any(
            item.get("canonical_id") == action.get("canonical_id")
            and item.get("action") == action.get("action")
            and item.get("current_state") == action.get("current_state")
            and item.get("projected_state") == action.get("projected_state")
            and item.get("executable") is True
            for item in projection.get("proposed_actions", [])
        )

    # The anchored projection validates exact plan bytes. A second projection at
    # invocation time validates time-dependent lifecycle membership without
    # making harmless age wording part of authorization identity.
    if not _fresh_lifecycle_member(generate_dry_run_plan()):
        raise ValueError("plan is stale or lifecycle eligibility changed")

    _target_for_candidate(action)
    backup_id: Optional[str] = None
    with skill_usage._usage_file_lock():  # type: ignore[attr-defined]
        # Rebind every proof while holding the same lock used by normal telemetry.
        _reject_symlink_components(usage_path, "usage sidecar")
        if not usage_path.is_file():
            raise ValueError("usage sidecar is not a regular file")
        locked_current = generate_dry_run_plan(now=validation_now)
        if locked_current.get("plan_digest") != data.get("plan_digest"):
            raise ValueError("plan changed before mutation lock was acquired")
        if not _fresh_lifecycle_member(generate_dry_run_plan()):
            raise ValueError("lifecycle eligibility changed before mutation lock was acquired")
        _target_for_candidate(action)
        _reject_symlink_components(backup_root, "backup root")
        if backup_root.exists() and not backup_root.is_dir():
            raise ValueError("curator.apply refused: backup root is not a directory")
        from agent import curator_backup
        snapshot = _verify_backup(
            curator_backup.snapshot_skills(reason=f"curator-apply:{selected[0]}"),
            backup_root,
        )
        backup_id = snapshot.name
        # Backup creation is outside the plan fingerprint. Rebind all mutable
        # authorization evidence after it and immediately before the CAS.
        _validate_apply_config()
        _reject_symlink_components(usage_path, "usage sidecar")
        post_backup = generate_dry_run_plan(now=validation_now)
        if post_backup.get("plan_digest") != data.get("plan_digest"):
            raise ValueError("plan changed during backup")
        if not _fresh_lifecycle_member(generate_dry_run_plan()):
            raise ValueError("lifecycle eligibility changed during backup")
        _target_for_candidate(action)
        _record, _before_bytes = _apply_usage_state(action, data["usage_fingerprint"])

    counts = {"checked": 1, "marked_stale": 0, "archived": 0, "reactivated": 0, "skipped": 0}
    counts["marked_stale" if action["action"] == "mark_stale" else "reactivated"] = 1
    return {
        "approval_plan": data["plan_id"],
        "counts": counts,
        "details": [{
            "action_id": action["action_id"],
            "canonical_id": action["canonical_id"],
            "action": action["action"],
            "status": "applied",
            "backup_id": backup_id,
            "rollback": action["rollback"],
        }],
    }

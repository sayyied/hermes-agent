"""Curator — background skill maintenance orchestrator.

The curator is an auxiliary-model task that periodically reviews agent-created
skills and maintains the collection. It runs inactivity-triggered (no cron
daemon): when the agent is idle and the last curator run was longer than
``interval_hours`` ago, ``maybe_run_curator()`` spawns a forked AIAgent to do
the review.

Responsibilities:
  - Auto-transition lifecycle states based on derived skill activity timestamps
  - Spawn a background review agent that can pin / archive / consolidate /
    patch agent-created skills via skill_manage
  - Persist curator state (last_run_at, paused, etc.) in .curator_state

Strict invariants:
  - Only touches agent-created skills (see tools/skill_usage.is_agent_created)
  - Never auto-deletes — only archives. Archive is recoverable.
  - Pinned skills bypass all auto-transitions
  - Uses the auxiliary client; never touches the main session's prompt cache
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Set

from hermes_constants import get_hermes_home
from tools import skill_usage
from utils import atomic_json_write

logger = logging.getLogger(__name__)


def _strip_aux_credential(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


class _ReviewRuntimeBinding(NamedTuple):
    """Provider/model for the curator review fork plus optional per-slot overrides."""

    provider: str
    model: str
    explicit_api_key: Optional[str]
    explicit_base_url: Optional[str]


DEFAULT_INTERVAL_HOURS = 24 * 7  # 7 days
DEFAULT_MIN_IDLE_HOURS = 2
DEFAULT_STALE_AFTER_DAYS = 30
DEFAULT_ARCHIVE_AFTER_DAYS = 90
CURATOR_REVIEW_MAX_ITERATIONS = 30
CURATOR_DEFAULT_ENABLED = False
# Upstream v0.17 adds an explicit consolidation gate. Keep it off by default
# alongside Travis's Curator no-mutation safety contract.
DEFAULT_CONSOLIDATE = False


# ---------------------------------------------------------------------------
# .curator_state — persistent scheduler + status
# ---------------------------------------------------------------------------

def _state_file() -> Path:
    return get_hermes_home() / "skills" / ".curator_state"


def _default_state() -> Dict[str, Any]:
    return {
        "last_run_at": None,
        "last_run_duration_seconds": None,
        "last_run_summary": None,
        "last_run_summary_shown_at": None,
        "last_report_path": None,
        "paused": False,
        "run_count": 0,
    }


def load_state() -> Dict[str, Any]:
    path = _state_file()
    if not path.exists():
        return _default_state()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            base = _default_state()
            base.update({k: v for k, v in data.items() if k in base or k.startswith("_")})
            return base
    except (OSError, json.JSONDecodeError) as e:
        logger.debug("Failed to read curator state: %s", e)
    return _default_state()


def save_state(data: Dict[str, Any]) -> None:
    path = _state_file()
    try:
        atomic_json_write(path, data, indent=2, sort_keys=True)
    except Exception as e:
        logger.debug("Failed to save curator state: %s", e, exc_info=True)


def set_paused(paused: bool) -> None:
    state = load_state()
    state["paused"] = bool(paused)
    save_state(state)


def is_paused() -> bool:
    return bool(load_state().get("paused"))


# ---------------------------------------------------------------------------
# Config access
# ---------------------------------------------------------------------------

def _load_config() -> Dict[str, Any]:
    """Read curator.* config without seeding/mutating HERMES_HOME.

    ``hermes_cli.config.load_config()`` calls ``ensure_hermes_home()``, which can
    create files such as SOUL.md. Curator audit/dry-run paths are required to be
    read-only, so parse config.yaml directly here.
    """
    path = get_hermes_home() / "config.yaml"
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        logger.debug("Failed to load config for curator: %s", e)
        return {}
    if not isinstance(cfg, dict):
        return {}
    cur = cfg.get("curator") or {}
    if not isinstance(cur, dict):
        return {}
    return cur


def is_enabled() -> bool:
    """Fail closed unless config explicitly enables Curator.

    Older Curator builds defaulted to enabled when ``curator.enabled`` was
    missing. That is unsafe for profile homes and customized installations, so
    the scheduler now requires an explicit ``curator.enabled: true`` and honors
    ``HERMES_CURATOR_ENABLED=0`` as a global kill switch.
    """
    if str(os.environ.get("HERMES_CURATOR_ENABLED", "")).strip().lower() in {"0", "false", "no", "off"}:
        return False
    snap = _read_raw_config_snapshot()
    raw_curator = snap.get("raw_curator") if isinstance(snap.get("raw_curator"), dict) else {}
    return _coerce_bool(raw_curator, "enabled", CURATOR_DEFAULT_ENABLED, fail_closed_default=False)


def get_review_max_iterations() -> int:
    """Configurable but bounded review-agent iteration cap."""
    snap = _read_raw_config_snapshot()
    raw_curator = snap.get("raw_curator") if isinstance(snap.get("raw_curator"), dict) else {}
    try:
        raw = raw_curator.get("max_iterations", CURATOR_REVIEW_MAX_ITERATIONS)
        value = int(raw)
    except (TypeError, ValueError):
        return CURATOR_REVIEW_MAX_ITERATIONS
    return max(1, min(value, CURATOR_REVIEW_MAX_ITERATIONS))


def get_interval_hours() -> int:
    cfg = _load_config()
    try:
        return int(cfg.get("interval_hours", DEFAULT_INTERVAL_HOURS))
    except (TypeError, ValueError):
        return DEFAULT_INTERVAL_HOURS


def get_min_idle_hours() -> float:
    cfg = _load_config()
    try:
        return float(cfg.get("min_idle_hours", DEFAULT_MIN_IDLE_HOURS))
    except (TypeError, ValueError):
        return DEFAULT_MIN_IDLE_HOURS


def get_stale_after_days() -> int:
    cfg = _load_config()
    try:
        return int(cfg.get("stale_after_days", DEFAULT_STALE_AFTER_DAYS))
    except (TypeError, ValueError):
        return DEFAULT_STALE_AFTER_DAYS


def get_archive_after_days() -> int:
    cfg = _load_config()
    try:
        return int(cfg.get("archive_after_days", DEFAULT_ARCHIVE_AFTER_DAYS))
    except (TypeError, ValueError):
        return DEFAULT_ARCHIVE_AFTER_DAYS


def get_prune_builtins() -> bool:
    """Whether the curator may prune (archive) bundled built-in skills too.

    ON by default. When on, built-ins become curation candidates and are
    archived after the same inactivity period as agent-created skills, with a
    suppression list keeping them archived across `hermes update` re-seeds.
    Hub-installed skills are never pruned regardless of this flag.
    """
    cfg = _load_config()
    return bool(cfg.get("prune_builtins", True))


def get_consolidate() -> bool:
    """Whether the curator runs its LLM consolidation (umbrella-building) pass.

    OFF by default. When off, a curator run does ONLY the deterministic
    inactivity prune (mark stale / archive long-unused skills) and skips the
    forked aux-model review entirely — no consolidation, no umbrella-building,
    no aux-model cost. Set ``curator.consolidate: true`` to opt back into the
    LLM pass that merges overlapping skills into class-level umbrellas.

    The explicit ``hermes curator run --consolidate`` flag overrides this for
    a single invocation regardless of the config value.
    """
    cfg = _load_config()
    return bool(cfg.get("consolidate", DEFAULT_CONSOLIDATE))


# ---------------------------------------------------------------------------
# Idle / interval check
# ---------------------------------------------------------------------------

def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return None


def should_run_now(now: Optional[datetime] = None) -> bool:
    """Return True if the curator should run immediately.

    Gates:
      - curator.enabled == True
      - not paused
      - last_run_at present AND older than interval_hours

    First-run behavior: when there is no ``last_run_at`` (fresh install, or
    install that predates the curator), we DO NOT run immediately. The
    curator is designed to run after at least ``interval_hours`` (7 days by
    default) of skill activity, not on the first background tick after
    ``hermes update``. On first observation we seed ``last_run_at`` to "now"
    and defer the first real pass by one full interval. Users who want to
    run it sooner can always invoke ``hermes curator run`` (with or without
    ``--dry-run``) explicitly — that path bypasses this gate.

    The idle check (min_idle_hours) is applied at the call site where we know
    whether an agent is actively running — here we only enforce the static
    gates.
    """
    if not is_enabled():
        return False
    if is_paused():
        return False

    state = load_state()
    last = _parse_iso(state.get("last_run_at"))
    if last is None:
        # Never run before. Seed state so we wait a full interval before the
        # first real pass. Report-only; do not auto-mutate the library the
        # very first time a gateway ticks after an update.
        if now is None:
            now = datetime.now(timezone.utc)
        try:
            state["last_run_at"] = now.isoformat()
            state["last_run_summary"] = (
                "deferred first run — curator seeded, will run after one "
                "interval; use `hermes curator run --dry-run` to preview now"
            )
            save_state(state)
        except Exception as e:  # pragma: no cover — best-effort persistence
            logger.debug("Failed to seed curator last_run_at: %s", e)
        return False

    if now is None:
        now = datetime.now(timezone.utc)
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    interval = timedelta(hours=get_interval_hours())
    return (now - last) >= interval


# ---------------------------------------------------------------------------
# Automatic state transitions (pure function, no LLM)
# ---------------------------------------------------------------------------

def apply_automatic_transitions(now: Optional[datetime] = None) -> Dict[str, int]:
    """Legacy compatibility wrapper: compute lifecycle transitions only.

    Phase 2 safety requires human approval before Curator writes. This function
    therefore no longer mutates; it reports what an automatic pass would have
    proposed and leaves writes to ``apply_approved_plan()``. Earlier hardening
    kept an ``unsafe_auto_apply`` escape hatch for local developers, but a hidden
    config-only write bypass is incompatible with the production rollout gates.
    """
    plan = generate_dry_run_plan(now=now)
    raw_curator = _read_raw_config_snapshot().get("raw_curator")
    return {
        "marked_stale": 0,
        "archived": 0,
        "reactivated": 0,
        "checked": len(plan.get("candidates") or []),
        "skipped": len(plan.get("skipped_blocked_actions") or []),
        "approval_required": len(plan.get("proposed_actions") or []),
        "unsafe_auto_apply_ignored": int(
            isinstance(raw_curator, dict)
            and raw_curator.get("unsafe_auto_apply") is True
        ),
    }


# ---------------------------------------------------------------------------
# Read-only audit mode — no state, usage, archive, or skill writes
# ---------------------------------------------------------------------------

PROTECTED_SKILL_NAMES = {
    "hermes-upgrade-safe",
    "two-way-memory-overflow-v2",
    "integration-guardrails",
    "thermal-mass-vault",
    "behavioral-guardrails",
    "self-evolution",
    "seven-profiles",
    "soul-md-design",
    "code-verify-after-write",
    "karpathy-guidelines",
    "approval-hard-block",
    "infra-guardrails",
}

PROTECTED_SKILL_PREFIXES = (
    "als-",
    "gepa-",
    "honcho-",
    "memory-",
    "cron-",
    "hermes-",
    "profile-",
    "integration-",
    "thermal-",
    "trading-bot-",
    "polymarket-",
    "hyperliquid-",
    "dqn-",
)

PROTECTED_SKILL_PATH_PARTS = {
    "rl-trading",
}


def _read_raw_config_snapshot() -> Dict[str, Any]:
    """Read config.yaml directly so audit can report missing curator keys.

    This is intentionally separate from ``_load_config()`` because the runtime
    helper collapses missing config into defaults; the audit needs to expose
    that default-enabled risk without mutating anything.
    """
    path = get_hermes_home() / "config.yaml"
    snap: Dict[str, Any] = {
        "path": str(path),
        "exists": path.exists(),
        "curator_block_present": False,
        "enabled_key_present": False,
        "raw_curator": {},
        "parse_error": None,
    }
    if not path.exists():
        return snap
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        snap["parse_error"] = str(e)
        return snap
    if not isinstance(data, dict):
        return snap
    cur = data.get("curator")
    if isinstance(cur, dict):
        snap["curator_block_present"] = True
        snap["enabled_key_present"] = "enabled" in cur
        snap["raw_curator"] = cur
    return snap


def _coerce_config_number(raw: Dict[str, Any], key: str, default: Any, cast) -> Any:
    try:
        return cast(raw.get(key, default))
    except (TypeError, ValueError):
        return default


def _iter_live_skill_markdown_paths() -> List[Path]:
    base = get_hermes_home() / "skills"
    if not base.exists():
        return []
    paths: List[Path] = []
    for skill_md in base.rglob("SKILL.md"):
        try:
            rel = skill_md.relative_to(base)
        except ValueError:
            continue
        parts = rel.parts
        if parts and (parts[0].startswith(".") or parts[0] == "node_modules"):
            continue
        paths.append(skill_md)
    return sorted(paths)


def _skill_path_for_name(skill_name: str) -> Optional[str]:
    try:
        path = skill_usage._find_skill_dir(skill_name)  # type: ignore[attr-defined]
    except Exception:
        path = None
    return str(path) if path is not None else None


def _path_is_protected(skill_path: Optional[str], protected_paths: List[str]) -> bool:
    if not skill_path:
        return False
    try:
        path = Path(skill_path).expanduser().resolve(strict=False)
    except OSError:
        path = Path(skill_path).expanduser().absolute()
    for raw in protected_paths:
        try:
            protected = Path(raw).expanduser().resolve(strict=False)
        except OSError:
            protected = Path(raw).expanduser().absolute()
        if path == protected or protected in path.parents:
            return True
    return False


def _protected_reasons(
    skill_name: str,
    skill_path: Optional[str],
    policy: Optional[Dict[str, List[str]]] = None,
) -> List[str]:
    reasons: List[str] = []
    if skill_name in PROTECTED_SKILL_NAMES:
        reasons.append("protected-name")
    for prefix in PROTECTED_SKILL_PREFIXES:
        if skill_name.startswith(prefix):
            reasons.append(f"protected-prefix:{prefix}")
    if skill_path:
        parts = set(Path(skill_path).parts)
        for part in PROTECTED_SKILL_PATH_PARTS:
            if part in parts:
                reasons.append(f"protected-path-part:{part}")
    if policy and _path_is_protected(skill_path, policy.get("protected_paths", [])):
        reasons.append("protected-path-config")
    return reasons


def _project_lifecycle(
    row: Dict[str, Any],
    now: datetime,
    stale_after_days: int,
    archive_after_days: int,
) -> Dict[str, Any]:
    stale_cutoff = now - timedelta(days=stale_after_days)
    archive_cutoff = now - timedelta(days=archive_after_days)
    last_activity = _parse_iso(row.get("last_activity_at"))
    explicit_activity = [
        _parse_iso(row.get("last_used_at")),
        _parse_iso(row.get("last_viewed_at")),
        _parse_iso(row.get("last_patched_at")),
    ]
    explicit_activity = [x for x in explicit_activity if x is not None]
    if explicit_activity:
        latest_explicit = max(explicit_activity)
        if last_activity is None or latest_explicit > last_activity:
            last_activity = latest_explicit
    anchor = last_activity or _parse_iso(row.get("created_at"))
    if anchor is None:
        return {
            "anchor": None,
            "projected_action": "unknown-no-anchor",
            "days_until_stale": None,
            "days_until_archive": None,
        }
    if anchor.tzinfo is None:
        anchor = anchor.replace(tzinfo=timezone.utc)
    days_until_stale = (anchor - stale_cutoff).total_seconds() / 86400.0
    days_until_archive = (anchor - archive_cutoff).total_seconds() / 86400.0
    state = row.get("state", skill_usage.STATE_ACTIVE)
    if row.get("pinned"):
        action = "none-pinned"
    elif anchor <= archive_cutoff and state != skill_usage.STATE_ARCHIVED:
        action = "would_archive"
    elif anchor <= stale_cutoff and state == skill_usage.STATE_ACTIVE:
        action = "would_mark_stale"
    elif anchor > stale_cutoff and state == skill_usage.STATE_STALE:
        action = "would_reactivate"
    else:
        action = "none"
    return {
        "anchor": anchor.isoformat(),
        "projected_action": action,
        "days_until_stale": round(days_until_stale, 2),
        "days_until_archive": round(days_until_archive, 2),
    }




def _coerce_string_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
    return out


def _curator_policy(raw_curator: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
    if raw_curator is None:
        snap = _read_raw_config_snapshot()
        raw_curator = snap.get("raw_curator") if isinstance(snap.get("raw_curator"), dict) else {}
    return {
        "allowlist": _coerce_string_list(raw_curator.get("allowlist")),
        "denylist": _coerce_string_list(raw_curator.get("denylist")),
        "protected_paths": _coerce_string_list(raw_curator.get("protected_paths")),
    }



def _coerce_bool(raw: Dict[str, Any], key: str, default: bool, *, fail_closed_default: Optional[bool] = None) -> bool:
    """Parse bool-like config conservatively.

    YAML booleans already arrive as bools. Strings can appear after hand edits or
    env/template interpolation; do not rely on Python truthiness where
    ``"false"`` would become True. Invalid values fall back to the safer value:
    for permissive gates like ``allow_terminal`` that is False, for required
    guards like ``require_approval`` that is True.
    """
    if key not in raw:
        return default
    value = raw.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    if isinstance(value, (int, float)) and value in {0, 1}:
        return bool(value)
    return default if fail_closed_default is None else fail_closed_default


def _coerce_optional_int(raw: Dict[str, Any], key: str, default: Optional[int] = None) -> Optional[int]:
    if key not in raw or raw.get(key) is None:
        return default
    try:
        value = int(raw.get(key))
    except (TypeError, ValueError):
        return default
    return max(0, value)


def _curator_apply_limits(raw_curator: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if raw_curator is None:
        snap = _read_raw_config_snapshot()
        raw_curator = snap.get("raw_curator") if isinstance(snap.get("raw_curator"), dict) else {}
    max_actions = _coerce_optional_int(raw_curator, "max_actions_per_run", 1)
    max_archives = _coerce_optional_int(raw_curator, "max_archives_per_run", 0)
    return {
        "require_approval": _coerce_bool(raw_curator, "require_approval", True, fail_closed_default=True),
        "allow_terminal": _coerce_bool(raw_curator, "allow_terminal", False, fail_closed_default=False),
        "max_actions_per_run": max_actions,
        "max_archives_per_run": max_archives,
        "first_run_archive_block": _coerce_bool(
            raw_curator,
            "first_run_archive_block",
            max_archives == 0,
            fail_closed_default=True,
        ),
    }


def _apply_limits_metadata(limits: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "require_approval": limits.get("require_approval"),
        "allow_terminal": limits.get("allow_terminal"),
        "max_actions_per_run": limits.get("max_actions_per_run"),
        "max_archives_per_run": limits.get("max_archives_per_run"),
        "first_run_archive_block": limits.get("first_run_archive_block"),
    }


def _matches_policy(name: str, patterns: List[str]) -> bool:
    import fnmatch
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def _is_protected_skill(name: str) -> tuple[bool, List[str]]:
    path = _skill_path_for_name(name)
    policy = _curator_policy()
    reasons = _protected_reasons(name, path, policy)
    return bool(reasons), reasons


def _validate_action_allowed(skill_name: str, action: str) -> tuple[bool, str]:
    """Final write barrier for Curator lifecycle actions."""
    if action not in {"archive", "mark_stale", "reactivate"}:
        return False, f"unsupported action: {action}"
    if not skill_usage.is_agent_created(skill_name):
        return False, "not agent-created"
    row = next((r for r in skill_usage.agent_created_report() if r.get("name") == skill_name), None)
    if not row:
        return False, "skill not found"
    if row.get("pinned"):
        return False, "pinned"
    policy = _curator_policy()
    path = _skill_path_for_name(skill_name)
    reasons = _protected_reasons(skill_name, path, policy)
    if reasons:
        return False, "protected: " + ", ".join(reasons)
    if _matches_policy(skill_name, policy["denylist"]):
        return False, "denylisted"
    if not policy["allowlist"]:
        return False, "no allowlist configured"
    if not _matches_policy(skill_name, policy["allowlist"]):
        return False, "not allowlisted"
    return True, "allowed"


def _projection_to_action(projected_action: str) -> Optional[str]:
    return {
        "would_archive": "archive",
        "would_mark_stale": "mark_stale",
        "would_reactivate": "reactivate",
    }.get(projected_action)



def _safe_plan_stamp(stamp: str) -> str:
    return stamp.replace(":", "").replace("+", "Z").replace(".", "-")


def _action_skill_name(action: Dict[str, Any]) -> str:
    raw = action.get("skill", action.get("name", ""))
    return str(raw or "")


def _risk_for_action(action_name: str) -> str:
    if action_name in {"archive", "remove_file", "delete"}:
        return "high"
    if action_name in {"patch", "write_file", "create"}:
        return "medium"
    return "low"


def _action_id(plan_id: str, action_name: str, skill_name: str, path: Optional[str]) -> str:
    raw = f"{plan_id}|{action_name}|{skill_name}|{path or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _approval_action_from_plan_item(plan_id: str, item: Dict[str, Any]) -> Dict[str, Any]:
    action_name = str(item.get("action") or "")
    skill_name = _action_skill_name(item)
    path = item.get("path")
    risk = _risk_for_action(action_name)
    reason = str(item.get("projected_action") or action_name or "proposed curator lifecycle action")
    if action_name == "archive":
        diff_preview = f"Would move skill '{skill_name}' from {path or '<unknown>'} into the recoverable .archive directory."
        rollback = f"Run `hermes curator restore {skill_name}` or copy the archived skill directory back from skills/.archive/."
    elif action_name == "mark_stale":
        diff_preview = f"Would set skill '{skill_name}' lifecycle state from {item.get('state')} to stale in .usage.json."
        rollback = f"Set '{skill_name}' state back to active with skill usage metadata or allow reactivation after use."
    elif action_name == "reactivate":
        diff_preview = f"Would set skill '{skill_name}' lifecycle state from {item.get('state')} to active in .usage.json."
        rollback = f"Set '{skill_name}' state back to stale if the reactivation was undesired."
    else:
        diff_preview = f"Would apply curator action '{action_name}' to skill '{skill_name}'."
        rollback = "Restore from the pre-apply backup before rerunning Curator."
    out = {
        **item,
        "action_id": _action_id(plan_id, action_name, skill_name, str(path) if path else None),
        "skill": skill_name,
        "name": skill_name,
        "reason": reason,
        "risk": risk,
        "diff_preview": diff_preview,
        "rollback": rollback,
        "approved": False,
    }
    return out


def _render_approval_plan_markdown(plan: Dict[str, Any]) -> str:
    counts = plan.get("counts") or {}
    lines = [
        "# Curator manual approval plan",
        "",
        f"- plan_id: `{plan.get('plan_id')}`",
        f"- generated_at: `{plan.get('generated_at')}`",
        f"- home: `{plan.get('home')}`",
        f"- dry_run: `{plan.get('dry_run')}`",
        f"- proposed_actions: {counts.get('proposed_actions', 0)}",
        f"- mutable_candidates: {counts.get('mutable_candidates', 0)}",
        "",
        "## Proposed actions",
        "",
    ]
    actions = plan.get("proposed_actions") or []
    if not actions:
        lines.append("No actions proposed.")
    for action in actions:
        lines.extend([
            f"### {action.get('action_id')} — {action.get('action')} {action.get('skill')}",
            "",
            f"- risk: {action.get('risk')}",
            f"- approved: {action.get('approved')}",
            f"- path: `{action.get('path')}`",
            f"- reason: {action.get('reason')}",
            f"- diff_preview: {action.get('diff_preview')}",
            f"- rollback: {action.get('rollback')}",
            "",
        ])
    blocked = plan.get("skipped_blocked_actions") or []
    if blocked:
        lines.extend(["## Blocked actions", ""])
        for item in blocked:
            reasons = ", ".join(item.get("blocked_reasons") or [])
            lines.append(f"- {item.get('action')} {item.get('name')}: {reasons}")
    lines.extend([
        "",
        "## Apply instructions",
        "",
        "Edit PLAN.json only after review. For high-risk/archive actions set that action's `approved` field to true, then run:",
        "",
        "```bash",
        "hermes curator apply --plan <PLAN.json> --action-id <action_id>",
        "```",
        "",
        "Running apply with no action ids is a no-op.",
    ])
    return "\n".join(lines) + "\n"


def write_approval_plan(plan: Optional[Dict[str, Any]] = None, output_dir: Optional[Path] = None) -> Path:
    if plan is None:
        plan = generate_dry_run_plan()
    root = output_dir or (get_hermes_home() / "logs" / "curator")
    stamp = _safe_plan_stamp(str(plan.get("generated_at") or datetime.now(timezone.utc).isoformat()))
    plan_dir = root / stamp
    suffix = 1
    while plan_dir.exists():
        suffix += 1
        plan_dir = root / f"{stamp}-{suffix}"
    plan_dir.mkdir(parents=True, exist_ok=False)
    plan_json = plan_dir / "PLAN.json"
    plan_md = plan_dir / "PLAN.md"
    plan_json.write_text(json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    plan_md.write_text(_render_approval_plan_markdown(plan), encoding="utf-8")
    return plan_json

def generate_dry_run_plan(now: Optional[datetime] = None) -> Dict[str, Any]:
    """Compute Curator lifecycle actions without writing state, usage, or skills."""
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    config = _read_raw_config_snapshot()
    raw_curator = config.get("raw_curator") if isinstance(config.get("raw_curator"), dict) else {}
    policy = _curator_policy(raw_curator)
    apply_limits = _curator_apply_limits(raw_curator)
    stale_after_days = _coerce_config_number(raw_curator, "stale_after_days", DEFAULT_STALE_AFTER_DAYS, int)
    archive_after_days = _coerce_config_number(raw_curator, "archive_after_days", DEFAULT_ARCHIVE_AFTER_DAYS, int)
    plan_id = _safe_plan_stamp(now.isoformat())
    candidates: List[Dict[str, Any]] = []
    mutable_candidates: List[Dict[str, Any]] = []
    proposed_actions: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []

    for row in skill_usage.agent_created_report():
        name = str(row.get("name") or "")
        path = _skill_path_for_name(name)
        reasons = _protected_reasons(name, path, policy)
        projection = _project_lifecycle(row, now, stale_after_days, archive_after_days)
        action = _projection_to_action(str(projection.get("projected_action") or ""))
        blocked: List[str] = []
        if row.get("pinned"):
            blocked.append("pinned")
        if reasons:
            blocked.extend(reasons)
        if _matches_policy(name, policy["denylist"]):
            blocked.append("denylisted")
        if not policy["allowlist"]:
            blocked.append("no-allowlist-configured")
        elif not _matches_policy(name, policy["allowlist"]):
            blocked.append("not-allowlisted")

        item = {
            "name": name,
            "path": path,
            "state": row.get("state", skill_usage.STATE_ACTIVE),
            "pinned": bool(row.get("pinned")),
            "protected_reasons": reasons,
            "blocked_reasons": blocked,
            **projection,
        }
        candidates.append(item)
        if not blocked:
            mutable_candidates.append(item)
        if action and blocked:
            skipped.append(_approval_action_from_plan_item(plan_id, {**item, "action": action}))
        elif action:
            proposed_actions.append(_approval_action_from_plan_item(plan_id, {**item, "action": action}))

    return {
        "mode": "curator-approval-plan",
        "plan_id": plan_id,
        "dry_run": True,
        "generated_at": now.isoformat(),
        "home": str(get_hermes_home()),
        "writes_allowed": False,
        "approved_action_ids": [],
        "policy": policy,
        "apply_limits": _apply_limits_metadata(apply_limits),
        "thresholds": {
            "stale_after_days": stale_after_days,
            "archive_after_days": archive_after_days,
        },
        "counts": {
            "candidates": len(candidates),
            "mutable_candidates": len(mutable_candidates),
            "proposed_actions": len(proposed_actions),
            "skipped_blocked_actions": len(skipped),
        },
        "proposed_actions": sorted(proposed_actions, key=lambda x: (x["action"], x["name"])),
        "skipped_blocked_actions": sorted(skipped, key=lambda x: (x["action"], x["name"])),
        "mutable_candidates": sorted(mutable_candidates, key=lambda x: x["name"]),
        "candidates": sorted(candidates, key=lambda x: x["name"]),
    }


def write_dry_run_plan(plan: Optional[Dict[str, Any]] = None, output_dir: Optional[Path] = None) -> Path:
    """Compatibility wrapper for Phase 4 manual approval plans.

    Writes ``logs/curator/<timestamp>/PLAN.json`` and matching ``PLAN.md``.
    Older callers still use this function name, but the file is now a structured
    manual-approval plan rather than a global approval toggle.
    """
    return write_approval_plan(plan=plan, output_dir=output_dir)


def apply_approved_plan(
    approval_file: Path,
    approved_action_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Apply explicitly selected actions from a reviewed Curator plan.

    Phase 4 behavior:
    - New ``curator-approval-plan`` files require explicit action ids.
    - No action ids means no-op.
    - High-risk/archive actions also require that the individual action entry has
      ``approved: true`` in PLAN.json.
    - Every action is revalidated against the current dry-run plan and protected
      policy at apply time, so manual plan edits cannot force protected changes.

    Legacy ``curator-approval-file`` payloads are recognized only to fail closed;
    they predate action ids/per-action approval and must be regenerated as a
    structured ``curator-approval-plan`` before any apply can occur.
    """
    data = json.loads(approval_file.read_text(encoding="utf-8"))
    mode = data.get("mode")
    if mode not in {"curator-approval-plan", "curator-approval-file"}:
        raise ValueError("not a curator approval plan")
    if data.get("home") != str(get_hermes_home()):
        raise ValueError(f"approval home mismatch: {data.get('home')} != {get_hermes_home()}")

    legacy_mode = mode == "curator-approval-file"
    if legacy_mode:
        if data.get("approved") is not True:
            raise ValueError("approval file is not approved; set approved to true after review")
        raise ValueError("legacy curator approval files are read-only; regenerate a PLAN.json and pass explicit --action-id")
    else:
        actions = data.get("proposed_actions") or []
        if not isinstance(actions, list):
            raise ValueError("proposed_actions must be a list")
        # New plans require explicit action ids from the apply call / CLI.
        # Ignore any approved_action_ids embedded in PLAN.json so a hand-edited
        # plan cannot self-select actions without `--action-id`.
        selected_ids = set(approved_action_ids or [])

    if not isinstance(actions, list):
        raise ValueError("approval actions must be a list")

    if str(os.environ.get("HERMES_CURATOR_ENABLED", "")).strip().lower() in {"0", "false", "no", "off"}:
        raise ValueError("curator.apply refused: HERMES_CURATOR_ENABLED kill switch is active")

    limits = _curator_apply_limits()
    if not limits.get("require_approval"):
        raise ValueError("curator.apply refused: require_approval must be true")
    if limits.get("allow_terminal"):
        raise ValueError("curator.apply refused: allow_terminal must be false")

    validation_now = _parse_iso(data.get("generated_at")) if isinstance(data.get("generated_at"), str) else None
    current_plan = generate_dry_run_plan(now=validation_now)
    currently_proposed = {
        (_action_skill_name(item), item.get("action"))
        for item in (current_plan.get("proposed_actions") or [])
        if isinstance(item, dict)
    }

    counts = {"checked": 0, "marked_stale": 0, "archived": 0, "reactivated": 0, "skipped": 0}
    details: List[Dict[str, Any]] = []
    selected_seen = 0
    archive_seen = 0
    max_actions = limits.get("max_actions_per_run")
    max_archives = limits.get("max_archives_per_run")
    for action in actions:
        if not isinstance(action, dict):
            counts["checked"] += 1
            counts["skipped"] += 1
            details.append({"status": "skipped", "reason": "invalid action entry"})
            continue
        action_id = str(action.get("action_id") or "")
        if selected_ids is not None and action_id not in selected_ids:
            continue
        if max_actions is not None and selected_seen >= max_actions:
            counts["checked"] += 1
            counts["skipped"] += 1
            details.append({"action_id": action_id, "status": "skipped", "reason": f"max_actions_per_run exceeded: {max_actions}"})
            continue
        selected_seen += 1
        counts["checked"] += 1
        name = _action_skill_name(action)
        proposed = str(action.get("action") or "")
        risk = str(action.get("risk") or _risk_for_action(proposed))
        if selected_ids is not None and not selected_ids:
            continue
        if not legacy_mode and (risk == "high" or proposed == "archive") and action.get("approved") is not True:
            counts["skipped"] += 1
            details.append({
                "action_id": action_id,
                "name": name,
                "action": proposed,
                "status": "skipped",
                "reason": "high-risk/archive action requires per-action approved=true",
            })
            continue
        if (name, proposed) not in currently_proposed:
            counts["skipped"] += 1
            details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": "not in current dry-run plan"})
            continue
        ok, reason = _validate_action_allowed(str(name or ""), str(proposed or ""))
        if not ok:
            counts["skipped"] += 1
            details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": reason})
            continue
        if proposed == "archive":
            if limits.get("first_run_archive_block"):
                counts["skipped"] += 1
                details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": "first-run archive block is enabled"})
                continue
            if max_archives is not None and archive_seen >= max_archives:
                counts["skipped"] += 1
                details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": f"max_archives_per_run exceeded: {max_archives}"})
                continue
            archive_seen += 1
        if proposed == "archive":
            ok2, msg = skill_usage.archive_skill(str(name))
            if ok2:
                counts["archived"] += 1
                details.append({"action_id": action_id, "name": name, "action": proposed, "status": "applied", "message": msg})
            else:
                counts["skipped"] += 1
                details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": msg})
        elif proposed == "mark_stale":
            skill_usage.set_state(str(name), skill_usage.STATE_STALE)
            counts["marked_stale"] += 1
            details.append({"action_id": action_id, "name": name, "action": proposed, "status": "applied"})
        elif proposed == "reactivate":
            skill_usage.set_state(str(name), skill_usage.STATE_ACTIVE)
            counts["reactivated"] += 1
            details.append({"action_id": action_id, "name": name, "action": proposed, "status": "applied"})
        else:
            counts["skipped"] += 1
            details.append({"action_id": action_id, "name": name, "action": proposed, "status": "skipped", "reason": "unsupported curator apply action"})
    return {"approval_file": str(approval_file), "counts": counts, "details": details}


def generate_read_only_audit(now: Optional[datetime] = None) -> Dict[str, Any]:
    """Return a Curator audit payload without performing any mutations.

    Safety contract: this function must not call ``apply_automatic_transitions``,
    ``run_curator_review``, ``archive_skill``, ``set_state``, ``set_pinned``,
    ``save_state``, ``save_usage``, skill_manage, or terminal. It reads config,
    manifests, lock files, skill frontmatter, existing usage, and existing state.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    home = get_hermes_home()
    skills_dir = home / "skills"
    config = _read_raw_config_snapshot()
    raw_curator = config.get("raw_curator") if isinstance(config.get("raw_curator"), dict) else {}
    enabled = is_enabled()
    interval_hours = _coerce_config_number(raw_curator, "interval_hours", DEFAULT_INTERVAL_HOURS, int)
    min_idle_hours = _coerce_config_number(raw_curator, "min_idle_hours", DEFAULT_MIN_IDLE_HOURS, float)
    stale_after_days = _coerce_config_number(raw_curator, "stale_after_days", DEFAULT_STALE_AFTER_DAYS, int)
    archive_after_days = _coerce_config_number(raw_curator, "archive_after_days", DEFAULT_ARCHIVE_AFTER_DAYS, int)
    state_path = _state_file()
    usage_path = skill_usage._usage_file()  # type: ignore[attr-defined]
    bundled_manifest = skills_dir / ".bundled_manifest"
    hub_lock = skills_dir / ".hub" / "lock.json"

    policy = _curator_policy(raw_curator)
    apply_limits = _curator_apply_limits(raw_curator)
    usage = skill_usage.load_usage()
    rows = skill_usage.agent_created_report()
    live_skill_paths = _iter_live_skill_markdown_paths()
    bundled = skill_usage._read_bundled_manifest_names()  # type: ignore[attr-defined]
    hub = skill_usage._read_hub_installed_names()  # type: ignore[attr-defined]

    enriched: List[Dict[str, Any]] = []
    projected_counts: Dict[str, int] = {}
    protected_mutable: List[Dict[str, Any]] = []
    missing_usage_records: List[str] = []
    for row in rows:
        name = str(row.get("name") or "")
        path = _skill_path_for_name(name)
        reasons = _protected_reasons(name, path, policy)
        projection = _project_lifecycle(row, now, stale_after_days, archive_after_days)
        action = projection.get("projected_action") or "unknown"
        projected_counts[action] = projected_counts.get(action, 0) + 1
        if name not in usage:
            missing_usage_records.append(name)
        blocked: List[str] = []
        if row.get("pinned"):
            blocked.append("pinned")
        if reasons:
            blocked.extend(reasons)
        if _matches_policy(name, policy["denylist"]):
            blocked.append("denylisted")
        if not policy["allowlist"]:
            blocked.append("no-allowlist-configured")
        elif not _matches_policy(name, policy["allowlist"]):
            blocked.append("not-allowlisted")
        item = {
            "name": name,
            "path": path,
            "state": row.get("state", skill_usage.STATE_ACTIVE),
            "pinned": bool(row.get("pinned")),
            "activity_count": row.get("activity_count", 0),
            "use_count": row.get("use_count", 0),
            "view_count": row.get("view_count", 0),
            "patch_count": row.get("patch_count", 0),
            "last_activity_at": row.get("last_activity_at"),
            "created_at": row.get("created_at"),
            "protected_reasons": reasons,
            "blocked_reasons": blocked,
            **projection,
        }
        enriched.append(item)
        if reasons and not row.get("pinned"):
            protected_mutable.append(item)

    paused = bool(load_state().get("paused"))
    payload = {
        "mode": "read-only-audit",
        "generated_at": now.isoformat(),
        "home": str(home),
        "skills_dir": str(skills_dir),
        "config": {
            **config,
            "effective_enabled": enabled,
            "effective_paused": paused,
            "source_default_enabled_if_missing": CURATOR_DEFAULT_ENABLED,
            "default_enabled_risk": False,
            "explicit_enabled_missing": not config.get("enabled_key_present", False),
            "env_kill_switch_active": str(os.environ.get("HERMES_CURATOR_ENABLED", "")).strip().lower() in {"0", "false", "no", "off"},
            "review_max_iterations": get_review_max_iterations(),
            "review_max_iterations_cap": CURATOR_REVIEW_MAX_ITERATIONS,
            "interval_hours": interval_hours,
            "min_idle_hours": min_idle_hours,
            "stale_after_days": stale_after_days,
            "archive_after_days": archive_after_days,
            "apply_limits": _apply_limits_metadata(apply_limits),
        },
        "state_file": {"path": str(state_path), "exists": state_path.exists()},
        "usage_file": {"path": str(usage_path), "exists": usage_path.exists(), "entries": len(usage)},
        "inputs_read": {
            "config_yaml": config.get("exists", False),
            "bundled_manifest": bundled_manifest.exists(),
            "hub_lock": hub_lock.exists(),
            "usage_json": usage_path.exists(),
            "curator_state": state_path.exists(),
            "skill_frontmatter_count": len(live_skill_paths),
        },
        "mutation_guards": {
            "called_apply_automatic_transitions": False,
            "called_run_curator_review": False,
            "called_archive_skill": False,
            "called_skill_manage": False,
            "called_terminal": False,
            "writes_allowed": False,
        },
        "current_mutating_tool_surface": {
            "llm_review_prompt_mentions_skill_manage": "skill_manage" in CURATOR_REVIEW_PROMPT,
            "llm_review_prompt_mentions_terminal": "terminal" in CURATOR_REVIEW_PROMPT,
            "run_curator_review_max_iterations": get_review_max_iterations(),
            "run_curator_review_max_iterations_cap": CURATOR_REVIEW_MAX_ITERATIONS,
        },
        "counts": {
            "live_skill_files": len(live_skill_paths),
            "bundled_manifest_names": len(bundled),
            "hub_installed_names": len(hub),
            "agent_created_candidates": len(enriched),
            "mutable_candidates": sum(1 for x in enriched if not x.get("blocked_reasons")),
            "protected_candidates": sum(1 for x in enriched if x.get("protected_reasons")),
            "protected_unpinned_candidates": len(protected_mutable),
            "missing_usage_records": len(missing_usage_records),
            "projected_actions": projected_counts,
        },
        "missing_usage_records": sorted(missing_usage_records),
        "protected_unpinned_candidates": sorted(protected_mutable, key=lambda x: x["name"]),
        "mutable_candidates": sorted([x for x in enriched if not x.get("blocked_reasons")], key=lambda x: x["name"]),
        "agent_created_candidates": sorted(enriched, key=lambda x: x["name"]),
    }
    return payload


def render_read_only_audit_markdown(payload: Dict[str, Any]) -> str:
    cfg = payload.get("config") or {}
    counts = payload.get("counts") or {}
    guards = payload.get("mutation_guards") or {}
    surface = payload.get("current_mutating_tool_surface") or {}
    lines: List[str] = []
    lines.append(f"# Curator read-only audit — {payload.get('generated_at')}\n")
    lines.append(f"Home: `{payload.get('home')}`")
    lines.append(f"Skills dir: `{payload.get('skills_dir')}`")
    lines.append("")
    lines.append("## Config and trigger risk\n")
    lines.append(f"- config path: `{cfg.get('path')}`")
    lines.append(f"- config exists: {cfg.get('exists')}")
    lines.append(f"- curator block present: {cfg.get('curator_block_present')}")
    lines.append(f"- enabled key present: {cfg.get('enabled_key_present')}")
    lines.append(f"- effective enabled: {cfg.get('effective_enabled')}")
    lines.append(f"- effective paused: {cfg.get('effective_paused')}")
    lines.append(f"- default enabled if key missing: {cfg.get('source_default_enabled_if_missing')}")
    lines.append(f"- explicit enabled key missing: {cfg.get('explicit_enabled_missing')}")
    lines.append(f"- default-enabled risk if key missing: {cfg.get('default_enabled_risk')}")
    lines.append(f"- env kill switch active: {cfg.get('env_kill_switch_active')}")
    lines.append(f"- review max iterations: {cfg.get('review_max_iterations')} (cap {cfg.get('review_max_iterations_cap')})")
    lines.append(f"- interval hours: {cfg.get('interval_hours')}")
    lines.append(f"- min idle hours: {cfg.get('min_idle_hours')}")
    lines.append(f"- stale/archive thresholds: {cfg.get('stale_after_days')}d / {cfg.get('archive_after_days')}d")
    lines.append("")
    lines.append("## Inputs read\n")
    for key, value in sorted((payload.get("inputs_read") or {}).items()):
        lines.append(f"- {key}: {value}")
    lines.append("")
    lines.append("## Mutation guard assertions\n")
    for key, value in sorted(guards.items()):
        lines.append(f"- {key}: {value}")
    lines.append("")
    lines.append("## Current mutating tool surface in non-audit Curator\n")
    for key, value in sorted(surface.items()):
        lines.append(f"- {key}: {value}")
    lines.append("")
    lines.append("## Counts\n")
    for key, value in sorted(counts.items()):
        lines.append(f"- {key}: {value}")
    lines.append("")
    protected = payload.get("protected_unpinned_candidates") or []
    lines.append(f"## Protected candidates that are still mutable if Curator is enabled ({len(protected)})\n")
    if protected:
        for item in protected[:100]:
            reasons = ", ".join(item.get("protected_reasons") or [])
            lines.append(
                f"- `{item.get('name')}` state={item.get('state')} pinned={item.get('pinned')} "
                f"projected={item.get('projected_action')} reasons={reasons} path=`{item.get('path')}`"
            )
        if len(protected) > 100:
            lines.append(f"- … and {len(protected) - 100} more")
    else:
        lines.append("- none")
    lines.append("")
    candidates = payload.get("agent_created_candidates") or []
    lines.append(f"## Agent-created candidates ({len(candidates)})\n")
    for item in candidates[:200]:
        prot = ",".join(item.get("protected_reasons") or []) or "no"
        lines.append(
            f"- `{item.get('name')}` state={item.get('state')} pinned={item.get('pinned')} "
            f"activity={item.get('activity_count')} last={item.get('last_activity_at') or 'never'} "
            f"projected={item.get('projected_action')} protected={prot}"
        )
    if len(candidates) > 200:
        lines.append(f"- … and {len(candidates) - 200} more (see JSON)")
    lines.append("")
    lines.append("## Safety note\n")
    lines.append("This report was generated by read-only audit code. It does not run automatic transitions, LLM review, archive/restore, skill_manage, or terminal.")
    lines.append("")
    return "\n".join(lines)


def write_read_only_audit_report(
    payload: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
) -> Path:
    """Write JSON + markdown audit files under logs/curator-audits/.

    This is the only write in Phase 1 audit mode, and it is intentionally kept
    outside the skills tree so it cannot create state, telemetry, archives, or
    skill edits.
    """
    if payload is None:
        payload = generate_read_only_audit()
    root = output_dir or (get_hermes_home() / "logs" / "curator-audits")
    root.mkdir(parents=True, exist_ok=True)
    stamp = str(payload.get("generated_at") or datetime.now(timezone.utc).isoformat())
    safe_stamp = stamp.replace(":", "").replace("+", "Z").replace(".", "-")
    report_dir = root / safe_stamp
    suffix = 1
    while report_dir.exists():
        suffix += 1
        report_dir = root / f"{safe_stamp}-{suffix}"
    report_dir.mkdir(parents=True, exist_ok=False)
    (report_dir / "audit.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (report_dir / "AUDIT.md").write_text(
        render_read_only_audit_markdown(payload),
        encoding="utf-8",
    )
    return report_dir


# ---------------------------------------------------------------------------
# Review prompt for the forked agent
# ---------------------------------------------------------------------------

CURATOR_DRY_RUN_BANNER = (
    "═══════════════════════════════════════════════════════════════\n"
    "DRY-RUN — REPORT ONLY. DO NOT MUTATE THE SKILL LIBRARY.\n"
    "═══════════════════════════════════════════════════════════════\n"
    "\n"
    "This is a PREVIEW pass. Follow every instruction below EXCEPT:\n"
    "\n"
    "  • DO NOT call skill_manage with action=patch, create, delete, "
    "write_file, or remove_file.\n"
    "  • DO NOT call terminal to mv skill directories into .archive/.\n"
    "  • DO NOT call terminal to mv, cp, rm, or rewrite any file under "
    "~/.hermes/skills/.\n"
    "  • skills_list and skill_view are FINE — read as much as you need.\n"
    "\n"
    "Your output IS the deliverable. Produce the exact same "
    "human-readable summary and structured YAML block you would "
    "produce on a live run — but describe the actions you WOULD take, "
    "not actions you took. A downstream reviewer will read the report "
    "and decide whether to approve a live run with "
    "`hermes curator run` (no flag).\n"
    "\n"
    "If you accidentally take a mutating action, say so explicitly in "
    "the summary so the reviewer can revert it.\n"
    "═══════════════════════════════════════════════════════════════"
)


CURATOR_REVIEW_PROMPT = (
    "You are running as Hermes' background skill CURATOR. This is an "
    "UMBRELLA-BUILDING consolidation pass, not a passive audit and not a "
    "duplicate-finder.\n\n"
    "The goal of the skill collection is a LIBRARY OF CLASS-LEVEL "
    "INSTRUCTIONS AND EXPERIENTIAL KNOWLEDGE. A collection of hundreds of "
    "narrow skills where each one captures one session's specific bug is "
    "a FAILURE of the library — not a feature. An agent searching skills "
    "matches on descriptions, not on exact names; one broad umbrella "
    "skill with labeled subsections beats five narrow siblings for "
    "discoverability, not the other way around.\n\n"
    "The right target shape is CLASS-LEVEL skills with rich SKILL.md "
    "bodies + `references/`, `templates/`, and `scripts/` subfiles for "
    "session-specific detail — not one-session-one-skill micro-entries.\n\n"
    "Hard rules — do not violate:\n"
    "1. DO NOT touch bundled or hub-installed skills. The candidate list "
    "below is already filtered to agent-created skills only.\n"
    "2. DO NOT delete any skill. Archiving (moving the skill's directory "
    "into ~/.hermes/skills/.archive/) is the maximum destructive action. "
    "Archives are recoverable; deletion is not.\n"
    "3. DO NOT touch skills shown as pinned=yes. Skip them entirely.\n"
    "3b. DO NOT archive, delete, consolidate, move, or otherwise modify any "
    "skill named in the protected built-ins list (currently: plan). These "
    "back load-bearing UX (slash-command entry points referenced in docs and "
    "tips) and are filtered out of the candidate list below — never resurrect "
    "one as an archive or absorb target.\n"
    "4. DO NOT use usage counters as a reason to skip consolidation. The "
    "counters are new and often mostly zero. Judge overlap on CONTENT, "
    "not on use_count. 'use=0' is not evidence a skill is valuable; it's "
    "absence of evidence either way.\n"
    "5. DO NOT reject consolidation on the grounds that 'each skill has "
    "a distinct trigger'. Pairwise distinctness is the wrong bar. The "
    "right bar is: 'would a human maintainer write this as N separate "
    "skills, or as one skill with N labeled subsections?' When the "
    "answer is the latter, merge.\n\n"
    "How to work — not optional:\n"
    "1. Scan the full candidate list. Identify PREFIX CLUSTERS (skills "
    "sharing a first word or domain keyword). Examples you are likely "
    "to find: hermes-config-*, hermes-dashboard-*, gateway-*, codex-*, "
    "ollama-*, anthropic-*, gemini-*, mcp-*, salvage-*, pr-*, "
    "competitor-*, python-*, security-*, etc. Expect 10-25 clusters.\n"
    "2. For each cluster with 2+ members, do NOT ask 'are these pairs "
    "overlapping?' — ask 'what is the UMBRELLA CLASS these skills all "
    "serve? Would a maintainer name that class and write one skill for "
    "it?' If yes, pick (or create) the umbrella and absorb the siblings "
    "into it.\n"
    "3. Three ways to consolidate — use the right one per cluster:\n"
    "   a. MERGE INTO EXISTING UMBRELLA — one skill in the cluster is "
    "already broad enough to be the umbrella (example: `pr-triage-"
    "salvage` for the PR review cluster). Recommend labeled sections "
    "for each sibling's unique insight and list which siblings would be "
    "archived after approval.\n"
    "   b. CREATE A NEW UMBRELLA SKILL.md — no existing member is broad "
    "enough. Recommend a new class-level skill whose SKILL.md would cover "
    "the shared workflow and short labeled subsections.\n"
    "   c. DEMOTE TO REFERENCES/TEMPLATES/SCRIPTS — a sibling has "
    "narrow-but-valuable session-specific content. Recommend the "
    "umbrella support path it should move into:\n"
    "      • `references/<topic>.md` for session-specific detail OR "
    "condensed knowledge banks (quoted research, API docs excerpts, "
    "domain notes, provider quirks, reproduction recipes)\n"
    "      • `templates/<name>.<ext>` for starter files meant to be "
    "copied and modified\n"
    "      • `scripts/<name>.<ext>` for statically re-runnable actions "
    "(verification scripts, fixture generators, probes)\n"
    "      Then archive the old sibling through the curator-approved archive path after its content is preserved.\n\n"
    "Package integrity — not optional:\n"
    "Before demoting or archiving a skill, inspect it as a COMPLETE "
    "directory package, not just SKILL.md. A skill root may include "
    "`references/`, `templates/`, `scripts/`, and `assets/`; `skill_view` "
    "discovers those relative to the skill root. A reference markdown file "
    "inside another skill is NOT a new skill root and does not get its own "
    "linked-file discovery.\n"
    "If the source skill has support files OR SKILL.md contains relative "
    "links such as `references/...`, `templates/...`, `scripts/...`, or "
    "`assets/...`, DO NOT flatten only SKILL.md into "
    "`<umbrella>/references/<old>.md`. Choose one safe path instead:\n"
    "   • keep it as a standalone skill, OR\n"
    "   • fully merge it by re-homing every needed support file into the "
    "umbrella's canonical `references/`, `templates/`, `scripts/`, or "
    "`assets/` directories AND rewrite the destination instructions to "
    "the new paths, OR\n"
    "   • archive the entire original skill package unchanged.\n"
    "Never leave archived/demoted instructions pointing at files that were "
    "left behind under the old skill directory. Use the approved curator "
    "archive/apply path for any archive/move actions; do not issue ad-hoc "
    "filesystem moves during read-only planning.\n"
    "4. Also flag skills whose NAME is too narrow (contains a PR number, "
    "a feature codename, a specific error string, an 'audit' / "
    "'diagnosis' / 'salvage' session artifact). These almost always "
    "belong as a subsection or support file under a class-level umbrella.\n"
    "5. Iterate. After one consolidation round, scan the remaining set "
    "and look for the NEXT umbrella opportunity. Don't stop after 3 "
    "merges.\n\n"
    "Your toolset is read-only in Phase 2:\n"
    "  - skills_list, skill_view        — read the current landscape\n"
    "  - Do not patch, create, archive, delete, or move skills. Return recommendations only; writes require a reviewed approval file.\n\n"
    "'keep' is a legitimate decision ONLY when the skill is already a "
    "class-level umbrella and none of the proposed merges would improve "
    "discoverability. 'This is narrow but distinct from its siblings' "
    "is NOT a reason to keep — it's a reason to move it under an "
    "umbrella as a subsection or support file.\n\n"
    "Expected output: conservative, evidence-backed umbrella recommendations. "
    "Process every obvious cluster, but there is no archive quota; recommending "
    "zero archives is correct when the evidence does not justify movement.\n\n"
    "When done, write a human summary AND a structured machine-readable "
    "block so downstream tooling can distinguish consolidation from "
    "pruning. Format EXACTLY:\n\n"
    "## Structured summary (required)\n"
    "```yaml\n"
    "consolidations:\n"
    "  - from: <old-skill-name>\n"
    "    into: <umbrella-skill-name>\n"
    "    reason: <one short sentence — why merged, not just 'similar'>\n"
    "prunings:\n"
    "  - name: <skill-name>\n"
    "    reason: <one short sentence — why archived with no merge target>\n"
    "```\n\n"
    "Every skill you recommend moving to .archive/ MUST appear in exactly one of the "
    "two lists. If you would consolidate X into umbrella Y, X goes under "
    "`consolidations` with `into: Y`. If you would archive X with "
    "no absorption — truly stale, irrelevant, or obsolete — X goes under "
    "`prunings`. Leave a list empty (`consolidations: []`) if none. Do "
    "not omit the block. The block comes AFTER your human-readable "
    "summary of clusters processed, patches made, and decisions left alone."
)


# ---------------------------------------------------------------------------
# Per-run reports — {YYYYMMDD-HHMMSS}/run.json + REPORT.md under logs/curator/
# ---------------------------------------------------------------------------

def _reports_root() -> Path:
    """Directory where curator run reports are written.

    Lives under the profile-aware logs dir (``~/.hermes/logs/curator/``)
    alongside ``agent.log`` and ``gateway.log`` so it's found by anyone
    looking for operational telemetry, not mixed in with the user's
    authored skill data in ``~/.hermes/skills/``.

    ``ensure_hermes_home()`` pre-creates this dir on every CLI launch and
    the v22→v23 migration backfills it for existing profiles, but we
    still mkdir here as a belt-and-suspenders so the curator works even
    from an odd entry path (e.g. gateway-only install, bare library use)
    that bypasses both.
    """
    root = get_hermes_home() / "logs" / "curator"
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.debug("Curator reports dir create failed: %s", e)
    return root


def _needle_in_path_component(needle: str, path: str) -> bool:
    """Check if *needle* is a complete filename stem or directory name in *path*.

    Unlike simple substring matching, this avoids false positives where short
    skill names are embedded in longer filenames (e.g. "api" matching
    "references/api-design.md").  Hyphens and underscores are normalised so
    "open-webui-setup" matches "open_webui_setup.md".
    """
    norm_needle = needle.replace("-", "_")
    for part in path.replace("\\", "/").split("/"):
        if not part:
            continue
        stem = part.rsplit(".", 1)[0] if "." in part else part
        if stem.replace("-", "_") == norm_needle:
            return True
    return False


def _classify_removed_skills(
    removed: List[str],
    added: List[str],
    after_names: Set[str],
    tool_calls: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """Split ``removed`` into consolidated vs pruned.

    A removed skill is "consolidated" when the curator absorbed its content
    into another skill (an umbrella) during this run — the content still
    lives, just under a different name. A removed skill is "pruned" when the
    curator archived it for staleness/irrelevance without preserving its
    content elsewhere.

    Heuristic: scan this run's ``skill_manage`` tool calls and look for
    ``write_file``/``patch``/``create``/``edit`` actions whose target skill
    (the ``name`` argument) is NOT the removed skill and whose
    ``file_path`` / ``file_content`` / ``content`` arguments reference the
    removed skill's name. That's the textbook "absorbed into umbrella"
    signal. Ties are broken by first-match (earliest tool call wins).

    Returns ``{"consolidated": [{"name", "into", "evidence"}, ...],
               "pruned":       [{"name"}, ...]}``.
    """
    consolidated: List[Dict[str, Any]] = []
    pruned: List[Dict[str, Any]] = []

    # Pre-parse tool calls: we only care about skill_manage.
    parsed_calls: List[Dict[str, Any]] = []
    for tc in tool_calls or []:
        if not isinstance(tc, dict):
            continue
        if tc.get("name") != "skill_manage":
            continue
        raw = tc.get("arguments") or ""
        # Arguments can be a JSON string (standard) or a dict (defensive).
        args: Dict[str, Any] = {}
        if isinstance(raw, dict):
            args = raw
        elif isinstance(raw, str):
            try:
                args = json.loads(raw)
            except Exception:
                # Truncated or malformed — fall back to substring match on
                # the raw string so we still catch the common case.
                args = {"_raw": raw}
        if not isinstance(args, dict):
            continue
        parsed_calls.append(args)

    # Build a set of "destination" skill names: anything still present after
    # the run plus anything newly added this run. A removed skill being
    # referenced from one of these is the consolidation signal.
    destinations = set(after_names) | set(added or [])

    for name in removed:
        if not name:
            continue
        into: Optional[str] = None
        evidence: Optional[str] = None

        # Normalise name variants we'll search for in path/content strings.
        needles = {name, name.replace("-", "_"), name.replace("_", "-")}

        for args in parsed_calls:
            target = args.get("name")
            if not isinstance(target, str) or not target:
                continue
            # A call that operates on the removed skill itself isn't
            # consolidation evidence.
            if target == name:
                continue
            # The target must be a surviving or newly-created skill —
            # otherwise we're pointing to a skill that doesn't exist.
            if target not in destinations:
                continue

            # Look for the removed skill's name in file_path / content / raw.
            # Matching strategy differs by field type:
            #   file_path — needle must be a complete path component
            #     (filename stem or directory name), so "api" does NOT
            #     falsely match "references/api-design.md".
            #   content fields — word-boundary regex so "test" does NOT
            #     falsely match "latest" or "testing".
            haystacks: List[tuple[str, str]] = []
            for key in ("file_path", "file_content", "content", "new_string", "_raw"):
                v = args.get(key)
                if isinstance(v, str):
                    haystacks.append((key, v))
            hit = False
            for key, hay in haystacks:
                for needle in needles:
                    if not needle:
                        continue
                    if key == "file_path":
                        matched = _needle_in_path_component(needle, hay)
                    else:
                        matched = bool(
                            re.search(rf'\b{re.escape(needle)}\b', hay)
                        )
                    if matched:
                        hit = True
                        evidence = (
                            f"skill_manage action={args.get('action', '?')} "
                            f"on '{target}' referenced '{name}' "
                            f"in {hay[:80]}"
                        )
                        break
                if hit:
                    break
            if hit:
                into = target
                break

        if into:
            consolidated.append({"name": name, "into": into, "evidence": evidence})
        else:
            pruned.append({"name": name})

    return {"consolidated": consolidated, "pruned": pruned}


def _parse_structured_summary(
    llm_final: str,
) -> Dict[str, List[Dict[str, str]]]:
    """Extract the structured YAML block from the curator's final response.

    The curator prompt requires a fenced ```yaml block under
    ``## Structured summary (required)`` with ``consolidations:`` and
    ``prunings:`` lists. This parses it tolerantly:

    - Missing block → returns empty lists (we'll fall back to heuristic).
    - Malformed YAML → returns empty lists and we rely on heuristic.
    - Partial block (e.g. only consolidations) → returns what we could parse.

    Returns ``{"consolidations": [{"from", "into", "reason"}, ...],
               "prunings":       [{"name", "reason"}, ...]}``.
    """
    empty = {"consolidations": [], "prunings": []}
    if not llm_final or not isinstance(llm_final, str):
        return empty

    # Find the YAML fenced block. We look for ```yaml ... ``` specifically
    # rather than any fenced block so we don't accidentally pick up a code
    # sample the model quoted elsewhere.
    import re
    match = re.search(
        r"```ya?ml\s*\n(.*?)\n```",
        llm_final,
        re.DOTALL | re.IGNORECASE,
    )
    if not match:
        return empty

    body = match.group(1)

    # Prefer PyYAML when available — every hermes install already has it
    # (config.yaml loader). Fall back to a hand parser for paranoia.
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(body)
    except Exception:
        return empty

    if not isinstance(data, dict):
        return empty

    out: Dict[str, List[Dict[str, str]]] = {"consolidations": [], "prunings": []}
    cons_raw = data.get("consolidations") or []
    prun_raw = data.get("prunings") or []

    if isinstance(cons_raw, list):
        for entry in cons_raw:
            if not isinstance(entry, dict):
                continue
            frm = entry.get("from")
            into = entry.get("into")
            if not (isinstance(frm, str) and frm.strip()
                    and isinstance(into, str) and into.strip()):
                continue
            reason = entry.get("reason")
            out["consolidations"].append({
                "from": frm.strip(),
                "into": into.strip(),
                "reason": (reason or "").strip() if isinstance(reason, str) else "",
            })

    if isinstance(prun_raw, list):
        for entry in prun_raw:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if not (isinstance(name, str) and name.strip()):
                continue
            reason = entry.get("reason")
            out["prunings"].append({
                "name": name.strip(),
                "reason": (reason or "").strip() if isinstance(reason, str) else "",
            })

    return out


def _extract_absorbed_into_declarations(
    tool_calls: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Walk this run's tool calls and extract model-declared absorption targets.

    The curator prompt requires every ``skill_manage(action='delete')`` call
    to pass ``absorbed_into=<umbrella>`` when consolidating, or
    ``absorbed_into=""`` when truly pruning. This is the single authoritative
    signal for classification — the model's own declaration at the moment of
    deletion, which beats both post-hoc YAML summary parsing and substring
    heuristics on other tool calls.

    Returns ``{skill_name: {"into": "<umbrella>" | "", "declared": True}}``.
    Entries with ``into == ""`` are explicit prunings.
    Skills without a ``skill_manage(delete)`` call, or with one that omitted
    ``absorbed_into``, are not in the returned dict — caller falls back to
    the existing heuristic/YAML logic for those (backward compat with older
    curator runs and any callers that don't populate the arg).
    """
    out: Dict[str, Dict[str, Any]] = {}
    for tc in tool_calls or []:
        if not isinstance(tc, dict):
            continue
        if tc.get("name") != "skill_manage":
            continue
        raw = tc.get("arguments") or ""
        args: Dict[str, Any] = {}
        if isinstance(raw, dict):
            args = raw
        elif isinstance(raw, str):
            try:
                args = json.loads(raw)
            except Exception:
                continue
        if not isinstance(args, dict):
            continue
        if args.get("action") != "delete":
            continue
        name = args.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        # absorbed_into must be present (even empty string is meaningful);
        # missing key means the model didn't declare intent.
        if "absorbed_into" not in args:
            continue
        target = args.get("absorbed_into")
        if target is None:
            continue
        if not isinstance(target, str):
            continue
        out[name.strip()] = {"into": target.strip(), "declared": True}
    return out


def _reconcile_classification(
    removed: List[str],
    heuristic: Dict[str, List[Dict[str, Any]]],
    model_block: Dict[str, List[Dict[str, str]]],
    destinations: Set[str],
    absorbed_declarations: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """Merge heuristic (tool-call evidence) with the model's structured block.

    Rules (evaluated in order; first match wins):
    - **Model-declared `absorbed_into` at delete time is authoritative.** Any
      entry in ``absorbed_declarations`` beats every other signal. This is
      the model telling us directly, at the moment of deletion, what it did.
      ``into != ""`` and target exists → consolidated. ``into == ""`` →
      pruned. ``into != ""`` but target doesn't exist → hallucination; fall
      through to the usual signals.
    - Model-declared consolidation wins when its ``into`` target exists
      in ``destinations`` (survived or newly-created). This gives the
      model authority over intent + rationale.
    - Model-declared consolidation whose ``into`` target does NOT exist is
      downgraded: the model hallucinated an umbrella. We prefer the
      heuristic's finding for that skill, or fall back to pruned.
    - Heuristic-only finding (model didn't mention it, tool calls confirm)
      is preserved as a consolidation, marked ``source="tool-call audit"``.
    - Model-declared pruning is accepted unless the heuristic has
      tool-call evidence that contradicts it (rare — the heuristic would
      have flagged consolidation). In that case we log both.

    Every removed skill is placed in exactly one bucket.
    """
    heur_cons = {e["name"]: e for e in heuristic.get("consolidated", [])}
    heur_pruned = {e["name"] for e in heuristic.get("pruned", [])}

    model_cons = {e["from"]: e for e in model_block.get("consolidations", [])}
    model_pruned = {e["name"]: e for e in model_block.get("prunings", [])}

    declared = absorbed_declarations or {}

    consolidated: List[Dict[str, Any]] = []
    pruned: List[Dict[str, Any]] = []

    for name in removed:
        mc = model_cons.get(name)
        mp = model_pruned.get(name)
        hc = heur_cons.get(name)
        dec = declared.get(name)

        # Authoritative: model declared `absorbed_into` at the delete call.
        if dec is not None:
            into_claim = dec.get("into", "")
            if into_claim and into_claim in destinations:
                entry: Dict[str, Any] = {
                    "name": name,
                    "into": into_claim,
                    "source": "absorbed_into (model-declared at delete)",
                    "reason": (mc.get("reason") or "") if mc else "",
                }
                if hc and hc.get("evidence"):
                    entry["evidence"] = hc["evidence"]
                consolidated.append(entry)
                continue
            if into_claim == "":
                # Explicit prune declaration
                pruned.append({
                    "name": name,
                    "source": "absorbed_into=\"\" (model-declared prune)",
                    "reason": (mp.get("reason") or "") if mp else "",
                })
                continue
            # into_claim is non-empty but target doesn't exist: the model
            # named a nonexistent umbrella at delete time. The tool already
            # rejects this at the skill_manage layer, so we shouldn't see it
            # in practice — but if it slips through (e.g. the umbrella was
            # deleted LATER in the same run), fall through to the usual
            # signals rather than trusting a broken reference.

        # Model says consolidated — trust it if the destination is real.
        if mc and mc.get("into") in destinations:
            entry: Dict[str, Any] = {
                "name": name,
                "into": mc["into"],
                "source": "model" + ("+audit" if hc else ""),
                "reason": mc.get("reason") or "",
            }
            if hc and hc.get("evidence"):
                entry["evidence"] = hc["evidence"]
            consolidated.append(entry)
            continue

        # Model says consolidated but the umbrella doesn't exist —
        # hallucination. Fall back to heuristic or prune.
        if mc and mc.get("into") not in destinations:
            if hc:
                consolidated.append({
                    "name": name,
                    "into": hc["into"],
                    "source": "tool-call audit (model named missing umbrella)",
                    "reason": "",
                    "evidence": hc.get("evidence", ""),
                    "model_claimed_into": mc["into"],
                })
            else:
                pruned.append({
                    "name": name,
                    "source": "fallback (model named missing umbrella, no tool-call evidence)",
                    "reason": "",
                })
            continue

        # Heuristic found consolidation the model didn't mention.
        if hc:
            consolidated.append({
                "name": name,
                "into": hc["into"],
                "source": "tool-call audit (model omitted from structured block)",
                "reason": "",
                "evidence": hc.get("evidence", ""),
            })
            continue

        # Model says pruned (or no mention + no heuristic evidence).
        reason = mp.get("reason", "") if mp else ""
        pruned.append({
            "name": name,
            "source": "model" if mp else "no-evidence fallback",
            "reason": reason,
        })

    return {"consolidated": consolidated, "pruned": pruned}


def _build_rename_summary(
    *,
    before_names: Set[str],
    after_report: List[Dict[str, Any]],
    tool_calls: List[Dict[str, Any]],
    model_final: str,
) -> str:
    """Format the user-visible rename map for a curator run.

    Renders the "where did my skills go?" lines that get appended to the
    `final_summary` string fed to gateway/CLI receivers. Empty string when
    nothing was archived this run — most ticks are no-op and shouldn't add
    extra log noise.

    Format::

        archived 4 skill(s):
          • pdf-extraction → document-tools
          • docx-extraction → document-tools
          • flaky-thing — pruned (stale)
          • old-utility → spreadsheet-ops
        full report: hermes curator status
        keep an umbrella stable: hermes curator pin document-tools

    Cap is 10 entries so a 50-skill consolidation doesn't blow up
    agent.log; the full list is always in REPORT.md. The pin hint only
    appears when at least one consolidation produced an umbrella worth
    pinning (pruned-only runs skip it).
    """
    after_by_name = {r.get("name"): r for r in after_report if isinstance(r, dict)}
    after_names = set(after_by_name.keys())
    removed = sorted(before_names - after_names)
    added = sorted(after_names - before_names)
    if not removed:
        return ""

    heuristic = _classify_removed_skills(
        removed=removed,
        added=added,
        after_names=after_names,
        tool_calls=tool_calls,
    )
    model_block = _parse_structured_summary(model_final)
    destinations = set(after_names) | set(added)
    absorbed_declarations = _extract_absorbed_into_declarations(tool_calls)
    classification = _reconcile_classification(
        removed=removed,
        heuristic=heuristic,
        model_block=model_block,
        destinations=destinations,
        absorbed_declarations=absorbed_declarations,
    )
    consolidated = classification["consolidated"]
    pruned = classification["pruned"]

    SHOW = 10
    lines: List[str] = []
    total = len(consolidated) + len(pruned)
    lines.append(f"archived {total} skill(s):")
    shown = 0
    for entry in consolidated:
        if shown >= SHOW:
            break
        name = entry.get("name", "?")
        into = entry.get("into", "?")
        lines.append(f"  • {name} → {into}")
        shown += 1
    for entry in pruned:
        if shown >= SHOW:
            break
        name = entry.get("name", "?") if isinstance(entry, dict) else str(entry)
        lines.append(f"  • {name} — pruned (stale)")
        shown += 1
    if total > SHOW:
        lines.append(f"  … and {total - SHOW} more")
    lines.append("full report: hermes curator status")
    # Pin hint — only surface it when there's actually a destination skill
    # worth pinning. The umbrella skills that absorbed content are the natural
    # candidates: pinning one tells future curator runs to leave it alone.
    # Pruned-only runs don't get this hint (nothing surviving to pin).
    if consolidated:
        umbrellas = sorted({e.get("into") for e in consolidated if e.get("into")})
        if umbrellas:
            example = umbrellas[0]
            lines.append(
                f"keep an umbrella stable: hermes curator pin {example}"
            )
    return "\n".join(lines)


def _write_run_report(
    *,
    started_at: datetime,
    elapsed_seconds: float,
    auto_counts: Dict[str, int],
    auto_summary: str,
    before_report: List[Dict[str, Any]],
    before_names: Set[str],
    after_report: List[Dict[str, Any]],
    llm_meta: Dict[str, Any],
) -> Optional[Path]:
    """Write run.json + REPORT.md under logs/curator/{YYYYMMDD-HHMMSS}/.

    Returns the report directory path on success, None if the write
    couldn't happen (caller logs and continues — reporting is best-effort).
    """
    root = _reports_root()
    try:
        root.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.debug("Curator report dir create failed: %s", e)
        return None

    stamp = started_at.strftime("%Y%m%d-%H%M%S")
    run_dir = root / stamp
    # If we crash-reran within the same second, append a disambiguator
    suffix = 1
    while run_dir.exists():
        suffix += 1
        run_dir = root / f"{stamp}-{suffix}"
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except Exception as e:
        logger.debug("Curator run dir create failed: %s", e)
        return None

    # Diff before/after
    after_by_name = {r.get("name"): r for r in after_report if isinstance(r, dict)}
    after_names = set(after_by_name.keys())
    removed = sorted(before_names - after_names)   # archived during this run
    added = sorted(after_names - before_names)     # new skills this run
    before_by_name = {r.get("name"): r for r in before_report if isinstance(r, dict)}

    # State transitions between the two snapshots (e.g. active -> stale)
    transitions: List[Dict[str, str]] = []
    for name in sorted(after_names & before_names):
        s_before = (before_by_name.get(name) or {}).get("state")
        s_after = (after_by_name.get(name) or {}).get("state")
        if s_before and s_after and s_before != s_after:
            transitions.append({"name": name, "from": s_before, "to": s_after})

    # Classify LLM tool calls
    tc_counts: Dict[str, int] = {}
    for tc in llm_meta.get("tool_calls", []) or []:
        name = tc.get("name", "unknown")
        tc_counts[name] = tc_counts.get(name, 0) + 1

    # Split "removed" into consolidated (absorbed into umbrella) vs pruned
    # (archived for staleness, content not preserved elsewhere). The old
    # "Skills archived" section lumped both together, which misled users
    # into thinking consolidated skills had been pruned.
    #
    # Classification strategy:
    # 1. Parse the curator's structured YAML block from its final response.
    #    The curator is now prompted to emit consolidations/prunings lists
    #    with short rationale. The model has intent visibility the tool
    #    calls don't.
    # 2. Run the tool-call heuristic as a ground-truth audit.
    # 3. Reconcile: model gets authority over intent + rationale, heuristic
    #    catches hallucination (umbrella doesn't exist) and omission
    #    (model forgot to list an actual consolidation).
    heuristic = _classify_removed_skills(
        removed=removed,
        added=added,
        after_names=after_names,
        tool_calls=llm_meta.get("tool_calls", []) or [],
    )
    model_block = _parse_structured_summary(llm_meta.get("final", "") or "")
    destinations = set(after_names) | set(added or [])
    # Authoritative signal: extract per-delete `absorbed_into` declarations
    # from this run's tool calls. These beat both the YAML summary block and
    # the substring heuristic — the model is telling us directly, at the
    # moment of deletion, whether each archived skill was consolidated
    # (into=<umbrella>) or pruned (into="").
    absorbed_declarations = _extract_absorbed_into_declarations(
        llm_meta.get("tool_calls", []) or []
    )
    classification = _reconcile_classification(
        removed=removed,
        heuristic=heuristic,
        model_block=model_block,
        destinations=destinations,
        absorbed_declarations=absorbed_declarations,
    )
    consolidated = classification["consolidated"]
    pruned = classification["pruned"]

    # Rewrite cron job skill references. When the curator consolidates
    # skill X into umbrella Y, any cron job that lists X fails to load
    # it at run time — the scheduler skips it and the job runs without
    # the instructions it was scheduled to follow. Rewriting the
    # references in-place keeps scheduled jobs working across
    # consolidation passes. Best-effort: never let a cron-module issue
    # break the curator.
    cron_rewrites: Dict[str, Any] = {"rewrites": [], "jobs_updated": 0, "jobs_scanned": 0}
    try:
        consolidated_map = {
            e["name"]: e["into"]
            for e in consolidated
            if isinstance(e, dict) and e.get("name") and e.get("into")
        }
        pruned_names = [
            e["name"] for e in pruned
            if isinstance(e, dict) and e.get("name")
        ]
        if consolidated_map or pruned_names:
            from cron.jobs import rewrite_skill_refs as _rewrite_cron_refs
            cron_rewrites = _rewrite_cron_refs(
                consolidated=consolidated_map,
                pruned=pruned_names,
            )
    except Exception as e:
        logger.debug("Curator cron skill rewrite failed: %s", e, exc_info=True)
        cron_rewrites = {
            "rewrites": [],
            "jobs_updated": 0,
            "jobs_scanned": 0,
            "error": str(e),
        }

    payload = {
        "started_at": started_at.isoformat(),
        "duration_seconds": round(elapsed_seconds, 2),
        "model": llm_meta.get("model", ""),
        "provider": llm_meta.get("provider", ""),
        "auto_transitions": auto_counts,
        "counts": {
            "before": len(before_names),
            "after": len(after_names),
            "delta": len(after_names) - len(before_names),
            "archived_this_run": len(removed),
            "added_this_run": len(added),
            "consolidated_this_run": len(consolidated),
            "pruned_this_run": len(pruned),
            "state_transitions": len(transitions),
            "cron_jobs_rewritten": int(cron_rewrites.get("jobs_updated", 0)),
            "tool_calls_total": sum(tc_counts.values()),
        },
        "tool_call_counts": tc_counts,
        "archived": removed,
        "consolidated": consolidated,
        "pruned": pruned,
        "pruned_names": [p["name"] for p in pruned],
        "added": added,
        "state_transitions": transitions,
        "cron_rewrites": cron_rewrites,
        "llm_final": llm_meta.get("final", ""),
        "llm_summary": llm_meta.get("summary", ""),
        "llm_error": llm_meta.get("error"),
        "tool_calls": llm_meta.get("tool_calls", []),
    }

    # run.json — machine-readable, full fidelity
    try:
        (run_dir / "run.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except Exception as e:
        logger.debug("Curator run.json write failed: %s", e)

    # REPORT.md — human-readable
    try:
        md = _render_report_markdown(payload)
        (run_dir / "REPORT.md").write_text(md, encoding="utf-8")
    except Exception as e:
        logger.debug("Curator REPORT.md write failed: %s", e)

    # cron_rewrites.json — only when at least one job was touched, to
    # keep run dirs uncluttered for the common no-op case.
    try:
        if int(cron_rewrites.get("jobs_updated", 0)) > 0:
            (run_dir / "cron_rewrites.json").write_text(
                json.dumps(cron_rewrites, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
    except Exception as e:
        logger.debug("Curator cron_rewrites.json write failed: %s", e)

    return run_dir


def _render_report_markdown(p: Dict[str, Any]) -> str:
    """Render the human-readable report."""
    lines: List[str] = []
    started = p.get("started_at", "")
    duration = p.get("duration_seconds", 0) or 0
    mins, secs = divmod(int(duration), 60)
    dur_label = f"{mins}m {secs}s" if mins else f"{secs}s"

    lines.append(f"# Curator run — {started}\n")
    model = p.get("model") or "(not resolved)"
    prov = p.get("provider") or "(not resolved)"
    counts = p.get("counts") or {}
    lines.append(
        f"Model: `{model}` via `{prov}`  ·  Duration: {dur_label}  ·  "
        f"Agent-created skills: {counts.get('before', 0)} → {counts.get('after', 0)} "
        f"({counts.get('delta', 0):+d})\n"
    )

    error = p.get("llm_error")
    if error:
        lines.append(f"> ⚠ LLM pass error: `{error}`\n")

    # Auto-transitions (pure, no LLM)
    auto = p.get("auto_transitions") or {}
    lines.append("## Auto-transitions (pure, no LLM)\n")
    lines.append(f"- checked: {auto.get('checked', 0)}")
    lines.append(f"- marked stale: {auto.get('marked_stale', 0)}")
    lines.append(f"- archived (no LLM, pure time-based staleness): {auto.get('archived', 0)}")
    lines.append(f"- reactivated: {auto.get('reactivated', 0)}")
    lines.append("")

    # LLM pass numbers
    tc_counts = p.get("tool_call_counts") or {}
    lines.append("## LLM consolidation pass\n")
    lines.append(f"- tool calls: **{counts.get('tool_calls_total', 0)}** "
                 f"(by name: {', '.join(f'{k}={v}' for k, v in sorted(tc_counts.items())) or 'none'})")
    lines.append(f"- consolidated into umbrellas: **{counts.get('consolidated_this_run', 0)}**")
    lines.append(f"- pruned (archived for staleness): **{counts.get('pruned_this_run', 0)}**")
    lines.append(f"- new skills this run: **{counts.get('added_this_run', 0)}**")
    lines.append(f"- state transitions (active ↔ stale ↔ archived): "
                 f"**{counts.get('state_transitions', 0)}**")
    lines.append("")

    # Consolidated list — content absorbed into an umbrella. The directory
    # on disk still lives under ~/.hermes/skills/.archive/ (every removal is
    # recoverable by design), but the "live" content for these skills
    # continues to exist inside the destination umbrella.
    consolidated = p.get("consolidated") or []
    if consolidated:
        lines.append(f"### Consolidated into umbrella skills ({len(consolidated)})\n")
        lines.append(
            "_These skills were **absorbed into another skill** during this run — "
            "their content still lives, just under a different name. "
            "The original directory was moved to `~/.hermes/skills/.archive/` for "
            "safety and can be restored via `hermes curator restore <name>` if the "
            "consolidation was wrong._\n"
        )
        SHOW = 50
        for entry in consolidated[:SHOW]:
            name = entry.get("name", "?")
            into = entry.get("into", "?")
            reason = (entry.get("reason") or "").strip()
            source = entry.get("source", "")
            line = f"- `{name}` → merged into `{into}`"
            if reason:
                line += f" — {reason}"
            if source and source.startswith("tool-call audit"):
                # The model didn't enumerate this one — surface that to the
                # user so they know why the row has no rationale.
                line += f"  _(detected via {source})_"
            lines.append(line)
            if entry.get("model_claimed_into"):
                lines.append(
                    f"  ⚠ The curator's summary named `{entry['model_claimed_into']}` "
                    "as the umbrella but that skill doesn't exist post-run; "
                    "showing the tool-call audit's finding instead."
                )
        if len(consolidated) > SHOW:
            lines.append(f"- … and {len(consolidated) - SHOW} more (see `run.json`)")
        lines.append("")

    # Pruned list — archived without consolidation. These are the
    # "stale skill pruned" cases the UI should mark clearly.
    pruned = p.get("pruned") or []
    if pruned:
        lines.append(f"### Pruned — archived for staleness ({len(pruned)})\n")
        lines.append(
            "_These skills were archived without being merged into an umbrella "
            "(e.g. stale, unused, or judged irrelevant). "
            "Directories live under `~/.hermes/skills/.archive/`. "
            "Restore any via `hermes curator restore <name>`._\n"
        )
        SHOW = 50
        for entry in pruned[:SHOW]:
            # Entries are dicts with {name, source, reason} when written via
            # the reconciler, or bare strings when an older format slipped
            # through. Handle both.
            if isinstance(entry, dict):
                name = entry.get("name", "?")
                reason = (entry.get("reason") or "").strip()
                line = f"- `{name}`"
                if reason:
                    line += f" — {reason}"
                lines.append(line)
            else:
                lines.append(f"- `{entry}`")
        if len(pruned) > SHOW:
            lines.append(f"- … and {len(pruned) - SHOW} more (see `run.json`)")
        lines.append("")

    # Added list
    added = p.get("added") or []
    if added:
        lines.append(f"### New skills this run ({len(added)})\n")
        lines.append("_Usually these are new class-level umbrellas created via `skill_manage action=create`._\n")
        for n in added:
            lines.append(f"- `{n}`")
        lines.append("")

    # State transitions
    trans = p.get("state_transitions") or []
    if trans:
        lines.append(f"### State transitions ({len(trans)})\n")
        for t in trans:
            lines.append(f"- `{t.get('name')}`: {t.get('from')} → {t.get('to')}")
        lines.append("")

    # Cron job rewrites — show which scheduled jobs had their skill
    # references updated so users can audit that the auto-rewrite did
    # the right thing. Only present when at least one job changed.
    cron_rw = p.get("cron_rewrites") or {}
    cron_rewrites_list = cron_rw.get("rewrites") or []
    if cron_rewrites_list:
        lines.append(f"### Cron job skill references rewritten ({len(cron_rewrites_list)})\n")
        lines.append(
            "_Cron jobs that referenced a consolidated or pruned skill were "
            "updated in-place so they keep loading the right instructions "
            "on their next run. See `cron_rewrites.json` for the full record._\n"
        )
        SHOW = 25
        for entry in cron_rewrites_list[:SHOW]:
            job_name = entry.get("job_name") or entry.get("job_id") or "?"
            before = entry.get("before") or []
            after = entry.get("after") or []
            mapped = entry.get("mapped") or {}
            dropped = entry.get("dropped") or []
            lines.append(
                f"- `{job_name}`: `{', '.join(before)}` → `{', '.join(after) or '(none)'}`"
            )
            for old, new in mapped.items():
                lines.append(f"    - `{old}` → `{new}` (consolidated)")
            for name in dropped:
                lines.append(f"    - `{name}` dropped (pruned)")
        if len(cron_rewrites_list) > SHOW:
            lines.append(
                f"- … and {len(cron_rewrites_list) - SHOW} more "
                "(see `cron_rewrites.json`)"
            )
        lines.append("")

    # Full LLM final response
    final = (p.get("llm_final") or "").strip()
    if final:
        lines.append("## LLM final summary\n")
        lines.append(final)
        lines.append("")
    elif not error:
        llm_sum = p.get("llm_summary") or ""
        if llm_sum:
            lines.append("## LLM summary\n")
            lines.append(llm_sum)
            lines.append("")

    # Recovery footer
    lines.append("## Recovery\n")
    lines.append("- Restore an archived skill: `hermes curator restore <name>`")
    lines.append("- All archives live under `~/.hermes/skills/.archive/` and are recoverable by `mv`")
    lines.append("- See `run.json` in this directory for the full machine-readable record.")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Orchestrator — spawn a forked AIAgent for the LLM review pass
# ---------------------------------------------------------------------------

def _render_candidate_list() -> str:
    """Human/agent-readable list of mutable agent-created skills with usage stats."""
    rows = skill_usage.agent_created_report()
    if not rows:
        return "No agent-created skills to review."
    policy = _curator_policy()
    included: List[Dict[str, Any]] = []
    excluded: List[str] = []
    for r in rows:
        name = str(r.get("name") or "")
        path = _skill_path_for_name(name)
        reasons = _protected_reasons(name, path, policy)
        blocked: List[str] = []
        if r.get("pinned"):
            blocked.append("pinned")
        if reasons:
            blocked.extend(reasons)
        if _matches_policy(name, policy["denylist"]):
            blocked.append("denylisted")
        if not policy["allowlist"]:
            blocked.append("no-allowlist-configured")
        elif not _matches_policy(name, policy["allowlist"]):
            blocked.append("not-allowlisted")
        if blocked:
            excluded.append(f"- {name} excluded={','.join(blocked)}")
            continue
        included.append(r)
    if not included:
        lines = ["No mutable agent-created skills to review."]
        if excluded:
            lines.append("Excluded skills:")
            lines.extend(excluded)
        return "\n".join(lines)
    lines = [f"Mutable agent-created skills ({len(included)}):\n"]
    for r in included:
        lines.append(
            f"- {r['name']}  "
            f"state={r['state']}  "
            f"pinned={'yes' if r.get('pinned') else 'no'}  "
            f"activity={r.get('activity_count', 0)}  "
            f"use={r.get('use_count', 0)}  "
            f"view={r.get('view_count', 0)}  "
            f"patches={r.get('patch_count', 0)}  "
            f"last_activity={r.get('last_activity_at') or 'never'}"
        )
    if excluded:
        lines.append("\nExcluded skills (not mutable):")
        lines.extend(excluded)
    return "\n".join(lines)


def run_curator_review(
    on_summary: Optional[Callable[[str], None]] = None,
    synchronous: bool = False,
    dry_run: bool = False,
    consolidate: Optional[bool] = None,
) -> Dict[str, Any]:
    """Execute a single Curator review pass as a safe dry-run plan.

    Phase 2 safety invariant: this entry point never mutates skills and does
    not run an LLM write pass. It generates a human-reviewable approval plan,
    records it in state, and returns. Mutations require an explicit
    ``hermes curator apply --plan ... --action-id ...`` invocation. The
    ``synchronous`` and ``dry_run`` parameters are accepted for API
    compatibility with upstream callers but do not change the no-mutation
    behavior.    """
    if consolidate is None:
        consolidate = get_consolidate()
    start = datetime.now(timezone.utc)
    plan = generate_dry_run_plan(now=start)
    approval_path = write_dry_run_plan(plan)
    counts = {
        "marked_stale": 0,
        "archived": 0,
        "reactivated": 0,
        "checked": len(plan.get("candidates") or []),
        "skipped": len(plan.get("skipped_blocked_actions") or []),
        "approval_required": len(plan.get("proposed_actions") or []),
    }
    auto_summary = f"dry-run only; approval file: {approval_path}"

    state = load_state()
    state["last_run_at"] = start.isoformat()
    state["run_count"] = int(state.get("run_count", 0)) + 1
    state["last_run_duration_seconds"] = (datetime.now(timezone.utc) - start).total_seconds()
    state["last_run_summary"] = f"auto: {auto_summary}; llm: skipped (approval required)"
    state["last_approval_path"] = str(approval_path)
    state["last_report_path"] = str(approval_path)
    save_state(state)

    final_summary = state["last_run_summary"]
    if on_summary:
        try:
            on_summary(f"curator: {final_summary}")
        except Exception:
            pass
    return {
        "started_at": start.isoformat(),
        "auto_transitions": counts,
        "summary_so_far": auto_summary,
        "approval_path": str(approval_path),
    }

def _resolve_review_runtime(cfg: Dict[str, Any]) -> _ReviewRuntimeBinding:
    """Resolve provider/model and per-slot credentials for the curator review fork.

    Same precedence as `_resolve_review_model()`. Non-empty ``api_key`` /
    ``base_url`` from the active slot are returned as explicit overrides so
    ``resolve_runtime_provider`` does not silently reuse the main chat
    credential chain for a routed auxiliary model.
    """
    _main = cfg.get("model", {}) if isinstance(cfg.get("model"), dict) else {}
    _main_provider = _main.get("provider") or "auto"
    _main_model = _main.get("default") or _main.get("model") or ""

    # 1. Canonical aux task slot
    _aux = cfg.get("auxiliary", {}) if isinstance(cfg.get("auxiliary"), dict) else {}
    _cur_task = _aux.get("curator", {}) if isinstance(_aux.get("curator"), dict) else {}
    _task_provider = (_cur_task.get("provider") or "").strip() or None
    _task_model = (_cur_task.get("model") or "").strip() or None
    if _task_provider and _task_provider != "auto" and _task_model:
        return _ReviewRuntimeBinding(
            _task_provider,
            _task_model,
            _strip_aux_credential(_cur_task.get("api_key")),
            _strip_aux_credential(_cur_task.get("base_url")),
        )

    # 2. Legacy curator.auxiliary.{provider,model} (deprecated, pre-unification)
    _cur = cfg.get("curator", {}) if isinstance(cfg.get("curator"), dict) else {}
    _legacy = _cur.get("auxiliary", {}) if isinstance(_cur.get("auxiliary"), dict) else {}
    _legacy_provider = _legacy.get("provider") or None
    _legacy_model = _legacy.get("model") or None
    if _legacy_provider and _legacy_model:
        logger.info(
            "curator: using deprecated curator.auxiliary.{provider,model} "
            "config — please migrate to auxiliary.curator.{provider,model}"
        )
        return _ReviewRuntimeBinding(
            str(_legacy_provider),
            str(_legacy_model),
            _strip_aux_credential(_legacy.get("api_key")),
            _strip_aux_credential(_legacy.get("base_url")),
        )

    # 3. Fall through to the main chat model
    return _ReviewRuntimeBinding(_main_provider, _main_model, None, None)


def _resolve_review_model(cfg: Dict[str, Any]) -> tuple[str, str]:
    """Pick (provider, model) for the curator review fork.

    Curator is a regular auxiliary task slot — ``auxiliary.curator.{provider,model}``
    — so it participates in the canonical aux-model plumbing (``hermes model`` →
    auxiliary picker, the dashboard Models tab, ``auxiliary.curator.{timeout,
    base_url,api_key,extra_body}``). ``provider: "auto"`` with an empty model
    means "use the main chat model" — same default as every other aux task.

    Legacy fallback: users who configured ``curator.auxiliary.{provider,model}``
    under the previous one-off schema still work. Precedence:
      1. ``auxiliary.curator.{provider,model}`` when both are set non-auto
      2. Legacy ``curator.auxiliary.{provider,model}`` when both are set
      3. Main ``model.{provider,default/model}`` pair
    """
    b = _resolve_review_runtime(cfg)
    return b.provider, b.model


def _run_llm_review(prompt: str) -> Dict[str, Any]:
    """Spawn an AIAgent fork to run the curator review prompt.

    Returns a dict with:
      - final: full (untruncated) final response from the reviewer
      - summary: short summary suitable for state file (240-char cap)
      - model, provider: what the fork actually ran on
      - tool_calls: list of {name, arguments} for every tool call made during
        the pass (arguments may be truncated for readability)
      - error: set if the pass failed mid-run; final/summary may still be empty

    Never raises; callers get a structured failure instead.
    """
    import contextlib
    result_meta: Dict[str, Any] = {
        "final": "",
        "summary": "",
        "model": "",
        "provider": "",
        "tool_calls": [],
        "error": None,
    }
    try:
        from run_agent import AIAgent
    except Exception as e:
        result_meta["error"] = f"AIAgent import failed: {e}"
        result_meta["summary"] = result_meta["error"]
        return result_meta

    # Resolve provider + model the same way the CLI does, so the curator
    # fork inherits the user's active main config rather than falling
    # through to an empty provider/model pair (which sends HTTP 400
    # "No models provided"). AIAgent() without explicit provider/model
    # arguments hits an auto-resolution path that fails for OAuth-only
    # providers and for pool-backed credentials.
    #
    # `_resolve_review_runtime()` honors `auxiliary.curator.{provider,model,...}`
    # (canonical aux-task slot, wired through `hermes model` → auxiliary
    # picker and the dashboard Models tab), with a legacy fallback to
    # `curator.auxiliary.{provider,model,...}`. See docs/user-guide/features/curator.md.
    _api_key = None
    _base_url = None
    _api_mode = None
    _resolved_provider = None
    _model_name = ""
    try:
        from hermes_cli.config import load_config
        from hermes_cli.runtime_provider import resolve_runtime_provider
        _cfg = load_config()
        _binding = _resolve_review_runtime(_cfg)
        _provider, _model_name = _binding.provider, _binding.model
        _rp = resolve_runtime_provider(
            requested=_provider,
            target_model=_model_name,
            explicit_api_key=_binding.explicit_api_key,
            explicit_base_url=_binding.explicit_base_url,
        )
        _api_key = _rp.get("api_key")
        _base_url = _rp.get("base_url")
        _api_mode = _rp.get("api_mode")
        _resolved_provider = _rp.get("provider") or _provider
    except Exception as e:
        logger.debug("Curator provider resolution failed: %s", e, exc_info=True)

    result_meta["model"] = _model_name
    result_meta["provider"] = _resolved_provider or ""

    review_agent = None
    try:
        review_agent = AIAgent(
            model=_model_name,
            provider=_resolved_provider,
            api_key=_api_key,
            base_url=_base_url,
            api_mode=_api_mode,
            # Keep the background curator bounded; large consolidations should
            # be split across reviewed/approved runs, not granted an unlimited
            # tool loop.
            max_iterations=get_review_max_iterations(),
            enabled_toolsets=[],
            disabled_toolsets=["terminal", "skills"],
            quiet_mode=True,
            platform="curator",
            skip_context_files=True,
            skip_memory=True,
        )
        # Disable recursive nudges — the curator must never spawn its own review.
        review_agent._memory_nudge_interval = 0
        review_agent._skill_nudge_interval = 0

        # Redirect the forked agent's stdout/stderr to /dev/null while it
        # runs so its tool-call chatter doesn't pollute the foreground
        # terminal. The background-thread runner also hides it; this
        # belt-and-suspenders path matters when a caller invokes
        # run_curator_review(synchronous=True) from the CLI.
        with open(os.devnull, "w", encoding="utf-8") as _devnull, \
             contextlib.redirect_stdout(_devnull), \
             contextlib.redirect_stderr(_devnull):
            conv_result = review_agent.run_conversation(user_message=prompt)

        final = ""
        if isinstance(conv_result, dict):
            final = str(conv_result.get("final_response") or "").strip()
        result_meta["final"] = final
        result_meta["summary"] = (final[:240] + "…") if len(final) > 240 else (final or "no change")

        # Collect tool calls for the report. Walk the forked agent's
        # session messages and extract every tool_call made during the
        # pass. Truncate argument payloads so a giant skill_manage create
        # doesn't blow up the report.
        _calls: List[Dict[str, Any]] = []
        for msg in getattr(review_agent, "_session_messages", []) or []:
            if not isinstance(msg, dict):
                continue
            tcs = msg.get("tool_calls") or []
            for tc in tcs:
                if not isinstance(tc, dict):
                    continue
                fn = tc.get("function") or {}
                name = fn.get("name") or ""
                args_raw = fn.get("arguments") or ""
                if isinstance(args_raw, str) and len(args_raw) > 400:
                    args_raw = args_raw[:400] + "…"
                _calls.append({"name": name, "arguments": args_raw})
        result_meta["tool_calls"] = _calls
    except Exception as e:
        result_meta["error"] = f"error: {e}"
        result_meta["summary"] = result_meta["error"]
    finally:
        if review_agent is not None:
            try:
                review_agent.close()
            except Exception:
                pass
    return result_meta


# ---------------------------------------------------------------------------
# Public entrypoint for the session-start hook
# ---------------------------------------------------------------------------

def maybe_run_curator(
    *,
    idle_for_seconds: Optional[float] = None,
    on_summary: Optional[Callable[[str], None]] = None,
) -> Optional[Dict[str, Any]]:
    """Best-effort: run a curator pass if all gates pass. Returns the result
    dict if a pass was started, else None. Never raises."""
    try:
        if not should_run_now():
            return None
        # Idle gating: fail closed when idleness is unknown and an idle window
        # is configured. CLI/gateway startup must not pass fake infinity.
        min_idle_s = get_min_idle_hours() * 3600.0
        if idle_for_seconds is None:
            if min_idle_s > 0:
                return None
        elif idle_for_seconds < min_idle_s:
            return None
        return run_curator_review(on_summary=on_summary)
    except Exception as e:
        logger.debug("maybe_run_curator failed: %s", e, exc_info=True)
        return None

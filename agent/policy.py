"""Central deterministic policy layer for Hermes side-effect boundaries.

This module is intentionally small and dependency-light.  It gives terminal,
gateway, file, cron, delegation, and plugin/MCP paths a shared request/decision
shape before a fuller policy-as-code engine is introduced.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

logger = logging.getLogger(__name__)

POLICY_VERSION = "hermes-policy-v1"

ACTION_CLASSES: tuple[str, ...] = (
    "safe_read",
    "low_risk_write",
    "sensitive",
    "service_control",
    "destructive",
    "break_glass",
)
AUDIT_LEVELS: tuple[str, ...] = ("none", "normal", "high", "critical")
SENSITIVE_OR_HIGHER = frozenset({"sensitive", "service_control", "destructive", "break_glass"})
MODEL_ORIGINS = frozenset({"model", "assistant", "agent", "subagent", "cron", "internal", "bot"})


@dataclass(frozen=True)
class PolicySubject:
    """Who or what is requesting an action."""

    origin: str = "unknown"
    platform: str | None = None
    chat_id: str | int | None = None
    thread_id: str | int | None = None
    user_id: str | int | None = None
    session_key: str | None = None
    profile: str | None = None


@dataclass(frozen=True)
class PolicyAction:
    """The operation being authorized."""

    name: str
    action_class: str
    resource_type: str
    side_effects: tuple[str, ...] = ()


@dataclass(frozen=True)
class PolicyResource:
    """The target of the operation."""

    id: str
    type: str


@dataclass(frozen=True)
class PolicyRequest:
    """Canonical policy input for Hermes execution boundaries."""

    subject: PolicySubject
    action: PolicyAction
    resource: PolicyResource
    context: Mapping[str, Any] = field(default_factory=dict)
    allowed_platforms: tuple[str, ...] = ("*",)
    requires_direct_user: bool = False
    requires_confirmation: bool = False
    requires_typed_confirmation: bool = False
    disallow_model_origin: bool = False
    audit_level: str = "none"


@dataclass(frozen=True)
class PolicyDecision:
    """Canonical policy output for Hermes enforcement points."""

    allow: bool
    risk: str
    reason: str
    audit_level: str = "none"
    requires_confirmation: bool = False
    requires_typed_confirmation: bool = False
    confirmation_phrase: str | None = None
    requires_step_up: bool = False
    requires_human_approval: bool = False
    ttl_seconds: int | None = None
    fail_closed: bool = True
    policy_version: str = POLICY_VERSION


@dataclass(frozen=True)
class PolicyGrant:
    """A scoped, expiring human approval grant for one policy action."""

    grant_id: str
    subject: PolicySubject
    action_name: str
    action_class: str
    resource_id: str
    resource_type: str
    scope: str = "exact"
    created_at: float = field(default_factory=time.time)
    expires_at: float = 0.0
    max_uses: int = 1
    uses: int = 0
    issued_by: str = "user"
    correlation_id: str | None = None


def _is_missing(value: Any) -> bool:
    return value is None or value == ""


def _model_originated(origin: str | None) -> bool:
    return (origin or "").lower() in MODEL_ORIGINS


def _subject_value_matches(grant_value: Any, request_value: Any) -> bool:
    return _is_missing(grant_value) or grant_value == request_value


def create_policy_grant(
    request: PolicyRequest,
    *,
    ttl_seconds: int,
    max_uses: int = 1,
    scope: str = "exact",
    issued_by: str = "user",
    correlation_id: str | None = None,
    now: float | None = None,
) -> PolicyGrant:
    """Create a scoped approval grant for an exact policy request.

    Service-control actions can only receive exact one-use grants.  This keeps
    `/approve session`, permanent allowlists, or other broad scopes from ever
    becoming blanket service-control approval.
    """
    if ttl_seconds <= 0:
        raise ValueError("ttl_seconds must be positive")
    if max_uses <= 0:
        raise ValueError("max_uses must be positive")
    if scope not in {"exact", "session", "workspace"}:
        raise ValueError("unknown grant scope")
    if request.action.action_class == "service_control" and (scope != "exact" or max_uses != 1):
        raise ValueError("service-control grants must be exact and one-use")
    created = time.time() if now is None else now
    return PolicyGrant(
        grant_id=str(uuid.uuid4()),
        subject=request.subject,
        action_name=request.action.name,
        action_class=request.action.action_class,
        resource_id=request.resource.id,
        resource_type=request.resource.type,
        scope=scope,
        created_at=created,
        expires_at=created + ttl_seconds,
        max_uses=max_uses,
        issued_by=issued_by,
        correlation_id=correlation_id,
    )


def policy_grant_matches(grant: PolicyGrant, request: PolicyRequest, *, now: float | None = None) -> bool:
    """Return True when an approval grant covers exactly this request."""
    current = time.time() if now is None else now
    if current > grant.expires_at:
        return False
    if grant.uses >= grant.max_uses:
        return False
    if grant.action_class == "service_control" and (grant.scope != "exact" or grant.max_uses != 1):
        return False
    if grant.action_class != request.action.action_class:
        return False
    if grant.resource_type != request.resource.type:
        return False
    if grant.scope in {"exact", "session"}:
        if grant.action_name != request.action.name or grant.resource_id != request.resource.id:
            return False
    elif grant.scope == "workspace":
        if not str(request.resource.id).startswith(str(grant.resource_id)):
            return False
    else:
        return False
    return (
        _subject_value_matches(grant.subject.platform, request.subject.platform)
        and _subject_value_matches(grant.subject.chat_id, request.subject.chat_id)
        and _subject_value_matches(grant.subject.thread_id, request.subject.thread_id)
        and _subject_value_matches(grant.subject.user_id, request.subject.user_id)
        and _subject_value_matches(grant.subject.session_key, request.subject.session_key)
        and _subject_value_matches(grant.subject.profile, request.subject.profile)
    )


def consume_policy_grant(grant: PolicyGrant, request: PolicyRequest, *, now: float | None = None) -> PolicyGrant | None:
    """Return an updated grant with one use consumed, or None if it does not match."""
    if not policy_grant_matches(grant, request, now=now):
        return None
    return replace(grant, uses=grant.uses + 1)


def authorize_with_grant(request: PolicyRequest, grant: PolicyGrant | None, *, now: float | None = None) -> PolicyDecision:
    """Authorize a request only when both policy and a scoped grant allow it."""
    decision = authorize_action(request)
    if not decision.allow:
        return decision
    if grant is None:
        return _deny(request, "missing approval grant")
    if not policy_grant_matches(grant, request, now=now):
        return _deny(request, "approval grant does not match request")
    return replace(decision, reason="allowed by scoped approval grant")


def _deny(request: PolicyRequest, reason: str) -> PolicyDecision:
    return PolicyDecision(
        allow=False,
        risk=request.action.action_class or "unknown",
        reason=reason,
        audit_level=request.audit_level if request.audit_level in AUDIT_LEVELS else "critical",
        requires_confirmation=request.requires_confirmation,
        requires_typed_confirmation=request.requires_typed_confirmation,
        fail_closed=True,
    )


def authorize_action(request: PolicyRequest) -> PolicyDecision:
    """Evaluate a deterministic deny-by-default policy decision.

    Unknown classes, malformed requests, missing metadata, platform mismatch,
    and model-originated sensitive operations fail closed.  Confirmation state
    remains local to the caller; this function declares whether it is required.
    """
    try:
        action_class = request.action.action_class
        if action_class not in ACTION_CLASSES:
            return _deny(request, "unknown action class")
        if request.audit_level not in AUDIT_LEVELS:
            return _deny(request, "unknown audit level")
        if _is_missing(request.action.name):
            return _deny(request, "missing action name")
        if _is_missing(request.action.resource_type):
            return _deny(request, "missing resource type")
        if action_class in SENSITIVE_OR_HIGHER:
            if request.subject is None or request.action is None or request.resource is None:
                return _deny(request, "missing policy subject/action/resource")
            if _is_missing(request.resource.id) or _is_missing(request.resource.type):
                return _deny(request, "missing sensitive resource")
            if _is_missing(request.subject.origin):
                return _deny(request, "missing subject origin")

        platform = request.subject.platform or ""
        if "*" not in request.allowed_platforms and platform not in request.allowed_platforms:
            return _deny(request, f"platform {platform or 'unknown'} not allowed")

        origin = request.subject.origin
        model_originated = _model_originated(origin)
        if request.requires_direct_user and origin != "user":
            return _deny(request, "direct user-originated text is required")
        if request.disallow_model_origin and model_originated:
            return _deny(request, "model-originated invocation is not allowed")

        return PolicyDecision(
            allow=True,
            risk=action_class,
            reason="allowed",
            audit_level=request.audit_level,
            requires_confirmation=request.requires_confirmation,
            requires_typed_confirmation=request.requires_typed_confirmation,
            confirmation_phrase=request.context.get("confirmation_phrase"),
            ttl_seconds=request.context.get("ttl_seconds"),
            fail_closed=True,
        )
    except Exception as exc:
        logger.warning("Policy evaluation failed closed: %s", exc)
        try:
            risk = request.action.action_class or "unknown"
            audit_level = request.audit_level if request.audit_level in AUDIT_LEVELS else "critical"
        except Exception:
            risk = "unknown"
            audit_level = "critical"
        return PolicyDecision(False, risk, "policy evaluation failed", audit_level=audit_level, fail_closed=True)


def audit_policy_decision(
    request: PolicyRequest,
    decision: PolicyDecision,
    *,
    hermes_home: Path | None = None,
    extra: Mapping[str, Any] | None = None,
) -> bool:
    """Append a guardrail audit JSONL record.

    Returns False on write failure.  Callers executing critical actions should
    deny execution when this returns False.
    """
    if decision.audit_level == "none":
        return True
    try:
        if hermes_home is None:
            from hermes_constants import get_hermes_home

            hermes_home = get_hermes_home()
        log_dir = Path(hermes_home) / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "policy_version": decision.policy_version,
            "subject": asdict(request.subject),
            "action": asdict(request.action),
            "resource": asdict(request.resource),
            "context": dict(request.context),
            "decision": asdict(decision),
        }
        if extra:
            record["extra"] = dict(extra)
        with (log_dir / "guardrails-audit.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True, default=str) + "\n")
        return True
    except Exception as exc:
        logger.error("Failed to write guardrail audit log: %s", exc)
        return False


def policy_tool_error(decision: PolicyDecision) -> str:
    """Human-readable denial message for tool responses."""
    return f"⛔ Policy denied action: {decision.reason}"

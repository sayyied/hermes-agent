"""Telegram bot-to-bot envelope parsing and loop guards.

This module intentionally implements only the inbound safety gate.  It never
sends suppression/status messages; a rejected bot-origin message is suppressed
by returning a non-dispatch decision to the caller.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping


_ALLOWED_ACTIONS = frozenset({"allow", "drop", "quarantine", "notify_only"})
_ALLOWED_TYPES = frozenset({"request", "reply", "notify", "handoff"})
_HEADER = "Hermes-B2B v1"


@dataclass(frozen=True)
class BotToBotEnvelope:
    """Parsed Hermes-B2B v1 envelope."""

    id: str
    root: str
    from_key: str
    to_key: str
    type: str
    depth: int
    ttl: int
    trace: tuple[str, ...]
    requires_reply: bool
    created_at: datetime
    expires_at: datetime
    payload: str = ""


@dataclass(frozen=True)
class BotToBotPolicy:
    """Normalized Telegram bot-to-bot policy from platform extra config."""

    enabled: bool = False
    autonomous_replies_enabled: bool = False
    default_policy: str = "notify_only"
    require_envelope: bool = True
    unknown_bot_policy: str = "quarantine"
    max_depth: int = 3
    max_chain_messages: int = 8
    max_chain_seconds: int = 120
    pair_rate_limit_seconds: float = 5.0
    profile_key: str = "default"
    trusted_bots: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_extra(cls, extra: Mapping[str, Any] | None) -> "BotToBotPolicy":
        raw = (extra or {}).get("bot_to_bot", {}) if isinstance(extra, Mapping) else {}
        if not isinstance(raw, Mapping):
            raw = {}
        default_policy = _coerce_action(raw.get("default_policy"), "notify_only")
        unknown_policy = _coerce_action(raw.get("unknown_bot_policy"), "quarantine")
        trusted = raw.get("trusted_bots", {})
        if not isinstance(trusted, Mapping):
            trusted = {}
        return cls(
            enabled=_coerce_bool(raw.get("enabled"), False),
            autonomous_replies_enabled=_coerce_bool(
                raw.get("autonomous_replies_enabled"), False
            ),
            default_policy=default_policy,
            require_envelope=_coerce_bool(raw.get("require_envelope"), True),
            unknown_bot_policy=unknown_policy,
            max_depth=_coerce_int(raw.get("max_depth"), 3, minimum=0),
            max_chain_messages=_coerce_int(raw.get("max_chain_messages"), 8, minimum=1),
            max_chain_seconds=_coerce_int(raw.get("max_chain_seconds"), 120, minimum=1),
            pair_rate_limit_seconds=float(
                _coerce_int(raw.get("pair_rate_limit_seconds"), 5, minimum=0)
            ),
            profile_key=str(
                raw.get("profile")
                or raw.get("profile_key")
                or os.getenv("HERMES_PROFILE")
                or "default"
            ).strip().lower(),
            trusted_bots=trusted,
        )


def _coerce_bool(value: Any, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _coerce_int(value: Any, default: int, *, minimum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(parsed, minimum)


def _coerce_action(value: Any, default: str) -> str:
    action = str(value or default).strip().lower()
    return action if action in _ALLOWED_ACTIONS - {"allow"} else default


@dataclass(frozen=True)
class BotToBotDecision:
    """Result of evaluating a bot-origin Telegram message."""

    action: str
    reason: str
    envelope: BotToBotEnvelope | None = None

    @property
    def should_dispatch(self) -> bool:
        return self.action == "allow"


def _normalize_username(value: Any) -> str:
    username = str(value or "").strip().lower()
    if username and not username.startswith("@"):
        username = f"@{username}"
    return username


def _find_trusted_bot(policy: BotToBotPolicy, username: str | None, bot_id: str | None):
    normalized_username = _normalize_username(username)
    normalized_id = str(bot_id or "").strip()
    for key, entry in policy.trusted_bots.items():
        if not isinstance(entry, Mapping):
            continue
        entry_username = _normalize_username(entry.get("username"))
        entry_id = str(entry.get("id") or entry.get("bot_id") or "").strip()
        if normalized_username and entry_username == normalized_username:
            return str(key), entry
        if normalized_id and entry_id and entry_id == normalized_id:
            return str(key), entry
    return None, None


def parse_b2b_envelope(text: str) -> BotToBotEnvelope:
    """Parse a visible ``Hermes-B2B v1`` envelope.

    Raises ``ValueError`` for missing, malformed, or semantically invalid
    envelopes.  Payload text after the required ``Payload:`` separator is
    returned but not interpreted here.
    """
    lines = (text or "").splitlines()
    if not lines or lines[0].strip() != _HEADER:
        raise ValueError("missing_envelope")

    fields: dict[str, str] = {}
    payload_lines: list[str] = []
    in_payload = False
    for line in lines[1:]:
        if not in_payload and line.strip() == "Payload:":
            in_payload = True
            continue
        if in_payload:
            payload_lines.append(line)
            continue
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError("malformed_envelope_line")
        key, value = line.split(":", 1)
        fields[key.strip().lower()] = value.strip()

    required = {
        "id",
        "root",
        "from",
        "to",
        "type",
        "depth",
        "ttl",
        "trace",
        "requires_reply",
        "created_at",
        "expires_at",
    }
    missing = sorted(required - fields.keys())
    if missing:
        raise ValueError("missing_envelope_fields")

    msg_type = fields["type"].lower()
    if msg_type not in _ALLOWED_TYPES:
        raise ValueError("unknown_message_type")

    try:
        depth = int(fields["depth"])
        ttl = int(fields["ttl"])
    except ValueError as exc:
        raise ValueError("invalid_depth_or_ttl") from exc

    trace = tuple(part.strip().lower() for part in fields["trace"].split(",") if part.strip())
    requires_reply = fields["requires_reply"].lower() in {"1", "true", "yes"}

    return BotToBotEnvelope(
        id=fields["id"],
        root=fields["root"],
        from_key=fields["from"].lower(),
        to_key=fields["to"].lower(),
        type=msg_type,
        depth=depth,
        ttl=ttl,
        trace=trace,
        requires_reply=requires_reply,
        created_at=_parse_iso_utc(fields["created_at"]),
        expires_at=_parse_iso_utc(fields["expires_at"]),
        payload="\n".join(payload_lines).strip(),
    )


def _parse_iso_utc(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


class BotToBotLoopGuard:
    """In-memory dedupe, lifetime, chain-count, trace, and rate guard."""

    def __init__(self, *, now_fn=None):
        self._seen_ids: set[str] = set()
        self._root_first_seen: dict[str, float] = {}
        self._root_counts: dict[str, int] = {}
        self._pair_last_seen: dict[tuple[str, str], float] = {}
        self._now_fn = now_fn or time.time

    def evaluate(
        self,
        *,
        text: str,
        source_username: str | None,
        source_bot_id: str | None,
        policy: BotToBotPolicy,
    ) -> BotToBotDecision:
        if not policy.enabled:
            return BotToBotDecision("drop", "bot_to_bot_disabled")

        trusted_key, trusted_entry = _find_trusted_bot(
            policy, source_username, source_bot_id
        )
        if not trusted_entry:
            return BotToBotDecision(policy.unknown_bot_policy, "unknown_bot")
        if not _coerce_bool(trusted_entry.get("allow_inbound"), True):
            return BotToBotDecision("quarantine", "trusted_bot_inbound_disallowed")

        envelope = None
        if policy.require_envelope:
            try:
                envelope = parse_b2b_envelope(text)
            except ValueError as exc:
                return BotToBotDecision("quarantine", str(exc))
        else:
            return BotToBotDecision(policy.default_policy, "envelope_not_required")

        if envelope.from_key != str(trusted_entry.get("profile") or trusted_key).lower():
            return BotToBotDecision("quarantine", "envelope_sender_mismatch", envelope)
        if envelope.to_key != policy.profile_key:
            return BotToBotDecision("quarantine", "envelope_wrong_recipient", envelope)
        if envelope.id in self._seen_ids:
            return BotToBotDecision("drop", "duplicate_message_id", envelope)
        now = self._now_fn()
        now_dt = datetime.fromtimestamp(now, tz=timezone.utc)
        if envelope.expires_at <= now_dt:
            return BotToBotDecision("drop", "expired_message", envelope)
        if (now_dt - envelope.created_at).total_seconds() > policy.max_chain_seconds:
            return BotToBotDecision("drop", "root_lifetime_exceeded", envelope)
        if envelope.depth > policy.max_depth:
            return BotToBotDecision("drop", "max_depth_exceeded", envelope)
        if envelope.ttl <= 0 and envelope.requires_reply:
            return BotToBotDecision("drop", "ttl_exhausted", envelope)
        if policy.profile_key in envelope.trace:
            return BotToBotDecision("drop", "self_in_trace", envelope)

        root_first_seen = self._root_first_seen.get(envelope.root)
        if root_first_seen is not None and now - root_first_seen > policy.max_chain_seconds:
            return BotToBotDecision("drop", "root_lifetime_exceeded", envelope)
        root_count = self._root_counts.get(envelope.root, 0)
        if root_count >= policy.max_chain_messages:
            return BotToBotDecision("drop", "max_chain_messages_exceeded", envelope)

        pair = (envelope.from_key, envelope.to_key)
        pair_last_seen = self._pair_last_seen.get(pair)
        if pair_last_seen is not None and now - pair_last_seen < policy.pair_rate_limit_seconds:
            return BotToBotDecision("drop", "pair_rate_limited", envelope)

        self._seen_ids.add(envelope.id)
        self._root_first_seen.setdefault(envelope.root, now)
        self._root_counts[envelope.root] = root_count + 1
        self._pair_last_seen[pair] = now

        if not policy.autonomous_replies_enabled:
            return BotToBotDecision("notify_only", "autonomous_replies_disabled", envelope)
        return BotToBotDecision("allow", "accepted", envelope)

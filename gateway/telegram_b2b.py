"""Telegram bot-to-bot envelope parsing, loop guards, and safe replies.

This module owns the safe autonomous reply contract. It never sends suppression
or status messages; rejected bot-origin messages are suppressed by returning a
non-dispatch decision, and outbound replies must pass the wrapper policy checks.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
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
    envelope_type: str = "hermes_bot_to_bot_v1"
    from_bot_username: str | None = None
    to_bot_username: str | None = None
    trace_id: str | None = None
    parent_trace_id: str | None = None
    purpose: str = "consultation"
    reply_to: str | None = None
    payload_hash: str | None = None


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
    state_path: str | None = None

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
        profile_key = str(
            raw.get("profile")
            or raw.get("profile_key")
            or os.getenv("HERMES_PROFILE")
            or "default"
        ).strip().lower()
        configured_state_path = raw.get("state_path")
        if configured_state_path is False or configured_state_path == "":
            state_path = None
        elif configured_state_path:
            state_path = str(configured_state_path)
        else:
            hermes_home = Path(os.getenv("HERMES_HOME", "~/.hermes")).expanduser()
            state_path = str(hermes_home / "state" / f"telegram_b2b_{profile_key}.json")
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
            profile_key=profile_key,
            trusted_bots=trusted,
            state_path=state_path,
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
    if "envelope" in fields:
        return _parse_json_b2b_envelope(fields["envelope"], payload_lines)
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
        trace_id=fields["id"],
        parent_trace_id=None if fields["root"] == fields["id"] else fields["root"],
    )


def _payload_hash(body: str) -> str:
    return "sha256:" + hashlib.sha256((body or "").encode("utf-8")).hexdigest()


def _parse_json_b2b_envelope(raw_json: str, payload_lines: list[str]) -> BotToBotEnvelope:
    """Parse the rich JSON-envelope form used by operator/CLI B2B sends."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError("malformed_envelope_json") from exc
    if not isinstance(data, Mapping):
        raise ValueError("malformed_envelope_json")
    if str(data.get("envelope_type") or "").strip() != "hermes_bot_to_bot_v1":
        raise ValueError("unknown_envelope_type")

    body_from_payload = "\n".join(payload_lines).strip()
    body = body_from_payload or str(data.get("body") or "")
    required = {
        "from_profile",
        "to_profile",
        "trace_id",
        "depth",
        "created_at",
        "purpose",
        "requires_reply",
        "payload_hash",
    }
    missing = sorted(k for k in required if data.get(k) in (None, ""))
    if missing or not (data.get("ttl_seconds") is not None or data.get("expires_at")):
        raise ValueError("missing_envelope_fields")

    expected_hash = str(data.get("payload_hash") or "").strip()
    if expected_hash and expected_hash != _payload_hash(body):
        raise ValueError("payload_hash_mismatch")

    created_at = _parse_iso_utc(str(data["created_at"]))
    if data.get("expires_at"):
        expires_at = _parse_iso_utc(str(data["expires_at"]))
    else:
        expires_at = created_at + timedelta(seconds=_coerce_int(data.get("ttl_seconds"), 120, minimum=1))
    ttl_seconds = int(max((expires_at - created_at).total_seconds(), 0))
    trace_id = str(data["trace_id"]).strip()
    parent_trace_id = data.get("parent_trace_id")
    from_profile = str(data["from_profile"]).strip().lower()
    to_profile = str(data["to_profile"]).strip().lower()
    trace_raw = data.get("trace")
    if isinstance(trace_raw, (list, tuple)):
        trace = tuple(str(x).strip().lower() for x in trace_raw if str(x).strip())
    else:
        trace = (from_profile,)

    return BotToBotEnvelope(
        id=trace_id,
        root=str(parent_trace_id or trace_id),
        from_key=from_profile,
        to_key=to_profile,
        type=str(data.get("message_type") or data.get("type") or "request").strip().lower(),
        depth=_coerce_int(data.get("depth"), 0, minimum=0),
        ttl=ttl_seconds,
        trace=trace,
        requires_reply=_coerce_bool(data.get("requires_reply"), False),
        created_at=created_at,
        expires_at=expires_at,
        payload=body,
        from_bot_username=_normalize_username(data.get("from_bot_username")),
        to_bot_username=_normalize_username(data.get("to_bot_username")),
        trace_id=trace_id,
        parent_trace_id=str(parent_trace_id) if parent_trace_id else None,
        purpose=str(data.get("purpose") or "consultation"),
        reply_to=str(data.get("reply_to")) if data.get("reply_to") else None,
        payload_hash=expected_hash,
    )


def _parse_iso_utc(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)



@dataclass(frozen=True)
class BotToBotOutbound:
    """Prepared autonomous Telegram bot-to-bot outbound message."""

    target_key: str
    target_username: str
    envelope: BotToBotEnvelope
    text: str


def build_b2b_request(
    *,
    target_key: str,
    payload: str,
    policy: BotToBotPolicy,
    purpose: str = "consultation",
    requires_reply: bool = False,
    from_bot_username: str | None = None,
    parent_trace_id: str | None = None,
    reply_to: str | None = None,
    ttl_seconds: int | None = None,
    now_fn=None,
    id_fn=None,
) -> BotToBotOutbound:
    """Build an operator-directed B2B request envelope for CLI sends."""
    if not policy.enabled:
        raise ValueError("bot_to_bot_disabled")
    clean_payload = (payload or "").strip()
    if not _is_relayable_payload(clean_payload):
        raise ValueError("empty_or_status_payload")
    trusted_key, trusted_entry = find_trusted_outbound_bot(policy, target_key)
    if not trusted_entry:
        raise ValueError("unknown_outbound_bot")
    if not _coerce_bool(trusted_entry.get("allow_outbound"), False):
        raise ValueError("trusted_bot_outbound_disallowed")
    target_username = _normalize_username(trusted_entry.get("username"))
    target_profile = str(trusted_entry.get("profile") or trusted_key).strip().lower()
    if not target_username:
        raise ValueError("trusted_bot_missing_username")
    from_username = _normalize_username(from_bot_username)
    if not from_username:
        raise ValueError("missing_from_bot_username")

    now = (now_fn or (lambda: datetime.now(timezone.utc)))()
    now_dt = datetime.fromtimestamp(float(now), tz=timezone.utc) if isinstance(now, (int, float)) else now.astimezone(timezone.utc)
    ttl = _coerce_int(ttl_seconds, policy.max_chain_seconds, minimum=1)
    trace_id = str((id_fn or (lambda: uuid.uuid4().hex))())
    envelope = BotToBotEnvelope(
        id=trace_id,
        root=str(parent_trace_id or trace_id),
        from_key=policy.profile_key,
        to_key=target_profile,
        type="request",
        depth=0,
        ttl=ttl,
        trace=(policy.profile_key,),
        requires_reply=bool(requires_reply),
        created_at=now_dt,
        expires_at=now_dt + timedelta(seconds=ttl),
        payload=clean_payload,
        from_bot_username=from_username,
        to_bot_username=target_username,
        trace_id=trace_id,
        parent_trace_id=str(parent_trace_id) if parent_trace_id else None,
        purpose=(purpose or "consultation").strip() or "consultation",
        reply_to=reply_to,
        payload_hash=_payload_hash(clean_payload),
    )
    return BotToBotOutbound(
        target_key=target_profile,
        target_username=target_username,
        envelope=envelope,
        text=serialize_b2b_envelope(envelope),
    )


def serialize_b2b_envelope(envelope: BotToBotEnvelope, payload: str | None = None) -> str:
    """Serialize a visible Hermes-B2B v1 envelope plus payload."""
    body = envelope.payload if payload is None else payload
    if envelope.from_bot_username or envelope.to_bot_username or envelope.payload_hash:
        data = {
            "envelope_type": envelope.envelope_type,
            "from_profile": envelope.from_key,
            "from_bot_username": envelope.from_bot_username,
            "to_profile": envelope.to_key,
            "to_bot_username": envelope.to_bot_username,
            "trace_id": envelope.trace_id or envelope.id,
            "parent_trace_id": envelope.parent_trace_id,
            "message_type": envelope.type,
            "depth": envelope.depth,
            "ttl_seconds": envelope.ttl,
            "trace": list(envelope.trace),
            "expires_at": envelope.expires_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "created_at": envelope.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "purpose": envelope.purpose,
            "requires_reply": envelope.requires_reply,
            "reply_to": envelope.reply_to,
            "payload_hash": envelope.payload_hash or _payload_hash(body),
            "body": body.strip(),
        }
        return "\n".join(
            [
                _HEADER,
                "envelope: " + json.dumps(data, sort_keys=True, separators=(",", ":")),
                "",
                "Payload:",
                body.strip(),
            ]
        )
    trace = ",".join(envelope.trace)
    requires_reply = "true" if envelope.requires_reply else "false"
    created = envelope.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    expires = envelope.expires_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return "\n".join(
        [
            _HEADER,
            f"id: {envelope.id}",
            f"root: {envelope.root}",
            f"from: {envelope.from_key}",
            f"to: {envelope.to_key}",
            f"type: {envelope.type}",
            f"depth: {envelope.depth}",
            f"ttl: {envelope.ttl}",
            f"trace: {trace}",
            f"requires_reply: {requires_reply}",
            f"created_at: {created}",
            f"expires_at: {expires}",
            "",
            "Payload:",
            body.strip(),
        ]
    )


def find_trusted_outbound_bot(policy: BotToBotPolicy, target_key: str):
    """Return (key, entry) for an outbound trusted target by key or profile."""
    normalized_target = str(target_key or "").strip().lower()
    for key, entry in policy.trusted_bots.items():
        if not isinstance(entry, Mapping):
            continue
        entry_profile = str(entry.get("profile") or key).strip().lower()
        if normalized_target in {str(key).strip().lower(), entry_profile}:
            return str(key), entry
    return None, None


def build_b2b_reply(
    *,
    inbound: BotToBotEnvelope,
    target_key: str,
    payload: str,
    policy: BotToBotPolicy,
    now_fn=None,
    id_fn=None,
) -> BotToBotOutbound:
    """Build a policy-checked autonomous reply envelope.

    This is the only supported autonomous reply construction path. It refuses
    non-replies, exhausted TTL/depth, untrusted outbound targets, and empty or
    status-like payloads so loop suppression never becomes a visible message.
    """
    if not policy.enabled:
        raise ValueError("bot_to_bot_disabled")
    if not policy.autonomous_replies_enabled:
        raise ValueError("autonomous_replies_disabled")
    if not inbound.requires_reply:
        raise ValueError("reply_not_requested")
    if inbound.ttl <= 0:
        raise ValueError("ttl_exhausted")
    next_depth = inbound.depth + 1
    if next_depth > policy.max_depth:
        raise ValueError("max_depth_exceeded")
    if policy.profile_key in inbound.trace:
        raise ValueError("self_in_trace")
    clean_payload = (payload or "").strip()
    if not _is_relayable_payload(clean_payload):
        raise ValueError("empty_or_status_payload")

    trusted_key, trusted_entry = find_trusted_outbound_bot(policy, target_key)
    if not trusted_entry:
        raise ValueError("unknown_outbound_bot")
    if not _coerce_bool(trusted_entry.get("allow_outbound"), False):
        raise ValueError("trusted_bot_outbound_disallowed")
    target_username = _normalize_username(trusted_entry.get("username"))
    if not target_username:
        raise ValueError("trusted_bot_missing_username")

    now = (now_fn or (lambda: datetime.now(timezone.utc)))()
    if isinstance(now, (int, float)):
        now_dt = datetime.fromtimestamp(float(now), tz=timezone.utc)
    else:
        now_dt = now.astimezone(timezone.utc)
    expires_at = min(
        now_dt + timedelta(seconds=policy.max_chain_seconds),
        inbound.expires_at,
    )
    target_profile = str(trusted_entry.get("profile") or trusted_key).strip().lower()
    reply_trace_id = str((id_fn or (lambda: uuid.uuid4().hex))())
    envelope = BotToBotEnvelope(
        id=reply_trace_id,
        root=inbound.root,
        from_key=policy.profile_key,
        to_key=target_profile,
        type="reply",
        depth=next_depth,
        ttl=inbound.ttl - 1,
        trace=(*inbound.trace, policy.profile_key),
        requires_reply=False,
        created_at=now_dt,
        expires_at=expires_at,
        payload=clean_payload,
        from_bot_username=inbound.to_bot_username,
        to_bot_username=target_username,
        trace_id=reply_trace_id,
        parent_trace_id=inbound.root,
        purpose=inbound.purpose,
        reply_to=inbound.trace_id or inbound.id,
        payload_hash=_payload_hash(clean_payload),
    )
    return BotToBotOutbound(
        target_key=target_profile,
        target_username=target_username,
        envelope=envelope,
        text=serialize_b2b_envelope(envelope),
    )


def _is_relayable_payload(payload: str) -> bool:
    if not payload or not payload.strip("\u200b\u200c\u200d\ufeff\ufeff "):
        return False
    normalized = " ".join(payload.lower().split())
    forbidden = {
        "no response needed",
        "going silent",
        "go silent",
        "silent",
        "suppressed",
        "status",
        "heartbeat",
        "♥",
        "❤️",
    }
    return normalized not in forbidden


def record_b2b_receiver_proof_event(
    *,
    envelope: BotToBotEnvelope | None,
    receiver_profile: str,
    source: str = "telegram_gateway_dispatch",
    now_fn=None,
) -> None:
    """Append a minimal receiver-owned B2B acceptance proof event.

    The file is intentionally profile-local: a profile gateway running with
    ``HERMES_HOME=~/.hermes/profiles/<profile>`` writes under that receiver's
    state directory. The event carries only trace/profile/source/timestamp and
    no prompt body, config, token, or local path.
    """
    if envelope is None:
        return
    trace_id = str(envelope.trace_id or envelope.id or "").strip()
    profile = str(receiver_profile or envelope.to_key or "").strip().lower()
    if not trace_id or not profile:
        return
    try:
        now = (now_fn or (lambda: datetime.now(timezone.utc)))()
        now_dt = datetime.fromtimestamp(float(now), tz=timezone.utc) if isinstance(now, (int, float)) else now.astimezone(timezone.utc)
        event = {
            "schema": "hermes_b2b_receiver_proof_v1",
            "proof": "accepted",
            "trace_id": trace_id,
            "receiver_profile": profile,
            "source": str(source or "telegram_gateway_dispatch"),
            "timestamp": now_dt.isoformat().replace("+00:00", "Z"),
        }
        home = Path(os.getenv("HERMES_HOME", "~/.hermes")).expanduser()
        path = home / "state" / "b2b_receiver_proofs.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
    except Exception:
        return


class BotToBotLoopGuard:
    """Bounded dedupe, lifetime, chain-count, trace, and rate guard."""

    def __init__(self, *, now_fn=None, state_path: str | None = None):
        self._seen_ids: dict[str, float] = {}
        self._root_first_seen: dict[str, float] = {}
        self._root_counts: dict[str, int] = {}
        self._pair_last_seen: dict[tuple[str, str], float] = {}
        self._now_fn = now_fn or time.time
        self._state_path = Path(state_path).expanduser() if state_path else None
        self._load_state()

    def _load_state(self) -> None:
        if not self._state_path or not self._state_path.exists():
            return
        try:
            raw = json.loads(self._state_path.read_text(encoding="utf-8"))
            self._seen_ids = {str(k): float(v) for k, v in raw.get("seen_ids", {}).items()}
            self._root_first_seen = {str(k): float(v) for k, v in raw.get("root_first_seen", {}).items()}
            self._root_counts = {str(k): int(v) for k, v in raw.get("root_counts", {}).items()}
            self._pair_last_seen = {
                tuple(str(k).split("\0", 1)): float(v)
                for k, v in raw.get("pair_last_seen", {}).items()
                if "\0" in str(k)
            }
        except Exception:
            self._seen_ids = {}
            self._root_first_seen = {}
            self._root_counts = {}
            self._pair_last_seen = {}

    def _save_state(self) -> None:
        if not self._state_path:
            return
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "seen_ids": self._seen_ids,
            "root_first_seen": self._root_first_seen,
            "root_counts": self._root_counts,
            "pair_last_seen": {"\0".join(k): v for k, v in self._pair_last_seen.items()},
        }
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{self._state_path.name}.",
            suffix=".tmp",
            dir=str(self._state_path.parent),
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, sort_keys=True)
            os.replace(tmp_name, self._state_path)
        finally:
            try:
                os.unlink(tmp_name)
            except FileNotFoundError:
                pass

    def _prune(self, policy: BotToBotPolicy, now: float) -> None:
        horizon = max(policy.max_chain_seconds * 2, 60)
        self._seen_ids = {k: v for k, v in self._seen_ids.items() if now - v <= horizon}
        live_roots = {k for k, v in self._root_first_seen.items() if now - v <= horizon}
        self._root_first_seen = {k: v for k, v in self._root_first_seen.items() if k in live_roots}
        self._root_counts = {k: v for k, v in self._root_counts.items() if k in live_roots}
        self._pair_last_seen = {k: v for k, v in self._pair_last_seen.items() if now - v <= horizon}

    def record_outbound(self, envelope: BotToBotEnvelope, policy: BotToBotPolicy) -> None:
        """Reserve outbound envelope state before/around sending."""
        now = self._now_fn()
        self._prune(policy, now)
        self._seen_ids[envelope.id] = now
        self._root_first_seen.setdefault(envelope.root, now)
        self._root_counts[envelope.root] = self._root_counts.get(envelope.root, 0) + 1
        self._pair_last_seen[(envelope.from_key, envelope.to_key)] = now
        self._save_state()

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
        if envelope.from_bot_username and envelope.from_bot_username != _normalize_username(source_username):
            return BotToBotDecision("quarantine", "envelope_sender_bot_mismatch", envelope)
        if envelope.to_key != policy.profile_key:
            return BotToBotDecision("quarantine", "envelope_wrong_recipient", envelope)
        now = self._now_fn()
        self._prune(policy, now)
        if envelope.id in self._seen_ids:
            return BotToBotDecision("drop", "duplicate_message_id", envelope)
        now_dt = datetime.fromtimestamp(now, tz=timezone.utc)
        if envelope.expires_at <= now_dt:
            return BotToBotDecision("drop", "expired_message", envelope)
        if (now_dt - envelope.created_at).total_seconds() > policy.max_chain_seconds:
            return BotToBotDecision("drop", "root_lifetime_exceeded", envelope)
        if envelope.depth > policy.max_depth:
            return BotToBotDecision("drop", "max_depth_exceeded", envelope)
        if envelope.ttl <= 0 and envelope.requires_reply:
            return BotToBotDecision("drop", "ttl_exhausted", envelope)
        if policy.profile_key in envelope.trace and envelope.type != "reply":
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

        self._seen_ids[envelope.id] = now
        self._root_first_seen.setdefault(envelope.root, now)
        self._root_counts[envelope.root] = root_count + 1
        self._pair_last_seen[pair] = now
        self._save_state()

        if not policy.autonomous_replies_enabled:
            return BotToBotDecision("notify_only", "autonomous_replies_disabled", envelope)
        return BotToBotDecision("allow", "accepted", envelope)

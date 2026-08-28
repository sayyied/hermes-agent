"""CLI subcommand: ``hermes send`` — pipe text from shell scripts to any
configured messaging platform (Telegram, Discord, Slack, Signal, SMS, etc.).

This is a thin wrapper around ``tools.send_message_tool.send_message_tool``
that exposes its functionality as a standalone CLI entry point so ops
scripts, cron jobs, CI hooks, and monitoring daemons can reuse the gateway's
already-configured credentials without having to reimplement each platform's
REST API client.

Design notes:

* No LLM, no agent loop — the subcommand just resolves arguments, reads the
  message body, calls the shared tool function, and prints/returns the
  result. It is intentionally fast, cheap, and side-effect-only.
* For platforms that send via bot token (Telegram, Discord, Slack, Signal,
  SMS, WhatsApp-CloudAPI, …) no running gateway is required. The tool
  talks directly to each platform's REST endpoint. For platforms that rely
  on a persistent adapter connection (plugin platforms, Matrix in some
  modes, …) a live gateway is needed; the underlying tool surfaces that
  error to the caller.
* Exit codes follow the classic Unix convention:
    0 — delivery (or list) succeeded
    1 — delivery failed at the platform level
    2 — usage / argument / config error (argparse already uses 2)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


_USAGE_EXIT = 2
_FAILURE_EXIT = 1
_SUCCESS_EXIT = 0


def _read_message_body(
    positional: Optional[str],
    file_path: Optional[str],
) -> Optional[str]:
    """Resolve the message body from (in order):

    1. An explicit positional message argument.
    2. ``--file PATH`` or ``--file -`` (where ``-`` means stdin).
    3. Piped stdin when it is not attached to a TTY.

    Returns ``None`` when nothing is available — callers must treat that as
    a usage error.
    """
    if positional:
        return positional

    if file_path:
        if file_path == "-":
            return sys.stdin.read()
        try:
            return Path(file_path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(
                f"hermes send: {file_path} is not a text file. --file reads the "
                "message *body* (logs, reports, markdown).\n"
                "To send an image/document/audio file as a native attachment, "
                "reference it with MEDIA: in the message text instead:\n"
                f'  hermes send --to telegram "MEDIA:{file_path}"\n'
                f'  hermes send --to telegram "optional caption MEDIA:{file_path}"\n'
                "Add [[as_document]] to deliver an image as an uncompressed file:\n"
                f'  hermes send --to telegram "[[as_document]] MEDIA:{file_path}"',
                file=sys.stderr,
            )
            sys.exit(_USAGE_EXIT)
        except OSError as exc:
            print(f"hermes send: cannot read {file_path}: {exc}", file=sys.stderr)
            sys.exit(_USAGE_EXIT)

    # Piped input: only consume stdin when it is not a TTY. Reading from a
    # TTY would block the user in a half-broken "type your message" state,
    # which is a poor default for an ops CLI.
    if not sys.stdin.isatty():
        data = sys.stdin.read()
        if data:
            return data

    return None


def _resolve_target(arg_to: Optional[str]) -> Optional[str]:
    """Return a cleaned ``--to`` value, or ``None`` when nothing is set."""
    if arg_to and arg_to.strip():
        return arg_to.strip()
    return None


def _telegram_b2b_extra_from_config() -> dict:
    """Return Telegram bot_to_bot extra from the active profile config."""
    try:
        from gateway.config import Platform, load_gateway_config

        config = load_gateway_config()
        pconfig = config.platforms.get(Platform.TELEGRAM)
        extra = getattr(pconfig, "extra", {}) if pconfig else {}
        return dict(extra or {})
    except Exception:
        return {}


def _infer_from_bot_username(from_profile: str, to_profile: str) -> str | None:
    """Infer sender bot username from the target profile's trust config.

    The sender's own active config lists outbound targets, not necessarily its
    own username. The receiving profile config must already trust the sender for
    B2B dispatch, so it is the safest local source for ``from_bot_username``.
    """
    try:
        from hermes_cli.config import get_hermes_home
        import yaml  # type: ignore[import-not-found]

        home = get_hermes_home()
        target_cfg = home / "profiles" / to_profile / "config.yaml"
        if not target_cfg.exists():
            return None
        cfg = yaml.safe_load(target_cfg.read_text(encoding="utf-8")) or {}
        raw = (((cfg.get("gateway") or {}).get("platforms") or {}).get("telegram") or {}).get("extra") or {}
        b2b = raw.get("bot_to_bot") or {}
        trusted = b2b.get("trusted_bots") or {}
        entry = trusted.get(from_profile) or trusted.get(from_profile.lower())
        if isinstance(entry, dict):
            username = str(entry.get("username") or "").strip()
            return username or None
    except Exception:
        return None
    return None


def _wrap_b2b_message(args: argparse.Namespace, target: str, message: str) -> tuple[str, str, dict]:
    """Wrap a ``hermes send`` body in a Telegram B2B envelope."""
    from gateway.telegram_b2b import BotToBotPolicy, build_b2b_request

    to_profile = (getattr(args, "to_profile", None) or "").strip().lower()
    if not to_profile:
        if target.startswith("telegram:@"):
            to_profile = target.split(":@", 1)[1].rsplit("_bot", 1)[0].split("_", 1)[0].lower()
        else:
            raise ValueError("--to-profile is required with --b2b-envelope unless --to is telegram:@bot")
    from_profile = (getattr(args, "from_profile", None) or "sayeeda").strip().lower()
    extra = _telegram_b2b_extra_from_config()
    policy = BotToBotPolicy.from_extra(extra)
    if policy.profile_key != from_profile:
        # Preserve active config as source of truth, but make the mismatch loud.
        from_profile = policy.profile_key
    from_bot_username = getattr(args, "from_bot_username", None) or _infer_from_bot_username(from_profile, to_profile)
    outbound = build_b2b_request(
        target_key=to_profile,
        payload=message,
        policy=policy,
        purpose=getattr(args, "purpose", None) or "consultation",
        requires_reply=bool(getattr(args, "requires_reply", False)),
        from_bot_username=from_bot_username,
        ttl_seconds=getattr(args, "ttl_seconds", None),
        parent_trace_id=getattr(args, "parent_trace_id", None),
        reply_to=getattr(args, "reply_to", None),
    )
    wrapped_target = f"telegram:{outbound.target_username}"
    meta = {
        "envelope_trace_id": outbound.envelope.trace_id or outbound.envelope.id,
        "target_profile": outbound.target_key,
        "target_bot": outbound.target_username,
        "from_profile": from_profile,
        "from_bot_username": from_bot_username,
        "purpose": outbound.envelope.purpose,
        "processing_proof": "unknown",
        "sent_at": outbound.envelope.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "expires_at": outbound.envelope.expires_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "request_payload_hash": outbound.envelope.payload_hash,
        "warning": "Transport send only; verify receiver gateway accepted and dispatched this trace before treating it as council consultation proof.",
    }
    return wrapped_target, outbound.text, meta


def _poll_b2b_reply(
    *,
    trace_id: str,
    from_profile: str,
    timeout_seconds: float,
    since: float,
    poll_interval: float = 1.0,
) -> dict | None:
    """Wait for a B2B reply envelope rooted at ``trace_id`` in state.db.

    ``hermes send`` is transport-only, but B2B replies come back through the
    sender gateway as ordinary Telegram sessions. Poll the active profile's
    session DB so operator scripts can collect the real reply without falling
    back to profile-scoped CLI consultations.
    """
    if not trace_id or timeout_seconds <= 0:
        return None

    from hermes_cli.config import get_hermes_home
    from gateway.telegram_b2b import parse_b2b_envelope

    deadline = time.time() + timeout_seconds
    db_path = get_hermes_home() / "state.db"
    if not db_path.exists():
        return None

    query = (
        "SELECT m.id AS message_id, m.session_id, m.content, m.timestamp "
        "FROM messages m JOIN sessions s ON s.id = m.session_id "
        "WHERE m.role = 'user' AND m.timestamp >= ? "
        "AND m.content LIKE ? "
        "ORDER BY m.timestamp ASC"
    )
    like = f"%{trace_id}%"
    while time.time() <= deadline:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2)
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, (since - 2.0, like)).fetchall()
            conn.close()
        except sqlite3.Error:
            rows = []
        for row in rows:
            content = row["content"] or ""
            try:
                envelope = parse_b2b_envelope(content)
            except ValueError:
                continue
            if envelope.root != trace_id or envelope.type != "reply":
                continue
            if envelope.to_key != from_profile:
                continue
            return {
                "session_id": row["session_id"],
                "message_id": row["message_id"],
                "reply_trace_id": envelope.trace_id or envelope.id,
                "root_trace_id": envelope.root,
                "from_profile": envelope.from_key,
                "to_profile": envelope.to_key,
                "payload": envelope.payload,
                "payload_hash": envelope.payload_hash,
            }
        time.sleep(max(poll_interval, 0.1))
    return None



def _safe_profile_key(profile: str) -> str | None:
    key = str(profile or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,63}", key):
        return None
    if ".." in key or "/" in key or "\\" in key:
        return None
    return key


def _sha256_line(line: str) -> str:
    return "sha256:" + hashlib.sha256((line or "").encode("utf-8", "replace")).hexdigest()


def _extract_timestamp(text: str) -> str | None:
    match = re.search(r"\d{4}-\d{2}-\d{2}[T ][0-9:.+-]+Z?", text or "")
    return match.group(0) if match else None


_B2B_RECEIVER_LOG_MARKERS = (
    "B2B_RECEIVER_PROOF",
    "Accepted Telegram B2B envelope for agent dispatch",
)


def _receiver_evidence_result(profile_key: str, evidence: dict) -> dict:
    return {
        "receiver_processing_proof": "accepted",
        "receiver_profile": profile_key,
        "receiver_evidence": evidence,
    }


def _receiver_log_line_has_acceptance_proof(line: str, trace: str, profile_key: str) -> bool:
    if trace not in line:
        return False
    if not any(marker in line for marker in _B2B_RECEIVER_LOG_MARKERS):
        return False
    if "B2B_RECEIVER_PROOF" in line:
        return re.search(r"\btrace_id=" + re.escape(trace) + r"\b", line) is not None
    # Backwards-compatible with the existing sanitized gateway acceptance log.
    if "Accepted Telegram B2B envelope for agent dispatch" in line:
        if re.search(r"\btrace_id=" + re.escape(trace) + r"\b", line) is None:
            return False
        recipient_match = re.search(r"\bto=([a-z0-9_.-]+)\b", line)
        return not recipient_match or recipient_match.group(1).lower() == profile_key
    return False


def _receiver_evidence_from_state_row(content: str, trace: str, profile_key: str) -> bool:
    if trace not in (content or ""):
        return False
    try:
        from gateway.telegram_b2b import parse_b2b_envelope

        envelope = parse_b2b_envelope(content or "")
    except ValueError:
        return False
    if envelope.to_key != profile_key:
        return False
    return trace in {envelope.trace_id, envelope.id, envelope.root, envelope.parent_trace_id}


def _lookup_b2b_receiver_proof(trace_id: str, to_profile: str) -> dict:
    """Look for sanitized local receiver acceptance proof for a B2B trace.

    ``accepted`` is reserved for receiver-owned proof under the local receiver
    profile home. Sender-side replies, arbitrary log mentions, and unrelated
    state rows are deliberately insufficient.
    """
    base = {
        "receiver_processing_proof": "not_checked",
        "receiver_profile": str(to_profile or "").strip().lower() or None,
    }
    trace = str(trace_id or "").strip()
    profile_key = _safe_profile_key(to_profile)
    if not trace or not profile_key:
        return base
    base["receiver_profile"] = profile_key
    try:
        from hermes_cli.config import get_hermes_home
        home = get_hermes_home().expanduser().resolve()
    except Exception:
        return base
    profiles_root = (home / "profiles").resolve()
    profile_dir = (profiles_root / profile_key).resolve()
    try:
        profile_dir.relative_to(profiles_root)
    except ValueError:
        return base
    if not profile_dir.exists() or not profile_dir.is_dir():
        return base

    evidence_base = {"trace_id": trace}

    event_candidates = [
        profile_dir / "state" / "b2b_receiver_proofs.jsonl",
        profile_dir / "logs" / "b2b_receiver_proofs.jsonl",
    ]
    for event_path in event_candidates:
        try:
            if not event_path.exists() or not event_path.is_file():
                continue
            with event_path.open("r", encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()[-5000:]
            for line in lines:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("trace_id") != trace:
                    continue
                if _safe_profile_key(str(event.get("receiver_profile") or "")) != profile_key:
                    continue
                if event.get("proof") not in {"accepted", "dispatch_accepted"}:
                    continue
                evidence = dict(evidence_base)
                evidence["source"] = "state_db"
                if event.get("timestamp"):
                    evidence["timestamp"] = str(event["timestamp"])
                return _receiver_evidence_result(profile_key, evidence)
        except OSError:
            continue

    log_candidates = [
        profile_dir / "logs" / "gateway.log",
        profile_dir / "gateway.log",
        profile_dir / "logs" / "telegram.log",
    ]
    for log_path in log_candidates:
        try:
            if not log_path.exists() or not log_path.is_file():
                continue
            with log_path.open("r", encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()[-5000:]
            for line in lines:
                if _receiver_log_line_has_acceptance_proof(line, trace, profile_key):
                    evidence = dict(evidence_base)
                    evidence.update({"source": "gateway_log", "line_hash": _sha256_line(line.rstrip("\n"))})
                    ts = _extract_timestamp(line)
                    if ts:
                        evidence["timestamp"] = ts
                    return _receiver_evidence_result(profile_key, evidence)
        except OSError:
            continue

    db_candidates = [profile_dir / "state.db", profile_dir / "sessions" / "state.db"]
    for db_path in db_candidates:
        try:
            if not db_path.exists() or not db_path.is_file():
                continue
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2)
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT m.timestamp, m.content FROM messages m WHERE m.content LIKE ? ORDER BY m.timestamp ASC LIMIT 25",
                (f"%{trace}%",),
            ).fetchall()
            conn.close()
            for row in rows:
                if not _receiver_evidence_from_state_row(row["content"] or "", trace, profile_key):
                    continue
                evidence = dict(evidence_base)
                evidence["source"] = "state_db"
                try:
                    evidence["timestamp"] = datetime.fromtimestamp(float(row["timestamp"]), tz=timezone.utc).isoformat().replace("+00:00", "Z")
                except Exception:
                    pass
                return _receiver_evidence_result(profile_key, evidence)
        except sqlite3.Error:
            continue
        except OSError:
            continue

    return {"receiver_processing_proof": "missing", "receiver_profile": profile_key, "receiver_evidence": evidence_base}


def _redact_b2b_value(value: Any) -> Any:
    """Recursively keep the consultation ledger free of obvious secrets."""
    secret_keys = {"token", "api_key", "apikey", "authorization", "password", "secret", "credential", "env"}
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            if any(part in str(key).lower() for part in secret_keys):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = _redact_b2b_value(item)
        return redacted
    if isinstance(value, list):
        return [_redact_b2b_value(item) for item in value]
    if isinstance(value, str):
        return re.sub(r"(?i)(bot\d{4,}:[A-Za-z0-9_-]{20,}|Bearer\s+[A-Za-z0-9._-]+)", "[REDACTED]", value)
    return value


def _record_b2b_consultation(entry: dict) -> None:
    """Append one redacted consultation entry to ~/.hermes/state/b2b_consultations.jsonl."""
    try:
        from hermes_cli.config import get_hermes_home
        ledger_path = get_hermes_home() / "state" / "b2b_consultations.jsonl"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        clean = _redact_b2b_value(dict(entry or {}))
        clean.setdefault("schema", "hermes_b2b_consultation_v1")
        with ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(clean, sort_keys=True, separators=(",", ":")) + "\n")
    except Exception:
        return


def _build_b2b_consultation_ledger_entry(payload: dict, b2b_meta: dict, receiver_proof: dict | None) -> dict:
    reply_payload = payload.get("b2b_reply") or {}
    reply_status = "received" if payload.get("processing_proof") == "reply_received" else "timeout" if payload.get("processing_proof") == "reply_timeout" else "not_waited"
    reply: dict[str, Any] = {"status": reply_status}
    if isinstance(reply_payload, dict) and reply_status == "received":
        reply.update({
            "reply_trace_id": reply_payload.get("reply_trace_id"),
            "session_id": reply_payload.get("session_id"),
            "payload_hash": reply_payload.get("payload_hash") or ("sha256:" + hashlib.sha256(str(reply_payload.get("payload") or "").encode("utf-8")).hexdigest()),
        })
        concise = str(reply_payload.get("payload") or "").strip()
        if concise and len(concise) <= 240:
            reply["payload_concise"] = concise
    return {
        "schema": "hermes_b2b_consultation_v1",
        "trace_id": b2b_meta.get("envelope_trace_id"),
        "from_profile": b2b_meta.get("from_profile"),
        "to_profile": b2b_meta.get("target_profile"),
        "target_bot": b2b_meta.get("target_bot"),
        "purpose": b2b_meta.get("purpose") or payload.get("purpose"),
        "sent_at": b2b_meta.get("sent_at"),
        "expires_at": b2b_meta.get("expires_at"),
        "transport": {
            "status": "sent" if payload.get("transport_sent") else "error",
            "sent": bool(payload.get("transport_sent")),
            "telegram_message_id": payload.get("telegram_message_id") or payload.get("message_id"),
        },
        "receiver_processing_proof": (receiver_proof or {}).get("receiver_processing_proof", "not_checked"),
        "receiver_evidence": (receiver_proof or {}).get("receiver_evidence"),
        "reply": reply,
        "fallback": {"used": False, "reason": None, "session_id": None},
    }


def validate_b2b_fallback_marker(*, original_trace_id: str, marker_text: str, processing_proof: str | None = None, transport_error: str | None = None, receiver_error: str | None = None) -> bool:
    """Validate the explicit degraded-mode marker required for any future fallback helper."""
    trace = str(original_trace_id or "").strip()
    marker = str(marker_text or "")
    if not trace or f"FALLBACK_AFTER_B2B_TIMEOUT trace_id={trace}" not in marker:
        raise ValueError("missing_fallback_after_b2b_timeout_marker")
    if processing_proof != "reply_timeout" and not transport_error and not receiver_error:
        raise ValueError("fallback_requires_timeout_or_error")
    return True


def _emit_result(
    result_json: str,
    *,
    json_mode: bool,
    quiet: bool,
) -> int:
    """Print the tool result in the requested format and return the exit code.

    The underlying ``send_message_tool`` always returns a JSON string. We
    parse it, decide success/failure, and format accordingly.
    """
    try:
        payload = json.loads(result_json) if result_json else {}
    except json.JSONDecodeError:
        # Shouldn't happen with the shared tool, but be defensive — pass the
        # raw string through so the user can still see what went wrong.
        payload = {"error": "invalid JSON from send_message_tool", "raw": result_json}

    if json_mode:
        print(json.dumps(payload, indent=2))
    elif quiet:
        pass
    else:
        if payload.get("error"):
            print(f"hermes send: {payload['error']}", file=sys.stderr)
        elif payload.get("success"):
            note = payload.get("note")
            if note:
                print(note)
            else:
                print("sent")
        else:
            # Unknown shape — dump it so nothing is silently dropped.
            print(json.dumps(payload, indent=2))

    if payload.get("error"):
        return _FAILURE_EXIT
    if payload.get("skipped"):
        return _SUCCESS_EXIT
    if payload.get("success"):
        return _SUCCESS_EXIT
    # Unknown / unexpected — treat as failure so scripts notice.
    return _FAILURE_EXIT


def _list_targets(platform_filter: Optional[str], *, json_mode: bool) -> int:
    """Print the channel directory (all configured targets across platforms).

    Uses ``load_directory()`` for structured JSON output and
    ``format_directory_for_display()`` for the human-readable rendering that
    the send_message tool itself shows to the model — keeps the two surfaces
    identical.
    """
    try:
        from gateway.channel_directory import (
            format_directory_for_display,
            load_directory,
        )
    except Exception as exc:
        print(f"hermes send: failed to load channel directory: {exc}", file=sys.stderr)
        return _FAILURE_EXIT

    try:
        raw = load_directory()
    except Exception as exc:
        print(f"hermes send: failed to read channel directory: {exc}", file=sys.stderr)
        return _FAILURE_EXIT

    platforms = dict(raw.get("platforms") or {})

    # Merge in configured-but-undiscovered platforms so `--list` never hides
    # a working send target. The directory only contains platforms the
    # gateway has discovered channels for; a platform configured via env /
    # config.yaml that has never run channel discovery (e.g. a fresh SimpleX
    # setup used only for outbound `hermes send`) would otherwise be
    # invisible, leaving users guessing at platform names.
    try:
        from gateway.config import load_gateway_config

        gw_config = load_gateway_config()
        for plat in gw_config.get_connected_platforms():
            plat_name = getattr(plat, "value", str(plat))
            if plat_name in ("local", "api_server", "webhook"):
                continue
            platforms.setdefault(plat_name, [])
    except Exception:
        # Directory contents alone are still useful; don't fail --list over
        # a config parse problem.
        pass

    if platform_filter:
        key = platform_filter.strip().lower()
        filtered = {k: v for k, v in platforms.items() if k.lower() == key}
        if not filtered:
            print(
                f"hermes send: no targets found for platform '{platform_filter}'. "
                f"Configured: {', '.join(sorted(platforms)) or '(none)'}",
                file=sys.stderr,
            )
            return _FAILURE_EXIT
        platforms = filtered

    if json_mode:
        print(json.dumps({"platforms": platforms}, indent=2, default=str))
        return _SUCCESS_EXIT

    if not platforms:
        print("No messaging platforms configured or no channels discovered yet.")
        print("Set one up with `hermes gateway setup`, or run the gateway once so")
        print("channel discovery can populate ~/.hermes/channel_directory.json.")
        return _SUCCESS_EXIT

    # Human display — when unfiltered, reuse the shared formatter the agent
    # already sees (passing the merged view so configured-but-undiscovered
    # platforms are listed too). When filtered, build a minimal view ourselves.
    if platform_filter is None:
        print(format_directory_for_display(platforms))
        return _SUCCESS_EXIT

    for plat_name in sorted(platforms):
        channels = platforms[plat_name]
        print(f"{plat_name}:")
        if not channels:
            print("  (no channels discovered yet)")
            continue
        for ch in channels:
            name = ch.get("name", "?")
            chat_id = ch.get("id") or ch.get("chat_id") or ""
            suffix = f"  [{chat_id}]" if chat_id and chat_id != name else ""
            print(f"  {plat_name}:{name}{suffix}")
        print()

    return _SUCCESS_EXIT


def _load_hermes_env() -> None:
    """Populate ``os.environ`` from ``~/.hermes/.env`` AND bridge top-level
    ``config.yaml`` keys into the environment so the underlying gateway
    config loader sees platform credentials and home channel IDs.

    ``send_message_tool`` reads tokens and home-channel IDs via
    ``os.getenv(...)`` on each call. The gateway process does two things at
    startup that ``hermes send`` must replicate when invoked standalone:

    1. ``load_dotenv(~/.hermes/.env)`` — brings bot tokens into the env.
    2. Bridge top-level simple values from ``~/.hermes/config.yaml`` into
       ``os.environ`` (without overriding existing env vars). This is where
       ``TELEGRAM_HOME_CHANNEL`` and friends live when the user saved them
       via ``hermes config set``.

    See ``gateway/run.py`` for the canonical version of this bridge — we
    intentionally reimplement the minimum needed here so ``hermes send``
    doesn't pull in the full gateway module just to resolve a home channel.
    """
    # Step 1: dotenv
    try:
        from dotenv import load_dotenv
    except Exception:
        load_dotenv = None  # type: ignore[assignment]

    try:
        from hermes_cli.config import get_hermes_home
        home = get_hermes_home()
    except Exception:
        return

    env_path = home / ".env"
    if load_dotenv and env_path.exists():
        try:
            # utf-8-sig strips a leading UTF-8 BOM if present (PowerShell 5.1
            # Set-Content -Encoding UTF8 / Notepad) and is a no-op for
            # BOM-less UTF-8. Plain "utf-8" would keep U+FEFF on the first
            # key name and silently drop it from os.environ under its
            # canonical name.
            load_dotenv(str(env_path), override=True, encoding="utf-8-sig")
        except UnicodeDecodeError:
            try:
                # utf-8-sig can't strip a BOM once we fall back to latin-1.
                import codecs
                import io

                raw = env_path.read_bytes()
                if raw.startswith(codecs.BOM_UTF8):
                    raw = raw[len(codecs.BOM_UTF8) :]
                load_dotenv(stream=io.StringIO(raw.decode("latin-1")), override=True)
            except Exception:
                pass
        except Exception:
            pass

    # Step 2: bridge top-level config.yaml values into the environment so
    # gateway.config.load_gateway_config() sees them. Scalars only; don't
    # override values already in the env.
    import os
    config_path = home / "config.yaml"
    if not config_path.exists():
        return

    try:
        # Presence-sensitive env bridge: raw read is deliberate — only keys
        # the user actually wrote get bridged. Overlay + expansion below.
        from hermes_cli.config import read_user_config_raw
        raw = read_user_config_raw(config_path)
    except Exception:
        return

    try:
        from hermes_cli.config import _expand_env_vars
        raw = _expand_env_vars(raw)
    except Exception:
        pass

    # Managed scope: overlay administrator-pinned values before bridging to env,
    # so a managed top-level scalar wins here too. Fail-open via the helper.
    try:
        from hermes_cli import managed_scope
        raw = managed_scope.apply_managed_overlay(raw if isinstance(raw, dict) else {})
    except Exception:
        pass

    if not isinstance(raw, dict):
        return

    for key, val in raw.items():
        if not isinstance(val, (str, int, float, bool)):
            continue
        if key in os.environ:
            continue
        os.environ[key] = str(val)


def cmd_send(args: argparse.Namespace) -> None:
    """Entry point wired into the top-level argparse dispatcher."""

    # Bridge ~/.hermes/.env and ~/.hermes/config.yaml into os.environ so the
    # gateway config loader (invoked downstream by send_message_tool and by
    # the channel directory) can see platform credentials and home channels.
    _load_hermes_env()

    # --list short-circuits everything else.
    if getattr(args, "list_targets", False):
        # When `--list telegram` is used, argparse stores "telegram" in the
        # `message` positional (since list_targets takes no argument).
        platform_filter = getattr(args, "message", None)
        exit_code = _list_targets(platform_filter, json_mode=getattr(args, "json", False))
        sys.exit(exit_code)

    target = _resolve_target(getattr(args, "to", None))
    if not target:
        print(
            "hermes send: --to PLATFORM[:channel[:thread]] is required\n"
            "Examples:\n"
            "  hermes send --to telegram \"hello\"\n"
            "  hermes send --to discord:#ops --file report.md\n"
            "  hermes send --list      # list available targets",
            file=sys.stderr,
        )
        sys.exit(_USAGE_EXIT)

    message = _read_message_body(
        getattr(args, "message", None),
        getattr(args, "file", None),
    )
    if message is None or not message.strip():
        print(
            "hermes send: no message provided. Pass text as a positional "
            "argument, use --file PATH, or pipe data via stdin.",
            file=sys.stderr,
        )
        sys.exit(_USAGE_EXIT)

    # Optional: prepend a subject line. Useful for alerting scripts that
    # want a consistent header without inlining it into every call.
    subject = getattr(args, "subject", None)
    if subject:
        message = f"{subject}\n\n{message.lstrip()}"

    b2b_meta = None
    if getattr(args, "b2b_envelope", False):
        try:
            target, message, b2b_meta = _wrap_b2b_message(args, target, message)
        except ValueError as exc:
            print(f"hermes send: B2B envelope error: {exc}", file=sys.stderr)
            sys.exit(_USAGE_EXIT)

    # Import lazily so `hermes send --help` stays fast and does not pull in
    # the full tool registry / gateway config stack.
    from tools.send_message_tool import send_message_tool

    # send_message_tool auto-loads gateway config + env and routes to the
    # appropriate platform adapter (bot-token path for Telegram/Discord/Slack/
    # Signal/SMS/WhatsApp; live-adapter path for plugin platforms).
    #
    # It expects the standard tool-call dict and returns a JSON string.
    tool_args = {
        "action": "send",
        "target": target,
        "message": message,
    }

    wait_started_at = time.time()
    result = send_message_tool(tool_args)
    if b2b_meta:
        try:
            payload = json.loads(result) if result else {}
        except json.JSONDecodeError:
            payload = {"error": "invalid JSON from send_message_tool", "raw": result}
        transport_sent = bool(payload.get("success"))
        payload.update(b2b_meta)
        payload["transport_sent"] = transport_sent
        if payload.get("message_id") is not None:
            payload["telegram_message_id"] = payload.get("message_id")
        wait_reply_seconds = float(getattr(args, "wait_reply_seconds", 0) or 0)
        receiver_proof = _lookup_b2b_receiver_proof(
            str(b2b_meta.get("envelope_trace_id") or ""),
            str(b2b_meta.get("target_profile") or ""),
        )
        payload.update(receiver_proof)
        if transport_sent and wait_reply_seconds > 0:
            reply = _poll_b2b_reply(
                trace_id=str(b2b_meta.get("envelope_trace_id") or ""),
                from_profile=str(b2b_meta.get("from_profile") or ""),
                timeout_seconds=wait_reply_seconds,
                since=wait_started_at,
            )
            # Receiver proof can arrive after the transport send returns. Recheck
            # after the reply/timeout wait window so live JSON does not freeze a
            # race-created early ``missing`` classification.
            refreshed_receiver_proof = _lookup_b2b_receiver_proof(
                str(b2b_meta.get("envelope_trace_id") or ""),
                str(b2b_meta.get("target_profile") or ""),
            )
            if refreshed_receiver_proof.get("receiver_processing_proof") == "accepted":
                receiver_proof = refreshed_receiver_proof
                payload.update(receiver_proof)
            if reply:
                payload["processing_proof"] = "reply_received"
                payload["b2b_reply"] = reply
                payload.pop("warning", None)
            else:
                payload["processing_proof"] = "reply_timeout"
                payload["warning"] = "Transport sent, but no B2B reply envelope was observed in the sender session DB before the wait timeout. No fallback was run."
        _record_b2b_consultation(_build_b2b_consultation_ledger_entry(payload, b2b_meta, receiver_proof))
        result = json.dumps(payload)
    exit_code = _emit_result(
        result,
        json_mode=getattr(args, "json", False),
        quiet=getattr(args, "quiet", False),
    )
    sys.exit(exit_code)


def register_send_subparser(subparsers) -> argparse.ArgumentParser:
    """Create the ``send`` subparser and return it.

    Kept as a standalone function so the top-level parser builder can wire
    it in next to the other messaging subcommands without cluttering
    ``_parser.py`` or ``main.py``.
    """
    parser = subparsers.add_parser(
        "send",
        help="Send a message to a configured platform (scripts, cron jobs, CI).",
        description=(
            "Pipe text from any shell script to any messaging platform Hermes "
            "is already configured for. Reuses the gateway's platform "
            "credentials (~/.hermes/.env + ~/.hermes/config.yaml) — no LLM, "
            "no agent loop, no running gateway required for bot-token "
            "platforms like Telegram/Discord/Slack/Signal."
        ),
        epilog=(
            "Examples:\n"
            "  hermes send --to telegram \"deploy finished\"\n"
            "  echo \"RAM 92%\" | hermes send --to telegram:-1001234567890\n"
            "  hermes send --to discord:#ops --file /tmp/report.md\n"
            "  hermes send --to slack:#eng --subject \"[CI]\" --file build.log\n"
            "  hermes send --to telegram \"MEDIA:/tmp/chart.png\"   # send a media attachment\n"
            "  hermes send --list                  # all platforms\n"
            "  hermes send --list telegram         # filter by platform\n"
            "\n"
            "Exit codes: 0 ok, 1 delivery/backend error, 2 usage error."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-t",
        "--to",
        metavar="TARGET",
        default=None,
        help=(
            "Delivery target. Format: 'platform' (home channel), "
            "'platform:chat_id', 'platform:chat_id:thread_id', or "
            "'platform:#channel-name'. Examples: telegram, "
            "telegram:-1001234567890:17585, discord:#ops, slack:C0123ABCD, "
            "signal:+15551234567."
        ),
    )

    parser.add_argument(
        "message",
        nargs="?",
        default=None,
        help="Message text. If omitted, read from --file or stdin.",
    )

    # Legacy / convenience positional removed — use --to for clarity.

    parser.add_argument(
        "-f",
        "--file",
        metavar="PATH",
        default=None,
        help=(
            "Read message body from PATH (text only). Use '-' to force stdin. "
            "To send an image/document as an attachment, use MEDIA:<path> in "
            "the message text instead."
        ),
    )

    parser.add_argument(
        "-s",
        "--subject",
        metavar="LINE",
        default=None,
        help="Prepend a subject/header line before the message body.",
    )

    parser.add_argument(
        "-l",
        "--list",
        dest="list_targets",
        action="store_true",
        default=False,
        help="List available targets. Optional positional filter: `hermes send --list telegram`.",
    )

    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        default=False,
        help="Suppress stdout on success (exit code only).",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit raw JSON result instead of human-readable output.",
    )

    parser.add_argument(
        "--b2b-envelope",
        action="store_true",
        default=False,
        help="Wrap the message in a Hermes Telegram bot-to-bot envelope before sending.",
    )
    parser.add_argument("--from-profile", default="sayeeda", help="B2B sender profile key (default: sayeeda; active config profile_key remains authoritative).")
    parser.add_argument("--from-bot-username", default=None, help="B2B sender bot @username when it cannot be inferred from the target profile config.")
    parser.add_argument("--to-profile", default=None, help="B2B receiver profile key/alias, e.g. ada or adila.")
    parser.add_argument("--purpose", default="consultation", help="B2B purpose string recorded in the envelope.")
    parser.add_argument("--requires-reply", action="store_true", default=False, help="Mark the B2B envelope as requiring a reply.")
    parser.add_argument("--wait-reply-seconds", type=float, default=0, help="After a B2B send, wait this many seconds for a reply envelope rooted at the request trace.")
    parser.add_argument("--ttl-seconds", type=int, default=None, help="B2B envelope TTL in seconds (default: bot_to_bot.max_chain_seconds).")
    parser.add_argument("--parent-trace-id", default=None, help="Optional parent trace id for a continued B2B chain.")
    parser.add_argument("--reply-to", default=None, help="Optional reply-to reference to include in the B2B envelope.")

    parser.set_defaults(func=cmd_send)
    return parser


__all__ = ["cmd_send", "register_send_subparser"]

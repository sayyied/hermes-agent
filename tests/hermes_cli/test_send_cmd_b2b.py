from __future__ import annotations

import argparse
import sqlite3
import time
from datetime import datetime, timedelta, timezone

import yaml

from hermes_cli.send_cmd import _poll_b2b_reply, _wrap_b2b_message
from gateway.telegram_b2b import BotToBotEnvelope, parse_b2b_envelope, serialize_b2b_envelope


def test_send_cmd_wraps_file_body_in_b2b_envelope_from_profile_config(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "profiles" / "ada").mkdir(parents=True)
    root_cfg = {
        "gateway": {
            "platforms": {
                "telegram": {
                    "enabled": True,
                    "token": "dummy-token",
                    "extra": {
                        "bot_to_bot": {
                            "enabled": True,
                            "profile_key": "sayeeda",
                            "trusted_bots": {
                                "ada": {
                                    "username": "@ada_engineering_bot",
                                    "profile": "ada",
                                    "allow_outbound": True,
                                }
                            },
                        }
                    },
                }
            }
        }
    }
    ada_cfg = {
        "gateway": {
            "platforms": {
                "telegram": {
                    "extra": {
                        "bot_to_bot": {
                            "trusted_bots": {
                                "sayeeda": {
                                    "username": "@sayy_herm_bot",
                                    "profile": "sayeeda",
                                    "allow_inbound": True,
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    (home / "config.yaml").write_text(yaml.safe_dump(root_cfg), encoding="utf-8")
    (home / "profiles" / "ada" / "config.yaml").write_text(yaml.safe_dump(ada_cfg), encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))

    args = argparse.Namespace(
        to_profile="ada",
        from_profile="sayeeda",
        from_bot_username=None,
        purpose="audit",
        requires_reply=True,
        ttl_seconds=60,
        parent_trace_id=None,
        reply_to=None,
    )
    target, wrapped, meta = _wrap_b2b_message(args, "telegram:@ada_engineering_bot", "check this")

    assert target == "telegram:@ada_engineering_bot"
    env = parse_b2b_envelope(wrapped)
    assert env.from_key == "sayeeda"
    assert env.from_bot_username == "@sayy_herm_bot"
    assert env.to_key == "ada"
    assert env.purpose == "audit"
    assert env.requires_reply is True
    assert env.payload_hash and env.payload_hash.startswith("sha256:")
    assert meta["transport_sent"] if "transport_sent" in meta else True
    assert meta["processing_proof"] == "unknown"
    assert str(home) not in str(meta)


def test_poll_b2b_reply_reads_reply_envelope_from_state_db(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    db_path = home / "state.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE sessions (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            started_at REAL NOT NULL
        );
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            timestamp REAL NOT NULL
        );
        """
    )
    now = time.time()
    trace_id = "requesttrace123"
    reply = BotToBotEnvelope(
        id="replytrace456",
        root=trace_id,
        from_key="ada",
        to_key="sayeeda",
        type="reply",
        depth=1,
        ttl=60,
        trace=("sayeeda", "ada"),
        requires_reply=False,
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=60),
        payload="B2B_ACK_ADA",
        trace_id="replytrace456",
        parent_trace_id=trace_id,
    )
    conn.execute("INSERT INTO sessions(id, source, started_at) VALUES (?, ?, ?)", ("sess1", "telegram", now))
    conn.execute(
        "INSERT INTO messages(session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
        ("sess1", "user", serialize_b2b_envelope(reply), now),
    )
    conn.commit()
    conn.close()

    found = _poll_b2b_reply(
        trace_id=trace_id,
        from_profile="sayeeda",
        timeout_seconds=0.2,
        since=now - 1,
        poll_interval=0.1,
    )

    assert found == {
        "session_id": "sess1",
        "message_id": 1,
        "reply_trace_id": "replytrace456",
        "root_trace_id": trace_id,
        "from_profile": "ada",
        "to_profile": "sayeeda",
        "payload": "B2B_ACK_ADA",
        "payload_hash": None,
    }


def test_receiver_proof_lookup_uses_sanitized_gateway_log(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _lookup_b2b_receiver_proof

    home = tmp_path / "home"
    log_dir = home / "profiles" / "ada" / "logs"
    log_dir.mkdir(parents=True)
    trace_id = "trace-proof-123"
    raw_line = f"2026-06-29T12:00:00Z B2B_RECEIVER_PROOF proof=accepted source=telegram_gateway_dispatch trace_id={trace_id} receiver_profile=ada token=SHOULD_NOT_LEAK\n"
    (log_dir / "gateway.log").write_text(raw_line, encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))

    proof = _lookup_b2b_receiver_proof(trace_id, "ada")

    assert proof["receiver_processing_proof"] == "accepted"
    assert proof["receiver_profile"] == "ada"
    assert proof["receiver_evidence"]["source"] == "gateway_log"
    assert proof["receiver_evidence"]["trace_id"] == trace_id
    assert proof["receiver_evidence"]["line_hash"].startswith("sha256:")
    assert "SHOULD_NOT_LEAK" not in str(proof)
    assert str(home) not in str(proof)


def test_receiver_proof_lookup_state_db_parses_receiver_envelope(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _lookup_b2b_receiver_proof
    from gateway.telegram_b2b import BotToBotPolicy, build_b2b_request

    home = tmp_path / "home"
    profile_dir = home / "profiles" / "ada"
    profile_dir.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    db_path = profile_dir / "state.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            timestamp REAL NOT NULL
        );
        """
    )
    trace_id = "state-db-trace-accepted"
    policy = BotToBotPolicy.from_extra({"bot_to_bot": {"enabled": True, "profile": "sayeeda", "trusted_bots": {"ada": {"username": "@ada_engineering_bot", "profile": "ada", "allow_outbound": True}}}})
    outbound = build_b2b_request(
        target_key="ada",
        payload="receiver state proof",
        policy=policy,
        from_bot_username="@sayy_herm_bot",
        requires_reply=True,
        id_fn=lambda: trace_id,
    )
    now = time.time()
    conn.execute(
        "INSERT INTO messages(session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
        ("sess-ada", "user", outbound.text, now),
    )
    conn.commit()
    conn.close()

    proof = _lookup_b2b_receiver_proof(trace_id, "ada")

    assert proof["receiver_processing_proof"] == "accepted"
    assert proof["receiver_evidence"]["source"] == "state_db"
    assert proof["receiver_evidence"]["trace_id"] == trace_id
    assert str(home) not in str(proof)


def test_receiver_proof_lookup_structured_receiver_event(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _lookup_b2b_receiver_proof

    home = tmp_path / "home"
    state_dir = home / "profiles" / "ada" / "state"
    state_dir.mkdir(parents=True)
    trace_id = "structured-event-trace"
    (state_dir / "b2b_receiver_proofs.jsonl").write_text(
        '{"schema":"hermes_b2b_receiver_proof_v1","proof":"accepted","trace_id":"structured-event-trace","receiver_profile":"ada","source":"telegram_gateway_dispatch","timestamp":"2026-06-29T12:00:00Z","token":"SHOULD_NOT_LEAK"}\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("HERMES_HOME", str(home))

    proof = _lookup_b2b_receiver_proof(trace_id, "ada")

    assert proof["receiver_processing_proof"] == "accepted"
    assert proof["receiver_evidence"] == {
        "trace_id": trace_id,
        "source": "state_db",
        "timestamp": "2026-06-29T12:00:00Z",
    }
    assert "SHOULD_NOT_LEAK" not in str(proof)


def test_receiver_proof_lookup_ignores_unstructured_trace_mentions(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _lookup_b2b_receiver_proof

    home = tmp_path / "home"
    log_dir = home / "profiles" / "ada" / "logs"
    log_dir.mkdir(parents=True)
    trace_id = "trace-only-unrelated"
    (log_dir / "gateway.log").write_text(
        f"2026-06-29T12:00:00Z debug unrelated mention trace_id={trace_id} authorization=Bearer SHOULD_NOT_LEAK\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("HERMES_HOME", str(home))

    proof = _lookup_b2b_receiver_proof(trace_id, "ada")

    assert proof["receiver_processing_proof"] == "missing"
    assert "SHOULD_NOT_LEAK" not in str(proof)


def test_receiver_proof_lookup_missing_and_not_checked(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _lookup_b2b_receiver_proof

    home = tmp_path / "home"
    (home / "profiles" / "ada").mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(home))

    missing = _lookup_b2b_receiver_proof("trace-missing", "ada")
    assert missing["receiver_processing_proof"] == "missing"
    assert missing["receiver_evidence"] == {"trace_id": "trace-missing"}

    not_checked = _lookup_b2b_receiver_proof("trace-missing", "../ada")
    assert not_checked["receiver_processing_proof"] == "not_checked"


def test_consultation_ledger_writes_redacted_jsonl(tmp_path, monkeypatch):
    from hermes_cli.send_cmd import _record_b2b_consultation
    import json

    home = tmp_path / "home"
    monkeypatch.setenv("HERMES_HOME", str(home))
    entry = {
        "schema": "hermes_b2b_consultation_v1",
        "trace_id": "trace-ledger",
        "target_bot": "@ada_engineering_bot",
        "transport": {"sent": True, "telegram_message_id": "123", "bot_token": "bot123456:SECRETSECRETSECRETSECRET"},
        "reply": {"status": "timeout"},
        "fallback": {"used": False, "session_id": None},
    }

    _record_b2b_consultation(entry)

    ledger = home / "state" / "b2b_consultations.jsonl"
    lines = ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    stored = json.loads(lines[0])
    assert stored["schema"] == "hermes_b2b_consultation_v1"
    assert stored["transport"]["bot_token"] == "[REDACTED]"
    assert "SECRETSECRET" not in lines[0]


def test_cmd_send_timeout_records_receiver_proof_and_no_fallback(tmp_path, monkeypatch, capsys):
    from hermes_cli.send_cmd import cmd_send
    import json
    import pytest

    home = tmp_path / "home"
    (home / "profiles" / "ada").mkdir(parents=True)
    root_cfg = {
        "gateway": {"platforms": {"telegram": {"enabled": True, "token": "dummy-token", "extra": {"bot_to_bot": {"enabled": True, "profile_key": "sayeeda", "trusted_bots": {"ada": {"username": "@ada_engineering_bot", "profile": "ada", "allow_outbound": True}}}}}}}
    }
    ada_cfg = {"gateway": {"platforms": {"telegram": {"extra": {"bot_to_bot": {"trusted_bots": {"sayeeda": {"username": "@sayy_herm_bot", "profile": "sayeeda", "allow_inbound": True}}}}}}}}
    (home / "config.yaml").write_text(yaml.safe_dump(root_cfg), encoding="utf-8")
    (home / "profiles" / "ada" / "config.yaml").write_text(yaml.safe_dump(ada_cfg), encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr("tools.send_message_tool.send_message_tool", lambda _args: json.dumps({"success": True, "message_id": "999"}))
    args = argparse.Namespace(
        list_targets=False,
        to="telegram:@ada_engineering_bot",
        message="live path first",
        file=None,
        subject=None,
        b2b_envelope=True,
        to_profile="ada",
        from_profile="sayeeda",
        from_bot_username=None,
        purpose="timeout-test",
        requires_reply=True,
        wait_reply_seconds=0.01,
        ttl_seconds=60,
        parent_trace_id=None,
        reply_to=None,
        json=True,
        quiet=False,
    )

    with pytest.raises(SystemExit) as exc:
        cmd_send(args)

    assert exc.value.code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["processing_proof"] == "reply_timeout"
    assert payload["receiver_processing_proof"] == "missing"
    assert "No fallback was run" in payload["warning"]
    ledger_lines = (home / "state" / "b2b_consultations.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(ledger_lines) == 1
    ledger = json.loads(ledger_lines[0])
    assert ledger["reply"]["status"] == "timeout"
    assert ledger["fallback"] == {"reason": None, "session_id": None, "used": False}


def test_cmd_send_refreshes_receiver_proof_after_reply_wait(tmp_path, monkeypatch, capsys):
    import json
    import pytest
    from hermes_cli.send_cmd import cmd_send

    home = tmp_path / "home"
    (home / "profiles" / "ada" / "state").mkdir(parents=True)
    root_cfg = {
        "gateway": {"platforms": {"telegram": {"enabled": True, "token": "dummy-token", "extra": {"bot_to_bot": {"enabled": True, "profile_key": "sayeeda", "trusted_bots": {"ada": {"username": "@ada_engineering_bot", "profile": "ada", "allow_outbound": True}}}}}}}
    }
    ada_cfg = {"gateway": {"platforms": {"telegram": {"extra": {"bot_to_bot": {"trusted_bots": {"sayeeda": {"username": "@sayy_herm_bot", "profile": "sayeeda", "allow_inbound": True}}}}}}}}
    (home / "config.yaml").write_text(yaml.safe_dump(root_cfg), encoding="utf-8")
    (home / "profiles" / "ada" / "config.yaml").write_text(yaml.safe_dump(ada_cfg), encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr("tools.send_message_tool.send_message_tool", lambda _args: json.dumps({"success": True, "message_id": "999"}))

    def _fake_poll(*, trace_id, from_profile, timeout_seconds, since, poll_interval=1.0):
        event = {
            "schema": "hermes_b2b_receiver_proof_v1",
            "proof": "accepted",
            "trace_id": trace_id,
            "receiver_profile": "ada",
            "source": "telegram_gateway_dispatch",
            "timestamp": "2026-06-30T02:06:21Z",
        }
        proof_path = home / "profiles" / "ada" / "state" / "b2b_receiver_proofs.jsonl"
        proof_path.write_text(json.dumps(event) + "\n", encoding="utf-8")
        return {
            "session_id": "sess-live",
            "message_id": 42,
            "reply_trace_id": "reply-live",
            "root_trace_id": trace_id,
            "from_profile": "ada",
            "to_profile": from_profile,
            "payload": "B2B_LIVE_PROOF_ROLLOUT_OK",
            "payload_hash": "sha256:replyhash",
        }

    monkeypatch.setattr("hermes_cli.send_cmd._poll_b2b_reply", _fake_poll)
    args = argparse.Namespace(
        list_targets=False,
        to="telegram:@ada_engineering_bot",
        message="live path first",
        file=None,
        subject=None,
        b2b_envelope=True,
        to_profile="ada",
        from_profile="sayeeda",
        from_bot_username=None,
        purpose="refresh-proof-test",
        requires_reply=True,
        wait_reply_seconds=1,
        ttl_seconds=60,
        parent_trace_id=None,
        reply_to=None,
        json=True,
        quiet=False,
    )

    with pytest.raises(SystemExit) as exc:
        cmd_send(args)

    assert exc.value.code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["processing_proof"] == "reply_received"
    assert payload["receiver_processing_proof"] == "accepted"
    assert payload["receiver_evidence"]["source"] == "state_db"
    ledger = json.loads((home / "state" / "b2b_consultations.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert ledger["receiver_processing_proof"] == "accepted"
    assert ledger["fallback"]["used"] is False


def test_fallback_marker_requires_timeout_or_error():
    from hermes_cli.send_cmd import validate_b2b_fallback_marker
    import pytest

    assert validate_b2b_fallback_marker(
        original_trace_id="trace-1",
        marker_text="FALLBACK_AFTER_B2B_TIMEOUT trace_id=trace-1",
        processing_proof="reply_timeout",
    ) is True
    with pytest.raises(ValueError, match="missing_fallback"):
        validate_b2b_fallback_marker(original_trace_id="trace-1", marker_text="", processing_proof="reply_timeout")
    with pytest.raises(ValueError, match="fallback_requires_timeout_or_error"):
        validate_b2b_fallback_marker(original_trace_id="trace-1", marker_text="FALLBACK_AFTER_B2B_TIMEOUT trace_id=trace-1")


def test_poll_b2b_reply_reads_rich_reply_envelope_by_parent_trace(tmp_path, monkeypatch):
    from gateway.telegram_b2b import BotToBotPolicy, build_b2b_reply

    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    db_path = home / "state.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE sessions (id TEXT PRIMARY KEY, source TEXT NOT NULL, started_at REAL NOT NULL);
        CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT, timestamp REAL NOT NULL);
        """
    )
    now = time.time()
    request_trace = "request-rich-parent"
    inbound = BotToBotEnvelope(
        id=request_trace,
        root=request_trace,
        from_key="sayeeda",
        to_key="ada",
        type="request",
        depth=0,
        ttl=60,
        trace=("sayeeda",),
        requires_reply=True,
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=60),
        payload="question",
        to_bot_username="@ada_engineering_bot",
        trace_id=request_trace,
        payload_hash="sha256:placeholder",
    )
    policy = BotToBotPolicy.from_extra({"bot_to_bot": {"enabled": True, "autonomous_replies_enabled": True, "profile": "ada", "trusted_bots": {"sayeeda": {"username": "@sayy_herm_bot", "profile": "sayeeda", "allow_outbound": True}}}})
    reply = build_b2b_reply(inbound=inbound, target_key="sayeeda", payload="rich reply", policy=policy, id_fn=lambda: "reply-rich-parent")
    conn.execute("INSERT INTO sessions(id, source, started_at) VALUES (?, ?, ?)", ("sess-rich", "telegram", now))
    conn.execute("INSERT INTO messages(session_id, role, content, timestamp) VALUES (?, ?, ?, ?)", ("sess-rich", "user", reply.text, now))
    conn.commit()
    conn.close()

    found = _poll_b2b_reply(trace_id=request_trace, from_profile="sayeeda", timeout_seconds=0.2, since=now - 1, poll_interval=0.1)

    assert found["session_id"] == "sess-rich"
    assert found["reply_trace_id"] == "reply-rich-parent"
    assert found["root_trace_id"] == request_trace
    assert found["payload"] == "rich reply"
    assert found["payload_hash"] and found["payload_hash"].startswith("sha256:")

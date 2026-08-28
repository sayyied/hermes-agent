"""Focused tests for gateway-owned local tool systemd scope isolation."""

import shutil
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import mock_open

from tools import process_registry
from tools.environments import local as local_mod
from tools.environments.local import LocalEnvironment


def test_current_supervised_gateway_unit_preserves_profile_identity(monkeypatch):
    cgroup = (
        "0::/user.slice/user-1000.slice/user@1000.service/app.slice/"
        "hermes-gateway-ada.service\n"
    )
    monkeypatch.setattr("builtins.open", mock_open(read_data=cgroup))

    assert process_registry._current_supervised_gateway_unit() == (
        "hermes-gateway-ada.service"
    )


def test_scope_probe_requires_literal_argv_capability(monkeypatch):
    calls = []

    def unsupported(argv, **_kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=1, stderr=b"unknown option")

    monkeypatch.setattr(process_registry, "_IS_WINDOWS", False)
    monkeypatch.setattr(process_registry, "_SYSTEMD_SCOPE_AVAILABLE", None)
    monkeypatch.setattr(process_registry, "_SYSTEMD_SCOPE_PROBED_AT", 0.0)
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/systemd-run")
    monkeypatch.setattr(process_registry.subprocess, "run", unsupported)

    assert process_registry._systemd_run_user_scope_available() is False
    assert "--expand-environment=no" in calls[0]


def test_background_scope_uses_tools_slice_and_worker_limit(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/systemd-run")

    argv = process_registry._build_systemd_scope_argv(
        ["/bin/bash", "-c", "true"],
        "abc123",
    )

    assert argv[:5] == [
        "/usr/bin/systemd-run",
        "--user",
        "--scope",
        "--quiet",
        "--expand-environment=no",
    ]
    assert argv[argv.index("--unit") + 1] == "hermes-worker-abc123"
    assert argv[argv.index("--slice") + 1] == "hermes-tools.slice"
    assert any(item.startswith("MemoryMax=") for item in argv)
    assert "OOMPolicy=kill" in argv
    assert argv[-4:] == ["--", "/bin/bash", "-c", "true"]


def test_foreground_scope_has_tools_slice_without_worker_memory_cap(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/systemd-run")

    argv = process_registry._build_systemd_scope_argv(
        ["/bin/bash", "-c", "true"],
        "abc123",
        unit_prefix="hermes-tool-fg",
        apply_worker_memory_limit=False,
        part_of="hermes-gateway.service",
    )

    assert argv[argv.index("--unit") + 1] == "hermes-tool-fg-abc123"
    assert argv[argv.index("--slice") + 1] == "hermes-tools.slice"
    assert "PartOf=hermes-gateway.service" in argv
    assert not any(item.startswith("MemoryMax=") for item in argv)
    assert "OOMPolicy=kill" not in argv


def test_local_foreground_command_is_wrapped_only_under_supervised_gateway(monkeypatch, tmp_path):
    captured = {}

    class FakeProc:
        pid = 43210

    def fake_popen(args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return FakeProc()

    monkeypatch.setattr(local_mod, "_IS_WINDOWS", False)
    monkeypatch.setattr(local_mod, "_find_bash", lambda: "/bin/bash")
    monkeypatch.setattr(local_mod.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(local_mod.os, "getpgid", lambda _pid: 43210)
    monkeypatch.setattr(process_registry, "_is_supervised_gateway_process", lambda: True)
    monkeypatch.setattr(process_registry, "_systemd_run_user_scope_available", lambda: True)
    monkeypatch.setattr(
        process_registry,
        "_current_supervised_gateway_unit",
        lambda: "hermes-gateway.service",
    )
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/systemd-run")

    env = object.__new__(LocalEnvironment)
    env.cwd = str(tmp_path)
    env.env = {}
    proc = env._run_bash("printf ok")

    argv = captured["args"]
    unit = argv[argv.index("--unit") + 1]
    assert unit.startswith("hermes-tool-fg-")
    assert argv[argv.index("--slice") + 1] == "hermes-tools.slice"
    assert "PartOf=hermes-gateway.service" in argv
    assert argv[-3:] == ["/bin/bash", "-c", "printf ok"]
    assert captured["kwargs"]["start_new_session"] is True
    assert getattr(proc, "_hermes_systemd_unit") == f"{unit}.scope"


def test_local_foreground_scope_fails_open_outside_supervised_gateway(monkeypatch, tmp_path):
    captured = {}

    class FakeProc:
        pid = 43210

    def fake_popen(args, **kwargs):
        captured["args"] = args
        return FakeProc()

    monkeypatch.setattr(local_mod, "_IS_WINDOWS", False)
    monkeypatch.setattr(local_mod, "_find_bash", lambda: "/bin/bash")
    monkeypatch.setattr(local_mod.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(local_mod.os, "getpgid", lambda _pid: 43210)
    monkeypatch.setattr(process_registry, "_is_supervised_gateway_process", lambda: False)

    env = object.__new__(LocalEnvironment)
    env.cwd = str(tmp_path)
    env.env = {}
    proc = env._run_bash("printf ok")

    assert captured["args"] == ["/bin/bash", "-c", "printf ok"]
    assert not hasattr(proc, "_hermes_systemd_unit")


def test_kill_process_stops_foreground_scope(monkeypatch):
    stopped = []
    env = object.__new__(LocalEnvironment)
    proc = SimpleNamespace(
        pid=12345,
        _hermes_pgid=67890,
        _hermes_systemd_unit="hermes-tool-fg-test.scope",
        poll=lambda: 0,
        kill=lambda: None,
    )

    def missing_group(_pgid, _sig):
        raise ProcessLookupError

    monkeypatch.setattr(local_mod.os, "killpg", missing_group)
    monkeypatch.setattr(process_registry, "_stop_systemd_unit", stopped.append)

    env._kill_process(cast(Any, proc))

    assert stopped == ["hermes-tool-fg-test.scope"]

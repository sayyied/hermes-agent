"""Tests for the `hermes proxy` subcommand and its upstream adapters."""

from __future__ import annotations

import asyncio
import json
import threading
from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from hermes_cli.proxy.adapters import ADAPTERS, get_adapter
from hermes_cli.proxy.adapters.base import UpstreamAdapter, UpstreamCredential
from hermes_cli.proxy.adapters.nous_portal import NousPortalAdapter
from hermes_cli.proxy.adapters.openai_codex import OpenAICodexAdapter
from hermes_cli.proxy.adapters.xai import XAIGrokAdapter


# ---------------------------------------------------------------------------
# Adapter registry
# ---------------------------------------------------------------------------






def test_registry_lists_codex():
    assert "codex" in ADAPTERS


def test_get_adapter_returns_instance():
    adapter = get_adapter("nous")
    assert isinstance(adapter, NousPortalAdapter)
    assert isinstance(adapter, UpstreamAdapter)


def test_get_adapter_returns_xai_instance():
    adapter = get_adapter("xai")
    assert isinstance(adapter, XAIGrokAdapter)
    assert isinstance(adapter, UpstreamAdapter)


def test_get_adapter_returns_codex_instance():
    adapter = get_adapter("codex")
    assert isinstance(adapter, OpenAICodexAdapter)
    assert isinstance(adapter, UpstreamAdapter)


def test_get_adapter_case_insensitive():
    assert isinstance(get_adapter("NOUS"), NousPortalAdapter)
    assert isinstance(get_adapter("  Nous  "), NousPortalAdapter)
    assert isinstance(get_adapter("XAI"), XAIGrokAdapter)
    assert isinstance(get_adapter("CODEX"), OpenAICodexAdapter)


def test_get_adapter_unknown_provider_raises():
    with pytest.raises(ValueError, match="anthropic"):
        get_adapter("anthropic")  # not yet implemented


# ---------------------------------------------------------------------------
# NousPortalAdapter
# ---------------------------------------------------------------------------


def _write_auth_store(hermes_home: Path, nous_state: Dict[str, Any]) -> Path:
    """Write an auth.json with the given nous state into a hermetic HERMES_HOME."""
    auth_path = hermes_home / "auth.json"
    auth_path.write_text(json.dumps({
        "version": 1,
        "providers": {"nous": nous_state},
    }))
    return auth_path




def test_nous_adapter_concurrent_refresh_serialized(tmp_path, monkeypatch):
    """Two parallel get_credential() calls must serialize through the lock."""
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _write_auth_store(tmp_path, {
        "access_token": "a", "refresh_token": "r",
    })

    call_log: list = []
    in_flight = threading.Event()
    overlap_detected = threading.Event()
    counter = [0]
    counter_lock = threading.Lock()

    def serializing_refresh(**kwargs):
        # If another thread is already inside refresh, the lock is broken.
        if in_flight.is_set():
            overlap_detected.set()
        in_flight.set()
        try:
            call_log.append(threading.current_thread().ident)
            # Simulate refresh latency so any race window is exposed.
            import time
            time.sleep(0.05)
            with counter_lock:
                counter[0] += 1
                idx = counter[0]
            return {
                "api_key": f"key-{idx}",
                "expires_at": "2099-01-01T00:00:00Z",
                "base_url": "https://inference-api.nousresearch.com/v1",
            }
        finally:
            in_flight.clear()

    adapter = NousPortalAdapter()
    results: list = []
    errors: list = []

    def worker():
        try:
            results.append(adapter.get_credential().bearer)
        except Exception as exc:  # pragma: no cover - shouldn't happen
            errors.append(exc)

    with patch(
        "hermes_cli.proxy.adapters.nous_portal.resolve_nous_runtime_credentials",
        side_effect=serializing_refresh,
    ):
        threads = [threading.Thread(target=worker) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    assert not errors, f"workers errored: {errors}"
    assert len(results) == 3
    assert len(call_log) == 3
    assert not overlap_detected.is_set(), "refresh calls overlapped — lock is broken"
    assert all(r.startswith("key-") for r in results)


# ---------------------------------------------------------------------------
# XAIGrokAdapter
# ---------------------------------------------------------------------------


def _write_xai_pool_entry(
    hermes_home: Path,
    *,
    access_token: str = "xai-access-token",
    refresh_token: str = "xai-refresh-token",
    base_url: str = "https://api.x.ai/v1",
    source: str = "manual:xai_pkce",
) -> Path:
    """Write an xai-oauth pool entry into a hermetic HERMES_HOME."""
    auth_path = hermes_home / "auth.json"
    auth_path.write_text(json.dumps({
        "version": 1,
        "providers": {},
        "credential_pool": {
            "xai-oauth": [
                {
                    "id": "xai123",
                    "label": "xai-test",
                    "auth_type": "oauth",
                    "priority": 0,
                    "source": source,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "base_url": base_url,
                }
            ]
        },
    }))
    return auth_path


def test_xai_adapter_not_authenticated_when_no_pool_entry(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "auth.json").write_text(json.dumps({
        "version": 1,
        "providers": {},
        "credential_pool": {},
    }))
    assert not XAIGrokAdapter().is_authenticated()


def test_xai_adapter_retry_rotates_pool_entry_on_429(tmp_path, monkeypatch):
    """429 from xAI must rotate to the next pool entry, not attempt refresh.

    Pre-fix (#28932) ``get_retry_credential`` only fired on 401, so a 429
    rate-limit response flowed back to the client unchanged AND the
    rate-limited bearer stayed active for the next request — defeating
    the whole point of pool rotation.

    Post-fix: 429 lands on ``mark_exhausted_and_rotate`` (no refresh —
    that's irrelevant for rate limits), stamps the 1-hour cooldown
    via ``EXHAUSTED_TTL_429_SECONDS`` on the offending key, and
    returns the next available credential.
    """
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))

    # Two pool entries so rotation has somewhere to go.
    auth_path = tmp_path / "auth.json"
    auth_path.write_text(json.dumps({
        "version": 1,
        "providers": {},
        "credential_pool": {
            "xai-oauth": [
                {
                    "id": "xai-first",
                    "label": "xai-first",
                    "auth_type": "oauth",
                    "priority": 0,
                    "source": "manual:xai_pkce",
                    "access_token": "first-access-token",
                    "refresh_token": "first-refresh-token",
                    "base_url": "https://api.x.ai/v1",
                },
                {
                    "id": "xai-second",
                    "label": "xai-second",
                    "auth_type": "oauth",
                    "priority": 1,
                    "source": "manual:xai_pkce",
                    "access_token": "second-access-token",
                    "refresh_token": "second-refresh-token",
                    "base_url": "https://api.x.ai/v1",
                },
            ]
        },
    }))

    # Refresh must NOT be called on the 429 path — guard against
    # the fix accidentally trying to refresh-on-rate-limit.
    def _refresh_must_not_run(*args, **kwargs):
        raise AssertionError("refresh_xai_oauth_pure must not run on 429")

    monkeypatch.setattr("hermes_cli.auth.refresh_xai_oauth_pure", _refresh_must_not_run)

    adapter = XAIGrokAdapter()
    failed = adapter.get_credential()
    assert failed.bearer == "first-access-token", "starting bearer should be the first entry"

    retry = adapter.get_retry_credential(
        failed_credential=failed,
        status_code=429,
    )

    assert retry is not None, "429 must rotate to next pool entry"
    assert retry.bearer == "second-access-token", (
        f"expected rotation to second entry, got {retry.bearer!r}"
    )


# ---------------------------------------------------------------------------
# OpenAICodexAdapter
# ---------------------------------------------------------------------------


def _write_codex_pool_entry(
    hermes_home: Path,
    *,
    access_token: str = "codex-access-token",
    refresh_token: str = "codex-refresh-token",
    base_url: str = "https://chatgpt.com/backend-api/codex",
    source: str = "device_code",
) -> Path:
    """Write an openai-codex pool entry into a hermetic HERMES_HOME."""
    auth_path = hermes_home / "auth.json"
    auth_path.write_text(json.dumps({
        "version": 1,
        "providers": {},
        "credential_pool": {
            "openai-codex": [
                {
                    "id": "codex123",
                    "label": "codex-test",
                    "auth_type": "oauth",
                    "priority": 0,
                    "source": source,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "base_url": base_url,
                }
            ]
        },
    }))
    return auth_path


def test_codex_adapter_metadata():
    adapter = OpenAICodexAdapter()
    assert adapter.name == "codex"
    assert adapter.display_name == "OpenAI Codex OAuth"
    assert "/responses" in adapter.allowed_paths
    assert "/chat/completions" in adapter.allowed_paths
    assert "/models" in adapter.allowed_paths


def test_codex_adapter_authenticated_with_pool_entry(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _write_codex_pool_entry(tmp_path)
    assert OpenAICodexAdapter().is_authenticated()


def test_codex_adapter_get_credential_uses_oauth_pool(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _write_codex_pool_entry(
        tmp_path,
        access_token="pool-codex-token",
        base_url="https://chatgpt.com/backend-api/codex/",
    )

    cred = OpenAICodexAdapter().get_credential()

    assert cred.bearer == "pool-codex-token"
    assert cred.base_url == "https://chatgpt.com/backend-api/codex"
    assert cred.token_type == "Bearer"


def test_codex_adapter_translates_chat_request_to_responses():
    adapter = OpenAICodexAdapter()
    rel_path, body, headers = adapter.prepare_proxy_request(
        "/chat/completions",
        json.dumps({
            "model": "gpt-5.5",
            "messages": [
                {"role": "system", "content": "You are concise."},
                {"role": "user", "content": "Say hi"},
            ],
            "temperature": 0,
        }).encode(),
    )

    payload = json.loads(body.decode())
    assert rel_path == "/responses"
    assert payload["model"] == "gpt-5.5"
    assert payload["instructions"] == "You are concise."
    assert payload["store"] is False
    assert payload["stream"] is True
    assert payload["input"]
    assert headers["session_id"].startswith("proxy-")


def test_codex_adapter_translates_chat_tools_and_tool_history():
    adapter = OpenAICodexAdapter()
    rel_path, body, _ = adapter.prepare_proxy_request(
        "/chat/completions",
        json.dumps({
            "model": "gpt-5.5",
            "messages": [
                {"role": "developer", "content": "Use only the declared tools."},
                {"role": "user", "content": "Read the file"},
                {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_123",
                        "type": "function",
                        "function": {
                            "name": "read_file",
                            "arguments": "{\"path\":\"/workspace/input.txt\"}",
                        },
                    }],
                },
                {"role": "tool", "tool_call_id": "call_123", "content": "hello"},
            ],
            "tools": [{
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Read a file",
                    "strict": True,
                    "parameters": {
                        "type": "object",
                        "properties": {"path": {"type": "string"}},
                        "required": ["path"],
                    },
                },
            }],
            "tool_choice": {"type": "function", "function": {"name": "read_file"}},
            "parallel_tool_calls": False,
        }).encode(),
    )

    payload = json.loads(body.decode())
    assert rel_path == "/responses"
    assert payload["tools"] == [{
        "type": "function",
        "name": "read_file",
        "description": "Read a file",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    }]
    assert payload["tool_choice"] == {"type": "function", "name": "read_file"}
    assert payload["parallel_tool_calls"] is False
    assert payload["instructions"] == "Use only the declared tools."
    assert any(item.get("type") == "function_call" for item in payload["input"])
    assert any(item.get("type") == "function_call_output" for item in payload["input"])


def test_codex_adapter_translates_function_call_response_to_chat():
    adapter = OpenAICodexAdapter()
    status, _, body = adapter.transform_proxy_response(
        "/chat/completions",
        200,
        {"Content-Type": "application/json"},
        json.dumps({
            "id": "resp_tool",
            "model": "gpt-5.5",
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{"type": "output_text", "text": "I will inspect."}],
                },
                {
                    "type": "function_call",
                    "id": "fc_123",
                    "call_id": "call_123",
                    "name": "read_file",
                    "arguments": "{\"path\":\"/workspace/input.txt\"}",
                    "status": "completed",
                },
            ],
        }).encode(),
    )

    payload = json.loads(body.decode())
    assert status == 200
    choice = payload["choices"][0]
    assert choice["finish_reason"] == "tool_calls"
    assert choice["message"]["content"] == "I will inspect."
    assert choice["message"]["tool_calls"] == [{
        "id": "call_123",
        "type": "function",
        "function": {
            "name": "read_file",
            "arguments": "{\"path\":\"/workspace/input.txt\"}",
        },
    }]


def test_codex_adapter_translates_responses_body_to_chat_completion():
    adapter = OpenAICodexAdapter()
    status, headers, body = adapter.transform_proxy_response(
        "/chat/completions",
        200,
        {"Content-Type": "application/json"},
        json.dumps({
            "id": "resp_123",
            "model": "gpt-5.5",
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{"type": "output_text", "text": "hi"}],
                }
            ],
            "usage": {"input_tokens": 3, "output_tokens": 2},
        }).encode(),
    )

    payload = json.loads(body.decode())
    assert status == 200
    assert headers["Content-Type"] == "application/json"
    assert payload["object"] == "chat.completion"
    assert payload["choices"][0]["message"]["content"] == "hi"
    assert payload["usage"] == {
        "prompt_tokens": 3,
        "completion_tokens": 2,
        "total_tokens": 5,
    }


def test_codex_adapter_translates_responses_sse_to_chat_completion():
    adapter = OpenAICodexAdapter()
    sse_body = b'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"O"}\n\nevent: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"K"}\n\nevent: response.completed\ndata: {"type":"response.completed","response":{"id":"resp_123","model":"gpt-5.5","status":"completed","output":[],"usage":{"input_tokens":3,"output_tokens":2}}}\n\n'

    status, headers, body = adapter.transform_proxy_response(
        "/chat/completions",
        200,
        {"Content-Type": "text/event-stream"},
        sse_body,
    )

    payload = json.loads(body.decode())
    assert status == 200
    assert headers["Content-Type"] == "application/json"
    assert payload["choices"][0]["message"]["content"] == "OK"


def test_codex_adapter_streams_responses_sse_as_chat_chunks():
    async def run():
        adapter = OpenAICodexAdapter()

        async def chunks():
            yield b'event: response.created\ndata: {"type":"response.created","response":{"id":"resp_123","model":"gpt-5.5"}}\n\n'
            yield b'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"O"}\n\n'
            yield b'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"K"}\n\n'
            yield b'event: response.completed\ndata: {"type":"response.completed","response":{"id":"resp_123","model":"gpt-5.5","status":"completed","usage":{"input_tokens":3,"output_tokens":10,"output_tokens_details":{"reasoning_tokens":8}}}}\n\n'

        transformed = adapter.transform_proxy_stream_response(
            "/chat/completions",
            200,
            {"Content-Type": "text/event-stream"},
            chunks(),
        )
        assert transformed is not None
        status, headers, out_chunks = transformed
        assert status == 200
        assert headers["Content-Type"].startswith("text/event-stream")
        raw = b"".join([chunk async for chunk in out_chunks]).decode()
        lines = [line for line in raw.splitlines() if line.startswith("data: ")]
        payloads = [line[6:] for line in lines]
        assert payloads[-1] == "[DONE]"
        parsed = [json.loads(payload) for payload in payloads[:-1]]
        assert parsed[0]["object"] == "chat.completion.chunk"
        assert parsed[0]["choices"][0]["delta"]["role"] == "assistant"
        assert "".join(
            chunk["choices"][0]["delta"].get("content", "")
            for chunk in parsed
        ) == "OK"
        assert parsed[-1]["usage"] == {
            "prompt_tokens": 3,
            "completion_tokens": 10,
            "total_tokens": 13,
            "completion_tokens_details": {"reasoning_tokens": 8},
        }

    asyncio.run(run())


def test_codex_adapter_streams_function_call_chunks():
    async def run():
        adapter = OpenAICodexAdapter()

        async def chunks():
            yield b'event: response.created\ndata: {"type":"response.created","response":{"id":"resp_tool","model":"gpt-5.5"}}\n\n'
            yield b'event: response.output_item.added\ndata: {"type":"response.output_item.added","output_index":0,"item":{"type":"function_call","id":"fc_123","call_id":"call_123","name":"read_file","arguments":""}}\n\n'
            yield b'event: response.function_call_arguments.delta\ndata: {"type":"response.function_call_arguments.delta","item_id":"fc_123","output_index":0,"delta":"{\\\"path\\\":"}\n\n'
            yield b'event: response.output_item.done\ndata: {"type":"response.output_item.done","output_index":0,"item":{"type":"function_call","id":"fc_123","call_id":"call_123","name":"read_file","arguments":"{\\\"path\\\":\\\"/workspace/input.txt\\\"}"}}\n\n'
            yield b'event: response.completed\ndata: {"type":"response.completed","response":{"id":"resp_tool","model":"gpt-5.5","status":"completed","usage":{"input_tokens":8,"output_tokens":4}}}\n\n'

        transformed = adapter.transform_proxy_stream_response(
            "/chat/completions",
            200,
            {"Content-Type": "text/event-stream"},
            chunks(),
        )
        assert transformed is not None
        _, _, out_chunks = transformed
        raw = b"".join([chunk async for chunk in out_chunks]).decode()
        payloads = [
            line[6:]
            for line in raw.splitlines()
            if line.startswith("data: ") and line[6:] != "[DONE]"
        ]
        parsed = [json.loads(payload) for payload in payloads]
        tool_deltas = [
            choice["delta"]["tool_calls"][0]
            for chunk in parsed
            for choice in chunk["choices"]
            if choice["delta"].get("tool_calls")
        ]
        assert tool_deltas[0]["id"] == "call_123"
        assert tool_deltas[0]["function"]["name"] == "read_file"
        assert "".join(delta["function"].get("arguments", "") for delta in tool_deltas) == (
            '{"path":"/workspace/input.txt"}'
        )
        assert parsed[-1]["choices"][0]["finish_reason"] == "tool_calls"

    asyncio.run(run())


# ---------------------------------------------------------------------------
# Server: path filtering + forwarding
#
# We run the proxy AND a fake upstream as real aiohttp servers on ephemeral
# ports. Avoids pytest-aiohttp's fixtures (extra dependency for one test file).
# ---------------------------------------------------------------------------

aiohttp = pytest.importorskip("aiohttp")
from aiohttp import web  # noqa: E402

from hermes_cli.proxy.server import create_app  # noqa: E402


class FakeAdapter(UpstreamAdapter):
    """A test adapter that returns a fixed credential without touching disk."""

    def __init__(self, base_url: str, bearer: str = "test-bearer",
                 allowed=None, raise_on_credential=False,
                 retry_bearer: str | None = None):
        self._base_url = base_url
        self._bearer = bearer
        self._allowed = frozenset(allowed or ["/chat/completions"])
        self._raise = raise_on_credential
        self._retry_bearer = retry_bearer
        self.calls = 0
        self.retry_calls = 0

    @property
    def name(self): return "fake"

    @property
    def display_name(self): return "Fake Provider"

    @property
    def allowed_paths(self): return self._allowed

    def is_authenticated(self): return True

    def get_credential(self):
        self.calls += 1
        if self._raise:
            raise RuntimeError("simulated auth failure")
        return UpstreamCredential(
            bearer=self._bearer, base_url=self._base_url,
            expires_at="2099-01-01T00:00:00Z",
        )

    def get_retry_credential(self, *, failed_credential, status_code):
        _ = failed_credential
        self.retry_calls += 1
        if status_code != 401 or not self._retry_bearer:
            return None
        return UpstreamCredential(
            bearer=self._retry_bearer,
            base_url=self._base_url,
            expires_at="2099-01-01T00:00:00Z",
        )


async def _start_runner(app: "web.Application"):
    """Spin up an aiohttp app on an ephemeral localhost port. Returns (runner, base_url)."""
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, host="127.0.0.1", port=0)
    await site.start()
    sockets = list(site._server.sockets)  # type: ignore[union-attr]
    port = sockets[0].getsockname()[1]
    return runner, f"http://127.0.0.1:{port}"


def _build_fake_upstream(captured: Dict[str, Any]) -> "web.Application":
    async def echo(request):
        body = await request.read()
        captured["requests"].append({
            "method": request.method,
            "path": request.path,
            "auth": request.headers.get("Authorization"),
            "body": body.decode("utf-8") if body else "",
        })
        return web.json_response({"echoed": True, "path": request.path})

    async def sse(request):
        resp = web.StreamResponse(
            status=200, headers={"Content-Type": "text/event-stream"},
        )
        await resp.prepare(request)
        for chunk in [b"data: hello\n\n", b"data: world\n\n", b"data: [DONE]\n\n"]:
            await resp.write(chunk)
        await resp.write_eof()
        return resp

    app = web.Application()
    app.router.add_route("*", "/v1/chat/completions", echo)
    app.router.add_route("*", "/v1/embeddings", echo)
    app.router.add_route("*", "/v1/sse", sse)
    return app


def _build_retrying_fake_upstream(captured: Dict[str, Any]) -> "web.Application":
    async def maybe_unauthorized(request):
        body = await request.read()
        auth = request.headers.get("Authorization")
        captured["requests"].append({
            "method": request.method,
            "path": request.path,
            "auth": auth,
            "body": body.decode("utf-8") if body else "",
        })
        if auth == "Bearer jwt-bearer":
            return web.json_response({"error": "bad token"}, status=401)
        return web.json_response({"ok": True})

    app = web.Application()
    app.router.add_route("*", "/v1/chat/completions", maybe_unauthorized)
    return app






def test_server_strips_client_auth_header():
    """The client's Authorization header MUST NOT reach the upstream."""
    async def run():
        captured: Dict[str, Any] = {"requests": []}
        upstream_runner, upstream_base = await _start_runner(_build_fake_upstream(captured))
        adapter = FakeAdapter(f"{upstream_base}/v1", bearer="ours")
        proxy_runner, proxy_base = await _start_runner(create_app(adapter))
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{proxy_base}/v1/chat/completions",
                    json={},
                    headers={"Authorization": "Bearer SHOULD_NOT_LEAK"},
                ) as resp:
                    await resp.read()
            assert captured["requests"][0]["auth"] == "Bearer ours"
            assert "SHOULD_NOT_LEAK" not in captured["requests"][0]["auth"]
        finally:
            await proxy_runner.cleanup()
            await upstream_runner.cleanup()

    asyncio.run(run())


# ---------------------------------------------------------------------------
# CLI handlers
# ---------------------------------------------------------------------------







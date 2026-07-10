"""OpenAI Codex OAuth upstream adapter.

This adapter exposes Hermes-managed Codex subscription credentials through the
local proxy.  The Codex backend speaks the Responses API, while many local
benchmark clients speak OpenAI chat/completions. To keep those clients usable
without exposing the real OAuth bearer, this adapter translates text and
function-tool requests in both directions.
"""

from __future__ import annotations

import json
import logging
import time
from types import SimpleNamespace
from typing import Any, AsyncIterator, Dict, FrozenSet, Optional, Tuple

from agent.codex_responses_adapter import (
    _chat_messages_to_responses_input,
    _normalize_codex_response,
    _responses_tools,
)
from agent.credential_pool import CredentialPool, PooledCredential, load_pool
from hermes_cli.auth import DEFAULT_CODEX_BASE_URL
from hermes_cli.proxy.adapters.base import UpstreamAdapter, UpstreamCredential

logger = logging.getLogger(__name__)

_POOL_PROVIDER = "openai-codex"

_ALLOWED_PATHS: FrozenSet[str] = frozenset(
    {
        "/responses",
        "/chat/completions",
        "/models",
    }
)


def _as_namespace(value: Any) -> Any:
    """Recursively convert JSON containers into attribute-style objects."""
    if isinstance(value, dict):
        return SimpleNamespace(**{k: _as_namespace(v) for k, v in value.items()})
    if isinstance(value, list):
        return [_as_namespace(v) for v in value]
    return value


def _usage_to_chat_usage(payload: Dict[str, Any]) -> Dict[str, int]:
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        return {}
    prompt_tokens = int(
        usage.get("input_tokens")
        or usage.get("prompt_tokens")
        or 0
    )
    completion_tokens = int(
        usage.get("output_tokens")
        or usage.get("completion_tokens")
        or 0
    )
    chat_usage: Dict[str, Any] = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }
    output_details = usage.get("output_tokens_details")
    if isinstance(output_details, dict):
        reasoning_tokens = int(output_details.get("reasoning_tokens") or 0)
        if reasoning_tokens:
            chat_usage["completion_tokens_details"] = {"reasoning_tokens": reasoning_tokens}
    return chat_usage


def _sse(data: Dict[str, Any] | str) -> bytes:
    if isinstance(data, str):
        payload = data
    else:
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"data: {payload}\n\n".encode("utf-8")


def _chat_stream_chunk(
    *,
    response_id: str,
    model: str,
    delta: Dict[str, Any],
    finish_reason: Optional[str] = None,
    usage: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "id": response_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": delta,
                "finish_reason": finish_reason,
            }
        ],
    }
    if usage is not None:
        payload["usage"] = usage
    return payload


def _chat_tool_choice_to_responses(value: Any) -> Any:
    """Convert Chat Completions tool_choice to the Responses shape."""
    if value is None:
        return None
    if isinstance(value, str) and value in {"auto", "none", "required"}:
        return value
    if not isinstance(value, dict):
        raise RuntimeError(
            "chat tool_choice must be auto, none, required, or a function object"
        )
    function = value.get("function")
    name = function.get("name") if isinstance(function, dict) else None
    if value.get("type") != "function" or not isinstance(name, str) or not name.strip():
        raise RuntimeError("chat function tool_choice requires function.name")
    return {"type": "function", "name": name.strip()}


async def _responses_sse_to_chat_sse(chunks: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    """Translate Codex Responses SSE events into OpenAI chat chunk SSE."""
    buffer = ""
    data_lines = []
    response_id = "codex-proxy-response"
    model = "openai-codex"
    sent_role = False
    sent_done = False
    saw_tool_call = False
    tool_indexes: Dict[str, int] = {}
    tool_headers: set[str] = set()
    tool_arguments: Dict[str, str] = {}

    async def emit_event(event: Dict[str, Any]) -> list[bytes]:
        nonlocal response_id, model, sent_role, sent_done, saw_tool_call
        out: list[bytes] = []
        event_type = str(event.get("type") or "")
        response = event.get("response")
        if isinstance(response, dict):
            response_id = str(response.get("id") or response_id)
            model = str(response.get("model") or model)
        if event.get("id"):
            response_id = str(event.get("id"))
        if event.get("model"):
            model = str(event.get("model"))

        item = event.get("item")
        if (
            event_type == "response.output_item.added"
            and isinstance(item, dict)
            and item.get("type") == "function_call"
        ):
            if not sent_role:
                out.append(_sse(_chat_stream_chunk(
                    response_id=response_id, model=model, delta={"role": "assistant"}
                )))
                sent_role = True
            item_key = str(item.get("id") or item.get("call_id") or f"tool-{len(tool_indexes)}")
            index = tool_indexes.setdefault(item_key, len(tool_indexes))
            arguments = item.get("arguments")
            if not isinstance(arguments, str):
                arguments = ""
            tool_headers.add(item_key)
            tool_arguments[item_key] = arguments
            out.append(_sse(_chat_stream_chunk(
                response_id=response_id,
                model=model,
                delta={"tool_calls": [{
                    "index": index,
                    "id": str(item.get("call_id") or item.get("id") or f"call_{index}"),
                    "type": "function",
                    "function": {
                        "name": str(item.get("name") or ""),
                        "arguments": arguments,
                    },
                }]},
            )))
            saw_tool_call = True
        elif (
            event_type == "response.function_call_arguments.delta"
            and isinstance(event.get("delta"), str)
        ):
            if not sent_role:
                out.append(_sse(_chat_stream_chunk(
                    response_id=response_id, model=model, delta={"role": "assistant"}
                )))
                sent_role = True
            item_key = str(event.get("item_id") or f"output-{event.get('output_index', 0)}")
            index = tool_indexes.setdefault(item_key, len(tool_indexes))
            tool_arguments[item_key] = tool_arguments.get(item_key, "") + event["delta"]
            out.append(_sse(_chat_stream_chunk(
                response_id=response_id,
                model=model,
                delta={"tool_calls": [{
                    "index": index,
                    "function": {"arguments": event["delta"]},
                }]},
            )))
            saw_tool_call = True
        elif (
            event_type == "response.output_item.done"
            and isinstance(item, dict)
            and item.get("type") == "function_call"
        ):
            item_key = str(item.get("id") or item.get("call_id") or f"tool-{len(tool_indexes)}")
            if not sent_role:
                out.append(_sse(_chat_stream_chunk(
                    response_id=response_id, model=model, delta={"role": "assistant"}
                )))
                sent_role = True
            index = tool_indexes.setdefault(item_key, len(tool_indexes))
            arguments = item.get("arguments")
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments or {}, ensure_ascii=False)
            emitted = tool_arguments.get(item_key, "")
            if item_key not in tool_headers:
                out.append(_sse(_chat_stream_chunk(
                    response_id=response_id,
                    model=model,
                    delta={"tool_calls": [{
                        "index": index,
                        "id": str(item.get("call_id") or item.get("id") or f"call_{index}"),
                        "type": "function",
                        "function": {
                            "name": str(item.get("name") or ""),
                            "arguments": arguments,
                        },
                    }]},
                )))
                tool_headers.add(item_key)
                tool_arguments[item_key] = arguments
            elif arguments.startswith(emitted) and len(arguments) > len(emitted):
                suffix = arguments[len(emitted):]
                out.append(_sse(_chat_stream_chunk(
                    response_id=response_id,
                    model=model,
                    delta={"tool_calls": [{
                        "index": index,
                        "function": {"arguments": suffix},
                    }]},
                )))
                tool_arguments[item_key] = arguments
            saw_tool_call = True
        elif event_type == "response.output_text.delta" and isinstance(event.get("delta"), str):
            if not sent_role:
                out.append(_sse(_chat_stream_chunk(response_id=response_id, model=model, delta={"role": "assistant"})))
                sent_role = True
            out.append(
                _sse(
                    _chat_stream_chunk(
                        response_id=response_id,
                        model=model,
                        delta={"content": event["delta"]},
                    )
                )
            )
        elif event_type in {"response.completed", "response.incomplete", "response.failed"}:
            if not sent_role:
                out.append(_sse(_chat_stream_chunk(response_id=response_id, model=model, delta={"role": "assistant"})))
                sent_role = True
            finish_reason = (
                "length"
                if event_type == "response.incomplete"
                else ("tool_calls" if saw_tool_call else "stop")
            )
            usage = _usage_to_chat_usage(response) if isinstance(response, dict) else {}
            out.append(
                _sse(
                    _chat_stream_chunk(
                        response_id=response_id,
                        model=model,
                        delta={},
                        finish_reason=finish_reason,
                        usage=usage or None,
                    )
                )
            )
            out.append(_sse("[DONE]"))
            sent_done = True
        return out

    async for raw in chunks:
        if not raw:
            continue
        buffer += raw.decode("utf-8", errors="replace")
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            line = line.rstrip("\r")
            if not line:
                if data_lines:
                    data = "\n".join(data_lines).strip()
                    data_lines = []
                    if data and data != "[DONE]":
                        try:
                            event = json.loads(data)
                        except json.JSONDecodeError:
                            event = None
                        if isinstance(event, dict):
                            for out_chunk in await emit_event(event):
                                yield out_chunk
                continue
            if line.startswith("data:"):
                data_lines.append(line[5:].strip())

    if data_lines:
        data = "\n".join(data_lines).strip()
        if data and data != "[DONE]":
            try:
                event = json.loads(data)
            except json.JSONDecodeError:
                event = None
            if isinstance(event, dict):
                for out_chunk in await emit_event(event):
                    yield out_chunk
    if not sent_done:
        yield _sse("[DONE]")


def _responses_sse_to_payload(body: bytes) -> Dict[str, Any]:
    """Collapse a Responses API SSE stream into a final response-like dict."""
    content_chunks = []
    completed_response: Optional[Dict[str, Any]] = None
    response_id = "codex-proxy-response"
    model = "openai-codex"
    output_items: Dict[str, Dict[str, Any]] = {}

    for raw_line in body.decode("utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        event_type = str(event.get("type") or "")
        response = event.get("response")
        if isinstance(response, dict):
            completed_response = response
            response_id = str(response.get("id") or response_id)
            model = str(response.get("model") or model)
        if event.get("id"):
            response_id = str(event.get("id"))
        if event.get("model"):
            model = str(event.get("model"))
        if event_type == "response.output_text.delta" and isinstance(event.get("delta"), str):
            content_chunks.append(event["delta"])
        item = event.get("item")
        if (
            event_type in {"response.output_item.added", "response.output_item.done"}
            and isinstance(item, dict)
            and item.get("type") == "function_call"
        ):
            item_key = str(item.get("id") or item.get("call_id") or len(output_items))
            output_items[item_key] = item

    if completed_response is not None:
        if not completed_response.get("output") and (content_chunks or output_items):
            completed_response = dict(completed_response)
            synthesized_output: list[Dict[str, Any]] = list(output_items.values())
            if content_chunks:
                synthesized_output.append(
                    {
                        "type": "message",
                        "role": "assistant",
                        "status": "completed",
                        "content": [
                            {
                                "type": "output_text",
                                "text": "".join(content_chunks).strip(),
                            }
                        ],
                    }
                )
            completed_response["output"] = synthesized_output
        return completed_response

    text = "".join(content_chunks).strip()
    fallback_output: list[Dict[str, Any]] = list(output_items.values())
    if text or not fallback_output:
        fallback_output.append(
            {
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": text}],
            }
        )
    return {
        "id": response_id,
        "model": model,
        "status": "completed",
        "output": fallback_output,
    }


class OpenAICodexAdapter(UpstreamAdapter):
    """Proxy upstream for OpenAI Codex via Hermes-managed OAuth credentials."""

    auth_hint = "hermes auth add openai-codex"

    def __init__(self) -> None:
        self._pool: Optional[CredentialPool] = None

    @property
    def name(self) -> str:
        return "codex"

    @property
    def display_name(self) -> str:
        return "OpenAI Codex OAuth"

    @property
    def allowed_paths(self) -> FrozenSet[str]:
        return _ALLOWED_PATHS

    def is_authenticated(self) -> bool:
        pool = self._load_pool()
        return bool(pool and pool.has_available())

    def get_credential(self) -> UpstreamCredential:
        pool = self._load_pool()
        if pool is None or not pool.has_credentials():
            raise RuntimeError(
                "No Codex OAuth credentials found. Run `hermes auth add openai-codex` first."
            )

        entry = pool.select()
        if entry is None:
            raise RuntimeError(
                "No available Codex OAuth credentials found. Run "
                "`hermes auth reset openai-codex` or re-authenticate with "
                "`hermes auth add openai-codex`."
            )

        self._pool = pool
        return self._credential_from_entry(entry)

    def get_retry_credential(
        self,
        *,
        failed_credential: UpstreamCredential,
        status_code: int,
    ) -> Optional[UpstreamCredential]:
        if status_code not in {401, 429}:
            return None

        pool = self._pool or self._load_pool()
        if pool is None:
            return None

        if status_code == 429:
            refreshed = pool.mark_exhausted_and_rotate(status_code=status_code)
        else:
            refreshed = pool.try_refresh_current()
            if refreshed is None:
                refreshed = pool.mark_exhausted_and_rotate(status_code=status_code)
        if refreshed is None:
            return None

        retry_cred = self._credential_from_entry(refreshed)
        if retry_cred.bearer == failed_credential.bearer:
            return None
        logger.info(
            "proxy: Codex upstream returned %s; retrying with rotated pool credential",
            status_code,
        )
        return retry_cred

    def prepare_proxy_request(
        self,
        rel_path: str,
        body: bytes,
    ) -> Tuple[str, bytes, Dict[str, str]]:
        """Translate OpenAI chat/completions requests to Codex Responses API."""
        if rel_path != "/chat/completions":
            return rel_path, body, {}

        try:
            payload = json.loads(body.decode("utf-8") if body else "{}")
        except Exception as exc:
            raise RuntimeError(f"invalid JSON request body: {exc}") from exc

        messages = payload.get("messages")
        if not isinstance(messages, list):
            raise RuntimeError("chat/completions request requires a messages array")

        instructions = "\n\n".join(
            str(message.get("content") or "")
            for message in messages
            if isinstance(message, dict) and message.get("role") in {"system", "developer"}
        ).strip()

        response_payload: Dict[str, Any] = {
            "model": payload.get("model"),
            "input": _chat_messages_to_responses_input(
                messages,
                current_issuer_kind="codex",
            ),
            "store": False,
            "stream": True,
        }
        if instructions:
            response_payload["instructions"] = instructions
        response_tools = _responses_tools(payload.get("tools"))
        if response_tools:
            response_payload["tools"] = response_tools
        tool_choice = _chat_tool_choice_to_responses(payload.get("tool_choice"))
        if tool_choice is not None:
            response_payload["tool_choice"] = tool_choice
        if isinstance(payload.get("parallel_tool_calls"), bool):
            response_payload["parallel_tool_calls"] = payload["parallel_tool_calls"]
        # Codex backend is stricter than the public Responses API on several
        # chat/completions knobs. Omit chat-only generation controls instead of
        # forwarding unsupported fields.
        response_payload = {k: v for k, v in response_payload.items() if v is not None}
        extra_headers = {
            "session_id": f"proxy-{int(time.time() * 1000)}",
            "x-client-request-id": f"proxy-{int(time.time() * 1000)}",
            "__hermes_proxy_stream_response": "1" if payload.get("stream") is True else "0",
        }
        return "/responses", json.dumps(response_payload).encode("utf-8"), extra_headers

    def transform_proxy_stream_response(
        self,
        rel_path: str,
        status: int,
        headers: Dict[str, str],
        chunks: AsyncIterator[bytes],
    ) -> Optional[Tuple[int, Dict[str, str], AsyncIterator[bytes]]]:
        """Translate Codex Responses SSE into OpenAI chat/completions SSE."""
        if rel_path != "/chat/completions" or status >= 400:
            return None
        return (
            status,
            {
                "Content-Type": "text/event-stream; charset=utf-8",
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
            _responses_sse_to_chat_sse(chunks),
        )

    def transform_proxy_response(
        self,
        rel_path: str,
        status: int,
        headers: Dict[str, str],
        body: bytes,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Translate Codex Responses API JSON back to chat/completions JSON."""
        if rel_path != "/chat/completions" or status >= 400:
            return status, headers, body

        try:
            try:
                payload = json.loads(body.decode("utf-8") if body else "{}")
            except json.JSONDecodeError:
                payload = _responses_sse_to_payload(body)
            msg, finish_reason = _normalize_codex_response(
                _as_namespace(payload),
                issuer_kind="codex",
            )
        except Exception as exc:
            logger.warning("proxy: failed to transform Codex response: %s", exc)
            return status, headers, body

        chat_message: Dict[str, Any] = {
            "role": "assistant",
            "content": msg.content or (None if msg.tool_calls else ""),
        }
        if msg.tool_calls:
            chat_message["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in msg.tool_calls
            ]

        chat_payload = {
            "id": payload.get("id") or "codex-proxy-response",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.get("model") or "openai-codex",
            "choices": [
                {
                    "index": 0,
                    "message": chat_message,
                    "finish_reason": finish_reason or "stop",
                }
            ],
            "usage": _usage_to_chat_usage(payload),
        }
        return (
            status,
            {"Content-Type": "application/json"},
            json.dumps(chat_payload, ensure_ascii=False).encode("utf-8"),
        )

    def _load_pool(self) -> Optional[CredentialPool]:
        try:
            return load_pool(_POOL_PROVIDER)
        except Exception as exc:
            logger.warning("proxy: failed to load Codex OAuth credential pool: %s", exc)
            return None

    def _credential_from_entry(self, entry: PooledCredential) -> UpstreamCredential:
        bearer = (
            getattr(entry, "runtime_api_key", None)
            or getattr(entry, "access_token", "")
            or ""
        )
        bearer = str(bearer).strip()
        if not bearer:
            raise RuntimeError(
                "Codex OAuth credential pool entry did not contain an access token. "
                "Re-authenticate with `hermes auth add openai-codex`."
            )

        base_url = (
            getattr(entry, "runtime_base_url", None)
            or getattr(entry, "base_url", None)
            or DEFAULT_CODEX_BASE_URL
        )
        base_url = str(base_url or DEFAULT_CODEX_BASE_URL).strip().rstrip("/")

        return UpstreamCredential(
            bearer=bearer,
            base_url=base_url or DEFAULT_CODEX_BASE_URL,
            expires_at=getattr(entry, "expires_at", None),
        )


__all__ = ["OpenAICodexAdapter"]

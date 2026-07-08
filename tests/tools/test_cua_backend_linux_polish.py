"""Linux polish coverage for the cua-driver computer_use backend."""

from __future__ import annotations

import base64
import struct
import zlib
from typing import Any, cast
from unittest.mock import patch


def _png_b64(width: int = 16, height: int = 12) -> str:
    raw = b"\x00" + (b"\x00\x00\x00" * width)
    data = raw * height
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + kind
            + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        )
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(data))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(png).decode()


class FakeCuaSession:
    def __init__(self):
        self.calls = []
        self.image = _png_b64(32, 24)

    def call_tool(self, name, args, timeout=30.0):
        self.calls.append((name, args))
        if name == "list_windows":
            return {
                "data": "",
                "images": [],
                "structuredContent": {
                    "windows": [
                        {"pid": 100, "window_id": 10, "title": "Desktop", "width": 1024, "height": 768, "x": 0, "y": 0},
                        {"pid": 200, "window_id": 20, "title": "Authorize — Grok | xAI Accounts - Google Chrome", "width": 1024, "height": 728, "x": 0, "y": 0},
                    ]
                },
                "isError": False,
            }
        if name == "get_window_state":
            assert args["pid"] == 200
            return {
                "data": '- [0] frame "Authorize — Grok | xAI Accounts - Google Chrome"',
                "images": [self.image],
                "structuredContent": {
                    "screenshot_width": 1024,
                    "screenshot_height": 728,
                    "elements": [
                        {
                            "element_index": 0,
                            "role": "frame",
                            "label": "Authorize — Grok | xAI Accounts - Google Chrome",
                            "frame": {"x": 0, "y": 0, "w": 1024, "h": 728},
                        },
                        {
                            "element_index": 3,
                            "role": "push button",
                            "label": "Minimize",
                            "frame": {"x": 918, "y": 19, "w": 22, "h": 40},
                        },
                    ],
                },
                "isError": False,
            }
        raise AssertionError(f"unexpected tool {name}")


def _backend_with_fake_session():
    from tools.computer_use.cua_backend import CuaDriverBackend

    backend = CuaDriverBackend()
    backend._session = cast(Any, FakeCuaSession())
    return backend


def test_linux_list_apps_uses_visible_windows_not_process_dump():
    backend = _backend_with_fake_session()
    with patch("tools.computer_use.cua_backend._read_proc_comm", side_effect=lambda pid: "chrome" if pid == 200 else "nemo-desktop"):
        apps = backend.list_apps()

    assert len(apps) == 2
    assert apps[1]["name"] == "Google Chrome"
    assert apps[1]["title"].endswith("Google Chrome")
    assert apps[1]["window_id"] == 20
    assert apps[1]["bounds"] == [0, 0, 1024, 728]


def test_capture_matches_chrome_alias_against_window_title_and_process():
    backend = _backend_with_fake_session()
    with patch("tools.computer_use.cua_backend._read_proc_comm", side_effect=lambda pid: "chrome" if pid == 200 else "nemo-desktop"):
        cap = backend.capture(mode="ax", app="chrome")

    assert cap.app == "Google Chrome"
    assert cap.window_title == "Authorize — Grok | xAI Accounts - Google Chrome"
    assert cap.width == 1024
    assert cap.height == 728
    assert cap.elements[1].bounds == (918, 19, 22, 40)


def test_vision_capture_uses_get_window_state_image_not_removed_screenshot_tool():
    backend = _backend_with_fake_session()
    with patch("tools.computer_use.cua_backend._read_proc_comm", side_effect=lambda pid: "chrome" if pid == 200 else "nemo-desktop"):
        cap = backend.capture(mode="vision", app="Google Chrome")

    tool_names = [name for name, _args in cast(Any, backend._session).calls]
    assert "screenshot" not in tool_names
    assert "get_window_state" in tool_names
    assert cap.png_b64
    assert cap.width == 32
    assert cap.height == 24


def test_focus_app_reports_available_windows_when_no_match():
    backend = _backend_with_fake_session()
    with patch("tools.computer_use.cua_backend._read_proc_comm", side_effect=lambda pid: "chrome" if pid == 200 else "nemo-desktop"):
        result = backend.focus_app("Obsidian")

    assert result.ok is False
    assert "available windows" in result.message
    assert "Google Chrome" in result.message

"""Context/token badge in the chat topbar — honest sources only.

The badge shows the current room's context size next to the single panel
toggle. It must use real provider usage when a stored turn carries it, and
otherwise a clearly marked estimate (characters / 4) from the room's own text.
It never calls a provider, never invents a number, and never draws a ring
percentage without a trusted context limit in config.
"""

from __future__ import annotations

import inspect
import json
import math
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import _context_meter, create_app
from solocorp_app.cost import estimate_tokens
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry),
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    with TestClient(create_app(runtime), base_url=BASE_URL) as test_client:
        yield test_client


def _meter_segment(html: str) -> str:
    match = re.search(r'<span class="context-meter".*?</span>\s*</span>', html, re.S)
    assert match, "context meter missing"
    return match.group(0)


def test_no_meter_without_a_conversation(client) -> None:
    html = client.get("/").text
    assert 'id="contextMeter"' not in html
    assert 'class="context-meter"' not in html


def test_empty_room_hides_the_meter(client, tmp_path: Path) -> None:
    runtime = client.app.state.runtime
    record = runtime.conversations.create("ห้องเปล่า")
    html = client.get(f"/?c={record['id']}").text
    assert 'id="contextMeter"' not in html


def test_meter_estimates_from_room_text_with_marker(client) -> None:
    runtime = client.app.state.runtime
    record = runtime.conversations.create("ห้องทดสอบ")
    user_text = "x" * 400
    assistant_text = "y" * 80
    runtime.conversations.append_turn(record["id"], "user", user_text)
    runtime.conversations.append_turn(record["id"], "assistant", assistant_text)

    html = client.get(f"/?c={record['id']}").text
    segment = _meter_segment(html)
    expected = estimate_tokens(user_text + "\n" + assistant_text)
    assert expected == math.ceil((len(user_text) + 1 + len(assistant_text)) / 4)
    # the estimate is always marked, and the tooltip names its source
    assert "≈ " in segment
    assert f">≈ {expected}<" in segment
    assert "ตัวอักษร/4" in segment
    assert "ไม่ได้เรียก provider" in segment


def test_real_usage_wins_over_the_estimate(client) -> None:
    runtime = client.app.state.runtime
    record = {
        "id": "c-aaaaaaaaaaaa",
        "participant": "axis-ceo",
        "title": "ห้องที่มี usage จริง",
        "created_at": "2026-12-08T00:00:00+00:00",
        "updated_at": "2026-12-08T00:00:00+00:00",
        "turns": [
            {"role": "user", "text": "สวัสดี", "ts": "", "task_id": None},
            {
                "role": "assistant",
                "text": "ตอบ",
                "ts": "",
                "task_id": None,
                "usage": {"prompt_tokens": 636000, "completion_tokens": 12},
            },
        ],
    }
    (runtime.conversations.root / f"{record['id']}.json").write_text(
        json.dumps(record, ensure_ascii=False), encoding="utf-8"
    )

    html = client.get(f"/?c={record['id']}").text
    segment = _meter_segment(html)
    # exact usage, so no estimate marker, and the tooltip says it is real
    assert "636k" in segment
    assert "≈" not in segment
    assert "usage จริงจาก provider" in segment


def test_invalid_usage_falls_back_to_the_marked_estimate() -> None:
    conversation = {
        "turns": [
            {"role": "user", "text": "x" * 40},
            {"role": "assistant", "text": "y", "usage": {"prompt_tokens": True}},
        ]
    }
    meter = _context_meter(conversation)
    assert meter is not None
    assert meter["exact"] is False
    assert meter["display"].startswith("≈ ")


def test_meter_has_no_invented_ring_percentage(client) -> None:
    runtime = client.app.state.runtime
    record = runtime.conversations.create("ห้องวงแหวน")
    runtime.conversations.append_turn(record["id"], "user", "ข้อความจริง")

    html = client.get(f"/?c={record['id']}").text
    segment = _meter_segment(html)
    # no trusted context limit exists in config -> neutral icon, no ring math
    assert "%" not in segment
    assert "progressbar" not in segment
    assert "aria-valuenow" not in segment
    assert "#i-context" in segment


def test_context_meter_is_pure_and_client_has_no_extra_fetch() -> None:
    # It only reads the conversation dict it is given: no runtime, provider
    # or MCP handle can be reached from it.
    params = list(inspect.signature(_context_meter).parameters)
    assert params[0] == "conversation"  # locale is display-only, still pure
    for name in ("app.js", "home.js"):
        js = (STATIC / name).read_text(encoding="utf-8")
        assert "contextMeter" not in js, name

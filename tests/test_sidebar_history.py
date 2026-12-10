"""Sidebar chat history — first 7 shown, the rest behind "show more".

The collapse/expand itself is client-side (``app.js`` owns visibility so the
search filter and the limit never fight over the ``hidden`` attribute); these
tests pin the server contract: every grouped item is rendered with its
position, the toggle exists only past the limit, and the toggle/scroller
styling is shipped.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import _conversation_groups, create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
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
    app = create_app(runtime, install_lifespan=False)
    with TestClient(app, base_url=BASE_URL) as client:
        yield SimpleNamespace(client=client, runtime=runtime)


def _make_chats(runtime: AppRuntime, count: int) -> None:
    for index in range(1, count + 1):
        conversation = runtime.conversations.create(f"แชททดสอบ {index}")
        runtime.conversations.append_turn(conversation["id"], "user", f"ข้อความ {index}")


def test_conversation_groups_keep_all_items_for_expansion() -> None:
    now = datetime.now().astimezone().isoformat()
    entries = [
        {"id": f"c-{index:012d}", "title": f"t{index}", "updated_at": now}
        for index in range(10)
    ]
    groups = _conversation_groups(entries)
    assert sum(len(group["conversations"]) for group in groups) == 10


def test_sidebar_renders_show_more_toggle_past_seven(shell) -> None:
    _make_chats(shell.runtime, 9)
    html = shell.client.get("/").text
    assert 'id="historyList"' in html
    assert 'id="historyShowMore"' in html
    assert "แสดงเพิ่มเติม (อีก 2 รายการ)" in html
    assert 'data-history-index="9"' in html
    assert 'aria-controls="historyList"' in html


def test_sidebar_no_toggle_at_or_below_limit(shell) -> None:
    _make_chats(shell.runtime, 3)
    html = shell.client.get("/").text
    assert 'id="historyList"' in html
    assert 'id="historyShowMore"' not in html


def test_static_assets_implement_limit_and_own_scroller() -> None:
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "HISTORY_LIMIT = 7" in js
    assert "historyShowMore" in js
    assert "applyHistoryVisibility" in js
    assert ".history-list" in css
    assert "overflow-y: auto" in css
    assert ".history-show-more" in css

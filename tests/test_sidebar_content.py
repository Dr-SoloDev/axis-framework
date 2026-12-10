"""P2 — sidebar content: flat main-nav features, settings at the bottom row,
MCP tools button, chat history.

Owner interaction model: every feature is a flat sidebar link that opens its own
full page. No nested menus, no accordions, no feature views inside the panel.
Tools lives inside the MCP hub; the sidebar carries a single button for it.
Home is not a sidebar item: Home and New chat are the same place, and old rooms
stay reachable from history. Settings is not a main-nav item either: its one
link sits in the bottom ``.settings-row`` next to the theme toggle.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import SIDEBAR_ITEMS, create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"
PAGES = (
    ("/", "หน้าแรก"),
    ("/modules", "MCP"),
    ("/catalog", "ตลาด MCP"),
    ("/tasks", "งาน"),
    ("/automations", "ออโตเมชั่น"),
    ("/live", "Live"),
    ("/settings", "ตั้งค่า"),
)


def _runtime(tmp_path: Path):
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
    return runtime, registry


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry = _runtime(tmp_path)
    with TestClient(create_app(runtime), base_url=BASE_URL) as client:
        yield client, runtime, registry, tmp_path


def _sidebar(html: str) -> str:
    match = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
    assert match, "sidebar missing"
    return match.group(0)


# ── flat main-nav features + MCP tools button ──────────────────────────────


def test_sidebar_order_and_labels(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = _sidebar(client.get("/").text)
    anchors = re.findall(
        r'<a class="nav-item[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S
    )
    labels = [
        re.search(r'<span class="label">([^<]+)</span>', body).group(1)
        for _href, body in anchors
    ]

    assert [href for href, _body in anchors] == [
        "/modules#tools",
        "/catalog",
        "/tasks",
        "/automations",
        "/live",
    ]
    assert labels == ["MCP tools", "ตลาด MCP", "งาน", "ออโตเมชั่น", "Live"]
    assert [item["key"] for item in SIDEBAR_ITEMS] == [
        "modules",
        "catalog",
        "tasks",
        "automations",
        "live",
    ]
    # settings survives exactly once in the sidebar: the bottom row link
    assert html.count('href="/settings"') == 1
    row = re.search(r'<div class="settings-row">(.*?)</div>', html, re.S)
    assert row and 'href="/settings"' in row.group(1)


def test_no_nested_menus_or_feature_drawer(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = _sidebar(client.get("/").text)
    for forbidden in (
        "<details",
        "<summary",
        "<select",
        "อื่น ๆ",
        "accordion",
        "dropdown",
    ):
        assert forbidden not in html, forbidden
    assert 'target="_blank"' not in html


def test_every_sidebar_link_is_a_full_page(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    for path, _label in PAGES:
        html = _sidebar(client.get(path).text)
        hrefs = re.findall(r'class="nav-item[^"]*"[^>]*href="([^"]+)"', html)
        assert hrefs == [
            "/modules#tools",
            "/catalog",
            "/tasks",
            "/automations",
            "/live",
        ]
        assert html.count('href="/settings"') == 1, path
        # one MCP tools entry inside the nav; the old middle button is gone
        assert html.count(">MCP tools</span>") == 1, path
        assert 'class="sb-tools-link"' not in html, path


# ── breadcrumb ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("path", "label"), PAGES)
def test_breadcrumb_is_home_then_feature(shell, path, label) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = client.get(path).text
    crumb = re.search(r'<div class="crumb">(.*?)</div>', html, re.S)
    assert crumb, path
    text = " ".join(re.sub(r"<[^>]+>", " ", crumb.group(1)).split())
    if path == "/":
        assert text == "หน้าแรก"
    else:
        assert text == f"หน้าแรก / {label}"


# ── MCP tools button (hub) ─────────────────────────────────────────────────


def test_sidebar_has_mcp_tools_button_and_no_card(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = _sidebar(client.get("/").text)

    assert 'class="nav-item" href="/modules#tools"' in html
    assert re.search(
        r'href="/modules#tools"[^>]*>\s*<svg.*?<span class="label">MCP tools</span>',
        html,
        re.S,
    )
    # the old status card is gone: no counter, names, dot or manage button
    for stale in (
        "sb-tools-link",
        "sb-status",
        "sbStatus",
        "0/12",
        "ยังไม่มี MCP เชื่อมต่อ",
        "จัดการ MCP",
    ):
        assert stale not in html, stale


def test_sidebar_button_does_not_render_connected_data(shell) -> None:
    client, _runtime_, registry, _tmp = shell
    for module_id in ("cfo", "legal", "cto", "product", "sales"):
        registry.record_runtime_state(module_id, "connected")

    html = _sidebar(client.get("/").text)
    assert 'href="/modules#tools"' in html
    assert "5/12" not in html
    assert "sbStatus" not in html
    assert "ยังไม่มี MCP เชื่อมต่อ" not in html


# ── history ────────────────────────────────────────────────────────────────


def _conversation(
    conversation_id: str, title: str, *, when: datetime
) -> dict[str, object]:
    return {
        "id": conversation_id,
        "title": title,
        "created_at": when.isoformat(),
        "updated_at": when.isoformat(),
        "turns": [],
    }


def _write_conversations(root: Path, records: list[dict[str, object]]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for record in records:
        (root / f"{record['id']}.json").write_text(
            json.dumps(record, ensure_ascii=False), encoding="utf-8"
        )
    index = [
        {
            "id": record["id"],
            "title": record["title"],
            "updated_at": record["updated_at"],
        }
        for record in sorted(
            records, key=lambda item: str(item["updated_at"]), reverse=True
        )
    ]
    (root / "index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )


def test_history_groups_conversations_today_yesterday_and_7_days(shell) -> None:
    client, runtime, _registry, _tmp = shell
    root = runtime.conversations.root
    now = datetime.now(timezone.utc)
    _write_conversations(
        root,
        [
            _conversation("c-aaaaaaaaaaaa", "คุยวันนี้", when=now),
            _conversation("c-bbbbbbbbbbbb", "คุยเมื่อวาน", when=now - timedelta(days=1)),
            _conversation("c-cccccccccccc", "คุยสามวันก่อน", when=now - timedelta(days=3)),
            _conversation("c-dddddddddddd", "คุยเดือนก่อน", when=now - timedelta(days=30)),
        ],
    )

    html = _sidebar(client.get("/").text)
    assert "วันนี้" in html
    assert "เมื่อวาน" in html
    assert "7 วันก่อน" in html
    assert "เก่ากว่า" not in html
    assert "คุยวันนี้" in html
    assert "คุยสามวันก่อน" in html
    assert "คุยเดือนก่อน" not in html


def test_history_item_is_the_conversation_title(shell) -> None:
    client, runtime, _registry, _tmp = shell
    long_title = "x" * 40
    _write_conversations(
        runtime.conversations.root,
        [_conversation("c-eeeeeeeeeeee", long_title, when=datetime.now(timezone.utc))],
    )

    html = _sidebar(client.get("/").text)
    item = re.search(r'<a class="history-item[^"]*"[^>]*>(.*?)</a>', html, re.S)
    assert item, "history item missing"
    text = " ".join(item.group(1).split())
    assert text == long_title
    assert len(text) == 40


def test_history_keeps_the_search_box(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = _sidebar(client.get("/").text)
    assert 'id="historySearch"' in html
    assert "ค้นหาประวัติแชท" in html


def test_history_links_to_the_conversation_thread(shell) -> None:
    client, runtime, _registry, _tmp = shell
    _write_conversations(
        runtime.conversations.root,
        [_conversation("c-ffffffffffff", "เปิดเธรดนี้", when=datetime.now(timezone.utc))],
    )

    html = _sidebar(client.get("/").text)
    assert 'href="/?c=c-ffffffffffff"' in html
    thread = client.get("/?c=c-ffffffffffff")
    assert thread.status_code == 200
    assert "เปิดเธรดนี้" in thread.text


def test_history_empty_state_hides_group_headings(shell) -> None:
    client, _runtime_, _registry, _tmp = shell
    html = _sidebar(client.get("/").text)
    assert "ยังไม่มีประวัติแชท" in html
    for label in ("วันนี้", "เมื่อวาน", "7 วันก่อน"):
        assert f'<div class="group-label">{label}</div>' not in html

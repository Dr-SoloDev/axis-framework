"""P1e — MCP hub: sidebar button, /tools redirect, modules + tools sections."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import NAV_ITEMS, create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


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


def _sidebar(html: str) -> str:
    match = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
    assert match, "sidebar missing"
    return match.group(0)


def test_sidebar_has_main_features_and_one_mcp_tools_button(client) -> None:
    html = client.get("/").text
    sidebar = _sidebar(html)
    hrefs = re.findall(r'class="nav-item[^"]*"[^>]*href="([^"]+)"', sidebar)

    # main nav carries no settings item; the single /settings link is the
    # bottom .settings-row one (NAV_ITEMS itself still includes settings,
    # which MOBILE_TABS is sourced from — asserted below).
    assert hrefs == ["/modules#tools", "/catalog", "/tasks", "/automations", "/live"]
    assert sidebar.count('href="/settings"') == 1
    assert [item["key"] for item in NAV_ITEMS] == [
        "home",
        "modules",
        "catalog",
        "tasks",
        "automations",
        "live",
        "settings",
    ]
    assert 'href="/modules#tools"' in sidebar
    assert "MCP tools" in sidebar
    assert 'class="sb-tools-link"' not in sidebar
    # no leftover card: no status ids, counter, dot or fallback copy
    for stale in (
        "sb-status",
        "sbStatus",
        "MCP พร้อมใช้งาน",
        "ยังไม่มี MCP เชื่อมต่อ",
        "จัดการ MCP",
    ):
        assert stale not in sidebar, stale
    assert re.search(r"\b\d+/\d+\b", sidebar) is None


def test_tools_route_redirects_to_hub_anchor(client) -> None:
    response = client.get("/tools", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == "/modules#tools"


def test_hub_has_overview_modules_and_tools_sections(client) -> None:
    html = client.get("/modules").text

    assert "<h1>MCP hub</h1>" in html
    for count in ("total", "enabled", "connected", "error"):
        assert f'data-count="{count}"' in html
    assert 'id="modules"' in html and 'id="tools"' in html
    assert 'data-hub-tab="modules"' in html and 'data-hub-tab="tools"' in html
    assert 'href="#tools"' in html
    assert 'id="tools-search"' in html
    assert "<script>" not in html
    assert "/static/app.js" in html


# ── status pill: hub ↔ last chat (per tab, validated) ─────────────────────
# The server-rendered default is always /modules; app.js upgrades the pill on
# the hub to go back to the last chat room this tab used, or Home. These are
# static/behavioural assertions over the shipped JS, in the style of
# test_unified_shell.py (no JS runtime in CI).

STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"


def _status_pill_block() -> str:
    """The dedicated IIFE in app.js that owns the pill destination."""
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    start = js.index("// MCP status pill")
    return js[start : js.index("})();", start) + len("})();")]


def test_hub_pill_default_before_js_is_still_the_hub(client) -> None:
    """No-JS baseline: both pills render /modules with the hub label. The
    in-browser upgrade on the hub is asserted below on the JS itself."""
    html = client.get("/modules").text
    pill = re.search(r'<a\b[^>]*id="homeStatusPill"[^>]*>.*?</a>', html, re.S)
    assert pill, "topbar status pill missing"
    assert 'href="/modules"' in pill.group(0)
    assert 'title="ไปหน้า MCP hub"' in pill.group(0)

    mobile = re.search(r'<a\b[^>]*class="mh-status[^"]*"[^>]*>.*?</a>', html, re.S)
    assert mobile, "mobile status pill missing"
    assert 'href="/modules"' in mobile.group(0)
    assert 'title="ไปหน้า MCP hub"' in mobile.group(0)


def test_status_pill_remembers_only_a_valid_chat_url() -> None:
    block = _status_pill_block()
    # per-tab storage only: sessionStorage, never localStorage
    assert 'var LAST_CHAT_KEY = "axis-last-chat";' in block
    assert "sessionStorage.getItem(LAST_CHAT_KEY)" in block
    assert "sessionStorage.setItem(LAST_CHAT_KEY" in block
    assert "localStorage" not in block
    # remembered only from the chat page itself, after validating the id
    assert 'window.location.pathname === "/"' in block
    assert 'new URLSearchParams(window.location.search).get("c")' in block
    assert "/^c-[a-f0-9]{12}$/" in block
    # canonical path+search is stored, never an origin or extra params
    assert 'writeLastChat("/?c=" + chatId)' in block
    # every read is validated again before the value can become an href
    assert r"/^\/\?c=(c-[a-f0-9]{12})$/" in block
    assert "LAST_CHAT_RE.test(value)" in block


def test_hub_pill_returns_to_last_chat_or_home() -> None:
    block = _status_pill_block()
    # pathname only, so /modules#tools is the hub too
    assert 'window.location.pathname === "/modules"' in block
    # stored (validated) room first, Home as the fallback
    assert 'lastChat || "/"' in block
    assert '"กลับไปแชทล่าสุด"' in block
    assert '"กลับไปหน้าแรก"' in block
    # not history.back(): the destination is the remembered room even when
    # the previous history entry is something else
    assert "history.back" not in block
    assert "window.history" not in block


def test_non_hub_pages_keep_the_mcp_hub_destination() -> None:
    block = _status_pill_block()
    # Localized: the label comes from the pill's data-label-hub attribute.
    assert 'setDestination(pill, "/modules"' in block
    assert "pillLabels.labelHub" in block


def test_both_status_pills_are_targeted_and_tabs_are_untouched() -> None:
    block = _status_pill_block()
    # desktop topbar pill + mobile header pill share the one rule
    assert 'document.getElementById("homeStatusPill")' in block
    assert 'document.querySelector(".mh-status")' in block
    # the mobile tab bar is a separate nav and must not be touched
    assert "mobile-tab" not in block
    assert "mobile-tabs" not in block


def test_home_polling_never_rewrites_the_pill_href() -> None:
    home_js = (STATIC / "home.js").read_text(encoding="utf-8")
    # the 10s summary refresh only repaints class + label text...
    assert "pill.className = 'status-pill status-pill--' + data.status_tone" in home_js
    assert "label.textContent = data.status_label" in home_js
    # ...it never touches the destination set by app.js
    assert "pill.setAttribute" not in home_js
    assert "pill.href" not in home_js
    assert ".href =" not in home_js
    # and the pill rule itself has no timer that could flip it back
    block = _status_pill_block()
    assert "setInterval" not in block
    assert "setTimeout" not in block


# ── locked AXIS defaults: one block on top, no off switch ───────────────────


def _desktop_panel(html: str) -> str:
    """The desktop card view (core block + other grid), without the legacy grid."""

    start = html.index('class="modules-pc"')
    return html[start : html.index("modules-legacy")]


def test_hub_shows_the_locked_defaults_as_one_block_first(client) -> None:
    html = client.get("/modules").text
    desktop = _desktop_panel(html)

    ids = re.findall(r'data-module="([^"]+)"', desktop)
    assert ids[:3] == ["solocorp", "central-bus", "cto"]
    assert len(ids) == len(set(ids)) == 13

    assert "ค่าเริ่มต้นของ AXIS" in desktop
    assert "data-core-modules" in desktop
    assert "ล็อก" in desktop
    assert 'aria-disabled="true"' in desktop
    for module_id in ("solocorp", "central-bus", "cto"):
        assert f'data-locked="{module_id}"' in desktop
        # display-only: no form can post a toggle for a locked module
        assert f'action="/modules/{module_id}/toggle"' not in html
        # health check is not a toggle and stays available
        assert f'action="/modules/{module_id}/check"' in html
    # every other module keeps the normal working toggle
    assert 'action="/modules/content-creator/toggle"' in html


def test_legacy_grid_has_no_second_toggle_path_for_the_defaults(client) -> None:
    html = client.get("/modules").text
    legacy = html[html.index("modules-legacy") :]

    for module_id in ("solocorp", "central-bus", "cto"):
        assert f'action="/modules/{module_id}/toggle"' not in legacy
        assert f'data-locked="{module_id}"' in legacy
        assert f'action="/modules/{module_id}/check"' in legacy
    assert 'action="/modules/content-creator/toggle"' in legacy


def test_search_still_filters_the_core_cards(client) -> None:
    html = client.get("/modules").text
    desktop = _desktop_panel(html)

    for module_id in ("solocorp", "central-bus", "cto"):
        assert f'data-module="{module_id}"' in desktop
    # the filter selects every desktop card, core block included
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'document.querySelectorAll(".modules-pc .module-card-v2")' in js

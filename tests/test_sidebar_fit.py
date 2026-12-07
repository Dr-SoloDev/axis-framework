"""P1d — sidebar must not clip the nav items on short desktop viewports.

The browser is the real judge (screenshots in
``bus/evidence/2026-12-05/p1d-sidebar-fit``); these tests pin the markup contract
and the CSS rule that makes the top block content-sized at ≤900px height.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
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


def test_sidebar_has_all_four_main_links_in_order(client) -> None:
    html = client.get("/").text
    nav = re.search(r'<nav class="nav"[^>]*>(.*?)</nav>', html, re.S)
    assert nav, "sidebar nav missing"
    hrefs = re.findall(r'class="nav-item[^"]*"[^>]*href="([^"]+)"', nav.group(1))
    assert hrefs == [
        "/",
        "/modules#tools",
        "/tasks",
        "/live",
    ]
    # settings is not a main-nav item; its one link is the bottom-row one
    aside = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
    assert aside and aside.group(0).count('href="/settings"') == 1


def test_short_viewport_rule_gives_the_top_block_its_content_height() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    match = re.search(
        r"@media \(min-width: 721px\) and \(max-height: 900px\) \{(.*?)\n  \}",
        css,
        re.S,
    )
    assert match, "short-viewport sidebar rule missing"
    block = match.group(1)

    # content-sized top: nav + MCP card are not squeezed into half the viewport
    assert ".sb-top { flex: 0 0 auto; overflow: visible; }" in block
    # short heights use the same whole-bar flow: nothing shrinks or clips,
    # the bottom group keeps its content height after the history, and no
    # nested scroller returns — the sidebar bar itself scrolls
    assert ".sb-bottom { flex: 1 0 auto; overflow: visible; }" in block
    assert ".history { flex: 0 0 auto; overflow: visible; }" in block
    assert ".settings { flex: 0 0 auto; margin-top: auto; overflow: visible; }" in block
    assert "overflow: auto" not in block

    # the rule is scoped to short desktop heights (>=721px wide only)
    assert "max-height: 900px" in match.group(0)
    assert "min-width: 721px" in match.group(0)

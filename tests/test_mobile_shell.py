"""M1 — mobile shell: bottom tab bar (≤720px) without touching desktop.

Contract (AXIS-HOME-DESIGN-v1 §1/§2/§6):

* four tabs — Home · MCP · งาน · Settings — sourced from ``NAV_ITEMS``;
* exactly one ``aria-current="page"`` on the matching page (and /tasks, which is
  not a tab, has none);
* the bar is markup + CSS only: no inline ``<script>``;
* the CSS is media-scoped so the >900px layout is unchanged.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import MOBILE_TABS, create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"
TEMPLATES = Path(__file__).resolve().parents[1] / "solocorp_app" / "templates"


class _TabParser(HTMLParser):
    """Collect anchors inside ``<nav class="mobile-tabs">``."""

    def __init__(self) -> None:
        super().__init__()
        self.in_nav = False
        self.nav_label: str | None = None
        self.tabs: list[dict[str, str | None]] = []
        self._current: dict[str, str | None] | None = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "nav" and "mobile-tabs" in (attributes.get("class") or ""):
            self.in_nav = True
            self.nav_label = attributes.get("aria-label")
        elif self.in_nav and tag == "a":
            self._current = {
                "href": attributes.get("href"),
                "aria_current": attributes.get("aria-current"),
                "class": attributes.get("class"),
            }
            self.tabs.append(self._current)

    def handle_endtag(self, tag):
        if tag == "a":
            self._current = None
        elif tag == "nav" and self.in_nav:
            self.in_nav = False


def _tabs(html: str) -> _TabParser:
    parser = _TabParser()
    parser.feed(html)
    return parser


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


def test_mobile_tabs_are_sourced_from_nav_items() -> None:
    keys = [item["key"] for item in MOBILE_TABS]
    assert keys == ["home", "modules", "tasks", "settings"]
    assert [item["href"] for item in MOBILE_TABS] == [
        "/",
        "/modules",
        "/tasks",
        "/settings",
    ]


@pytest.mark.parametrize(
    ("path", "href"),
    [
        ("/", "/"),
        ("/modules", "/modules"),
        ("/tasks", "/tasks"),
        ("/settings", "/settings"),
    ],
)
def test_each_tab_page_marks_exactly_its_own_tab(client, path, href) -> None:
    parser = _tabs(client.get(path).text)

    assert parser.nav_label == "หลัก"
    active = [tab for tab in parser.tabs if tab["aria_current"] == "page"]
    assert len(active) == 1
    assert active[0]["href"] == href
    assert "is-active" in (active[0]["class"] or "")


def test_tasks_page_marks_the_tasks_tab(client) -> None:
    parser = _tabs(client.get("/tasks").text)
    assert len(parser.tabs) == 4
    active = [tab for tab in parser.tabs if tab["aria_current"] == "page"]
    assert [tab["href"] for tab in active] == ["/tasks"]


def test_markup_has_four_tabs_with_icon_and_label(client) -> None:
    html = client.get("/").text
    parser = _tabs(html)

    assert len(parser.tabs) == 4
    for tab in parser.tabs:
        assert tab["href"] in {"/", "/modules", "/tasks", "/settings"}
    labels = re.findall(r'<span class="mobile-tab__label">([^<]+)</span>', html)
    assert labels == ["Home", "MCP", "งาน", "ตั้งค่า"]
    assert html.count('class="mobile-tab__icon"') == 4


def test_pages_have_no_inline_script(client) -> None:
    for path in ("/", "/modules", "/tasks", "/settings"):
        html = client.get(path).text
        assert "<script>" not in html, path
        # only self-hosted files are allowed
        for src in re.findall(r'<script src="([^"]+)"', html):
            assert src.startswith("/static/"), (path, src)


def test_mobile_css_is_media_scoped_and_accessible() -> None:
    css = (STATIC / "mobile.css").read_text(encoding="utf-8")

    # hidden by default; only shown inside the ≤720px block
    assert ".mobile-tabs {\n  display: none;\n}" in css
    assert "@media (max-width: 720px)" in css

    # tap target + safe area + focus ring
    assert "min-height: 44px" in css
    assert "min-width: 44px" in css
    assert "env(safe-area-inset-bottom" in css
    assert ":focus-visible" in css
    assert "prefers-reduced-motion: reduce" in css

    # the bar must not overlap content
    assert "calc(56px + env(safe-area-inset-bottom" in css

    # desktop shell elements are hidden only inside the mobile block
    mobile_block = css.split("@media (max-width: 720px)", 1)[1]
    assert ".topbar .nav" in mobile_block
    # the sidebar is the mobile drawer now (CEO decision): home.css owns its
    # closed transform, mobile.css stacks it above the bottom tab bar
    assert ".app.sb-open .sidebar" in mobile_block


def test_tab_bar_partial_has_no_script_or_style() -> None:
    partial = (TEMPLATES / "_mobile_tabs.html").read_text(encoding="utf-8")
    assert "<script" not in partial
    assert "<style" not in partial

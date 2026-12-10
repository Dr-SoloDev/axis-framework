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
# Every ::-webkit-scrollbar rule must be scoped to one of these scrollers;
# a bare pseudo-element rule would restyle every scrollbar in the app.
SCROLLBAR_SCOPES = (".sidebar", "#threadTurns", ".rp-body")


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


def test_sidebar_has_all_main_links_in_order(client) -> None:
    html = client.get("/").text
    nav = re.search(r'<nav class="nav"[^>]*>(.*?)</nav>', html, re.S)
    assert nav, "sidebar nav missing"
    hrefs = re.findall(r'class="nav-item[^"]*"[^>]*href="([^"]+)"', nav.group(1))
    assert hrefs == [
        "/modules#tools",
        "/catalog",
        "/tasks",
        "/automations",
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
    # the bottom group keeps its content height after the history, and the
    # history list is the one allowed nested scroller (Owner request
    # 2026-12-10: long chat history scrolls inside its own box).
    assert ".sb-bottom { flex: 1 0 auto; overflow: visible; }" in block
    assert ".history { flex: 0 0 auto; overflow: visible; }" in block
    assert ".settings { flex: 0 0 auto; margin-top: auto; overflow: visible; }" in block
    assert ".history-list" in css
    assert "overflow-y: auto" in css

    # the rule is scoped to short desktop heights (>=721px wide only)
    assert "max-height: 900px" in match.group(0)
    assert "min-width: 721px" in match.group(0)


def test_sidebar_scrollbar_is_thin_and_auto_hides() -> None:
    """The sidebar bar's scrollbar is a thin, auto-hiding overlay-like thumb.

    At rest the thumb is invisible (the bar still scrolls); it appears while
    the pointer is over the sidebar and strengthens over the thumb itself.
    Chromium (the in-app browser) gets the ::-webkit-scrollbar path; the
    standard scrollbar-width/color fallback is for browsers without it.
    """
    css = (STATIC / "home.css").read_text(encoding="utf-8")

    def rule(selector: str) -> str:
        matches = re.findall(
            r"(?<![\w-])" + re.escape(selector) + r"\s*\{([^}]*)\}", css
        )
        assert matches, selector
        return "\n".join(matches)

    # Chromium path: 6px wide, transparent track, rounded thumb hidden at rest
    assert "width: 6px" in rule(".sidebar::-webkit-scrollbar")
    assert "background: transparent" in rule(".sidebar::-webkit-scrollbar-track")
    thumb = rule(".sidebar::-webkit-scrollbar-thumb")
    assert "background: transparent" in thumb, "thumb must be invisible at rest"
    assert "border-radius: 999px" in thumb
    # appears on sidebar hover, stronger over the thumb itself
    assert "background: var(--faint)" in rule(".sidebar:hover::-webkit-scrollbar-thumb")
    assert "background: var(--muted)" in rule(".sidebar::-webkit-scrollbar-thumb:hover")

    # no layout jump when the thumb appears: the gutter is always reserved
    assert "scrollbar-gutter: stable" in rule(".sidebar")

    # standard-property fallback, gated so Chromium keeps the webkit rules
    # (Chromium drops ::-webkit-scrollbar once scrollbar-width/color are set)
    fallback = css[css.index("@supports not selector(::-webkit-scrollbar)") :]
    assert "scrollbar-width: thin" in fallback
    assert "scrollbar-color: transparent transparent" in fallback
    assert "scrollbar-color: var(--faint) transparent" in fallback

    # scoped to the sidebar: no floating ::-webkit-scrollbar rule anywhere
    for line in css.splitlines():
        stripped = line.strip()
        if "::-webkit-scrollbar" in stripped and "{" in stripped:
            if stripped.startswith("@"):
                continue  # the @supports gate itself
            assert stripped.startswith(SCROLLBAR_SCOPES), line


def test_chat_and_right_panel_scrollbars_share_the_sidebar_style() -> None:
    """#threadTurns (chat board) and .rp-body (tool panel) reuse the sidebar
    scrollbar: 6px, transparent track, thumb hidden until the container is
    hovered, stronger over the thumb, with a scoped standard-property
    fallback. .rightpanel itself is overflow: hidden, so .rp-body is the
    real panel scroller."""
    css = (STATIC / "home.css").read_text(encoding="utf-8")

    def rule(selector: str) -> str:
        matches = re.findall(
            r"(?<![\w-])" + re.escape(selector) + r"\s*\{([^}]*)\}", css
        )
        assert matches, selector
        return "\n".join(matches)

    for scroller in ("#threadTurns", ".rp-body"):
        # Chromium path: 6px wide, transparent track, rounded thumb hidden
        assert "width: 6px" in rule(f"{scroller}::-webkit-scrollbar")
        assert "background: transparent" in rule(f"{scroller}::-webkit-scrollbar-track")
        thumb = rule(f"{scroller}::-webkit-scrollbar-thumb")
        assert "background: transparent" in thumb, (
            f"{scroller} thumb must be invisible at rest"
        )
        assert "border-radius: 999px" in thumb
        # appears on container hover, stronger over the thumb itself
        assert "background: var(--faint)" in rule(
            f"{scroller}:hover::-webkit-scrollbar-thumb"
        )
        assert "background: var(--muted)" in rule(
            f"{scroller}::-webkit-scrollbar-thumb:hover"
        )
        # scoped standard-property fallback, not a global scrollbar rule
        assert "scrollbar-width: thin" in rule(scroller)
        assert "scrollbar-color: transparent transparent" in rule(scroller)
        assert "scrollbar-color: var(--faint) transparent" in rule(f"{scroller}:hover")

    # the panel scroller is .rp-body; .rightpanel never scrolls itself
    assert "overflow: hidden" in rule(".rightpanel")

    # no floating ::-webkit-scrollbar rule without a leading selector
    for line in css.splitlines():
        stripped = line.strip()
        if "::-webkit-scrollbar" in stripped and "{" in stripped:
            if stripped.startswith("@"):
                continue
            assert stripped.startswith(SCROLLBAR_SCOPES), line

    # the sidebar rules are still intact next to the new ones
    assert "width: 6px" in rule(".sidebar::-webkit-scrollbar")
    assert "background: transparent" in rule(".sidebar::-webkit-scrollbar-thumb")
    assert "background: var(--faint)" in rule(".sidebar:hover::-webkit-scrollbar-thumb")
    assert "background: var(--muted)" in rule(".sidebar::-webkit-scrollbar-thumb:hover")

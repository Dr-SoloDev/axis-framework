"""P1b-1 — unified shell: one sidebar + one topbar on every page.

Every page extends ``base.html``: sidebar (shown ↔ hidden by the one topbar
toggle), topbar with the shared
status pill, and a single content column. The old horizontal top nav must be
gone; the right panel exists only on pages that enable it (Home).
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
REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "solocorp_app" / "static"

PAGES = (
    ("/", "home"),
    ("/modules", "modules"),
    ("/catalog", "catalog"),
    ("/tasks", "tasks"),
    ("/automations", "automations"),
    ("/settings", "settings"),
    ("/live", "live"),
)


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


def _sidebar_nav(html: str) -> list[dict[str, str | None]]:
    block = re.search(r'<nav class="nav"[^>]*>(.*?)</nav>', html, re.S)
    assert block, "sidebar nav missing"
    anchors = re.findall(r"<a\b[^>]*>", block.group(1), re.S)
    result = []
    for anchor in anchors:
        result.append(
            {
                "href": re.search(r'href="([^"]+)"', anchor).group(1),
                "current": "aria-current" in anchor,
                "class": re.search(r'class="([^"]*)"', anchor).group(1),
            }
        )
    return result


def test_every_page_has_one_sidebar_and_topbar(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        assert html.count('class="sidebar"') == 1, path
        assert html.count('class="topbar"') == 1, path
        # the old in-sidebar collapse button went away with the brand row;
        # #mobileSidebar in the topbar is the remaining sidebar toggle
        assert 'id="collapseBtn"' not in html, path
        assert 'id="mobileSidebar"' in html, path
        assert 'id="themeBtn"' in html, path
        assert 'id="historySearch"' in html, path
        assert 'href="/modules#tools"' in html, path
        assert 'class="sb-tools-link"' not in html, path
        assert 'class="crumb"' in html, path
        assert 'class="mobile-header"' in html, path


def test_topbar_status_pill_is_a_link_to_the_mcp_hub(client) -> None:
    # /modules is excluded: on the hub itself app.js upgrades the pill to go
    # back to the last chat (or Home) in the browser. The server-rendered
    # default there is still /modules, asserted in test_mcp_hub.py. On every
    # normal page the pill is the shortcut into the hub.
    for path, _key in PAGES:
        if path == "/modules":
            continue
        html = client.get(path).text
        pill = re.search(r'<a\b[^>]*id="homeStatusPill"[^>]*>.*?</a>', html, re.S)
        assert pill, path
        anchor = pill.group(0)
        assert 'href="/modules"' in anchor, path
        assert 'class="status-pill status-pill--' in anchor, path
        assert 'aria-live="polite"' in anchor, path
        assert 'id="homeStatusLabel"' in anchor, path
        assert "ไปหน้า MCP hub" in anchor, path


def test_old_horizontal_nav_is_gone(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        assert 'class="nav-link"' not in html, path
        assert '<header class="topbar">\n      <div class="brand"' not in html, path


def _settings_row_link(html: str) -> str:
    """The single bottom-row settings anchor in the sidebar (``None``-safe lookup)."""
    aside = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
    assert aside, "sidebar missing"
    row = re.search(r'<div class="settings-row">(.*?)</div>', aside.group(0), re.S)
    assert row, "settings row missing"
    anchors = re.findall(r'<a\b[^>]*href="/settings"[^>]*>', row.group(1), re.S)
    assert len(anchors) == 1, anchors
    return anchors[0]


def test_sidebar_active_state_matches_page(client) -> None:
    for path, key in PAGES:
        html = client.get(path).text
        nav = _sidebar_nav(html)
        active = [item for item in nav if item["current"]]
        # Settings has no main-nav item any more: on /settings the main nav
        # carries no current item and the bottom-row link is the active one.
        if key == "settings":
            assert active == [], path
            link = _settings_row_link(html)
            assert 'class="settings-item icon-only active"' in link, path
            assert 'aria-current="page"' in link, path
            continue
        if key == "home":
            # Home is not a sidebar item any more (Home and New chat are the
            # same place): no main-nav item claims to be current.
            assert active == [], path
            continue
        assert len(active) == 1, path
        href = {item["href"] for item in active}
        expected = {
            "modules": "/modules#tools",
            "catalog": "/catalog",
            "tasks": "/tasks",
            "automations": "/automations",
            "live": "/live",
        }[key]
        assert href == {expected}, path
        assert "active" in (active[0]["class"] or "")
        # ...and the bottom settings link must not claim to be current.
        link = _settings_row_link(html)
        assert "active" not in link, path
        assert "aria-current" not in link, path


def test_sidebar_lists_the_nav_items_once(client) -> None:
    nav = _sidebar_nav(client.get("/").text)
    assert [item["href"] for item in nav] == [
        "/modules#tools",
        "/catalog",
        "/tasks",
        "/automations",
        "/live",
    ]


def test_sidebar_has_no_top_search_or_brand_row(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        aside = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
        assert aside, path
        sidebar = aside.group(0)
        # brand row removed entirely from the sidebar
        assert "sb-head" not in sidebar, path
        assert 'class="brand' not in sidebar, path
        assert "brand-mark" not in sidebar, path
        assert "Local workspace" not in sidebar, path
        assert 'id="collapseBtn"' not in sidebar, path
        # the top MCP/task/history search box is gone: the only search
        # field left in the sidebar is the history one
        assert 'class="sb-search"' not in sidebar, path
        assert "ค้นหา MCP, งาน, ประวัติ..." not in sidebar, path
        assert "<kbd>⌘K</kbd>" not in sidebar, path
        assert sidebar.count('id="historySearch"') == 1, path
        # the main nav is the first thing inside .sb-top
        assert re.search(r'<div class="sb-top">\s*<nav class="nav"', sidebar), path
        # main nav and bottom settings link are untouched (Home removed)
        assert [item["href"] for item in _sidebar_nav(html)] == [
            "/modules#tools",
            "/catalog",
            "/tasks",
            "/automations",
            "/live",
        ], path
        assert sidebar.count('href="/settings"') == 1, path
        assert sidebar.index('class="settings-row"') < sidebar.index(
            'href="/settings"'
        ), path


def test_sidebar_has_exactly_one_settings_link_at_the_bottom(client) -> None:
    # Exactly one /settings link inside <aside class="sidebar">, and it is the
    # bottom .settings-row one — on the home page and on /settings itself.
    for path in ("/", "/settings"):
        html = client.get(path).text
        aside = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
        assert aside, path
        sidebar = aside.group(0)
        assert sidebar.count('href="/settings"') == 1, path
        assert [item["href"] for item in _sidebar_nav(html)] == [
            "/modules#tools",
            "/catalog",
            "/tasks",
            "/automations",
            "/live",
        ], path
        # the surviving link is the one inside .settings-row, after the nav
        assert sidebar.index('class="settings-row"') < sidebar.index(
            'href="/settings"'
        ), path
        _settings_row_link(html)


def test_right_panel_only_on_home(client) -> None:
    home = client.get("/").text
    assert 'id="rightpanel"' in home
    assert 'id="panelBtn"' in home
    for path in ("/modules", "/tasks", "/settings", "/live"):
        html = client.get(path).text
        assert 'id="rightpanel"' not in html, path
        assert 'id="panelBtn"' not in html, path


def test_topbar_toggle_starts_expanded_and_is_the_only_toggle(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        # exactly one topbar toggle, and aria-expanded is present from the
        # first render (server default: sidebar open on desktop)
        assert html.count('id="mobileSidebar"') == 1, path
        assert _panel_aria(html, "mobileSidebar") == "true", path
        assert 'id="collapseBtn"' not in html, path


def test_hide_is_persisted_migrates_legacy_and_hides_fully_on_desktop() -> None:
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "axis-sidebar" in js
    assert "SIDEBAR_KEY" in js
    assert "sb-hidden" in js
    # the old 72px rail state is gone end to end
    assert "sb-collapsed" not in js
    assert "setSidebarCollapsed" not in js
    # no dangling reference to the removed in-sidebar button; the topbar
    # toggle (#mobileSidebar) and the mobile header toggle
    # (#mobileNavToggle) share one handler: desktop hide/show, mobile drawer
    assert "collapseBtn" not in js
    assert 'document.getElementById("mobileNavToggle")' in js
    assert re.search(
        r"sidebarToggles\.forEach\(function \(toggle\).*?"
        r'setSidebarHidden\(!app\.classList\.contains\("sb-hidden"\)\)',
        js,
        re.S,
    )
    assert 'app.classList.toggle("sb-open")' in js
    assert "sbBackdrop" in js
    # aria-expanded is synced on load, on toggle and on drawer close —
    # never left as null until the first click
    assert 'toggle.setAttribute("aria-expanded", String(open))' in js
    assert "syncSidebarToggleAria" in js
    # persistence round-trips the new values under the unchanged key
    assert 'localStorage.setItem(SIDEBAR_KEY, hidden ? "hidden" : "expanded")' in js
    assert "localStorage.getItem(SIDEBAR_KEY)" in js
    # legacy "collapsed" (rail era) reads as hidden and migrates to "hidden"
    assert 'storedSidebar === "collapsed"' in js
    assert 'localStorage.setItem(SIDEBAR_KEY, "hidden")' in js

    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "--sidebar-w: 72px" not in css
    assert ".app.sb-collapsed" not in css
    # hidden on desktop: sidebar + left resizer leave the layout entirely
    # (display:none also removes them from the tab order) and the main
    # column takes the freed width — no rail in either panel state
    assert ".app.sb-hidden .sidebar { display: none; }" in css
    assert ".app.sb-hidden .resizer-left { display: none; }" in css
    assert (
        ".app.sb-hidden { --sidebar-w: 0px; "
        "grid-template-columns: minmax(0, 1fr) 4px var(--panel-w); }"
    ) in css
    assert (
        ".app.sb-hidden.rp-closed { grid-template-columns: minmax(0, 1fr) 0 0; }"
    ) in css
    # the hidden rules are desktop-scoped so the <=720px drawer still works:
    # they sit inside the min-width:721px block, and no sb-hidden rule
    # leaks into the max-width:720px block
    hidden_media_at = css.index("@media (min-width: 721px)")
    hidden_sidebar_at = css.index(".app.sb-hidden .sidebar { display: none; }")
    hidden_resizer_at = css.index(".app.sb-hidden .resizer-left { display: none; }")
    assert hidden_media_at < hidden_sidebar_at < hidden_resizer_at
    mobile_tail = css.split("@media (max-width: 720px)", 1)[1]
    assert ".app.sb-hidden" not in mobile_tail
    assert ".app.sb-open .sidebar { transform: none; }" in css
    # brand-row styles are gone; the top search box is gone too (the only
    # sidebar search is the history input below)
    assert ".sb-head" not in css
    assert ".sb-collapse {" not in css
    assert ".sb-collapse:" not in css
    assert ".brand-mark" not in css
    assert ".sb-search" not in css
    # hero mark in the middle of Home is not the sidebar brand row: it stays
    assert ".hero-mark" in css


def test_sb_hidden_main_is_pinned_to_the_fluid_column() -> None:
    """Regression: at 940px with the sidebar hidden, ``main.main`` measured
    0px wide in the browser. Root cause: ``display:none`` siblings generate
    no grid items, so auto-placement dropped ``.main`` into the first track
    of the old ``0 0 minmax(0, 1fr) …`` template — the ghost 0 track left
    behind for the removed sidebar. The hidden template now starts at the
    fluid track and every remaining item is pinned to its column."""
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    # no ghost leading 0 tracks survive anywhere in the sheet
    assert "grid-template-columns: 0 0" not in css
    # desktop multi-column sb-hidden templates: fluid main track first,
    # in both right-panel states (regex, not line numbers)
    assert re.search(
        r"\.app\.sb-hidden\s*\{[^}]*grid-template-columns:\s*"
        r"minmax\(0,\s*1fr\)\s+4px\s+var\(--panel-w\)\s*;",
        css,
    )
    assert re.search(
        r"\.app\.sb-hidden\.rp-closed\s*\{[^}]*grid-template-columns:\s*"
        r"minmax\(0,\s*1fr\)\s+0\s+0\s*;",
        css,
    )
    # explicit placement for every remaining in-flow item — main can never
    # be auto-placed into a 0-width or implicit track when hidden
    assert ".app.sb-hidden .main { grid-column: 1; }" in css
    assert ".app.sb-hidden .resizer-right { grid-column: 2; }" in css
    assert ".app.sb-hidden .rightpanel { grid-column: 3; }" in css
    # the pin lives in the >=721px block (before the <=900px block), so it
    # also covers the single-column range instead of leaking into mobile
    hidden_media_at = css.index("@media (min-width: 721px)")
    main_pin_at = css.index(".app.sb-hidden .main { grid-column: 1; }")
    tablet_media_at = css.index("@media (max-width: 900px)")
    assert hidden_media_at < main_pin_at < tablet_media_at
    # <=900px: sb-hidden collapses to one fluid track, so column 1 (where
    # .main is pinned) is that fluid track there too
    tablet = css.split("@media (max-width: 900px)", 1)[1].split(
        "@media (max-width: 720px)", 1
    )[0]
    assert (
        ".app.sb-hidden, .app.sb-hidden.rp-closed "
        "{ grid-template-columns: minmax(0, 1fr); }"
    ) in tablet
    # <=720px drawer untouched: no sb-hidden rule in the mobile block, and
    # the sole 1fr track still holds .main (sidebar is fixed, resizer gone)
    mobile_tail = css.split("@media (max-width: 720px)", 1)[1]
    assert ".app.sb-hidden" not in mobile_tail
    assert ".app, .app.rp-closed { grid-template-columns: 1fr; }" in mobile_tail


def test_theme_toggle_is_in_the_shell(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        assert 'id="themeBtn"' in html, path
        assert 'id="themeLabel"' in html, path
        assert 'id="themeIcon"' in html, path


def test_sidebar_markup_has_no_inline_script(client) -> None:
    for path, _key in PAGES:
        html = client.get(path).text
        assert "<script>" not in html, path
        for src in re.findall(r'<script src="([^"]+)"', html):
            assert src.startswith("/static/"), (path, src)


def _panel_aria(html: str, element_id: str) -> str | None:
    match = re.search(
        r'id="' + re.escape(element_id) + r'"[^>]*aria-expanded="([^"]*)"',
        html,
        re.S,
    )
    return match.group(1) if match else None


def test_home_panel_starts_closed_by_default(client) -> None:
    html = client.get("/").text
    assert 'id="rightpanel"' in html
    assert 'class="app rp-closed"' in html
    assert _panel_aria(html, "panelBtn") == "false"
    assert _panel_aria(html, "panelBtnMobile") == "false"
    # the topbar toggle is the primary open/close control; the X in the
    # panel header is a secondary close affordance (Owner request) so the
    # panel can always be closed even when it overlays the toggle
    head = re.search(r'<div class="rp-head">(.*?)</div>', html, re.S)
    assert head and 'id="rpClose"' in head.group(1)
    assert 'aria-label="ปิดแผง"' in head.group(1)


def test_home_panel_opens_only_with_one_time_result_signal(client) -> None:
    html = client.get("/?panel=result").text
    assert 'class="app rp-closed"' not in html
    assert _panel_aria(html, "panelBtn") == "true"
    assert _panel_aria(html, "panelBtnMobile") == "true"

    plain = client.get("/?c=c-000000000000").text
    assert 'class="app rp-closed"' in plain
    assert _panel_aria(plain, "panelBtn") == "false"
    assert _panel_aria(plain, "panelBtnMobile") == "false"


def test_panel_toggle_uses_one_time_signal_then_session_preference() -> None:
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    # User choice lives in sessionStorage only (same-tab), never localStorage.
    assert "sessionStorage.getItem(PANEL_PREF_KEY)" in js
    assert "sessionStorage.setItem(PANEL_PREF_KEY" in js
    assert "localStorage.getItem(PANEL_PREF_KEY)" not in js
    assert "localStorage.setItem(PANEL_PREF_KEY" not in js
    # One-time signal is read, applied, then removed from the URL.
    assert 'panelParams.get("panel")' in js
    assert 'panelParams.delete("panel")' in js
    assert "history.replaceState" in js
    # Mobile loads always start closed; every toggle syncs aria-expanded.
    assert "applyPanel(false, false)" in js
    assert "setPanelExpanded" in js
    # one reusable toggle pattern; the panel-header X is a secondary close
    # affordance that reuses the same applyPanel path (rp-closed + aria
    # false on every toggle + persisted preference)
    assert "bindToggle(" in js
    assert re.search(
        r'var rpCloseBtn = document\.getElementById\("rpClose"\);.*?'
        r'rpCloseBtn\.addEventListener\("click", function \(\) \{\s*'
        r"applyPanel\(false, true\);",
        js,
        re.S,
    )
    apply_body = re.search(
        r"function applyPanel\(open, persist\) \{(.*?)\n  \}", js, re.S
    )
    assert apply_body
    assert 'app.classList.toggle("rp-closed", !open)' in apply_body.group(1)
    assert "setPanelExpanded(open)" in apply_body.group(1)
    assert "if (persist) writePanelPref(open)" in apply_body.group(1)


def test_home_polling_never_opens_the_panel_itself() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    assert "rp-closed" not in js
    assert "panelBtn" not in js


def test_home_keeps_panel_widths_and_layout(client) -> None:
    html = client.get("/").text
    # the grid contract is still sidebar / main / panel from home.css
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "--sidebar-expanded-w: 280px" in css
    assert "--panel-expanded-w: 380px" in css
    assert 'class="chat-home"' in html
    assert 'class="composer"' in html


# ── locked shell height: sidebar and chat board scroll independently ───────


def _css_block(css: str, selector: str) -> str:
    """First standalone block for ``selector`` (line-anchored, not line numbers)."""
    match = re.search(
        r"(?m)^[ \t]*" + re.escape(selector) + r"\s*\{(.*?)\}",
        css,
        re.S,
    )
    assert match, selector
    return match.group(1)


def test_app_shell_height_is_locked_to_the_viewport() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    app = _css_block(css, ".app")
    # vh fallback first, dvh second (progressive enhancement), one locked row
    assert app.index("height: 100vh") < app.index("height: 100dvh")
    assert re.search(r"grid-template-rows:\s*minmax\(0,\s*1fr\)\s*;", app)
    # the document itself never becomes the scroller
    assert "overflow: hidden" in _css_block(css, "body")


def test_shell_grid_items_can_shrink_below_their_content() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    for selector in (".sidebar", ".main", ".rightpanel", ".resizer"):
        assert "min-height: 0" in _css_block(css, selector), selector
    # .main is a non-scrolling flex column: topbar + page/thread share its
    # locked height instead of the column itself scrolling/growing
    main = _css_block(css, ".main")
    assert "overflow: hidden" in main
    assert "flex-direction: column" in main


def test_sidebar_bar_is_the_only_sidebar_scroller() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    sidebar = _css_block(css, ".sidebar")
    # still a locked-row grid item, but the bar itself owns vertical scroll:
    # its whole content flow scrolls, not one nested region of it
    assert "min-height: 0" in sidebar
    assert "overflow-y: auto" in sidebar
    assert "overflow-x: hidden" in sidebar
    assert "overflow: hidden" not in sidebar
    # no nested scrollers inside the bar: every block is plain flow content
    # that neither shrinks nor clips, so wheel events reach the bar itself
    for selector in (".sb-top", ".nav", ".history", ".settings"):
        block = _css_block(css, selector)
        assert "flex: 0 0 auto" in block, selector
        assert "overflow: visible" in block, selector
        assert "overflow: auto" not in block, selector
        assert "overflow-y" not in block, selector
    bottom = _css_block(css, ".sb-bottom")
    assert "flex: 1 0 auto" in bottom
    assert "overflow: visible" in bottom
    assert "overflow: auto" not in bottom
    # the old 50/50 split and the history-only flex share are gone
    assert "flex: 1 1 50%" not in css
    assert "flex: 4 1 0" not in css
    # short content: the bottom block fills the bar and the settings group's
    # auto margin pins it to the bottom (the margin collapses to 0 when the
    # flow overflows, the shrink-0 bottom block forces the bar to scroll,
    # and the settings group stays reachable at the end of the flow)
    assert "margin-top: auto" in _css_block(css, ".settings")
    # desktop hidden still removes the whole bar in one rule
    assert ".app.sb-hidden .sidebar { display: none; }" in css


def test_sidebar_content_flows_from_nav_to_settings_in_one_bar() -> None:
    template = (REPO / "solocorp_app" / "templates" / "_sidebar.html").read_text(
        encoding="utf-8"
    )
    # one scroll flow in DOM order: nav (MCP tools lives inside), history,
    # and the settings/profile group last, reachable by scrolling the bar to
    # its bottom when the flow is taller than the viewport
    markers = [
        '<nav class="nav"',
        'class="history"',
        'class="settings"',
        'href="/settings"',
        'class="profile"',
    ]
    positions = [template.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert len(set(positions)) == len(positions)


def test_chat_thread_has_exactly_one_scroll_owner() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    # #threadTurns is the scroller in thread mode...
    turns = _css_block(css, ".thread-turns")
    assert "min-height: 0" in turns
    assert "overflow: auto" in turns
    assert "flex-shrink: 0" in _css_block(css, ".thread-turns > *")
    # ...the thread column and composer stay fixed-size parts of that column
    assert "min-height: 0" in _css_block(css, ".thread")
    assert "flex: 0 0 auto" in _css_block(css, ".chat-thread .composer")
    # ...so the page around it must not scroll too (the 4-class rule beats
    # the generic .main > .page scroller by specificity, and lives after it)
    page_at = css.index(".main > .page {")
    thread_page_at = css.index(".main > .page.chat-home.chat-thread {")
    assert page_at < thread_page_at
    assert "overflow: hidden" in _css_block(css, ".main > .page.chat-home.chat-thread")
    assert "overflow: hidden" in _css_block(css, ".chat-home.chat-thread")


def _thread_initial_scroll_block(js: str) -> str:
    """home.js segment that positions #threadTurns once, at page load.

    Ends where the user-triggered scroll-to-latest block begins, so the
    load-only assertions below measure only the initial positioning.
    """
    start = js.index("const threadTurns")
    marker = js.find("// Scroll-to-latest button", start)
    end = marker if marker != -1 else js.index("window.setInterval(refreshHome", start)
    return js[start:end]


def test_chat_thread_opens_on_its_latest_message() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    block = _thread_initial_scroll_block(js)
    # guarded on the thread scroller existing (non-thread pages skip it)
    assert "document.getElementById('threadTurns')" in js
    # positioned in the first frame after layout, before paint...
    assert "window.requestAnimationFrame" in block
    # ...only when the content actually overflows (short threads keep the
    # default top position), by setting the container's own scroll place
    assert "threadTurns.scrollHeight > threadTurns.clientHeight" in block
    assert "threadTurns.scrollTop = threadTurns.scrollHeight" in block
    # the page/document as a whole is never scrolled, and there is no
    # animated travel through the history
    assert "window.scrollTo" not in js
    assert "document.documentElement" not in js
    assert "scrollIntoView" not in js
    assert "behavior:" not in block
    assert "'smooth'" not in block


def test_chat_thread_initial_scroll_is_load_only_not_polling() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    block = _thread_initial_scroll_block(js)
    # exactly one assignment site, outside any timer: the summary refresh
    # polling below must never pull a reader who scrolled up to the bottom
    assert block.count(".scrollTop =") == 1
    assert "setInterval" not in block
    assert "refreshHome" not in block
    # the only interval in the file remains the pre-existing summary one
    assert js.count("window.setInterval") == 1
    assert "window.setInterval(refreshHome, 10000)" in js


def test_non_chat_pages_keep_the_page_as_their_scroll_owner() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    page = _css_block(css, ".main > .page")
    assert "flex: 1 1 auto" in page
    assert "min-height: 0" in page
    assert "overflow: auto" in page
    # the no-conversation home keeps scrolling its own centred column
    assert "overflow: auto" in _css_block(css, ".chat-home")


def test_tablet_and_mobile_templates_keep_main_in_the_locked_row() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    tablet = css.split("@media (max-width: 900px)", 1)[1].split(
        "@media (max-width: 720px)", 1
    )[0]
    # sidebar / resizer / main are the only in-flow items at this width
    # (right panel is fixed), so the template keeps all three tracks and
    # .main stays in the single locked row instead of an implicit row 2
    assert "grid-template-columns: var(--sidebar-w) 4px minmax(0, 1fr);" in tablet
    # mobile drawer behaviour is untouched by the height lock
    mobile_tail = css.split("@media (max-width: 720px)", 1)[1]
    assert ".app, .app.rp-closed { grid-template-columns: 1fr; }" in mobile_tail
    assert ".app.sb-open .sidebar { transform: none; }" in mobile_tail


# ── Grok-inspired chat surface (visual contract; behaviour unchanged) ──────
# Inspiration is layout/tone only — AXIS keeps its own name, violet accent
# and CEO sender label. These tests pin the new look without pinning pixels
# that would make unrelated restyles brittle.

TEMPLATES = REPO / "solocorp_app" / "templates"


def test_chat_surfaces_have_no_colour_gradient_wash() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    mobile = (STATIC / "mobile.css").read_text(encoding="utf-8")
    # user bubble, send button and hero mark are flat surfaces now; the
    # file's only gradient is the floating thread-head fading into the
    # chat surface (same background colour, not a colour wash)
    assert css.count("linear-gradient") == 1
    assert "linear-gradient" in _css_block(css, ".thread-head")
    assert "linear-gradient" not in mobile
    user = _css_block(css, ".turn--user .bubble")
    assert "background: var(--panel-2)" in user
    assert "var(--text)" in user


def test_assistant_answer_is_plain_text_without_avatar_or_frame() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assistant = _css_block(css, ".turn--assistant .bubble")
    assert "background: transparent" in assistant
    assert "border: 0" in assistant
    assert "border-radius: 0" in assistant
    # the coloured avatar box is gone from CSS and template; the small gray
    # sender label remains so the answer still reads as AXIS Core
    assert ".turn-avatar" not in css
    template = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert "turn-avatar" not in template
    assert '<div class="turn-sender">AXIS Core</div>' in template
    sender = _css_block(css, ".turn-sender")
    assert "color: var(--muted)" in sender


def test_thread_reading_column_is_the_narrow_768_column() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "width: min(768px, 100%)" in _css_block(css, ".thread")
    # the room header keeps its labels but loses the hard divider row:
    # it floats now (pinned in detail by the floating-head test below)
    head = _css_block(css, ".thread-head")
    assert "border-bottom: 1px solid var(--line-soft)" not in head
    template = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert "thread-participant" in template
    assert (
        "สนทนากับ <strong>AXIS Core</strong>" in template
        or "{{ strings.thread_with }} <strong>AXIS Core</strong>" in template
    )


def test_room_head_floats_centered_without_eating_thread_height() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    head = _css_block(css, ".thread-head")
    thread = _css_block(css, ".thread")
    turns = _css_block(css, ".thread-turns")
    # the thread column is the positioning context for the floating head
    assert "position: relative" in thread
    # centred at the top of the frame, out of the layout flow entirely:
    # no flex sizing and no hard divider row remain on the head
    assert "position: absolute" in head
    assert "left: 50%" in head
    assert "translateX(-50%)" in head
    assert "text-align: center" in head
    assert "flex: 0 0 auto" not in head
    assert "border-bottom" not in head
    # translucent fade into the chat surface, and pointer events pass
    # through the head text to the scrolling list underneath
    assert "linear-gradient(to bottom" in head
    assert "pointer-events: none" in head
    assert ".thread-head button { pointer-events: auto; }" in css
    # #threadTurns owns the full remaining height (topbar -> composer)
    # and its top padding clears the floating head at scroll-top 0
    assert "flex: 1 1 auto" in turns
    assert "padding: 112px 2px 20px" in turns
    # the head's data is preserved and still rendered before the list,
    # on thread pages only (the no-conversation home has no thread-head)
    template = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert template.index('class="thread-head"') < template.index('id="threadTurns"')
    assert "thread-meta" in template
    assert template.count('class="thread-head"') == 1


def test_new_chat_lives_once_at_top_of_sidebar_history() -> None:
    home = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    sidebar = (TEMPLATES / "_sidebar.html").read_text(encoding="utf-8")
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    # gone from the room head (and from the home template altogether)
    head_segment = home[
        home.index('class="thread-head"') : home.index('id="threadTurns"')
    ]
    assert "New chat" not in head_segment
    assert 'href="/">New chat' not in home
    # exactly once, as the first row of the sidebar history section,
    # still pointing at the fresh-chat route
    assert sidebar.count('class="sb-new-chat" href="/"') == 1
    assert (
        sidebar.index('class="history"')
        < sidebar.index('class="sb-new-chat"')
        < sidebar.index('class="history-head"')
    )
    # Localized via i18n strings (th/en both render "New chat").
    assert ">New chat</span>" in sidebar or "{{ strings.new_chat }}" in sidebar
    # styled as a quiet sidebar pill, inside the one hiding sidebar bar
    new_chat = _css_block(css, ".sb-new-chat")
    assert "border-radius: 999px" in new_chat
    assert "text-decoration: none" in new_chat
    assert ".app.sb-hidden .sidebar { display: none; }" in css


def test_floating_head_collapses_cleanly_on_narrow_screens() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    start = css.index("@media (max-width: 720px)")
    segment = css[start : css.index("@media (prefers-reduced-motion: reduce)", start)]
    # secondary meta line folds away, the title shrinks instead of
    # wrapping over the first message, and the list padding follows
    assert ".thread-head .thread-meta { display: none; }" in segment
    assert ".thread-head h1 { font-size: 17px; }" in segment
    assert ".thread-turns { padding-top: 80px; }" in segment


def test_composer_is_a_pill_and_keeps_every_control() -> None:
    template = (TEMPLATES / "_composer.html").read_text(encoding="utf-8")
    # same form/controls as before — ids, names and submit wiring untouched
    assert 'id="homeComposer"' in template
    assert 'id="brief"' in template and 'name="brief"' in template
    assert 'id="estimate-line"' in template
    assert 'data-endpoint="/api/chat/estimate"' in template
    assert 'name="csrf_token"' in template
    # Grok order inside the pill: attach (left) … model chip, mic, send (right)
    attach = template.index("strings.composer_attach")
    chip = template.index('class="model-chip"')
    mic = template.index("strings.composer_mic")
    send = template.index('class="send-btn"')
    assert attach < chip < mic < send
    assert 'type="submit" class="send-btn"' in template
    assert 'class="composer-pill"' in template
    # the estimate line renders after (below) the pill, still in the form so
    # the estimate script keeps finding it
    assert template.index('class="composer-pill"') < template.index(
        'id="estimate-line"'
    )
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "border-radius: 28px" in _css_block(css, ".composer-pill")
    send_css = _css_block(css, ".send-btn")
    assert "border-radius: 50%" in send_css
    assert "background: var(--accent)" in send_css


def test_composer_is_one_compact_row_with_a_capped_autosize() -> None:
    template = (TEMPLATES / "_composer.html").read_text(encoding="utf-8")
    textarea = re.search(r'<textarea[^>]*id="brief"[^>]*>', template)
    assert textarea
    tag = textarea.group(0)
    # starts at one line, not the old two-row box
    assert 'rows="1"' in tag
    assert 'rows="2"' not in tag
    # the submit contract is untouched
    for attr in ('name="brief"', 'maxlength="2000"', "required"):
        assert attr in tag
    # no new fake controls: the chip is still a plain label button (no
    # dropdown/menu was added without a real handler behind it)
    assert "<select" not in template
    assert "aria-haspopup" not in template
    assert template.count("<button") == 4
    # estimate line keeps its endpoint and is still driven by app.js
    assert 'id="estimate-line"' in template
    assert 'data-endpoint="/api/chat/estimate"' in template
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'getElementById("estimate-line")' in app_js
    assert 'getAttribute("data-endpoint")' in app_js

    css = (STATIC / "home.css").read_text(encoding="utf-8")
    # the pill is one flex row: attach / brief / chip+mic+send
    assert "display: flex" in _css_block(css, ".composer-pill")
    ta_css = _css_block(css, ".composer textarea")
    assert "max-height: 140px" in ta_css
    assert "overflow-y: auto" in ta_css
    assert "min-height: 44px" not in ta_css
    # the estimate is a single truncated 10px line, not a wrapped paragraph
    estimate_css = _css_block(css, ".composer-estimate")
    assert "font-size: 10px" in estimate_css
    assert "white-space: nowrap" in estimate_css
    assert "text-overflow: ellipsis" in estimate_css

    js = (STATIC / "home.js").read_text(encoding="utf-8")
    # autosize grows from scrollHeight but is capped at 6 lines / 140px
    assert "Math.min(brief.scrollHeight, maxHeight)" in js
    assert "Math.min(lineHeight * 6 + 12, 140)" in js
    assert "brief.addEventListener('input', autosizeBrief)" in js


def test_scroll_to_latest_button_appears_only_when_away_from_bottom() -> None:
    template = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    # rendered once, in the thread composer zone, hidden by default
    assert template.count('id="scrollLatestBtn"') == 1
    button = re.search(r'<button[^>]*id="scrollLatestBtn"[^>]*>', template)
    assert button and "hidden" in button.group(0)
    assert 'class="thread-bottom"' in template
    assert template.index('id="scrollLatestBtn"') < template.index(
        '{% include "_composer.html" %}'
    )
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    start = js.index("// Scroll-to-latest button")
    block = js[start : js.index("window.setInterval(refreshHome", start)]
    assert "document.getElementById('scrollLatestBtn')" in block
    # visibility is driven by distance from the bottom of #threadTurns…
    assert "threadTurns.addEventListener('scroll'" in block
    assert "scrollHeight - threadTurns.scrollTop - threadTurns.clientHeight" in block
    assert "scrollLatestBtn.hidden" in block
    # …and returning to the bottom is click-only: one scrollTo in the click
    # handler, never a scrollTop assignment in this block
    assert block.count(".scrollTo(") == 1
    assert ".scrollTop =" not in block
    assert "top: threadTurns.scrollHeight" in block
    assert "addEventListener('click'" in block
    # reduced-motion is honoured from the same matchMedia the shell uses
    assert "prefers-reduced-motion: reduce" in block
    assert "behavior: reduceMotion ? 'auto' : 'smooth'" in block
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "display: none" in _css_block(css, ".scroll-latest[hidden]")


def _chat_frame_wheel_block(js: str) -> str:
    """home.js segment that forwards whole-frame wheel events to the thread.

    Starts at its own banner comment and ends where the pre-existing
    summary polling begins, so the assertions below measure only the
    wheel-forwarding code — never the load-only positioning above it.
    """
    start = js.index("// Whole chat frame wheel")
    return js[start : js.index("window.setInterval(refreshHome", start)]


def test_chat_frame_wheel_forwards_to_thread_turns() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    block = _chat_frame_wheel_block(js)
    # the listener lives on the chat frame that owns the thread (the
    # thread page section, falling back to the thread column) — never
    # on the whole main column, the sidebar, or the document
    assert "closest('.chat-thread')" in block
    assert "closest('.thread')" in block
    assert "closest('.main')" not in block
    assert "closest('.sidebar')" not in block
    assert "querySelector('.main')" not in block
    assert block.count("addEventListener('wheel'") == 1
    assert "threadFrame.addEventListener(" in block
    # a non-passive listener, because forwarding must be able to stop
    # the (nowhere-to-go) default wheel over the head/composer zone
    assert "{ passive: false }" in block
    # ...and the forward itself moves #threadTurns by the wheel delta;
    # the resulting scroll event is what syncs the scroll-latest button
    assert "threadTurns.scrollBy({ top: deltaY" in block
    assert "event.preventDefault()" in block
    assert block.count("event.preventDefault()") == 1
    # over the message list itself native scrolling stays in charge
    assert "target.closest('#threadTurns')" in block
    # no polling/animation loop reaches back in to move the reader
    assert "setInterval" not in block
    assert "setTimeout" not in block
    assert "requestAnimationFrame" not in block


def test_chat_frame_wheel_keeps_inner_scrollers_in_charge() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    block = _chat_frame_wheel_block(js)
    # form controls and any self-scrolling overflow area between the
    # pointer and the frame (the args form included) win while they can
    # still move in the wheel direction — the thread is not dragged along
    assert "textarea, input, select" in block
    assert "canScrollInDirection" in block
    assert "innerScrollerFrom" in block
    assert "el.parentElement" in block
    # only a real scroll container counts as an inner scroller, not
    # content merely overflowing a visible-overflow ancestor
    assert "getComputedStyle(el).overflowY" in block
    assert "overflowY === 'auto'" in block
    # the guard runs before the thread is moved or the wheel is taken over
    assert block.index("innerScrollerFrom(target, deltaY)") < block.index(
        "event.preventDefault()"
    )
    # at the thread's own edges the handler stands down instead of
    # moving anything (overscroll containment is pinned in CSS below)
    assert "threadTurns.scrollTop >=" in block
    assert "threadTurns.scrollTop <=" in block
    assert block.index("threadTurns.scrollTop >=") < block.index(
        "event.preventDefault()"
    )


def test_chat_frame_wheel_normalises_delta_and_ignores_horizontal() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    block = _chat_frame_wheel_block(js)
    # line and page deltas are converted to pixels before forwarding;
    # pixel deltas pass through unchanged
    assert "event.deltaMode === 1" in block
    assert "event.deltaMode === 2" in block
    assert "deltaY *= threadTurns.clientHeight" in block
    # a mainly-horizontal wheel must not become a vertical scroll, and
    # pinch-zoom wheel gestures (ctrl) are left to the browser
    assert "Math.abs(event.deltaX) > Math.abs(event.deltaY)" in block
    assert "event.ctrlKey" in block


def test_thread_turns_contain_overscroll_at_their_edges() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    turns = _css_block(css, ".thread-turns")
    # still the single thread scroller, now without scroll chaining:
    # wheeling past the top/bottom stays inside the thread frame
    assert "overflow: auto" in turns
    assert "overscroll-behavior: contain" in turns


def test_sidebar_and_topbar_active_states_are_quiet_gray() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    active = _css_block(css, ".nav-item.active")
    assert "background: var(--panel-2)" in active
    assert "accent" not in active
    assert "box-shadow" not in active
    history_active = _css_block(css, ".history-item.active")
    assert "background: var(--panel-2)" in history_active
    # topbar panel toggle is a small ghost icon now (still the same
    # button/aria, no thick frame, usable hit area)
    toggle = _css_block(css, ".icon-btn.panel-toggle")
    assert "background: transparent" in toggle
    assert "border-color: transparent" in toggle
    assert "width: 28px" in toggle
    assert "height: 28px" in toggle


def test_rightpanel_tabs_are_quiet_pills() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    assert "border-radius: 999px" in _css_block(css, ".rp-tab")
    assert "background: var(--panel-2)" in _css_block(css, ".rp-tab.active")


def test_hero_mark_is_quiet_and_never_returns_to_the_sidebar() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    hero = _css_block(css, ".hero-mark")
    assert "background: var(--panel-2)" in hero
    # neither .hero-mark block may use the old accent gradient; the
    # file's single gradient is the thread-head surface fade
    assert "linear-gradient" not in hero
    assert css.count("linear-gradient") == 1
    home = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert home.count('class="hero-mark"') == 1
    sidebar = (TEMPLATES / "_sidebar.html").read_text(encoding="utf-8")
    assert "hero-mark" not in sidebar
    assert "brand-mark" not in sidebar


def test_shell_templates_carry_no_grok_branding() -> None:
    # Layout/tone inspiration only: no Grok name, logo or asset references
    # in the rendered templates (AXIS identity stays AXIS).
    for path in TEMPLATES.glob("*.html"):
        assert "Grok" not in path.read_text(encoding="utf-8"), path
        assert "grok" not in path.read_text(encoding="utf-8"), path

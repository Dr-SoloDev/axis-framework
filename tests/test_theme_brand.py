"""P1a — AXIS theme system (light default) + brand.

Colour tokens are the Grok-inspired near-black/near-white surface system
(violet AXIS accent, hairline borders) shared by ``app.css`` and
``home.css``. These tests pin the tokens, the default theme, the
localStorage key, the brand strings and WCAG contrast.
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
TEMPLATES = REPO / "solocorp_app" / "templates"

LIGHT = {
    "--bg": "#ffffff",
    "--sidebar": "#f7f7f7",
    "--panel": "#ffffff",
    "--panel-2": "#f0f0f1",
    "--line": "#e5e5e7",
    "--line-soft": "#ececee",
    "--text": "#101012",
    "--muted": "#5f5f63",
    "--faint": "#8e8e93",
    "--hover": "#f0f0f1",
    "--accent": "#6a55d6",
    "--accent-2": "#7c6cf0",
    "--accent-ink": "#ffffff",
    "--ok": "#16a34a",
}
DARK = {
    "--bg": "#000000",
    "--sidebar": "#0a0a0b",
    "--panel": "#111113",
    "--panel-2": "#1c1c1f",
    "--line": "#26262b",
    "--line-soft": "#1e1e22",
    "--text": "#fcfcfc",
    "--muted": "#9e9e9e",
    "--faint": "#767676",
    "--hover": "#1e1e21",
    "--accent": "#a78bfa",
    "--accent-2": "#7c6cf0",
    "--accent-ink": "#1d1145",
    "--ok": "#4ade80",
}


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


def _css() -> str:
    return (STATIC / "app.css").read_text(encoding="utf-8")


def _block(css: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\s*\{(.*?)\}", css, re.S)
    assert match, selector
    return match.group(1)


# ── default + persistence ───────────────────────────────────────────────────


def test_pages_default_to_light_theme(client) -> None:
    for path in ("/", "/chat", "/modules", "/tasks", "/settings"):
        html = client.get(path).text
        assert re.search(r'<html lang="th" data-theme="light">', html), path


def test_theme_bootstrap_reads_axis_theme_before_paint(client) -> None:
    js = (STATIC / "theme.js").read_text(encoding="utf-8")
    assert 'localStorage.getItem("axis-theme")' in js
    assert 'setAttribute("data-theme"' in js
    # OS preference applies only for the explicit "system" choice (Settings);
    # the light default itself never consults prefers-color-scheme
    assert 'theme === "system"' in js
    assert "prefers-color-scheme" in js
    for name in ("app.css", "home.css", "mobile.css"):
        assert "prefers-color-scheme" not in (STATIC / name).read_text(
            encoding="utf-8"
        ), name

    for path in ("/", "/chat"):
        html = client.get(path).text
        assert 'src="/static/theme.js"' in html


def test_shell_toggle_uses_the_shared_key_and_labels(client) -> None:
    """P1b-1 moved the toggle from home.js to the shared shell script."""

    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "axis-theme" in js
    assert "โหมดมืด" in js and "โหมดสว่าง" in js
    assert "themeBtn" in js
    # every page with the sidebar loads the script that owns the toggle
    for path in ("/", "/chat", "/modules"):
        assert 'src="/static/app.js"' in client.get(path).text, path


# ── tokens ──────────────────────────────────────────────────────────────────


def test_app_css_defines_both_mockup_token_sets() -> None:
    css = _css()
    light = _block(css, ':root,\nhtml[data-theme="light"]').lower()
    dark = _block(css, 'html[data-theme="dark"]').lower()

    for token, value in LIGHT.items():
        assert f"{token}: {value}" in light, (token, value)
    for token, value in DARK.items():
        assert f"{token}: {value}" in dark, (token, value)
    assert "color-scheme: light" in light
    assert "color-scheme: dark" in dark


def test_home_css_defines_light_and_dark_tokens() -> None:
    css = (STATIC / "home.css").read_text(encoding="utf-8")
    light = _block(css, 'html[data-theme="light"]').lower()
    dark = _block(css, 'html[data-theme="dark"]').lower()
    for token in (
        "--bg",
        "--sidebar",
        "--panel",
        "--panel-2",
        "--text",
        "--muted",
        "--accent",
    ):
        assert f"{token}:" in light, token
        assert f"{token}:" in dark, token
    assert "--bg: #ffffff" in light
    assert "--bg: #000000" in dark
    # Grok-inspired near-black/near-white pair is pinned in both sheets:
    # near-white text + mid-gray secondary text on the dark surface.
    assert "--text: #fcfcfc" in dark
    assert "--muted: #9e9e9e" in dark
    assert "--text: #101012" in light


def test_templates_and_other_static_files_have_no_hex_colours() -> None:
    for path in TEMPLATES.glob("*.html"):
        assert not re.search(
            r"#[0-9a-fA-F]{3,8}\b", path.read_text(encoding="utf-8")
        ), path
    for name in ("mobile.css", "theme.js", "home.js", "app.js", "live.js"):
        assert not re.search(
            r"#[0-9a-fA-F]{3,8}\b", (STATIC / name).read_text(encoding="utf-8")
        ), name
    # app.css/home.css may define tokens, but only as `--token: #hex` lines
    for name in ("app.css", "home.css"):
        for line in (STATIC / name).read_text(encoding="utf-8").splitlines():
            if re.search(r"#[0-9a-fA-F]{3,8}\b", line):
                assert re.match(r"\s*--[a-z0-9-]+:\s*#[0-9a-fA-F]{3,8};", line), (
                    name,
                    line,
                )


# ── brand ──────────────────────────────────────────────────────────────────


def test_brand_is_axis_everywhere(client) -> None:
    home = client.get("/").text
    assert "<title>Home — AXIS</title>" in home
    assert "Local workspace" in home

    for path in ("/chat", "/modules", "/settings"):
        html = client.get(path).text
        assert "— AXIS</title>" in html, path
        # The sidebar brand row (mark + AXIS / Local workspace) was removed:
        # the sidebar now starts with the search box. AXIS / Local workspace
        # still render in the page title and the mobile header brand.
        aside = re.search(r'<aside class="sidebar".*?</aside>', html, re.S)
        assert aside, path
        assert not re.search(r'<div class="brand">', aside.group(0)), path
        assert "Local workspace" not in aside.group(0), path
        assert "AXIS" in html and "Local workspace" in html, path
        assert "SoloCorp App" not in html, path


def test_no_solocorp_app_string_in_templates() -> None:
    for path in TEMPLATES.glob("*.html"):
        assert "SoloCorp App" not in path.read_text(encoding="utf-8"), path


# ── contrast ───────────────────────────────────────────────────────────────


def _luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    r, g, b = (int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))

    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _ratio(fg: str, bg: str) -> float:
    a, b = _luminance(fg), _luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("theme", (LIGHT, DARK))
def test_text_and_muted_meet_wcag_aa(theme) -> None:
    assert _ratio(theme["--text"], theme["--bg"]) >= 4.5
    assert _ratio(theme["--muted"], theme["--bg"]) >= 4.5
    # large text only needs 3:1 — covered by the normal-text pass
    assert _ratio(theme["--text"], theme["--bg"]) >= 3.0


def test_mobile_css_uses_tokens_not_hardcoded_fallbacks() -> None:
    css = (STATIC / "mobile.css").read_text(encoding="utf-8")
    assert "#0d1117" not in css
    assert "var(--bg)" in css
    assert re.search(r"var\(--[a-z0-9-]+,", css) is None

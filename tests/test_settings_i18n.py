"""Settings hub + i18n foundation.

/settings is now a hub of setting categories; the provider form lives on its
own page behind the "model config" button. Language choice persists in the
``solocorp_lang`` cookie and localizes the shell + settings chrome (Thai
default, English and Simplified Chinese available).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.i18n import normalize_locale, strings_for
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


def _csrf(client: TestClient) -> str:
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/settings")
        token = client.cookies.get("solocorp_csrf")
    return token or ""


# ------------------------------------------------------------------- i18n core


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("th-TH", "th"),
        ("en-US", "en"),
        ("zh-Hans-CN", "zh-CN"),
        ("zh-TW", "zh-CN"),
        ("fr-FR", "th"),
        (None, "th"),
        ("", "th"),
    ],
)
def test_normalize_locale(value, expected) -> None:
    assert normalize_locale(value) == expected


def test_strings_cover_three_locales_with_thai_fallback() -> None:
    assert strings_for("th")["nav_catalog"] == "ตลาด MCP"
    assert strings_for("en")["nav_catalog"] == "MCP Marketplace"
    assert strings_for("zh-CN")["nav_catalog"] == "MCP 市场"
    assert strings_for("xx")["nav_catalog"] == "ตลาด MCP"


# ------------------------------------------------------------------ pages


def test_settings_hub_links_to_model_config_page(shell) -> None:
    html = shell.client.get("/settings").text
    assert "คอนฟิกโมเดล" in html
    assert 'href="/settings/provider"' in html
    assert 'name="language"' in html
    # The provider form itself moved to its own page.
    assert 'name="provider"' not in html


def test_provider_page_has_form_and_back_link(shell) -> None:
    html = shell.client.get("/settings/provider").text
    assert "Configure provider" in html
    assert 'name="provider"' in html
    assert 'href="/settings"' in html


def test_language_post_sets_cookie_and_localizes_shell(shell) -> None:
    token = _csrf(shell.client)
    response = shell.client.post(
        "/settings/language",
        data={"csrf_token": token, "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/settings?notice=language-saved"
    assert "solocorp_lang=en" in response.headers.get("set-cookie", "")

    html = shell.client.get("/settings").text
    assert 'lang="en"' in html
    assert "<h1>Settings</h1>" in html
    assert "Model config" in html


def test_language_post_accepts_simplified_chinese(shell) -> None:
    token = _csrf(shell.client)
    response = shell.client.post(
        "/settings/language",
        data={"csrf_token": token, "language": "zh-CN"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert "solocorp_lang=zh-CN" in response.headers.get("set-cookie", "")

    html = shell.client.get("/settings").text
    assert 'lang="zh-CN"' in html
    assert "<h1>设置</h1>" in html


def test_language_post_requires_csrf(shell) -> None:
    response = shell.client.post(
        "/settings/language",
        data={"language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 403


def test_theme_system_choice_is_wired(shell) -> None:
    html = shell.client.get("/settings").text
    assert 'data-theme-choice="system"' in html
    theme_js = (STATIC / "theme.js").read_text(encoding="utf-8")
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "prefers-color-scheme" in theme_js
    assert "data-theme-choice" in app_js

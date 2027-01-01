"""F07 — provider base-URL presets in Settings (server-rendered, CSP-safe).

The preset list lives in ``provider.py`` (one source of truth). The settings
page renders it server-side; ``static/app.js`` only copies the selected
``data-base-url`` into the input. No inline script, no duplicated endpoint
table in JavaScript.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.provider import (
    PROVIDER_PRESETS,
    ProviderStore,
    normalize_base_url,
)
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


def test_presets_are_valid_api_roots() -> None:
    assert PROVIDER_PRESETS, "at least one preset is required"
    for preset in PROVIDER_PRESETS:
        assert set(preset) == {"id", "label", "base_url"}
        assert normalize_base_url(preset["base_url"]) == preset["base_url"]


def test_maxplus_preset_matches_the_verified_endpoint() -> None:
    """B3: the only proven MAXPLUS pool is chinese-ai/v1 (real-vendor E2E
    2026-12-04, bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md).
    The free-credits-pools URL in a local operator config is unproven and
    must not silently become the preset."""
    maxplus = next(p for p in PROVIDER_PRESETS if p["id"] == "maxplus")
    assert maxplus["base_url"] == "https://api.maxplus-ai.cc/chinese-ai/v1"
    assert "free-credits-pools" not in maxplus["base_url"]


def test_settings_page_renders_every_preset(client) -> None:
    html = client.get("/settings/provider").text

    for preset in PROVIDER_PRESETS:
        assert f'value="{preset["id"]}"' in html
        assert f'data-base-url="{preset["base_url"]}"' in html
    assert 'id="preset-select"' in html
    assert 'id="base_url_input"' in html
    assert 'value="custom"' in html


def test_settings_page_has_no_inline_script(client) -> None:
    """CSP is script-src 'self'; preset behaviour lives in static/app.js."""

    html = client.get("/settings/provider").text
    assert "<script>" not in html
    assert "/static/app.js" in html

    app_js = (
        Path(__file__).resolve().parents[1] / "solocorp_app" / "static" / "app.js"
    ).read_text(encoding="utf-8")
    assert "preset-select" in app_js
    assert "base_url_input" in app_js
    # The endpoints are rendered by the server, not copied into JS.
    for preset in PROVIDER_PRESETS:
        assert preset["base_url"] not in app_js


def test_preset_choice_still_passes_save_validation(tmp_path: Path) -> None:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    for preset in PROVIDER_PRESETS:
        settings = store.save(
            provider=preset["id"],
            model="test-model",
            base_url=preset["base_url"],
        )
        assert settings.base_url == preset["base_url"]

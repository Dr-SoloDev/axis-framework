"""B8 — MCP catalog desktop card view (search + expand + toggle)."""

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
        yield test_client, runtime


def test_catalog_has_card_view_search_toggle_expand(client) -> None:
    test_client, runtime = client
    html = test_client.get("/modules").text
    modules = runtime.modules()

    assert 'id="modules-search"' in html
    assert html.count('class="module-card-v2"') == len(modules)
    assert html.count("toggle-switch") == len(modules)
    assert html.count("data-module-expand=") == len(modules)
    assert html.count('class="module-card-v2-body"') == len(modules)
    assert "modules-legacy" in html
    for module in modules:
        assert f'data-module="{module["id"]}"' in html
        assert f'data-module-expand="{module["id"]}"' in html


def test_toggle_is_a_real_form_to_the_existing_endpoint(client) -> None:
    test_client, runtime = client
    # Arrange the intent explicitly: the default set changed on 2026-12-08 and
    # this test is about the toggle route working, not about which module is
    # enabled out of the box.
    runtime.registry.update("content-creator", "disabled")
    html = test_client.get("/modules").text

    assert 'action="/modules/content-creator/toggle"' in html
    token = test_client.cookies.get("solocorp_csrf")
    response = test_client.post(
        "/modules/content-creator/toggle",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert runtime.registry.module_config("content-creator")["status"] == "enabled"


def test_mobile_uses_the_v2_cards_not_the_legacy_grid() -> None:
    """2026-12-26 (un-park v1 §4): mobile switched from the legacy grid to the
    same expandable v2 cards as desktop."""

    css = (STATIC / "mobile.css").read_text(encoding="utf-8")
    assert ".modules-pc { display: block; }" in css
    assert ".modules-legacy { display: none; }" in css

    base = (STATIC / "app.css").read_text(encoding="utf-8")
    assert ".modules-legacy { display: none; }" in base

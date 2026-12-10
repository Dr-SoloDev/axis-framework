"""i18n round 2 — shell leftovers, Catalog, Automations, Home/Modules chrome.

English assertions run with the ``solocorp_lang=en`` cookie; Thai defaults
stay byte-identical for the existing suites (covered there).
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
from solocorp_app.automations import describe_trigger
from solocorp_app.catalog import build_catalog_entries
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
EN = {"Cookie": "solocorp_lang=en"}


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    for module_id in list(registry.status()["modules"]):
        registry.update(module_id, "enabled")
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry, client_factory=lambda command, **kw: None),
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


def test_catalog_builder_localizes_job_and_summary() -> None:
    modules = [
        {
            "id": "cto",
            "name": "CTO",
            "description": "CTO MCP",
            "enabled": True,
            "core": True,
            "observation": "connected",
            "status_text": "connected",
        }
    ]
    (entry,) = build_catalog_entries(modules, locale="en")
    assert entry["job_label"] == "Engineering & QA"
    assert entry["summary"].startswith("Architecture")
    assert entry["price_label"] == "Installed on this machine"

    (thai,) = build_catalog_entries(modules)
    assert thai["job_label"] == "พัฒนาและ QA"


def test_describe_trigger_localizes_every() -> None:
    assert describe_trigger({"type": "every", "seconds": 7200}, "en") == "every 2h"
    assert describe_trigger({"type": "every", "seconds": 7200}) == "ทุก 2h"


def test_shell_leftovers_follow_language(shell) -> None:
    html = shell.client.get("/tasks", headers=EN).text
    assert "Skip to content" in html
    assert "Provider not set up" in html
    assert "ข้ามไปที่เนื้อหา" not in html
    assert "ยังไม่ตั้งค่า provider" not in html


def test_catalog_pages_render_in_english(shell) -> None:
    listing = shell.client.get("/catalog", headers=EN).text
    assert "<h1>MCP Marketplace</h1>" in listing
    assert "Recommended by Axis" in listing
    assert "View details" in listing
    assert "ดูรายละเอียด" not in listing

    detail = shell.client.get("/catalog/cto", headers=EN).text
    assert "What is this MCP?" in detail
    assert (
        "Requirements &amp; permissions" in detail
        or "Requirements & permissions" in detail
    )
    assert "MCP นี้คืออะไร" not in detail


def test_automations_page_renders_in_english(shell) -> None:
    html = shell.client.get("/automations", headers=EN).text
    assert "New automation" in html
    assert "Create automation" in html
    assert "สร้าง automation" not in html


def test_home_and_modules_chrome_render_in_english(shell) -> None:
    home = shell.client.get("/", headers=EN).text
    assert "Hello, Owner" in home
    assert "สวัสดีครับ Owner" not in home

    modules = shell.client.get("/modules", headers=EN).text
    assert "Every module and tool in one place" in modules
    assert "โมดูลและ tools ทั้งหมดอยู่ที่เดียว" not in modules


def test_history_group_labels_and_mobile_tabs_follow_language(shell) -> None:
    conversation = shell.runtime.conversations.create("audit chat")
    shell.runtime.conversations.append_turn(conversation["id"], "user", "hello audit")
    html = shell.client.get("/", headers=EN).text
    assert ">Today<" in html or ">Today</div>" in html
    # Visible group label only — Thai data-fill briefs (functional commands
    # sent to the router) legitimately remain in attributes.
    assert ">วันนี้<" not in html
    # Mobile tab bar labels come from the tab_* strings, not the Thai
    # mobile_label constants baked into NAV_ITEMS.
    assert 'mobile-tab__label">Tasks<' in html
    assert 'mobile-tab__label">งาน<' not in html


def test_context_meter_tooltip_follows_language() -> None:
    from solocorp_app.app import _context_meter

    conversation = {"turns": [{"role": "user", "text": "hello"}]}
    assert "Room context" in _context_meter(conversation, "en")["tooltip"]
    assert "บริบทของห้องนี้" in _context_meter(conversation)["tooltip"]

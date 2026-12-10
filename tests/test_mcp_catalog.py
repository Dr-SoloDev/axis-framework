"""MCP Catalog MVP — storefront over the live module registry.

Pins the brief's honesty rules: entries come from the registry view (never a
hard-coded list), ratings/installs stay empty until real data exists, tools
appear only for connected modules, and unknown ids are a clean 404.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.catalog import (
    build_catalog_entries,
    filter_entries,
    get_entry,
    recommended_entries,
)
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


class FakeClient:
    """One zero-arg tool, like the dept-router fakes."""

    def __init__(self, tools):
        self.tools = tools

    def request(self, method, params, *, timeout):
        assert method == "tools/list"
        return {"tools": self.tools}

    def call_tool(self, name, arguments, *, timeout):
        return {"result": json.dumps({"status": "ok", "tool": name})}

    def close(self):
        pass


def _fake_modules() -> list[dict]:
    return [
        {
            "id": "cto",
            "name": "CTO — Architect + Engineering + QA",
            "description": "CTO MCP",
            "version": "0.1.0",
            "enabled": True,
            "core": True,
            "observation": "connected",
            "status_text": "connected",
            "transport": "stdio",
            "capabilities": ["tools"],
            "dependencies": [],
            "permissions": ["public"],
            "entry_repo": "internal",
        },
        {
            "id": "cfo",
            "name": "CFO — finance",
            "description": "CFO read-only finance",
            "version": "0.1.0",
            "enabled": False,
            "core": False,
            "observation": None,
            "status_text": "disabled",
            "transport": "stdio",
            "capabilities": ["tools"],
            "dependencies": [],
            "permissions": ["public"],
            "entry_repo": "internal",
        },
        {"id": "_meta", "name": "meta", "description": "", "enabled": False},
        {"id": "../evil", "name": "evil", "description": "", "enabled": False},
    ]


def test_build_entries_maps_jobs_and_skips_non_modules() -> None:
    entries = build_catalog_entries(_fake_modules())
    ids = [entry["id"] for entry in entries]
    assert ids == ["cfo", "cto"]  # job order: finance before engineering
    by_id = {entry["id"]: entry for entry in entries}
    assert by_id["cto"]["job_label"] == "พัฒนาและ QA"
    assert by_id["cfo"]["job_label"] == "การเงินและบัญชี"
    # No fake social proof in MVP data.
    assert by_id["cto"]["rating"] is None
    assert by_id["cto"]["rating_count"] is None
    assert by_id["cto"]["installs"] is None
    assert by_id["cto"]["tools_known"] is False  # not connected in this fake input
    assert by_id["cto"]["publisher_label"] == "AXIS Official"
    assert get_entry(entries, "../evil") is None
    assert get_entry(entries, "unknown-module") is None


def test_build_entries_marks_tools_only_when_discovered() -> None:
    tools = {
        "cto": [
            {"name": "unified_technical_health", "description": "health"},
        ]
    }
    entries = build_catalog_entries(_fake_modules(), tools)
    by_id = {entry["id"]: entry for entry in entries}
    assert by_id["cto"]["tools_known"] is True
    assert by_id["cto"]["tool_count"] == 1
    assert by_id["cfo"]["tools_known"] is False
    assert by_id["cfo"]["tool_count"] is None


def test_filter_entries_by_job_and_query() -> None:
    entries = build_catalog_entries(_fake_modules())
    assert [e["id"] for e in filter_entries(entries, job="finance")] == ["cfo"]
    assert [e["id"] for e in filter_entries(entries, query="cto")] == ["cto"]
    assert filter_entries(entries, query="ไม่มีตัวนี้") == []
    assert len(filter_entries(entries)) == 2


def test_recommended_prefers_curated_then_core() -> None:
    entries = build_catalog_entries(_fake_modules())
    hero = recommended_entries(entries, limit=5)
    assert [entry["id"] for entry in hero] == ["cto", "cfo"]


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    for module_id in list(registry.status()["modules"]):
        registry.update(module_id, "enabled")
    host = ModuleHost(registry, client_factory=lambda command, **kw: None)
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    registry.record_runtime_state("cto", "connected")
    host._connections["cto"] = FakeClient(
        [
            {
                "name": "unified_technical_health",
                "description": "Health check — DB probe, cache state",
                "inputSchema": {"type": "object", "properties": {}},
            }
        ]
    )
    app = create_app(runtime, install_lifespan=False)
    with TestClient(app, base_url=BASE_URL) as client:
        yield SimpleNamespace(client=client, runtime=runtime)


def _card_count(html: str) -> int:
    return len(re.findall(r'id="catalog-[a-z0-9-]+"', html))


def test_catalog_page_renders_storefront_from_registry(shell) -> None:
    response = shell.client.get("/catalog")
    assert response.status_code == 200
    html = response.text
    assert "ตลาด MCP" in html
    assert "แนะนำจาก Axis" in html  # hero, not a fake popularity ranking
    assert 'href="/catalog"' in html  # sidebar entry
    assert 'id="catalog-cto"' in html
    assert 'id="catalog-cfo"' in html
    assert "catalog-hero-media" in html  # hero: 70% cover over 30% text band
    assert "catalog-card-media" in html  # square card: media + name on top
    assert "catalog-card-name" in html
    assert "catalog-card-details" in html  # bottom half merged into one area
    assert "catalog-card-meta" not in html  # no split bottom quadrants
    assert "ยังไม่มีรีวิว" in html  # honest empty rating, no invented stars
    assert "คะแนนเฉลี่ย" not in html


def test_catalog_filters_by_job_and_search(shell) -> None:
    finance = shell.client.get("/catalog?job=finance")
    assert finance.status_code == 200
    assert _card_count(finance.text) == 1
    assert 'id="catalog-cfo"' in finance.text

    searched = shell.client.get("/catalog?q=unified_technical_health")
    assert searched.status_code == 200
    assert 'id="catalog-cto"' in searched.text
    assert _card_count(searched.text) == 1


def test_catalog_detail_shows_real_tools_and_requirements(shell) -> None:
    response = shell.client.get("/catalog/cto")
    assert response.status_code == 200
    assert "unified_technical_health" in response.text
    assert "พัฒนาและ QA" in response.text
    assert "AXIS Official" in response.text
    assert "ยังไม่มีรีวิว" in response.text


def test_catalog_detail_unknown_module_is_404(shell) -> None:
    assert shell.client.get("/catalog/no-such-mcp").status_code == 404
    assert shell.client.get("/catalog/%2e%2e").status_code in (404, 422)

"""Tools catalog (Phase B): ``GET /api/tools`` + the MCP hub Tools tab.

Contract: ``{"modules": [{"id","name","status_text",
"tools":[{"name","description"}],"error"}]}``

* read-only — only existing connections are asked (``tools/list``), never a new
  process;
* only modules the registry reports as ``connected`` appear;
* one failing MCP never hides the others (per-module fail-open);
* no ``command`` / credential / brief can leak;
* the page is server-rendered and CSP-safe (no inline script).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


class FakeClient:
    def __init__(self, tools=None, fail: bool = False, bad_list: bool = False):
        self._tools = tools
        self.fail = fail
        self.bad_list = bad_list
        self.calls = 0
        self.closed = False

    def request(self, method, params, *, timeout):
        assert method == "tools/list"
        assert timeout == 5.0
        self.calls += 1
        if self.fail:
            raise RuntimeError("module process exited")
        if self.bad_list:
            return {"tools": "not-a-list"}
        if self._tools is not None:
            return {"tools": self._tools}
        return {
            "tools": [
                {"name": "alpha_tool", "description": "alpha desc"},
                {"name": "beta_tool", "description": "x" * 200},
            ]
        }

    def call_tool(self, name, arguments, *, timeout):  # pragma: no cover
        return {}

    def close(self):
        self.closed = True


def _runtime(tmp_path: Path, factory=None):
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    host = ModuleHost(
        registry,
        client_factory=factory or (lambda command, **kwargs: FakeClient()),
        cwd=tmp_path,
    )
    provider = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=provider,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    return runtime, registry, host


def _client(runtime) -> TestClient:
    return TestClient(create_app(runtime, install_lifespan=False), base_url=BASE_URL)


def test_api_tools_is_empty_and_fail_open_when_nothing_is_connected(
    tmp_path: Path,
) -> None:
    runtime, _, _ = _runtime(tmp_path)
    with _client(runtime) as client:
        response = client.get("/api/tools")

    assert response.status_code == 200
    body = response.json()
    assert body["modules"] == []
    dumped = json.dumps(body).lower()
    for forbidden in ("command", "api_key", "credential", "secret", "brief"):
        assert forbidden not in dumped


def test_api_tools_lists_only_connected_modules(tmp_path: Path) -> None:
    runtime, registry, host = _runtime(tmp_path)
    registry.update("content-creator", "enabled")
    host.connect("content-creator")
    registry.update("cfo", "disabled")
    # cto stays enabled but was never connected → must not appear
    with _client(runtime) as client:
        response = client.get("/api/tools")

    assert response.status_code == 200
    modules = response.json()["modules"]
    ids = [module["id"] for module in modules]
    assert ids == ["content-creator"]

    entry = modules[0]
    assert set(entry) >= {"id", "name", "status_text", "tools", "error"}
    assert entry["status_text"] == "connected"
    assert entry["error"] is None
    assert entry["tools"][0]["name"] == "alpha_tool"
    assert set(entry["tools"][0]) == {"name", "description"}

    dumped = json.dumps(response.json()).lower()
    for forbidden in ("command", "api_key", "brief"):
        assert forbidden not in dumped


def test_api_tools_fails_open_per_module(tmp_path: Path) -> None:
    runtime, registry, host = _runtime(tmp_path)
    good = FakeClient(tools=[{"name": "good_tool", "description": "ok"}])
    bad = FakeClient(bad_list=True)
    host._connections["content-creator"] = good
    host._connections["cto"] = bad
    registry.record_runtime_state("content-creator", "connected")
    registry.record_runtime_state("cto", "connected")

    with _client(runtime) as client:
        response = client.get("/api/tools")

    assert response.status_code == 200
    modules = {module["id"]: module for module in response.json()["modules"]}
    assert modules["content-creator"]["tools"] == [
        {"name": "good_tool", "description": "ok"}
    ]
    assert modules["content-creator"]["error"] is None
    assert modules["cto"]["tools"] == []
    assert modules["cto"]["error"] is not None
    assert "invalid tools/list" in modules["cto"]["error"].lower()


def test_api_tools_survives_a_client_exception(tmp_path: Path) -> None:
    runtime, registry, host = _runtime(tmp_path)
    ok = FakeClient(tools=[{"name": "ok_tool", "description": "d"}])
    boom = FakeClient(fail=True)
    host._connections["content-creator"] = ok
    host._connections["cto"] = boom
    registry.record_runtime_state("content-creator", "connected")
    registry.record_runtime_state("cto", "connected")

    with _client(runtime) as client:
        response = client.get("/api/tools")

    assert response.status_code == 200
    modules = {module["id"]: module for module in response.json()["modules"]}
    assert modules["content-creator"]["tools"][0]["name"] == "ok_tool"
    assert modules["cto"]["tools"] == []
    assert modules["cto"]["error"]


def test_tools_tab_renders_the_catalog_server_side(tmp_path: Path) -> None:
    runtime, registry, host = _runtime(tmp_path)
    registry.update("content-creator", "enabled")
    host.connect("content-creator")

    with _client(runtime) as client:
        response = client.get("/modules")

    assert response.status_code == 200
    html = response.text
    assert "alpha_tool" in html
    assert "beta_tool" in html
    assert 'id="tools-search"' in html
    assert "data-tool-name" in html
    assert 'id="tools"' in html and 'id="modules"' in html
    assert 'href="#tools"' in html
    # CSP: the hub must not carry an inline script (app.js is self-hosted).
    assert "<script>" not in html
    assert "/static/app.js" in html


def test_tools_tab_empty_state_links_to_modules_anchor(tmp_path: Path) -> None:
    runtime, _, _ = _runtime(tmp_path)
    with _client(runtime) as client:
        html = client.get("/modules").text

    assert "ยังไม่มี MCP ที่เชื่อมต่อ" in html
    assert 'href="#modules"' in html


def test_tools_moved_from_nav_to_the_sidebar_hub_button(tmp_path: Path) -> None:
    """P1e: Tools is no longer a nav page — the sidebar button opens the hub."""

    runtime, _, _ = _runtime(tmp_path)
    with _client(runtime) as client:
        html = client.get("/").text

    assert 'href="/tools"' not in html
    assert 'href="/modules#tools"' in html
    assert 'class="sb-tools-link"' not in html
    assert ">Tools<" not in html


def test_tools_route_redirects_to_the_hub_anchor(tmp_path: Path) -> None:
    runtime, _, _ = _runtime(tmp_path)
    with _client(runtime) as client:
        response = client.get("/tools", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == "/modules#tools"

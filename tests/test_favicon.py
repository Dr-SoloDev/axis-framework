"""Favicon: shipped SVG, linked on every page, `/favicon.ico` serves it, `/static/favicon.svg` serves it."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree

from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.module_host import ModuleHost
from axis_mcp.task_tracking import TaskTracker
from fastapi.testclient import TestClient

from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

REPO_ROOT = Path(__file__).resolve().parents[1]
FAVICON_SVG = REPO_ROOT / "solocorp_app" / "static" / "favicon.svg"

BASE_URL = "http://127.0.0.1"


def _client(tmp_path: Path, monkeypatch) -> TestClient:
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
    return TestClient(create_app(runtime), base_url=BASE_URL)


def test_favicon_svg_is_shipped_and_valid_xml() -> None:
    assert FAVICON_SVG.is_file()
    root = ElementTree.fromstring(FAVICON_SVG.read_text(encoding="utf-8"))
    assert root.tag.endswith("svg")


def test_base_template_links_svg_favicon(tmp_path: Path, monkeypatch) -> None:
    with _client(tmp_path, monkeypatch) as client:
        html = client.get("/modules").text
    assert 'rel="icon"' in html
    assert 'type="image/svg+xml"' in html
    assert 'href="/static/favicon.svg"' in html


def test_static_favicon_is_served(tmp_path: Path, monkeypatch) -> None:
    with _client(tmp_path, monkeypatch) as client:
        resp = client.get("/static/favicon.svg")
    assert resp.status_code == 200
    assert b"<svg" in resp.content


def test_favicon_ico_path_serves_svg(tmp_path: Path, monkeypatch) -> None:
    """Browsers probing /favicon.ico by default must not 404."""
    with _client(tmp_path, monkeypatch) as client:
        resp = client.get("/favicon.ico")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/svg+xml")
    assert b"<svg" in resp.content

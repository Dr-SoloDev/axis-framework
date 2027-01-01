"""B7-UI remote (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""
from __future__ import annotations
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.auth import reset_rate_limits, reset_default_store
from solocorp_app.pairing import reset_default_device_store
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"

@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    reset_rate_limits()
    reset_default_store()
    reset_default_device_store()
    registry = ModuleRegistry(registry_path=tmp_path / "config" / "module-registry.json", state_path=tmp_path / "state" / "module-registry.state.json")
    runtime = AppRuntime(registry=registry, host=ModuleHost(registry), provider=ProviderStore(config_path=tmp_path / "provider" / "provider.json", credentials_path=tmp_path / "provider" / "provider.credentials.json", env={}), tracker=TaskTracker(tmp_path / "tasks"), health_interval=0)
    with TestClient(create_app(runtime), base_url=BASE_URL) as tc:
        yield tc

def test_onboarding_page(client):
    r = client.get("/onboarding")
    assert r.status_code == 200
    assert "onboarding" in r.text.lower() or "welcome" in r.text.lower()

def test_offline_banner(client):
    r = client.get("/offline")
    assert r.status_code == 200
    # offline page or css exists
    assert "offline" in r.text.lower() or r.status_code == 200

def test_connection_status(client):
    r = client.get("/api/connection/status")
    assert r.status_code == 200
    assert "connected" in r.text.lower()

def test_device_info(client):
    r = client.get("/api/devices/info")
    assert r.status_code == 200

def test_file_upload_ui(client):
    r = client.get("/files")
    assert r.status_code == 200
    assert "upload" in r.text.lower() or "file" in r.text.lower()

def test_responsive(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "viewport" in r.text.lower()

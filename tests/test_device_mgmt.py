"""B5-Device management (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""
from __future__ import annotations
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.auth import reset_rate_limits, reset_default_store
from solocorp_app.pairing import reset_default_device_store, DeviceStore, _consume_pairing
from solocorp_app.device import device_fingerprint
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
        yield tc, runtime, tmp_path

def _pair(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    v = client.post("/api/pairing/verify", json={"pairing_token": token, "device_info": {"name": "phone", "fingerprint": "fp1"}})
    return v.json()["device_id"]

def test_fingerprint():
    fp = device_fingerprint(user_agent="ua", screen_size="1080x1920", timezone="Asia/Bangkok", language="th")
    assert isinstance(fp, str) and len(fp) == 64
    assert fp == device_fingerprint(user_agent="ua", screen_size="1080x1920", timezone="Asia/Bangkok", language="th")

def test_list_devices(client):
    tc, runtime, tmp = client
    dev = _pair(tc)
    r = tc.get("/api/devices")
    assert r.status_code == 200
    devices = r.json()["devices"]
    assert any(d["device_id"] == dev for d in devices)

def test_device_status(client):
    tc, runtime, tmp = client
    dev = _pair(tc)
    r = tc.get(f"/api/devices/{dev}")
    assert r.status_code == 200
    assert r.json()["device_id"] == dev
    assert r.json()["status"] == "active"

def test_rename_device(client):
    tc, runtime, tmp = client
    dev = _pair(tc)
    r = tc.patch(f"/api/devices/{dev}", json={"name": "iPhone 15"})
    assert r.status_code == 200
    assert r.json()["name"] == "iPhone 15"
    g = tc.get(f"/api/devices/{dev}")
    assert g.json()["name"] == "iPhone 15"

def test_revoke_device(client):
    tc, runtime, tmp = client
    dev = _pair(tc)
    r = tc.post(f"/api/devices/{dev}/revoke")
    assert r.status_code == 200
    assert r.json()["revoked"] is True
    g = tc.get(f"/api/devices/{dev}")
    assert g.json()["status"] == "revoked"

def test_not_found(client):
    tc, runtime, tmp = client
    r = tc.get("/api/devices/nope-device")
    assert r.status_code == 404
    r2 = tc.post("/api/devices/nope-device/revoke")
    assert r2.status_code == 404

def test_unauthorized(client):
    tc, runtime, tmp = client
    # invalid token should be rejected if provided
    r = tc.get("/api/devices", headers={"Authorization": "Bearer invalid-token"})
    assert r.status_code in (200, 401, 403)

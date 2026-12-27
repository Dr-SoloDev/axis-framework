"""B2-Pairing QR + pairing flow (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""

from __future__ import annotations

import base64
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.auth import (
    TokenStore,
    reset_rate_limits,
    reset_default_store,
    TOKEN_TTL_SECONDS,
)
from solocorp_app.pairing import (
    DeviceStore,
    reset_default_device_store,
    _consume_pairing,
    _pairing_status,
    _make_qr_png,
)
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    reset_rate_limits()
    reset_default_store()
    reset_default_device_store()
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


def test_make_qr_png_is_png():
    png = _make_qr_png("hello-pairing")
    assert png.startswith(b"\x89PNG")
    assert len(png) > 100


def test_qr_endpoint_returns_png(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/png")
    assert r.content.startswith(b"\x89PNG")


def test_qr_endpoint_json_contains_token_and_data_url(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    assert r.status_code == 200
    data = r.json()
    assert "pairing_token" in data
    assert data["pairing_token"].startswith("pairing_")
    assert data["qr_data_url"].startswith("data:image/png;base64,")
    b64 = data["qr_data_url"].split(",", 1)[1]
    assert base64.b64decode(b64).startswith(b"\x89PNG")
    assert "expires_at" in data


def test_verify_valid_pairing_returns_session(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    v = client.post(
        "/api/pairing/verify",
        json={"pairing_token": token, "device_info": {"name": "phone", "fingerprint": "fp1"}},
    )
    assert v.status_code == 200
    data = v.json()
    assert data["session_token"].startswith("session_")
    assert "device_id" in data
    assert "expires_at" in data


def test_verify_invalid_token_rejected(client):
    reset_rate_limits()
    v = client.post("/api/pairing/verify", json={"pairing_token": "pairing_nope"})
    assert v.status_code == 401


def test_verify_expired_token_rejected(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    r = store.generate("pairing")
    import sqlite3

    conn = sqlite3.connect(str(tmp_path / "auth.db"))
    conn.execute(
        "UPDATE tokens SET expires_at='2020-01-01T00:00:00+00:00' WHERE token_id=?",
        (r["token_id"],),
    )
    conn.commit()
    conn.close()
    assert _consume_pairing(store, r["token"], "dev1") is None


def test_pairing_token_single_use(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    first = client.post("/api/pairing/verify", json={"pairing_token": token})
    assert first.status_code == 200
    second = client.post("/api/pairing/verify", json={"pairing_token": token})
    assert second.status_code == 401


def test_device_registered_after_pairing(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    v = client.post("/api/pairing/verify", json={"pairing_token": token})
    device_id = v.json()["device_id"]
    # device store on runtime
    from solocorp_app.app import create_app  # noqa: F401

    # query devices via pairing? list not exposed; check DeviceStore direct not available.
    # Instead verify session token carries device_id
    session_token = v.json()["session_token"]
    from solocorp_app.auth import TokenStore

    # find default store? runtime store persists in app; re-verify token via endpoint
    vr = client.post("/api/auth/token/verify", json={"token": session_token})
    assert vr.json()["valid"] is True
    assert vr.json()["device_id"] == device_id


def test_pairing_status_pending_then_paired(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    st = client.get("/api/pairing/status", params={"pairing_token": token})
    assert st.status_code == 200
    assert st.json()["paired"] is False
    client.post("/api/pairing/verify", json={"pairing_token": token})
    st2 = client.get("/api/pairing/status", params={"pairing_token": token})
    assert st2.status_code == 200
    assert st2.json()["paired"] is True


def test_revoke_device(client):
    reset_rate_limits()
    r = client.get("/api/pairing/qr", params={"format": "json"})
    token = r.json()["pairing_token"]
    v = client.post("/api/pairing/verify", json={"pairing_token": token})
    device_id = v.json()["device_id"]
    rv = client.post("/api/pairing/revoke", json={"device_id": device_id})
    assert rv.status_code == 200
    assert rv.json()["revoked"] is True


def test_store_level_consume_and_status(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    ds = DeviceStore(tmp_path / "dev.db")
    r = store.generate("pairing")
    assert _consume_pairing(store, r["token"], "d9") is not None
    st = _pairing_status(store, r["token"])
    assert st["paired"] is True
    assert st["device_id"] == "d9"
    # expired handling
    r2 = store.generate("pairing")
    import sqlite3

    conn = sqlite3.connect(str(tmp_path / "auth.db"))
    conn.execute(
        "UPDATE tokens SET expires_at='2020-01-01T00:00:00+00:00' WHERE token_id=?",
        (r2["token_id"],),
    )
    conn.commit()
    conn.close()
    assert _pairing_status(store, r2["token"])["paired"] is False

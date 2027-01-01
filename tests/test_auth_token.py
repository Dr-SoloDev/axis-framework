"""B1-Auth token infrastructure (SOLOCORP-REMOTE-ACCESS-D1 §5/§8).

HTTP-level + store-level contract for token generate/verify/revoke/expiry/type
validation/rate-limit/hash security.
"""

from __future__ import annotations

import os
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
    hash_token,
    verify_token_hash,
    reset_rate_limits,
    reset_default_store,
    TOKEN_TYPES,
    TOKEN_TTL_SECONDS,
    RATE_LIMIT,
)
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    reset_rate_limits()
    reset_default_store()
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


# ---------------------------------------------------------------- store level


def test_hash_is_argon2_and_verifies():
    h = hash_token("secret-token-value")
    assert h.startswith("$argon2id$")
    assert verify_token_hash("secret-token-value", h) is True
    assert verify_token_hash("wrong", h) is False


def test_generate_returns_plain_once_and_hash_stored(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    res = store.generate("session", device_id="dev1")
    assert "token" in res
    assert len(res["token"].encode()) >= 32
    # stored hash is argon2, not sha256 of the token
    row_token_hash = None
    import sqlite3

    conn = sqlite3.connect(str(tmp_path / "auth.db"))
    conn.row_factory = sqlite3.Row
    r = conn.execute(
        "SELECT token_hash FROM tokens WHERE token_id=?", (res["token_id"],)
    ).fetchone()
    row_token_hash = r["token_hash"]
    assert row_token_hash.startswith("$argon2id$")
    assert res["token"] not in row_token_hash


def test_token_prefix_matches_type(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    for t in TOKEN_TYPES:
        r = store.generate(t)
        assert r["token"].startswith(f"{t}_")
        assert r["type"] == t


def test_verify_valid_token(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    r = store.generate("device", device_id="d1")
    v = store.verify(r["token"])
    assert v["valid"] is True
    assert v["type"] == "device"
    assert v["device_id"] == "d1"
    assert v["token_id"] == r["token_id"]


def test_verify_invalid_token(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    v = store.verify("nope_not_a_token")
    assert v["valid"] is False


def test_revoke_token(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    r = store.generate("pairing")
    assert store.revoke(r["token_id"]) is True
    v = store.verify(r["token"])
    assert v["valid"] is False
    assert v["reason"] == "revoked"


def test_revoke_all_for_device(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    store.generate("session", device_id="devX")
    store.generate("device", device_id="devX")
    store.generate("session", device_id="other")
    n = store.revoke_all("devX")
    assert n == 2


def test_expired_token_invalid(tmp_path):
    store = TokenStore(tmp_path / "auth.db")
    # generate then manually expire
    r = store.generate("pairing")
    import sqlite3

    conn = sqlite3.connect(str(tmp_path / "auth.db"))
    conn.execute(
        "UPDATE tokens SET expires_at='2020-01-01T00:00:00+00:00' WHERE token_id=?",
        (r["token_id"],),
    )
    conn.commit()
    conn.close()
    v = store.verify(r["token"])
    assert v["valid"] is False
    assert v["reason"] == "expired"


def test_ttl_values():
    assert TOKEN_TTL_SECONDS["pairing"] == 5 * 60
    assert TOKEN_TTL_SECONDS["session"] == 30 * 24 * 3600
    assert TOKEN_TTL_SECONDS["device"] == 90 * 24 * 3600


def test_cleanup_removes_expired(tmp_path):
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
    assert store.cleanup() >= 1
    assert store.verify(r["token"])["valid"] is False


# ---------------------------------------------------------------- http level


def test_http_generate_verify_revoke(client):
    reset_rate_limits()
    r = client.post(
        "/api/auth/token/generate", json={"type": "session", "device_id": "d1"}
    )
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == "session"
    assert "token" in data
    token = data["token"]
    v = client.post("/api/auth/token/verify", json={"token": token})
    assert v.status_code == 200
    assert v.json()["valid"] is True
    rv = client.post("/api/auth/token/revoke", json={"token_id": data["token_id"]})
    assert rv.status_code == 200
    assert rv.json()["revoked"] is True


def test_http_invalid_type(client):
    reset_rate_limits()
    r = client.post("/api/auth/token/generate", json={"type": "bogus"})
    assert r.status_code == 422


def test_http_list_tokens_masked(client):
    reset_rate_limits()
    r = client.post(
        "/api/auth/token/generate", json={"type": "device", "device_id": "d2"}
    )
    assert r.status_code == 200
    lst = client.get("/api/auth/tokens", params={"device_id": "d2"})
    assert lst.status_code == 200
    items = lst.json()["tokens"]
    assert len(items) >= 1
    for item in items:
        assert "token" not in item or item.get("token") is None


def test_http_revoke_all(client):
    reset_rate_limits()
    client.post(
        "/api/auth/token/generate", json={"type": "session", "device_id": "devZ"}
    )
    client.post(
        "/api/auth/token/generate", json={"type": "device", "device_id": "devZ"}
    )
    r = client.post("/api/auth/token/revoke-all", json={"device_id": "devZ"})
    assert r.status_code == 200
    assert r.json()["revoked_count"] == 2


def test_http_rate_limit(client):
    reset_rate_limits()
    statuses = []
    for _ in range(RATE_LIMIT + 5 if False else 12):
        r = client.post("/api/auth/token/generate", json={"type": "pairing"})
        statuses.append(r.status_code)
    assert 429 in statuses

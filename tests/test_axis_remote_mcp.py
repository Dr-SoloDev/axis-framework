"""OAuth hardening for axis_remote_mcp: fail-closed, digest compare, expiry.

No network: everything runs in-process through FastAPI's TestClient.
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

import axis_remote_mcp as arm

SECRET = "test-client-secret"


@pytest.fixture()
def client():
    return TestClient(arm.app)


@pytest.fixture(autouse=True)
def _oauth_env(monkeypatch):
    monkeypatch.setattr(arm, "OAUTH_CLIENT_ID", "axis-mcp-client")
    monkeypatch.setattr(arm, "OAUTH_CLIENT_SECRET", SECRET)
    monkeypatch.setattr(arm, "OAUTH_TOKENS", {})
    monkeypatch.delenv("AXIS_MCP_TOKEN_TTL_S", raising=False)
    monkeypatch.delenv("SOLOCORP_API_KEY", raising=False)


def test_sse_endpoint_uses_imported_asyncio() -> None:
    """SSE generator calls asyncio.sleep(30) — the module must import asyncio."""
    import inspect

    source = inspect.getsource(arm.mcp_sse)
    if "asyncio." in source:
        assert arm.asyncio is not None


def _post_token(client, **overrides):
    payload = {
        "grant_type": "client_credentials",
        "client_id": "axis-mcp-client",
        "client_secret": SECRET,
    }
    payload.update(overrides)
    return client.post("/oauth/token", json=payload)


# ── /oauth/token ────────────────────────────────────────────────


def test_token_refused_when_secret_unset(client, monkeypatch):
    monkeypatch.setattr(arm, "OAUTH_CLIENT_SECRET", "")
    resp = _post_token(client)
    assert resp.status_code == 503
    assert "AXIS_MCP_CLIENT_SECRET" in resp.json()["detail"]
    assert arm.OAUTH_TOKENS == {}


def test_token_rejected_for_wrong_secret(client):
    assert _post_token(client, client_secret="wrong").status_code == 401


def test_token_rejected_when_secret_omitted(client):
    resp = client.post("/oauth/token", json={"grant_type": "client_credentials"})
    assert resp.status_code == 401


def test_token_rejected_for_wrong_client_id(client):
    assert _post_token(client, client_id="someone-else").status_code == 401


def test_non_ascii_secret_is_rejected_not_crashing(client):
    resp = _post_token(client, client_secret="รหัสผ่าน")
    assert resp.status_code == 401


def test_token_issued_for_valid_credentials(client):
    resp = _post_token(client)
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    assert token.startswith("axis_")
    assert arm.OAUTH_TOKENS[token]["client_id"] == "axis-mcp-client"


def test_token_defaults_client_id_when_omitted(client):
    resp = _post_token(client, client_id="")
    assert resp.status_code == 200
    assert (
        arm.OAUTH_TOKENS[resp.json()["access_token"]]["client_id"] == "axis-mcp-client"
    )


# ── expiry / revocation ────────────────────────────────────────


def test_default_ttl_is_one_hour():
    before = time.time()
    token = arm.create_oauth_token("axis-mcp-client")
    assert before + 3600 <= arm.OAUTH_TOKENS[token]["expires_at"] <= time.time() + 3600


def test_ttl_env_override(monkeypatch):
    monkeypatch.setenv("AXIS_MCP_TOKEN_TTL_S", "5")
    before = time.time()
    token = arm.create_oauth_token("axis-mcp-client")
    ttl = arm.OAUTH_TOKENS[token]["expires_at"] - before
    assert 5 <= ttl < 5.5  # 5s from call time, allow scheduling slack


def test_validate_token_rejects_and_revokes_expired_token():
    token = arm.create_oauth_token("axis-mcp-client")
    arm.OAUTH_TOKENS[token]["expires_at"] = time.time() - 1
    assert arm.validate_token(token) is None
    assert token not in arm.OAUTH_TOKENS


def test_validate_token_accepts_live_token():
    token = arm.create_oauth_token("axis-mcp-client")
    assert arm.validate_token(token)["client_id"] == "axis-mcp-client"


def test_revocation_by_deleting_key():
    token = arm.create_oauth_token("axis-mcp-client")
    del arm.OAUTH_TOKENS[token]
    assert arm.validate_token(token) is None


# ── middleware on department endpoints ────────────────────────


def _initialize(client, headers):
    return client.post(
        "/cfo",
        headers=headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )


def test_live_bearer_token_accepted(client):
    token = arm.create_oauth_token("axis-mcp-client")
    assert _initialize(client, {"Authorization": f"Bearer {token}"}).status_code == 200


def test_expired_bearer_token_rejected(client):
    token = arm.create_oauth_token("axis-mcp-client")
    arm.OAUTH_TOKENS[token]["expires_at"] = time.time() - 1
    assert _initialize(client, {"Authorization": f"Bearer {token}"}).status_code == 401


def test_api_key_uses_digest_match(client, monkeypatch):
    monkeypatch.setenv("SOLOCORP_API_KEY", "real-api-key")
    assert _initialize(client, {"X-API-Key": "real-api-key"}).status_code == 200
    assert _initialize(client, {"X-API-Key": "wrong-key"}).status_code == 401

"""B4-HTTPS self-signed cert + trust flow (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.auth import reset_rate_limits, reset_default_store
from solocorp_app.cert import (
    CertManager,
    reset_default_cert_manager,
    get_cert_manager,
    cert_fingerprint,
    needs_renewal,
    is_expired,
)
from solocorp_app.pairing import reset_default_device_store
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_dir))
    monkeypatch.setenv("SOLOCORP_CERT_DIR", str(tmp_path / "certs"))
    reset_rate_limits()
    reset_default_store()
    reset_default_device_store()
    reset_default_cert_manager()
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
    runtime.cert_manager = CertManager(base_dir=tmp_path / "certs")
    with TestClient(create_app(runtime), base_url=BASE_URL) as test_client:
        yield test_client, runtime, tmp_path


def test_cert_generation(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    cp, kp = mgr.generate()
    assert cp.is_file()
    assert kp.is_file()
    assert (kp.stat().st_mode & 0o777) == 0o600


def test_cert_validity_365(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    mgr.generate()
    cert = mgr.load_cert()
    delta = cert.not_valid_after_utc - cert.not_valid_before_utc
    assert 364 <= delta.days <= 365


def test_cert_san_includes_localhost_and_lan(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    mgr.generate()
    cert = mgr.load_cert()
    from cryptography import x509

    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    dns = san.get_values_for_type(x509.DNSName)
    ips = [str(x) for x in san.get_values_for_type(x509.IPAddress)]
    assert "solocorp.local" in dns
    assert "127.0.0.1" in ips


def test_cert_fingerprint_endpoint(client):
    tc, runtime, tmp = client
    runtime.cert_manager.generate()
    r = tc.get("/api/cert/fingerprint")
    assert r.status_code == 200
    data = r.json()
    assert "fingerprint" in data
    assert len(data["fingerprint"]) == 95
    assert "fingerprint_hex" in data
    assert len(data["fingerprint_hex"]) == 64


def test_ca_download(client):
    tc, runtime, tmp = client
    runtime.cert_manager.generate()
    r = tc.get("/api/cert/ca")
    assert r.status_code == 200
    assert b"BEGIN CERTIFICATE" in r.content
    assert r.headers.get("content-disposition", "").find("solocorp.crt") >= 0


def test_tls_mode_main(tmp_path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SOLOCORP_CERT_DIR", str(tmp_path / "certs"))
    from solocorp_app.__main__ import tls_enabled, resolve_binding

    assert tls_enabled(env={"SOLOCORP_APP_TLS": "1"}, argv=[]) is True
    assert tls_enabled(env={}, argv=["--tls"]) is True
    assert tls_enabled(env={}, argv=[]) is False
    assert resolve_binding(env={"SOLOCORP_APP_BIND": "lan"}, argv=["--tls"]) == ("0.0.0.0", 8766)


def test_http_fallback_default():
    from solocorp_app.__main__ import resolve_binding

    host, port = resolve_binding(env={}, argv=[])
    assert (host, port) == ("127.0.0.1", 8766)


def test_cert_renewal_near_expiry(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    mgr.generate()
    from datetime import datetime, timedelta, timezone

    original = mgr.not_valid_after
    mgr.not_valid_after = lambda: datetime.now(timezone.utc) + timedelta(days=10)
    assert mgr.needs_renewal() is True
    mgr.not_valid_after = original


def test_cert_expiry_check(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    assert mgr.is_expired() is True
    mgr.generate()
    assert mgr.is_expired() is False


def test_trust_page(client):
    tc, runtime, tmp = client
    runtime.cert_manager.generate()
    r = tc.get("/trust")
    assert r.status_code == 200
    assert ("fingerprint" in r.text.lower()) or ("SHA-256" in r.text)


def test_cert_file_permissions(client):
    tc, runtime, tmp = client
    mgr = runtime.cert_manager
    cp, kp = mgr.generate()
    assert (kp.stat().st_mode & 0o777) == 0o600

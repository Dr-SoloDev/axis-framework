"""Base URL rules: API root only, endpoint preview, private config file.

Owner walkthrough P1-B: a base URL pasted from provider docs
(``.../v1/models``) made the app call ``/v1/models/chat/completions`` and return
an opaque 502. Save must refuse an endpoint-shaped URL, and Settings must show
exactly which URL will be called.
"""

from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.llm import ProviderTransportError, preview_endpoint, resolve_endpoint
from solocorp_app.provider import (
    ProviderError,
    ProviderSettings,
    ProviderStore,
    normalize_base_url,
)
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def store(tmp_path: Path) -> ProviderStore:
    return ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )


# ── save-time validation ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "bad_url",
    [
        "https://api.maxplus-ai.cc/chinese-ai/v1/models",
        "https://api.example.com/v1/chat/completions",
        "https://api.example.com/v1/completions",
        "https://api.example.com/v1/responses",
        "https://api.example.com/v1/models/",
    ],
)
def test_endpoint_shaped_base_urls_are_rejected(store, bad_url: str) -> None:
    with pytest.raises(ProviderError) as excinfo:
        store.save(provider="openai", model="gpt-4o-mini", base_url=bad_url)

    message = str(excinfo.value)
    assert "รากของ API" in message
    assert "/models" in message or "/chat/completions" in message
    assert not store.config_path.exists(), "invalid input must not be persisted"


def test_responses_base_url_fails_fast_with_f11_message(store) -> None:
    """F11/D-CEO-1: /responses-only gateways are unsupported — fail fast with
    a message naming the limitation, never a silent /chat/completions append."""
    with pytest.raises(ProviderError) as excinfo:
        store.save(
            provider="openai",
            model="gpt-4o-mini",
            base_url="https://api.example.com/v1/responses",
        )
    message = str(excinfo.value)
    assert "/responses" in message
    assert "/chat/completions" in message
    assert "F11" in message
    assert not store.config_path.exists()

    with pytest.raises(ProviderTransportError) as preview_info:
        preview_endpoint("openai", "https://api.example.com/v1/responses")
    preview_message = str(preview_info.value)
    assert "/responses" in preview_message
    assert "/chat/completions" in preview_message


def test_trailing_slash_is_stripped(store) -> None:
    settings = store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1/",
    )
    assert settings.base_url == "https://api.example.com/v1"
    saved = json.loads(store.config_path.read_text(encoding="utf-8"))
    assert saved["base_url"] == "https://api.example.com/v1"


def test_root_base_url_is_accepted(store) -> None:
    settings = store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1",
    )
    assert settings.base_url == "https://api.example.com/v1"


def test_http_is_only_allowed_for_loopback(store) -> None:
    with pytest.raises(ProviderError, match="loopback"):
        store.save(
            provider="openai",
            model="gpt-4o-mini",
            base_url="http://api.example.com/v1",
        )

    settings = store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="http://127.0.0.1:8899/v1",
    )
    assert settings.base_url == "http://127.0.0.1:8899/v1"


def test_base_url_without_a_host_is_rejected(store) -> None:
    with pytest.raises(ProviderError, match="host"):
        store.save(provider="openai", model="gpt-4o-mini", base_url="https:///v1")


def test_non_http_scheme_is_rejected(store) -> None:
    with pytest.raises(ProviderError, match="http"):
        store.save(provider="openai", model="gpt-4o-mini", base_url="ftp://x.test/v1")


def test_normalize_is_a_pure_helper() -> None:
    assert normalize_base_url("  https://h.test/v1/  ") == "https://h.test/v1"
    assert normalize_base_url("") is None
    assert normalize_base_url(None) is None


# ── endpoint preview ────────────────────────────────────────────────────────


def test_preview_appends_chat_completions() -> None:
    assert (
        preview_endpoint("openai", "https://api.example.com/v1")
        == "https://api.example.com/v1/chat/completions"
    )


def test_preview_uses_the_provider_default_when_no_base_url() -> None:
    assert (
        preview_endpoint("openai", None) == "https://api.openai.com/v1/chat/completions"
    )


def test_preview_rejects_unknown_provider_without_base_url() -> None:
    with pytest.raises(ProviderTransportError):
        preview_endpoint("custom-vendor", None)


def test_resolve_endpoint_matches_the_preview(store) -> None:
    settings = store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1",
    )
    assert resolve_endpoint(settings) == preview_endpoint(
        settings.provider, settings.base_url
    )


def test_status_includes_the_endpoint(store) -> None:
    store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1",
        api_key="sk-test-key-123456",
    )
    status = store.status()
    assert status["endpoint"] == "https://api.example.com/v1/chat/completions"
    assert status["endpoint_error"] is None


def test_status_reports_endpoint_error_for_unknown_provider(store) -> None:
    store.save(provider="custom-vendor", model="m1", api_key="sk-test-key-123456")
    status = store.status()
    assert status["endpoint"] is None
    assert "base_url" in (status["endpoint_error"] or "")


# ── config file permissions (P2) ────────────────────────────────────────────


def test_provider_config_is_private(store) -> None:
    store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1",
        api_key="sk-test-key-123456",
    )
    config_mode = stat.S_IMODE(store.config_path.stat().st_mode)
    credential_mode = stat.S_IMODE(store.credentials_path.stat().st_mode)
    assert config_mode == 0o600
    assert credential_mode == 0o600


# ── settings page ───────────────────────────────────────────────────────────


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    store = ProviderStore(
        config_path=tmp_path / "provider-config" / "provider.json",
        credentials_path=tmp_path / "provider-config" / "provider.credentials.json",
        env={},
    )
    store.save(
        provider="openai",
        model="gpt-4o-mini",
        base_url="https://api.example.com/v1",
        api_key="sk-test-key-123456",
    )
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry),
        provider=store,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    app = create_app(runtime)
    with TestClient(app, base_url=BASE_URL) as client:
        yield client, store


def test_settings_page_shows_the_endpoint(shell) -> None:
    client, _ = shell
    html = client.get("/settings/provider").text
    assert "จะเรียก: https://api.example.com/v1/chat/completions" in html


def test_settings_hint_explains_root_url(shell) -> None:
    client, _ = shell
    html = client.get("/settings/provider").text
    assert "รากของ API" in html
    assert "/chat/completions" in html


def test_invalid_save_shows_error_and_preview_without_writing(shell) -> None:
    client, store = shell
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/settings/provider")
        token = client.cookies.get("solocorp_csrf")

    before = store.config_path.read_bytes()
    response = client.post(
        "/settings/provider",
        data={
            "csrf_token": token,
            "provider": "openai",
            "model": "gpt-4o-mini",
            "base_url": "https://api.example.com/v1/models",
            "api_key": "",
        },
        follow_redirects=False,
    )

    assert response.status_code == 400
    assert "รากของ API" in response.text
    assert "จะเรียก:" in response.text  # preview for the rejected input
    assert store.config_path.read_bytes() == before, "invalid input must not be saved"


def test_unknown_provider_settings_shows_endpoint_error(shell) -> None:
    client, store = shell
    store.save(provider="custom-vendor", model="m1", api_key="sk-test-key-123456")
    html = client.get("/settings/provider").text
    assert "base_url" in html  # endpoint_error text is rendered under Endpoint

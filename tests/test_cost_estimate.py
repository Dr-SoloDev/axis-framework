"""E7 — pre-run cost estimate: known / unknown / unconfigured, no HTTP.

The estimate must be honest: a model that is not in the price table returns
``unknown`` with no number, and estimating never sends a request to the
provider. Both are asserted here, plus the API, UI and CLI surfaces.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app import cost
from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


def _store(
    tmp_path: Path, *, provider: str, model: str, key: str | None
) -> ProviderStore:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    store.save(
        provider=provider,
        model=model,
        base_url="http://127.0.0.1:9/v1",
        api_key=key,
    )
    return store


# ── pure estimator ──────────────────────────────────────────────────────────


def test_known_model_has_price_currency_and_approximation() -> None:
    result = cost.estimate("openai", "gpt-4o-mini", "ก" * 400, output_tokens=800)

    assert result["state"] == "known"
    assert result["currency"] == "USD"
    assert result["input_tokens_estimate"] == 100
    assert result["output_tokens_estimate"] == 800
    expected = (100 / 1_000_000) * 0.15 + (800 / 1_000_000) * 0.6
    assert result["estimated_usd"] == round(expected, 6)
    assert result["formatted"].startswith("≈ $")
    assert "in ~100" in result["formatted"]
    assert "openai/gpt-4o-mini" in result["formatted"]


def test_unknown_model_returns_unknown_without_a_guess() -> None:
    result = cost.estimate("acme", "mystery-model-9", "hello world")

    assert result["state"] == "unknown"
    assert result["estimated_usd"] is None
    assert result["currency"] is None
    assert "unknown" in result["formatted"]
    assert "mystery-model-9" in result["formatted"]


def test_empty_price_table_makes_everything_unknown() -> None:
    result = cost.estimate("openai", "gpt-4o-mini", "hello", table={"models": {}})
    assert result["state"] == "unknown"
    assert result["estimated_usd"] is None


def test_invalid_price_entry_is_unknown_not_zero() -> None:
    table = {
        "currency": "USD",
        "models": {"openai/gpt-4o-mini": {"input_per_mtok": "n/a"}},
    }
    result = cost.estimate("openai", "gpt-4o-mini", "hello", table=table)
    assert result["state"] == "unknown"


def test_token_heuristic_is_declared() -> None:
    assert cost.CHARS_PER_TOKEN == 4.0
    assert cost.estimate_tokens("") == 0
    assert cost.estimate_tokens("abcd") == 1
    assert cost.estimate_tokens("a" * 401) == 101
    result = cost.estimate("openai", "gpt-4o-mini", "abcd")
    assert result["heuristic"]["chars_per_token"] == 4.0
    assert result["heuristic"]["output_tokens_default"] == 800


def test_output_tokens_is_configurable() -> None:
    result = cost.estimate("openai", "gpt-4o-mini", "", output_tokens=1234)
    assert result["output_tokens_estimate"] == 1234


# ── unconfigured ────────────────────────────────────────────────────────────


def test_no_provider_config_is_unconfigured(tmp_path: Path) -> None:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    result = cost.estimate_from_store(store, "hello")
    assert result["state"] == "unconfigured"
    assert result["estimated_usd"] is None


def test_missing_credential_is_unconfigured(tmp_path: Path) -> None:
    store = _store(tmp_path, provider="openai", model="gpt-4o-mini", key=None)
    result = cost.estimate_from_store(store, "hello")
    assert result["state"] == "unconfigured"
    assert "credential" in result["formatted"]


def test_configured_store_estimates_without_network(
    tmp_path: Path, monkeypatch
) -> None:
    store = _store(
        tmp_path, provider="openai", model="gpt-4o-mini", key="sk-test-key-123456"
    )

    def explode(*args, **kwargs):  # pragma: no cover - must never run
        raise AssertionError("estimate must not perform HTTP")

    monkeypatch.setattr(urllib.request, "urlopen", explode)
    result = cost.estimate_from_store(store, "x" * 400)

    assert result["state"] == "known"
    assert result["estimated_usd"] is not None


# ── API + UI ────────────────────────────────────────────────────────────────


class _FakeClient:
    def __init__(self, artifact_dir: Path) -> None:
        self.artifact_dir = artifact_dir

    def request(self, method, params, *, timeout):
        return {"tools": [{"name": "create_content_draft"}]}

    def call_tool(self, name, arguments, *, timeout):
        artifact = self.artifact_dir / "estimate-turn.md"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text("# draft\n", encoding="utf-8")
        return {
            "result": json.dumps(
                {
                    "status": "created",
                    "filename": artifact.name,
                    "path": f"content/{artifact.name}",
                    "bytes": artifact.stat().st_size,
                }
            )
        }

    def close(self) -> None:
        pass


def _shell(tmp_path: Path, monkeypatch, *, key: str | None):
    data_root = tmp_path / "data"
    artifact_dir = data_root / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # Operator step from the MCP hub: Content Creator ships disabled in the
    # Default module set, so a real turn needs it enabled first.
    registry.update("content-creator", "enabled")
    host = ModuleHost(
        registry, client_factory=lambda command, **kwargs: _FakeClient(artifact_dir)
    )
    provider = _store(tmp_path, provider="openai", model="gpt-4o-mini", key=key)
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=provider,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    app = create_app(runtime)

    class Client(TestClient):
        def __enter__(self_inner):
            self_inner._ctx = TestClient.__enter__(self_inner)
            return self_inner

    client = TestClient(app, base_url=BASE_URL)
    return SimpleNamespace(client=client, runtime=runtime, data_root=data_root), client


def _csrf(client: TestClient) -> str:
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/chat")
        token = client.cookies.get("solocorp_csrf")
    return token


@pytest.fixture
def api(tmp_path: Path, monkeypatch):
    shell, client = _shell(tmp_path, monkeypatch, key="sk-test-key-123456")
    with client:
        yield shell


def test_estimate_endpoint_returns_numbers_without_calling_provider(
    api, monkeypatch
) -> None:
    def explode(*args, **kwargs):  # pragma: no cover - must never run
        raise AssertionError("estimate endpoint must not call the provider")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    response = api.client.post("/api/chat/estimate", json={"brief": "ก" * 400})

    assert response.status_code == 200
    payload = response.json()
    assert payload["state"] == "known"
    assert payload["currency"] == "USD"
    assert payload["estimated_usd"] > 0
    assert payload["formatted"].startswith("≈ $")


def test_estimate_endpoint_unconfigured_when_credential_missing(
    tmp_path: Path, monkeypatch
) -> None:
    shell, client = _shell(tmp_path, monkeypatch, key=None)
    with client:
        response = client.post("/api/chat/estimate", json={"brief": "hello"})
        assert response.status_code == 200
        assert response.json()["state"] == "unconfigured"


def test_estimate_endpoint_rejects_overlong_brief(api) -> None:
    response = api.client.post("/api/chat/estimate", json={"brief": "x" * 2001})
    assert response.status_code == 400


def test_chat_page_shows_the_estimate_line(api) -> None:
    html = api.client.get("/chat").text
    assert 'id="estimate-line"' in html
    assert "ประมาณการ" in html
    assert "≈" in html
    assert "ยังไม่เรียก provider" in html


def test_post_turn_html_keeps_a_real_estimate(api) -> None:
    """After a turn the line must show the estimate, not the empty placeholder."""

    token = _csrf(api.client)
    response = api.client.post(
        "/chat",
        data={"csrf_token": token, "brief": "เขียนโพสต์ LinkedIn"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    html = api.client.get(response.headers["location"]).text
    assert 'id="estimate-line"' in html
    assert "≈ $" in html
    assert "≈ —" not in html


def test_turn_records_estimate_and_actual_usage(api) -> None:
    token = _csrf(api.client)
    response = api.client.post(
        "/chat",
        json={"brief": "เขียนโพสต์ LinkedIn"},
        headers={"X-CSRF-Token": token},
    )
    payload = response.json()
    assert payload["status"] == "completed"
    provider = payload["provider"]
    assert provider["estimate"]["state"] in ("known", "unknown", "unconfigured")
    assert payload["estimate"] == provider["estimate"]

    task = api.runtime.tasks()[0]
    assert task["provider"]["estimate"] == provider["estimate"]


# ── CLI ─────────────────────────────────────────────────────────────────────


def test_cli_estimate_dry_run_does_not_run(monkeypatch, tmp_path: Path, capsys) -> None:
    from solocorp_app.cli import draft_command

    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    (data_root / "config").mkdir(parents=True)
    (data_root / "config" / "provider.json").write_text(
        json.dumps(
            {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
                "base_url": None,
            }
        ),
        encoding="utf-8",
    )
    (data_root / "config" / "provider.credentials.json").write_text(
        json.dumps({"SOLOCORP_PROVIDER_API_KEY": "sk-test-key-123456"}),
        encoding="utf-8",
    )

    code = draft_command(
        [
            "--title",
            "T",
            "--topic",
            "X",
            "--audience",
            "Y",
            "--estimate",
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    assert "≈ $" in captured.out
    assert "ไม่ได้รันงาน" in captured.out
    # dry run: no task, no artifact, no module process
    assert not (data_root / "central_bus" / "content" / "tasks").exists()


def test_cli_prints_estimate_line_before_running(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    from axis_mcp.module_registry import ModuleRegistry
    from solocorp_app.cli import draft_command

    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    monkeypatch.delenv("SOLOCORP_BUS_ROOT", raising=False)
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)
    # Enable Content Creator exactly like an operator does at the MCP hub
    # before running a real draft (it starts disabled in the Default set).
    ModuleRegistry().update("content-creator", "enabled")

    code = draft_command(["--title", "T", "--topic", "X", "--audience", "Y"])

    captured = capsys.readouterr()
    assert code == 0
    assert "estimate:" in captured.err
    assert "≈" in captured.err
    payload = json.loads(captured.out)
    assert payload["provider"]["estimate"]["state"] == "unconfigured"

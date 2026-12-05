"""CAIO Phase 2 — standalone MCP tools and stdio registry."""

from __future__ import annotations

import asyncio
import json
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from axis_mcp.caio import server, tools

NOW = datetime.now(timezone.utc)


def _payload(text: str) -> dict:
    return json.loads(text)


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    data = tmp_path / "data"
    bus = tmp_path / "bus"
    config = tmp_path / "config"
    for path in (data, bus, config):
        path.mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.setenv("SOLOCORP_BUS_DIR", str(bus))
    monkeypatch.setenv("SOLOCORP_CONFIG_DIR", str(config))
    monkeypatch.delenv("SOLOCORP_PROVIDER_API_KEY", raising=False)
    monkeypatch.delenv("SOLOCORP_LLM_DAILY_REQUESTS", raising=False)
    monkeypatch.delenv("SOLOCORP_LLM_DAILY_OUTPUT_TOKENS", raising=False)
    monkeypatch.delenv("SOLOCORP_LLM_DAILY_COST_USD", raising=False)
    return {"root": tmp_path, "data": data, "bus": bus, "config": config}


def _write_ledger(env, rows):
    path = env["bus"] / "system" / "token-ledger.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )
    return path


def _write_app_usage(env, rows):
    path = env["data"] / "central_bus" / "content" / "llm-usage.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )
    return path


def _write_provider(env, *, base_url: str, key: str = "sk-caio-test-123456"):
    (env["config"] / "provider.json").write_text(
        json.dumps(
            {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "base_url": base_url,
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
            }
        ),
        encoding="utf-8",
    )
    (env["config"] / "provider.credentials.json").write_text(
        json.dumps({"SOLOCORP_PROVIDER_API_KEY": key}), encoding="utf-8"
    )


def test_department_info_lists_phase_tools_and_sources(env) -> None:
    data = _payload(tools.caio_department_info())

    assert data["status"] == "ok"
    assert data["department"] == "caio"
    assert data["head"] == "คิว (Q)"
    assert data["phase"].startswith("2")
    assert data["standalone"] is True
    assert data["registered"] is False
    assert data["applies_model_changes"] is True
    assert "workers/loop_runner" in data["applies_scope"]
    assert set(data["tools"]) == set(tools.TOOL_NAMES)
    assert data["sources"]["model_routing"]["available"] is True


def test_route_known_and_unknown(env) -> None:
    known = _payload(tools.caio_route_optimal_model("coding"))
    assert known["status"] == "ok"
    assert known["primary"] == "openai/gpt-4.1"
    assert known["fallbacks"]
    assert known["applied"] is False

    unknown = _payload(tools.caio_route_optimal_model("not-a-task"))
    assert unknown["status"] == "unknown"
    assert "coding" in unknown["supported"]
    assert unknown["applied"] is False


def test_quota_missing_data(env) -> None:
    data = _payload(tools.caio_model_quota())

    assert data["status"] == "error"
    assert data["error"] == "missing_data"
    assert str(env["bus"] / "system" / "token-ledger.jsonl") in data["message"]


def test_quota_present_lock_usage_and_limits(env, monkeypatch) -> None:
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "session_id": "ses_quota",
                "agent": "cto",
                "model": "openai/gpt-4o-mini",
                "requests": 2,
                "input": 100,
                "output": 50,
                "cost": 0.02,
                "ok": True,
            }
        ],
    )
    until = int((NOW + timedelta(minutes=10)).timestamp() * 1000)
    quota = env["bus"] / "system" / "llm_quota.json"
    quota.parent.mkdir(parents=True, exist_ok=True)
    quota.write_text(
        json.dumps({"locked_until_ms": until, "reason": "429", "model": "gpt-4o-mini"}),
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLOCORP_LLM_DAILY_REQUESTS", "10")
    monkeypatch.setenv("SOLOCORP_LLM_DAILY_COST_USD", "1.5")

    data = _payload(tools.caio_model_quota("openai/gpt-4o-mini"))

    assert data["status"] == "ok"
    assert data["usage"]["today"]["requests"] == 2
    assert data["usage"]["today"]["tokens"] == 150
    assert data["by_source"]["token-ledger"]["today"]["requests"] == 2
    assert data["dedupe"]["today"]["deduped"] is True
    assert data["dedupe"]["today"]["duplicates_removed"] == 0
    assert data["overlap_risk"] is False
    assert data["limits"] == {"requests": 10, "cost_usd": 1.5}
    assert data["limits_source"] == "env"
    assert data["lock"]["locked"] is True
    assert data["lock"]["reason"] == "429"


def test_quota_same_event_in_both_sources_counts_once(env) -> None:
    event = {
        "timestamp": NOW.isoformat(),
        "session_id": "ses_same",
        "ok": True,
        "provider": "openai",
        "model": "gpt-4o-mini",
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        "cost_usd": 0.1,
    }
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "session_id": "ses_same",
                "agent": "cto",
                "model": "openai/gpt-4o-mini",
                "requests": 1,
                "input": 10,
                "output": 5,
                "cost": 0.1,
            }
        ],
    )
    _write_app_usage(env, [event])

    data = _payload(tools.caio_model_quota())

    assert data["sources"] == ["token-ledger", "app-usage"]
    assert data["by_source"]["token-ledger"]["today"]["requests"] == 1
    assert data["by_source"]["app-usage"]["today"]["requests"] == 1
    assert data["usage"]["today"]["requests"] == 1
    assert data["usage"]["today"]["tokens"] == 15
    assert data["usage"]["today"]["total_cost_usd"] == 0.1
    assert data["dedupe"]["today"]["deduped"] is True
    assert data["dedupe"]["today"]["duplicates_removed"] == 1
    assert data["overlap_risk"] is False


def test_quota_distinct_events_count_fully(env) -> None:
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "session_id": "ses_a",
                "agent": "cto",
                "model": "openai/gpt-4o-mini",
                "requests": 1,
                "input": 10,
                "output": 5,
                "cost": 0.1,
            }
        ],
    )
    _write_app_usage(
        env,
        [
            {
                "timestamp": NOW.isoformat(),
                "session_id": "ses_b",
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 20, "completion_tokens": 10},
                "cost_usd": 0.2,
            }
        ],
    )

    data = _payload(tools.caio_model_quota())

    assert data["usage"]["today"]["requests"] == 2
    assert data["usage"]["today"]["tokens"] == 45
    assert data["usage"]["today"]["total_cost_usd"] == 0.3
    assert data["dedupe"]["today"]["duplicates_removed"] == 0
    assert data["overlap_risk"] is False


def test_quota_overlap_risk_when_dedupe_unprovable(env) -> None:
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "session_id": "ses_a",
                "agent": "cto",
                "model": "openai/gpt-4o-mini",
                "requests": 1,
                "input": 10,
                "output": 5,
                "cost": 0.1,
            }
        ],
    )
    _write_app_usage(
        env,
        [
            {
                "timestamp": NOW.isoformat(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 20, "completion_tokens": 10},
                "cost_usd": 0.2,
            }
        ],
    )

    data = _payload(tools.caio_model_quota())

    assert data["by_source"]["token-ledger"]["today"]["requests"] == 1
    assert data["by_source"]["app-usage"]["today"]["requests"] == 1
    assert data["usage"]["today"] is None
    assert data["overlap_risk"] is True
    assert data["dedupe"]["today"]["deduped"] is False
    assert data["dedupe"]["today"]["duplicates_removed"] == 0
    assert "cannot prove non-overlap" in data["dedupe"]["today"]["reason"]


def test_audit_from_ledger(env) -> None:
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "agent": "coo-kit",
                "model": "openai/gpt-4o-mini",
                "requests": 3,
                "input": 1000,
                "output": 500,
                "cost": 0.15,
            }
        ],
    )

    data = _payload(tools.caio_audit_token_usage(7))

    assert data["status"] == "ok"
    assert data["sources"] == ["token-ledger"]
    assert data["combined"]["requests"] == 3
    assert data["combined"]["tokens"] == 1500
    assert data["combined"]["by_agent"][0]["agent"] == "coo-kit"
    assert data["by_source"]["token-ledger"]["requests"] == 3
    assert data["overlap_risk"] is False


def test_audit_from_app_usage_and_unknown_model(env) -> None:
    _write_app_usage(
        env,
        [
            {
                "timestamp": NOW.isoformat(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                "cost_usd": 0.12,
            },
            {
                "timestamp": NOW.isoformat(),
                "ok": True,
                "provider": "unknown",
                "model": "not-priced",
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        ],
    )

    data = _payload(tools.caio_audit_token_usage(7))

    assert data["status"] == "ok"
    assert data["sources"] == ["app-usage"]
    assert data["combined"]["total_cost_usd"] == 0.12
    assert data["combined"]["cost_complete"] is False
    assert data["combined"]["unknown_cost_entries"] == 1
    assert data["by_source"]["app-usage"]["requests"] == 2


def test_provider_health_unconfigured_and_no_network(env, monkeypatch) -> None:
    called = {"count": 0}

    def explode(*args, **kwargs):
        called["count"] += 1
        raise AssertionError("network must not be called")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    data = _payload(tools.caio_provider_health())

    assert data["status"] == "unconfigured"
    assert data["network_called"] is False
    assert called["count"] == 0


def test_provider_health_configured_no_probe(env, monkeypatch) -> None:
    _write_provider(env, base_url="http://127.0.0.1:9/v1")
    called = {"count": 0}

    def explode(*args, **kwargs):
        called["count"] += 1
        raise AssertionError("network must not be called")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    data = _payload(tools.caio_provider_health())

    assert data["status"] == "configured"
    assert data["credential_present"] is True
    assert data["network_called"] is False
    assert called["count"] == 0


class HealthHandler(BaseHTTPRequestHandler):
    server: "HealthServer"

    def do_GET(self):  # noqa: N802
        self.server.paths.append(self.path)
        body = b'{"data": []}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return


class HealthServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), HealthHandler)
        self.paths: list[str] = []


def test_provider_health_probe_is_explicit(env) -> None:
    httpd = HealthServer()
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        _write_provider(env, base_url=f"http://127.0.0.1:{httpd.server_address[1]}/v1")
        data = _payload(tools.caio_provider_health(probe=True))
    finally:
        httpd.shutdown()
        httpd.server_close()

    assert data["status"] == "configured"
    assert data["network_called"] is True
    assert data["ok"] is True
    assert data["http_status"] == 200
    assert httpd.paths == ["/v1/models"]


def test_audit_separates_sources_when_overlap_cannot_be_proven(env) -> None:
    _write_ledger(
        env,
        [
            {
                "ts": NOW.isoformat(),
                "session_id": "ses_a",
                "agent": "coo-kit",
                "model": "openai/gpt-4o-mini",
                "requests": 2,
                "input": 100,
                "output": 50,
                "cost": 0.05,
            }
        ],
    )
    _write_app_usage(
        env,
        [
            {
                "timestamp": NOW.isoformat(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                "cost_usd": 0.01,
            }
        ],
    )

    data = _payload(tools.caio_audit_token_usage(7))

    assert data["by_source"]["token-ledger"]["requests"] == 2
    assert data["by_source"]["app-usage"]["requests"] == 1
    assert data["combined"] is None
    assert data["deduped"] is False
    assert data["overlap_risk"] is True
    assert "cannot prove non-overlap" in data["dedupe_reason"]


def test_stdio_server_registers_all_tools() -> None:
    listed = asyncio.run(server.mcp.list_tools())
    assert {tool.name for tool in listed} == set(tools.TOOL_NAMES)

def test_routing_config_models_all_exist_in_price_table() -> None:
    import json as _json

    routing = _json.loads(Path("config/model-routing.json").read_text(encoding="utf-8"))
    prices = _json.loads(Path("config/model-prices.json").read_text(encoding="utf-8"))
    models = set(prices["models"])
    for name, route in routing["routes"].items():
        assert route["primary"] in models, (name, route["primary"])
        for fallback in route["fallbacks"]:
            assert fallback in models, (name, fallback)

"""B3 hybrid intent + B4 argument collection (form and extractor)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.dept_router import (
    clear_tool_cache,
    collect_arguments,
    detect_department,
    form_fields,
    route_department,
    validate_arguments,
)
from solocorp_app.llm import parse_json_object
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

ARGS_TOOL = {
    "name": "cfo_budget_status",
    "description": "budget by year",
    "inputSchema": {
        "type": "object",
        "required": ["year"],
        "properties": {
            "year": {"type": "integer", "description": "พ.ศ. หรือ ค.ศ."},
            "quarter": {"type": "integer", "minimum": 1, "maximum": 4},
            "mode": {"type": "string", "enum": ["plan", "actual"]},
        },
    },
}


class FakeClient:
    def __init__(self, tools=None):
        self.tools = tools if tools is not None else [ARGS_TOOL]
        self.calls: list[tuple[str, dict, float]] = []

    def request(self, method, params, *, timeout):
        assert method == "tools/list"
        return {"tools": self.tools}

    def call_tool(self, name, arguments, *, timeout):
        self.calls.append((name, arguments, timeout))
        return {"result": json.dumps({"status": "ok", "tool": name, "args": arguments})}

    def close(self):
        pass


class FakeHost:
    def __init__(self, clients):
        self.clients = clients

    def get_client(self, module_id):
        return self.clients.get(module_id)


@pytest.fixture(autouse=True)
def _clear_cache():
    clear_tool_cache()
    yield
    clear_tool_cache()


def _runtime(tmp_path: Path):
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # Routing tests, not Default-set tests: make every department reachable.
    for module_id in registry.status()["modules"]:
        registry.update(module_id, "enabled")
    host = ModuleHost(registry, client_factory=lambda command, **kw: FakeClient())
    provider = ProviderStore(
        config_path=tmp_path / "provider" / "provider.json",
        credentials_path=tmp_path / "provider" / "provider.credentials.json",
        env={},
    )
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=provider,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    return runtime, registry, host


def _connect(host, registry, module_id, client):
    registry.record_runtime_state(module_id, "connected")
    host._connections[module_id] = client


def _modules(runtime):
    return runtime.modules()


# ── B3: hybrid intent ─────────────────────────────────────────────────


def test_classifier_resolves_ambiguous_brief() -> None:
    calls = []

    def classifier(brief, departments):
        calls.append((brief, departments))
        return "cfo"

    assert detect_department("ช่วยเรื่องรายงานประจำเดือน", classifier) == "cfo"
    assert calls and calls[0][1] == ("cfo", "cto", "cmo", "sales", "legal", "web3")


def test_keyword_fast_path_skips_the_classifier() -> None:
    calls = []

    def classifier(brief, departments):
        calls.append(brief)
        return "legal"

    # A decisive keyword match never spends a model call.
    assert detect_department("ตรวจงบการเงิน", classifier) == "cfo"
    assert calls == []


def test_classifier_invalid_answer_is_ignored() -> None:
    assert detect_department("ช่วยเรื่องรายงานประจำเดือน", lambda b, d: "unknown") is None
    assert detect_department("ช่วยเรื่องรายงานประจำเดือน", lambda b, d: None) is None
    assert detect_department("ช่วยเรื่องรายงานประจำเดือน", lambda b, d: "legal") == "legal"


def test_classifier_exception_returns_none() -> None:
    def broken(brief, departments):
        raise RuntimeError("model down")

    assert detect_department("ช่วยเรื่องรายงานประจำเดือน", broken) is None


# ── B4: schema validation and collection ─────────────────────────────


def test_validate_arguments_coerces_form_strings_and_drops_unknown() -> None:
    clean, missing, errors = validate_arguments(
        ARGS_TOOL["inputSchema"],
        {"year": "2026", "quarter": "2", "mode": "actual", "sneaky": "x"},
    )
    assert clean == {"year": 2026, "quarter": 2, "mode": "actual"}
    assert missing == []
    assert errors == {}


def test_validate_arguments_rejects_bad_values() -> None:
    clean, missing, errors = validate_arguments(
        ARGS_TOOL["inputSchema"],
        {"year": "twenty", "quarter": "9", "mode": "guess"},
    )
    assert clean == {}
    assert missing == ["year"]
    assert set(errors) == {"year", "quarter", "mode"}


def test_collect_arguments_submitted_wins_over_extractor() -> None:
    seen = []

    def extractor(brief, tool, schema):
        seen.append((brief, tool))
        return {"year": 1999, "quarter": 1}

    values, missing, errors = collect_arguments(
        "งบปี 2026",
        "cfo_budget_status",
        ARGS_TOOL["inputSchema"],
        submitted={"quarter": "2"},
        extractor=extractor,
    )
    # The extractor fills required gaps only; submitted values always win.
    assert values == {"year": 1999, "quarter": 2}
    assert missing == []
    assert errors == {}
    assert seen == [("งบปี 2026", "cfo_budget_status")]


def test_collect_arguments_ignores_invalid_extractor_output() -> None:
    values, missing, errors = collect_arguments(
        "งบปีหน้า",
        "cfo_budget_status",
        ARGS_TOOL["inputSchema"],
        extractor=lambda brief, tool, schema: {"year": "not-a-year", "hack": 1},
    )
    assert values == {}
    assert missing == ["year"]
    assert errors == {}


def test_collect_arguments_extractor_exception_is_contained() -> None:
    def broken(brief, tool, schema):
        raise RuntimeError("model down")

    values, missing, _errors = collect_arguments(
        "งบ", "cfo_budget_status", ARGS_TOOL["inputSchema"], extractor=broken
    )
    assert values == {}
    assert missing == ["year"]


def test_form_fields_shape() -> None:
    fields = form_fields(ARGS_TOOL["inputSchema"])
    assert [field["name"] for field in fields] == ["year", "quarter", "mode"]
    assert fields[0]["required"] is True
    assert fields[0]["type"] == "integer"
    assert fields[2]["enum"] == ["plan", "actual"]


# ── B4: routing decisions ────────────────────────────────────────────


def test_route_returns_args_request_without_calling() -> None:
    host = FakeHost({"cfo": FakeClient()})
    modules = [{"id": "cfo", "enabled": True, "observation": "connected"}]
    decision = route_department("ตรวจงบการเงิน", modules, host)
    assert decision is not None
    assert decision.tool_name == "cfo_budget_status"
    assert decision.args_request is not None
    assert decision.args_request["missing"] == ["year"]
    assert host.clients["cfo"].calls == []


def test_route_with_submitted_args_is_ready_to_call() -> None:
    host = FakeHost({"cfo": FakeClient()})
    modules = [{"id": "cfo", "enabled": True, "observation": "connected"}]
    decision = route_department(
        "ตรวจงบการเงิน", modules, host, submitted_args={"year": "2026"}
    )
    assert decision is not None
    assert decision.args_request is None
    assert decision.tool_name == "cfo_budget_status"
    assert decision.args == {"year": 2026}


def test_route_with_extractor_fills_args() -> None:
    host = FakeHost({"cfo": FakeClient()})
    modules = [{"id": "cfo", "enabled": True, "observation": "connected"}]
    decision = route_department(
        "ตรวจงบปี 2026",
        modules,
        host,
        extractor=lambda brief, tool, schema: {"year": 2026},
    )
    assert decision is not None
    assert decision.args_request is None
    assert decision.args == {"year": 2026}


# ── Runtime + app integration ────────────────────────────────────────


def test_runtime_submitted_args_call_the_tool(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient()
    _connect(host, registry, "cfo", client)

    turn = runtime.run_ceo_turn(
        "ตรวจงบการเงิน",
        submitted_args={"year": "2026"},
        submitted_tool="cfo_budget_status",
    )

    assert turn["task"]["status"] == "completed"
    assert client.calls[0][0] == "cfo_budget_status"
    assert client.calls[0][1] == {"year": 2026}


def test_runtime_never_calls_with_missing_args(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient()
    _connect(host, registry, "cfo", client)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"] is None
    assert turn["args_request"]["missing"] == ["year"]
    assert client.calls == []


def test_app_renders_args_form_then_completes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient()
    _connect(host, registry, "cfo", client)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as http:
        http.get("/")
        token = http.cookies.get("solocorp_csrf")
        first = http.post(
            "/chat",
            data={"csrf_token": token, "brief": "ตรวจงบการเงิน"},
            follow_redirects=False,
        )
        assert first.status_code == 200
        assert 'class="args-form' in first.text
        assert 'name="arg_year"' in first.text
        assert 'name="args_tool" value="cfo_budget_status"' in first.text
        assert client.calls == []

        second = http.post(
            "/chat",
            data={
                "csrf_token": token,
                "brief": "ตรวจงบการเงิน",
                "args_tool": "cfo_budget_status",
                "arg_year": "2026",
            },
            follow_redirects=False,
        )
        assert second.status_code == 303
        assert client.calls[0][1] == {"year": 2026}


def test_app_json_args_required_payload(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    _connect(host, registry, "cfo", FakeClient())
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as http:
        http.get("/")
        token = http.cookies.get("solocorp_csrf")
        response = http.post(
            "/chat",
            json={"brief": "ตรวจงบการเงิน"},
            headers={"accept": "application/json", "x-csrf-token": token},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "args_required"
        assert payload["args_request"]["tool"] == "cfo_budget_status"
        assert payload["args_request"]["missing"] == ["year"]


# ── Model JSON parsing ───────────────────────────────────────────────


def test_parse_json_object_tolerates_fences_and_prose() -> None:
    assert parse_json_object('{"a": 1}') == {"a": 1}
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('คำตอบ: {"department": "cfo"} ขอบคุณ') == {
        "department": "cfo"
    }
    assert parse_json_object("no json here") is None
    assert parse_json_object("[1, 2]") is None
    assert parse_json_object(None) is None


def test_intent_helpers_respect_mode_and_provider(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, _registry, _host = _runtime(tmp_path)
    monkeypatch.delenv("SOLOCORP_INTENT_ROUTER", raising=False)

    # auto + no provider → keyword routing only
    assert runtime._intent_helpers() == (None, None)

    provider_dir = tmp_path / "provider"
    provider_dir.mkdir()
    (provider_dir / "provider.json").write_text(
        json.dumps(
            {
                "provider": "test",
                "model": "m",
                "base_url": "http://127.0.0.1:1",
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
            }
        ),
        encoding="utf-8",
    )
    runtime.provider = ProviderStore(
        config_path=provider_dir / "provider.json",
        credentials_path=provider_dir / "provider.credentials.json",
        env={"SOLOCORP_PROVIDER_API_KEY": "test-key"},
    )

    classifier, extractor = runtime._intent_helpers()
    assert callable(classifier) and callable(extractor)

    monkeypatch.setenv("SOLOCORP_INTENT_ROUTER", "keyword")
    assert runtime._intent_helpers() == (None, None)

    monkeypatch.setenv("SOLOCORP_INTENT_ROUTER", "llm")
    classifier, extractor = runtime._intent_helpers()
    assert callable(classifier) and callable(extractor)

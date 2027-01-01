"""P4 — deterministic department router (MVP) with fake MCP hosts."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.dept_router import (
    DEPT_ALLOWLIST,
    available_route_summary,
    clear_tool_cache,
    detect_department,
    discover_tools,
    discover_tools_detail,
    route_department,
    tool_output_text,
    write_department_artifact,
)
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

SAFE_CFO_TOOL = {
    "name": "cfo_budget_status",
    "description": "budget status",
    "inputSchema": {"type": "object", "properties": {}},
}
SAFE_CFO_RUNWAY = {
    "name": "cfo_runway",
    "description": "runway",
    "inputSchema": {"type": "object", "properties": {}},
}
ARGS_CFO_TOOL = {
    "name": "cfo_import_budget",
    "description": "needs a year",
    "inputSchema": {
        "type": "object",
        "required": ["year"],
        "properties": {"year": {"type": "integer"}},
    },
}


class FakeClient:
    def __init__(self, tools=None, output=None, fail_discovery=False):
        self.tools = tools if tools is not None else [SAFE_CFO_TOOL, SAFE_CFO_RUNWAY]
        self.output = output
        self.fail_discovery = fail_discovery
        self.discovery_calls = 0
        self.calls: list[tuple[str, dict, float]] = []

    def request(self, method, params, *, timeout):
        assert method == "tools/list"
        self.discovery_calls += 1
        if self.fail_discovery:
            raise RuntimeError("tools/list exploded")
        return {"tools": self.tools}

    def call_tool(self, name, arguments, *, timeout):
        self.calls.append((name, arguments, timeout))
        if self.output is not None:
            return self.output
        return {"result": json.dumps({"status": "ok", "tool": name})}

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


def _runtime(tmp_path: Path, factory=None):
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # These tests exercise routing, not the Default module set: enable every
    # declared module so a department route is reachable (tests that need a
    # disabled module disable it explicitly).
    for module_id in registry.status()["modules"]:
        registry.update(module_id, "enabled")
    host = ModuleHost(
        registry,
        client_factory=factory or (lambda command, **kw: FakeClient()),
    )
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


def test_discover_tools_filters_required_args_and_caches(tmp_path: Path) -> None:
    client = FakeClient(tools=[SAFE_CFO_TOOL, ARGS_CFO_TOOL])
    host = FakeHost({"cfo": client})

    detail = discover_tools_detail(host, "cfo")
    assert [tool.name for tool in detail.tools] == ["cfo_budget_status"]
    assert [tool.name for tool in detail.all_tools] == [
        "cfo_budget_status",
        "cfo_import_budget",
    ]
    assert detail.all_tools[1].requires_args is True
    assert discover_tools(host, "cfo")[0]["name"] == "cfo_budget_status"
    assert client.discovery_calls == 1


def test_discovery_failure_returns_empty_and_reason(tmp_path: Path) -> None:
    client = FakeClient(fail_discovery=True)
    host = FakeHost({"cfo": client})

    detail = discover_tools_detail(host, "cfo")
    assert detail.tools == []
    assert "tools/list exploded" in (detail.reason or "")
    assert discover_tools(host, "cfo") == []


def test_detect_department_keywords() -> None:
    assert detect_department("ตรวจงบการเงิน") == "cfo"
    assert detect_department("ช่วยดูการตลาดแบรนด์") == "cmo"
    assert detect_department("ดู pipeline ลูกค้า") == "sales"
    assert detect_department("ตรวจสัญญา compliance") == "legal"
    assert detect_department("ดูกระเป๋า on-chain") == "web3"
    assert detect_department("เขียนโพสต์เปิดตัวบริการ") is None


def test_router_never_selects_a_department_absent_from_registry() -> None:
    """Interlock (D3 case 24): "pipeline" matches sales, but the default
    registry has no sales module. The router must decline instead of routing
    to a module that cannot be opened (which crashed draft with
    DEPARTMENT_UNAVAILABLE). A registered-but-disabled department keeps its
    existing DEPARTMENT_DISABLED path (auto-enable depends on it).
    """

    brief = "Pipeline review\n\nsales pipeline and QA reviewer"
    assert detect_department(brief) == "sales"  # the deceptive keyword match
    host = FakeHost({})

    decision = route_department(
        brief, [{"id": "content-creator", "enabled": True}], host
    )
    assert decision is None

    disabled = route_department(brief, [{"id": "sales", "enabled": False}], host)
    assert disabled is not None
    assert disabled.error is not None
    assert disabled.error["code"] == "DEPARTMENT_DISABLED"


def test_route_cfo_connected_calls_zero_arg_tool_and_writes_artifact(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient()
    _connect(host, registry, "cfo", client)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    task = turn["task"]
    assert task["status"] == "completed"
    assert task["module"] == "cfo"
    assert task["dept"] == "cfo"
    assert task["task_type"] == "department"
    assert client.calls and client.calls[0][0] == "cfo_budget_status"
    assert client.calls[0][1] == {}
    artifact = turn["artifacts"][0]
    assert artifact["sha256"]
    text = Path(artifact["path"]).read_text(encoding="utf-8")
    assert "# ตรวจงบการเงิน" in text
    assert "> module: cfo · tool: cfo_budget_status · at:" in text
    assert "## ผลลัพธ์" in text


def test_route_cmo_connected(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient(
        tools=[
            {
                "name": "cmo_brand_guide",
                "description": "brand",
                "inputSchema": {"type": "object", "properties": {}},
            }
        ]
    )
    _connect(host, registry, "cmo", client)

    turn = runtime.run_ceo_turn("ช่วยดูการตลาดแบรนด์")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "cmo"
    assert client.calls[0][0] == "cmo_brand_guide"


def test_detect_department_cto_keywords() -> None:
    assert detect_department("cto พร้อมทำงานไหม") == "cto"
    assert detect_department("ช่วยออกแบบระบบ backend หน่อย") == "cto"
    assert detect_department("code review ให้ที") == "cto"


def test_department_tool_timeout_extends_only_builds() -> None:
    from solocorp_app.dept_router import (
        DEPT_TOOL_TIMEOUTS,
        DEPT_TOOL_TIMEOUT_S,
        department_tool_timeout,
    )

    assert department_tool_timeout("cfo_budget_status") == DEPT_TOOL_TIMEOUT_S
    assert (
        department_tool_timeout("engineering_build_backend")
        == DEPT_TOOL_TIMEOUTS["engineering_build_backend"]
    )
    # The turn budget always caps the ceiling.
    assert department_tool_timeout("engineering_build_backend", 30) == 30.0


def test_route_cto_connected_calls_zero_arg_health(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient(
        tools=[
            {
                "name": "unified_technical_health",
                "description": "health",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "unified_list_tools_tool",
                "description": "list",
                "inputSchema": {"type": "object", "properties": {}},
            },
        ]
    )
    _connect(host, registry, "cto", client)

    turn = runtime.run_ceo_turn("cto พร้อมทำงานไหม")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "cto"
    assert turn["task"]["dept"] == "cto"
    assert client.calls and client.calls[0][0] == "unified_technical_health"
    assert DEPT_ALLOWLIST["cto"][0] == "unified_technical_health"


def test_route_cfo_disabled_is_enabled_then_completes(
    tmp_path: Path, monkeypatch
) -> None:
    """A brief matching a disabled department enables exactly that one."""

    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, _host = _runtime(tmp_path)
    registry.update("cfo", "disabled")
    registry.update("cmo", "disabled")

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert registry.module_config("cfo")["status"] == "enabled"
    # Guard: only the department the brief matched is enabled.
    assert registry.module_config("cmo")["status"] == "disabled"
    assert turn["auto_enabled"] == ["cfo"]
    assert turn["notice"] == "เปิดแผนก cfo ให้แล้ว"
    assert "auto-enabled cfo" in turn["route_reason"]
    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "cfo"
    assert turn["artifacts"]


def test_department_enable_failure_is_reported_without_content_task(
    tmp_path: Path, monkeypatch
) -> None:
    """If enabling fails: report the real limit, never a Content task."""

    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    registry.update("cfo", "disabled")
    content_client = FakeClient(
        output={"result": json.dumps({"status": "ok", "tool": "draft"})}
    )
    _connect(host, registry, "content-creator", content_client)

    def refuse(module_id, enabled):
        raise RuntimeError("registry is read-only")

    monkeypatch.setattr(runtime, "set_enabled", refuse)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"]["status"] == "failed"
    assert turn["task"]["module"] == "cfo"
    assert turn["artifacts"] == []
    assert turn["provider"] is None
    assert "เปิดแผนก cfo ไม่สำเร็จ" in turn["error"]["message"]
    assert "read-only" in turn["error"]["message"]
    assert content_client.calls == []
    assert [task["module"] for task in runtime.tasks()] == ["cfo"]


def test_route_cfo_not_connected_auto_connects_and_completes(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, _registry, _host = _runtime(tmp_path)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "cfo"
    assert turn["artifacts"]
    assert Path(turn["artifacts"][0]["path"]).is_file()
    assert "cfo →" in runtime._system_prompt()


def test_route_cfo_connect_failure_maps_to_department_unavailable(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, _registry, _host = _runtime(
        tmp_path, factory=lambda command, **kw: FakeClient(fail_discovery=True)
    )

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"]["status"] == "failed"
    assert turn["error"]["code"] == "DEPARTMENT_UNAVAILABLE"
    assert "tools/list exploded" in turn["error"]["message"]
    assert turn["artifacts"] == []


def test_content_brief_routes_to_content(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    artifact_dir = tmp_path / "data" / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    artifact = artifact_dir / "content.md"
    artifact.write_text("# content\n", encoding="utf-8")
    content_client = FakeClient(
        output={
            "result": json.dumps({"status": "created", "path": "content/content.md"})
        }
    )
    _connect(host, registry, "content-creator", content_client)

    turn = runtime.run_ceo_turn("เขียนโพสต์เปิดตัวบริการ")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "content-creator"
    assert turn["task"]["task_type"] == "content"


def test_discovery_failure_reports_department_instead_of_content(
    tmp_path: Path, monkeypatch
) -> None:
    """A matched department with unusable tools is reported, not swapped."""

    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    artifact_dir = tmp_path / "data" / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    artifact = artifact_dir / "content.md"
    artifact.write_text("# content\n", encoding="utf-8")
    _connect(host, registry, "cfo", FakeClient(fail_discovery=True))
    content_client = FakeClient(
        output={
            "result": json.dumps({"status": "created", "path": "content/content.md"})
        }
    )
    _connect(host, registry, "content-creator", content_client)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"]["status"] == "failed"
    assert turn["task"]["module"] == "cfo"
    assert turn["error"]["code"] == "DEPARTMENT_UNAVAILABLE"
    assert "tools/list exploded" in turn["error"]["message"]
    assert turn["artifacts"] == []
    assert turn["provider"] is None
    assert content_client.calls == []


def test_tool_that_requires_arguments_asks_instead_of_calling(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient(tools=[ARGS_CFO_TOOL])
    _connect(host, registry, "cfo", client)

    turn = runtime.run_ceo_turn("ใช้ cfo_import_budget ตรวจงบ")

    # B4: no guessed call, no failed task - the UI gets a form request.
    assert turn["task"] is None
    assert turn["args_request"]["tool"] == "cfo_import_budget"
    assert turn["args_request"]["missing"] == ["year"]
    assert [field["name"] for field in turn["args_request"]["fields"]] == ["year"]
    assert client.calls == []


def test_allowlisted_tool_with_required_args_is_not_guessed(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    client = FakeClient(
        tools=[
            {
                "name": "cfo_budget_status",
                "description": "needs year",
                "inputSchema": {"type": "object", "required": ["year"]},
            }
        ]
    )
    _connect(host, registry, "cfo", client)

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"] is None
    assert turn["args_request"]["tool"] == "cfo_budget_status"
    assert client.calls == []


def test_prompt_routes_are_dynamic(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    cfo = FakeClient()
    _connect(host, registry, "cfo", cfo)
    _connect(host, registry, "content-creator", FakeClient())

    routes = available_route_summary(host, runtime.modules())
    assert "cfo → cfo_budget_status, cfo_runway" in routes
    assert "content-creator → create_content_draft" in routes
    prompt = runtime._system_prompt()
    assert "route ที่ระบบรองรับจริงตอนนี้: cfo → cfo_budget_status, cfo_runway" in prompt
    assert "จะเชื่อมต่อเมื่อถูกเรียก" in prompt

    # Enabled but not connected still appears (lazy connect on first call).
    registry.clear_runtime_state("cfo")
    routes = available_route_summary(host, runtime.modules())
    assert "cfo → cfo_budget_status, cfo_runway" in routes

    registry.update("cfo", "disabled")
    routes = available_route_summary(host, runtime.modules())
    assert "cfo →" not in routes
    assert "content-creator → create_content_draft" in routes


def test_artifact_writer_metadata_and_sha(tmp_path: Path) -> None:
    root = tmp_path / "artifacts"
    info = write_department_artifact(
        "ตรวจงบ",
        "cfo",
        "cfo_budget_status",
        "{}",
        task_id="task-aaaaaaaaaaaa",
        root=root,
        at="2026-12-05T00:00:00+00:00",
    )
    path = Path(info["path"])
    text = path.read_text(encoding="utf-8")
    assert text.startswith(
        "# ตรวจงบ\n\n> module: cfo · tool: cfo_budget_status · at: 2026-12-05T00:00:00+00:00"
    )
    assert "## ผลลัพธ์" in text
    assert info["sha256"]
    assert info["bytes"] == path.stat().st_size


def test_allowlist_is_stable_and_zero_arg_examples() -> None:
    assert DEPT_ALLOWLIST["cfo"][0] == "cfo_budget_status"
    assert DEPT_ALLOWLIST["legal"][0] == "legal_list_matters"
    assert "cfo_llm_cost" in DEPT_ALLOWLIST["cfo"]
    assert tool_output_text({"result": '{"a": 1}'}) == '{\n  "a": 1\n}'


def test_dept_task_renders_chat_card(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, host = _runtime(tmp_path)
    _connect(host, registry, "cfo", FakeClient())
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={"csrf_token": token, "brief": "ตรวจงบการเงิน"},
            follow_redirects=False,
        )
        thread = client.get(response.headers["location"]).text
        assert "chat-task-card" in thread
        assert "แผนก: CFO" in thread
        assert "tool: cfo_budget_status" in thread
        assert "status--completed" in thread
        assert "sha256" in thread


def test_failed_dept_task_card_has_no_artifact_row(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    runtime, registry, _host = _runtime(tmp_path)
    registry.update("cfo", "disabled")

    def refuse(module_id, enabled):
        raise RuntimeError("registry write failed")

    monkeypatch.setattr(runtime, "set_enabled", refuse)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={"csrf_token": token, "brief": "ตรวจงบการเงิน"},
            follow_redirects=False,
        )
        thread = client.get(response.headers["location"]).text
        card = thread.split('class="chat-task-card"', 1)[1].split("</div>", 1)[0]
        assert "แผนก: CFO" in card
        assert "status--failed" in card
        assert "sha256" not in card


def test_home_template_chips_route_to_the_named_department() -> None:
    """The quick-start chips must actually reach the department they name."""

    templates = {
        "ตรวจงบการเงิน: budget, runway และ subscriptions ล่าสุด": "cfo",
        "ดู pipeline ลูกค้าและ forecast เดือนนี้": "sales",
        "ตรวจสัญญาและ compliance ของเอกสารชุดนี้": "legal",
        "ดูกระเป๋า on-chain และ approval ที่เสี่ยง": "web3",
        "ช่วยดูการตลาด แบรนด์ และ SEO ของแคมเปญนี้": "cmo",
    }
    for brief, department in templates.items():
        assert detect_department(brief) == department, brief
    # These two intentionally stay on the content/planning route.
    assert detect_department("เขียนโพสต์ LinkedIn เรื่อง ") is None
    assert detect_department("วางแผนงานด้วย GROW: เป้าหมาย, สภาพจริง") is None

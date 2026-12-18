"""Provider turn against a local stub — no network, real HTTP semantics.

Rung 1 blocker F2: the app must use the operator's own key against an
OpenAI-compatible endpoint, report ``unconfigured`` when there is no key, and
turn a provider error into a readable message instead of a crash. The stub
keeps the suite offline and lets us assert exactly which key was sent.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.ceo_loop import SUPPORTED_ROUTES, route_brief
from solocorp_app.llm import ProviderClient, build_system_prompt, resolve_endpoint
from solocorp_app.provider import ProviderError, ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


class StubHandler(BaseHTTPRequestHandler):
    server: "StubServer"

    def do_POST(self):  # noqa: N802 - http.server API
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        self.server.requests.append(
            {
                "path": self.path,
                "authorization": self.headers.get("Authorization"),
                "body": body,
            }
        )
        status, payload = self.server.response
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, *args):  # silence the test output
        return


class StubServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), StubHandler)
        self.requests: list[dict] = []
        self.response: tuple[int, dict] = (200, {})


@pytest.fixture
def stub():
    server = StubServer()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def _configured_store(
    tmp_path: Path, base_url: str, key: str = "sk-user-key-123456"
) -> ProviderStore:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    store.save(provider="openai", model="stub-model-1", base_url=base_url, api_key=key)
    return store


def _ok_response(text: str = "นี่คือร่างที่เขียนจากโมเดล") -> tuple[int, dict]:
    return (
        200,
        {
            "choices": [{"message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 34, "total_tokens": 46},
        },
    )


# ── the client ─────────────────────────────────────────────────────────────


def test_complete_sends_user_key_and_parses_reply(
    stub, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = _ok_response()
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    client = ProviderClient(_configured_store(tmp_path, base_url))

    result = client.complete("เขียนโพสต์สั้น ๆ")

    assert result["state"] == "configured"
    assert result["text"] == "นี่คือร่างที่เขียนจากโมเดล"
    assert result["usage"]["total_tokens"] == 46
    assert result["error"] is None

    assert len(stub.requests) == 1
    sent = stub.requests[0]
    assert sent["path"] == "/v1/chat/completions"
    assert sent["authorization"] == "Bearer sk-user-key-123456"
    assert sent["body"]["model"] == "stub-model-1"
    assert sent["body"]["messages"][-1]["content"] == "เขียนโพสต์สั้น ๆ"

    usage_log = tmp_path / "data" / "central_bus" / "content" / "llm-usage.jsonl"
    assert usage_log.is_file()
    entry = json.loads(usage_log.read_text(encoding="utf-8").strip())
    assert entry["ok"] is True
    assert entry["usage"]["total_tokens"] == 46


def test_env_credential_wins_over_file(stub, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = _ok_response()
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={"SOLOCORP_PROVIDER_API_KEY": "sk-env-key-999999"},
    )
    store.save(
        provider="openai",
        model="stub-model-1",
        base_url=base_url,
        api_key="sk-file-key-000000",
    )

    result = ProviderClient(store).complete("brief")

    assert result["state"] == "configured"
    assert stub.requests[0]["authorization"] == "Bearer sk-env-key-999999"


def test_no_credential_is_unconfigured_without_calling_out(
    stub, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    store = _configured_store(tmp_path, base_url)
    store.clear_credential()

    result = ProviderClient(store).complete("brief")

    assert result["state"] == "unconfigured"
    assert result["error"]["code"] == "PROVIDER_UNCONFIGURED"
    assert "API key" in result["error"]["hint"]
    assert stub.requests == []


def test_401_is_readable_and_not_an_exception(
    stub, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = (401, {"error": {"message": "invalid api key"}})
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"

    key = "sk-user-key-123456"
    result = ProviderClient(_configured_store(tmp_path, base_url, key=key)).complete(
        "brief"
    )

    assert result["state"] == "failed"
    assert result["error"]["code"] == "PROVIDER_UNAUTHORIZED"
    assert "401" in result["error"]["message"]
    assert result["error"]["hint"]
    # P1-C: the message names the URL that was actually called …
    assert f"{base_url}/chat/completions" in result["error"]["message"]
    # … and never leaks the credential.
    dumped = json.dumps(result, ensure_ascii=False)
    assert key not in dumped


def test_plain_http_is_refused_for_a_remote_host() -> None:
    """A stored key must never travel in clear text off the machine.

    Save refuses ``http://`` for remote hosts now; this keeps the call-time
    guard too, for a config file copied from another machine.
    """

    from solocorp_app.llm import ProviderTransportError
    from solocorp_app.provider import ProviderSettings

    settings = ProviderSettings(
        provider="openai",
        model="stub-model-1",
        base_url="http://api.example.com/v1",
    )
    with pytest.raises(ProviderTransportError):
        resolve_endpoint(settings)


def test_provider_without_known_base_url_requires_explicit_base(tmp_path: Path) -> None:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    store.save(provider="custom-vendor", model="m1", api_key="sk-user-key-123456")

    from solocorp_app.llm import ProviderTransportError

    with pytest.raises(ProviderTransportError):
        resolve_endpoint(store.load())


def test_save_rejects_non_http_base_url(tmp_path: Path) -> None:
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    with pytest.raises(ProviderError):
        store.save(
            provider="openai",
            model="m",
            base_url="ftp://x",
            api_key="sk-user-key-123456",
        )


# ── the turn + UI ──────────────────────────────────────────────────────────


class _FakeClient:
    def __init__(self, artifact_dir: Path) -> None:
        self.artifact_dir = artifact_dir

    def request(self, method, params, *, timeout):
        return {
            "tools": [
                {"name": "create_content_draft"},
                {
                    "name": "cfo_budget_status",
                    "inputSchema": {"type": "object", "properties": {}},
                },
            ]
        }

    def call_tool(self, name, arguments, *, timeout):
        artifact = self.artifact_dir / "provider-turn.md"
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


@pytest.fixture
def app_shell(tmp_path: Path, monkeypatch, stub):
    data_root = tmp_path / "data"
    artifact_dir = data_root / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    stub.response = _ok_response("ข้อความจาก provider")

    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # content-creator starts disabled in the Default set; these tests exercise
    # the CEO/provider turn on the content route, so opt in explicitly.
    registry.update("content-creator", "enabled")
    host = ModuleHost(
        registry, client_factory=lambda command, **kwargs: _FakeClient(artifact_dir)
    )
    provider = _configured_store(
        tmp_path, f"http://127.0.0.1:{stub.server_address[1]}/v1"
    )
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=provider,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    app = create_app(runtime)
    with TestClient(app, base_url=BASE_URL) as client:
        yield SimpleNamespace(
            client=client, runtime=runtime, data_root=data_root, stub=stub
        )
    runtime.close()


def _csrf(client: TestClient) -> str:
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/chat")
        token = client.cookies.get("solocorp_csrf")
    return token


def test_chat_turn_calls_provider_and_returns_artifact(app_shell) -> None:
    response = app_shell.client.post(
        "/chat",
        json={"brief": "เขียนโพสต์ LinkedIn เรื่อง Rung 1 packaging"},
        headers={"X-CSRF-Token": _csrf(app_shell.client)},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["provider"]["state"] == "configured"
    assert payload["provider"]["text"] == "ข้อความจาก provider"
    assert payload["provider"]["usage"]["total_tokens"] == 46
    assert payload["artifacts"] and Path(payload["artifacts"][0]["path"]).is_file()
    assert (
        app_shell.stub.requests
        and app_shell.stub.requests[0]["body"]["model"] == "stub-model-1"
    )


def test_chat_html_shows_model_reply_and_artifact(app_shell) -> None:
    response = app_shell.client.post(
        "/chat",
        data={"csrf_token": _csrf(app_shell.client), "brief": "เขียนโพสต์ LinkedIn"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    html = app_shell.client.get(response.headers["location"]).text
    assert "ข้อความจาก provider" in html
    assert "/tasks#task-" in html


def test_provider_payload_uses_axis_ceo_prompt_and_turn_context(app_shell) -> None:
    # Keep this persona/context test focused on the content route; dept routes
    # are covered by test_dept_router.py.
    for dept in ("cfo", "cmo", "product", "legal", "web3"):
        app_shell.runtime.registry.update(dept, "disabled")
    response = app_shell.client.post(
        "/chat",
        json={"brief": "เขียนโพสต์ LinkedIn เรื่อง Rung 1 packaging"},
        headers={"X-CSRF-Token": _csrf(app_shell.client)},
    )

    assert response.status_code == 200
    # B3 hybrid: an ambiguous brief may first spend one small intent call.
    # The CEO persona turn is the last request.
    sent = app_shell.stub.requests[-1]["body"]
    system = sent["messages"][0]["content"]
    user = sent["messages"][1]["content"]

    assert "AXIS Core" in system
    assert "content writer" not in system.lower()
    assert (
        "route ที่ระบบรองรับจริงตอนนี้: "
        "cto → unified_technical_health, unified_list_tools_tool · "
        "content-creator → create_content_draft"
    ) in system
    assert "แผนกที่เปิดใช้งานตอนนี้:" in system
    assert "Content Creator" in system
    assert "provider: openai / stub-model-1" in system
    assert "จะ route ให้" not in system
    assert "จะส่งงานให้ CFO" not in system
    assert "ตอนนี้ระบบยังไม่รองรับการส่งงานไปแผนกนี้" in system
    assert "[ระบบ]" in user
    assert "route: content-creator → create_content_draft" in user
    assert "task: task-" in user
    assert "artifact:" in user
    assert "สถานะ: completed" in user


def test_persona_source_has_no_content_writer_prompt() -> None:
    source = (
        Path(__file__).resolve().parents[1] / "solocorp_app" / "llm.py"
    ).read_text(encoding="utf-8")
    assert "content writer" not in source.lower()
    assert "AXIS Core" in source


def test_prompt_falls_back_to_dashes_without_runtime_values() -> None:
    prompt = build_system_prompt()

    assert "route ที่ระบบรองรับจริงตอนนี้: —" in prompt
    assert "แผนกที่เปิดใช้งานตอนนี้: —" in prompt
    assert "แผนกที่เชื่อมต่ออยู่: —" in prompt
    assert "provider: — / —" in prompt


def test_disabled_department_is_enabled_and_routed(app_shell) -> None:
    """A brief matching a disabled department enables it, then routes there."""

    app_shell.runtime.registry.update("cfo", "disabled")

    response = app_shell.client.post(
        "/chat",
        data={
            "csrf_token": _csrf(app_shell.client),
            "brief": "เรียก CFO ขึ้นมาหน่อย",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    thread = app_shell.client.get(response.headers["location"]).text
    assert "เปิดแผนก cfo ให้แล้ว" in thread
    assert app_shell.runtime.registry.module_config("cfo")["status"] == "enabled"
    tasks = app_shell.runtime.tasks()
    assert tasks and tasks[0]["module"] == "cfo"
    assert all(task["module"] != "content-creator" for task in tasks)
    assert "content writer" not in thread.lower()


def test_disabled_department_reply_does_not_promise_routing(app_shell) -> None:
    for dept in ("cfo", "cmo", "product", "legal", "web3"):
        app_shell.runtime.registry.update(dept, "disabled")

    response = app_shell.client.post(
        "/chat",
        data={
            "csrf_token": _csrf(app_shell.client),
            "brief": "เปิด CFO แล้วช่วยตรวจงบ",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    thread = app_shell.client.get(response.headers["location"]).text
    assert "เปิดแผนก cfo ให้แล้ว" in thread
    assert "จะ route ให้" not in thread
    assert "จะส่งงานให้ CFO" not in thread
    system = app_shell.runtime._system_prompt()
    assert "content-creator → create_content_draft" in system
    assert "ห้ามสัญญาว่าจะส่งงานไปแผนกที่ไม่อยู่ใน route ที่รองรับ" in system


def test_router_route_is_exported_for_the_prompt() -> None:
    modules = [
        {
            "id": "content-creator",
            "enabled": True,
            "observation": "connected",
            "capabilities": ["tools"],
        }
    ]
    module_id, tool_name, _args, _reason = route_brief("เขียนโพสต์", modules)

    assert (module_id, tool_name) in SUPPORTED_ROUTES


def test_unconfigured_provider_still_produces_artifact(app_shell) -> None:
    app_shell.runtime.provider.clear_credential()

    response = app_shell.client.post(
        "/chat",
        json={"brief": "เขียนโพสต์ LinkedIn"},
        headers={"X-CSRF-Token": _csrf(app_shell.client)},
    )

    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["provider"]["state"] == "unconfigured"
    assert payload["provider"]["error"]["code"] == "PROVIDER_UNCONFIGURED"
    assert payload["artifacts"]
    assert app_shell.stub.requests == [] or all(
        request["path"] != "/v1/chat/completions" for request in app_shell.stub.requests
    )


class _NoArtifactClient(_FakeClient):
    def call_tool(self, name, arguments, *, timeout):
        return {"result": json.dumps({"status": "created", "ok": True})}


def test_no_provider_call_when_task_has_no_artifact(
    tmp_path: Path, monkeypatch, stub
) -> None:
    """A failed/empty turn must not spend the operator's provider budget."""

    data_root = tmp_path / "data"
    (data_root / "central_bus" / "content").mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    stub.response = _ok_response()

    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # content-creator starts disabled in the Default set; opt in so this test
    # reaches the artifact check instead of stopping at MODULE_DISABLED.
    registry.update("content-creator", "enabled")
    host = ModuleHost(
        registry, client_factory=lambda command, **kwargs: _NoArtifactClient(tmp_path)
    )
    provider = _configured_store(
        tmp_path, f"http://127.0.0.1:{stub.server_address[1]}/v1"
    )
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=provider,
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    try:
        turn = runtime.run_ceo_turn("เขียนโพสต์ LinkedIn")
    finally:
        runtime.close()

    assert turn["task"]["status"] == "failed"
    assert turn["error"]["code"] == "NO_ARTIFACT"
    ceo_calls = [
        request
        for request in stub.requests
        if "AXIS Core" in request["body"]["messages"][0]["content"]
    ]
    assert ceo_calls == [], "the CEO provider turn must not run for a doomed task"
    # B3 hybrid: at most one small intent call may precede the doomed route.
    assert all(
        request["body"]["max_tokens"] <= 120
        for request in stub.requests
        if request not in ceo_calls
    )


def test_gateway_error_names_the_url_and_status_without_the_key(
    stub, tmp_path: Path, monkeypatch
) -> None:
    """P1-C: an opaque 502 must say where it was called and what came back."""

    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = (502, {"error": {"message": "bad gateway"}})
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    key = "sk-user-key-123456"

    result = ProviderClient(_configured_store(tmp_path, base_url, key=key)).complete(
        "brief"
    )

    assert result["state"] == "failed"
    message = result["error"]["message"]
    assert result["error"]["code"] == "PROVIDER_ERROR"
    assert f"{base_url}/chat/completions" in message
    assert "502" in message
    assert "base_url" in result["error"]["hint"]
    dumped = json.dumps(result, ensure_ascii=False)
    assert key not in dumped


def test_settings_test_connection_pings_the_provider(app_shell) -> None:
    response = app_shell.client.post(
        "/settings/provider/test",
        data={"csrf_token": _csrf(app_shell.client)},
    )

    assert response.status_code == 200
    assert "เชื่อมต่อสำเร็จ" in response.text
    sent = app_shell.stub.requests[-1]["body"]
    assert sent["max_tokens"] == 128  # leave room for mandatory reasoning
    assert sent["messages"][1]["content"] == "ping"
    assert "ข้อความจาก provider" in response.text


def test_settings_test_connection_reports_the_error(app_shell) -> None:
    app_shell.stub.response = (500, {"error": {"message": "upstream exploded"}})
    response = app_shell.client.post(
        "/settings/provider/test",
        data={"csrf_token": _csrf(app_shell.client)},
    )

    assert response.status_code == 200
    assert "เชื่อมต่อไม่สำเร็จ" in response.text
    assert " ms" in response.text


def test_settings_test_connection_without_provider(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    runtime = AppRuntime(
        registry=registry,
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    app = create_app(runtime)
    try:
        with TestClient(app, base_url=BASE_URL) as client:
            token = _csrf(client)
            response = client.post(
                "/settings/provider/test", data={"csrf_token": token}
            )
        assert response.status_code == 200
        assert "เชื่อมต่อไม่สำเร็จ" in response.text
        assert "PROVIDER_UNCONFIGURED" in response.text
    finally:
        runtime.close()


def test_openrouter_muse_ember_requests_minimal_reasoning_effort(
    stub, tmp_path: Path, monkeypatch
) -> None:
    """Muse Ember needs output headroom inside its mandatory reasoning budget.

    Verified against OpenRouter's advertised `reasoning_effort=minimal`
    support for `meta/muse-ember-1.1:free`; other models must not receive
    a new provider-specific field.
    """
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = _ok_response()
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    store.save(
        provider="openrouter",
        model="meta/muse-ember-1.1:free",
        base_url=base_url,
        api_key="sk-openrouter-fake-offline",
    )
    client = ProviderClient(store)

    result = client.complete("ตอบกลับแค่คำว่า พร้อม", max_tokens=120)

    assert result["state"] == "configured"
    sent = stub.requests[-1]
    assert sent["body"]["model"] == "meta/muse-ember-1.1:free"
    assert sent["body"]["max_tokens"] == 120
    assert sent["body"]["reasoning_effort"] == "minimal"


def test_non_muse_openrouter_model_does_not_receive_reasoning_effort(
    stub, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    stub.response = _ok_response()
    base_url = f"http://127.0.0.1:{stub.server_address[1]}/v1"
    store = ProviderStore(
        config_path=tmp_path / "config" / "provider.json",
        credentials_path=tmp_path / "config" / "provider.credentials.json",
        env={},
    )
    store.save(
        provider="openrouter",
        model="meta-llama/llama-3.1-8b-instruct",
        base_url=base_url,
        api_key="sk-openrouter-fake-offline",
    )
    client = ProviderClient(store)

    client.complete("hi")

    assert "reasoning_effort" not in stub.requests[-1]["body"]

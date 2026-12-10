"""P5b — greetings must not create a task or artifact."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import _turn_has_visible_artifact, create_app
from solocorp_app.ceo_loop import (
    SMALL_TALK_REPLY,
    ceo_quick_intent,
    ceo_quick_reply,
    is_ceo_quick_intent,
    is_small_talk,
)
from solocorp_app.conversations import ConversationStore
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime


class ContentClient:
    def __init__(self, artifact_dir: Path):
        self.artifact_dir = artifact_dir

    def request(self, method, params, *, timeout):
        return {"tools": [{"name": "create_content_draft"}]}

    def call_tool(self, name, arguments, *, timeout):
        artifact = self.artifact_dir / "content.md"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text("# content\n", encoding="utf-8")
        return {
            "result": json.dumps({"status": "created", "path": "content/content.md"})
        }

    def close(self):
        pass


class RecordingClient(ContentClient):
    """Fake MCP client that records every department-tool interaction."""

    def __init__(self, artifact_dir: Path):
        super().__init__(artifact_dir)
        self.requests: list[str] = []
        self.calls: list[tuple] = []

    def request(self, method, params, *, timeout):
        self.requests.append(method)
        return super().request(method, params, timeout=timeout)

    def call_tool(self, name, arguments, *, timeout):
        self.calls.append((name, arguments))
        return super().call_tool(name, arguments, timeout=timeout)


def _runtime(tmp_path: Path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    artifact_dir = data / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    # The Default module set disables content-creator; these tests exercise
    # the content route, so opt in explicitly (the default is asserted in
    # tests/test_module_registry.py).
    registry.update("content-creator", "enabled")
    host = ModuleHost(
        registry, client_factory=lambda command, **kw: ContentClient(artifact_dir)
    )
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    return runtime, registry, host, artifact_dir


@pytest.mark.parametrize(
    "brief",
    [
        "สวัสดี",
        "สวัสดีครับ",
        "สวัสดีค่ะ",
        "hello",
        "hi",
        "hey",
        "ดีครับ",
        "ดีค่ะ",
        "test",
        "สวัสดี Axis CEO",
        "hello Axis CEO",
    ],
)
def test_greeting_classifier(brief: str) -> None:
    assert is_small_talk(brief) is True


@pytest.mark.parametrize(
    "brief",
    [
        "สวัสดี ช่วยเขียนโพสต์เปิดตัว 3 บรรทัด",
        "เขียนโพสต์เปิดตัวบริการ",
        "ตรวจงบการเงิน",
        "hello, can you check the budget",
        "test content draft",
    ],
)
def test_work_brief_is_not_small_talk(brief: str) -> None:
    assert is_small_talk(brief) is False


def test_greeting_creates_no_task_or_artifact(tmp_path: Path, monkeypatch) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    before = len(runtime.tasks())

    turn = runtime.run_ceo_turn("สวัสดี Axis CEO")

    assert turn["task"] is None
    assert turn["artifacts"] == []
    assert turn["route_reason"] == "small_talk"
    assert turn["provider"]["state"] == "small_talk"
    assert turn["provider"]["text"] == SMALL_TALK_REPLY
    assert len(runtime.tasks()) == before


def test_mixed_greeting_and_work_still_routes(tmp_path: Path, monkeypatch) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    host._connections["content-creator"] = ContentClient(artifact_dir)

    turn = runtime.run_ceo_turn("สวัสดี ช่วยเขียนโพสต์เปิดตัว 3 บรรทัด")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "content-creator"
    assert turn["artifacts"]
    assert Path(turn["artifacts"][0]["path"]).is_file()
    assert len(runtime.tasks()) == 1


def test_chat_post_task_renders_task_card_with_artifact(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    host._connections["content-creator"] = ContentClient(artifact_dir)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={
                "csrf_token": token,
                "brief": "เขียนโพสต์เปิดตัวบริการ",
            },
            follow_redirects=False,
        )
        thread = client.get(response.headers["location"]).text
        task = runtime.tasks()[0]
        assert "chat-task-card" in thread
        assert "งานที่มอบหมายให้แผนก: CONTENT-CREATOR" in thread
        assert "แผนก: CONTENT-CREATOR" in thread
        assert "tool: create_content_draft" in thread
        assert "status--completed" in thread
        assert "sha256" in thread
        assert f"/tasks#task-{task['task_id']}" in thread


def test_chat_post_greeting_creates_no_task(tmp_path: Path, monkeypatch) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={"csrf_token": token, "brief": "สวัสดี Axis CEO"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        thread = client.get(response.headers["location"]).text
        assert SMALL_TALK_REPLY in thread
        assert runtime.tasks() == []
        assert "chat-task-card" not in thread


# -- CEO quick intents: home shortcuts answered by AXIS Core in-app ----------


@pytest.mark.parametrize(
    "brief,intent",
    [
        ("สรุปสถานะวันนี้", "today_status"),
        ("ช่วยสรุปสถานะวันนี้หน่อย", "today_status"),
        ("สรุปสถานะวันนี้ให้หน่อยครับ", "today_status"),
        ("กรุณาสรุปสถานะวันนี้", "today_status"),
        ("ดูงานค้าง", "pending_tasks"),
        ("ช่วยดูงานค้างให้หน่อย", "pending_tasks"),
        ("เปิดแคตตาล็อก MCP", "mcp_catalog"),
        ("ช่วยเปิดแคตตาล็อก MCP หน่อยครับ", "mcp_catalog"),
    ],
)
def test_ceo_quick_intent_classifier(brief: str, intent: str) -> None:
    assert ceo_quick_intent(brief) == intent
    assert is_ceo_quick_intent(brief) is True


@pytest.mark.parametrize(
    "brief",
    [
        "สรุปสถานะวันนี้เป็นโพสต์ LinkedIn",
        "สรุปสถานะวันนี้เป็นโพสต์ LinkedIn สำหรับลูกค้า",
        "เปิดแคตตาล็อก MCP แล้วเขียนโพสต์เปิดตัว",
        "สรุปสถานะวันนี้ให้ content-creator เขียนบทความ",
        "ดูงานค้างแล้วส่งสรุปให้ทีมงาน",
    ],
)
def test_ceo_quick_intent_rejects_work_with_trailing_content(brief: str) -> None:
    assert ceo_quick_intent(brief) is None
    assert is_ceo_quick_intent(brief) is False


def test_ceo_quick_reply_fails_soft_without_stats() -> None:
    reply = ceo_quick_reply("today_status", {})
    assert "AXIS Core" in reply
    assert "—" in reply


@pytest.mark.parametrize(
    "brief,intent",
    [
        ("สรุปสถานะวันนี้", "today_status"),
        ("ดูงานค้าง", "pending_tasks"),
        ("เปิดแคตตาล็อก MCP", "mcp_catalog"),
    ],
)
def test_ceo_quick_turns_create_no_task_and_call_no_department_tool(
    tmp_path: Path, monkeypatch, brief: str, intent: str
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording
    runtime.tracker.create(
        dept="content", module="content-creator", brief="งานตัวอย่าง 1"
    )
    runtime.tracker.create(
        dept="content", module="content-creator", brief="งานตัวอย่าง 2"
    )
    counts = runtime.counts()
    before = len(runtime.tasks())

    turn = runtime.run_ceo_turn(brief)

    assert turn["task"] is None
    assert turn["artifacts"] == []
    assert turn["error"] is None
    assert turn["route_reason"] == f"ceo_quick_status:{intent}"
    assert "content" not in turn["route_reason"]
    assert turn["provider"]["state"] == "ceo_quick"
    assert turn["provider"]["provider"] is None
    text = turn["provider"]["text"]
    assert "AXIS Core" in text
    assert f"โมดูลเปิดใช้งาน {counts['enabled']}" in text
    assert f"เชื่อมต่อ {counts['connected']}/{counts['total']}" in text
    assert "งานทั้งหมด 2" in text
    assert "รอดำเนินการ 2" in text
    assert recording.calls == []
    assert recording.requests == []
    assert len(runtime.tasks()) == before


def test_status_summary_with_work_content_still_routes_to_content(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording

    turn = runtime.run_ceo_turn("สรุปสถานะวันนี้เป็นโพสต์ LinkedIn")

    assert ceo_quick_intent("สรุปสถานะวันนี้เป็นโพสต์ LinkedIn") is None
    assert turn["task"] is not None
    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "content-creator"
    assert recording.calls, "work brief must still reach the department tool"


def test_chat_post_status_summary_answers_as_axis_ceo_without_task(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={"csrf_token": token, "brief": "สรุปสถานะวันนี้"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        assert response.headers["location"].startswith("/?c=c-")
        thread = client.get(response.headers["location"]).text
        assert "สนทนากับ <strong>AXIS Core</strong>" in thread
        assert "(Chief Orchestrator)" in thread
        assert "ผม AXIS Core" in thread
        assert '<div class="turn-sender">AXIS Core</div>' in thread
        # Grok-inspired plain-text answer: no avatar box, and the thread
        # carries the (initially hidden) scroll-to-latest button.
        assert "turn-avatar" not in thread
        assert 'id="scrollLatestBtn"' in thread
        assert 'class="scroll-latest"' in thread
        assert runtime.tasks() == []
        assert "chat-task-card" not in thread
        assert recording.calls == []
        assert recording.requests == []


def test_chat_post_status_summary_json_returns_ceo_quick_reply(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, _registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            json={"brief": "สรุปสถานะวันนี้"},
            headers={"X-CSRF-Token": token},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ceo_quick_status:today_status"
        assert payload["participant"] == "axis-ceo"
        assert "AXIS Core" in payload["reply"]
        assert payload["conversation_id"].startswith("c-")
        assert payload["conversation_url"].startswith("/?c=c-")
        assert "task_id" not in payload
        assert "task" not in payload
        assert runtime.tasks() == []
        assert recording.calls == []


# -- CEO no-route: nothing matched → answer, never an unrequested content task --

GENERIC_BRIEF = "ช่วยวางแผนงานสัปดาห์หน้าให้ทีม"


def test_no_route_answers_as_ceo_without_task_or_tool(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    # Content is enabled and connected: the no-route rule must still hold.
    registry.record_runtime_state("content-creator", "connected")
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording
    before = len(runtime.tasks())

    turn = runtime.run_ceo_turn(GENERIC_BRIEF)

    assert turn["task"] is None
    assert turn["artifacts"] == []
    assert turn["error"] is None
    assert turn["route_reason"] == "ceo_no_route"
    assert turn["provider"]["state"] == "ceo_no_route"
    assert turn["provider"]["provider"] is None
    assert "ไม่มีแผนกที่รับงานนี้" in turn["provider"]["text"]
    assert recording.calls == []
    assert recording.requests == []
    assert len(runtime.tasks()) == before


def test_chat_post_no_route_json_returns_ceo_reply(tmp_path: Path, monkeypatch) -> None:
    runtime, _registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            json={"brief": GENERIC_BRIEF},
            headers={"X-CSRF-Token": token},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ceo_no_route"
        assert payload["participant"] == "axis-ceo"
        assert "ไม่มีแผนกที่รับงานนี้" in payload["reply"]
        assert "task_id" not in payload
        assert "task" not in payload
        assert runtime.tasks() == []
        assert recording.calls == []


def _fake_completion(text: str | None) -> dict:
    return {
        "state": "completed" if text else "failed",
        "provider": "fake",
        "model": "fake-1",
        "text": text,
        "error": None if text else {"code": "PROVIDER_ERROR", "message": "down"},
        "usage": None,
        "estimate": None,
        "duration_ms": 1.0,
    }


def test_no_route_with_provider_answers_conversationally(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    monkeypatch.setattr(runtime, "_intent_helpers", lambda: (None, None))
    monkeypatch.setattr(runtime.provider, "status", lambda: {"state": "configured"})
    monkeypatch.setattr(
        runtime,
        "_provider_turn",
        lambda brief, *, remaining, system_context=None: _fake_completion(
            "ตอบจริงจากโมเดล"
        ),
    )

    turn = runtime.run_ceo_turn(GENERIC_BRIEF)

    assert turn["task"] is None
    assert turn["artifacts"] == []
    assert turn["route_reason"] == "ceo_conversation"
    assert turn["provider"]["text"] == "ตอบจริงจากโมเดล"
    assert runtime.tasks() == []


def test_no_route_provider_failure_keeps_canned_reply(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    monkeypatch.setattr(runtime, "_intent_helpers", lambda: (None, None))
    monkeypatch.setattr(runtime.provider, "status", lambda: {"state": "configured"})
    monkeypatch.setattr(
        runtime,
        "_provider_turn",
        lambda brief, *, remaining, system_context=None: _fake_completion(None),
    )

    turn = runtime.run_ceo_turn(GENERIC_BRIEF)

    assert turn["route_reason"] == "ceo_no_route"
    assert "ไม่มีแผนกที่รับงานนี้" in turn["provider"]["text"]
    assert runtime.tasks() == []


def test_draft_args_from_cli_still_create_content_draft(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    recording = RecordingClient(artifact_dir)
    host._connections["content-creator"] = recording

    turn = runtime.run_ceo_turn(
        "งานวางแผนทั่วไป",
        draft_args={
            "title": "CLI draft",
            "topic": "installing AXIS",
            "target_audience": "operators",
            "content_type": "social_post",
            "campaign_id": "",
        },
    )

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "content-creator"
    assert turn["task"]["task_type"] == "content"
    assert recording.calls
    name, arguments = recording.calls[0]
    assert name == "create_content_draft"
    assert arguments["title"] == "CLI draft"
    assert arguments["topic"] == "installing AXIS"
    assert arguments["target_audience"] == "operators"
    assert arguments["content_type"] == "social_post"


class CfoClient:
    def __init__(self, artifact_dir: Path):
        self.artifact_dir = artifact_dir
        self.requests: list[str] = []
        self.calls: list[tuple] = []

    def request(self, method, params, *, timeout):
        self.requests.append(method)
        return {"tools": [{"name": "cfo_budget_status"}]}

    def call_tool(self, name, arguments, *, timeout):
        self.calls.append((name, arguments))
        return {"result": json.dumps({"status": "ok", "budget": "on track"})}

    def close(self):
        pass


def test_department_keyword_routes_to_cfo_not_content(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.update("cfo", "enabled")
    cfo = CfoClient(artifact_dir)
    host._connections["cfo"] = cfo
    content = RecordingClient(artifact_dir)
    host._connections["content-creator"] = content

    turn = runtime.run_ceo_turn("ตรวจงบการเงิน")

    assert turn["task"]["status"] == "completed"
    assert turn["task"]["module"] == "cfo"
    assert cfo.calls and cfo.calls[0][0] == "cfo_budget_status"
    assert content.calls == []


def test_new_conversation_participant_is_axis_ceo(tmp_path: Path) -> None:
    store = ConversationStore(tmp_path / "conversations")
    record = store.create("สรุปสถานะวันนี้")
    assert record["participant"] == "axis-ceo"
    assert store.get(record["id"])["participant"] == "axis-ceo"
    entries = store.list_index()
    assert entries[0]["participant"] == "axis-ceo"


def test_legacy_room_without_participant_still_opens_as_axis_ceo(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        store: ConversationStore = runtime.conversations
        record = store.create("สรุปสถานะวันนี้")
        store.append_turn(record["id"], "user", "สรุปสถานะวันนี้", None)
        store.append_turn(record["id"], "assistant", "ข้อความเดิมในประวัติสนทนา", None)
        # Simulate a pre-participant room on disk, as in production history.
        path = store.root / f"{record['id']}.json"
        legacy = json.loads(path.read_text(encoding="utf-8"))
        legacy.pop("participant", None)
        path.write_text(
            json.dumps(legacy, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        thread = client.get(f"/?c={record['id']}").text

        assert "สนทนากับ <strong>AXIS Core</strong>" in thread
        assert "(Chief Orchestrator)" in thread
        assert "ข้อความเดิมในประวัติสนทนา" in thread
        # Opening the room must not rewrite the stored history file.
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        assert "participant" not in on_disk
        assert on_disk["turns"] == legacy["turns"]


# -- Right panel: default closed, one-time signal only for a real artifact --


class NoArtifactClient(ContentClient):
    """Fake tool that succeeds as a call but returns no artifact path."""

    def call_tool(self, name, arguments, *, timeout):
        return {"result": json.dumps({"status": "created"})}


def test_panel_signal_helper_requires_completed_task_with_artifact() -> None:
    assert (
        _turn_has_visible_artifact(
            {
                "task": {"status": "completed"},
                "artifacts": [{"path": "content/content.md"}],
            }
        )
        is True
    )
    # Completed but nothing to show, failed, small-talk/quick/args shapes.
    assert (
        _turn_has_visible_artifact({"task": {"status": "completed"}, "artifacts": []})
        is False
    )
    assert (
        _turn_has_visible_artifact(
            {
                "task": {"status": "failed"},
                "artifacts": [{"path": "content/content.md"}],
            }
        )
        is False
    )
    assert _turn_has_visible_artifact({"task": None, "artifacts": []}) is False


def test_chat_post_success_with_artifact_redirects_with_panel_signal(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    host._connections["content-creator"] = ContentClient(artifact_dir)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={
                "csrf_token": token,
                "brief": "เขียนโพสต์เปิดตัวบริการ",
            },
            follow_redirects=False,
        )
        assert response.status_code == 303
        location = response.headers["location"]
        assert location.startswith("/?c=c-")
        assert "&panel=result" in location

        # The thread right after the turn opens the panel (results).
        thread = client.get(location).text
        assert 'class="app rp-closed"' not in thread
        assert 'id="panelBtn"' in thread
        assert 'aria-expanded="true"' in thread

        # Re-opening the same room without the one-time signal (what the
        # browser URL looks like after JS strips it / on any later visit)
        # must stay closed even though a completed artifact exists.
        plain_url = location.split("&panel=result")[0]
        reopened = client.get(plain_url).text
        assert 'class="app rp-closed"' in reopened
        assert 'aria-expanded="false"' in reopened


@pytest.mark.parametrize(
    "brief",
    [
        "สวัสดี Axis CEO",
        "สรุปสถานะวันนี้",
        "ดูงานค้าง",
        "เปิดแคตตาล็อก MCP",
        GENERIC_BRIEF,
    ],
)
def test_chat_post_without_artifact_redirects_without_panel_signal(
    tmp_path: Path, monkeypatch, brief: str
) -> None:
    runtime, _registry, _host, _artifact_dir = _runtime(tmp_path, monkeypatch)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={"csrf_token": token, "brief": brief},
            follow_redirects=False,
        )
        assert response.status_code == 303
        location = response.headers["location"]
        assert location.startswith("/?c=c-")
        assert "panel=" not in location
        thread = client.get(location).text
        assert 'class="app rp-closed"' in thread
        assert 'aria-expanded="false"' in thread


def test_chat_post_failed_task_without_artifact_has_no_panel_signal(
    tmp_path: Path, monkeypatch
) -> None:
    runtime, registry, host, artifact_dir = _runtime(tmp_path, monkeypatch)
    registry.record_runtime_state("content-creator", "connected")
    host._connections["content-creator"] = NoArtifactClient(artifact_dir)
    app = create_app(runtime)
    with TestClient(app, base_url="http://127.0.0.1:8766") as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
        response = client.post(
            "/chat",
            data={
                "csrf_token": token,
                "brief": "เขียนโพสต์เปิดตัวบริการ",
            },
            follow_redirects=False,
        )
        assert response.status_code == 303
        location = response.headers["location"]
        assert "panel=" not in location
        assert runtime.tasks()[0]["status"] == "failed"
        thread = client.get(location).text
        assert 'class="app rp-closed"' in thread

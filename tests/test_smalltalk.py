"""P5b — greetings must not create a task or artifact."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.ceo_loop import SMALL_TALK_REPLY, is_small_talk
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


def _runtime(tmp_path: Path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    artifact_dir = data / "central_bus" / "content"
    artifact_dir.mkdir(parents=True)
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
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
        assert "แผนก: CONTENT-CREATOR" in thread
        assert "tool: create_content_draft" in thread
        assert "status--completed" in thread
        assert "sha256" in thread
        assert f'/tasks#task-{task["task_id"]}' in thread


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

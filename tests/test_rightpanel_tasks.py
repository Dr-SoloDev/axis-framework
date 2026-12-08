"""Right panel (Phase A) — bound to the room's own tasks, not the global latest.

Covers: per-room task binding with real module metadata, multiple tasks per
room with a selector, the one-time ``panel=result&task=<id>`` signal (validated
against the room), working artifact/file/browser tabs, the explicit read-only
terminal, and sessionStorage fold/restore of task + tab.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"
STATIC = Path(__file__).resolve().parents[1] / "solocorp_app" / "static"


class ContentClient:
    """Fake MCP client: one content tool that really writes an artifact."""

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


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    artifact_dir = tmp_path / "data" / "central_bus" / "content"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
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
    with TestClient(create_app(runtime), base_url=BASE_URL) as client:
        yield SimpleNamespace(
            client=client,
            runtime=runtime,
            registry=registry,
            host=host,
            artifact_dir=artifact_dir,
            tmp_path=tmp_path,
        )


def _artifact(tmp_path: Path, name: str, text: str) -> dict:
    root = tmp_path / "data" / "central_bus" / "content"
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    return {
        "path": str(path),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def _task(runtime: AppRuntime, *, module: str, artifacts=(), status="completed") -> str:
    record = runtime.tracker.create(
        dept=module,
        module=module,
        brief="งานทดสอบ",
        task_type="department",
        app_version="test",
    )
    task_id = record["task_id"]
    runtime.tracker.update_status(task_id, "running")
    runtime.tracker.update_status(
        task_id,
        status,
        artifact_refs=[a["path"] for a in artifacts],
        artifacts=list(artifacts),
    )
    return task_id


def _room(runtime: AppRuntime, task_ids, text: str = "ห้องทดสอบ") -> str:
    room = runtime.conversations.create(text)
    for index, task_id in enumerate(task_ids):
        runtime.conversations.append_turn(
            room["id"], "user", f"{text} {index}", task_id
        )
    return room["id"]


def _head(html: str) -> str:
    match = re.search(r'<div class="rp-head">(.*?)</div>', html, re.S)
    assert match, "rp-head missing"
    return match.group(1)


def test_panel_shows_only_the_rooms_tasks(shell) -> None:
    client, runtime, tmp_path = shell.client, shell.runtime, shell.tmp_path
    room_a = _room(runtime, [_task(runtime, module="cto")], text="ห้อง A")
    # B is created later, so it is the globally latest task.
    task_b = _task(runtime, module="content-creator")
    room_b = _room(runtime, [task_b], text="ห้อง B")
    task_a = runtime.conversations.get(room_a)["turns"][0]["task_id"]

    html_a = client.get(f"/?c={room_a}").text
    assert task_a in html_a
    assert task_b not in html_a
    # Real module metadata, not an invented department label.
    assert "CTO — Architect + Engineering + QA" in html_a
    assert "CTO MCP: architect routing/pipelines" in html_a
    assert f'data-panel-task="{task_a}"' in html_a

    html_b = client.get(f"/?c={room_b}").text
    assert task_b in html_b
    assert task_a not in html_b


def test_panel_defaults_to_the_rooms_latest_and_switches_by_task(shell) -> None:
    client, runtime = shell.client, shell.runtime
    older = _task(runtime, module="cto")
    newer = _task(runtime, module="cto")
    room = _room(runtime, [older, newer])

    html = client.get(f"/?c={room}").text
    # Newest task of the room is selected by default.
    assert f'data-task-panel="{newer}">' in html
    assert f'data-task-panel="{older}" hidden>' in html
    assert f'data-task-files="{newer}">' in html
    assert f'data-task-files="{older}" hidden>' in html
    assert re.search(rf'class="rp-task-chip active" data-panel-task="{newer}"', html)

    switched = client.get(f"/?c={room}&panel=result&task={older}").text
    assert 'class="app rp-closed"' not in switched
    assert f'data-task-panel="{older}">' in switched
    assert f'data-task-panel="{newer}" hidden>' in switched
    assert re.search(
        rf'class="rp-task-chip active" data-panel-task="{older}"', switched
    )


def test_panel_head_shows_the_selected_tasks_module_and_switches(shell) -> None:
    """The header names the real MCP department of the selected task.

    Owner rule: the window head carries the department the team reports to
    (QA work routes through CTO, content work through Content Creator), with a
    short description. Switching chips must switch the head with it.
    """

    client, runtime = shell.client, shell.runtime
    content_task = _task(runtime, module="content-creator")
    cto_task = _task(runtime, module="cto")
    room = _room(runtime, [content_task, cto_task])

    # Newest task (cto) is selected by default: head shows CTO, not the old
    # generic "แผงเครื่องมือ" label and not the other room task's department.
    html = client.get(f"/?c={room}").text
    head = _head(html)
    assert "แผงเครื่องมือ" not in head
    assert "CTO" in head
    assert "CTO MCP: architect routing/pipelines" in head
    assert "Content Creator" not in head

    # Switching to the content task switches the head to its real module.
    switched = client.get(f"/?c={room}&panel=result&task={content_task}").text
    head = _head(switched)
    assert "Content Creator" in head
    assert "Content Creator Department" in head
    assert "CTO MCP" not in head

    # The chips carry the same metadata the header renders, so the client-side
    # switch (home.js) can update the head without a reload.
    assert (
        f'data-panel-task="{content_task}" data-module-head="Content Creator"'
        in switched
    )
    assert 'data-module-desc="Content Creator Department"' in switched
    cto_chip = re.search(
        rf'data-panel-task="{cto_task}" data-module-head="([^"]*)" '
        r'data-module-desc="([^"]*)"',
        switched,
    )
    assert cto_chip and cto_chip.group(1) == "CTO"
    assert cto_chip.group(2).startswith("CTO MCP: architect routing/pipelines")


def test_panel_head_is_honest_when_the_room_has_no_tasks(shell) -> None:
    client, runtime = shell.client, shell.runtime
    room = runtime.conversations.create("ห้องว่าง")

    html = client.get(f"/?c={room['id']}").text
    head = _head(html)
    assert "ยังไม่มีงาน" in head
    assert "CTO" not in head
    assert "Content Creator" not in head
    assert "rpHeadDesc" in head and "hidden" in head


def test_foreign_task_signal_does_not_open_the_panel(shell) -> None:
    client, runtime = shell.client, shell.runtime
    room_a = _room(runtime, [_task(runtime, module="cto")], text="ห้อง A")
    task_b = _task(runtime, module="content-creator")
    _room(runtime, [task_b], text="ห้อง B")

    # A task id that exists globally but not in this room: no panel, no task.
    html = client.get(f"/?c={room_a}&panel=result&task={task_b}").text
    assert 'class="app rp-closed"' in html
    assert task_b not in html

    # Malformed id is refused the same way.
    malformed = client.get(f"/?c={room_a}&panel=result&task=task-zzz").text
    assert 'class="app rp-closed"' in malformed


def test_chat_post_signal_carries_the_task_and_reopen_stays_closed(shell) -> None:
    client, runtime = shell.client, shell.runtime
    shell.registry.record_runtime_state("content-creator", "connected")
    shell.host._connections["content-creator"] = ContentClient(shell.artifact_dir)

    client.get("/")
    token = client.cookies.get("solocorp_csrf")
    response = client.post(
        "/chat",
        data={"csrf_token": token, "brief": "เขียนโพสต์เปิดตัวบริการ"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    match = re.fullmatch(
        r"/\?c=(c-[a-f0-9]{12})&panel=result&task=(task-[a-f0-9]{12})",
        response.headers["location"],
    )
    assert match, response.headers["location"]
    conversation_id, task_id = match.groups()
    assert task_id == runtime.tasks()[0]["task_id"]

    thread = client.get(response.headers["location"]).text
    assert 'class="app rp-closed"' not in thread
    assert f'data-task-panel="{task_id}">' in thread

    # Re-opening the same room without the one-time signal stays closed.
    reopened = client.get(f"/?c={conversation_id}").text
    assert 'class="app rp-closed"' in reopened


def test_artifact_links_open_the_real_viewer_and_files_show_all(shell) -> None:
    client, runtime, tmp_path = shell.client, shell.runtime, shell.tmp_path
    first = _artifact(tmp_path, "report.md", "# hello artifact\n")
    second = _artifact(tmp_path, "notes.txt", "second file\n")
    task_id = _task(runtime, module="cto", artifacts=[first, second])
    room = _room(runtime, [task_id])

    html = client.get(f"/?c={room}").text
    first_url = f"/tasks/artifact/{task_id}/0"
    second_url = f"/tasks/artifact/{task_id}/1"
    assert first_url in html
    assert second_url in html
    # Output, files and browser tabs all point at the real viewer route.
    assert html.count(first_url) >= 2

    view = client.get(first_url)
    assert view.status_code == 200
    assert "hello artifact" in view.text

    second_view = client.get(second_url)
    assert second_view.status_code == 200
    assert "second file" in second_view.text


def test_missing_task_record_falls_back_to_the_turn_snapshot(shell) -> None:
    """A deleted task record never invents file links; the stored turn card is
    the only remaining source and is shown as-is."""

    client, runtime = shell.client, shell.runtime
    task_id = "task-" + "a" * 12
    room = runtime.conversations.create("ห้องที่งานถูกลบ")
    runtime.conversations.append_turn(
        room["id"],
        "assistant",
        "ตอบ",
        task_id,
        task={
            "module": "cto",
            "tool": "demo_tool",
            "status": "completed",
            "completed_at": "",
            "task_type": "department",
            "artifacts": [
                {
                    "path": "/data/central_bus/content/x.md",
                    "name": "x.md",
                    "sha256": "",
                    "bytes": 1,
                }
            ],
        },
    )

    html = client.get(f"/?c={room['id']}").text
    assert task_id in html
    assert "CTO — Architect + Engineering + QA" in html
    assert "x.md" in html
    # The viewer route indexes the live record; with no record there is no link.
    assert f"/tasks/artifact/{task_id}/0" not in html


def test_terminal_tab_is_explicitly_read_only_and_real(shell) -> None:
    client = shell.client
    html = client.get("/").text
    terminal = re.search(
        r'<div class="rp-view" data-view="terminal".*?'
        r'(?=<div class="rp-view" data-view="browser")',
        html,
        re.S,
    )
    assert terminal, "terminal view missing"
    block = terminal.group(0)
    assert "READ-ONLY" in block
    assert "อ่านอย่างเดียว" in block
    assert "ไม่ใช่ terminal โต้ตอบได้" in block
    assert "<input" not in block and "<textarea" not in block

    payload = client.get("/api/home/terminal").json()
    assert payload["lines"]
    assert any("registry" in line["text"] for line in payload["lines"])


def test_panel_task_and_tab_are_remembered_in_session_storage() -> None:
    js = (STATIC / "home.js").read_text(encoding="utf-8")
    assert "PANEL_STATE_KEY = 'axis-panel-state'" in js
    assert "sessionStorage.getItem(PANEL_STATE_KEY)" in js
    assert "sessionStorage.setItem(PANEL_STATE_KEY" in js
    # Closing/opening never clears the memory.
    assert "removeItem(PANEL_STATE_KEY)" not in js
    assert "writePanelState({ task: taskId })" in js
    assert "writePanelState({ tab: tab.dataset.tab })" in js
    assert "roomState.task" in js
    assert "roomState.tab" in js
    assert "localStorage.getItem(PANEL_STATE_KEY)" not in js

    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    # The one-time signal includes the task id and both params are stripped.
    assert 'panelParams.get("task")' in app_js
    assert 'panelParams.delete("task")' in app_js
    assert "AXIS_PANEL_SIGNAL" in app_js


def test_chip_switch_updates_the_panel_head() -> None:
    """home.js reads the chip metadata and rewrites the head on every switch."""

    js = (STATIC / "home.js").read_text(encoding="utf-8")
    assert "getElementById('rpHeadName')" in js
    assert "getElementById('rpHeadDesc')" in js
    assert "btn.dataset.moduleHead" in js
    assert "btn.dataset.moduleDesc" in js
    assert "updateHead(taskId)" in js
    # The head only ever changes through a real chip (no invented department).
    assert "taskButtons.find((b) => b.dataset.panelTask === taskId)" in js

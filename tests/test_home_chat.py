"""P2 — Home and Chat are one page, backed by a conversation store."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.conversations import ConversationStore
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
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
    with TestClient(create_app(runtime), base_url=BASE_URL) as client:
        yield client, runtime


def _csrf(client: TestClient) -> str:
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/")
        token = client.cookies.get("solocorp_csrf")
    return token


def test_chat_route_redirects_home(shell) -> None:
    client, _runtime = shell
    response = client.get("/chat", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == "/"


def test_chat_route_redirects_head_too(shell) -> None:
    client, _runtime = shell
    response = client.head("/chat", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == "/"


def test_home_starts_with_hero_and_composer(shell) -> None:
    client, _runtime = shell
    html = client.get("/").text

    assert 'class="hero"' in html
    assert "สวัสดีครับ Owner" in html
    assert 'class="composer"' in html
    assert 'class="thread"' not in html


def test_post_creates_conversation_and_redirects(shell) -> None:
    client, runtime = shell
    response = client.post(
        "/chat",
        data={"csrf_token": _csrf(client), "brief": "hello conversation"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    location = response.headers["location"]
    # A brief that matches no department and asks for no Content is answered
    # by the CEO: no task, no artifact, no panel signal.
    match = re.fullmatch(r"/\?c=(c-[a-f0-9]{12})", location)
    assert match, location

    conversation_id = match.group(1)
    path = runtime.conversations.root / f"{conversation_id}.json"
    assert path.is_file()
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["id"] == conversation_id
    assert record["title"] == "hello conversation"
    assert [turn["role"] for turn in record["turns"]] == ["user", "assistant"]
    # No department matched: the CEO answers and no task is created.
    assert record["turns"][0]["task_id"] is None
    assert record["turns"][1]["task_id"] is None
    assert runtime.tasks() == []

    index = json.loads(
        (runtime.conversations.root / "index.json").read_text(encoding="utf-8")
    )
    assert index[0]["id"] == conversation_id
    assert index[0]["title"] == "hello conversation"

    thread = client.get(location).text
    assert thread.count('class="bubble"') == 2
    assert "hello conversation" in thread
    assert "ไม่มีแผนกที่รับงานนี้" in thread


def test_reload_thread_reads_the_conversation_file(shell) -> None:
    client, runtime = shell
    response = client.post(
        "/chat",
        data={"csrf_token": _csrf(client), "brief": "persist me"},
        follow_redirects=False,
    )
    location = response.headers["location"]

    first = client.get(location).text
    second = client.get(location).text
    assert first == second
    assert "persist me" in second
    assert second.count('class="bubble"') == 2


def test_second_message_appends_to_the_same_conversation(shell) -> None:
    client, runtime = shell
    first = client.post(
        "/chat",
        data={"csrf_token": _csrf(client), "brief": "first message"},
        follow_redirects=False,
    )
    conversation_id = re.search(r"c-[a-f0-9]{12}", first.headers["location"]).group(0)

    second = client.post(
        "/chat",
        data={
            "csrf_token": _csrf(client),
            "brief": "second message",
            "conversation_id": conversation_id,
        },
        follow_redirects=False,
    )
    assert second.status_code == 303
    # Same conversation; the one-time panel signal (with the task id) may be
    # appended when the turn produced a completed artifact (test_smalltalk).
    assert re.fullmatch(
        rf"/\?c={conversation_id}(&panel=result(&task=task-[a-f0-9]{{12}})?)?",
        second.headers["location"],
    ), second.headers["location"]

    record = runtime.conversations.get(conversation_id)
    assert [turn["text"] for turn in record["turns"]][::2] == [
        "first message",
        "second message",
    ]
    assert len(record["turns"]) == 4
    assert len(list(runtime.conversations.root.glob("c-*.json"))) == 1


def test_sidebar_history_lists_the_conversation(shell) -> None:
    client, _runtime = shell
    response = client.post(
        "/chat",
        data={"csrf_token": _csrf(client), "brief": "sidebar conversation"},
        follow_redirects=False,
    )
    conversation_id = re.search(r"c-[a-f0-9]{12}", response.headers["location"]).group(
        0
    )

    html = client.get("/").text
    assert f'href="/?c={conversation_id}"' in html
    assert "sidebar conversation" in html
    assert "ยังไม่มีประวัติแชท" not in html


def test_invalid_conversation_id_falls_back_to_start(shell) -> None:
    client, _runtime = shell
    html = client.get("/?c=c-aaaaaaaaaaaa").text

    assert 'class="hero"' in html
    assert 'class="thread"' not in html


def test_status_pill_shows_no_mcp_and_links_to_the_hub(shell) -> None:
    """Configured provider + zero connected MCPs: the topbar pill still says
    "ยังไม่มี MCP เชื่อมต่อ" and is now the shortcut into the MCP hub; the
    mobile header pill follows the same destination and the tab bar is
    untouched."""

    client, runtime = shell
    runtime.provider.save(
        provider="deepseek", model="deepseek-v4.1-flash", api_key="test-key"
    )

    html = client.get("/").text
    pill = re.search(r'<a\b[^>]*id="homeStatusPill"[^>]*>.*?</a>', html, re.S)
    assert pill, "topbar status pill missing"
    assert "ยังไม่มี MCP เชื่อมต่อ" in pill.group(0)
    assert 'href="/modules"' in pill.group(0)

    mobile = re.search(r'<a\b[^>]*class="mh-status[^"]*"[^>]*>.*?</a>', html, re.S)
    assert mobile, "mobile status pill missing"
    assert 'href="/modules"' in mobile.group(0)
    # the mobile tab bar keeps its own labels
    assert re.findall(r'<span class="mobile-tab__label">([^<]+)</span>', html) == [
        "Home",
        "MCP",
        "งาน",
        "ตั้งค่า",
    ]


def test_store_title_is_capped_at_40_chars(tmp_path: Path) -> None:
    store = ConversationStore(tmp_path / "conversations")
    record = store.create("x" * 80)

    assert len(record["title"]) == 40
    assert record["title"] == "x" * 40

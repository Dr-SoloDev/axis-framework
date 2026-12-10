"""Phase C: explicit Confirm Brief before any dispatch or side effect."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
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
    calls: list[dict] = []

    def fake_run(brief: str, **kwargs):
        calls.append({"brief": brief, **kwargs})
        return {
            "task": None,
            "route_reason": "test_confirmed",
            "result": None,
            "error": None,
            "artifacts": [],
            "provider": {"text": "confirmed reply", "state": "configured"},
        }

    runtime.run_ceo_turn = fake_run  # type: ignore[method-assign]
    with TestClient(create_app(runtime), base_url=BASE_URL) as client:
        client.get("/")
        token = client.cookies.get("solocorp_csrf") or ""
        # _render injects token in page; CSRF middleware also sets cookie.
        if not token:
            page = client.get("/").text
            marker = 'name="csrf_token" value="'
            token = page.split(marker, 1)[1].split('"', 1)[0] if marker in page else ""
        yield client, runtime, calls, token
    runtime.close()


def _csrf(client: TestClient) -> str:
    page = client.get("/").text
    marker = 'name="csrf_token" value="'
    if marker in page:
        return page.split(marker, 1)[1].split('"', 1)[0]
    return client.cookies.get("solocorp_csrf") or ""


def _conversation_snapshot(runtime: AppRuntime):
    store = runtime.conversations
    entries = store.list_index() if hasattr(store, "list_index") else []
    return entries


def _post(client: TestClient, path: str, data: dict, *, token: str | None = None):
    payload = {"csrf_token": token if token is not None else _csrf(client), **data}
    return client.post(path, data=payload, follow_redirects=False)


def test_prepare_shows_confirmation_without_any_side_effect(shell) -> None:
    client, runtime, calls, _ = shell
    before_conversations = _conversation_snapshot(runtime)

    response = _post(client, "/chat/draft", {"brief": "ต้องการทำ X ให้เสร็จ"})

    assert response.status_code == 200
    html = response.text
    assert "Confirm Brief" in html
    assert "Objective" in html and "Scope" in html and "Next Steps" in html
    assert "ต้องการทำ X ให้เสร็จ" in html
    assert calls == []
    assert _conversation_snapshot(runtime) == before_conversations
    assert runtime.tasks() == []
    assert runtime.tracker is not None
    assert not list(runtime.tracker.root.glob("task-*.json"))


def test_home_composer_uses_draft_not_direct_chat() -> None:
    template = (Path(__file__).resolve().parents[1] / "solocorp_app/templates/_composer.html").read_text(encoding="utf-8")
    assert 'action="/chat/draft"' in template
    assert 'action="/chat"' not in template.split("</form>", 1)[0]


def test_invalid_brief_is_rejected_before_confirmation(shell) -> None:
    client, runtime, calls, _ = shell
    for brief in ("", "   ", "x" * 2001):
        response = _post(client, "/chat/draft", {"brief": brief})
        assert response.status_code == 400
    assert calls == []
    assert runtime.tasks() == []


def test_confirm_runs_only_exact_server_stored_brief_once(shell) -> None:
    client, runtime, calls, _ = shell
    original = "เขียนโพสต์เปิดตัว\n\nเป้าหมายลูกค้า"
    _post(client, "/chat/draft", {"brief": original})
    draft_id, draft = next(iter(runtime.brief_confirmations.items()))
    version = str(draft["version"])
    digest = draft["brief_sha256"]

    response = _post(
        client,
        "/chat/confirm",
        {
            "draft_id": draft_id,
            "version": version,
            "brief_sha256": digest,
            "confirm": "yes",
            "brief": "malicious replacement must not run",
        },
    )

    assert response.status_code == 303
    assert len(calls) == 1
    assert calls[0]["brief"] == original
    assert calls[0]["submitted_args"] is None
    assert calls[0]["submitted_tool"] is None
    assert runtime.brief_confirmations == {}

    replay = _post(
        client,
        "/chat/confirm",
        {"draft_id": draft_id, "version": version, "brief_sha256": digest, "confirm": "yes"},
    )
    assert replay.status_code == 400
    assert len(calls) == 1  # no duplicate execution


def test_version_hash_mismatch_does_not_run(shell) -> None:
    client, runtime, calls, _ = shell
    _post(client, "/chat/draft", {"brief": "exact brief"})
    draft_id, draft = next(iter(runtime.brief_confirmations.items()))
    correct = {
        "draft_id": draft_id,
        "version": str(draft["version"]),
        "brief_sha256": draft["brief_sha256"],
        "confirm": "yes",
    }
    wrong = {**correct, "brief_sha256": "0" * 64}
    assert _post(client, "/chat/confirm", wrong).status_code == 400
    assert calls == []
    assert draft_id in runtime.brief_confirmations
    assert _post(client, "/chat/confirm", correct).status_code == 303
    assert len(calls) == 1


def test_edit_creates_new_version_and_old_confirmation_cannot_run(shell) -> None:
    client, runtime, calls, _ = shell
    _post(client, "/chat/draft", {"brief": "original brief"})
    old_id, old = next(iter(runtime.brief_confirmations.items()))

    edited = _post(
        client,
        "/chat/draft",
        {
            "replace_draft_id": old_id,
            "brief": "edited exactly",
            "conversation_id": "",
        },
    )
    assert edited.status_code == 200
    assert len(runtime.brief_confirmations) == 1
    new_id, new = next(iter(runtime.brief_confirmations.items()))
    assert new_id != old_id
    assert new["version"] == old["version"] + 1
    assert new["brief"] == "edited exactly"
    assert new["brief_sha256"] != old["brief_sha256"]

    stale = _post(
        client,
        "/chat/confirm",
        {"draft_id": old_id, "version": str(old["version"]), "brief_sha256": old["brief_sha256"], "confirm": "yes"},
    )
    assert stale.status_code == 400
    assert calls == []

    assert _post(
        client,
        "/chat/confirm",
        {"draft_id": new_id, "version": str(new["version"]), "brief_sha256": new["brief_sha256"], "confirm": "yes"},
    ).status_code == 303
    assert calls[-1]["brief"] == "edited exactly"


def test_cancel_discards_without_dispatch_or_conversation(shell) -> None:
    client, runtime, calls, _ = shell
    _post(client, "/chat/draft", {"brief": "cancel me"})
    draft_id, _draft = next(iter(runtime.brief_confirmations.items()))
    before_conversations = _conversation_snapshot(runtime)

    response = _post(client, "/chat/cancel", {"draft_id": draft_id, "conversation_id": ""})

    assert response.status_code == 200
    assert runtime.brief_confirmations == {}
    assert calls == []
    assert _conversation_snapshot(runtime) == before_conversations
    assert runtime.tasks() == []


def test_conversation_is_created_and_turns_appended_only_after_confirm(shell) -> None:
    client, runtime, calls, _ = shell
    _post(client, "/chat/draft", {"brief": "new confirmed work"})
    draft_id, draft = next(iter(runtime.brief_confirmations.items()))
    assert runtime.conversations.list_index() == []

    response = _post(
        client,
        "/chat/confirm",
        {"draft_id": draft_id, "version": str(draft["version"]), "brief_sha256": draft["brief_sha256"], "confirm": "yes"},
    )
    assert response.status_code == 303
    entries = runtime.conversations.list_index()
    assert len(entries) == 1
    conversation = runtime.conversations.get(entries[0]["id"])
    assert [t["role"] for t in conversation["turns"]] == ["user", "assistant"]
    assert conversation["turns"][0]["text"] == "new confirmed work"



def test_legacy_chat_route_remains_backwards_compatible_explicitly_confirmed(shell) -> None:
    """Non-home/legacy callers can still POST /chat; submission itself is explicit intake."""
    client, runtime, calls, _ = shell
    response = _post(client, "/chat", {"brief": "legacy explicitly confirmed"})
    assert response.status_code in {200, 303}
    assert calls[-1]["brief"] == "legacy explicitly confirmed"


def test_existing_conversation_is_not_changed_before_confirm(shell) -> None:
    client, runtime, calls, _ = shell
    conversation = runtime.conversations.create("existing conversation")
    runtime.conversations.append_turn(conversation["id"], "user", "old turn", None)
    before = runtime.conversations.get(conversation["id"])
    conversation_id = conversation["id"]

    _post(client, "/chat/draft", {"brief": "next confirmed", "conversation_id": conversation_id})
    after = runtime.conversations.get(conversation_id)
    assert after == before
    assert calls == []

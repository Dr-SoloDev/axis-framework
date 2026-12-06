"""Task handoff timeline + artifact viewer (UI focus 2)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    data_root = tmp_path / "data"
    content = data_root / "central_bus" / "content"
    content.mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    tracker = TaskTracker(tmp_path / "tasks")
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
        tracker=tracker,
        health_interval=0,
    )
    artifact = content / "cfo-task-report.md"
    artifact.write_text("# รายงาน\n\nbudget ok\n", encoding="utf-8")
    record = tracker.create(
        dept="cfo", module="cfo", brief="ตรวจงบการเงิน", task_type="department"
    )
    task_id = record["task_id"]
    tracker.update_status(task_id, "running")
    tracker.update_status(
        task_id,
        "completed",
        artifacts=[
            {
                "path": str(artifact),
                "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                "bytes": artifact.stat().st_size,
            }
        ],
        provider={"state": "configured", "provider": "test", "model": "m"},
    )
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    leak = tracker.create(
        dept="cfo", module="cfo", brief="leak", task_type="department"
    )
    tracker.update_status(
        leak["task_id"],
        "completed",
        artifacts=[{"path": str(outside), "sha256": "", "bytes": 6}],
    )
    app = create_app(runtime)
    with TestClient(app, base_url=BASE_URL) as client:
        yield {
            "client": client,
            "task_id": task_id,
            "leak_id": leak["task_id"],
            "artifact": artifact,
        }
    runtime.close()


def test_tasks_page_shows_the_real_handoff_timeline(shell) -> None:
    html = shell["client"].get("/tasks").text
    assert "task-stages" in html
    for stage in (
        "CEO brief",
        "route → cfo",
        "artifact verified",
        "provider reply",
        "completed",
    ):
        assert stage in html, stage
    # The timeline is built from real fields, not invented stages.
    assert "qa" not in html.split("task-stages")[1].split("</ol>")[0]


def test_artifact_viewer_serves_the_preview_and_integrity(shell) -> None:
    response = shell["client"].get(f"/tasks/artifact/{shell['task_id']}/0")
    assert response.status_code == 200
    assert "budget ok" in response.text
    assert "ตรงกับที่บันทึก" in response.text
    assert hashlib.sha256(shell["artifact"].read_bytes()).hexdigest() in response.text


def test_artifact_viewer_download_returns_the_file(shell) -> None:
    response = shell["client"].get(f"/tasks/artifact/{shell['task_id']}/0?download=1")
    assert response.status_code == 200
    assert response.content == shell["artifact"].read_bytes()


def test_artifact_viewer_rejects_a_path_outside_the_data_root(shell) -> None:
    response = shell["client"].get(f"/tasks/artifact/{shell['leak_id']}/0")
    assert response.status_code == 403


def test_artifact_viewer_404_for_unknown_task_or_index(shell) -> None:
    assert shell["client"].get("/tasks/artifact/task-000000000000/0").status_code == 404
    assert (
        shell["client"].get(f"/tasks/artifact/{shell['task_id']}/9").status_code == 404
    )

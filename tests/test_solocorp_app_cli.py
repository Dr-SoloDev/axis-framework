"""`solocorp draft` — the Rung 1 first task, end to end.

This is the one command a non-developer runs after install: it goes through the
real runtime (data-root registry → module host → stdio subprocess → Content MCP
tool) and must leave a real file under the data root. No model, no network, no
publishing.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from solocorp_app.cli import draft_command


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _enable_content_creator() -> None:
    """Opt into Content for success-path tests.

    ``content-creator`` is disabled in the Default module set, so a test that
    expects a real draft must enable it exactly like an operator would at the
    MCP hub. The default itself is asserted separately below.
    """

    from axis_mcp.module_registry import ModuleRegistry

    ModuleRegistry().update("content-creator", "enabled")


def test_draft_on_a_fresh_install_reports_content_disabled(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    """The Default set has no Content module: say so, point at the MCP hub."""

    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("SOLOCORP_BUS_ROOT", raising=False)
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)

    exit_code = draft_command(["--title", "T", "--topic", "X", "--audience", "Y"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "solocorp draft failed" in captured.err
    assert "content-creator is disabled" in captured.err
    assert "MCP hub" in captured.err
    assert "Traceback" not in captured.err


def test_draft_command_writes_a_real_artifact(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    monkeypatch.delenv("SOLOCORP_BUS_ROOT", raising=False)
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)
    _enable_content_creator()

    exit_code = draft_command(
        [
            "--title",
            "Rung 1 smoke",
            "--topic",
            "installing AXIS on a clean machine",
            "--audience",
            "a business owner",
        ]
    )

    assert exit_code == 0, capsys.readouterr().err
    payload = json.loads(capsys.readouterr().out)
    artifact = Path(payload["artifact"])

    assert artifact.is_file()
    assert artifact.is_relative_to(data_root), (
        "installed runtime must write under the data root, not the repo"
    )
    assert payload["sha256"] == _sha256(artifact)
    assert payload["human_review_required"] is True
    assert payload["module"] == "content-creator"

    # The registry was created under the data root with the portable token.
    registry = json.loads(
        (data_root / "config" / "module-registry.json").read_text(encoding="utf-8")
    )
    assert registry["content-creator"]["command"][0] == "self"


def test_draft_command_supports_content_types(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)
    _enable_content_creator()

    assert (
        draft_command(
            [
                "--title",
                "Social smoke",
                "--topic",
                "one honest claim",
                "--audience",
                "operators",
                "--type",
                "social_post",
            ]
        )
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert Path(payload["artifact"]).is_file()


def test_draft_command_reports_failure_without_traceback(
    monkeypatch, tmp_path: Path, capsys
) -> None:
    """A disabled module is a clear message + non-zero exit, never a crash."""

    data_root = tmp_path / "data"
    config_path = data_root / "config" / "module-registry.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps(
            {
                "_meta": {"schema_version": 2, "total_modules": 1},
                "content-creator": {
                    "status": "disabled",
                    "transport": "stdio",
                    "command": ["self", "-m", "axis_mcp.departments.content_mcp"],
                    "description": "Content Creator",
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))

    exit_code = draft_command(["--title", "T", "--topic", "X", "--audience", "Y"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "solocorp draft failed" in captured.err
    assert "Traceback" not in captured.err


def test_draft_command_writes_a_task_record(monkeypatch, tmp_path: Path, capsys) -> None:
    """F1: the CLI must run the tracked path, not a bare tool call."""

    import json

    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)
    _enable_content_creator()

    assert draft_command(
        ["--title", "Tracked", "--topic", "task record", "--audience", "operators"]
    ) == 0
    payload = json.loads(capsys.readouterr().out)

    task_files = list((data_root / "central_bus" / "content" / "tasks").glob("task-*.json"))
    assert len(task_files) == 1
    task = json.loads(task_files[0].read_text(encoding="utf-8"))

    assert task["task_id"] == payload["task_id"]
    assert task["status"] == "completed"
    assert task["route_reason"]
    assert task["artifact_refs"] == [payload["artifact"]]
    assert task["artifacts"][0]["sha256"] == payload["sha256"]
    assert Path(payload["artifact"]).is_file()

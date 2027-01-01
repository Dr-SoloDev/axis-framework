"""Tests for scripts/check-project-isolation.py (SOP-08 / ADR-048)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "check-project-isolation.py"


def _make_repo(
    tmp_path: Path, project_id: str | None = "solocorp", config: dict | None = None
) -> Path:
    root = tmp_path / "proj"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "scripts" / SCRIPT.name)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=root, check=True
    )
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
    if project_id is not None:
        (root / ".solocorp-project-id").write_text(project_id, encoding="utf-8")
    if config is not None:
        (root / "config").mkdir()
        (root / "config" / "project-isolation.json").write_text(
            json.dumps(config), encoding="utf-8"
        )
    return root


def _run(
    root: Path, env: dict | None = None, *args: str
) -> subprocess.CompletedProcess[str]:
    full_env = os.environ.copy()
    full_env.pop("SOLOCORP_PROJECT_ID", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, str(root / "scripts" / SCRIPT.name), *args],
        cwd=root,
        capture_output=True,
        text=True,
        env=full_env,
        check=False,
    )


def _commit_all(root: Path) -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True)


def test_clean_repo_passes(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    (root / "README.md").write_text("ok", encoding="utf-8")
    _commit_all(root)
    result = _run(root, None, "--json")
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["status"] == "PASS"


def test_untracked_external_project_file_fails(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    _commit_all(root)
    (root / "docs").mkdir()
    (root / "docs" / "PRD-GINVA-DeFi.md").write_text("x", encoding="utf-8")
    result = _run(root)
    assert result.returncode == 1
    assert "PRD-GINVA-DeFi.md" in result.stdout
    assert "ginva" in result.stdout


def test_tracked_external_project_file_fails(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    (root / "ginva-notes.md").write_text("x", encoding="utf-8")
    _commit_all(root)
    result = _run(root)
    assert result.returncode == 1
    assert "tracked" in result.stdout and "ginva-notes.md" in result.stdout


def test_staged_deletion_of_external_file_is_not_a_violation(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    (root / "ginva-record.json").write_text("{}", encoding="utf-8")
    _commit_all(root)
    subprocess.run(["git", "rm", "-q", "ginva-record.json"], cwd=root, check=True)
    result = _run(root)
    assert result.returncode == 0, result.stdout


def test_allow_paths_is_respected(tmp_path: Path) -> None:
    root = _make_repo(
        tmp_path,
        config={"external_projects": ["ginva"], "allow_paths": ["bus/dispatch/"]},
    )
    (root / "bus" / "dispatch").mkdir(parents=True)
    (root / "bus" / "dispatch" / "CMD-ginva-legacy.json").write_text(
        "{}", encoding="utf-8"
    )
    _commit_all(root)
    result = _run(root)
    assert result.returncode == 0, result.stdout


def test_env_project_id_mismatch_fails(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    _commit_all(root)
    result = _run(root, {"SOLOCORP_PROJECT_ID": "ginva"})
    assert result.returncode == 1
    assert "mismatch" in result.stdout


def test_env_project_id_match_passes(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    _commit_all(root)
    result = _run(root, {"SOLOCORP_PROJECT_ID": "solocorp"})
    assert result.returncode == 0, result.stdout


def test_missing_project_id_is_advisory(tmp_path: Path) -> None:
    root = _make_repo(tmp_path, project_id=None)
    _commit_all(root)
    result = _run(root, None, "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["project"] == "solocorp"
    assert any("ADVISORY" in note for note in payload["notes"])


def test_common_words_do_not_false_positive(tmp_path: Path) -> None:
    root = _make_repo(tmp_path)
    files = [
        "central_bus/content/campaign-x-client-generated-article.md",
        "profiles/13-legal/tulya/team/03-legal-client-intake.SOUL.md",
        "archive/multi-client/13-legal-legal-client-intake.toml",
    ]
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
    _commit_all(root)
    result = _run(root)
    assert result.returncode == 0, result.stdout


def test_non_git_directory_fails_closed(tmp_path: Path) -> None:
    root = tmp_path / "plain"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "scripts" / SCRIPT.name)
    (root / ".solocorp-project-id").write_text("solocorp", encoding="utf-8")
    result = _run(root)
    assert result.returncode == 2


def test_this_repo_is_clean() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--json"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0, payload
    assert payload["status"] == "PASS"

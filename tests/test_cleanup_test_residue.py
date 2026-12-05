"""Non-destructive cleanup of F09 test residue (scripts/cleanup-test-residue.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "cleanup-test-residue.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("cleanup_test_residue", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _content_dir(tmp_path: Path) -> Path:
    content = tmp_path / "data" / "central_bus" / "content"
    content.mkdir(parents=True)
    return content


def test_dry_run_lists_but_moves_nothing(tmp_path: Path, capsys) -> None:
    cleanup = _load_script()
    content = _content_dir(tmp_path)
    residue = content / "rung-1-clean-venv-proof_20261201T170828627260Z.md"
    residue.write_text("# proof\n", encoding="utf-8")

    assert cleanup.main(["--data-dir", str(tmp_path / "data")]) == 0

    assert residue.is_file()
    assert not (content / "_test-residue").exists()
    assert "DRY-RUN" in capsys.readouterr().out


def test_apply_moves_only_residue_and_writes_manifest(tmp_path: Path) -> None:
    cleanup = _load_script()
    content = _content_dir(tmp_path)

    residue_names = (
        "rung-1-clean-venv-proof_20261201T170828627260Z.md",
        "cli-draft-proof_20261201T170838954021Z.md",
        "pipx-proof_20261201T171528328660Z.md",
        "first_20261201T172850051121Z.md",
        "from-repo-cwd_20261201T172958726901Z.md",
        "standalone-proof-note.md",
    )
    user_names = (
        "ทดสอบระบบครั้งแรก_20261204T121415398566Z.md",
        "สวัสดี_20261204T125617738887Z.md",
        "campaign-customer-value-proof-manifest_20261026T111252349618Z.json",
        "campaign_proof_status.md",
        ".hidden-proof",
        "llm-usage.jsonl",
    )
    for name in residue_names + user_names:
        (content / name).write_text("content\n", encoding="utf-8")
    (content / "tasks").mkdir()

    assert cleanup.main(["--data-dir", str(tmp_path / "data"), "--apply"]) == 0

    destination = content / "_test-residue"
    moved = {path.name for path in destination.iterdir() if path.is_file()}
    assert moved == set(residue_names) | {"MANIFEST.txt"}
    for name in user_names:
        assert (content / name).is_file(), f"user file was moved: {name}"
    assert (content / "tasks").is_dir()

    manifest = (destination / "MANIFEST.txt").read_text(encoding="utf-8")
    for name in residue_names:
        assert name in manifest
    assert "Nothing was deleted" in manifest
    assert "campaign-customer-value-proof" not in manifest


def test_second_apply_never_overwrites_quarantine(tmp_path: Path) -> None:
    cleanup = _load_script()
    content = _content_dir(tmp_path)
    name = "pipx-proof_20261201T171528328660Z.md"
    (content / name).write_text("first run\n", encoding="utf-8")

    assert cleanup.main(["--data-dir", str(tmp_path / "data"), "--apply"]) == 0
    (content / name).write_text("second run\n", encoding="utf-8")
    assert cleanup.main(["--data-dir", str(tmp_path / "data"), "--apply"]) == 0

    destination = content / "_test-residue"
    assert (destination / name).read_text(encoding="utf-8") == "first run\n"
    assert (destination / f"{Path(name).stem}-2{Path(name).suffix}").read_text(
        encoding="utf-8"
    ) == "second run\n"


def test_missing_content_dir_is_an_error(tmp_path: Path) -> None:
    cleanup = _load_script()
    assert cleanup.main(["--data-dir", str(tmp_path / "nope")]) == 1

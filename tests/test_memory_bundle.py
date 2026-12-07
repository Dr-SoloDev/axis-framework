"""Memory bundle (G2): export never leaks, import is fail-closed and non-destructive."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from axis_mcp import memory_bundle
from solocorp_app import cli


def _base(root: Path) -> Path:
    base = root / "base"
    (base / "brain").mkdir(parents=True)
    (base / "decisions").mkdir()
    (base / "central_bus" / "content" / "tasks").mkdir(parents=True)
    (base / "brain" / "ceo-memory.json").write_text(
        '{"sessions": []}', encoding="utf-8"
    )
    (base / "brain" / "session-log.md").write_text("# log\n", encoding="utf-8")
    (base / "decisions" / "ADR-001-demo.md").write_text("# adr\n", encoding="utf-8")
    (base / "central_bus" / "content" / "tasks" / "task-abc.json").write_text(
        '{"task_id": "task-abc"}', encoding="utf-8"
    )
    # must never leave the machine
    (base / "brain" / "provider.credentials.json").write_text(
        '{"SOLOCORP_PROVIDER_API_KEY": "sk-secret"}', encoding="utf-8"
    )
    (base / "brain" / ".env.local").write_text("SECRET=1\n", encoding="utf-8")
    (base / "brain" / "notes.key").write_text("secret", encoding="utf-8")
    (base / "brain" / "family-vault").mkdir()
    (base / "brain" / "family-vault" / "private.md").write_text(
        "private", encoding="utf-8"
    )
    (base / "brain" / "__pycache__").mkdir()
    (base / "brain" / "__pycache__" / "x.pyc").write_text("byte", encoding="utf-8")
    return base


def test_export_lists_memory_and_excludes_secrets(tmp_path: Path) -> None:
    base = _base(tmp_path)
    out = tmp_path / "bundle"
    manifest = memory_bundle.export_bundle(base, out)

    paths = sorted(entry["path"] for entry in manifest["files"])
    assert paths == [
        "brain/ceo-memory.json",
        "brain/session-log.md",
        "central_bus/content/tasks/task-abc.json",
        "decisions/ADR-001-demo.md",
    ]
    assert manifest["file_count"] == 4
    assert manifest["excluded"]["excluded name: provider.credentials.json"] == 1
    assert manifest["excluded"]["excluded name: .env.local"] == 1
    assert manifest["excluded"]["excluded suffix: .key"] == 1
    assert manifest["excluded"]["excluded dir: family-vault"] == 1
    assert manifest["excluded"]["excluded dir: __pycache__"] == 1
    on_disk = (out / "manifest.json").read_text(encoding="utf-8")
    assert "sk-secret" not in on_disk
    assert not (out / "brain" / "provider.credentials.json").exists()


def test_export_refuses_a_non_empty_output(tmp_path: Path) -> None:
    base = _base(tmp_path)
    out = tmp_path / "bundle"
    out.mkdir()
    (out / "keep.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        memory_bundle.export_bundle(base, out)


def test_plan_import_is_a_dry_run(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    memory_bundle.export_bundle(base, bundle)
    target = tmp_path / "target"
    target.mkdir()

    plan = memory_bundle.plan_import(bundle, target)

    assert plan["counts"] == {"new": 4, "changed": 0, "identical": 0}
    assert not any(target.iterdir())


def test_apply_import_backs_up_before_overwrite(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    memory_bundle.export_bundle(base, bundle)
    target = tmp_path / "target"
    (target / "brain").mkdir(parents=True)
    old = target / "brain" / "ceo-memory.json"
    old.write_text('{"old": true}', encoding="utf-8")

    result = memory_bundle.apply_import(bundle, target)

    assert result["written"] == 4
    assert result["backed_up"] == 1
    assert old.read_text(encoding="utf-8") == '{"sessions": []}'
    backup = Path(result["backup_dir"]) / "brain" / "ceo-memory.json"
    assert backup.read_text(encoding="utf-8") == '{"old": true}'


def test_round_trip_is_byte_identical(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    memory_bundle.export_bundle(base, bundle)
    target = tmp_path / "target"
    target.mkdir()

    memory_bundle.apply_import(bundle, target)

    for relative in (
        "brain/ceo-memory.json",
        "brain/session-log.md",
        "decisions/ADR-001-demo.md",
        "central_bus/content/tasks/task-abc.json",
    ):
        assert (target / relative).read_bytes() == (base / relative).read_bytes(), (
            relative
        )
    # second import: everything identical, nothing rewritten
    again = memory_bundle.apply_import(bundle, target)
    assert again["written"] == 0
    assert again["backed_up"] == 0


def test_tampered_bundle_is_refused_before_writing(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    memory_bundle.export_bundle(base, bundle)
    victim = bundle / "brain" / "ceo-memory.json"
    victim.write_text('{"tampered": true}', encoding="utf-8")
    target = tmp_path / "target"
    target.mkdir()

    with pytest.raises(ValueError, match="sha256 mismatch"):
        memory_bundle.plan_import(bundle, target)
    with pytest.raises(ValueError, match="sha256 mismatch"):
        memory_bundle.apply_import(bundle, target)
    assert not any(target.iterdir())


def test_manifest_path_traversal_is_refused(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    manifest = memory_bundle.export_bundle(base, bundle)
    manifest["files"][0]["path"] = "../../evil.txt"
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValueError, match="unsafe path"):
        memory_bundle.read_manifest(bundle)


def test_unsupported_schema_version_is_refused(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "bundle"
    manifest = memory_bundle.export_bundle(base, bundle)
    manifest["schema_version"] = 99
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValueError, match="unsupported schema_version"):
        memory_bundle.read_manifest(bundle)


def test_symlink_is_skipped(tmp_path: Path) -> None:
    base = _base(tmp_path)
    target = base / "brain" / "real.md"
    target.write_text("real", encoding="utf-8")
    link = base / "brain" / "link.md"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported here")
    manifest = memory_bundle.export_bundle(base, tmp_path / "bundle")
    assert "brain/link.md" not in [entry["path"] for entry in manifest["files"]]
    assert manifest["excluded"]["symlink"] == 1


def test_cli_export_then_import(tmp_path: Path) -> None:
    base = _base(tmp_path)
    bundle = tmp_path / "cli-bundle"
    target = tmp_path / "cli-target"
    target.mkdir()

    assert (
        cli.memory_command(["export", "--from", str(base), "--out", str(bundle)]) == 0
    )
    assert cli.memory_command(["import", str(bundle), "--into", str(target)]) == 0
    assert not any(target.iterdir())  # dry run
    assert (
        cli.memory_command(["import", str(bundle), "--into", str(target), "--apply"])
        == 0
    )
    assert (target / "brain" / "ceo-memory.json").is_file()


def test_cli_import_of_a_bad_bundle_exits_2(tmp_path: Path) -> None:
    bundle = tmp_path / "bad"
    bundle.mkdir()
    (bundle / "manifest.json").write_text('{"kind": "nope"}', encoding="utf-8")
    assert cli.memory_command(["import", str(bundle), "--into", str(tmp_path)]) == 2

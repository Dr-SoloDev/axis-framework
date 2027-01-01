"""E6 — evidence bundle: complete, verifiable, fail-closed.

The bundle is built from a **real task created by the CLI** (not a fixture),
then verified twice: intact (exit 0) and after a one-byte change (exit 1).
A task without an artifact must be refused — no empty/placeholder bundle.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from solocorp_app import evidence as evidence_module
from solocorp_app.cli import draft_command, evidence_command
from solocorp_app.evidence import (
    CODE_ARTIFACT_CHANGED,
    CODE_NO_ARTIFACT,
    CODE_OUT_NOT_EMPTY,
    EvidenceError,
    build_bundle,
)
from axis_mcp.task_tracking import TaskTracker

EXPECTED = {"MANIFEST.md", "SHA256SUMS", "task.json", "usage.json", "verify.sh"}


def _enable_content_creator() -> None:
    """Do the operator step the MCP hub does: enable Content Creator once.

    ``content-creator`` ships disabled in the Default module set (Owner
    product policy, 2026-12-08), so a real draft requires enabling it first —
    the same one-click a person makes at Modules → MCP hub. This is not a
    production bypass; it mirrors the documented outsider flow.
    """

    from axis_mcp.module_registry import ModuleRegistry

    ModuleRegistry().update("content-creator", "enabled")


def _real_task(tmp_path: Path, monkeypatch) -> tuple[str, Path]:
    """Create one task through the CLI (the same path the app uses)."""

    data_root = tmp_path / "data"
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data_root))
    # Keep every runtime root under this test's data dir; never read or write
    # the repo's tracked config/module-registry.json.
    monkeypatch.delenv("SOLOCORP_BUS_ROOT", raising=False)
    monkeypatch.delenv("SOLOCORP_TASKS_ROOT", raising=False)
    _enable_content_creator()
    code = draft_command(
        ["--title", "Evidence proof", "--topic", "bundle", "--audience", "operators"]
    )
    assert code == 0
    tasks = list((data_root / "central_bus" / "content" / "tasks").glob("task-*.json"))
    assert len(tasks) == 1
    record = json.loads(tasks[0].read_text(encoding="utf-8"))
    return record["task_id"], data_root


def test_bundle_has_every_required_file_and_verifies(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, data_root = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"

    summary = build_bundle(task_id, out)

    names = {path.name for path in out.iterdir()}
    assert EXPECTED <= names
    artifact_files = list((out / "artifact").iterdir())
    assert len(artifact_files) == 1
    assert artifact_files[0].name == Path(summary["artifacts"][0]["source"]).name

    manifest = (out / "MANIFEST.md").read_text(encoding="utf-8")
    assert task_id in manifest
    assert "Replay" in manifest
    assert "verify.sh" in manifest
    assert "commit:" in manifest

    task_copy = json.loads((out / "task.json").read_text(encoding="utf-8"))
    assert task_copy["task_id"] == task_id
    assert task_copy["status"] == "completed"
    assert task_copy["artifact_refs"]

    usage = json.loads((out / "usage.json").read_text(encoding="utf-8"))
    assert usage["state"] in ("unconfigured", "configured", "failed")
    assert "estimate" in usage

    sums = (out / "SHA256SUMS").read_text(encoding="utf-8")
    assert "artifact/" in sums
    assert "task.json" in sums
    assert "MANIFEST.md" in sums

    verify = subprocess.run(
        ["bash", str(out / "verify.sh")], capture_output=True, text=True
    )
    assert verify.returncode == 0, verify.stdout + verify.stderr
    assert "OK" in verify.stdout


def test_baked_anchor_used_when_no_git(tmp_path: Path, monkeypatch, capsys) -> None:
    """F10/P0-4: a wheel install has no .git — the baked anchor must show."""
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    fake_commit = "a" * 40
    monkeypatch.setattr(
        evidence_module,
        "_build_anchor",
        lambda anchor_path=None: {
            "source_commit": fake_commit,
            "dirty": False,
            "built_at": "2027-01-01T00:00:00+00:00",
            "placeholder": False,
        },
    )
    out = tmp_path / "bundle-baked"
    # repo_root is a plain tmp dir, not a git checkout.
    summary = build_bundle(task_id, out, repo_root=tmp_path / "nogit")
    assert summary["commit"] == fake_commit
    assert summary["commit_source"] == "baked"
    manifest = (out / "MANIFEST.md").read_text(encoding="utf-8")
    assert f"commit: `{fake_commit}`" in manifest
    assert "commit_source: `baked`" in manifest
    # Tamper behaviour is unchanged: exit 1 after a one-byte change.
    artifact = next((out / "artifact").iterdir())
    with artifact.open("ab") as handle:
        handle.write(b"!")
    verify = subprocess.run(
        ["bash", str(out / "verify.sh")], capture_output=True, text=True
    )
    assert verify.returncode == 1


def test_commit_anchor_falls_back_to_unknown(tmp_path: Path) -> None:
    commit, source = evidence_module._commit_anchor(
        tmp_path, anchor_path=tmp_path / "missing-anchor.json"
    )
    assert (commit, source) == ("unknown", "unknown")


def test_verify_fails_after_one_byte_changes(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    artifact = next((out / "artifact").iterdir())
    with artifact.open("ab") as handle:
        handle.write(b"!")

    verify = subprocess.run(
        ["bash", str(out / "verify.sh")], capture_output=True, text=True
    )
    assert verify.returncode == 1
    assert "FAILED" in (verify.stdout + verify.stderr).upper()


def test_verify_fails_when_manifest_tampered(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    manifest = out / "MANIFEST.md"
    manifest.write_text(
        manifest.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8"
    )

    verify = subprocess.run(
        ["bash", str(out / "verify.sh")], capture_output=True, text=True
    )
    assert verify.returncode == 1


def test_task_without_artifact_is_refused(tmp_path: Path) -> None:
    tracker = TaskTracker(tmp_path / "tasks")
    record = tracker.create(
        dept="content",
        module="content-creator",
        brief="legacy task",
        task_type="content",
        route_reason="test",
    )
    tracker.update_status(record["task_id"], "completed")

    out = tmp_path / "bundle"
    with pytest.raises(EvidenceError) as excinfo:
        build_bundle(record["task_id"], out, tracker=tracker)

    assert excinfo.value.code == CODE_NO_ARTIFACT
    assert not out.exists(), "a refused bundle must not leave a directory behind"


def test_task_with_missing_artifact_file_is_refused(tmp_path: Path) -> None:
    tracker = TaskTracker(tmp_path / "tasks")
    record = tracker.create(
        dept="content", module="content-creator", brief="b", task_type="content"
    )
    missing = tmp_path / "gone.md"
    tracker.update_status(
        record["task_id"],
        "completed",
        artifact_refs=[str(missing)],
        artifacts=[{"path": str(missing), "sha256": "0" * 64, "bytes": 1}],
    )

    with pytest.raises(EvidenceError) as excinfo:
        build_bundle(record["task_id"], tmp_path / "bundle", tracker=tracker)
    assert excinfo.value.code == CODE_NO_ARTIFACT


def test_non_empty_output_directory_is_refused(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    out.mkdir()
    (out / "stale.txt").write_text("old", encoding="utf-8")

    with pytest.raises(EvidenceError) as excinfo:
        build_bundle(task_id, out)
    assert excinfo.value.code == CODE_OUT_NOT_EMPTY


def test_unknown_task_is_refused(tmp_path: Path) -> None:
    with pytest.raises(EvidenceError) as excinfo:
        build_bundle("task-aaaaaaaaaaaa", tmp_path / "bundle")
    assert excinfo.value.code == "EVIDENCE_TASK_NOT_FOUND"


def test_cli_evidence_success_and_failure(tmp_path: Path, monkeypatch, capsys) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()

    out = tmp_path / "bundle"
    assert evidence_command(["--task", task_id, "--out", str(out)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["task_id"] == task_id
    assert payload["commit"]
    assert Path(payload["out"]).is_dir()

    # A task that does not exist is a clean failure, not a traceback.
    assert (
        evidence_command(["--task", "task-bbbbbbbbbbbb", "--out", str(tmp_path / "x")])
        == 1
    )
    captured = capsys.readouterr()
    assert "EVIDENCE_TASK_NOT_FOUND" in captured.err
    assert "Traceback" not in captured.err


def test_changed_artifact_is_refused_before_copying(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """If the source no longer matches the recorded hash, refuse the bundle."""

    task_id, data_root = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    task_files = list(
        (data_root / "central_bus" / "content" / "tasks").glob("task-*.json")
    )
    record = json.loads(task_files[0].read_text(encoding="utf-8"))
    artifact = Path(record["artifacts"][0]["path"])
    with artifact.open("ab") as handle:
        handle.write(b"!")

    out = tmp_path / "bundle"
    with pytest.raises(EvidenceError) as excinfo:
        build_bundle(task_id, out)
    assert excinfo.value.code == CODE_ARTIFACT_CHANGED
    assert not out.exists() or not any(out.iterdir())


# ── S5.1: extra files must be caught ────────────────────────────────────────


def _verify(bundle: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(bundle / "verify.sh")], capture_output=True, text=True
    )


def test_extra_file_in_artifact_is_rejected(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)
    assert _verify(out).returncode == 0

    (out / "artifact" / "evil.txt").write_text("not part of the task", encoding="utf-8")

    result = _verify(out)
    assert result.returncode == 1
    assert "UNEXPECTED_FILE: artifact/evil.txt" in (result.stdout + result.stderr)


def test_extra_file_at_bundle_root_is_rejected(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    (out / "notes.txt").write_text("extra", encoding="utf-8")

    result = _verify(out)
    assert result.returncode == 1
    assert "UNEXPECTED_FILE: notes.txt" in (result.stdout + result.stderr)


def test_deleted_sha256sums_is_rejected(tmp_path: Path, monkeypatch, capsys) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    (out / "SHA256SUMS").unlink()

    assert _verify(out).returncode == 1


def test_edited_task_json_is_rejected(tmp_path: Path, monkeypatch, capsys) -> None:
    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    task = out / "task.json"
    task.write_text(task.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    assert _verify(out).returncode == 1


def test_edited_verify_script_is_rejected(tmp_path: Path, monkeypatch, capsys) -> None:
    """verify.sh hashes itself via the MANIFEST list (a file cannot hash itself)."""

    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    verify = out / "verify.sh"
    verify.write_text(
        verify.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8"
    )

    result = _verify(out)
    assert result.returncode == 1


# ── S5.2: endpoint provenance is recorded, never a credential ───────────────


def _task_with_provider(tmp_path: Path, provider: dict) -> tuple[str, Path]:
    tracker = TaskTracker(tmp_path / "tasks")
    record = tracker.create(
        dept="content", module="content-creator", brief="stub turn", task_type="content"
    )
    artifact = tmp_path / "draft.md"
    artifact.write_text("# draft\n", encoding="utf-8")
    import hashlib

    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    tracker.update_status(
        record["task_id"],
        "completed",
        artifact_refs=[str(artifact)],
        artifacts=[
            {"path": str(artifact), "sha256": digest, "bytes": artifact.stat().st_size}
        ],
        provider=provider,
    )
    return record["task_id"], artifact


def test_stub_bundle_is_labelled_and_has_no_credential(tmp_path: Path) -> None:
    secret = "sk-super-secret-value-should-never-appear"
    provider = {
        "state": "configured",
        "provider": "openai",
        "model": "gpt-4o-mini",
        "base_url": "http://127.0.0.1:8898/v1",
        "provider_mode": "stub",
        "local_stub": True,
        "credential_source": "file",
        "usage": {"total_tokens": 60},
        "estimate": {"formatted": "≈ $0.000482"},
        "error": None,
        # A well-behaved runtime never sends this; include it to prove the
        # bundle drops anything that is not on the allowlist.
        "credential": secret,
        "credential_hint": secret[-4:],
    }
    task_id, _ = _task_with_provider(tmp_path, provider)
    out = tmp_path / "bundle"

    build_bundle(task_id, out, tracker=TaskTracker(tmp_path / "tasks"))

    manifest = (out / "MANIFEST.md").read_text(encoding="utf-8")
    assert "LOCAL STUB provider (no real inference)" in manifest
    assert "provider_mode: `stub`" in manifest
    assert "base_url: `http://127.0.0.1:8898/v1`" in manifest
    assert "credential_source: `file`" in manifest
    assert "not recorded" in manifest

    usage_text = (out / "usage.json").read_text(encoding="utf-8")
    usage = json.loads(usage_text)
    assert usage["provider_mode"] == "stub"
    assert usage["local_stub"] is True
    assert usage["base_url"] == "http://127.0.0.1:8898/v1"
    assert usage["credential_source"] == "file"

    combined = manifest + usage_text
    assert secret not in combined
    assert secret[-4:] not in combined
    assert "credential" not in usage

    assert _verify(out).returncode == 0


def test_real_provider_bundle_has_no_stub_warning(tmp_path: Path) -> None:
    provider = {
        "state": "configured",
        "provider": "openai",
        "model": "gpt-4o-mini",
        "base_url": None,
        "provider_mode": "real",
        "local_stub": False,
        "credential_source": "env",
        "usage": {"total_tokens": 10},
        "estimate": None,
        "error": None,
    }
    task_id, _ = _task_with_provider(tmp_path, provider)
    out = tmp_path / "bundle"

    build_bundle(task_id, out, tracker=TaskTracker(tmp_path / "tasks"))

    manifest = (out / "MANIFEST.md").read_text(encoding="utf-8")
    assert "LOCAL STUB" not in manifest
    assert "provider_mode: `real`" in manifest
    assert _verify(out).returncode == 0


BUNDLE_TEXT_FILES = frozenset(
    {"MANIFEST.md", "SHA256SUMS", "verify.sh", "usage.json", "task.json"}
)


def _assert_bundle_text_is_lf(bundle: Path) -> None:
    """Every non-artifact file must be LF-only; artifacts are copied verbatim.

    Artifacts may be binary (images) or foreign text, so they are exempt — but
    a file that is neither a known text file nor under ``artifact/`` means the
    bundle grew an unexpected file and the check fails loudly.
    """

    for path in sorted(bundle.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(bundle)
        if relative.parts[0] == "artifact":
            continue
        assert relative.as_posix() in BUNDLE_TEXT_FILES, (
            f"unexpected bundle file: {relative}"
        )
        assert b"\r\n" not in path.read_bytes(), f"{relative} contains CRLF"


def test_bundle_text_files_are_lf_only(tmp_path: Path, monkeypatch, capsys) -> None:
    """Windows must not turn the bundle into CRLF files.

    ``Path.write_text`` translates newlines on Windows; a CRLF ``verify.sh``
    fails in bash, a CRLF ``SHA256SUMS`` confuses checksum tools, and a CRLF
    ``task.json`` would make the bundle format OS-dependent. Every text file is
    written with an explicit ``newline="\n"``.
    """

    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    _assert_bundle_text_is_lf(out)
    assert (out / "verify.sh").read_bytes().startswith(b"#!/usr/bin/env bash\n")
    assert b"\r\n" not in (out / "task.json").read_bytes()


def test_lf_checker_catches_a_crlf_task_json(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Negative control: the LF checker must actually fail on a CRLF file."""

    task_id, _ = _real_task(tmp_path, monkeypatch)
    capsys.readouterr()
    out = tmp_path / "bundle"
    build_bundle(task_id, out)

    task_path = out / "task.json"
    task_path.write_bytes(task_path.read_bytes().replace(b"\n", b"\r\n"))

    with pytest.raises(AssertionError, match="task.json contains CRLF"):
        _assert_bundle_text_is_lf(out)

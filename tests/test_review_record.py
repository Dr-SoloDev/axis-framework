"""Tests for review-record v1 schema/validator (P4-1: AC-8, AC-10).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).
Hermetic: tmp_path record files, subprocess CLI, no network, no skips.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "sdlc-transition.py"
INTENT = "INT-20261215-97"
HEAD = "a" * 40


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run(args: list[str], *, env: dict | None = None):
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    if env:
        e.update(env)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=e,
        timeout=60,
    )


def _valid_record(intent_dir: Path, *, intent: str = INTENT, gate: str = "G5") -> dict:
    green = intent_dir / "logs" / "green.log"
    if not green.exists():
        _write(green, "green log\n")
    return {
        "schema_version": 1,
        "intent": intent,
        "gate": gate,
        "verifier": {"id": "qa", "role": "qa"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": HEAD,
        "spec_version": "v0.2",
        "checked_at": "2026-12-15T04:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 0, "items": []},
        "artifacts": [{"path": "logs/green.log", "sha256": _sha_file(green)}],
    }


def _write_record(
    tmp_path: Path, rec: dict, name: str = "g5-qa-verdict-2026-12-15.json"
):
    intent_dir = tmp_path / INTENT
    intent_dir.mkdir(parents=True, exist_ok=True)
    _write(intent_dir / "spec.md", f"> **Spec version:** v0.2\n")
    path = intent_dir / "records" / name
    _write(path, json.dumps(rec))
    return path


class TestRecordSchema:
    def test_valid_record_passes(self, tmp_path: Path) -> None:
        intent_dir = tmp_path / INTENT
        path = _write_record(tmp_path, _valid_record(intent_dir))
        proc = _run(["validate-record", "--file", str(path)])
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = json.loads(proc.stdout)
        assert out["ok"] is True

    @pytest.mark.parametrize(
        "mutate",
        [
            "missing_field",
            "bad_verdict",
            "bad_head_sha",
            "uppercase_head_sha",
            "unknown_verifier_role",
            "unknown_maker_role",
            "verifier_eq_maker",
            "blocking_not_int",
            "non_blocking_not_int",
            "artifact_sha_mismatch",
            "bad_checked_at",
            "bad_spec_version",
            "unknown_field",
        ],
    )
    def test_invalid_record_rejected(self, mutate: str, tmp_path: Path) -> None:
        intent_dir = tmp_path / INTENT
        rec = _valid_record(intent_dir)
        if mutate == "missing_field":
            rec.pop("intent")
        elif mutate == "bad_verdict":
            rec["verdict"] = "ok"
        elif mutate == "bad_head_sha":
            rec["head_sha"] = "abc123"
        elif mutate == "uppercase_head_sha":
            rec["head_sha"] = "A" * 40
        elif mutate == "unknown_verifier_role":
            rec["verifier"] = {"id": "qa", "role": "wizard"}
        elif mutate == "unknown_maker_role":
            rec["maker"] = {"id": "engineering-changful", "role": "wizard"}
        elif mutate == "verifier_eq_maker":
            rec["verifier"] = {"id": "qa", "role": "qa"}
            rec["maker"] = {"id": "qa", "role": "qa"}
        elif mutate == "blocking_not_int":
            rec["findings"] = {"blocking": "0", "non_blocking": 0, "items": []}
        elif mutate == "non_blocking_not_int":
            rec["findings"] = {"blocking": 0, "non_blocking": "none", "items": []}
        elif mutate == "artifact_sha_mismatch":
            rec["artifacts"][0]["sha256"] = "0" * 64
        elif mutate == "bad_checked_at":
            rec["checked_at"] = "yesterday"
        elif mutate == "bad_spec_version":
            rec["spec_version"] = "v0"
        elif mutate == "unknown_field":
            rec["extra_evil"] = True
        path = _write_record(tmp_path, rec)
        proc = _run(["validate-record", "--file", str(path)])
        assert proc.returncode == 1, (
            f"{mutate}: rc={proc.returncode} {proc.stdout} {proc.stderr}"
        )

    def test_missing_record_file_is_exit_2(self, tmp_path: Path) -> None:
        proc = _run(["validate-record", "--file", str(tmp_path / "nope.json")])
        assert proc.returncode == 2

    def test_bad_json_record_is_exit_2(self, tmp_path: Path) -> None:
        bad = _write(tmp_path / "bad.json", "{not json")
        proc = _run(["validate-record", "--file", str(bad)])
        assert proc.returncode == 2


class TestDocsDeclaration:
    def test_engineering_code_review_declared_not_used(self) -> None:
        for rel in ("docs/runbooks/CTO-MCP.md", "docs/STATUS.md"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            assert "engineering_code_review" in text, rel
            assert "not used" in text.lower(), rel
            assert "review-record" in text, rel


class TestSecurityRecord:
    """AC-11: security record = review-record v1 with verifier.role == cybersec + required fields."""

    def _sec_record(self, intent_dir: Path) -> dict:
        rec = _valid_record(intent_dir)
        rec["verifier"] = {"id": "cybersec-sai", "role": "cybersec"}
        rec["severity_max"] = "low"
        rec["unresolved_high_critical"] = 0
        return rec

    def test_valid_security_record_passes(self, tmp_path: Path) -> None:
        intent_dir = tmp_path / INTENT
        path = _write_record(
            tmp_path, self._sec_record(intent_dir), name="g5-cybersec-2026-12-15.json"
        )
        proc = _run(["validate-record", "--file", str(path)])
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "mutate",
        [
            "missing_severity_max",
            "missing_unresolved",
            "bad_severity_max",
            "negative_unresolved",
            "str_unresolved",
        ],
    )
    def test_invalid_security_record_rejected(self, mutate: str, tmp_path: Path) -> None:
        intent_dir = tmp_path / INTENT
        rec = self._sec_record(intent_dir)
        if mutate == "missing_severity_max":
            rec.pop("severity_max")
        elif mutate == "missing_unresolved":
            rec.pop("unresolved_high_critical")
        elif mutate == "bad_severity_max":
            rec["severity_max"] = "extreme"
        elif mutate == "negative_unresolved":
            rec["unresolved_high_critical"] = -1
        elif mutate == "str_unresolved":
            rec["unresolved_high_critical"] = "0"
        path = _write_record(tmp_path, rec, name="g5-cybersec-2026-12-15.json")
        proc = _run(["validate-record", "--file", str(path)])
        assert proc.returncode == 1, f"{mutate}: {proc.stdout} {proc.stderr}"

"""Tests for scripts/sdlc-transition.py — gate-attempts.jsonl schema v1 (P4-6).

INT-20261215-02 · spec v0.2 (approved 2026-12-15) — AC-4, AC-6, AC-7.
Hermetic: tmp_path intent dirs, subprocess CLI, no network, no skips.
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
INTENT = "INT-20261215-98"
HEAD = "a" * 40
SCRIPT_SHA = "b" * 64


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path: Path, obj) -> Path:
    return _write(path, json.dumps(obj))


def _run(args: list[str], *, stdin: str | None = None, env: dict | None = None):
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    if env:
        e.update(env)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        env=e,
        timeout=60,
    )


GATE_SPECS = {
    "G0": ("idea", "intent", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
    "G1": ("intent", "spec", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
    "G2": (
        "spec",
        "plan",
        ("product-produck", "product"),
        [("architect-songsak", "cto"), ("cybersec-sai", "cybersec")],
    ),
    "G3": (
        "plan",
        "build",
        ("engineering-changful", "engineering"),
        [("product-produck", "product"), ("architect-songsak", "cto")],
    ),
    "G4": (
        "build",
        "test",
        ("engineering-changful", "engineering"),
        [("qa", "qa")],
    ),
}


def _make_intent(tmp_path: Path, intent: str = INTENT) -> Path:
    d = tmp_path / intent
    d.mkdir(parents=True, exist_ok=True)
    _write(
        d / "spec.md",
        f"# spec\n\n> **Intent:** {intent} · **Spec version:** v0.2 · **Status:** approved\n",
    )
    _write(d / "logs" / "red.log", "red log\n")
    _write(d / "logs" / "facts.json", json.dumps({"pr": 230}))
    _write(d / "logs" / "assessment.json", json.dumps({"result": "blocked"}))
    _write(d / "records" / "qa-verdict.md", "qa verdict\n")
    lines = []
    g0_sha = _sha_file(d / "logs" / "red.log")
    for i, gate in enumerate(("G0", "G1", "G2", "G3", "G4")):
        frm, to, actor, checkers = GATE_SPECS[gate]
        ts = f"2026-01-01T00:00:{i:02d}Z"
        e = {
            "schema_version": 1,
            "ts": ts,
            "recorded_at": ts,
            "intent": intent,
            "gate": gate,
            "from": frm,
            "to": to,
            "verdict": "pass",
            "actor": {"id": actor[0], "role": actor[1], "record": None},
            "checker": [{"id": c, "role": r, "record": None} for c, r in checkers],
            "security_record": None,
            "artifacts": [{"path": "logs/red.log", "sha256": g0_sha}],
            "refs": {
                "pr": None,
                "head": HEAD if gate in ("G3", "G4", "G5", "G6") else None,
                "ci_run": None,
            },
            "approval": None,
            "automation": None,
            "recorded_by": "manual-bootstrap",
            "prior_attempts": [],
            "supersedes": None,
        }
        lines.append(json.dumps(e, ensure_ascii=False))
    _write(d / "transitions.jsonl", "\n".join(lines) + "\n")
    return d


def _attempt(
    d: Path, n: int = 1, verdict: str = "blocked", intent: str = INTENT
) -> dict:
    facts = d / "logs" / "facts.json"
    assessment = d / "logs" / "assessment.json"
    qa_rec = d / "records" / "qa-verdict.md"
    artifact = d / "logs" / "red.log"
    return {
        "schema_version": 1,
        "attempt_id": f"{intent}-G5-{n}",
        "ts": "2026-01-02T00:00:00Z",
        "intent": intent,
        "gate": "G5",
        "from": "test",
        "to": "review",
        "verdict": verdict,
        "findings": [
            {
                "code": "C7_SELF_APPROVAL",
                "severity": "blocking",
                "blocking": True,
                "detail": "checker.id == actor.id",
                "evidence_ref": "logs/assessment.json",
            }
        ],
        "inputs": {
            "facts": {"path": "logs/facts.json", "sha256": _sha_file(facts)},
            "head_sha": HEAD,
            "pr": 230,
        },
        "assessment_report": {
            "path": "logs/assessment.json",
            "sha256": _sha_file(assessment),
        },
        "automation": {
            "name": "sdlc-gate-g5",
            "version": "0.1.0",
            "script_sha256": SCRIPT_SHA,
            "invoked_by": "qa",
        },
        "actor": {"id": "engineering-changful", "role": "engineering", "record": None},
        "checker": [
            {
                "id": "qa",
                "role": "qa",
                "record": {
                    "path": "records/qa-verdict.md",
                    "sha256": _sha_file(qa_rec),
                },
            }
        ],
        "artifacts": [{"path": "logs/red.log", "sha256": _sha_file(artifact)}],
    }


def _append_attempt(d: Path, entry: dict):
    return _run(
        ["append-attempt", "--intent-dir", str(d), "--entry", "-"],
        stdin=json.dumps(entry),
    )


def _append_transition(d: Path, entry: dict):
    return _run(
        ["append", "--intent-dir", str(d), "--entry", "-"], stdin=json.dumps(entry)
    )


def _attempts_file(d: Path) -> Path:
    return d / "automation" / "gate-attempts.jsonl"


def _write_attempts_raw(d: Path, entries: list[dict]) -> None:
    _write(_attempts_file(d), "\n".join(json.dumps(e) for e in entries) + "\n")


class TestAppendAttempt:
    def test_appends_attempt_and_leaves_transitions_untouched(
        self, tmp_path: Path
    ) -> None:
        d = _make_intent(tmp_path)
        before = (d / "transitions.jsonl").read_bytes()
        entry = _attempt(d, 1, "blocked")
        entry["checker"][0]["id"] = "qa-team"  # alias should resolve to canonical

        proc = _append_attempt(d, entry)

        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert (d / "transitions.jsonl").read_bytes() == before
        af = _attempts_file(d)
        assert af.is_file()
        lines = af.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1
        stored = json.loads(lines[0])
        assert stored["attempt_id"] == f"{INTENT}-G5-1"
        assert stored["recorded_at"] >= stored["ts"]
        assert stored["checker"][0]["id"] == "qa"

        val = _run(["validate-attempts", "--intent-dir", str(d)])
        assert val.returncode == 0, val.stdout + val.stderr

    def test_validate_with_attempts_and_no_pass_ok(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "fail")).returncode == 0
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 0, proc.stdout + proc.stderr


class TestAttemptId:
    def test_duplicate_attempt_id_rejected(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        before = _attempts_file(d).read_bytes()
        entry = _attempt(d, 1, "error")
        proc = _append_attempt(d, entry)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert _attempts_file(d).read_bytes() == before

    def test_non_sequential_attempt_id_rejected(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        before = _attempts_file(d).read_bytes()
        proc = _append_attempt(d, _attempt(d, 3, "blocked"))
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert _attempts_file(d).read_bytes() == before

    def test_duplicate_invocation_creates_next_attempt_not_dedup(
        self, tmp_path: Path
    ) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        proc = _append_attempt(d, _attempt(d, 2, "blocked"))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        lines = _attempts_file(d).read_text(encoding="utf-8").splitlines()
        assert [json.loads(line)["attempt_id"] for line in lines] == [
            f"{INTENT}-G5-1",
            f"{INTENT}-G5-2",
        ]

    def test_bad_attempt_id_format_rejected(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        entry = _attempt(d, 1, "blocked")
        entry["attempt_id"] = f"{INTENT}-G5-x"
        proc = _append_attempt(d, entry)
        assert proc.returncode == 1


class TestValidateAttempts:
    def test_valid_attempts_file_passes(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        assert _append_attempt(d, _attempt(d, 2, "fail")).returncode == 0
        proc = _run(["validate-attempts", "--intent-dir", str(d)])
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "bad",
        [
            "missing_field",
            "sha_mismatch",
            "verdict_pass",
            "unknown_identity",
            "role_mismatch",
            "gate_mismatch",
            "duplicate_id",
            "non_sequential",
        ],
    )
    def test_invalid_attempts_file_rejected(self, bad: str, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        good = _attempt(d, 1, "blocked")
        entries = [good]
        if bad == "missing_field":
            bad_e = _attempt(d, 1, "blocked")
            bad_e.pop("findings")
            entries = [bad_e]
        elif bad == "sha_mismatch":
            bad_e = _attempt(d, 1, "blocked")
            bad_e["assessment_report"]["sha256"] = "0" * 64
            entries = [bad_e]
        elif bad == "verdict_pass":
            entries = [_attempt(d, 1, "pass")]
        elif bad == "unknown_identity":
            bad_e = _attempt(d, 1, "blocked")
            bad_e["actor"]["id"] = "nobody-unknown"
            entries = [bad_e]
        elif bad == "role_mismatch":
            bad_e = _attempt(d, 1, "blocked")
            bad_e["actor"]["role"] = "qa"
            entries = [bad_e]
        elif bad == "gate_mismatch":
            bad_e = _attempt(d, 1, "blocked")
            bad_e["from"] = "build"
            entries = [bad_e]
        elif bad == "duplicate_id":
            second = _attempt(d, 1, "fail")
            entries = [good, second]
        elif bad == "non_sequential":
            entries = [_attempt(d, 2, "blocked")]
        _write_attempts_raw(d, entries)
        proc = _run(["validate-attempts", "--intent-dir", str(d)])
        assert proc.returncode == 1, f"{bad}: {proc.stdout} {proc.stderr}"

    def test_missing_attempts_file_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        proc = _run(["validate-attempts", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_corrupt_attempts_file_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _write(_attempts_file(d), "{not json}\n")
        proc = _run(["validate-attempts", "--intent-dir", str(d)])
        assert proc.returncode == 2


class TestCrossLink:
    def _pass_entry_with_attempt(self, d: Path, attempt_sha: str, log_sha: str) -> dict:
        qa_rec = {
            "schema_version": 1,
            "intent": INTENT,
            "gate": "G5",
            "verifier": {"id": "qa", "role": "qa"},
            "maker": {"id": "engineering-changful", "role": "engineering"},
            "verdict": "pass",
            "head_sha": HEAD,
            "spec_version": "v0.2",
            "checked_at": "2026-12-15T04:00:00Z",
            "findings": {"blocking": 0, "non_blocking": 0, "items": []},
            "artifacts": [],
        }
        qa_path = _write_json(d / "records" / "g5-qa-verdict.json", qa_rec)
        sec_rec = dict(qa_rec)
        sec_rec["verifier"] = {"id": "cybersec-sai", "role": "cybersec"}
        sec_rec["severity_max"] = "low"
        sec_rec["unresolved_high_critical"] = 0
        sec_path = _write_json(d / "records" / "g5-cybersec.json", sec_rec)
        build_note = _write(d / "records" / "build-note.md", "note\n")
        return {
            "schema_version": 1,
            "ts": "2026-01-03T00:00:00Z",
            "intent": INTENT,
            "gate": "G5",
            "from": "test",
            "to": "review",
            "verdict": "pass",
            "actor": {
                "id": "engineering-changful",
                "role": "engineering",
                "record": {
                    "path": "records/build-note.md",
                    "sha256": _sha_file(build_note),
                },
            },
            "checker": [
                {
                    "id": "qa",
                    "role": "qa",
                    "record": {
                        "path": "records/g5-qa-verdict.json",
                        "sha256": _sha_file(qa_path),
                    },
                }
            ],
            "security_record": {
                "path": "records/g5-cybersec.json",
                "sha256": _sha_file(sec_path),
            },
            "artifacts": [
                {"path": "logs/red.log", "sha256": _sha_file(d / "logs" / "red.log")}
            ],
            "refs": {"pr": 230, "head": HEAD, "ci_run": 0},
            "approval": None,
            "automation": {
                "name": "sdlc-gate-g5",
                "version": "0.1.0",
                "script_sha256": SCRIPT_SHA,
                "invoked_by": "qa",
                "attempts_log_sha256": log_sha,
            },
            "recorded_by": "writer",
            "prior_attempts": [
                {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": attempt_sha}
            ],
            "supersedes": None,
        }

    def test_valid_cross_link_accepted(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        af = _attempts_file(d)
        attempt_sha = _sha_bytes(
            af.read_text(encoding="utf-8").splitlines()[0].encode("utf-8")
        )
        log_sha = _sha_file(af)
        entry = self._pass_entry_with_attempt(d, attempt_sha, log_sha)
        proc = _append_transition(d, entry)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        val = _run(["validate", "--intent-dir", str(d)])
        assert val.returncode == 0, val.stdout + val.stderr

    @pytest.mark.parametrize(
        "bad", ["wrong_entry_sha", "missing_attempt", "wrong_log_sha"]
    )
    def test_invalid_cross_link_rejected(self, bad: str, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        af = _attempts_file(d)
        attempt_sha = _sha_bytes(
            af.read_text(encoding="utf-8").splitlines()[0].encode("utf-8")
        )
        log_sha = _sha_file(af)
        if bad == "wrong_entry_sha":
            entry = self._pass_entry_with_attempt(d, "e" * 64, log_sha)
        elif bad == "missing_attempt":
            entry = self._pass_entry_with_attempt(d, attempt_sha, log_sha)
            entry["prior_attempts"] = [
                {"attempt_id": f"{INTENT}-G5-9", "entry_sha256": attempt_sha}
            ]
        else:
            entry = self._pass_entry_with_attempt(d, attempt_sha, "f" * 64)
        before = (d / "transitions.jsonl").read_bytes()
        proc = _append_transition(d, entry)
        assert proc.returncode == 1, f"{bad}: {proc.stdout} {proc.stderr}"
        assert (d / "transitions.jsonl").read_bytes() == before


class TestFailClosed:
    def test_validate_referenced_attempts_log_missing_is_exit_2(
        self, tmp_path: Path
    ) -> None:
        d = _make_intent(tmp_path)
        assert _append_attempt(d, _attempt(d, 1, "blocked")).returncode == 0
        af = _attempts_file(d)
        attempt_sha = _sha_bytes(
            af.read_text(encoding="utf-8").splitlines()[0].encode("utf-8")
        )
        log_sha = _sha_file(af)
        entry = TestCrossLink()._pass_entry_with_attempt(d, attempt_sha, log_sha)
        assert _append_transition(d, entry).returncode == 0
        af.unlink()
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_append_attempt_rejects_bad_entry_json_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        proc = _run(
            ["append-attempt", "--intent-dir", str(d), "--entry", "-"],
            stdin="{not json",
        )
        assert proc.returncode == 2

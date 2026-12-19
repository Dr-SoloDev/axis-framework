"""Hook tests for scripts/sdlc-gate.py g5 — N=1 G5 (test -> review) gate.

INT-20261215-03 · spec v0.1 (approved 2026-12-15) · PHASE4-PLAN-v0.2 §3.2–3.4.

Hermetic: tmp git repo + tmp intent dir fixtures + subprocess CLI.
No network, no skips, no xfail.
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
GATE = REPO_ROOT / "scripts" / "sdlc-gate.py"
WRITER = REPO_ROOT / "scripts" / "sdlc-transition.py"
IDENTITIES = REPO_ROOT / "config" / "sdlc-identities.json"

INTENT = "INT-20261215-97"
SPEC_VERSION = "v0.1"
APP_ID = 15368
G5_CHECKS = [
    "Tests + Coverage Gate",
    "Config Lint (skills / agents / permissions)",
    "App smoke (ubuntu-latest)",
    "CodeQL",
]
REQUIRED_EVIDENCE = [
    "spec.md",
    "plan.md",
    "SHA256SUMS.txt",
    "qa_verdict_record",
    "security_record",
    "red_log",
    "green_log",
    "ci_facts",
    "pr_commit_ref",
]
QA_RECORD_REL = "records/g5-qa-verdict-2026-12-15.json"
SEC_RECORD_REL = "records/g5-security-record-2026-12-15.json"
FACTS_REL = "automation/g5-facts-2026-12-15T060500Z.json"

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


# ── helpers ─────────────────────────────────────────────────────────────


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(Path(path).read_bytes())


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path: Path, obj) -> Path:
    return _write(path, json.dumps(obj))


def _env(extra: dict | None = None) -> dict:
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    if extra:
        e.update(extra)
    return e


def _git(repo: Path, *args: str, check: bool = False):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=check,
        timeout=30,
        env=_env(
            {
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            }
        ),
    )


def _make_git_repo(tmp_path: Path):
    """Tiny repo with red <= green <= head ancestry + locked-tests manifest."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main", check=True)
    _write(
        repo / "tests" / "locked-tests.txt",
        "tests/test_qa_signoff_gate_floor.py::test_floor_matches_ci_and_deploy_wrapper "
        "| owner=cto-qa | date=2026-12-15 | reason=fixture locked test\n",
    )
    _write(repo / "README.md", "red commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "red", check=True)
    red = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    _write(repo / "green.txt", "green commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "green", check=True)
    green = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    _write(repo / "head.txt", "head commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "head", check=True)
    head = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    return repo, red, green, head


def _make_manifest(
    tmp_path: Path,
    *,
    gate_sha: str | None = None,
    writer_sha: str | None = None,
    include_gate: bool = True,
    include_writer: bool = True,
    name: str = "rehearsal-manifest.json",
) -> Path:
    entries = []
    if include_gate:
        entries.append(
            {
                "id": "sdlc-gate",
                "script": "scripts/sdlc-gate.py",
                "sha256": gate_sha if gate_sha is not None else _sha_file(GATE),
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/G5/hook-tests/",
            }
        )
    if include_writer:
        entries.append(
            {
                "id": "sdlc-transition",
                "script": "scripts/sdlc-transition.py",
                "sha256": writer_sha if writer_sha is not None else _sha_file(WRITER),
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/p4-6-writer/hook-tests/",
            }
        )
    path = tmp_path / name
    _write_json(path, {"schema_version": 1, "routes": [], "automation": entries})
    return path


def _make_config(
    tmp_path: Path,
    manifest_path: Path,
    *,
    enabled=True,
    required_checks=None,
    required_evidence=None,
    gate_roles=None,
    name: str = "sdlc-loop.json",
) -> Path:
    real_cfg = json.loads(
        (REPO_ROOT / "config" / "sdlc-loop.json").read_text(encoding="utf-8")
    )
    gates = {
        g: {"enabled": False}
        for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8")
    }
    gates["G5"] = {
        "enabled": enabled,
        "required_checks": list(
            required_checks if required_checks is not None else G5_CHECKS
        ),
        "required_evidence": list(
            required_evidence if required_evidence is not None else REQUIRED_EVIDENCE
        ),
    }
    cfg = {
        "schema_version": 1,
        "identities_file": str(IDENTITIES),
        "rehearsal_manifest": str(manifest_path),
        "security": {"required_gates": ["G5", "G6"]},
        "gates": gates,
        "gate_roles": gate_roles if gate_roles is not None else real_cfg["gate_roles"],
    }
    path = tmp_path / name
    _write_json(path, cfg)
    return path


def _default_facts(head: str) -> dict:
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G5",
        "collected_by": "qa",
        "command": "gh pr view 231 --json state,baseRefName,headRefOid,labels,files && gh api repos/Dr-SoloDev/axis-framework/commits/<head>/check-runs",
        "timestamp": "2026-12-15T06:05:00Z",
        "pr": 231,
        "head_sha": head,
        "state": "open",
        "base_ref": "main",
        "labels": [],
        "changed_files": ["scripts/sdlc-gate.py", "tests/test_sdlc_gate_g5.py"],
        "ci_run": 49490000001,
        "checks": [
            {"name": name, "conclusion": "success", "app_id": APP_ID}
            for name in G5_CHECKS
        ],
        "branch_protection": {
            "base_ref": "main",
            "required_checks": [
                {"context": name, "app_id": APP_ID} for name in G5_CHECKS
            ],
        },
    }


def _base_qa_record(d: Path, red: str, green: str, head: str) -> dict:
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G5",
        "verifier": {"id": "qa", "role": "qa"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-15T06:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 0, "items": []},
        "artifacts": [
            {
                "path": "logs/g5-green.log",
                "sha256": _sha_file(d / "logs" / "g5-green.log"),
            }
        ],
        "red": {
            "commit": red,
            "command": ".venv/bin/python3 -m pytest tests/test_sdlc_gate_g5.py -q",
            "log": {
                "path": "logs/g5-red.log",
                "sha256": _sha_file(d / "logs" / "g5-red.log"),
            },
            "exit_code": 1,
        },
        "green": {
            "commit": green,
            "log": {
                "path": "logs/g5-green.log",
                "sha256": _sha_file(d / "logs" / "g5-green.log"),
            },
            "exit_code": 0,
        },
    }


def _base_security_record(d: Path, head: str) -> dict:
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G5",
        "verifier": {"id": "cybersec-sai", "role": "cybersec"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-15T06:02:00Z",
        "severity_max": "low",
        "unresolved_high_critical": 0,
        "findings": {"blocking": 0, "non_blocking": 1, "items": []},
        "artifacts": [],
    }


def _rebuild_sums(fx: dict) -> None:
    d = fx["d"]
    entries: list[tuple[str, str]] = []
    for rel in ("spec.md", "plan.md"):
        p = d / rel
        if p.is_file():
            entries.append((rel, _sha_file(p)))
    for pattern in ("g5-qa-verdict*.json", "g5-security*.json"):
        for p in sorted((d / "records").glob(pattern)):
            entries.append((p.relative_to(d).as_posix(), _sha_file(p)))
    for rel in ("logs/g5-red.log", "logs/g5-green.log"):
        p = d / rel
        if p.is_file():
            entries.append((rel, _sha_file(p)))
    facts_rel = fx["facts_path"].relative_to(d).as_posix()
    if fx["facts_path"].is_file():
        entries.append((facts_rel, _sha_file(fx["facts_path"])))
    lines = [f"{sha}  {rel}" for rel, sha in entries]
    _write(d / "SHA256SUMS.txt", "\n".join(lines) + "\n")


def _make_fixture(tmp_path: Path) -> dict:
    repo, red, green, head = _make_git_repo(tmp_path)
    d = tmp_path / INTENT
    d.mkdir()
    _write(
        d / "spec.md",
        f"# spec\n\n> **Intent:** {INTENT} · **Spec version:** {SPEC_VERSION} · **Status:** approved\n",
    )
    _write(d / "plan.md", "# plan\n")
    _write(d / "logs" / "g5-red.log", "RED: failing test\nexit=1\n")
    _write(d / "logs" / "g5-green.log", "GREEN: tests pass\nexit=0\n")

    lines = []
    for i, gate in enumerate(("G0", "G1", "G2", "G3", "G4")):
        frm, to, actor, checkers = GATE_SPECS[gate]
        ts = f"2026-01-01T00:00:{i:02d}Z"
        lines.append(
            json.dumps(
                {
                    "schema_version": 1,
                    "ts": ts,
                    "recorded_at": ts,
                    "intent": INTENT,
                    "gate": gate,
                    "from": frm,
                    "to": to,
                    "verdict": "pass",
                    "actor": {"id": actor[0], "role": actor[1], "record": None},
                    "checker": [
                        {"id": cid, "role": crole, "record": None}
                        for cid, crole in checkers
                    ],
                    "security_record": None,
                    "artifacts": [
                        {"path": "plan.md", "sha256": _sha_file(d / "plan.md")}
                    ],
                    "refs": {
                        "pr": None,
                        "head": head if gate in ("G3", "G4", "G5", "G6") else None,
                        "ci_run": None,
                    },
                    "approval": None,
                    "automation": None,
                    "recorded_by": "manual-bootstrap",
                    "prior_attempts": [],
                    "supersedes": None,
                }
            )
        )
    _write(d / "transitions.jsonl", "\n".join(lines) + "\n")

    qa_rec = _base_qa_record(d, red, green, head)
    qa_path = _write_json(d / QA_RECORD_REL, qa_rec)
    sec_rec = _base_security_record(d, head)
    sec_path = _write_json(d / SEC_RECORD_REL, sec_rec)
    facts = _default_facts(head)
    facts_path = _write_json(d / FACTS_REL, facts)
    manifest = _make_manifest(tmp_path)
    config = _make_config(tmp_path, manifest)

    fx = {
        "tmp": tmp_path,
        "repo": repo,
        "red": red,
        "green": green,
        "head": head,
        "d": d,
        "qa_path": qa_path,
        "sec_path": sec_path,
        "facts_path": facts_path,
        "config": config,
        "manifest": manifest,
        "qa_rec": qa_rec,
        "sec_rec": sec_rec,
        "facts": facts,
    }
    _rebuild_sums(fx)
    return fx


def _mutate_json(path: Path, fn) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    fn(obj)
    _write_json(path, obj)


def _mutate_qa(fx: dict, fn) -> None:
    _mutate_json(fx["qa_path"], fn)
    _rebuild_sums(fx)


def _mutate_sec(fx: dict, fn) -> None:
    _mutate_json(fx["sec_path"], fn)
    _rebuild_sums(fx)


def _mutate_facts(fx: dict, fn) -> None:
    _mutate_json(fx["facts_path"], fn)
    _rebuild_sums(fx)


def _restore_qa(fx: dict) -> None:
    _write_json(fx["qa_path"], fx["qa_rec"])
    _rebuild_sums(fx)


def _run_gate(
    fx: dict,
    *extra: str,
    mode: str | None = "--dry-run",
    facts_path: Path | None = None,
    config_path: Path | None = None,
    head: str | None = None,
    pr: int | None = None,
    env: dict | None = None,
):
    args = [
        sys.executable,
        str(GATE),
        "g5",
        "--config",
        str(config_path if config_path is not None else fx["config"]),
        "--intent-dir",
        str(fx["d"]),
        "--facts",
        str(facts_path if facts_path is not None else fx["facts_path"]),
        "--head",
        head if head is not None else fx["head"],
        "--repo-root",
        str(fx["repo"]),
        "--invoked-by",
        "qa",
    ]
    if pr is not None:
        args += ["--pr", str(pr)]
    if mode:
        args.append(mode)
    args.extend(extra)
    return subprocess.run(
        args,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(env),
    )


def _out(proc) -> dict:
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    assert lines, f"no stdout; stderr={proc.stderr}"
    return json.loads(lines[-1])


def _codes(proc) -> set[str]:
    out = _out(proc)
    return {f.get("code", "") for f in out.get("findings", [])}


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def _validation(d: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(WRITER), "validate", "--intent-dir", str(d)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(),
    )


def _validate_attempts(d: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(WRITER), "validate-attempts", "--intent-dir", str(d)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(),
    )


def _validate_record(file_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(WRITER), "validate-record", "--file", str(file_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(),
    )


def _append_transition(fx: dict, entry: dict):
    return subprocess.run(
        [
            sys.executable,
            str(WRITER),
            "--config",
            str(fx["config"]),
            "append",
            "--intent-dir",
            str(fx["d"]),
            "--entry",
            "-",
        ],
        cwd=REPO_ROOT,
        input=json.dumps(entry),
        capture_output=True,
        text=True,
        timeout=60,
        env=_env(),
    )


def _waiver(fx: dict, **overrides) -> dict:
    ref = _write(fx["d"] / "records" / "waiver-owner-2026-12-15.md", "owner waiver\n")
    _rebuild_sums(fx)
    w = {
        "type": "waiver",
        "approver": "owner-dr-solodev",
        "reason": "accepted risk by Owner",
        "expires_at": "2099-12-31",
        "scope": "G5 security veto",
        "ref": {
            "path": "records/waiver-owner-2026-12-15.md",
            "sha256": _sha_file(ref),
        },
    }
    w.update(overrides)
    return w


def _write_waiver(tmp_path: Path, waiver: dict) -> Path:
    return _write_json(tmp_path / "waiver.json", waiver)


class TestHappyPath:
    def test_default_mode_is_dry_run_and_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode=None)

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["mode"] == "dry_run"
        assert out["findings"] == []
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g5-assessment-*.json")) == []

    def test_apply_appends_valid_transition_and_assessment(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = _lines(fx["d"] / "transitions.jsonl")

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        lines = _lines(fx["d"] / "transitions.jsonl")
        assert len(lines) == len(before) + 1
        entry = json.loads(lines[-1])
        assert entry["schema_version"] == 1
        assert entry["intent"] == INTENT
        assert entry["gate"] == "G5"
        assert entry["from"] == "test" and entry["to"] == "review"
        assert entry["verdict"] == "pass"
        assert entry["recorded_by"] == "writer"
        assert entry["actor"]["id"] == "engineering-changful"
        assert entry["actor"]["role"] == "engineering"
        assert entry["actor"]["record"] is not None
        assert entry["checker"] == [
            {
                "id": "qa",
                "role": "qa",
                "record": {
                    "path": QA_RECORD_REL,
                    "sha256": _sha_file(fx["qa_path"]),
                },
            }
        ]
        assert entry["security_record"] == {
            "path": SEC_RECORD_REL,
            "sha256": _sha_file(fx["sec_path"]),
        }
        assert entry["refs"]["pr"] == 231
        assert entry["refs"]["head"] == fx["head"]
        assert entry["automation"]["name"] == "sdlc-gate-g5"
        assert entry["automation"]["version"] == "0.1.0"
        assert entry["automation"]["script_sha256"] == _sha_file(GATE)
        assert entry["automation"]["invoked_by"] == "qa"
        assert entry["automation"]["attempts_log_sha256"] is None
        assert entry["prior_attempts"] == []
        assert entry["supersedes"] is None
        assert entry["approval"] is None

        assessments = list((fx["d"] / "automation").glob("g5-assessment-*.json"))
        assert len(assessments) == 1
        assessment = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert assessment["result"] == "pass"
        assert assessment["prior_attempts"] == []
        assert assessment["findings"] == []
        assert out["assessment_report"]["sha256"] == _sha_file(assessments[0])

        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "review"

    def test_pr_flag_equality(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, pr=231)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        bad = _run_gate(fx, pr=999)
        assert bad.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(bad)

    def test_apply_fail_then_pass_links_prior_attempts(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["qa_path"].unlink()
        _rebuild_sums(fx)

        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 1, first.stdout + first.stderr
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts_path.is_file()
        attempt_lines = _lines(attempts_path)
        assert len(attempt_lines) == 1
        attempt = json.loads(attempt_lines[0])
        assert attempt["attempt_id"] == f"{INTENT}-G5-1"
        assert attempt["verdict"] == "blocked"
        attempts_sha_before = _sha_bytes(attempts_path.read_bytes())

        _restore_qa(fx)
        second = _run_gate(fx, mode="--apply")

        assert second.returncode == 0, second.stdout + second.stderr
        out = _out(second)
        line_sha = _sha_bytes(attempt_lines[0].encode("utf-8"))
        assert out["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": line_sha}
        ]
        lines = _lines(fx["d"] / "transitions.jsonl")
        entry = json.loads(lines[-1])
        assert entry["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": line_sha}
        ]
        assert entry["automation"]["attempts_log_sha256"] == attempts_sha_before
        assessments = sorted(
            (fx["d"] / "automation").glob("g5-assessment-*.json"),
            key=lambda p: p.stat().st_mtime,
        )
        pass_assessment = json.loads(assessments[-1].read_text(encoding="utf-8"))
        assert pass_assessment["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": line_sha}
        ]
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "review"

    def test_dry_run_failure_exit_1_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r["verifier"].update(
                {"id": "engineering-changful", "role": "engineering"}
            ),
        )
        before = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode=None)

        assert proc.returncode == 1
        assert "C7_SELF_APPROVAL" in _codes(proc)
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g5-assessment-*.json")) == []

    def test_supersede_replay_allows_second_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        lines = _lines(fx["d"] / "transitions.jsonl")
        g5_line = lines[-1]
        g5_sha = _sha_bytes(g5_line.encode("utf-8"))
        superseded = {
            "schema_version": 1,
            "ts": "2026-12-15T06:30:00Z",
            "intent": INTENT,
            "gate": "G5",
            "from": "test",
            "to": "review",
            "verdict": "superseded",
            "actor": {
                "id": "engineering-changful",
                "role": "engineering",
                "record": None,
            },
            "checker": [{"id": "qa", "role": "qa", "record": None}],
            "security_record": None,
            "artifacts": [
                {"path": "plan.md", "sha256": _sha_file(fx["d"] / "plan.md")}
            ],
            "refs": {"pr": None, "head": None, "ci_run": None},
            "approval": None,
            "automation": None,
            "recorded_by": "writer",
            "prior_attempts": [],
            "supersedes": {"sha256": g5_sha},
        }
        sup = _append_transition(fx, superseded)
        assert sup.returncode == 0, sup.stdout + sup.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "test"

        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        val2 = _validation(fx["d"])
        assert val2.returncode == 0, val2.stdout + val2.stderr
        assert json.loads(val2.stdout)["cursor"] == "review"


class TestC1Sequence:
    def test_missing_g4_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")[:4]  # G0..G3 only
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines) + "\n")

        proc = _run_gate(fx)

        assert proc.returncode == 1
        codes = _codes(proc)
        assert any(c.startswith("C1_") for c in codes), codes

    def test_cursor_not_test_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        assert _run_gate(fx, mode="--apply").returncode == 0
        proc = _run_gate(fx, mode="--dry-run")
        assert proc.returncode == 1
        codes = _codes(proc)
        assert any(c.startswith("C1_") for c in codes), codes

    def test_apply_twice_second_blocks_and_writes_attempt(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        assert _run_gate(fx, mode="--apply").returncode == 0
        before = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 1
        assert any(c.startswith("C1_") for c in _codes(proc))
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        attempts = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts.is_file()
        assert len(_lines(attempts)) == 1

    def test_broken_sequence_rejected_by_writer_validate(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        g4 = json.loads(lines[4])
        g4["from"] = "review"
        lines[4] = json.dumps(g4)
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines) + "\n")

        proc = _run_gate(fx)

        assert proc.returncode == 1
        assert "C1_VALIDATE_ERROR" in _codes(proc)

    def test_semantic_drift_in_prior_transition_rejected(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        g4 = json.loads(lines[4])
        g4["actor"]["role"] = "qa"
        lines[4] = json.dumps(g4)
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines) + "\n")

        proc = _run_gate(fx)

        assert proc.returncode == 1
        assert "C1_VALIDATE_ERROR" in _codes(proc)


class TestC2RedGreen:
    def test_red_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.pop("red"))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_RED_GREEN_MISSING" in _codes(proc)

    def test_green_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.pop("green"))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_RED_GREEN_MISSING" in _codes(proc)

    def test_red_exit_zero_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["red"].update({"exit_code": 0}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_RED_EXIT_ZERO" in _codes(proc)

    def test_green_exit_nonzero_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["green"].update({"exit_code": 1}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_GREEN_EXIT_NONZERO" in _codes(proc)

    def test_red_commit_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["red"].update({"commit": "f" * 40}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_COMMIT_MISSING" in _codes(proc)

    def test_red_not_ancestor_of_green_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: (
                r["red"].update({"commit": fx["green"]}),
                r["green"].update({"commit": fx["red"]}),
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C2_ANCESTRY" in _codes(proc)

    def test_red_log_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["red"]["log"].update({"sha256": "0" * 64}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_RED_LOG_INVALID" in codes, codes

    def test_green_log_path_traversal_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(tmp_path / "outside.log", "outside\n")
        _mutate_qa(fx, lambda r: r["green"]["log"].update({"path": "../outside.log"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_GREEN_LOG_INVALID" in codes, codes

    def test_red_log_file_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "logs" / "g5-red.log").unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_RED_LOG_INVALID" in codes or "C7_QA_RECORD_INVALID" in codes, codes


class TestI6FactsBinding:
    def test_state_not_open_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"state": "closed"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_PR_STATE" in _codes(proc)

    def test_base_ref_not_main_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"base_ref": "develop"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_BASE_REF" in _codes(proc)

    def test_head_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"head_sha": "e" * 40}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_HEAD_MISMATCH" in _codes(proc)

    @pytest.mark.parametrize(
        "field",
        ["pr", "head_sha", "state", "base_ref", "command", "timestamp", "collected_by"],
    )
    def test_missing_required_fact_field_blocks(
        self, field: str, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.pop(field))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_FACTS_MISSING" in _codes(proc)

    def test_invalid_collected_by_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"collected_by": "nobody"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_COLLECTED_BY" in _codes(proc)

    def test_invalid_command_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"command": "   "}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_COMMAND" in _codes(proc)

    def test_invalid_timestamp_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"timestamp": "not-a-timestamp"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_TIMESTAMP" in _codes(proc)

    def test_check_app_id_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f["checks"][0].pop("app_id"))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_APP_ID" in _codes(proc)

    def test_check_app_id_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f["checks"][0].update({"app_id": 12345}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C3_APP_ID_MISMATCH" in _codes(proc)

    def test_branch_protection_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.pop("branch_protection"))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I6_BRANCH_PROTECTION" in _codes(proc)

    def test_i3_required_checks_equality_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f["branch_protection"]["required_checks"].pop(),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "I3_REQUIRED_CHECKS_MISMATCH" in _codes(proc)


class TestC3Checks:
    def test_check_not_success_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f["checks"][0].update({"conclusion": "failure"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C3_CHECK_NOT_SUCCESS" in _codes(proc)

    def test_required_check_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f["checks"].pop(0))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C3_CHECK_MISSING" in _codes(proc)


class TestC4LockedTests:
    def test_locked_test_changed_without_label_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f.update(
                {"changed_files": ["tests/test_qa_signoff_gate_floor.py"]}
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C4_LOCKED_TEST_CHANGED" in _codes(proc)

    def test_locked_test_with_label_and_manifest_update_allowed(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f.update(
                {
                    "changed_files": [
                        "tests/test_qa_signoff_gate_floor.py",
                        "tests/locked-tests.txt",
                    ],
                    "labels": ["test-change"],
                }
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "labels,changed",
        [
            (["test-change"], ["tests/test_qa_signoff_gate_floor.py"]),
            ([], ["tests/test_qa_signoff_gate_floor.py", "tests/locked-tests.txt"]),
        ],
    )
    def test_locked_partial_approval_blocks(
        self, labels, changed, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f.update({"changed_files": changed, "labels": labels}),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C4_LOCKED_TEST_CHANGED" in _codes(proc)


class TestC5EvidenceBundle:
    def test_sha256sums_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "SHA256SUMS.txt").unlink()
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_SHA256SUMS_MISSING" in _codes(proc)

    def test_sha256sums_missing_entry_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = [
            line
            for line in _lines(fx["d"] / "SHA256SUMS.txt")
            if not line.endswith("  plan.md")
        ]
        _write(fx["d"] / "SHA256SUMS.txt", "\n".join(lines) + "\n")
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_evidence_file_deleted_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "plan.md").unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert any(c.startswith("C5_") for c in codes), codes

    def test_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / "plan.md", "# plan changed after sums\n")
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_SHA256_MISMATCH" in _codes(proc)

    def test_sha256sums_malformed_line_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / "SHA256SUMS.txt", "not-a-valid-line\n")
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_SHA256SUMS_MALFORMED" in _codes(proc)

    @pytest.mark.parametrize("bad_path", ["../outside.txt", "/etc/passwd"])
    def test_path_traversal_or_absolute_rejected(
        self, bad_path: str, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        sums = fx["d"] / "SHA256SUMS.txt"
        with open(sums, "a", encoding="utf-8") as fh:
            fh.write(f"{'a' * 64}  {bad_path}\n")
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_PATH_TRAVERSAL" in _codes(proc)

    def test_symlink_escape_rejected(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write(tmp_path / "outside.txt", "outside\n")
        link = fx["d"] / "logs" / "escape.txt"
        os.symlink(outside, link)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write(f"{_sha_file(outside)}  logs/escape.txt\n")
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_PATH_OUTSIDE_ROOT" in _codes(proc)

    def test_spec_missing_blocks_not_crash(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "spec.md").unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C5_SPEC_MISSING" in _codes(proc)

    def test_record_artifact_path_traversal_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write(tmp_path / "outside2.txt", "outside\n")
        _mutate_qa(
            fx,
            lambda r: r["artifacts"].append(
                {"path": "../outside2.txt", "sha256": _sha_file(outside)}
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert any(c.startswith("C7_") for c in codes), codes


class TestC6SecurityAndWaiver:
    def test_security_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["sec_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_SECURITY_RECORD_MISSING" in _codes(proc)

    def test_unresolved_high_critical_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_UNRESOLVED_HIGH_CRITICAL" in _codes(proc)

    def test_security_veto_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"verdict": "veto"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_SECURITY_VETO" in _codes(proc)

    def test_security_needs_fix_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"verdict": "needs-fix"}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_SECURITY_NOT_PASS" in _codes(proc)

    def test_security_head_binding_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"head_sha": "b" * 40}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_SECURITY_BINDING" in _codes(proc)

    def test_security_verifier_role_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "minimal-change-engineer", "role": "reviewer"}}
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C6_SECURITY_ROLE" in _codes(proc)

    def test_valid_owner_waiver_allows_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        waiver = _waiver(fx)
        wpath = _write_waiver(tmp_path, waiver)

        proc = _run_gate(fx, "--waiver", str(wpath), mode="--apply")

        assert proc.returncode == 0, proc.stdout + proc.stderr
        lines = _lines(fx["d"] / "transitions.jsonl")
        entry = json.loads(lines[-1])
        assert entry["approval"] == waiver
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr

    def test_invalid_waiver_missing_expires_at_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        waiver = _waiver(fx)
        waiver.pop("expires_at")
        wpath = _write_waiver(tmp_path, waiver)
        proc = _run_gate(fx, "--waiver", str(wpath))
        assert proc.returncode == 1
        assert any(c.startswith("M5_WAIVER") for c in _codes(proc))

    def test_expired_waiver_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        waiver = _waiver(fx, expires_at="2020-01-01")
        wpath = _write_waiver(tmp_path, waiver)
        proc = _run_gate(fx, "--waiver", str(wpath))
        assert proc.returncode == 1
        assert "M5_WAIVER_EXPIRED" in _codes(proc)

    def test_waiver_non_owner_approver_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        waiver = _waiver(fx, approver="ceo-tebo")
        wpath = _write_waiver(tmp_path, waiver)
        proc = _run_gate(fx, "--waiver", str(wpath))
        assert proc.returncode == 1
        assert "M5_WAIVER_APPROVER" in _codes(proc)

    def test_waiver_ref_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        waiver = _waiver(fx)
        waiver["ref"]["sha256"] = "0" * 64
        wpath = _write_waiver(tmp_path, waiver)
        proc = _run_gate(fx, "--waiver", str(wpath))
        assert proc.returncode == 1
        assert "M5_WAIVER_REF" in _codes(proc)

    def test_waiver_from_facts_works(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_sec(fx, lambda r: r.update({"verdict": "veto"}))
        waiver = _waiver(fx)
        _mutate_facts(fx, lambda f: f.update({"waiver": waiver}))
        proc = _run_gate(fx, mode="--dry-run")
        assert proc.returncode == 0, proc.stdout + proc.stderr


class TestC7MakerCheckerM4:
    def test_missing_qa_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["qa_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C7_QA_RECORD_MISSING" in _codes(proc)

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"maker": {"id": "qa", "role": "qa"}}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C7_SELF_APPROVAL" in _codes(proc)

    def test_wrong_checker_role_blocks_m4(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "minimal-change-engineer", "role": "reviewer"}}
            ),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "M4_CHECKER_ROLE" in _codes(proc)

    def test_wrong_maker_role_blocks_m4(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update({"maker": {"id": "product-produck", "role": "product"}}),
        )
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "M4_MAKER_ROLE" in _codes(proc)

    @pytest.mark.parametrize("verdict", ["veto", "needs-fix", "pass-with-notes"])
    def test_non_pass_qa_verdict_blocks(self, verdict: str, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C7_QA_VERDICT_NOT_PASS" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261215-00"),
            ("gate", "G4"),
            ("head_sha", "b" * 40),
            ("spec_version", "v9.9"),
        ],
    )
    def test_qa_record_binding_mismatch_blocks(
        self, field: str, value: str, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C7_QA_BINDING" in _codes(proc)

    def test_invalid_qa_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"schema_version": 2}))
        proc = _run_gate(fx)
        assert proc.returncode == 1
        assert "C7_QA_RECORD_INVALID" in _codes(proc)


class TestApplyForcedAttempt:
    def _broken(self, fx: dict) -> None:
        _mutate_qa(
            fx,
            lambda r: r.update({"maker": {"id": "qa", "role": "qa"}}),
        )

    def test_apply_fail_writes_schema_v1_attempt_not_transition(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        self._broken(fx)
        before = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts_path.is_file()
        lines = _lines(attempts_path)
        assert len(lines) == 1
        attempt = json.loads(lines[0])
        assert attempt["schema_version"] == 1
        assert attempt["attempt_id"] == f"{INTENT}-G5-1"
        assert attempt["intent"] == INTENT
        assert attempt["gate"] == "G5"
        assert attempt["from"] == "test" and attempt["to"] == "review"
        assert attempt["verdict"] == "blocked"
        assert attempt["findings"], "attempt must carry findings"
        for finding in attempt["findings"]:
            assert {"code", "severity", "blocking", "detail", "evidence_ref"} <= set(
                finding
            )
            assert isinstance(finding["blocking"], bool)
        assert attempt["inputs"]["head_sha"] == fx["head"]
        assert attempt["inputs"]["pr"] == 231
        assert attempt["inputs"]["facts"]["path"] == FACTS_REL
        assert attempt["inputs"]["facts"]["sha256"] == _sha_file(fx["facts_path"])
        rep_path = fx["d"] / attempt["assessment_report"]["path"]
        assert rep_path.is_file()
        assert attempt["assessment_report"]["sha256"] == _sha_file(rep_path)
        assert attempt["automation"]["name"] == "sdlc-gate-g5"
        assert attempt["automation"]["version"] == "0.1.0"
        assert attempt["automation"]["script_sha256"] == _sha_file(GATE)
        assert attempt["automation"]["invoked_by"] == "qa"
        assert attempt["actor"] == {
            "id": "engineering-changful",
            "role": "engineering",
            "record": None,
        }
        assert attempt["checker"][0]["id"] == "qa"
        assert attempt["checker"][0]["role"] == "qa"
        assert attempt["artifacts"]

        val = _validate_attempts(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr

    def test_apply_fail_twice_increments_attempt_id(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        self._broken(fx)
        assert _run_gate(fx, mode="--apply").returncode == 1
        assert _run_gate(fx, mode="--apply").returncode == 1
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        ids = [json.loads(line)["attempt_id"] for line in _lines(attempts_path)]
        assert ids == [f"{INTENT}-G5-1", f"{INTENT}-G5-2"]
        assert _validate_attempts(fx["d"]).returncode == 0

    def test_apply_attempt_write_fails_closed(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        self._broken(fx)
        corrupt = _write(fx["d"] / "automation" / "gate-attempts.jsonl", "{bad json\n")
        before_t = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before_t
        assert corrupt.read_text(encoding="utf-8") == "{bad json\n"

    def test_no_skip_attempt_flag_exists(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        self._broken(fx)
        proc = _run_gate(fx, "--no-attempt", mode="--apply")
        assert proc.returncode == 2
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


class TestConfigAndPinnedSha:
    def test_missing_config_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, config_path=tmp_path / "nope.json")
        assert proc.returncode == 2

    def test_bad_json_config_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        bad = _write(tmp_path / "bad.json", "{not json")
        proc = _run_gate(fx, config_path=bad)
        assert proc.returncode == 2

    def test_disabled_gate_exit_2_no_attempt(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update({"maker": {"id": "qa", "role": "qa"}}),
        )
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        cfg = json.loads(fx["config"].read_text(encoding="utf-8"))
        cfg["gates"]["G5"]["enabled"] = False
        _write_json(fx["config"], cfg)

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 2
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before

    def test_gate_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            tmp_path, gate_sha="0" * 64, name="manifest-bad-gate.json"
        )
        cfg = _make_config(tmp_path, manifest, name="config-bad-gate.json")
        proc = _run_gate(fx, config_path=cfg)
        assert proc.returncode == 2

    def test_writer_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            tmp_path, writer_sha="0" * 64, name="manifest-bad-writer.json"
        )
        cfg = _make_config(tmp_path, manifest, name="config-bad-writer.json")
        proc = _run_gate(fx, config_path=cfg)
        assert proc.returncode == 2

    @pytest.mark.parametrize("drop", ["gate", "writer"])
    def test_manifest_missing_pinned_entry_exit_2(
        self, drop: str, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            tmp_path,
            include_gate=(drop != "gate"),
            include_writer=(drop != "writer"),
            name=f"manifest-no-{drop}.json",
        )
        cfg = _make_config(tmp_path, manifest, name=f"config-no-{drop}.json")
        proc = _run_gate(fx, config_path=cfg)
        assert proc.returncode == 2

    def test_missing_manifest_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        cfg = _make_config(
            tmp_path, tmp_path / "missing-manifest.json", name="cfg-missing-m.json"
        )
        proc = _run_gate(fx, config_path=cfg)
        assert proc.returncode == 2

    def test_bad_json_manifest_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        bad = _write(tmp_path / "bad-manifest.json", "{nope")
        cfg = _make_config(tmp_path, bad, name="cfg-bad-m.json")
        proc = _run_gate(fx, config_path=cfg)
        assert proc.returncode == 2

    def test_missing_facts_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, facts_path=tmp_path / "nope-facts.json")
        assert proc.returncode == 2

    def test_bad_json_facts_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        bad = _write(tmp_path / "bad-facts.json", "{broken")
        proc = _run_gate(fx, facts_path=bad)
        assert proc.returncode == 2

    def test_facts_outside_intent_dir_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write_json(tmp_path / "facts-outside.json", fx["facts"])
        proc = _run_gate(fx, facts_path=outside)
        assert proc.returncode == 2

    def test_unknown_invoked_by_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "g5",
                "--config",
                str(fx["config"]),
                "--intent-dir",
                str(fx["d"]),
                "--facts",
                str(fx["facts_path"]),
                "--head",
                fx["head"],
                "--repo-root",
                str(fx["repo"]),
                "--invoked-by",
                "nobody-unknown",
                "--dry-run",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            env=_env(),
        )
        assert proc.returncode == 2

    def test_invalid_head_arg_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, head="not-a-sha")
        assert proc.returncode == 2

    def test_apply_and_dry_run_conflict_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode="--apply", *["--dry-run"])
        assert proc.returncode == 2


class TestWriterRecordSchemaRedGreen:
    def test_validate_record_accepts_red_green(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _validate_record(fx["qa_path"])
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "mutation",
        [
            "red_missing_command",
            "red_exit_bool",
            "green_missing_exit",
            "red_log_traversal",
            "unknown_field",
        ],
    )
    def test_validate_record_rejects_bad_red_green(
        self, mutation: str, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        rec = json.loads(fx["qa_path"].read_text(encoding="utf-8"))
        if mutation == "red_missing_command":
            rec["red"].pop("command")
        elif mutation == "red_exit_bool":
            rec["red"]["exit_code"] = True
        elif mutation == "green_missing_exit":
            rec["green"].pop("exit_code")
        elif mutation == "red_log_traversal":
            rec["red"]["log"]["path"] = "../outside.log"
        elif mutation == "unknown_field":
            rec["bogus"] = 1
        _write_json(fx["qa_path"], rec)
        proc = _validate_record(fx["qa_path"])
        assert proc.returncode == 1, proc.stdout + proc.stderr

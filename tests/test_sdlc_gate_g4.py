"""Hook tests for scripts/sdlc-gate.py g4 — N=2 G4 (build -> test) gate.

INT-20261219-01 · spec v0.1 (approved 2026-12-19) · plan v0.1 (pinned sha 3b481b83…).

Hermetic: tmp git repo + tmp intent dir fixtures + subprocess CLI.
No network, no skips, no xfail.
"""

from __future__ import annotations

import copy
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

INTENT = "INT-20261219-97"
SPEC_VERSION = "v0.1"
APP_ID = 15368
PR_NUMBER = 240
CI_RUN = 49515155529
INTENT_CHECK = "PR Intent / Spec Check"
FORBIDDEN_LABEL = "security-veto"
G4_EVIDENCE = [
    "spec.md",
    "plan.md",
    "SHA256SUMS.txt",
    "qa_accept_record",
    "self_test_log",
    "secret_scan_log",
    "g4_facts",
    "pr_commit_ref",
]
QA_RECORD_REL = "records/g4-qa-accept-2026-12-19.json"
FACTS_REL = "automation/g4-facts-2026-12-19T060500Z.json"
SELF_TEST_LOG = "logs/g4-self-test.log"
SECRET_SCAN_LOG = "logs/g4-secret-scan.log"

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
}

FACTS_REQUIRED = (
    "schema_version",
    "intent",
    "gate",
    "pr",
    "head_sha",
    "state",
    "base_ref",
    "labels",
    "changed_files",
    "checks",
    "command",
    "timestamp",
    "collected_by",
    "branch_protection",
)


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
    return _write(path, json.dumps(obj, ensure_ascii=False))


def _env(extra: dict | None = None) -> dict:
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    e.pop("SOLOCORP_SDLC_TEST_ONLY", None)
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
    """Tiny repo: base -> scan_commit -> head (linear ancestry)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main", check=True)
    _write(repo / "README.md", "base commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "base", check=True)
    base = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    _write(repo / "scan.txt", "scan scope commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "scan", check=True)
    scan_commit = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    _write(repo / "head.txt", "head commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "head", check=True)
    head = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    return repo, base, scan_commit, head


def _make_foreign_commit(repo: Path) -> str:
    """Commit that exists in the repo but is NOT an ancestor of main head."""
    _git(repo, "checkout", "-q", "--orphan", "foreign", check=True)
    _write(repo / "foreign.txt", "foreign branch commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "foreign", check=True)
    sha = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    _git(repo, "checkout", "-q", "main", check=True)
    return sha


def _make_manifest(
    tmp_path: Path,
    *,
    gate_sha: str | None = None,
    writer_sha: str | None = None,
    include_gate: bool = True,
    include_writer: bool = True,
    schema_version=1,
    name: str = "rehearsal-manifest.json",
) -> Path:
    entries = []
    if include_gate:
        entries.append(
            {
                "id": "sdlc-gate",
                "script": "scripts/sdlc-gate.py",
                "sha256": gate_sha if gate_sha is not None else _sha_file(GATE),
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/G4/hook-tests/",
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
    _write_json(
        path, {"schema_version": schema_version, "routes": [], "automation": entries}
    )
    return path


def _make_config(
    tmp_path: Path,
    manifest_path: Path,
    *,
    enabled=True,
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
    gates["G4"] = {
        "enabled": enabled,
        "required_evidence": list(
            G4_EVIDENCE if required_evidence is None else required_evidence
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
        "gate": "G4",
        "collected_by": "qa",
        "command": (
            f"gh pr view {PR_NUMBER} --json state,baseRefName,headRefOid,labels,files,number,url; "
            "gh api repos/Dr-SoloDev/axis-framework/commits/<head>/check-runs; "
            "gh api repos/Dr-SoloDev/axis-framework/branches/main/protection"
        ),
        "timestamp": "2026-12-19T06:05:00Z",
        "pr": PR_NUMBER,
        "head_sha": head,
        "state": "open",
        "base_ref": "main",
        "labels": [],
        "changed_files": [
            "scripts/sdlc-gate.py",
            "scripts/sdlc-transition.py",
            "tests/test_sdlc_gate_g4.py",
        ],
        "ci_run": CI_RUN,
        "checks": [
            {"name": INTENT_CHECK, "conclusion": "success", "app_id": APP_ID},
            {
                "name": "Security Veto Label Check",
                "conclusion": "success",
                "app_id": APP_ID,
            },
            {
                "name": "Tests + Coverage Gate",
                "conclusion": "success",
                "app_id": APP_ID,
            },
        ],
        "branch_protection": {
            "base_ref": "main",
            "required_checks": [
                {"context": "Tests + Coverage Gate", "app_id": APP_ID},
                {
                    "context": "Config Lint (skills / agents / permissions)",
                    "app_id": APP_ID,
                },
                {"context": "App smoke (ubuntu-latest)", "app_id": APP_ID},
                {"context": "CodeQL", "app_id": 57789},
            ],
        },
    }


def _base_qa_record(d: Path, head: str, scan_commit: str) -> dict:
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G4",
        "verifier": {"id": "qa", "role": "qa"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-19T10:20:00Z",
        "findings": {"blocking": 0, "non_blocking": 0, "items": []},
        "artifacts": [
            {
                "path": SELF_TEST_LOG,
                "sha256": _sha_file(d / SELF_TEST_LOG),
            },
            {
                "path": SECRET_SCAN_LOG,
                "sha256": _sha_file(d / SECRET_SCAN_LOG),
            },
        ],
        "scope": {"plan_match": True, "deviations": []},
        "self_test": {
            "command": ".venv/bin/python3 -m pytest tests/test_sdlc_gate_g4.py -q",
            "commit": head,
            "exit_code": 0,
            "log": {
                "path": SELF_TEST_LOG,
                "sha256": _sha_file(d / SELF_TEST_LOG),
            },
        },
        "secret_scan": {
            "command": "python3 scripts/secret-scan-masked.py --path . (masked file:line only)",
            "commit": scan_commit,
            "exit_code": 0,
            "log": {
                "path": SECRET_SCAN_LOG,
                "sha256": _sha_file(d / SECRET_SCAN_LOG),
            },
        },
    }


def _rebuild_sums(fx: dict) -> None:
    d = fx["d"]
    entries: list[tuple[str, str]] = []
    for rel in ("spec.md", "plan.md", SELF_TEST_LOG, SECRET_SCAN_LOG):
        p = d / rel
        if p.is_file():
            entries.append((rel, _sha_file(p)))
    for p in sorted((d / "records").glob("g4-qa-accept*.json")):
        entries.append((p.relative_to(d).as_posix(), _sha_file(p)))
    facts_rel = fx["facts_path"].relative_to(d).as_posix()
    if fx["facts_path"].is_file():
        entries.append((facts_rel, _sha_file(fx["facts_path"])))
    lines = [f"{sha}  {rel}" for rel, sha in entries]
    _write(d / "SHA256SUMS.txt", "\n".join(lines) + "\n")


def _make_fixture(tmp_path: Path) -> dict:
    repo, base, scan_commit, head = _make_git_repo(tmp_path)
    d = tmp_path / INTENT
    d.mkdir()
    _write(
        d / "spec.md",
        f"# spec\n\n> **Intent:** {INTENT} · **Spec version:** {SPEC_VERSION} · **Status:** approved\n",
    )
    _write(d / "plan.md", "# plan\n")
    _write(d / SELF_TEST_LOG, "SELF-TEST: 0 failed\nexit=0\n")
    _write(
        d / SECRET_SCAN_LOG, "SECRET-SCAN (masked file:line only): 0 findings\nexit=0\n"
    )

    lines = []
    for i, gate in enumerate(("G0", "G1", "G2", "G3")):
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
                    "refs": {"pr": None, "head": None, "ci_run": None},
                    "approval": None,
                    "automation": None,
                    "recorded_by": "manual-bootstrap",
                    "prior_attempts": [],
                    "supersedes": None,
                }
            )
        )
    _write(d / "transitions.jsonl", "\n".join(lines) + "\n")

    qa_rec = _base_qa_record(d, head, scan_commit)
    qa_path = _write_json(d / QA_RECORD_REL, qa_rec)
    facts = _default_facts(head)
    facts_path = _write_json(d / FACTS_REL, facts)
    manifest = _make_manifest(tmp_path)
    config = _make_config(tmp_path, manifest)

    fx = {
        "tmp": tmp_path,
        "repo": repo,
        "base": base,
        "scan_commit": scan_commit,
        "head": head,
        "d": d,
        "qa_path": qa_path,
        "facts_path": facts_path,
        "config": config,
        "manifest": manifest,
        "qa_rec": qa_rec,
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


def _mutate_facts(fx: dict, fn) -> None:
    _mutate_json(fx["facts_path"], fn)
    _rebuild_sums(fx)


def _restore_qa(fx: dict) -> None:
    _write_json(fx["qa_path"], fx["qa_rec"])
    _rebuild_sums(fx)


def _restore_facts(fx: dict) -> None:
    _write_json(fx["facts_path"], fx["facts"])
    _rebuild_sums(fx)


def _run_gate(
    fx: dict,
    *extra: str,
    mode: str | None = "--dry-run",
    facts_path: Path | None = None,
    config_path: Path | None = None,
    head: str | None = None,
    pr: int | None = None,
    repo_root: Path | None = None,
):
    args = [
        sys.executable,
        str(GATE),
        "g4",
        "--config",
        str(config_path if config_path is not None else fx["config"]),
        "--intent-dir",
        str(fx["d"]),
        "--facts",
        str(facts_path if facts_path is not None else fx["facts_path"]),
        "--head",
        head if head is not None else fx["head"],
        "--repo-root",
        str(repo_root if repo_root is not None else fx["repo"]),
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
        env=_env(),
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


def _valid_deviation(d: Path, **overrides) -> dict:
    dev = {
        "id": "D1",
        "summary": "runbook wording clarified; no scope change",
        "recorded_in": {
            "path": "plan.md",
            "sha256": _sha_file(d / "plan.md"),
        },
        "approved_by": {"id": "architect-songsak", "role": "cto"},
    }
    dev.update(overrides)
    return dev


def _g4_pass_entry(fx: dict) -> dict:
    qa_ptr = {"path": QA_RECORD_REL, "sha256": _sha_file(fx["qa_path"])}
    return {
        "schema_version": 1,
        "ts": "2026-12-19T06:00:00Z",
        "recorded_at": "2026-12-19T06:00:00Z",
        "intent": INTENT,
        "gate": "G4",
        "from": "build",
        "to": "test",
        "verdict": "pass",
        "actor": {
            "id": "engineering-changful",
            "role": "engineering",
            "record": qa_ptr,
        },
        "checker": [{"id": "qa", "role": "qa", "record": qa_ptr}],
        "security_record": None,
        "artifacts": [
            {"path": "plan.md", "sha256": _sha_file(fx["d"] / "plan.md")},
            qa_ptr,
        ],
        "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
        "approval": None,
        "automation": {
            "name": "sdlc-gate-g4",
            "version": "0.1.0",
            "script_sha256": "a" * 64,
            "invoked_by": "qa",
            "attempts_log_sha256": None,
        },
        "recorded_by": "writer",
        "prior_attempts": [],
        "supersedes": None,
        "note": "writer automated G4 record fixture",
    }


# ── AC-1 / AC-2 / AC-13 — happy path ───────────────────────────────────


class TestHappyPathG4:
    def test_default_mode_is_dry_run_and_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()

        proc = _run_gate(fx, mode=None)

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["ok"] is True
        assert out["gate"] == "G4"
        assert out["mode"] == "dry_run"
        assert out["findings"] == []
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g4-assessment-*.json")) == []

    def test_apply_appends_valid_transition_and_assessment(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = _lines(fx["d"] / "transitions.jsonl")
        qa_ptr = {"path": QA_RECORD_REL, "sha256": _sha_file(fx["qa_path"])}

        proc = _run_gate(fx, mode="--apply")

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        lines = _lines(fx["d"] / "transitions.jsonl")
        assert len(lines) == len(before) + 1
        entry = json.loads(lines[-1])
        assert entry["schema_version"] == 1
        assert entry["intent"] == INTENT
        assert entry["gate"] == "G4"
        assert entry["from"] == "build" and entry["to"] == "test"
        assert entry["verdict"] == "pass"
        assert entry["recorded_by"] == "writer"
        assert entry["actor"] == {
            "id": "engineering-changful",
            "role": "engineering",
            "record": qa_ptr,
        }
        assert entry["checker"] == [{"id": "qa", "role": "qa", "record": qa_ptr}]
        assert entry["security_record"] is None
        assert entry["approval"] is None
        assert entry["refs"] == {
            "pr": PR_NUMBER,
            "head": fx["head"],
            "ci_run": CI_RUN,
        }
        assert entry["automation"]["name"] == "sdlc-gate-g4"
        assert entry["automation"]["version"] == "0.1.0"
        assert entry["automation"]["script_sha256"] == _sha_file(GATE)
        assert entry["automation"]["invoked_by"] == "qa"
        assert entry["automation"]["attempts_log_sha256"] is None
        assert entry["prior_attempts"] == []
        assert entry["supersedes"] is None
        assert "sdlc-gate-g4" in entry["note"]

        artifact_paths = [a["path"] for a in entry["artifacts"]]
        assert SELF_TEST_LOG in artifact_paths
        assert SECRET_SCAN_LOG in artifact_paths
        assert QA_RECORD_REL in artifact_paths
        assert any(p.startswith("automation/g4-assessment-") for p in artifact_paths)

        assessments = list((fx["d"] / "automation").glob("g4-assessment-*.json"))
        assert len(assessments) == 1
        assessment = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert assessment["result"] == "pass"
        assert assessment["gate"] == "G4"
        assert assessment["prior_attempts"] == []
        assert assessment["findings"] == []
        assert out["assessment_report"]["sha256"] == _sha_file(assessments[0])

        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "test"
        va = _validate_attempts(fx["d"])
        assert va.returncode == 0, va.stdout + va.stderr

    def test_pr_flag_equality(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, pr=PR_NUMBER)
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
        assert attempt["attempt_id"] == f"{INTENT}-G4-1"
        assert attempt["verdict"] == "blocked"
        attempts_sha_before = _sha_bytes(attempts_path.read_bytes())

        _restore_qa(fx)
        second = _run_gate(fx, mode="--apply")

        assert second.returncode == 0, second.stdout + second.stderr
        out = _out(second)
        line_sha = _sha_bytes(attempt_lines[0].encode("utf-8"))
        assert out["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G4-1", "entry_sha256": line_sha}
        ]
        lines = _lines(fx["d"] / "transitions.jsonl")
        entry = json.loads(lines[-1])
        assert entry["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G4-1", "entry_sha256": line_sha}
        ]
        assert entry["automation"]["attempts_log_sha256"] == attempts_sha_before
        assessments = sorted(
            (fx["d"] / "automation").glob("g4-assessment-*.json"),
            key=lambda p: p.stat().st_mtime,
        )
        pass_assessment = json.loads(assessments[-1].read_text(encoding="utf-8"))
        assert pass_assessment["prior_attempts"] == [
            {"attempt_id": f"{INTENT}-G4-1", "entry_sha256": line_sha}
        ]
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "test"

    def test_supersede_replay_allows_second_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        g4_line = _lines(fx["d"] / "transitions.jsonl")[-1]
        g4_sha = _sha_bytes(g4_line.encode("utf-8"))

        superseded = {
            "schema_version": 1,
            "ts": "2026-12-19T11:00:00Z",
            "recorded_at": "2026-12-19T11:00:00Z",
            "intent": INTENT,
            "gate": "G4",
            "from": "build",
            "to": "test",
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
            "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
            "approval": None,
            "automation": None,
            "recorded_by": "writer",
            "prior_attempts": [],
            "supersedes": {"sha256": g4_sha},
            "note": "replay correction fixture",
        }
        sup = _append_transition(fx, superseded)
        assert sup.returncode == 0, sup.stdout + sup.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "build"

        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        val2 = _validation(fx["d"])
        assert val2.returncode == 0, val2.stdout + val2.stderr
        assert json.loads(val2.stdout)["cursor"] == "test"


# ── AC-3 — forced attempt (M1/I1) ──────────────────────────────────────


class TestApplyForcedAttemptG4:
    def _broken(self, fx: dict) -> None:
        _mutate_facts(fx, lambda f: f.update({"state": "closed"}))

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
        assert attempt["attempt_id"] == f"{INTENT}-G4-1"
        assert attempt["intent"] == INTENT
        assert attempt["gate"] == "G4"
        assert attempt["from"] == "build" and attempt["to"] == "test"
        assert attempt["verdict"] == "blocked"
        codes = {f["code"] for f in attempt["findings"]}
        assert "I6_PR_STATE" in codes
        for finding in attempt["findings"]:
            assert {"code", "severity", "blocking", "detail", "evidence_ref"} <= set(
                finding
            )
            assert isinstance(finding["blocking"], bool)
        assert attempt["inputs"]["head_sha"] == fx["head"]
        assert attempt["inputs"]["pr"] == PR_NUMBER
        assert attempt["inputs"]["facts"]["path"] == FACTS_REL
        assert attempt["inputs"]["facts"]["sha256"] == _sha_file(fx["facts_path"])
        rep_path = fx["d"] / attempt["assessment_report"]["path"]
        assert rep_path.is_file()
        assert attempt["assessment_report"]["sha256"] == _sha_file(rep_path)
        assert attempt["automation"]["name"] == "sdlc-gate-g4"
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
        assert ids == [f"{INTENT}-G4-1", f"{INTENT}-G4-2"]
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
        proc2 = _run_gate(fx, "--skip-attempt", mode="--apply")
        assert proc2.returncode == 2


# ── AC-4 — C2 scope + deviations ───────────────────────────────────────


class TestC2ScopeG4:
    def test_scope_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.pop("scope", None))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SCOPE_MISSING" in _codes(proc)

    def test_plan_match_true_with_deviations_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update(
                {
                    "scope": {
                        "plan_match": True,
                        "deviations": [_valid_deviation(fx["d"])],
                    }
                }
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("C2_SCOPE_") for c in _codes(proc))

    def test_plan_match_false_without_deviations_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update({"scope": {"plan_match": False, "deviations": []}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("C2_DEVIATION_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "approved_by",
        [
            None,
            {"id": "qa", "role": "qa"},
            {"id": "architect-songsak", "role": "ceo"},
            {"id": "cto", "role": "cto"},
            {"id": "nobody", "role": "cto"},
        ],
        ids=[
            "missing",
            "role_not_cto",
            "role_mismatch_registry",
            "alias_not_canonical",
            "unknown",
        ],
    )
    def test_deviation_missing_approval_or_bad_role_blocks(
        self, tmp_path: Path, approved_by
    ) -> None:
        fx = _make_fixture(tmp_path)
        dev = _valid_deviation(fx["d"])
        if approved_by is None:
            dev.pop("approved_by")
        else:
            dev["approved_by"] = approved_by
        _mutate_qa(
            fx,
            lambda r: r.update({"scope": {"plan_match": False, "deviations": [dev]}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C2_DEVIATION_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "recorded_in",
        [
            {"path": "plan.md", "sha256": "0" * 64},
            {"path": "../outside.md", "sha256": "0" * 64},
            {"path": "records/missing-file.md", "sha256": "0" * 64},
            None,
        ],
        ids=["sha_mismatch", "traversal", "missing_file", "missing_field"],
    )
    def test_deviation_recorded_in_pointer_mismatch_blocks(
        self, tmp_path: Path, recorded_in
    ) -> None:
        fx = _make_fixture(tmp_path)
        dev = _valid_deviation(fx["d"])
        if recorded_in is None:
            dev.pop("recorded_in")
        else:
            dev["recorded_in"] = recorded_in
        _mutate_qa(
            fx,
            lambda r: r.update({"scope": {"plan_match": False, "deviations": [dev]}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C2_DEVIATION_") for c in _codes(proc))

    def test_deviation_with_cto_approval_allows_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update(
                {
                    "scope": {
                        "plan_match": False,
                        "deviations": [_valid_deviation(fx["d"])],
                    }
                }
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"


# ── AC-5 — C2 self_test ────────────────────────────────────────────────


class TestC2SelfTestG4:
    def test_self_test_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.pop("self_test", None))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SELF_TEST_MISSING" in _codes(proc)

    def test_self_test_exit_nonzero_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["self_test"].update({"exit_code": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SELF_TEST_EXIT" in _codes(proc)

    def test_self_test_command_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["self_test"].update({"command": "   "}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("C2_SELF_TEST_") for c in _codes(proc))

    @pytest.mark.parametrize("kind", ["missing", "foreign", "malformed"])
    def test_self_test_commit_missing_or_not_ancestor_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if kind == "missing":
            commit = "0" * 40
        elif kind == "foreign":
            commit = _make_foreign_commit(fx["repo"])
        else:
            commit = "not-a-sha"
        _mutate_qa(fx, lambda r: r["self_test"].update({"commit": commit}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SELF_TEST_COMMIT" in _codes(proc)

    @pytest.mark.parametrize("kind", ["sha_mismatch", "traversal", "missing_file"])
    def test_self_test_log_sha_mismatch_or_traversal_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(rec):
            if kind == "sha_mismatch":
                rec["self_test"]["log"]["sha256"] = "0" * 64
            elif kind == "traversal":
                rec["self_test"]["log"]["path"] = "../escape.log"
            else:
                rec["self_test"]["log"]["path"] = "logs/g4-self-test-missing.log"

        _mutate_qa(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SELF_TEST_LOG" in _codes(proc)


# ── AC-6 — C3/I6 facts binding ─────────────────────────────────────────


class TestI6FactsBindingG4:
    def test_state_not_open_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"state": "closed"}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_PR_STATE" in _codes(proc)

    def test_base_ref_not_main_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"base_ref": "develop"}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_BASE_REF" in _codes(proc)

    def test_head_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"head_sha": fx["scan_commit"]}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_HEAD_MISMATCH" in _codes(proc)

    def test_pr_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"pr": PR_NUMBER + 1}))
        proc = _run_gate(fx, mode=None, pr=PR_NUMBER)
        assert proc.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(proc)

    def test_gate_not_g4_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"gate": "G5"}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("I6_") for c in _codes(proc))

    @pytest.mark.parametrize("field", FACTS_REQUIRED)
    def test_missing_required_fact_field_blocks(
        self, tmp_path: Path, field: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.pop(field))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "I6_FACTS_MISSING" in _codes(proc)

    @pytest.mark.parametrize(
        "collected_by",
        ["unknown-person", "qa-team", "engineering", "10-qa"],
        ids=["unknown", "alias_qa", "alias_engineering", "alias_qa_team"],
    )
    def test_invalid_collected_by_blocks(
        self, tmp_path: Path, collected_by: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"collected_by": collected_by}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "I6_COLLECTED_BY" in _codes(proc)

    @pytest.mark.parametrize("value", ["", "   "])
    def test_invalid_command_blocks(self, tmp_path: Path, value: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"command": value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_COMMAND" in _codes(proc)

    @pytest.mark.parametrize(
        "value", ["2026-12-19 06:05:00", "yesterday", "2026-12-19T06:05:00"]
    )
    def test_invalid_timestamp_blocks(self, tmp_path: Path, value: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"timestamp": value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_TIMESTAMP" in _codes(proc)

    @pytest.mark.parametrize(
        "mutation",
        ["drop", "bool", "zero", "string", "negative"],
    )
    def test_check_app_id_missing_or_invalid_blocks(
        self, tmp_path: Path, mutation: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            target = next(
                c for c in f["checks"] if c["name"] == "Tests + Coverage Gate"
            )
            if mutation == "drop":
                target.pop("app_id")
            elif mutation == "bool":
                target["app_id"] = True
            elif mutation == "zero":
                target["app_id"] = 0
            elif mutation == "string":
                target["app_id"] = "15368"
            else:
                target["app_id"] = -5

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "I6_APP_ID" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value,code",
        [
            ("labels", "security-veto", "I6_LABELS"),
            ("labels", [1, 2], "I6_LABELS"),
            ("changed_files", "scripts/sdlc-gate.py", "I6_CHANGED_FILES"),
            ("changed_files", [None], "I6_CHANGED_FILES"),
        ],
    )
    def test_labels_or_changed_files_shape_blocks(
        self, tmp_path: Path, field: str, value, code: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert code in _codes(proc)

    @pytest.mark.parametrize(
        "bp",
        [
            None,
            {},
            {"required_checks": "not-a-list"},
            {"required_checks": [{"context": "", "app_id": APP_ID}]},
            {"required_checks": [{"context": "CodeQL", "app_id": True}]},
            {"required_checks": [{"context": "CodeQL", "app_id": 0}]},
            {"required_checks": ["CodeQL"]},
        ],
        ids=[
            "missing",
            "no_required_checks",
            "not_list",
            "empty_context",
            "bool_app_id",
            "zero_app_id",
            "non_object_entry",
        ],
    )
    def test_branch_protection_shape_blocks(self, tmp_path: Path, bp) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            if bp is None:
                f.pop("branch_protection")
            else:
                f["branch_protection"] = bp

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "I6_BRANCH_PROTECTION" in _codes(proc)


# ── AC-7 — C4 compensating control (P4-3) ──────────────────────────────


class TestC4CompensatingG4:
    def test_pr_intent_check_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f.update(
                {"checks": [c for c in f["checks"] if c["name"] != INTENT_CHECK]}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C4_PR_INTENT_CHECK_MISSING" in _codes(proc)

    @pytest.mark.parametrize("conclusion", ["failure", "neutral", "skipped", ""])
    def test_pr_intent_check_not_success_blocks(
        self, tmp_path: Path, conclusion: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == INTENT_CHECK:
                    c["conclusion"] = conclusion

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C4_PR_INTENT_CHECK_NOT_SUCCESS" in _codes(proc)

    @pytest.mark.parametrize("app", [99999, 57789, 0, True, None])
    def test_pr_intent_check_wrong_app_id_blocks(self, tmp_path: Path, app) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == INTENT_CHECK:
                    if app is None:
                        c.pop("app_id")
                    else:
                        c["app_id"] = app

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C4_PR_INTENT_CHECK_") for c in _codes(proc))
        if app is not None:
            assert "C4_PR_INTENT_CHECK_APP_ID" in _codes(proc)

    @pytest.mark.parametrize(
        "second",
        [
            {"name": INTENT_CHECK, "conclusion": "failure", "app_id": APP_ID},
            {"name": INTENT_CHECK, "conclusion": "skipped", "app_id": APP_ID},
            {"name": INTENT_CHECK, "conclusion": "success", "app_id": 99999},
        ],
        ids=["duplicate_failure", "duplicate_skipped", "duplicate_wrong_app"],
    )
    def test_duplicate_pr_intent_check_one_not_success_blocks(
        self, tmp_path: Path, second: dict
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f["checks"].append(second))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert (
            "C4_PR_INTENT_CHECK_NOT_SUCCESS" in codes
            or "C4_PR_INTENT_CHECK_APP_ID" in codes
        )

    def test_pr_intent_check_success_with_app_15368_passes(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f["checks"].append(
                {"name": INTENT_CHECK, "conclusion": "success", "app_id": APP_ID}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"


# ── AC-8 — C5 compensating controls (P4-2) ─────────────────────────────


class TestC5SecurityControlsG4:
    def test_security_veto_label_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"labels": [FORBIDDEN_LABEL]}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_VETO_LABEL_PRESENT" in _codes(proc)

    def test_secret_scan_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.pop("secret_scan", None))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECRET_SCAN_MISSING" in _codes(proc)

    def test_secret_scan_exit_nonzero_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["secret_scan"].update({"exit_code": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECRET_SCAN_EXIT" in _codes(proc)

    @pytest.mark.parametrize("kind", ["missing", "foreign", "malformed"])
    def test_secret_scan_commit_missing_or_not_ancestor_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if kind == "missing":
            commit = "0" * 40
        elif kind == "foreign":
            commit = _make_foreign_commit(fx["repo"])
        else:
            commit = "not-a-sha"
        _mutate_qa(fx, lambda r: r["secret_scan"].update({"commit": commit}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SECRET_SCAN_COMMIT" in _codes(proc)

    @pytest.mark.parametrize("kind", ["sha_mismatch", "traversal", "missing_file"])
    def test_secret_scan_log_sha_mismatch_or_traversal_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(rec):
            if kind == "sha_mismatch":
                rec["secret_scan"]["log"]["sha256"] = "0" * 64
            elif kind == "traversal":
                rec["secret_scan"]["log"]["path"] = "../escape.log"
            else:
                rec["secret_scan"]["log"]["path"] = "logs/g4-secret-scan-missing.log"

        _mutate_qa(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SECRET_SCAN_LOG" in _codes(proc)

    @pytest.mark.parametrize("flag", ["--waiver", "--security-record"])
    def test_waiver_flag_not_supported_exit_2(self, tmp_path: Path, flag: str) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, flag, str(tmp_path / "x.json"), mode="--apply")
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g4-assessment-*.json")) == []


# ── AC-9 — C6 evidence bundle ──────────────────────────────────────────


def _drop_sums_line(fx: dict, needle: str) -> None:
    sums_path = fx["d"] / "SHA256SUMS.txt"
    keep = [
        line
        for line in sums_path.read_text(encoding="utf-8").splitlines()
        if needle not in line
    ]
    _write(sums_path, "\n".join(keep) + "\n")


class TestC6EvidenceBundleG4:
    def test_sha256sums_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "SHA256SUMS.txt").unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_SHA256SUMS_MISSING" in _codes(proc)

    def test_sha256sums_missing_entry_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _drop_sums_line(fx, SELF_TEST_LOG)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_evidence_file_deleted_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / SELF_TEST_LOG).unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C6_EVIDENCE_MISSING" in _codes(proc)

    def test_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / SECRET_SCAN_LOG, "tampered after hash\nexit=0\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_SHA256_MISMATCH" in _codes(proc)

    def test_sha256sums_malformed_line_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write("not a valid sha256sums line\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_SHA256SUMS_MALFORMED" in _codes(proc)

    @pytest.mark.parametrize(
        "path", ["../escape.txt", "/etc/passwd"], ids=["relative_dotdot", "absolute"]
    )
    def test_path_traversal_or_absolute_rejected(
        self, tmp_path: Path, path: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write(f"{'0' * 64}  {path}\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_PATH_TRAVERSAL" in _codes(proc)

    def test_symlink_escape_rejected(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write(fx["tmp"] / "outside-secret.log", "outside intent dir\n")
        link = fx["d"] / "logs" / "escape.log"
        os.symlink(outside, link)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write(f"{_sha_file(outside)}  logs/escape.log\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C6_PATH_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "token,needle",
        [
            ("spec.md", "  spec.md"),
            ("plan.md", "  plan.md"),
            ("qa_accept_record", "g4-qa-accept-2026-12-19.json"),
            ("self_test_log", SELF_TEST_LOG),
            ("secret_scan_log", SECRET_SCAN_LOG),
            ("g4_facts", FACTS_REL),
            ("pr_commit_ref", FACTS_REL),
        ],
    )
    def test_required_token_missing_blocks(
        self, tmp_path: Path, token: str, needle: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _drop_sums_line(fx, needle)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C6_NOT_IN_SHA256SUMS" in _codes(proc)

    @pytest.mark.parametrize("missing", ["spec", "plan"])
    def test_spec_or_plan_missing_blocks_not_crash(
        self, tmp_path: Path, missing: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if missing == "spec":
            (fx["d"] / "spec.md").unlink()
            expected = "C6_SPEC_MISSING"
        else:
            (fx["d"] / "plan.md").unlink()
            expected = "C6_PLAN_MISSING"
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert expected in _codes(proc)
        assert "Traceback" not in proc.stderr


# ── AC-10 — C1 sequence ────────────────────────────────────────────────


def _rewrite_transitions(fx: dict, entries: list[dict]) -> None:
    _write(
        fx["d"] / "transitions.jsonl",
        "\n".join(json.dumps(e) for e in entries) + "\n",
    )


class TestC1SequenceG4:
    def test_missing_g3_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines[:3]) + "\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C1_CURSOR_NOT_BUILD" in codes
        assert "C1_G3_REQUIRED" in codes

    def test_cursor_not_build_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        # append a valid G4 pass so cursor == test (last active gate G4)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C1_CURSOR_NOT_BUILD" in _codes(proc)

    def test_legacy_transitions_block(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        legacy = [
            {
                "ts": "2026-12-15T00:00:00Z",
                "intent": INTENT,
                "gate": "G0",
                "verdict": "pass",
            },
            {
                "ts": "2026-12-15T00:01:00Z",
                "intent": INTENT,
                "gate": "G1",
                "verdict": "pass",
            },
        ]
        _write(
            fx["d"] / "transitions.jsonl",
            "\n".join(json.dumps(e) for e in legacy) + "\n",
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C1_VALIDATE_ERROR" in _codes(proc)

    def test_broken_sequence_rejected_by_writer_validate(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        # drop G2 (line index 2) -> sequence gap
        _write(
            fx["d"] / "transitions.jsonl",
            "\n".join(lines[:2] + lines[3:]) + "\n",
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C1_VALIDATE_ERROR" in _codes(proc)

    def test_apply_twice_second_blocks_and_writes_attempt(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        transitions_after_first = _lines(fx["d"] / "transitions.jsonl")
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 1, second.stdout + second.stderr
        assert "C1_CURSOR_NOT_BUILD" in _codes(second)
        assert _lines(fx["d"] / "transitions.jsonl") == transitions_after_first
        attempts = _lines(fx["d"] / "automation" / "gate-attempts.jsonl")
        assert len(attempts) == 1
        assert json.loads(attempts[0])["attempt_id"] == f"{INTENT}-G4-1"
        assert _validate_attempts(fx["d"]).returncode == 0
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr


# ── AC-11 — C7 maker ≠ checker (M4) ────────────────────────────────────


class TestC7MakerCheckerM4G4:
    def test_missing_qa_accept_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["qa_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_QA_RECORD_MISSING" in _codes(proc)

    def test_ambiguous_qa_accept_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write_json(fx["d"] / "records" / "g4-qa-accept-2026-12-20.json", fx["qa_rec"])
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_QA_RECORD_AMBIGUOUS" in _codes(proc)

    def test_qa_record_override_outside_intent_dir_rejected(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write_json(fx["tmp"] / "outside-qa.json", fx["qa_rec"])
        proc = _run_gate(fx, "--qa-record", str(outside), mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C7_QA_RECORD_") for c in _codes(proc))

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(
            fx,
            lambda r: r.update({"maker": {"id": "qa", "role": "qa"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_SELF_APPROVAL" in _codes(proc)

    @pytest.mark.parametrize(
        "verifier,expected",
        [
            ({"id": "cybersec-sai", "role": "cybersec"}, "M4_CHECKER_ROLE"),
            ({"id": "architect-songsak", "role": "cto"}, "M4_CHECKER_ROLE"),
            ({"id": "qa", "role": "engineering"}, "M4_IDENTITY"),
            ({"id": "nobody", "role": "qa"}, "M4_IDENTITY"),
        ],
        ids=["cybersec_role", "cto_role", "role_registry_mismatch", "unknown_identity"],
    )
    def test_wrong_checker_role_blocks_m4(
        self, tmp_path: Path, verifier: dict, expected: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"verifier": verifier}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert expected in codes or "C7_QA_RECORD_INVALID" in codes
        assert any(c.startswith("M4_") for c in codes)

    @pytest.mark.parametrize(
        "maker",
        [
            {"id": "architect-songsak", "role": "cto"},
            {"id": "product-produck", "role": "product"},
            {"id": "qa", "role": "qa"},
        ],
        ids=["cto", "product", "qa"],
    )
    def test_wrong_maker_role_blocks_m4(self, tmp_path: Path, maker: dict) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"maker": maker}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("M4_") for c in _codes(proc))

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix", "veto"])
    def test_non_pass_qa_verdict_blocks(self, tmp_path: Path, verdict: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_QA_VERDICT_NOT_PASS" in _codes(proc)

    def test_blocking_findings_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_qa(fx, lambda r: r["findings"].update({"blocking": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_QA_BLOCKING_FINDINGS" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261219-98"),
            ("gate", "G5"),
            ("head_sha", "OTHER"),
            ("spec_version", "v0.2"),
        ],
    )
    def test_qa_record_binding_mismatch_blocks(
        self, tmp_path: Path, field: str, value: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if field == "head_sha":
            value = fx["scan_commit"]
        _mutate_qa(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_QA_BINDING" in _codes(proc)

    def test_invalid_qa_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["qa_path"], "{not valid json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C7_QA_RECORD_INVALID" in _codes(proc)


# ── AC-12 — C8 config + pinned sha self-check (I2) ─────────────────────


class TestConfigAndPinnedShaG4:
    def _assert_exit_2_no_side_effects(self, fx: dict, proc) -> None:
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g4-assessment-*.json")) == []
        assert len(_lines(fx["d"] / "transitions.jsonl")) == 4

    def test_missing_config_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(
            fx, config_path=fx["tmp"] / "missing-config.json", mode="--apply"
        )
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_bad_json_config_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        bad = _write(fx["tmp"] / "bad-config.json", "{bad json\n")
        proc = _run_gate(fx, config_path=bad, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_disabled_gate_exit_2_no_attempt(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        disabled = _make_config(
            fx["tmp"], fx["manifest"], enabled=False, name="disabled-config.json"
        )
        proc = _run_gate(fx, config_path=disabled, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_gate_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(fx["tmp"], gate_sha="0" * 64, name="bad-gate.json")
        config = _make_config(fx["tmp"], manifest, name="cfg-bad-gate.json")
        proc = _run_gate(fx, config_path=config, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_writer_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            fx["tmp"], writer_sha="0" * 64, name="bad-writer.json"
        )
        config = _make_config(fx["tmp"], manifest, name="cfg-bad-writer.json")
        proc = _run_gate(fx, config_path=config, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    @pytest.mark.parametrize("which", ["gate", "writer"])
    def test_manifest_missing_pinned_entry_exit_2(
        self, tmp_path: Path, which: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            fx["tmp"],
            include_gate=(which != "gate"),
            include_writer=(which != "writer"),
            name=f"missing-{which}.json",
        )
        config = _make_config(fx["tmp"], manifest, name=f"cfg-missing-{which}.json")
        proc = _run_gate(fx, config_path=config, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_missing_manifest_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["manifest"].unlink()
        proc = _run_gate(fx, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_bad_json_manifest_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["manifest"], "{bad manifest json\n")
        proc = _run_gate(fx, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_missing_facts_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(
            fx, facts_path=fx["tmp"] / "missing-facts.json", mode="--apply"
        )
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_bad_json_facts_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        bad = _write(fx["d"] / "automation" / "g4-facts-bad.json", "{bad facts\n")
        proc = _run_gate(fx, facts_path=bad, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_facts_outside_intent_dir_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write_json(fx["tmp"] / "outside-facts.json", fx["facts"])
        proc = _run_gate(fx, facts_path=outside, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_unknown_invoked_by_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, "--invoked-by", "nobody", mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    @pytest.mark.parametrize(
        "evidence",
        [[], ["spec.md", "not_a_token"], "spec.md", ["spec.md", 1], None],
        ids=["empty", "unknown_token", "not_list", "non_string", "null"],
    )
    def test_required_evidence_config_invalid_exit_2(
        self, tmp_path: Path, evidence
    ) -> None:
        fx = _make_fixture(tmp_path)
        if evidence is None:
            config = _make_config(fx["tmp"], fx["manifest"], name="cfg-bad-evid.json")
            cfg = json.loads(config.read_text(encoding="utf-8"))
            cfg["gates"]["G4"].pop("required_evidence")
            _write_json(config, cfg)
        else:
            config = _make_config(
                fx["tmp"],
                fx["manifest"],
                required_evidence=evidence,
                name="cfg-bad-evid.json",
            )
        proc = _run_gate(fx, config_path=config, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    @pytest.mark.parametrize("head", ["not-a-sha", "A" * 40, "a" * 39])
    def test_invalid_head_arg_exit_2(self, tmp_path: Path, head: str) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, head=head, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_apply_and_dry_run_conflict_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, "--dry-run", mode="--apply")
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g4-assessment-*.json")) == []


# ── AC-14 — writer record schema (self_test / scope / secret_scan) ─────


class TestWriterRecordSchemaG4:
    def test_validate_record_accepts_g4_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _validate_record(fx["qa_path"])
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert json.loads(proc.stdout)["ok"] is True

        # deviation approved by cto is also valid shape
        dev_rec = copy.deepcopy(fx["qa_rec"])
        dev_rec["scope"] = {
            "plan_match": False,
            "deviations": [_valid_deviation(fx["d"])],
        }
        dev_path = _write_json(fx["d"] / "records" / "g4-qa-accept-dev.json", dev_rec)
        proc2 = _validate_record(dev_path)
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr

    @pytest.mark.parametrize(
        "case",
        [
            "self_test_extra_key",
            "self_test_missing_command",
            "self_test_exit_1",
            "self_test_exit_true",
            "self_test_exit_float",
            "self_test_commit_bad",
            "self_test_log_sha_mismatch",
            "self_test_log_traversal",
            "secret_scan_missing_log",
            "secret_scan_exit_1",
            "scope_missing_deviations",
            "scope_plan_match_non_bool",
            "deviation_duplicate_id",
            "deviation_empty_summary",
            "deviation_missing_summary",
            "deviation_approved_by_role_mismatch",
            "deviation_approved_by_not_canonical",
            "deviation_approved_by_role_not_cto",
            "deviation_recorded_in_sha_mismatch",
            "deviation_extra_field",
            "scope_extra_field",
        ],
    )
    def test_validate_record_rejects_bad_g4_blocks(
        self, tmp_path: Path, case: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        rec = copy.deepcopy(fx["qa_rec"])

        if case == "self_test_extra_key":
            rec["self_test"]["extra"] = "x"
        elif case == "self_test_missing_command":
            rec["self_test"].pop("command")
        elif case == "self_test_exit_1":
            rec["self_test"]["exit_code"] = 1
        elif case == "self_test_exit_true":
            rec["self_test"]["exit_code"] = True
        elif case == "self_test_exit_float":
            rec["self_test"]["exit_code"] = 0.0
        elif case == "self_test_commit_bad":
            rec["self_test"]["commit"] = "XYZ"
        elif case == "self_test_log_sha_mismatch":
            rec["self_test"]["log"]["sha256"] = "0" * 64
        elif case == "self_test_log_traversal":
            rec["self_test"]["log"]["path"] = "../escape.log"
        elif case == "secret_scan_missing_log":
            rec["secret_scan"].pop("log")
        elif case == "secret_scan_exit_1":
            rec["secret_scan"]["exit_code"] = 1
        elif case == "scope_missing_deviations":
            rec["scope"].pop("deviations")
        elif case == "scope_plan_match_non_bool":
            rec["scope"]["plan_match"] = "yes"
        elif case == "deviation_duplicate_id":
            dev = _valid_deviation(fx["d"])
            rec["scope"] = {"plan_match": False, "deviations": [dev, dev]}
        elif case == "deviation_empty_summary":
            rec["scope"] = {
                "plan_match": False,
                "deviations": [_valid_deviation(fx["d"], summary="  ")],
            }
        elif case == "deviation_missing_summary":
            dev = _valid_deviation(fx["d"])
            dev.pop("summary")
            rec["scope"] = {"plan_match": False, "deviations": [dev]}
        elif case == "deviation_approved_by_role_mismatch":
            rec["scope"] = {
                "plan_match": False,
                "deviations": [
                    _valid_deviation(
                        fx["d"], approved_by={"id": "architect-songsak", "role": "ceo"}
                    )
                ],
            }
        elif case == "deviation_approved_by_not_canonical":
            rec["scope"] = {
                "plan_match": False,
                "deviations": [
                    _valid_deviation(fx["d"], approved_by={"id": "cto", "role": "cto"})
                ],
            }
        elif case == "deviation_approved_by_role_not_cto":
            rec["scope"] = {
                "plan_match": False,
                "deviations": [
                    _valid_deviation(fx["d"], approved_by={"id": "qa", "role": "qa"})
                ],
            }
        elif case == "deviation_recorded_in_sha_mismatch":
            dev = _valid_deviation(fx["d"])
            dev["recorded_in"]["sha256"] = "0" * 64
            rec["scope"] = {"plan_match": False, "deviations": [dev]}
        elif case == "deviation_extra_field":
            dev = _valid_deviation(fx["d"])
            dev["extra"] = "x"
            rec["scope"] = {"plan_match": False, "deviations": [dev]}
        elif case == "scope_extra_field":
            rec["scope"]["extra"] = "x"

        bad_path = _write_json(fx["d"] / "records" / f"bad-g4-record-{case}.json", rec)
        proc = _validate_record(bad_path)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        out = json.loads(proc.stdout)
        assert out["ok"] is False
        assert out["findings"]

    def test_n1_g5_record_without_g4_blocks_still_valid(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / "logs" / "g5-red.log", "red\n")
        _write(fx["d"] / "logs" / "g5-green.log", "green\n")
        g5_rec = {
            "schema_version": 1,
            "intent": INTENT,
            "gate": "G5",
            "verifier": {"id": "qa", "role": "qa"},
            "maker": {"id": "engineering-changful", "role": "engineering"},
            "verdict": "pass",
            "head_sha": fx["head"],
            "spec_version": SPEC_VERSION,
            "checked_at": "2026-12-15T10:00:00Z",
            "findings": {"blocking": 0, "non_blocking": 0, "items": []},
            "artifacts": [
                {
                    "path": "logs/g5-green.log",
                    "sha256": _sha_file(fx["d"] / "logs" / "g5-green.log"),
                }
            ],
            "red": {
                "commit": fx["scan_commit"],
                "command": ".venv/bin/python3 -m pytest tests/test_sdlc_gate_g5.py -q",
                "log": {
                    "path": "logs/g5-red.log",
                    "sha256": _sha_file(fx["d"] / "logs" / "g5-red.log"),
                },
                "exit_code": 1,
            },
            "green": {
                "commit": fx["head"],
                "log": {
                    "path": "logs/g5-green.log",
                    "sha256": _sha_file(fx["d"] / "logs" / "g5-green.log"),
                },
                "exit_code": 0,
            },
        }
        path = _write_json(fx["d"] / "records" / "g5-qa-verdict-test.json", g5_rec)
        proc = _validate_record(path)
        assert proc.returncode == 0, proc.stdout + proc.stderr


# ── AC-15 — writer automated G4 record enforcement ─────────────────────


class TestWriterAutomatedG4Record:
    def test_automated_g4_pass_requires_matching_qa_record(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g4_pass_entry(fx)
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "test"

        # negative variants on fresh fixtures (no side effects on first fixture)
        for name, mutate in (
            ("actor_record_null", lambda e: e["actor"].update({"record": None})),
            (
                "checker_record_null",
                lambda e: e["checker"][0].update({"record": None}),
            ),
            (
                "checker_role_drift",
                lambda e: e["checker"].__setitem__(
                    0,
                    {
                        "id": "cybersec-sai",
                        "role": "cybersec",
                        "record": e["checker"][0]["record"],
                    },
                ),
            ),
            (
                "verdict_not_pass_record",
                lambda e: e["checker"][0].update({"record": e["_alt_not_pass_ptr"]}),
            ),
            (
                "record_head_binding_mismatch",
                lambda e: (
                    e["actor"].update({"record": e["_alt_head_ptr"]}),
                    e["checker"][0].update({"record": e["_alt_head_ptr"]}),
                ),
            ),
            (
                "record_spec_binding_mismatch",
                lambda e: (
                    e["actor"].update({"record": e["_alt_spec_ptr"]}),
                    e["checker"][0].update({"record": e["_alt_spec_ptr"]}),
                ),
            ),
        ):
            sub = tmp_path / name
            sub.mkdir()
            fx2 = _make_fixture(sub)
            e2 = _g4_pass_entry(fx2)

            def _ptr(path: Path) -> dict:
                return {
                    "path": path.relative_to(fx2["d"]).as_posix(),
                    "sha256": _sha_file(path),
                }

            alt_not_pass = copy.deepcopy(fx2["qa_rec"])
            alt_not_pass["verdict"] = "pass-with-notes"
            e2["_alt_not_pass_ptr"] = _ptr(
                _write_json(
                    fx2["d"] / "records" / "g4-qa-accept-alt-not-pass.json",
                    alt_not_pass,
                )
            )

            alt_head = copy.deepcopy(fx2["qa_rec"])
            alt_head["head_sha"] = fx2["scan_commit"]
            e2["_alt_head_ptr"] = _ptr(
                _write_json(
                    fx2["d"] / "records" / "g4-qa-accept-alt-head.json", alt_head
                )
            )

            alt_spec = copy.deepcopy(fx2["qa_rec"])
            alt_spec["spec_version"] = "v0.2"
            e2["_alt_spec_ptr"] = _ptr(
                _write_json(
                    fx2["d"] / "records" / "g4-qa-accept-alt-spec.json", alt_spec
                )
            )

            mutate(e2)
            for key in list(e2):
                if key.startswith("_alt_"):
                    e2.pop(key)
            bad = _append_transition(fx2, e2)
            assert bad.returncode == 1, f"{name}: {bad.stdout}\n{bad.stderr}"
            assert json.loads(bad.stdout)["ok"] is False

    @pytest.mark.parametrize(
        "case",
        [
            "actor_role_qa",
            "actor_unknown_identity",
            "checker_role_engineering",
            "refs_head_null",
            "actor_record_null",
        ],
    )
    def test_g4_transition_rejects_role_drift_or_bad_record(
        self, tmp_path: Path, case: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g4_pass_entry(fx)
        if case == "actor_role_qa":
            entry["actor"] = {
                "id": "qa",
                "role": "qa",
                "record": entry["actor"]["record"],
            }
        elif case == "actor_unknown_identity":
            entry["actor"] = {
                "id": "unknown-agent",
                "role": "engineering",
                "record": entry["actor"]["record"],
            }
        elif case == "checker_role_engineering":
            entry["checker"][0] = {
                "id": "engineering-changful",
                "role": "engineering",
                "record": None,
            }
        elif case == "refs_head_null":
            entry["refs"]["head"] = None
        elif case == "actor_record_null":
            entry["actor"]["record"] = None
        proc = _append_transition(fx, entry)
        assert proc.returncode == 1, f"{case}: {proc.stdout}\n{proc.stderr}"
        assert json.loads(proc.stdout)["ok"] is False

"""Hook tests for scripts/sdlc-gate.py g6 — N=3 G6 (review -> deploy) gate.

INT-20261219-02 · spec v0.1 (approved 2026-12-19) · plan v0.1 (pinned sha 73076307…).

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
PR_NUMBER = 241
CI_RUN = 50500000001
INTENT_CHECK = "PR Intent / Spec Check"
FORBIDDEN_LABEL = "security-veto"
REQUIRED_CHECKS = [
    "Tests + Coverage Gate",
    "Config Lint (skills / agents / permissions)",
    "App smoke (ubuntu-latest)",
    "CodeQL",
]
CHECK_APP = {"CodeQL": 57789}
G6_EVIDENCE = [
    "spec.md",
    "plan.md",
    "SHA256SUMS.txt",
    "reviewer_record",
    "security_record",
    "g6_facts",
    "pr_commit_ref",
]
REVIEW_RECORD_REL = "records/g6-review-2026-12-19.json"
SECURITY_RECORD_REL = "records/g6-security-2026-12-19.json"
FACTS_REL = "automation/g6-facts-2026-12-19T181000Z.json"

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
    "G5": (
        "test",
        "review",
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
    return _write(path, json.dumps(obj, ensure_ascii=False))


def _env(extra=None) -> dict:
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
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q", "-b", "main", check=True)
    _write(repo / "README.md", "base commit\n")
    _git(repo, "add", "-A", check=True)
    _git(repo, "commit", "-q", "-m", "base", check=True)
    head = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    return repo, head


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
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/G6/hook-tests/",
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


def _make_identities(tmp_path: Path, extra_reviewers=()) -> Path:
    data = json.loads(IDENTITIES.read_text(encoding="utf-8"))
    identities = data["identities"]
    for rid in extra_reviewers:
        identities[rid] = {"role": "reviewer", "aliases": []}
    path = tmp_path / "identities.json"
    _write_json(path, data)
    return path


def _make_config(
    tmp_path: Path,
    manifest_path: Path,
    *,
    enabled: bool = True,
    min_reviewers: int = 1,
    required_checks=None,
    required_evidence=None,
    gate_roles=None,
    identities_file=None,
    name: str = "sdlc-loop.json",
) -> Path:
    real_cfg = json.loads(
        (REPO_ROOT / "config" / "sdlc-loop.json").read_text(encoding="utf-8")
    )
    gates = {
        g: {"enabled": False}
        for g in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8")
    }
    gates["G6"] = {
        "enabled": enabled,
        "min_reviewers": min_reviewers,
        "required_checks": list(
            REQUIRED_CHECKS if required_checks is None else required_checks
        ),
        "required_evidence": list(
            G6_EVIDENCE if required_evidence is None else required_evidence
        ),
    }
    cfg = {
        "schema_version": 1,
        "identities_file": str(identities_file or IDENTITIES),
        "rehearsal_manifest": str(manifest_path),
        "security": {"required_gates": ["G5", "G6"]},
        "gates": gates,
        "gate_roles": gate_roles if gate_roles is not None else real_cfg["gate_roles"],
    }
    path = tmp_path / name
    _write_json(path, cfg)
    return path


def _review_record(
    head: str,
    *,
    verifier=("minimal-change-engineer", "reviewer"),
    risk="standard",
    **overrides,
) -> dict:
    rec = {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G6",
        "verifier": {"id": verifier[0], "role": verifier[1]},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-19T18:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 2, "items": []},
        "artifacts": [],
        "risk": risk,
    }
    rec.update(overrides)
    return rec


def _security_record(head: str, **overrides) -> dict:
    rec = {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G6",
        "verifier": {"id": "cybersec-sai", "role": "cybersec"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-19T18:05:00Z",
        "severity_max": "low",
        "unresolved_high_critical": 0,
        "findings": {"blocking": 0, "non_blocking": 3, "items": []},
        "artifacts": [],
    }
    rec.update(overrides)
    return rec


def _default_facts(head: str) -> dict:
    checks = [
        {"name": INTENT_CHECK, "conclusion": "success", "app_id": APP_ID},
        {
            "name": "Security Veto Label Check",
            "conclusion": "success",
            "app_id": APP_ID,
        },
    ]
    bp_checks = []
    for name in REQUIRED_CHECKS:
        app = CHECK_APP.get(name, APP_ID)
        checks.append({"name": name, "conclusion": "success", "app_id": app})
        bp_checks.append({"context": name, "app_id": app})
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G6",
        "collected_by": "qa",
        "command": (
            f"gh pr view {PR_NUMBER} --json state,baseRefName,headRefOid,labels,files,number,url; "
            "gh api repos/Dr-SoloDev/axis-framework/commits/<head>/check-runs; "
            "gh api repos/Dr-SoloDev/axis-framework/branches/main/protection"
        ),
        "timestamp": "2026-12-19T18:10:00Z",
        "pr": PR_NUMBER,
        "head_sha": head,
        "state": "open",
        "base_ref": "main",
        "labels": [],
        "changed_files": [
            "scripts/sdlc-gate.py",
            "scripts/sdlc-transition.py",
            "tests/test_sdlc_gate_g6.py",
        ],
        "ci_run": CI_RUN,
        "checks": checks,
        "branch_protection": {"base_ref": "main", "required_checks": bp_checks},
    }


def _rebuild_sums(fx: dict) -> None:
    d = fx["d"]
    entries = []
    for rel in ("spec.md", "plan.md"):
        p = d / rel
        if p.is_file():
            entries.append((rel, _sha_file(p)))
    for p in sorted((d / "records").glob("g6-review*.json")):
        entries.append((p.relative_to(d).as_posix(), _sha_file(p)))
    for p in sorted((d / "records").glob("g6-security*.json")):
        entries.append((p.relative_to(d).as_posix(), _sha_file(p)))
    facts_rel = fx["facts_path"].relative_to(d).as_posix()
    if fx["facts_path"].is_file():
        entries.append((facts_rel, _sha_file(fx["facts_path"])))
    lines = [f"{sha}  {rel}" for rel, sha in entries]
    _write(d / "SHA256SUMS.txt", "\n".join(lines) + "\n")


def _make_fixture(
    tmp_path: Path,
    *,
    identities_file=None,
    config_kwargs: dict | None = None,
) -> dict:
    tmp_path.mkdir(parents=True, exist_ok=True)
    repo, head = _make_git_repo(tmp_path)
    d = tmp_path / INTENT
    d.mkdir()
    _write(
        d / "spec.md",
        f"# spec\n\n> **Intent:** {INTENT} · **Spec version:** {SPEC_VERSION} · **Status:** approved\n",
    )
    _write(d / "plan.md", "# plan\n")

    g5_sec_rel = "records/g5-security-fixture.json"
    g5_sec_rec = {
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
        "findings": {"blocking": 0, "non_blocking": 0, "items": []},
        "artifacts": [],
    }
    _write_json(d / g5_sec_rel, g5_sec_rec)
    g5_sec_ptr = {"path": g5_sec_rel, "sha256": _sha_file(d / g5_sec_rel)}

    lines = []
    for i, gate in enumerate(("G0", "G1", "G2", "G3", "G4", "G5")):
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
                    "security_record": g5_sec_ptr if gate == "G5" else None,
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

    review_rec = _review_record(head)
    review_rec["artifacts"] = [{"path": "spec.md", "sha256": _sha_file(d / "spec.md")}]
    review_path = _write_json(d / REVIEW_RECORD_REL, review_rec)
    security_rec = _security_record(head)
    security_rec["artifacts"] = [
        {"path": "spec.md", "sha256": _sha_file(d / "spec.md")}
    ]
    security_path = _write_json(d / SECURITY_RECORD_REL, security_rec)
    facts = _default_facts(head)
    facts_path = _write_json(d / FACTS_REL, facts)
    manifest = _make_manifest(tmp_path)
    config = _make_config(
        tmp_path,
        manifest,
        identities_file=identities_file,
        **(config_kwargs or {}),
    )

    fx = {
        "tmp": tmp_path,
        "repo": repo,
        "head": head,
        "d": d,
        "review_path": review_path,
        "security_path": security_path,
        "facts_path": facts_path,
        "config": config,
        "manifest": manifest,
        "review_rec": review_rec,
        "security_rec": security_rec,
        "facts": facts,
    }
    _rebuild_sums(fx)
    return fx


def _mutate_json(path: Path, fn) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    fn(obj)
    _write_json(path, obj)


def _mutate_review(fx: dict, fn) -> None:
    _mutate_json(fx["review_path"], fn)
    _rebuild_sums(fx)


def _mutate_security(fx: dict, fn) -> None:
    _mutate_json(fx["security_path"], fn)
    _rebuild_sums(fx)


def _mutate_facts(fx: dict, fn) -> None:
    _mutate_json(fx["facts_path"], fn)
    _rebuild_sums(fx)


def _restore_review(fx: dict) -> None:
    _write_json(fx["review_path"], fx["review_rec"])
    _rebuild_sums(fx)


def _restore_security(fx: dict) -> None:
    _write_json(fx["security_path"], fx["security_rec"])
    _rebuild_sums(fx)


def _restore_facts(fx: dict) -> None:
    _write_json(fx["facts_path"], fx["facts"])
    _rebuild_sums(fx)


def _add_reviewer(fx: dict, rel: str, rec: dict, *, rebuild=True) -> Path:
    p = _write_json(fx["d"] / rel, rec)
    if rebuild:
        _rebuild_sums(fx)
    return p


def _write_config_variant(fx: dict, name: str, fn) -> Path:
    cfg = json.loads(fx["config"].read_text(encoding="utf-8"))
    fn(cfg)
    p = fx["tmp"] / name
    _write_json(p, cfg)
    return p


def _waiver(d: Path, *, name="waiver-owner-2026-12-19.md", **overrides) -> dict:
    rel = f"records/{name}"
    p = _write(d / rel, "Owner waiver fixture\n")
    w = {
        "type": "waiver",
        "approver": "owner-dr-solodev",
        "reason": "accepted risk by Owner",
        "expires_at": "2099-12-31",
        "scope": f"G6 security veto — {INTENT}",
        "ref": {"path": rel, "sha256": _sha_file(p)},
    }
    w.update(overrides)
    return w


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
        "g6",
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


def _run_with_waiver(
    fx: dict, waiver: dict, *extra: str, mode: str | None = "--dry-run"
):
    path = _write_json(fx["tmp"] / "waiver.json", waiver)
    return _run_gate(fx, "--waiver", str(path), *extra, mode=mode)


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


# ── AC-1 / AC-2 / AC-14 — happy path ───────────────────────────────────


class TestHappyPathG6:
    def test_default_mode_is_dry_run_and_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["gate"] == "G6"
        assert out["mode"] == "dry_run"
        assert out["findings"] == []
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g6-assessment-*.json")) == []

    def test_apply_appends_valid_transition_and_assessment(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = _lines(fx["d"] / "transitions.jsonl")
        review_ptr = {
            "path": REVIEW_RECORD_REL,
            "sha256": _sha_file(fx["review_path"]),
        }
        security_ptr = {
            "path": SECURITY_RECORD_REL,
            "sha256": _sha_file(fx["security_path"]),
        }
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        lines = _lines(fx["d"] / "transitions.jsonl")
        assert len(lines) == len(before) + 1
        entry = json.loads(lines[-1])
        assert entry["schema_version"] == 1
        assert entry["intent"] == INTENT
        assert entry["gate"] == "G6"
        assert entry["from"] == "review" and entry["to"] == "deploy"
        assert entry["verdict"] == "pass"
        assert entry["recorded_by"] == "writer"
        assert entry["actor"] == {
            "id": "qa",
            "role": "qa",
            "record": review_ptr,
        }
        assert entry["checker"] == [
            {"id": "minimal-change-engineer", "role": "reviewer", "record": review_ptr},
            {"id": "cybersec-sai", "role": "cybersec", "record": security_ptr},
        ]
        assert entry["security_record"] == security_ptr
        assert entry["approval"] is None
        assert entry["refs"] == {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN}
        assert entry["automation"]["name"] == "sdlc-gate-g6"
        assert entry["automation"]["version"] == "0.1.0"
        assert entry["automation"]["script_sha256"] == _sha_file(GATE)
        assert entry["automation"]["invoked_by"] == "qa"
        assert entry["automation"]["attempts_log_sha256"] is None
        assert entry["prior_attempts"] == []
        assert entry["supersedes"] is None
        assert "sdlc-gate-g6" in entry["note"]
        artifact_paths = [a["path"] for a in entry["artifacts"]]
        assert REVIEW_RECORD_REL in artifact_paths
        assert SECURITY_RECORD_REL in artifact_paths
        assert FACTS_REL in artifact_paths
        assert any(p.startswith("automation/g6-assessment-") for p in artifact_paths)

        assessments = list((fx["d"] / "automation").glob("g6-assessment-*.json"))
        assert len(assessments) == 1
        assessment = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert assessment["result"] == "pass"
        assert assessment["gate"] == "G6"
        assert assessment["prior_attempts"] == []
        assert assessment["findings"] == []
        assert out["assessment_report"]["sha256"] == _sha_file(assessments[0])

        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "deploy"

    def test_pr_flag_equality(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, pr=PR_NUMBER)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        bad = _run_gate(fx, pr=999)
        assert bad.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(bad)

    def test_apply_fail_then_pass_links_prior_attempts(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["review_path"].unlink()
        _rebuild_sums(fx)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 1, first.stdout + first.stderr
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts_path.is_file()
        attempt_lines = _lines(attempts_path)
        assert len(attempt_lines) == 1
        attempt = json.loads(attempt_lines[0])
        assert attempt["attempt_id"] == f"{INTENT}-G6-1"
        assert attempt["verdict"] == "blocked"
        attempts_sha_before = _sha_bytes(attempts_path.read_bytes())

        _restore_review(fx)
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        out = _out(second)
        line_sha = _sha_bytes(attempt_lines[0].encode("utf-8"))
        expected_prior = [{"attempt_id": f"{INTENT}-G6-1", "entry_sha256": line_sha}]
        assert out["prior_attempts"] == expected_prior
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["prior_attempts"] == expected_prior
        assert entry["automation"]["attempts_log_sha256"] == attempts_sha_before
        assessments = sorted(
            (fx["d"] / "automation").glob("g6-assessment-*.json"),
            key=lambda p: p.stat().st_mtime,
        )
        pass_assessment = json.loads(assessments[-1].read_text(encoding="utf-8"))
        assert pass_assessment["prior_attempts"] == expected_prior
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "deploy"

    def test_supersede_replay_allows_second_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        g6_line = _lines(fx["d"] / "transitions.jsonl")[-1]
        g6_sha = _sha_bytes(g6_line.encode("utf-8"))
        superseded = {
            "schema_version": 1,
            "ts": "2026-12-19T06:00:00Z",
            "recorded_at": "2026-12-19T06:00:00Z",
            "intent": INTENT,
            "gate": "G6",
            "from": "review",
            "to": "deploy",
            "verdict": "superseded",
            "actor": {"id": "qa", "role": "qa", "record": None},
            "checker": [
                {"id": "minimal-change-engineer", "role": "reviewer", "record": None},
                {"id": "cybersec-sai", "role": "cybersec", "record": None},
            ],
            "security_record": None,
            "artifacts": [
                {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
            ],
            "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
            "approval": None,
            "automation": None,
            "recorded_by": "writer",
            "prior_attempts": [],
            "supersedes": {"sha256": g6_sha},
            "note": "replay correction fixture",
        }
        sup = _append_transition(fx, superseded)
        assert sup.returncode == 0, sup.stdout + sup.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "review"
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        val2 = _validation(fx["d"])
        assert val2.returncode == 0, val2.stdout + val2.stderr
        assert json.loads(val2.stdout)["cursor"] == "deploy"


# ── AC-3 — forced attempt (M1/I1) ──────────────────────────────────────


class TestApplyForcedAttemptG6:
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
        assert attempt["attempt_id"] == f"{INTENT}-G6-1"
        assert attempt["intent"] == INTENT
        assert attempt["gate"] == "G6"
        assert attempt["from"] == "review" and attempt["to"] == "deploy"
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
        assert attempt["automation"]["name"] == "sdlc-gate-g6"
        assert attempt["automation"]["version"] == "0.1.0"
        assert attempt["automation"]["script_sha256"] == _sha_file(GATE)
        assert attempt["automation"]["invoked_by"] == "qa"
        assert attempt["actor"] == {"id": "qa", "role": "qa", "record": None}
        assert attempt["checker"][0]["id"] == "minimal-change-engineer"
        assert attempt["checker"][0]["role"] == "reviewer"
        assert attempt["checker"][1]["id"] == "cybersec-sai"
        assert attempt["checker"][1]["role"] == "cybersec"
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
        assert ids == [f"{INTENT}-G6-1", f"{INTENT}-G6-2"]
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
        for flag in ("--no-attempt", "--skip-attempt"):
            proc = _run_gate(fx, flag, mode="--apply")
            assert proc.returncode == 2
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


# ── AC-11 — C1 sequence ────────────────────────────────────────────────


def _rewrite_transitions(fx: dict, entries: list[dict]) -> None:
    _write(
        fx["d"] / "transitions.jsonl",
        "\n".join(json.dumps(e) for e in entries) + "\n",
    )


class TestC1SequenceG6:
    def test_missing_g5_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines[:5]) + "\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C1_CURSOR_NOT_REVIEW" in codes
        assert "C1_G5_REQUIRED" in codes

    def test_cursor_not_review_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C1_CURSOR_NOT_REVIEW" in _codes(proc)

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
        assert _validation(fx["d"]).returncode == 0
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 1, second.stdout + second.stderr
        assert "C1_CURSOR_NOT_REVIEW" in _codes(second)
        assert _lines(fx["d"] / "transitions.jsonl") == transitions_after_first
        attempts = _lines(fx["d"] / "automation" / "gate-attempts.jsonl")
        assert len(attempts) == 1
        assert json.loads(attempts[0])["attempt_id"] == f"{INTENT}-G6-1"
        assert _validate_attempts(fx["d"]).returncode == 0


# ── AC-4 / AC-5 — C2 reviewer flow ─────────────────────────────────────


class TestC2ReviewerFlowG6:
    def test_single_reviewer_pass_allows(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_multiple_reviewer_records_all_pass_allow(self, tmp_path: Path) -> None:
        ident = _make_identities(tmp_path, extra_reviewers=("reviewer-two",))
        fx = _make_fixture(tmp_path, identities_file=ident)
        rec_b = _review_record(
            fx["head"], verifier=("reviewer-two", "reviewer"), risk="standard"
        )
        rec_b["artifacts"] = [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
        ]
        _add_reviewer(fx, "records/g6-review-2026-12-20.json", rec_b)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_missing_reviewer_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["review_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_REVIEWER_RECORD_MISSING" in codes
        assert "C7_CHECKER_REVIEWER_MISSING" in codes

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(
            fx,
            lambda r: r.update(
                {"maker": {"id": "minimal-change-engineer", "role": "reviewer"}}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SELF_APPROVAL" in _codes(proc)

    @pytest.mark.parametrize(
        "verifier",
        [
            {"id": "cybersec-sai", "role": "cybersec"},
            {"id": "architect-songsak", "role": "cto"},
            {"id": "qa", "role": "qa"},
            {"id": "qa", "role": "reviewer"},
            {"id": "nobody", "role": "reviewer"},
        ],
        ids=[
            "cybersec_role",
            "cto_role",
            "qa_role",
            "role_registry_mismatch",
            "unknown",
        ],
    )
    def test_wrong_checker_role_blocks_m4(self, tmp_path: Path, verifier: dict) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({"verifier": verifier}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("M4_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "maker",
        [
            {"id": "architect-songsak", "role": "cto"},
            {"id": "product-produck", "role": "product"},
            {"id": "qa", "role": "qa"},
            {"id": "minimal-change-engineer", "role": "reviewer"},
        ],
        ids=["cto", "product", "qa", "reviewer"],
    )
    def test_wrong_maker_role_blocks_m4(self, tmp_path: Path, maker: dict) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({"maker": maker}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("M4_") for c in _codes(proc))

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix", "veto"])
    def test_non_pass_reviewer_verdict_blocks(
        self, tmp_path: Path, verdict: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_VERDICT_NOT_PASS" in _codes(proc)

    def test_blocking_findings_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r["findings"].update({"blocking": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_BLOCKING_FINDINGS" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261219-98"),
            ("gate", "G5"),
            ("head_sha", "b" * 40),
            ("spec_version", "v0.2"),
        ],
    )
    def test_reviewer_binding_mismatch_blocks(
        self, tmp_path: Path, field: str, value: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_REVIEWER_BINDING" in _codes(proc)

    def test_invalid_reviewer_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["review_path"], "{bad json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_REVIEWER_RECORD_INVALID" in _codes(proc)

    @pytest.mark.parametrize(
        "mutate",
        [
            lambda r: r.pop("risk", None),
            lambda r: r.update({"risk": "critical"}),
            lambda r: r.update({"risk": 1}),
            lambda r: r.update({"risk": None}),
        ],
        ids=["missing", "bad_value", "int", "null"],
    )
    def test_risk_missing_or_invalid_blocks(self, tmp_path: Path, mutate) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert ("C2_RISK_MISSING" in codes) or ("C2_RISK_INVALID" in codes)

    def test_reviewer_record_override_omitting_discovered_record_blocks(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        bad = _review_record(fx["head"], verdict="needs-fix")
        bad["artifacts"] = [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
        ]
        _add_reviewer(fx, "records/g6-review-2026-12-20.json", bad)
        proc = _run_gate(
            fx, "--reviewer-record", str(fx["d"] / REVIEW_RECORD_REL), mode=None
        )
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_REVIEWER_RECORD_EXTRA" in _codes(proc)


# ── AC-6 — C2 min reviewers / high risk ────────────────────────────────


class TestC2MinReviewersG6:
    def test_min_reviewers_two_requires_two_distinct_reviewers(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path, config_kwargs={"min_reviewers": 2})
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_MIN_REVIEWERS" in _codes(proc)

    def test_high_risk_requires_two_distinct_reviewers(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({"risk": "high"}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_MIN_REVIEWERS" in _codes(proc)

    def test_high_risk_with_two_reviewers_allows(self, tmp_path: Path) -> None:
        ident = _make_identities(tmp_path, extra_reviewers=("reviewer-two",))
        fx = _make_fixture(tmp_path, identities_file=ident)
        _mutate_review(fx, lambda r: r.update({"risk": "high"}))
        rec_b = _review_record(
            fx["head"], verifier=("reviewer-two", "reviewer"), risk="standard"
        )
        rec_b["artifacts"] = [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
        ]
        _add_reviewer(fx, "records/g6-review-2026-12-20.json", rec_b)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_duplicate_reviewer_id_counts_once_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path, config_kwargs={"min_reviewers": 2})
        rec_b = _review_record(fx["head"])
        rec_b["artifacts"] = [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
        ]
        _add_reviewer(fx, "records/g6-review-2026-12-20.json", rec_b)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_MIN_REVIEWERS" in _codes(proc)


# ── AC-7 — C3/I6 facts binding + I3 required checks ────────────────────


class TestI6FactsBindingG6:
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
        _mutate_facts(fx, lambda f: f.update({"head_sha": "b" * 40}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_HEAD_MISMATCH" in _codes(proc)

    def test_pr_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"pr": PR_NUMBER + 1}))
        proc = _run_gate(fx, mode=None, pr=PR_NUMBER)
        assert proc.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(proc)

    def test_gate_not_g6_blocks(self, tmp_path: Path) -> None:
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
        ["unknown-person", "qa-team", "@qa", "engineering", "10-qa"],
        ids=[
            "unknown",
            "alias_qa",
            "alias_at_qa",
            "alias_engineering",
            "alias_qa_team",
        ],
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
        "value", ["2026-12-19 18:10:00", "yesterday", "2026-12-19T18:10:00"]
    )
    def test_invalid_timestamp_blocks(self, tmp_path: Path, value: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"timestamp": value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I6_TIMESTAMP" in _codes(proc)

    @pytest.mark.parametrize("mutation", ["drop", "bool", "zero", "string", "negative"])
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


class TestC3RequiredChecksG6:
    def test_i3_required_checks_equality_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f["branch_protection"].update(
                {
                    "required_checks": [
                        {"context": "Tests + Coverage Gate", "app_id": APP_ID},
                        {
                            "context": "Config Lint (skills / agents / permissions)",
                            "app_id": APP_ID,
                        },
                        {"context": "App smoke (ubuntu-latest)", "app_id": APP_ID},
                        {"context": "Different Check", "app_id": APP_ID},
                    ]
                }
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "I3_REQUIRED_CHECKS_MISMATCH" in _codes(proc)

    def test_required_check_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(
            fx,
            lambda f: f.update(
                {
                    "checks": [
                        c for c in f["checks"] if c["name"] != "Tests + Coverage Gate"
                    ]
                }
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_CHECK_MISSING" in _codes(proc)

    def test_required_check_not_success_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == "Tests + Coverage Gate":
                    c["conclusion"] = "failure"

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_CHECK_NOT_SUCCESS" in _codes(proc)

    def test_required_check_app_id_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == "Tests + Coverage Gate":
                    c["app_id"] = 99999

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_APP_ID_MISMATCH" in _codes(proc)


# ── AC-8 — C4 compensating control ─────────────────────────────────────


class TestC4CompensatingG6:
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
        codes = _codes(proc)
        assert any(c.startswith("C4_PR_INTENT_CHECK_") for c in codes)
        if app is not None:
            assert "C4_PR_INTENT_CHECK_APP_ID" in codes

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


# ── AC-9 — C5 security record / veto hook / waiver M5 ──────────────────


class TestC5SecurityAndWaiverG6:
    def test_security_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["security_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C5_SECURITY_RECORD_MISSING" in codes
        assert "C7_CHECKER_CYBERSEC_MISSING" in codes

    def test_security_record_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write_json(
            fx["d"] / "records" / "g6-security-2026-12-20.json", fx["security_rec"]
        )
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECURITY_RECORD_AMBIGUOUS" in _codes(proc)

    @pytest.mark.parametrize(
        "verifier",
        [
            {"id": "minimal-change-engineer", "role": "reviewer"},
            {"id": "cybersec-sai", "role": "reviewer"},
            {"id": "qa", "role": "qa"},
            {"id": "@cybersec-sai", "role": "cybersec"},
            {"id": "nobody", "role": "cybersec"},
        ],
        ids=[
            "reviewer_role",
            "role_registry_mismatch",
            "qa_role",
            "alias_only",
            "unknown",
        ],
    )
    def test_security_verifier_role_blocks(
        self, tmp_path: Path, verifier: dict
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verifier": verifier}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(
            c.startswith("C5_SECURITY_") or c.startswith("M4_") for c in _codes(proc)
        )

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261219-98"),
            ("gate", "G5"),
            ("head_sha", "b" * 40),
            ("spec_version", "v0.2"),
        ],
    )
    def test_security_record_binding_mismatch_blocks(
        self, tmp_path: Path, field: str, value: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SECURITY_BINDING" in _codes(proc)

    def test_security_veto_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECURITY_VETO" in _codes(proc)

    def test_unresolved_high_critical_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_UNRESOLVED_HIGH_CRITICAL" in _codes(proc)

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix"])
    def test_security_not_pass_blocks(self, tmp_path: Path, verdict: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECURITY_NOT_PASS" in _codes(proc)

    def test_security_veto_label_blocks_no_waiver(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"labels": [FORBIDDEN_LABEL]}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_VETO_LABEL_PRESENT" in _codes(proc)
        # valid Owner waiver must NOT override the label block
        w = _waiver(fx["d"])
        proc2 = _run_with_waiver(fx, w, mode=None)
        assert proc2.returncode == 1, proc2.stdout + proc2.stderr
        assert "C5_VETO_LABEL_PRESENT" in _codes(proc2)

    def test_valid_owner_waiver_allows_security_veto(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"])
        dry = _run_with_waiver(fx, w, mode=None)
        assert dry.returncode == 0, dry.stdout + dry.stderr
        out = _out(dry)
        assert out["result"] == "pass"
        assert out["waiver"] == w
        applied = _run_with_waiver(fx, w, mode="--apply")
        assert applied.returncode == 0, applied.stdout + applied.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["approval"] == w
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "deploy"

    def test_valid_owner_waiver_allows_unresolved_high_critical(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"unresolved_high_critical": 1}))
        w = _waiver(fx["d"])
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_waiver_from_facts_works(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"])
        _mutate_facts(fx, lambda f: f.update({"waiver": w}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_invalid_waiver_missing_expires_at_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"])
        w.pop("expires_at")
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("M5_WAIVER_") for c in _codes(proc))

    def test_expired_waiver_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"], expires_at="2020-01-01")
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1
        assert "M5_WAIVER_EXPIRED" in _codes(proc)

    @pytest.mark.parametrize(
        "approver", ["qa", "architect-songsak", "nobody"], ids=["qa", "cto", "unknown"]
    )
    def test_waiver_non_owner_approver_blocks(
        self, tmp_path: Path, approver: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"], approver=approver)
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("M5_WAIVER_") for c in _codes(proc))

    def test_waiver_non_canonical_approver_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"], approver="owner")
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "M5_WAIVER_APPROVER" in _codes(proc)

    def test_waiver_ref_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"])
        w["ref"]["sha256"] = "0" * 64
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("M5_WAIVER_") for c in _codes(proc))

    def test_waiver_does_not_override_reviewer_block(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(fx, lambda r: r.update({"verdict": "needs-fix"}))
        w = _waiver(fx["d"])
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_VERDICT_NOT_PASS" in _codes(proc)
        _restore_review(fx)
        _mutate_facts(fx, lambda f: f.update({"state": "closed"}))
        proc2 = _run_with_waiver(fx, w, mode=None)
        assert proc2.returncode == 1
        assert "I6_PR_STATE" in _codes(proc2)

    def test_invalid_security_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["security_path"], "{bad json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SECURITY_RECORD_INVALID" in _codes(proc)

    def test_valid_waiver_with_missing_security_record_still_blocks(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        fx["security_path"].unlink()
        _rebuild_sums(fx)
        w = _waiver(fx["d"])
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SECURITY_RECORD_MISSING" in _codes(proc)

    @pytest.mark.parametrize("case", ["role_drift", "invalid_json"])
    def test_valid_waiver_with_invalid_or_role_drift_security_record_still_blocks(
        self, tmp_path: Path, case: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if case == "role_drift":
            _mutate_security(
                fx,
                lambda r: r.update(
                    {"verifier": {"id": "minimal-change-engineer", "role": "reviewer"}}
                ),
            )
        else:
            _write(fx["security_path"], "{bad json\n")
            _rebuild_sums(fx)
        w = _waiver(fx["d"])
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert any(
            c.startswith("C5_SECURITY_ROLE")
            or c.startswith("C5_SECURITY_RECORD_INVALID")
            or c.startswith("M4_")
            for c in codes
        )

    def test_valid_waiver_with_unbound_security_record_still_blocks(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"head_sha": "b" * 40}))
        w = _waiver(fx["d"])
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SECURITY_BINDING" in _codes(proc)


# ── AC-10 — C6 evidence bundle ─────────────────────────────────────────


def _drop_sums_line(fx: dict, needle: str) -> None:
    sums_path = fx["d"] / "SHA256SUMS.txt"
    keep = [
        line
        for line in sums_path.read_text(encoding="utf-8").splitlines()
        if needle not in line
    ]
    _write(sums_path, "\n".join(keep) + "\n")


class TestC6EvidenceBundleG6:
    def test_sha256sums_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "SHA256SUMS.txt").unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_SHA256SUMS_MISSING" in _codes(proc)

    def test_sha256sums_missing_entry_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _drop_sums_line(fx, REVIEW_RECORD_REL)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C6_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_evidence_file_deleted_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["security_path"].unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C6_EVIDENCE_MISSING" in _codes(proc)

    def test_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["review_path"], "a", encoding="utf-8") as fh:
            fh.write("\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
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
        link = fx["d"] / "automation" / "escape.log"
        os.symlink(outside, link)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write(f"{_sha_file(outside)}  automation/escape.log\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C6_PATH_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "token,needle",
        [
            ("spec.md", "  spec.md"),
            ("plan.md", "  plan.md"),
            ("reviewer_record", REVIEW_RECORD_REL),
            ("security_record", SECURITY_RECORD_REL),
            ("g6_facts", FACTS_REL),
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

    def test_all_reviewer_records_must_be_in_sums_blocks(self, tmp_path: Path) -> None:
        ident = _make_identities(tmp_path, extra_reviewers=("reviewer-two",))
        fx = _make_fixture(tmp_path, identities_file=ident)
        rec_b = _review_record(
            fx["head"], verifier=("reviewer-two", "reviewer"), risk="standard"
        )
        rec_b["artifacts"] = [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")}
        ]
        _add_reviewer(fx, "records/g6-review-2026-12-20.json", rec_b, rebuild=False)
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


# ── AC-12 — C7 maker≠checker + audit-log guard ─────────────────────────


class TestC7MakerCheckerM4G6:
    def test_entry_requires_reviewer_and_cybersec_checkers(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        roles = [c["role"] for c in entry["checker"]]
        assert "reviewer" in roles and "cybersec" in roles

        sub = tmp_path / "missing_reviewer"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        fx2["review_path"].unlink()
        _rebuild_sums(fx2)
        proc = _run_gate(fx2, mode=None)
        assert proc.returncode == 1
        assert "C7_CHECKER_REVIEWER_MISSING" in _codes(proc)

        sub2 = tmp_path / "missing_cybersec"
        sub2.mkdir()
        fx3 = _make_fixture(sub2)
        fx3["security_path"].unlink()
        _rebuild_sums(fx3)
        proc3 = _run_gate(fx3, mode=None)
        assert proc3.returncode == 1
        assert "C7_CHECKER_CYBERSEC_MISSING" in _codes(proc3)

    def test_actor_is_qa_role_qa(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["actor"]["id"] == "qa"
        assert entry["actor"]["role"] == "qa"
        assert entry["actor"]["id"] not in {c["id"] for c in entry["checker"]}
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr

        sub = tmp_path / "drift"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        cfg = _write_config_variant(
            fx2,
            "cfg-maker-drift.json",
            lambda c: c["gate_roles"]["G6"].update({"maker_roles": ["engineering"]}),
        )
        proc = _run_gate(fx2, config_path=cfg, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_ACTOR_INVALID" in _codes(proc)

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(
            fx,
            lambda r: r.update({"maker": {"id": "cybersec-sai", "role": "cybersec"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_SELF_APPROVAL" in _codes(proc)

    def test_reviewer_and_cybersec_ids_distinct_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_review(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "cybersec-sai", "role": "cybersec"}}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_SELF_APPROVAL" in _codes(proc)

    @pytest.mark.parametrize(
        "path",
        [
            "transitions.jsonl",
            "automation/gate-attempts.jsonl",
            "records/../transitions.jsonl",
        ],
        ids=["transitions", "attempts", "normalized_dotdot"],
    )
    def test_audit_log_artifact_in_record_blocks(
        self, tmp_path: Path, path: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if path == "automation/gate-attempts.jsonl":
            _write(fx["d"] / path, '{"schema_version": 1}\n')
        target = fx["d"] / path
        resolved = target.resolve()
        # for dotdot path, resolve may fail if path invalid; use existing file
        if not resolved.is_file():
            resolved = fx["d"] / "transitions.jsonl"
            art_path = path
        else:
            art_path = path
        art = {"path": art_path, "sha256": _sha_file(resolved)}
        _mutate_review(fx, lambda r: r["artifacts"].append(art))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_AUDIT_LOG_ARTIFACT" in _codes(proc)

    def test_audit_log_artifact_symlink_alias_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        alias = fx["d"] / "records" / "audit-alias.jsonl"
        os.symlink(fx["d"] / "transitions.jsonl", alias)
        art = {
            "path": "records/audit-alias.jsonl",
            "sha256": _sha_file(fx["d"] / "transitions.jsonl"),
        }
        _mutate_review(fx, lambda r: r["artifacts"].append(art))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_AUDIT_LOG_ARTIFACT" in _codes(proc)

    def test_audit_log_artifact_in_waiver_ref_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        w = _waiver(fx["d"])
        w["ref"] = {
            "path": "transitions.jsonl",
            "sha256": _sha_file(fx["d"] / "transitions.jsonl"),
        }
        proc = _run_with_waiver(fx, w, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_AUDIT_LOG_ARTIFACT" in _codes(proc)


# ── AC-13 — C8 config + pinned sha self-check (I2) ─────────────────────


class TestConfigAndPinnedShaG6:
    def _assert_exit_2_no_side_effects(self, fx: dict, proc) -> None:
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g6-assessment-*.json")) == []
        assert len(_lines(fx["d"] / "transitions.jsonl")) == 6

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
        fx = _make_fixture(tmp_path, config_kwargs={"enabled": False})
        proc = _run_gate(fx, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_gate_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(fx["tmp"], gate_sha="0" * 64, name="bad-gate.json")
        cfg = _write_config_variant(
            fx,
            "cfg-bad-gate.json",
            lambda c: c.update({"rehearsal_manifest": str(manifest)}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_writer_sha_mismatch_exit_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        manifest = _make_manifest(
            fx["tmp"], writer_sha="0" * 64, name="bad-writer.json"
        )
        cfg = _write_config_variant(
            fx,
            "cfg-bad-writer.json",
            lambda c: c.update({"rehearsal_manifest": str(manifest)}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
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
        cfg = _write_config_variant(
            fx,
            f"cfg-missing-{which}.json",
            lambda c: c.update({"rehearsal_manifest": str(manifest)}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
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
        bad = _write(fx["d"] / "automation" / "g6-facts-bad.json", "{bad facts\n")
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
        [[], ["spec.md", "not_a_token"], "spec.md", ["spec.md", 1]],
        ids=["empty", "unknown_token", "not_list", "non_string"],
    )
    def test_required_evidence_config_invalid_exit_2(
        self, tmp_path: Path, evidence
    ) -> None:
        fx = _make_fixture(tmp_path)
        cfg = _write_config_variant(
            fx,
            "cfg-bad-evidence.json",
            lambda c: c["gates"]["G6"].update({"required_evidence": evidence}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    @pytest.mark.parametrize(
        "value", [0, True, "1", -1], ids=["zero", "bool", "string", "negative"]
    )
    def test_min_reviewers_config_invalid_exit_2(self, tmp_path: Path, value) -> None:
        fx = _make_fixture(tmp_path)
        cfg = _write_config_variant(
            fx,
            "cfg-bad-min.json",
            lambda c: c["gates"]["G6"].update({"min_reviewers": value}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

    def test_min_reviewers_absent_defaults_to_one_allows(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        cfg = _write_config_variant(
            fx,
            "cfg-absent-min.json",
            lambda c: c["gates"]["G6"].pop("min_reviewers", None),
        )
        proc = _run_gate(fx, config_path=cfg, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "checks",
        [[], ["A", "A"], "CodeQL", ["ok", 1], [""]],
        ids=["empty", "duplicate", "not_list", "non_string", "empty_string"],
    )
    def test_required_checks_config_invalid_exit_2(
        self, tmp_path: Path, checks
    ) -> None:
        fx = _make_fixture(tmp_path)
        cfg = _write_config_variant(
            fx,
            "cfg-bad-checks.json",
            lambda c: c["gates"]["G6"].update({"required_checks": checks}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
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
        assert list((fx["d"] / "automation").glob("g6-assessment-*.json")) == []


# ── AC-15 — writer record schema (risk) ────────────────────────────────


class TestWriterRecordSchemaG6:
    def test_validate_record_accepts_risk_on_reviewer_and_security_records(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        ok = _validate_record(fx["review_path"])
        assert ok.returncode == 0, ok.stdout + ok.stderr
        high = copy.deepcopy(fx["review_rec"])
        high["risk"] = "high"
        high_path = _write_json(fx["d"] / "records" / "g6-review-high.json", high)
        assert _validate_record(high_path).returncode == 0

        sec = copy.deepcopy(fx["security_rec"])
        sec["risk"] = "high"
        sec_path = _write_json(fx["d"] / "records" / "g6-security-risk.json", sec)
        ok_sec = _validate_record(sec_path)
        assert ok_sec.returncode == 0, ok_sec.stdout + ok_sec.stderr

    @pytest.mark.parametrize("risk", ["critical", "STANDARD", 1, None, ["standard"]])
    def test_validate_record_rejects_bad_risk(self, tmp_path: Path, risk) -> None:
        fx = _make_fixture(tmp_path)
        rec = copy.deepcopy(fx["review_rec"])
        rec["risk"] = risk
        bad_path = _write_json(fx["d"] / "records" / "g6-review-bad-risk.json", rec)
        proc = _validate_record(bad_path)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        out = json.loads(proc.stdout)
        assert out["ok"] is False
        assert any(f.get("rule") == "RECORD_RISK" for f in out["findings"])

    def test_existing_n1_n2_records_still_valid(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / "logs" / "g5-red.log", "red\n")
        _write(fx["d"] / "logs" / "g5-green.log", "green\n")
        _write(fx["d"] / "logs" / "g4-self-test.log", "self-test\n")
        _write(fx["d"] / "logs" / "g4-secret-scan.log", "masked scan\n")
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
                "commit": "a" * 40,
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
        g5_path = _write_json(fx["d"] / "records" / "g5-qa-verdict-test.json", g5_rec)
        assert _validate_record(g5_path).returncode == 0

        g4_rec = {
            "schema_version": 1,
            "intent": INTENT,
            "gate": "G4",
            "verifier": {"id": "qa", "role": "qa"},
            "maker": {"id": "engineering-changful", "role": "engineering"},
            "verdict": "pass",
            "head_sha": fx["head"],
            "spec_version": SPEC_VERSION,
            "checked_at": "2026-12-19T10:20:00Z",
            "findings": {"blocking": 0, "non_blocking": 0, "items": []},
            "artifacts": [],
            "scope": {"plan_match": True, "deviations": []},
            "self_test": {
                "command": ".venv/bin/python3 -m pytest tests/test_sdlc_gate_g4.py -q",
                "commit": fx["head"],
                "exit_code": 0,
                "log": {
                    "path": "logs/g4-self-test.log",
                    "sha256": _sha_file(fx["d"] / "logs" / "g4-self-test.log"),
                },
            },
            "secret_scan": {
                "command": "bash scripts/secret-history-scan.sh --current",
                "commit": fx["head"],
                "exit_code": 0,
                "log": {
                    "path": "logs/g4-secret-scan.log",
                    "sha256": _sha_file(fx["d"] / "logs" / "g4-secret-scan.log"),
                },
            },
        }
        g4_path = _write_json(fx["d"] / "records" / "g4-qa-accept-test.json", g4_rec)
        ok4 = _validate_record(g4_path)
        assert ok4.returncode == 0, ok4.stdout + ok4.stderr


# ── AC-16 — writer automated G6 record + waiver exception ──────────────


def _g6_pass_entry(fx: dict) -> dict:
    review_ptr = {"path": REVIEW_RECORD_REL, "sha256": _sha_file(fx["review_path"])}
    security_ptr = {
        "path": SECURITY_RECORD_REL,
        "sha256": _sha_file(fx["security_path"]),
    }
    return {
        "schema_version": 1,
        "ts": "2026-12-19T06:00:00Z",
        "recorded_at": "2026-12-19T06:00:00Z",
        "intent": INTENT,
        "gate": "G6",
        "from": "review",
        "to": "deploy",
        "verdict": "pass",
        "actor": {"id": "qa", "role": "qa", "record": review_ptr},
        "checker": [
            {
                "id": "minimal-change-engineer",
                "role": "reviewer",
                "record": review_ptr,
            },
            {"id": "cybersec-sai", "role": "cybersec", "record": security_ptr},
        ],
        "security_record": security_ptr,
        "artifacts": [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")},
            review_ptr,
            security_ptr,
        ],
        "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
        "approval": None,
        "automation": {
            "name": "sdlc-gate-g6",
            "version": "0.1.0",
            "script_sha256": "a" * 64,
            "invoked_by": "qa",
            "attempts_log_sha256": None,
        },
        "recorded_by": "writer",
        "prior_attempts": [],
        "supersedes": None,
        "note": "writer automated G6 record fixture",
    }


class TestWriterAutomatedG6Record:
    def test_automated_g6_pass_requires_matching_reviewer_and_security_records(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g6_pass_entry(fx)
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "deploy"

        cases = [
            ("actor_record_null", lambda e: e["actor"].update({"record": None})),
            (
                "security_checker_record_null",
                lambda e: e["checker"][1].update({"record": None}),
            ),
            (
                "reviewer_checker_record_null",
                lambda e: e["checker"][0].update({"record": None}),
            ),
        ]
        # explicit non-pass reviewer record case via alt record
        sub = tmp_path / "reviewer_non_pass"
        sub.mkdir()
        fx_r = _make_fixture(sub)
        alt = copy.deepcopy(fx_r["review_rec"])
        alt["verdict"] = "pass-with-notes"
        alt_path = _write_json(fx_r["d"] / "records" / "g6-review-alt.json", alt)
        alt_ptr = {
            "path": "records/g6-review-alt.json",
            "sha256": _sha_file(alt_path),
        }
        e_r = _g6_pass_entry(fx_r)
        e_r["checker"][0]["record"] = alt_ptr
        e_r["actor"]["record"] = alt_ptr
        bad_r = _append_transition(fx_r, e_r)
        assert bad_r.returncode == 1, bad_r.stdout + bad_r.stderr

        for name, mutate in cases:
            subd = tmp_path / name
            subd.mkdir()
            fxn = _make_fixture(subd)
            e = _g6_pass_entry(fxn)
            mutate(e)
            bad = _append_transition(fxn, e)
            assert bad.returncode == 1, f"{name}: {bad.stdout}\n{bad.stderr}"

    def test_automated_g6_rejects_role_drift_or_bad_record(
        self, tmp_path: Path
    ) -> None:
        cases = [
            "actor_role_drift",
            "checker_role_drift",
            "refs_head_null",
            "record_binding",
        ]
        for case in cases:
            sub = tmp_path / case
            sub.mkdir()
            fx = _make_fixture(sub)
            entry = _g6_pass_entry(fx)
            if case == "actor_role_drift":
                entry["actor"] = {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": entry["actor"]["record"],
                }
            elif case == "checker_role_drift":
                entry["checker"][0] = {
                    "id": "minimal-change-engineer",
                    "role": "cybersec",
                    "record": entry["checker"][0]["record"],
                }
            elif case == "refs_head_null":
                entry["refs"]["head"] = None
            else:
                alt = copy.deepcopy(fx["review_rec"])
                alt["head_sha"] = "b" * 40
                alt_path = _write_json(
                    fx["d"] / "records" / "g6-review-alt-head.json", alt
                )
                ptr = {
                    "path": "records/g6-review-alt-head.json",
                    "sha256": _sha_file(alt_path),
                }
                entry["actor"]["record"] = ptr
                entry["checker"][0]["record"] = ptr
            bad = _append_transition(fx, entry)
            assert bad.returncode == 1, f"{case}: {bad.stdout}\n{bad.stderr}"

    def _veto_fixture(self, tmp_path: Path, sub: str) -> dict:
        d = tmp_path / sub
        d.mkdir()
        fx = _make_fixture(d)
        _mutate_security(fx, lambda r: r.update({"verdict": "veto"}))
        return fx

    def test_automated_g6_waiver_allows_non_pass_cybersec_checker(
        self, tmp_path: Path
    ) -> None:
        fx = self._veto_fixture(tmp_path, "waiver_ok")
        entry = _g6_pass_entry(fx)
        entry["approval"] = _waiver(fx["d"])
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "deploy"

    def test_automated_g6_non_pass_cybersec_without_approval_rejected(
        self, tmp_path: Path
    ) -> None:
        fx = self._veto_fixture(tmp_path, "waiver_missing")
        entry = _g6_pass_entry(fx)
        bad = _append_transition(fx, entry)
        assert bad.returncode == 1, bad.stdout + bad.stderr

    def test_waiver_does_not_skip_binding_or_role_checks(self, tmp_path: Path) -> None:
        # valid waiver + security record with wrong head binding -> reject
        fx = self._veto_fixture(tmp_path, "binding")
        alt = copy.deepcopy(fx["security_rec"])
        alt["verdict"] = "veto"
        alt["head_sha"] = "b" * 40
        alt_path = _write_json(fx["d"] / "records" / "g6-security-alt.json", alt)
        alt_ptr = {
            "path": "records/g6-security-alt.json",
            "sha256": _sha_file(alt_path),
        }
        entry = _g6_pass_entry(fx)
        entry["security_record"] = alt_ptr
        entry["checker"][1]["record"] = alt_ptr
        entry["approval"] = _waiver(fx["d"])
        bad = _append_transition(fx, entry)
        assert bad.returncode == 1, bad.stdout + bad.stderr

        # valid waiver + checker role drift -> reject
        fx2 = self._veto_fixture(tmp_path, "role_drift")
        entry2 = _g6_pass_entry(fx2)
        entry2["checker"][1] = {
            "id": "cybersec-sai",
            "role": "reviewer",
            "record": entry2["checker"][1]["record"],
        }
        entry2["approval"] = _waiver(fx2["d"])
        bad2 = _append_transition(fx2, entry2)
        assert bad2.returncode == 1, bad2.stdout + bad2.stderr

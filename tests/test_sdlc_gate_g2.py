"""Hook tests for scripts/sdlc-gate.py g2 — N=5 G2 (spec -> plan) structural gate.

INT-20261220-02 · spec v0.1 (approved 2026-12-20) · plan v0.1.

Hermetic: tmp git repo + tmp intent dir fixtures + subprocess CLI.
No network, no skips, no xfail.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE = REPO_ROOT / "scripts" / "sdlc-gate.py"
WRITER = REPO_ROOT / "scripts" / "sdlc-transition.py"
IDENTITIES = REPO_ROOT / "config" / "sdlc-identities.json"

INTENT = "INT-20261220-97"
SPEC_VERSION = "v0.1"
APP_ID = 15368
PR_NUMBER = 246
CI_RUN = 50500000003
INTENT_CHECK = "PR Intent / Spec Check"
FORBIDDEN_LABEL = "security-veto"
STATEMENT = "structural only — judgment ยังเป็น Product/CTO/CyberSec"
REQUIRED_CHECKS = [
    "Tests + Coverage Gate",
    "Config Lint (skills / agents / permissions)",
    "App smoke (ubuntu-latest)",
    "CodeQL",
]
CHECK_APP = {"CodeQL": 57789}
G2_EVIDENCE = [
    "spec.md",
    "SHA256SUMS.txt",
    "cto_record",
    "cybersec_record",
    "g2_facts",
    "pr_commit_ref",
]
CTO_REL = "records/g2-cto-2026-12-20.json"
CYBERSEC_REL = "records/g2-cybersec-2026-12-20.json"
CEO_REL = "records/g2-ceo-2026-12-20.json"
FACTS_REL = "automation/g2-facts-2026-12-20T060500Z.json"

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
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/G2/hook-tests/",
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
    enabled: bool = True,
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
    gates["G2"] = {
        "enabled": enabled,
        "required_checks": list(
            REQUIRED_CHECKS if required_checks is None else required_checks
        ),
        "required_evidence": list(
            G2_EVIDENCE if required_evidence is None else required_evidence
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


def _spec_text(version: str = SPEC_VERSION, acs=("AC-1", "AC-2", "AC-3")) -> str:
    acs = list(acs)
    rows = [
        f"| {ac} | fixture given {i + 1} | fixture when {i + 1} | "
        f"fixture then {i + 1} | `TestFixtureG2::test_case_{i}` |"
        for i, ac in enumerate(acs)
    ]
    table = "\n".join(
        [
            "| # | Given | When | Then | Test |",
            "|:-:|:------|:-----|:-----|:-----|",
            *rows,
        ]
    )
    return (
        "# spec — fixture\n\n"
        f"> **Intent:** {INTENT} · **Spec version:** {version} · **Status:** approved\n\n"
        "---\n\n"
        "## 1. Summary\n\n"
        "Fixture spec for the G2 structural gate.\n\n"
        "## 2. เป้าหมาย / ไม่ใช่เป้าหมาย\n\n"
        "**เป้าหมาย:**\n"
        "- fixture goal\n\n"
        "**ไม่ใช่เป้าหมาย:**\n"
        "- fixture non-goal\n\n"
        "## 3. Acceptance criteria\n\n"
        f"{table}\n\n"
        "## 4. Security (บังคับ)\n\n"
        "- **Asset:** audit trail and pinned scripts\n"
        "- **Trust boundary:** CLI local files — no network\n"
        "- **Abuse cases:** forged facts; data classification value missing must block\n"
        "- **Data classification:** internal\n"
        "- **Secret handling:** no secrets in evidence\n\n"
        "## 5. UX / Brand ที่กระทบ\n\n"
        "No UI — CLI only.\n\n"
        "## 6. Data / Privacy\n\n"
        "- Evidence stays in the intent dir.\n\n"
        "## 7. Dependencies / ข้อจำกัด\n\n"
        "| dep | note |\n"
        "|:----|:-----|\n"
        "| stdlib | none |\n\n"
        "## 8. ธง (Flags) + Assumptions\n\n"
        "| # | จุดขัด / สมมติฐาน | ทางเลือก / การตัดสิน | สถานะ | ผู้อนุมัติ |\n"
        "|:-:|:------------------|:--------------------|:------|:---------|\n"
        "| 🚩1 | fixture flag one | choose path A | **resolved** (CEO accepted-risk) | CEO |\n"
        "| 🚩2 | fixture flag two | choose path B | **accepted** | CTO |\n"
        "| 🚩3 | fixture flag three | defer path C | **deferred** | COO |\n\n"
        "**Assumptions:** fixture only.\n\n"
        "## 9. Test strategy\n\n"
        "- fixture tests\n\n"
        "## 10. Rollback consideration\n\n"
        "- revert fixture\n\n"
        "## 11. Readiness checklist (G2)\n\n"
        "- [x] fixture ready\n\n"
        "## 12. Change Log\n\n"
        "| version | date | change | by | approval |\n"
        "|:--------|:-----|:-------|:---|:---------|\n"
        f"| {version} | 2026-12-20 | fixture | CTO | CEO |\n"
    )


def _base_record(head: str, spec_sha: str, verifier: dict) -> dict:
    return {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G2",
        "verifier": verifier,
        "maker": {"id": "product-produck", "role": "product"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-20T06:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 1, "items": []},
        "artifacts": [{"path": "spec.md", "sha256": spec_sha}],
    }


def _cto_record(head: str, spec_sha: str) -> dict:
    return _base_record(head, spec_sha, {"id": "architect-songsak", "role": "cto"})


def _cybersec_record(head: str, spec_sha: str) -> dict:
    rec = _base_record(head, spec_sha, {"id": "cybersec-sai", "role": "cybersec"})
    rec["severity_max"] = "low"
    rec["unresolved_high_critical"] = 0
    return rec


def _ceo_record(head: str, spec_sha: str) -> dict:
    return _base_record(head, spec_sha, {"id": "ceo-tebo", "role": "ceo"})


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
        "gate": "G2",
        "collected_by": "qa",
        "command": (
            f"gh pr view {PR_NUMBER} --json state,baseRefName,headRefOid,labels,files,number,url; "
            "gh api repos/Dr-SoloDev/axis-framework/commits/<head>/check-runs; "
            "gh api repos/Dr-SoloDev/axis-framework/branches/main/protection"
        ),
        "timestamp": "2026-12-20T06:05:00Z",
        "pr": PR_NUMBER,
        "head_sha": head,
        "state": "open",
        "base_ref": "main",
        "labels": [],
        "changed_files": [
            "scripts/sdlc-gate.py",
            "scripts/sdlc-transition.py",
            "tests/test_sdlc_gate_g2.py",
        ],
        "ci_run": CI_RUN,
        "checks": checks,
        "branch_protection": {"base_ref": "main", "required_checks": bp_checks},
    }


def _rebuild_sums(fx: dict) -> None:
    d = fx["d"]
    entries = []
    if (d / "spec.md").is_file():
        entries.append(("spec.md", _sha_file(d / "spec.md")))
    for pattern in ("g2-cto*.json", "g2-cybersec*.json", "g2-ceo*.json"):
        for p in sorted((d / "records").glob(pattern)):
            entries.append((p.relative_to(d).as_posix(), _sha_file(p)))
    facts_rel = fx["facts_path"].relative_to(d).as_posix()
    if fx["facts_path"].is_file():
        entries.append((facts_rel, _sha_file(fx["facts_path"])))
    lines = [f"{sha}  {rel}" for rel, sha in entries]
    _write(d / "SHA256SUMS.txt", "\n".join(lines) + "\n")


def _make_fixture(tmp_path: Path, *, config_kwargs: dict | None = None) -> dict:
    tmp_path.mkdir(parents=True, exist_ok=True)
    repo, head = _make_git_repo(tmp_path)
    d = tmp_path / INTENT
    d.mkdir()
    _write(d / "spec.md", _spec_text())
    spec_sha = _sha_file(d / "spec.md")

    lines = []
    for i, gate in enumerate(("G0", "G1")):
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
                    "artifacts": [{"path": "spec.md", "sha256": spec_sha}],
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

    cto_rec = _cto_record(head, spec_sha)
    cto_path = _write_json(d / CTO_REL, cto_rec)
    cybersec_rec = _cybersec_record(head, spec_sha)
    cybersec_path = _write_json(d / CYBERSEC_REL, cybersec_rec)
    facts = _default_facts(head)
    facts_path = _write_json(d / FACTS_REL, facts)
    manifest = _make_manifest(tmp_path)
    config = _make_config(tmp_path, manifest, **(config_kwargs or {}))

    fx = {
        "tmp": tmp_path,
        "repo": repo,
        "head": head,
        "d": d,
        "spec_path": d / "spec.md",
        "cto_path": cto_path,
        "cybersec_path": cybersec_path,
        "facts_path": facts_path,
        "config": config,
        "manifest": manifest,
        "cto_rec": cto_rec,
        "cybersec_rec": cybersec_rec,
        "facts": facts,
    }
    _rebuild_sums(fx)
    return fx


def _mutate_json(path: Path, fn) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    fn(obj)
    _write_json(path, obj)


def _mutate_cto(fx: dict, fn) -> None:
    _mutate_json(fx["cto_path"], fn)
    _rebuild_sums(fx)


def _mutate_cybersec(fx: dict, fn) -> None:
    _mutate_json(fx["cybersec_path"], fn)
    _rebuild_sums(fx)


def _mutate_facts(fx: dict, fn) -> None:
    _mutate_json(fx["facts_path"], fn)
    _rebuild_sums(fx)


def _sync_record_spec_sha(fx: dict, new_sha: str) -> None:
    for pattern in ("g2-cto*.json", "g2-cybersec*.json", "g2-ceo*.json"):
        for path in sorted((fx["d"] / "records").glob(pattern)):
            try:
                obj = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
            changed = False
            for art in obj.get("artifacts", []):
                if isinstance(art, dict) and art.get("path") == "spec.md":
                    art["sha256"] = new_sha
                    changed = True
            if changed:
                _write_json(path, obj)


def _sync_transition_spec_sha(fx: dict, new_sha: str) -> None:
    tpath = fx["d"] / "transitions.jsonl"
    entries = [
        json.loads(line)
        for line in tpath.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for entry in entries:
        for art in entry.get("artifacts", []):
            if isinstance(art, dict) and art.get("path") == "spec.md":
                art["sha256"] = new_sha
    _write(
        tpath,
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n",
    )


def _mutate_spec(fx: dict, fn) -> None:
    spec = fx["spec_path"].read_text(encoding="utf-8")
    _write(fx["spec_path"], fn(spec))
    new_sha = _sha_file(fx["spec_path"])
    _sync_record_spec_sha(fx, new_sha)
    _sync_transition_spec_sha(fx, new_sha)
    _rebuild_sums(fx)


def _set_spec(fx: dict, text: str) -> None:
    _write(fx["spec_path"], text)
    new_sha = _sha_bytes(text.encode("utf-8"))
    _sync_record_spec_sha(fx, new_sha)
    _sync_transition_spec_sha(fx, new_sha)
    _rebuild_sums(fx)


def _add_ceo_record(fx: dict, **overrides) -> dict:
    rec = _ceo_record(fx["head"], _sha_file(fx["spec_path"]))
    rec.update(overrides)
    _write_json(fx["d"] / CEO_REL, rec)
    _rebuild_sums(fx)
    return rec


def _write_config_variant(fx: dict, name: str, fn) -> Path:
    cfg = json.loads(fx["config"].read_text(encoding="utf-8"))
    fn(cfg)
    p = fx["tmp"] / name
    _write_json(p, cfg)
    return p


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
        "g2",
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


def _remove_section(text: str, num: int) -> str:
    out = []
    skip = False
    for line in text.splitlines():
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            skip = int(m.group(1)) == num
            if skip:
                continue
        if skip and re.match(r"^##\s+", line):
            skip = False
        if not skip:
            out.append(line)
    return "\n".join(out) + "\n"


def _empty_section(text: str, num: int) -> str:
    out = []
    skip_body = False
    for line in text.splitlines():
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            skip_body = int(m.group(1)) == num
            out.append(line)
            continue
        if skip_body and re.match(r"^##\s+", line):
            skip_body = False
        if not skip_body:
            out.append(line)
    return "\n".join(out) + "\n"


# ── AC-1 / AC-2 / AC-3 / AC-19 — happy path ─────────────────────────────


class TestHappyPathG2:
    def test_default_mode_is_dry_run_and_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["gate"] == "G2"
        assert out["mode"] == "dry_run"
        assert out["structural_only"] is True
        assert out["structural_only_statement"] == STATEMENT
        assert out["findings"] == []
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []

    def test_apply_appends_valid_transition_and_assessment(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = _lines(fx["d"] / "transitions.jsonl")
        cto_ptr = {"path": CTO_REL, "sha256": _sha_file(fx["cto_path"])}
        cybersec_ptr = {
            "path": CYBERSEC_REL,
            "sha256": _sha_file(fx["cybersec_path"]),
        }
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["records"]["cto"] == cto_ptr
        assert out["records"]["cybersec"] == cybersec_ptr
        assert out["records"]["ceo"] is None
        lines = _lines(fx["d"] / "transitions.jsonl")
        assert len(lines) == len(before) + 1
        entry = json.loads(lines[-1])
        assert entry["schema_version"] == 1
        assert entry["intent"] == INTENT
        assert entry["gate"] == "G2"
        assert entry["from"] == "spec" and entry["to"] == "plan"
        assert entry["verdict"] == "pass"
        assert entry["recorded_by"] == "writer"
        assert entry["actor"] == {
            "id": "product-produck",
            "role": "product",
            "record": cto_ptr,
        }
        assert entry["checker"] == [
            {"id": "architect-songsak", "role": "cto", "record": cto_ptr},
            {"id": "cybersec-sai", "role": "cybersec", "record": cybersec_ptr},
        ]
        assert entry["security_record"] is None
        assert entry["approval"] is None
        assert entry["refs"] == {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN}
        assert entry["automation"]["name"] == "sdlc-gate-g2"
        assert entry["automation"]["version"] == "0.1.0"
        assert entry["automation"]["script_sha256"] == _sha_file(GATE)
        assert entry["automation"]["invoked_by"] == "qa"
        assert entry["automation"]["attempts_log_sha256"] is None
        assert entry["prior_attempts"] == []
        assert entry["supersedes"] is None
        assert entry["note"] == f"automated by sdlc-gate-g2 (N=5) · {STATEMENT}"
        artifact_paths = [a["path"] for a in entry["artifacts"]]
        assert CTO_REL in artifact_paths
        assert CYBERSEC_REL in artifact_paths
        assert FACTS_REL in artifact_paths
        assert any(p.startswith("automation/g2-assessment-") for p in artifact_paths)

        assessments = list((fx["d"] / "automation").glob("g2-assessment-*.json"))
        assert len(assessments) == 1
        assessment = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert assessment["result"] == "pass"
        assert assessment["gate"] == "G2"
        assert assessment["structural_only"] is True
        assert assessment["structural_only_statement"] == STATEMENT
        assert assessment["prior_attempts"] == []
        assert assessment["findings"] == []
        assert assessment["records"]["cto"] == cto_ptr
        assert out["assessment_report"]["sha256"] == _sha_file(assessments[0])

        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

    def test_pr_flag_equality(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, pr=PR_NUMBER)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        bad = _run_gate(fx, pr=999)
        assert bad.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(bad)

    def test_apply_fail_then_pass_links_prior_attempts(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cybersec_path"].unlink()
        _rebuild_sums(fx)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 1, first.stdout + first.stderr
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts_path.is_file()
        attempt_lines = _lines(attempts_path)
        assert len(attempt_lines) == 1
        attempt = json.loads(attempt_lines[0])
        assert attempt["attempt_id"] == f"{INTENT}-G2-1"
        assert attempt["verdict"] == "blocked"
        attempts_sha_before = _sha_bytes(attempts_path.read_bytes())

        _write_json(fx["cybersec_path"], fx["cybersec_rec"])
        _rebuild_sums(fx)
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        out = _out(second)
        line_sha = _sha_bytes(attempt_lines[0].encode("utf-8"))
        expected_prior = [{"attempt_id": f"{INTENT}-G2-1", "entry_sha256": line_sha}]
        assert out["prior_attempts"] == expected_prior
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["prior_attempts"] == expected_prior
        assert entry["automation"]["attempts_log_sha256"] == attempts_sha_before
        assessments = sorted(
            (fx["d"] / "automation").glob("g2-assessment-*.json"),
            key=lambda p: p.stat().st_mtime,
        )
        pass_assessment = json.loads(assessments[-1].read_text(encoding="utf-8"))
        assert pass_assessment["prior_attempts"] == expected_prior
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

    def test_supersede_replay_allows_second_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        g2_line = _lines(fx["d"] / "transitions.jsonl")[-1]
        g2_sha = _sha_bytes(g2_line.encode("utf-8"))
        superseded = {
            "schema_version": 1,
            "ts": "2026-12-19T06:00:00Z",
            "recorded_at": "2026-12-19T06:00:00Z",
            "intent": INTENT,
            "gate": "G2",
            "from": "spec",
            "to": "plan",
            "verdict": "superseded",
            "actor": {
                "id": "product-produck",
                "role": "product",
                "record": None,
            },
            "checker": [
                {"id": "architect-songsak", "role": "cto", "record": None},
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
            "supersedes": {"sha256": g2_sha},
            "note": "replay correction fixture",
        }
        sup = _append_transition(fx, superseded)
        assert sup.returncode == 0, sup.stdout + sup.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "spec"
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        val2 = _validation(fx["d"])
        assert val2.returncode == 0, val2.stdout + val2.stderr
        assert json.loads(val2.stdout)["cursor"] == "plan"


# ── AC-3 — forced attempt (M1/I1) ──────────────────────────────────────


class TestApplyForcedAttemptG2:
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
        assert attempt["attempt_id"] == f"{INTENT}-G2-1"
        assert attempt["intent"] == INTENT
        assert attempt["gate"] == "G2"
        assert attempt["from"] == "spec" and attempt["to"] == "plan"
        assert attempt["verdict"] == "blocked"
        assert "note" not in attempt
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
        assert attempt["automation"]["name"] == "sdlc-gate-g2"
        assert attempt["automation"]["version"] == "0.1.0"
        assert attempt["automation"]["script_sha256"] == _sha_file(GATE)
        assert attempt["automation"]["invoked_by"] == "qa"
        assert attempt["actor"] == {
            "id": "product-produck",
            "role": "product",
            "record": None,
        }
        assert attempt["checker"][0]["id"] == "architect-songsak"
        assert attempt["checker"][0]["role"] == "cto"
        assert attempt["checker"][1]["id"] == "cybersec-sai"
        assert attempt["checker"][1]["role"] == "cybersec"
        assert len(attempt["checker"]) == 2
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
        assert ids == [f"{INTENT}-G2-1", f"{INTENT}-G2-2"]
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


# ── AC-14 — C1 sequence ────────────────────────────────────────────────


class TestC1SequenceG2:
    def test_missing_g1_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines[:1]) + "\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert "C1_CURSOR_NOT_SPEC" in codes
        assert "C1_G1_REQUIRED" in codes

    def test_cursor_not_spec_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C1_CURSOR_NOT_SPEC" in _codes(proc)

    def test_legacy_transitions_block(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        legacy = [
            {
                "ts": "2026-12-20T00:00:00Z",
                "intent": INTENT,
                "gate": "G0",
                "verdict": "pass",
            },
            {
                "ts": "2026-12-20T00:01:00Z",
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
        # drop G0 → G1 cannot follow cursor "idea"
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines[1:]) + "\n")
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
        assert "C1_CURSOR_NOT_SPEC" in _codes(second)
        assert _lines(fx["d"] / "transitions.jsonl") == transitions_after_first
        attempts = _lines(fx["d"] / "automation" / "gate-attempts.jsonl")
        assert len(attempts) == 1
        assert json.loads(attempts[0])["attempt_id"] == f"{INTENT}-G2-1"
        assert _validate_attempts(fx["d"]).returncode == 0


# ── AC-4 / AC-8 — C2 spec structure (+F3) ──────────────────────────────


class TestC2SpecStructureG2:
    def test_spec_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["spec_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SPEC_MISSING" in _codes(proc)

    @pytest.mark.parametrize("num", [2, 3, 4, 5, 6, 7, 8, 12])
    def test_section_missing_blocks(self, tmp_path: Path, num: int) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(fx, lambda s: _remove_section(s, num))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SECTION_MISSING" in _codes(proc)

    def test_section_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(fx, lambda s: s + "\n## 4. Security impact\n- duplicate control\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SECTION_AMBIGUOUS" in _codes(proc)

    def test_section_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(fx, lambda s: _empty_section(s, 4))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SECTION_EMPTY" in _codes(proc)

    def test_goals_shape_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(fx, lambda s: s.replace("**เป้าหมาย:**", "**Goals:**"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_GOALS_SHAPE" in _codes(proc)

    @pytest.mark.parametrize(
        "old,new",
        [
            ("**Asset:**", "**Assets:**"),
            ("**Trust boundary:**", "**Trust line:**"),
            ("**Abuse cases:**", "**Misuse cases:**"),
            (
                "**Data classification:** internal",
                "**Data category:** internal",
            ),
            ("**Secret handling:**", "**Handling:**"),
        ],
        ids=["asset", "trust_boundary", "abuse", "data_classification", "secret"],
    )
    def test_security_keywords_missing_blocks(
        self, tmp_path: Path, old: str, new: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(s: str) -> str:
            s = s.replace(old, new)
            if old == "**Data classification:** internal":
                s = s.replace(
                    "forged facts; data classification value missing must block",
                    "forged facts",
                )
            return s

        _mutate_spec(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SECURITY_SECTION_INCOMPLETE" in _codes(proc)

    def test_data_classification_value_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "**Data classification:** internal", "**Data classification:**"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_DATA_CLASSIFICATION_MISSING" in _codes(proc)

    def test_security_section_valid_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_security_keyword_word_boundary_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(fx, lambda s: s.replace("**Asset:**", "**Assets:**"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SECURITY_SECTION_INCOMPLETE" in _codes(proc)

    def test_data_classification_key_value_required(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "**Data classification:** internal",
                "**Data classification:** not internal",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_DATA_CLASSIFICATION_MISSING" in _codes(proc)

        fx2 = _make_fixture(tmp_path / "public")
        _mutate_spec(
            fx2,
            lambda s: s.replace(
                "**Data classification:** internal",
                "**Data classification:** public",
            ),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr

    def test_heading_inside_fence_ignored(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: (
                s
                + "\n```markdown\n## 4. Security impact\n- fake heading in fence\n```\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_heading_inside_html_comment_ignored(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: (
                s
                + "\n<!-- ## 4. Security impact -->\n<!-- - fake heading in comment -->\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

        fx2 = _make_fixture(tmp_path / "only_comment")
        _mutate_spec(
            fx2,
            lambda s: (
                _remove_section(s, 4) + "\n<!-- ## 4. Security impact\n- hidden -->\n"
            ),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 1
        assert "C2_SECTION_MISSING" in _codes(proc2)


# ── AC-5 — C2 header / Change Log ──────────────────────────────────────


class TestC2SpecHeaderG2:
    def test_spec_version_line_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: (
                "\n".join(ln for ln in s.splitlines() if "**Spec version:**" not in ln)
                + "\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SPEC_VERSION_LINE_MISSING" in _codes(proc)

    def test_spec_version_line_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: (
                s + f"\n> **Intent:** {INTENT} · **Spec version:** {SPEC_VERSION}\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SPEC_VERSION_LINE_AMBIGUOUS" in _codes(proc)

    def test_spec_version_token_invalid_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _set_spec(
            fx,
            _spec_text().replace("**Spec version:** v0.1", "**Spec version:** v0.1.2"),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SPEC_VERSION_INVALID" in _codes(proc)

    def test_spec_version_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "**Spec version:** v0.1",
                "**Spec version:** v0.1 · supersedes v0.2",
                1,
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SPEC_VERSION_MISMATCH" in _codes(proc)

    @pytest.mark.parametrize("kind", ["missing", "mismatch"])
    def test_spec_intent_missing_or_mismatch_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if kind == "missing":
            _mutate_spec(
                fx,
                lambda s: s.replace(f"**Intent:** {INTENT} · ", "**Intent:** · ", 1),
            )
            expected = "C2_SPEC_INTENT_MISSING"
        else:
            _mutate_spec(
                fx,
                lambda s: s.replace(
                    f"**Intent:** {INTENT} · ", "**Intent:** INT-20261220-98 · ", 1
                ),
            )
            expected = "C2_SPEC_INTENT_MISMATCH"
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert expected in _codes(proc)

    def test_change_log_missing_version_row_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| v0.1 | 2026-12-20 | fixture | CTO | CEO |",
                "| v9.9 | 2026-12-20 | fixture | CTO | CEO |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_CHANGE_LOG_MISSING" in _codes(proc)

    def test_valid_header_and_change_log_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"


# ── AC-6 — C2 acceptance criteria (+F1) ────────────────────────────────


class TestC2AcceptanceCriteriaG2:
    def test_ac_list_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _set_spec(fx, _spec_text(acs=()))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_AC_LIST_EMPTY" in _codes(proc)

    def test_ac_table_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: re.sub(
                r"## 3\. Acceptance criteria\n\n.*?\n\n(?=## 4\.)",
                "## 3. Acceptance criteria\n\nAC-1 mentioned only in prose.\n\n",
                s,
                flags=re.S,
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_AC_TABLE_MISSING" in _codes(proc)

    def test_ac_row_not_testable_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace("`TestFixtureG2::test_case_1`", "none"),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_AC_ROW_NOT_TESTABLE" in _codes(proc)

    @pytest.mark.parametrize("word", ["latest", "contest", "attest", "greatest"])
    def test_ac_row_not_testable_substring_words_block(
        self, tmp_path: Path, word: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace("`TestFixtureG2::test_case_0`", word),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_AC_ROW_NOT_TESTABLE" in _codes(proc)

        # a real test identifier / word-boundary token still passes
        fx2 = _make_fixture(tmp_path / word)
        _mutate_spec(
            fx2,
            lambda s: s.replace("`TestFixtureG2::test_case_0`", "TestX::test_y"),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr

    def test_ac_prefix_not_confused_with_ac10(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _set_spec(fx, _spec_text(acs=("AC-1", "AC-10")))
        _mutate_spec(
            fx,
            lambda s: s.replace("`TestFixtureG2::test_case_1`", "none"),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        out = _out(proc)
        assert any(
            f.get("code") == "C2_AC_ROW_NOT_TESTABLE" and "AC-10" in f.get("detail", "")
            for f in out.get("findings", [])
        )
        # restoring the AC-10 test token passes (AC-1 boundary not confused)
        fx2 = _make_fixture(tmp_path / "ok")
        _set_spec(fx2, _spec_text(acs=("AC-1", "AC-10")))
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr

    def test_valid_ac_table_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"


# ── AC-7 — C2 flags statuses (+F2) ─────────────────────────────────────


FLAGS_TABLE_RE = re.compile(r"\| # \| จุดขัด / สมมติฐาน.*?\n\n", re.S)


class TestC2FlagsStatusG2:
    def test_flags_table_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: FLAGS_TABLE_RE.sub("no flags table here\n\n", s, count=1),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_FLAGS_TABLE_MISSING" in _codes(proc)

    def test_flags_table_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: re.sub(r"^\| 🚩\d+ .*$\n?", "", s, flags=re.M),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_FLAGS_TABLE_EMPTY" in _codes(proc)

    def test_flag_row_invalid_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| 🚩2 | fixture flag two | choose path B | **accepted** | CTO |",
                "| 🚩2 | fixture flag two | choose path B | **accepted** |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_FLAG_ROW_INVALID" in _codes(proc)

    @pytest.mark.parametrize("kind", ["missing", "duplicate"])
    def test_flag_id_missing_or_duplicate_blocks(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if kind == "missing":
            _mutate_spec(fx, lambda s: s.replace("| 🚩1 |", "| flag1 |"))
            expected = "C2_FLAG_ID_MISSING"
        else:
            _mutate_spec(fx, lambda s: s.replace("| 🚩2 |", "| 🚩1 |"))
            expected = "C2_FLAG_ID_DUPLICATE"
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert expected in _codes(proc)

    def test_flag_status_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| 🚩2 | fixture flag two | choose path B | **accepted** | CTO |",
                "| 🚩2 | fixture flag two | choose path B |  | CTO |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_FLAG_STATUS_INVALID" in _codes(proc)

    def test_flag_status_open_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace("**resolved** (CEO accepted-risk)", "open"),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_FLAG_STATUS_INVALID" in _codes(proc)

    @pytest.mark.parametrize(
        "status",
        ["pending / resolved / accepted / deferred", "pending", "", "-"],
        ids=["placeholder", "pending", "empty", "dash"],
    )
    def test_flag_status_pending_placeholder_blocks(
        self, tmp_path: Path, status: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| 🚩2 | fixture flag two | choose path B | **accepted** | CTO |",
                f"| 🚩2 | fixture flag two | choose path B | {status} | CTO |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_FLAG_STATUS_INVALID" in _codes(proc)

    @pytest.mark.parametrize("value", ["resolved", "accepted", "deferred"])
    def test_flag_status_allowed_values_pass(self, tmp_path: Path, value: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| 🚩1 | fixture flag one | choose path A | **resolved** (CEO accepted-risk) | CEO |",
                f"| 🚩1 | fixture flag one | choose path A | {value} | CEO |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "approver",
        ["", "-", "—", "TBD", "?"],
        ids=["empty", "dash", "emdash", "tbd", "q"],
    )
    def test_flag_approver_missing_blocks(self, tmp_path: Path, approver: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "| 🚩2 | fixture flag two | choose path B | **accepted** | CTO |",
                f"| 🚩2 | fixture flag two | choose path B | **accepted** | {approver} |",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_FLAG_APPROVER_MISSING" in _codes(proc)

    def test_flag_status_with_trailing_text_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "**resolved** (CEO accepted-risk)",
                "**resolved** (tracker Owner open non-blocking)",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_flag_row_outside_table_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_spec(
            fx,
            lambda s: s.replace(
                "**Assumptions:** fixture only.\n",
                "**Assumptions:** fixture only.\n\n"
                "| 🚩9 | extra flag | choose path D | open | CEO |\n",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_FLAG_ROW_UNCHECKED" in _codes(proc)


# ── AC-9 / AC-10 — C3 checker records (CTO + CyberSec + optional CEO) ─


class TestC3CheckerRecordsG2:
    def test_cto_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cto_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_CTO_RECORD_MISSING" in codes
        assert "C7_CHECKER_CTO_MISSING" in codes

    def test_cybersec_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cybersec_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_CYBERSEC_RECORD_MISSING" in codes
        assert "C7_CHECKER_CYBERSEC_MISSING" in codes

    def test_record_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write_json(fx["d"] / "records" / "g2-cto-2.json", fx["cto_rec"])
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_CTO_RECORD_AMBIGUOUS" in _codes(proc)

    @pytest.mark.parametrize(
        "slot,verifier,code",
        [
            ("cto", {"id": "cybersec-sai", "role": "cybersec"}, "C3_CTO_ROLE"),
            ("cto", {"id": "qa", "role": "qa"}, "C3_CTO_ROLE"),
            (
                "cybersec",
                {"id": "architect-songsak", "role": "cto"},
                "C3_CYBERSEC_ROLE",
            ),
            ("cybersec", {"id": "nobody", "role": "cybersec"}, "C3_CYBERSEC_ROLE"),
        ],
    )
    def test_wrong_checker_role_blocks(
        self, tmp_path: Path, slot: str, verifier: dict, code: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if slot == "cto":
            _mutate_cto(fx, lambda r: r.update({"verifier": verifier}))
        else:
            _mutate_cybersec(fx, lambda r: r.update({"verifier": verifier}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert code in codes or any(c.startswith("M4_") for c in codes)

    def test_wrong_maker_role_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(
            fx,
            lambda r: r.update({"maker": {"id": "architect-songsak", "role": "cto"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_MAKER_ROLE" in _codes(proc)

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "product-produck", "role": "product"}}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_SELF_APPROVAL" in codes or "C7_SELF_APPROVAL" in codes

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix", "veto"])
    def test_non_pass_verdict_blocks(self, tmp_path: Path, verdict: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cybersec(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_VERDICT_NOT_PASS" in _codes(proc)

    def test_blocking_findings_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(fx, lambda r: r["findings"].update({"blocking": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_BLOCKING_FINDINGS" in _codes(proc)

    def test_cybersec_unresolved_high_critical_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cybersec(fx, lambda r: r.update({"unresolved_high_critical": 2}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CYBERSEC_UNRESOLVED" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261220-98"),
            ("gate", "G3"),
            ("head_sha", "b" * 40),
            ("spec_version", "v0.2"),
        ],
    )
    def test_record_binding_mismatch_blocks(
        self, tmp_path: Path, field: str, value: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_RECORD_BINDING" in _codes(proc)

    def test_invalid_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["cto_path"], "{bad json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_CTO_RECORD_INVALID" in _codes(proc)

    def test_record_override_outside_intent_dir_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write_json(fx["tmp"] / "outside-cto.json", fx["cto_rec"])
        proc = _run_gate(fx, "--cto-record", str(outside), mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C3_CTO_RECORD_") for c in _codes(proc))

    def test_both_required_records_valid_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_cto_record_override_omitting_discovered_record_blocks(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        bad = copy.deepcopy(fx["cto_rec"])
        bad["verdict"] = "needs-fix"
        _write_json(fx["d"] / "records" / "g2-cto-old.json", bad)
        _rebuild_sums(fx)
        proc = _run_gate(fx, "--cto-record", str(fx["d"] / CTO_REL), mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CTO_RECORD_EXTRA" in _codes(proc)

    def test_cybersec_record_override_omitting_discovered_record_blocks(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        bad = copy.deepcopy(fx["cybersec_rec"])
        bad["verdict"] = "needs-fix"
        _write_json(fx["d"] / "records" / "g2-cybersec-old.json", bad)
        _rebuild_sums(fx)
        proc = _run_gate(
            fx, "--cybersec-record", str(fx["d"] / CYBERSEC_REL), mode=None
        )
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CYBERSEC_RECORD_EXTRA" in _codes(proc)

    def test_optional_ceo_record_accepted_and_included(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _add_ceo_record(fx)
        dry = _run_gate(fx, mode=None)
        assert dry.returncode == 0, dry.stdout + dry.stderr
        out = _out(dry)
        assert out["records"]["ceo"] is not None
        assert out["records"]["ceo"]["path"] == CEO_REL
        apply = _run_gate(fx, mode="--apply")
        assert apply.returncode == 0, apply.stdout + apply.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert [c["role"] for c in entry["checker"]] == ["cto", "cybersec", "ceo"]
        assert entry["checker"][2]["id"] == "ceo-tebo"
        assert entry["checker"][2]["record"]["path"] == CEO_REL
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

    def test_optional_ceo_record_invalid_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["d"] / CEO_REL, "{bad ceo json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CEO_RECORD_INVALID" in _codes(proc)

        fx2 = _make_fixture(tmp_path / "nonpass")
        _add_ceo_record(fx2, verdict="needs-fix")
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 1, proc2.stdout + proc2.stderr
        assert "C3_VERDICT_NOT_PASS" in _codes(proc2)

    def test_ceo_record_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _add_ceo_record(fx)
        _write_json(
            fx["d"] / "records" / "g2-ceo-2.json",
            _ceo_record(fx["head"], _sha_file(fx["spec_path"])),
        )
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CEO_RECORD_AMBIGUOUS" in _codes(proc)

    def test_ceo_record_override_extra_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _add_ceo_record(fx)
        extra = _write_json(
            fx["d"] / "records" / "g2-ceo-2.json",
            _ceo_record(fx["head"], _sha_file(fx["spec_path"])),
        )
        _rebuild_sums(fx)
        proc = _run_gate(fx, "--ceo-record", str(extra), mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_CEO_RECORD_EXTRA" in _codes(proc)


# ── AC-11 — C4/I6 facts binding ────────────────────────────────────────


class TestI6FactsBindingG2:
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

    def test_gate_not_g2_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"gate": "G3"}))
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
        "value", ["2026-12-20 06:05:00", "yesterday", "2026-12-20T06:05:00"]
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


class TestC4RequiredChecksG2:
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
        assert "C4_REQUIRED_CHECK_MISSING" in _codes(proc)

    def test_required_check_not_success_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == "Tests + Coverage Gate":
                    c["conclusion"] = "failure"

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C4_REQUIRED_CHECK_NOT_SUCCESS" in _codes(proc)

    def test_required_check_app_id_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(f):
            for c in f["checks"]:
                if c["name"] == "Tests + Coverage Gate":
                    c["app_id"] = 99999

        _mutate_facts(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C4_REQUIRED_CHECK_APP_ID" in _codes(proc)


# ── AC-12 — C4 compensating controls ────────────────────────────────────


class TestC4CompensatingG2:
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

    def test_veto_label_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"labels": [FORBIDDEN_LABEL]}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C4_VETO_LABEL_PRESENT" in _codes(proc)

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


# ── AC-13 — C5 evidence bundle ─────────────────────────────────────────


def _drop_sums_line(fx: dict, needle: str) -> None:
    sums_path = fx["d"] / "SHA256SUMS.txt"
    keep = [
        line
        for line in sums_path.read_text(encoding="utf-8").splitlines()
        if needle not in line
    ]
    _write(sums_path, "\n".join(keep) + "\n")


class TestC5EvidenceBundleG2:
    def test_sha256sums_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "SHA256SUMS.txt").unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SHA256SUMS_MISSING" in _codes(proc)

    def test_sha256sums_missing_entry_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _drop_sums_line(fx, CTO_REL)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_evidence_file_deleted_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cybersec_path"].unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_EVIDENCE_MISSING" in _codes(proc)

    def test_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["cto_path"], "a", encoding="utf-8") as fh:
            fh.write("\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SHA256_MISMATCH" in _codes(proc)

    def test_sha256sums_malformed_line_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write("not a valid sha256sums line\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SHA256SUMS_MALFORMED" in _codes(proc)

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
        assert "C5_PATH_TRAVERSAL" in _codes(proc)

    def test_symlink_escape_rejected(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write(fx["tmp"] / "outside-secret.log", "outside intent dir\n")
        link = fx["d"] / "automation" / "escape.log"
        os.symlink(outside, link)
        with open(fx["d"] / "SHA256SUMS.txt", "a", encoding="utf-8") as fh:
            fh.write(f"{_sha_file(outside)}  automation/escape.log\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith("C5_PATH_") for c in _codes(proc))

    @pytest.mark.parametrize(
        "token,needle",
        [
            ("spec.md", "  spec.md"),
            ("cto_record", CTO_REL),
            ("cybersec_record", CYBERSEC_REL),
            ("g2_facts", FACTS_REL),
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
        assert "C5_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_spec_missing_blocks_not_crash(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["spec_path"].unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_SPEC_MISSING" in _codes(proc)
        assert "Traceback" not in proc.stderr


# ── AC-15 — C6 structural-only marker ──────────────────────────────────


class TestC6StructuralOnlyMarkerG2:
    def test_dry_run_output_has_structural_only_fields(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["structural_only"] is True
        assert out["structural_only_statement"] == STATEMENT

    def test_assessment_report_has_structural_only_fields(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assessments = list((fx["d"] / "automation").glob("g2-assessment-*.json"))
        assert len(assessments) == 1
        obj = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert obj["structural_only"] is True
        assert obj["structural_only_statement"] == STATEMENT

    def test_transition_note_includes_statement(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["note"] == f"automated by sdlc-gate-g2 (N=5) · {STATEMENT}"
        assert STATEMENT in entry["note"]

    def test_statement_constant_exact_text(self, tmp_path: Path) -> None:
        spec = importlib.util.spec_from_file_location("sdlc_gate_g2_mod", GATE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert mod.G2_STRUCTURAL_ONLY_STATEMENT == (
            "structural only — judgment ยังเป็น Product/CTO/CyberSec"
        )
        assert "\u2014" in mod.G2_STRUCTURAL_ONLY_STATEMENT

    @pytest.mark.parametrize(
        "flag_args",
        [["--verdict", "pass"], ["--force"]],
        ids=["verdict_override", "force"],
    )
    def test_no_verdict_override_flag_exists(
        self, tmp_path: Path, flag_args: list[str]
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, *flag_args, mode="--apply")
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()

    def test_attempt_references_assessment_marker(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"state": "closed"}))
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 1, proc.stdout + proc.stderr
        attempt = json.loads(_lines(fx["d"] / "automation" / "gate-attempts.jsonl")[0])
        assert "note" not in attempt
        rep_path = fx["d"] / attempt["assessment_report"]["path"]
        assert rep_path.is_file()
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["structural_only"] is True
        assert rep["structural_only_statement"] == STATEMENT

    def test_marker_selfcheck_failure_exits_2(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        code = (
            "import importlib.util, sys; "
            f"spec = importlib.util.spec_from_file_location('gate_mod', {str(GATE)!r}); "
            "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
            "mod.G2_STRUCTURAL_ONLY_STATEMENT = 'wrong statement'; "
            "sys.exit(mod.main(sys.argv[1:]))"
        )
        args = [
            sys.executable,
            "-c",
            code,
            "g2",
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
            "qa",
            "--apply",
        ]
        proc = subprocess.run(
            args,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            env=_env(),
        )
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert "C6_MARKER_INVALID" in (proc.stdout + proc.stderr)
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


# ── AC-16 — C7 M4 + audit-log guard ────────────────────────────────────


class TestC7MakerCheckerM4G2:
    def test_entry_requires_cto_and_cybersec_checkers(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert [c["role"] for c in entry["checker"]] == ["cto", "cybersec"]

        sub = tmp_path / "missing_cto"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        fx2["cto_path"].unlink()
        _rebuild_sums(fx2)
        proc = _run_gate(fx2, mode=None)
        assert proc.returncode == 1
        assert "C7_CHECKER_CTO_MISSING" in _codes(proc)

        sub2 = tmp_path / "missing_cybersec"
        sub2.mkdir()
        fx3 = _make_fixture(sub2)
        fx3["cybersec_path"].unlink()
        _rebuild_sums(fx3)
        proc3 = _run_gate(fx3, mode=None)
        assert proc3.returncode == 1
        assert "C7_CHECKER_CYBERSEC_MISSING" in _codes(proc3)

    def test_actor_is_product_role_product(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["actor"]["id"] == "product-produck"
        assert entry["actor"]["role"] == "product"
        assert entry["actor"]["record"] == {
            "path": CTO_REL,
            "sha256": _sha_file(fx["cto_path"]),
        }
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr

        sub = tmp_path / "actor_drift"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        cfg = _write_config_variant(
            fx2,
            "cfg-maker-drift.json",
            lambda c: c["gate_roles"]["G2"].update({"maker_roles": ["qa"]}),
        )
        proc = _run_gate(fx2, config_path=cfg, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_ACTOR_INVALID" in _codes(proc)

    def test_checker_ids_distinct_from_actor_and_each_other(
        self, tmp_path: Path
    ) -> None:
        sub = tmp_path / "dup_checkers"
        sub.mkdir()
        fx = _make_fixture(sub)
        _mutate_cybersec(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "architect-songsak", "role": "cto"}}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_CHECKER_IDS_NOT_DISTINCT" in _codes(proc)

        sub2 = tmp_path / "actor_checker"
        sub2.mkdir()
        fx2 = _make_fixture(sub2)
        _mutate_cto(
            fx2,
            lambda r: r.update(
                {"verifier": {"id": "product-produck", "role": "product"}}
            ),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 1, proc2.stdout + proc2.stderr
        assert "C7_SELF_APPROVAL" in _codes(proc2)

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(
            fx,
            lambda r: r.update({"maker": {"id": "architect-songsak", "role": "cto"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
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
        if not resolved.is_file():
            resolved = fx["d"] / "transitions.jsonl"
        art = {"path": path, "sha256": _sha_file(resolved)}
        _mutate_cto(fx, lambda r: r["artifacts"].append(art))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_AUDIT_LOG_ARTIFACT" in _codes(proc)

    def test_pass_entry_has_null_security_record_and_approval(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["security_record"] is None
        assert entry["approval"] is None
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"


# ── AC-17 — C8 config + pinned sha self-check (I2) ─────────────────────


class TestConfigAndPinnedShaG2:
    def _assert_exit_2_no_side_effects(self, fx: dict, proc) -> None:
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []
        assert len(_lines(fx["d"] / "transitions.jsonl")) == 2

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
        bad = _write(fx["d"] / "automation" / "g2-facts-bad.json", "{bad facts\n")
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
            lambda c: c["gates"]["G2"].update({"required_evidence": evidence}),
        )
        proc = _run_gate(fx, config_path=cfg, mode="--apply")
        self._assert_exit_2_no_side_effects(fx, proc)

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
            lambda c: c["gates"]["G2"].update({"required_checks": checks}),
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
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []

    @pytest.mark.parametrize(
        "flag_args",
        [
            ["--waiver", "w.json"],
            ["--security-record", "s.json"],
            ["--reviewer-record", "r.json"],
            ["--verdict", "pass"],
            ["--force"],
        ],
        ids=["waiver", "security_record", "reviewer_record", "verdict", "force"],
    )
    def test_unsupported_flags_rejected_exit_2(
        self, tmp_path: Path, flag_args: list[str]
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, *flag_args, mode="--apply")
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert list((fx["d"] / "automation").glob("g2-assessment-*.json")) == []
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


# ── AC-18 — writer automated G2 records ────────────────────────────────


def _g2_pass_entry(fx: dict) -> dict:
    cto_ptr = {"path": CTO_REL, "sha256": _sha_file(fx["cto_path"])}
    cybersec_ptr = {"path": CYBERSEC_REL, "sha256": _sha_file(fx["cybersec_path"])}
    return {
        "schema_version": 1,
        "ts": "2026-12-19T06:00:00Z",
        "recorded_at": "2026-12-19T06:00:00Z",
        "intent": INTENT,
        "gate": "G2",
        "from": "spec",
        "to": "plan",
        "verdict": "pass",
        "actor": {
            "id": "product-produck",
            "role": "product",
            "record": cto_ptr,
        },
        "checker": [
            {"id": "architect-songsak", "role": "cto", "record": cto_ptr},
            {"id": "cybersec-sai", "role": "cybersec", "record": cybersec_ptr},
        ],
        "security_record": None,
        "artifacts": [
            {"path": "spec.md", "sha256": _sha_file(fx["d"] / "spec.md")},
            cto_ptr,
            cybersec_ptr,
        ],
        "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
        "approval": None,
        "automation": {
            "name": "sdlc-gate-g2",
            "version": "0.1.0",
            "script_sha256": "a" * 64,
            "invoked_by": "qa",
            "attempts_log_sha256": None,
        },
        "recorded_by": "writer",
        "prior_attempts": [],
        "supersedes": None,
        "note": f"automated by sdlc-gate-g2 (N=5) · {STATEMENT}",
    }


class TestWriterAutomatedG2Record:
    def test_automated_g2_pass_requires_cto_and_cybersec_records(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g2_pass_entry(fx)
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

        cases = [
            ("actor_record_null", lambda e: e["actor"].update({"record": None})),
            (
                "cto_checker_record_null",
                lambda e: e["checker"][0].update({"record": None}),
            ),
            (
                "cybersec_checker_record_null",
                lambda e: e["checker"][1].update({"record": None}),
            ),
        ]
        for name, mutate in cases:
            sub = tmp_path / name
            sub.mkdir()
            fxn = _make_fixture(sub)
            e = _g2_pass_entry(fxn)
            mutate(e)
            bad = _append_transition(fxn, e)
            assert bad.returncode == 1, f"{name}: {bad.stdout}\n{bad.stderr}"

    def test_g2_refs_head_required_for_automated(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g2_pass_entry(fx)
        entry["refs"]["head"] = None
        bad = _append_transition(fx, entry)
        assert bad.returncode == 1, bad.stdout + bad.stderr
        assert "REFS_HEAD_REQUIRED" in bad.stdout

    def test_manual_g2_pass_without_refs_head_still_valid_for_legacy(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g2_pass_entry(fx)
        entry["automation"] = None
        entry["refs"]["head"] = None
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

    def test_automated_g2_role_drift_or_non_pass_rejected(self, tmp_path: Path) -> None:
        cases = [
            "actor_role_drift",
            "checker_role_drift",
            "non_pass_record",
            "record_binding",
        ]
        for case in cases:
            sub = tmp_path / case
            sub.mkdir()
            fx = _make_fixture(sub)
            entry = _g2_pass_entry(fx)
            if case == "actor_role_drift":
                entry["actor"] = {
                    "id": "qa",
                    "role": "qa",
                    "record": entry["actor"]["record"],
                }
            elif case == "checker_role_drift":
                entry["checker"][0] = {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": entry["checker"][0]["record"],
                }
            elif case == "non_pass_record":
                alt = copy.deepcopy(fx["cto_rec"])
                alt["verdict"] = "pass-with-notes"
                alt_path = _write_json(fx["d"] / "records" / "g2-cto-alt.json", alt)
                ptr = {
                    "path": "records/g2-cto-alt.json",
                    "sha256": _sha_file(alt_path),
                }
                entry["actor"]["record"] = ptr
                entry["checker"][0]["record"] = ptr
            else:
                alt = copy.deepcopy(fx["cybersec_rec"])
                alt["head_sha"] = "b" * 40
                alt_path = _write_json(
                    fx["d"] / "records" / "g2-cybersec-alt.json", alt
                )
                ptr = {
                    "path": "records/g2-cybersec-alt.json",
                    "sha256": _sha_file(alt_path),
                }
                entry["checker"][1]["record"] = ptr
            bad = _append_transition(fx, entry)
            assert bad.returncode == 1, f"{case}: {bad.stdout}\n{bad.stderr}"

    def test_automated_g2_optional_ceo_checker_accepted(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _add_ceo_record(fx)
        ceo_ptr = {"path": CEO_REL, "sha256": _sha_file(fx["d"] / CEO_REL)}
        entry = _g2_pass_entry(fx)
        entry["checker"].append({"id": "ceo-tebo", "role": "ceo", "record": ceo_ptr})
        entry["artifacts"].append(ceo_ptr)
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"

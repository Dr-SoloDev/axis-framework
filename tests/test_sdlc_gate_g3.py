"""Hook tests for scripts/sdlc-gate.py g3 — N=4 G3 (plan -> build) structural gate.

INT-20261220-01 · spec v0.1 (approved 2026-12-20) · plan v0.1 (pinned sha 415012e9…).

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
PR_NUMBER = 243
CI_RUN = 50500000002
INTENT_CHECK = "PR Intent / Spec Check"
FORBIDDEN_LABEL = "security-veto"
STATEMENT = "structural only — judgment ยังเป็นของ Product/CTO/CyberSec"
REQUIRED_CHECKS = [
    "Tests + Coverage Gate",
    "Config Lint (skills / agents / permissions)",
    "App smoke (ubuntu-latest)",
    "CodeQL",
]
CHECK_APP = {"CodeQL": 57789}
G3_EVIDENCE = [
    "spec.md",
    "plan.md",
    "SHA256SUMS.txt",
    "product_record",
    "cto_record",
    "g3_facts",
    "pr_commit_ref",
]
PRODUCT_REL = "records/g3-product-2026-12-20.json"
CTO_REL = "records/g3-cto-2026-12-20.json"
FACTS_REL = "automation/g3-facts-2026-12-20T060500Z.json"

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
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/G3/hook-tests/",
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
    gates["G3"] = {
        "enabled": enabled,
        "required_checks": list(
            REQUIRED_CHECKS if required_checks is None else required_checks
        ),
        "required_evidence": list(
            G3_EVIDENCE if required_evidence is None else required_evidence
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
    ac_line = ", ".join(acs)
    return (
        "# spec — fixture\n\n"
        f"> **Intent:** {INTENT} · **Spec version:** {version} · **Status:** approved\n\n"
        "## 1. Summary\n"
        f"Acceptance criteria: {ac_line}.\n"
    )


def _plan_text(spec_sha: str) -> str:
    return (
        "# plan — fixture\n\n"
        f"> **Intent:** {INTENT} · **Spec version ที่อ้าง:** {SPEC_VERSION} (SHA-256: {spec_sha})\n\n"
        "## 1. Summary\n"
        "fixture plan covering AC-1 AC-2 AC-3\n\n"
        "## 2. ไฟล์ที่ต้องแตะ\n\n"
        "| # | ไฟล์ | ทำอะไร |\n"
        "|:-:|:-----|:-------|\n"
        "| 1 | `scripts/sdlc-gate.py` | fixture change |\n\n"
        "## 3. Test plan\n\n"
        "### 3.1 เทสต์ที่จะเขียนก่อน\n"
        "- AC-1 test fixture\n\n"
        "### 3.2 re-rehearsal\n"
        "- fixture regression\n\n"
        "### 3.3 locked\n"
        "- none\n\n"
        "## 4. Security impact\n"
        "- structural only fixture\n\n"
        "## 5. Migration / Rollback\n"
        "- rollback: revert commits\n\n"
        "## 6. ลำดับงาน (Ordered steps)\n"
        "1. [ ] step one\n"
        "2. [ ] step two\n\n"
        "## 7. ความเสี่ยง\n"
        "- none\n\n"
        "## 8. Deviation Log (append-only)\n"
        "| date | deviation | reason |\n"
        "|:-----|:----------|:-------|\n"
        "| 2026-12-20 | none | fixture |\n\n"
        "## 9. Readiness\n"
        "- [x] done\n\n"
        "## 10. Change Log\n"
        "| v | date |\n"
        "|:--|:-----|\n"
        "| v0.1 | 2026-12-20 |\n"
    )


def _product_record(head: str, **overrides) -> dict:
    rec = {
        "schema_version": 1,
        "intent": INTENT,
        "gate": "G3",
        "verifier": {"id": "product-produck", "role": "product"},
        "maker": {"id": "engineering-changful", "role": "engineering"},
        "verdict": "pass",
        "head_sha": head,
        "spec_version": SPEC_VERSION,
        "checked_at": "2026-12-20T06:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 1, "items": []},
        "artifacts": [],
    }
    rec.update(overrides)
    return rec


def _cto_record(head: str, **overrides) -> dict:
    rec = _product_record(head)
    rec["verifier"] = {"id": "architect-songsak", "role": "cto"}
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
        "gate": "G3",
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
            "tests/test_sdlc_gate_g3.py",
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
    for pattern in ("g3-product*.json", "g3-cto*.json"):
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
    _write(d / "plan.md", _plan_text(_sha_file(d / "spec.md")))

    lines = []
    for i, gate in enumerate(("G0", "G1", "G2")):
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

    product_rec = _product_record(head)
    product_rec["artifacts"] = [
        {"path": "spec.md", "sha256": _sha_file(d / "spec.md")},
        {"path": "plan.md", "sha256": _sha_file(d / "plan.md")},
    ]
    product_path = _write_json(d / PRODUCT_REL, product_rec)
    cto_rec = _cto_record(head)
    cto_rec["artifacts"] = [
        {"path": "spec.md", "sha256": _sha_file(d / "spec.md")},
        {"path": "plan.md", "sha256": _sha_file(d / "plan.md")},
    ]
    cto_path = _write_json(d / CTO_REL, cto_rec)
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
        "plan_path": d / "plan.md",
        "product_path": product_path,
        "cto_path": cto_path,
        "facts_path": facts_path,
        "config": config,
        "manifest": manifest,
        "product_rec": product_rec,
        "cto_rec": cto_rec,
        "facts": facts,
    }
    _rebuild_sums(fx)
    return fx


def _mutate_json(path: Path, fn) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    fn(obj)
    _write_json(path, obj)


def _mutate_product(fx: dict, fn) -> None:
    _mutate_json(fx["product_path"], fn)
    _rebuild_sums(fx)


def _mutate_cto(fx: dict, fn) -> None:
    _mutate_json(fx["cto_path"], fn)
    _rebuild_sums(fx)


def _mutate_facts(fx: dict, fn) -> None:
    _mutate_json(fx["facts_path"], fn)
    _rebuild_sums(fx)


def _sync_transitions_plan_sha(fx: dict) -> None:
    tpath = fx["d"] / "transitions.jsonl"
    plan_sha = _sha_file(fx["plan_path"])
    entries = [
        json.loads(line)
        for line in tpath.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for entry in entries:
        for art in entry.get("artifacts", []):
            if isinstance(art, dict) and art.get("path") == "plan.md":
                art["sha256"] = plan_sha
    _write(tpath, "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n")


def _mutate_plan(fx: dict, fn) -> None:
    plan = fx["plan_path"].read_text(encoding="utf-8")
    _write(fx["plan_path"], fn(plan))
    new_sha = _sha_file(fx["plan_path"])
    for path in (fx["product_path"], fx["cto_path"]):
        obj = json.loads(path.read_text(encoding="utf-8"))
        for art in obj.get("artifacts", []):
            if isinstance(art, dict) and art.get("path") == "plan.md":
                art["sha256"] = new_sha
        _write_json(path, obj)
    _sync_transitions_plan_sha(fx)
    _rebuild_sums(fx)


def _set_spec(fx: dict, text: str, *, update_plan_sha: bool = True) -> None:
    old_sha = _sha_file(fx["spec_path"])
    new_sha = _sha_bytes(text.encode("utf-8"))
    _write(fx["spec_path"], text)
    if update_plan_sha:
        plan = fx["plan_path"].read_text(encoding="utf-8")
        _write(fx["plan_path"], plan.replace(old_sha, new_sha))
    for path in (fx["product_path"], fx["cto_path"]):
        obj = json.loads(path.read_text(encoding="utf-8"))
        for art in obj.get("artifacts", []):
            if not isinstance(art, dict):
                continue
            if art.get("path") == "spec.md":
                art["sha256"] = new_sha
            elif art.get("path") == "plan.md":
                art["sha256"] = _sha_file(fx["plan_path"])
        _write_json(path, obj)
    _sync_transitions_plan_sha(fx)
    _rebuild_sums(fx)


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
        "g3",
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


def _remove_section(plan: str, num: int) -> str:
    out = []
    skip = False
    for line in plan.splitlines():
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


def _empty_section(plan: str, num: int) -> str:
    out = []
    skip_body = False
    for line in plan.splitlines():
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


def _remove_subsection(plan: str, sub: str) -> str:
    out = []
    skip = False
    for line in plan.splitlines():
        if re.match(rf"^###\s+{re.escape(sub)}\b", line):
            skip = True
            continue
        if skip and re.match(r"^(###|##)\s+", line):
            skip = False
        if not skip:
            out.append(line)
    return "\n".join(out) + "\n"


def _empty_subsection(plan: str, sub: str) -> str:
    out = []
    skip_body = False
    for line in plan.splitlines():
        if re.match(rf"^###\s+{re.escape(sub)}\b", line):
            skip_body = True
            out.append(line)
            continue
        if skip_body and re.match(r"^(###|##)\s+", line):
            skip_body = False
        if not skip_body:
            out.append(line)
    return "\n".join(out) + "\n"


# ── AC-1 / AC-2 / AC-3 / AC-16 — happy path ────────────────────────────


class TestHappyPathG3:
    def test_default_mode_is_dry_run_and_writes_nothing(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        before = (fx["d"] / "transitions.jsonl").read_bytes()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        assert out["gate"] == "G3"
        assert out["mode"] == "dry_run"
        assert out["structural_only"] is True
        assert out["structural_only_statement"] == STATEMENT
        assert out["findings"] == []
        assert (fx["d"] / "transitions.jsonl").read_bytes() == before
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []

    def test_apply_appends_valid_transition_and_assessment(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        before = _lines(fx["d"] / "transitions.jsonl")
        product_ptr = {
            "path": PRODUCT_REL,
            "sha256": _sha_file(fx["product_path"]),
        }
        cto_ptr = {"path": CTO_REL, "sha256": _sha_file(fx["cto_path"])}
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = _out(proc)
        assert out["result"] == "pass"
        lines = _lines(fx["d"] / "transitions.jsonl")
        assert len(lines) == len(before) + 1
        entry = json.loads(lines[-1])
        assert entry["schema_version"] == 1
        assert entry["intent"] == INTENT
        assert entry["gate"] == "G3"
        assert entry["from"] == "plan" and entry["to"] == "build"
        assert entry["verdict"] == "pass"
        assert entry["recorded_by"] == "writer"
        assert entry["actor"] == {
            "id": "engineering-changful",
            "role": "engineering",
            "record": product_ptr,
        }
        assert entry["checker"] == [
            {"id": "product-produck", "role": "product", "record": product_ptr},
            {"id": "architect-songsak", "role": "cto", "record": cto_ptr},
        ]
        assert entry["security_record"] is None
        assert entry["approval"] is None
        assert entry["refs"] == {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN}
        assert entry["automation"]["name"] == "sdlc-gate-g3"
        assert entry["automation"]["version"] == "0.1.0"
        assert entry["automation"]["script_sha256"] == _sha_file(GATE)
        assert entry["automation"]["invoked_by"] == "qa"
        assert entry["automation"]["attempts_log_sha256"] is None
        assert entry["prior_attempts"] == []
        assert entry["supersedes"] is None
        assert entry["note"] == f"automated by sdlc-gate-g3 (N=4) · {STATEMENT}"
        artifact_paths = [a["path"] for a in entry["artifacts"]]
        assert PRODUCT_REL in artifact_paths
        assert CTO_REL in artifact_paths
        assert FACTS_REL in artifact_paths
        assert any(p.startswith("automation/g3-assessment-") for p in artifact_paths)

        assessments = list((fx["d"] / "automation").glob("g3-assessment-*.json"))
        assert len(assessments) == 1
        assessment = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert assessment["result"] == "pass"
        assert assessment["gate"] == "G3"
        assert assessment["structural_only"] is True
        assert assessment["structural_only_statement"] == STATEMENT
        assert assessment["prior_attempts"] == []
        assert assessment["findings"] == []
        assert out["assessment_report"]["sha256"] == _sha_file(assessments[0])

        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "build"

    def test_pr_flag_equality(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, pr=PR_NUMBER)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        bad = _run_gate(fx, pr=999)
        assert bad.returncode == 1
        assert "I6_PR_MISMATCH" in _codes(bad)

    def test_apply_fail_then_pass_links_prior_attempts(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["product_path"].unlink()
        _rebuild_sums(fx)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 1, first.stdout + first.stderr
        attempts_path = fx["d"] / "automation" / "gate-attempts.jsonl"
        assert attempts_path.is_file()
        attempt_lines = _lines(attempts_path)
        assert len(attempt_lines) == 1
        attempt = json.loads(attempt_lines[0])
        assert attempt["attempt_id"] == f"{INTENT}-G3-1"
        assert attempt["verdict"] == "blocked"
        attempts_sha_before = _sha_bytes(attempts_path.read_bytes())

        _write_json(fx["product_path"], fx["product_rec"])
        _rebuild_sums(fx)
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        out = _out(second)
        line_sha = _sha_bytes(attempt_lines[0].encode("utf-8"))
        expected_prior = [{"attempt_id": f"{INTENT}-G3-1", "entry_sha256": line_sha}]
        assert out["prior_attempts"] == expected_prior
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["prior_attempts"] == expected_prior
        assert entry["automation"]["attempts_log_sha256"] == attempts_sha_before
        assessments = sorted(
            (fx["d"] / "automation").glob("g3-assessment-*.json"),
            key=lambda p: p.stat().st_mtime,
        )
        pass_assessment = json.loads(assessments[-1].read_text(encoding="utf-8"))
        assert pass_assessment["prior_attempts"] == expected_prior
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "build"

    def test_supersede_replay_allows_second_pass(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        first = _run_gate(fx, mode="--apply")
        assert first.returncode == 0, first.stdout + first.stderr
        g3_line = _lines(fx["d"] / "transitions.jsonl")[-1]
        g3_sha = _sha_bytes(g3_line.encode("utf-8"))
        superseded = {
            "schema_version": 1,
            "ts": "2026-12-19T06:00:00Z",
            "recorded_at": "2026-12-19T06:00:00Z",
            "intent": INTENT,
            "gate": "G3",
            "from": "plan",
            "to": "build",
            "verdict": "superseded",
            "actor": {
                "id": "engineering-changful",
                "role": "engineering",
                "record": None,
            },
            "checker": [
                {"id": "product-produck", "role": "product", "record": None},
                {"id": "architect-songsak", "role": "cto", "record": None},
            ],
            "security_record": None,
            "artifacts": [
                {"path": "plan.md", "sha256": _sha_file(fx["d"] / "plan.md")}
            ],
            "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
            "approval": None,
            "automation": None,
            "recorded_by": "writer",
            "prior_attempts": [],
            "supersedes": {"sha256": g3_sha},
            "note": "replay correction fixture",
        }
        sup = _append_transition(fx, superseded)
        assert sup.returncode == 0, sup.stdout + sup.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "plan"
        second = _run_gate(fx, mode="--apply")
        assert second.returncode == 0, second.stdout + second.stderr
        val2 = _validation(fx["d"])
        assert val2.returncode == 0, val2.stdout + val2.stderr
        assert json.loads(val2.stdout)["cursor"] == "build"


# ── AC-3 — forced attempt (M1/I1) ──────────────────────────────────────


class TestApplyForcedAttemptG3:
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
        assert attempt["attempt_id"] == f"{INTENT}-G3-1"
        assert attempt["intent"] == INTENT
        assert attempt["gate"] == "G3"
        assert attempt["from"] == "plan" and attempt["to"] == "build"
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
        assert attempt["automation"]["name"] == "sdlc-gate-g3"
        assert attempt["automation"]["version"] == "0.1.0"
        assert attempt["automation"]["script_sha256"] == _sha_file(GATE)
        assert attempt["automation"]["invoked_by"] == "qa"
        assert attempt["actor"] == {
            "id": "engineering-changful",
            "role": "engineering",
            "record": None,
        }
        assert attempt["checker"][0]["id"] == "product-produck"
        assert attempt["checker"][0]["role"] == "product"
        assert attempt["checker"][1]["id"] == "architect-songsak"
        assert attempt["checker"][1]["role"] == "cto"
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
        assert ids == [f"{INTENT}-G3-1", f"{INTENT}-G3-2"]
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


class TestC1SequenceG3:
    def test_missing_g2_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        lines = _lines(fx["d"] / "transitions.jsonl")
        _write(fx["d"] / "transitions.jsonl", "\n".join(lines[:2]) + "\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C1_CURSOR_NOT_PLAN" in codes
        assert "C1_G2_REQUIRED" in codes

    def test_cursor_not_plan_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C1_CURSOR_NOT_PLAN" in _codes(proc)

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
        _write(
            fx["d"] / "transitions.jsonl",
            "\n".join(lines[:1] + lines[2:]) + "\n",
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
        assert "C1_CURSOR_NOT_PLAN" in _codes(second)
        assert _lines(fx["d"] / "transitions.jsonl") == transitions_after_first
        attempts = _lines(fx["d"] / "automation" / "gate-attempts.jsonl")
        assert len(attempts) == 1
        assert json.loads(attempts[0])["attempt_id"] == f"{INTENT}-G3-1"
        assert _validate_attempts(fx["d"]).returncode == 0


# ── AC-4 — C2 plan structure (+F1) ─────────────────────────────────────


class TestC2PlanStructureG3:
    def test_plan_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["plan_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_PLAN_MISSING" in _codes(proc)

    @pytest.mark.parametrize("num", [2, 3, 4, 5, 6, 8])
    def test_section_missing_blocks(self, tmp_path: Path, num: int) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: _remove_section(p, num))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_SECTION_MISSING" in _codes(proc)

    def test_section_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: p + "\n## 4. Security impact\n- duplicate\n")
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SECTION_AMBIGUOUS" in _codes(proc)

    def test_section_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: _empty_section(p, 4))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SECTION_EMPTY" in _codes(proc)

    def test_files_table_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(p):
            return re.sub(
                r"## 2\. ไฟล์ที่ต้องแตะ\n\n\|.*?\n\n(?=## 3\.)",
                "## 2. ไฟล์ที่ต้องแตะ\n\nno table here\n\n",
                p,
                flags=re.S,
            )

        _mutate_plan(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_FILES_TABLE_MISSING" in _codes(proc)

    @pytest.mark.parametrize(
        "sub,code",
        [("3.1", "C2_TESTS_TO_WRITE_MISSING"), ("3.2", "C2_TESTS_TO_LOCK_MISSING")],
    )
    def test_test_plan_subsections_missing_blocks(
        self, tmp_path: Path, sub: str, code: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: _remove_subsection(p, sub))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert code in _codes(proc)

    def test_test_plan_subsection_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: _empty_subsection(p, "3.2"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_TESTS_SECTION_EMPTY" in _codes(proc)

    def test_ordered_steps_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: p.replace("1. [ ] step one\n2. [ ] step two", "- just a bullet"),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_ORDERED_STEPS_MISSING" in _codes(proc)

    def test_deviation_log_empty_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: _empty_section(p, 8))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_DEVIATION_LOG_EMPTY" in codes

    def test_rollback_note_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx, lambda p: p.replace("- rollback: revert commits", "- no special note")
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_ROLLBACK_NOTE_MISSING" in _codes(proc)

    def test_rollback_note_present_allows(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    def test_heading_inside_fence_ignored(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: (
                p
                + "\n```markdown\n## 4. Security impact\n- fake heading in fence\n```\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_heading_inside_html_comment_ignored(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: (
                p
                + "\n<!-- ## 4. Security impact -->\n<!-- - fake heading in comment -->\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

        # a required heading that exists only inside an HTML comment is missing
        fx2 = _make_fixture(tmp_path / "only_comment")
        _mutate_plan(
            fx2,
            lambda p: (
                _remove_section(p, 4) + "\n<!-- ## 4. Security impact\n- hidden -->\n"
            ),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 1
        assert "C2_SECTION_MISSING" in _codes(proc2)


# ── AC-5 — C2 spec version binding (+F3) ───────────────────────────────


class TestC2SpecVersionBindingG3:
    def test_spec_ref_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: (
                "\n".join(
                    ln for ln in p.splitlines() if "**Spec version ที่อ้าง:**" not in ln
                )
                + "\n"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_REF_MISSING" in _codes(proc)

    def test_spec_ref_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        plan = fx["plan_path"].read_text(encoding="utf-8")
        extra = (
            f"> **Intent:** {INTENT} · **Spec version ที่อ้าง:** {SPEC_VERSION} "
            f"(SHA-256: {_sha_file(fx['spec_path'])})\n"
        )
        _mutate_plan(fx, lambda p: p + "\n" + extra)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_REF_AMBIGUOUS" in _codes(proc)

    def test_spec_version_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        sha = _sha_file(fx["spec_path"])
        _mutate_plan(
            fx,
            lambda p: p.replace(
                f"**Spec version ที่อ้าง:** {SPEC_VERSION}", "**Spec version ที่อ้าง:**"
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert any(c.startswith("C2_SPEC_VERSION_") for c in _codes(proc))

    def test_spec_version_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: p.replace(
                f"**Spec version ที่อ้าง:** {SPEC_VERSION}",
                "**Spec version ที่อ้าง:** v0.2",
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_VERSION_MISMATCH" in _codes(proc)

    def test_spec_version_bump_blocks_old_plan(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["spec_path"], _spec_text(version="v0.2"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert "C2_SPEC_VERSION_MISMATCH" in codes
        assert "C2_SPEC_SHA_MISMATCH" in codes

    def test_spec_sha_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        sha = _sha_file(fx["spec_path"])
        _mutate_plan(fx, lambda p: p.replace(sha, ""))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_SHA_MISSING" in _codes(proc)

    def test_spec_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        sha = _sha_file(fx["spec_path"])
        _mutate_plan(fx, lambda p: p.replace(sha, "0" * 64))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_SHA_MISMATCH" in _codes(proc)

    def test_plan_intent_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(
            fx,
            lambda p: p.replace(
                f"**Intent:** {INTENT}", "**Intent:** INT-20261220-98", 1
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C2_PLAN_INTENT_MISMATCH" in codes or "C2_PLAN_INTENT_MISSING" in codes

    def test_valid_spec_ref_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    @pytest.mark.parametrize("kind", ["bad_version", "long_hex", "bad_intent"])
    def test_spec_ref_token_boundaries_reject_malformed(
        self, tmp_path: Path, kind: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        sha = _sha_file(fx["spec_path"])

        if kind == "bad_version":
            _mutate_plan(
                fx,
                lambda p: p.replace(
                    f"**Spec version ที่อ้าง:** {SPEC_VERSION}",
                    "**Spec version ที่อ้าง:** v0.1.2",
                ),
            )
            expected_prefix = "C2_SPEC_VERSION_"
        elif kind == "long_hex":
            _mutate_plan(fx, lambda p: p.replace(sha, "a" * 65))
            expected_prefix = "C2_SPEC_SHA_"
        else:
            _mutate_plan(
                fx,
                lambda p: p.replace(
                    f"> **Intent:** {INTENT} · **Spec version ที่อ้าง:**",
                    "> **Intent:** INT-20261220-011 · **Spec version ที่อ้าง:**",
                ),
            )
            expected_prefix = "C2_PLAN_INTENT_"

        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert any(c.startswith(expected_prefix) for c in _codes(proc))


# ── AC-6 — C2 AC coverage (+F1) ────────────────────────────────────────


class TestC2AcCoverageG3:
    @pytest.mark.parametrize("missing_ac", ["AC-1", "AC-2", "AC-3"])
    def test_missing_ac_coverage_blocks(self, tmp_path: Path, missing_ac: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: p.replace(missing_ac, "AC-X"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C2_AC_COVERAGE_MISSING" in _codes(proc)
        out = _out(proc)
        assert any(
            f.get("code") == "C2_AC_COVERAGE_MISSING"
            and missing_ac in f.get("detail", "")
            for f in out.get("findings", [])
        )

    def test_ac_prefix_not_confused_with_ac10(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _set_spec(fx, _spec_text(acs=("AC-1", "AC-2", "AC-10")))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        out = _out(proc)
        assert any(
            f.get("code") == "C2_AC_COVERAGE_MISSING" and "AC-10" in f.get("detail", "")
            for f in out.get("findings", [])
        )

    def test_empty_spec_ac_list_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _set_spec(fx, _spec_text(acs=()))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C2_SPEC_AC_LIST_EMPTY" in _codes(proc)

    def test_extra_plan_ac_allowed(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_plan(fx, lambda p: p.replace("AC-1 AC-2 AC-3", "AC-1 AC-2 AC-3 AC-99"))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_all_acs_present_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize("where", ["fence", "comment"])
    def test_ac_only_in_fence_or_comment_blocks(
        self, tmp_path: Path, where: str
    ) -> None:
        fx = _make_fixture(tmp_path)

        def mutate(p: str) -> str:
            p2 = p.replace("AC-2", "")
            if where == "fence":
                p2 += "\n```text\nAC-2\n```\n"
            else:
                p2 += "\n<!-- AC-2 -->\n"
            return p2

        _mutate_plan(fx, mutate)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        out = _out(proc)
        assert any(
            f.get("code") == "C2_AC_COVERAGE_MISSING" and "AC-2" in f.get("detail", "")
            for f in out.get("findings", [])
        )


# ── AC-7 — C3 checker records (+F2) ────────────────────────────────────


class TestC3CheckerRecordsG3:
    def test_product_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["product_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_PRODUCT_RECORD_MISSING" in codes
        assert "C7_CHECKER_PRODUCT_MISSING" in codes

    def test_cto_record_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cto_path"].unlink()
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_CTO_RECORD_MISSING" in codes
        assert "C7_CHECKER_CTO_MISSING" in codes

    def test_record_ambiguous_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write_json(fx["d"] / "records" / "g3-product-2.json", fx["product_rec"])
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_PRODUCT_RECORD_AMBIGUOUS" in _codes(proc)

    @pytest.mark.parametrize(
        "slot,verifier,code",
        [
            ("product", {"id": "architect-songsak", "role": "cto"}, "C3_PRODUCT_ROLE"),
            ("product", {"id": "qa", "role": "qa"}, "C3_PRODUCT_ROLE"),
            ("cto", {"id": "product-produck", "role": "product"}, "C3_CTO_ROLE"),
            ("cto", {"id": "nobody", "role": "cto"}, "C3_CTO_ROLE"),
        ],
    )
    def test_wrong_checker_role_blocks(
        self, tmp_path: Path, slot: str, verifier: dict, code: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if slot == "product":
            _mutate_product(fx, lambda r: r.update({"verifier": verifier}))
        else:
            _mutate_cto(fx, lambda r: r.update({"verifier": verifier}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert code in _codes(proc) or any(c.startswith("M4_") for c in _codes(proc))

    def test_wrong_maker_role_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_product(
            fx,
            lambda r: r.update({"maker": {"id": "architect-songsak", "role": "cto"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_MAKER_ROLE" in _codes(proc) or any(
            c.startswith("M4_") for c in _codes(proc)
        )

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_product(
            fx,
            lambda r: r.update({"maker": {"id": "product-produck", "role": "product"}}),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        codes = _codes(proc)
        assert "C3_SELF_APPROVAL" in codes or "C7_SELF_APPROVAL" in codes

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix", "veto"])
    def test_non_pass_verdict_blocks(self, tmp_path: Path, verdict: str) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_product(fx, lambda r: r.update({"verdict": verdict}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_VERDICT_NOT_PASS" in _codes(proc)

    def test_blocking_findings_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_cto(fx, lambda r: r["findings"].update({"blocking": 1}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_BLOCKING_FINDINGS" in _codes(proc)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261220-98"),
            ("gate", "G2"),
            ("head_sha", "b" * 40),
            ("spec_version", "v0.2"),
        ],
    )
    def test_record_binding_mismatch_blocks(
        self, tmp_path: Path, field: str, value: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_product(fx, lambda r: r.update({field: value}))
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C3_RECORD_BINDING" in _codes(proc)

    def test_invalid_record_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _write(fx["product_path"], "{bad json\n")
        _rebuild_sums(fx)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C3_PRODUCT_RECORD_INVALID" in _codes(proc)

    def test_record_override_outside_intent_dir_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        outside = _write_json(fx["tmp"] / "outside-product.json", fx["product_rec"])
        proc = _run_gate(fx, "--product-record", str(outside), mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        codes = _codes(proc)
        assert any(c.startswith("C3_PRODUCT_RECORD_") for c in codes)

    def test_both_records_valid_passes(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _out(proc)["result"] == "pass"

    @pytest.mark.parametrize("slot", ["product", "cto"])
    def test_record_override_omitting_discovered_record_blocks(
        self, tmp_path: Path, slot: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if slot == "product":
            bad = copy.deepcopy(fx["product_rec"])
            bad["verdict"] = "needs-fix"
            _write_json(fx["d"] / "records" / "g3-product-old.json", bad)
            _rebuild_sums(fx)
            proc = _run_gate(
                fx, "--product-record", str(fx["d"] / PRODUCT_REL), mode=None
            )
            expected = "C3_PRODUCT_RECORD_EXTRA"
        else:
            bad = copy.deepcopy(fx["cto_rec"])
            bad["verdict"] = "needs-fix"
            _write_json(fx["d"] / "records" / "g3-cto-old.json", bad)
            _rebuild_sums(fx)
            proc = _run_gate(fx, "--cto-record", str(fx["d"] / CTO_REL), mode=None)
            expected = "C3_CTO_RECORD_EXTRA"
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert expected in _codes(proc)


# ── AC-8 — C4/I6 facts binding ─────────────────────────────────────────


class TestI6FactsBindingG3:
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

    def test_gate_not_g3_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_facts(fx, lambda f: f.update({"gate": "G2"}))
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


class TestC4RequiredChecksG3:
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


# ── AC-9 — C4 compensating controls ────────────────────────────────────


class TestC4CompensatingG3:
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


# ── AC-10 — C5 evidence bundle ─────────────────────────────────────────


def _drop_sums_line(fx: dict, needle: str) -> None:
    sums_path = fx["d"] / "SHA256SUMS.txt"
    keep = [
        line
        for line in sums_path.read_text(encoding="utf-8").splitlines()
        if needle not in line
    ]
    _write(sums_path, "\n".join(keep) + "\n")


class TestC5EvidenceBundleG3:
    def test_sha256sums_missing_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        (fx["d"] / "SHA256SUMS.txt").unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_SHA256SUMS_MISSING" in _codes(proc)

    def test_sha256sums_missing_entry_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _drop_sums_line(fx, PRODUCT_REL)
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1
        assert "C5_NOT_IN_SHA256SUMS" in _codes(proc)

    def test_evidence_file_deleted_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        fx["cto_path"].unlink()
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C5_EVIDENCE_MISSING" in _codes(proc)

    def test_sha_mismatch_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        with open(fx["product_path"], "a", encoding="utf-8") as fh:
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
            ("plan.md", "  plan.md"),
            ("product_record", PRODUCT_REL),
            ("cto_record", CTO_REL),
            ("g3_facts", FACTS_REL),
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

    @pytest.mark.parametrize("missing", ["spec", "plan"])
    def test_spec_or_plan_missing_blocks_not_crash(
        self, tmp_path: Path, missing: str
    ) -> None:
        fx = _make_fixture(tmp_path)
        if missing == "spec":
            fx["spec_path"].unlink()
            expected = "C5_SPEC_MISSING"
        else:
            fx["plan_path"].unlink()
            expected = "C5_PLAN_MISSING"
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert expected in _codes(proc)
        assert "Traceback" not in proc.stderr


# ── AC-12 — C6 structural-only marker (+F6) ────────────────────────────


class TestC6StructuralOnlyMarkerG3:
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
        assessments = list((fx["d"] / "automation").glob("g3-assessment-*.json"))
        assert len(assessments) == 1
        obj = json.loads(assessments[0].read_text(encoding="utf-8"))
        assert obj["structural_only"] is True
        assert obj["structural_only_statement"] == STATEMENT

    def test_transition_note_includes_statement(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        proc = _run_gate(fx, mode="--apply")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["note"] == f"automated by sdlc-gate-g3 (N=4) · {STATEMENT}"
        assert STATEMENT in entry["note"]

    def test_statement_constant_exact_text(self, tmp_path: Path) -> None:
        spec = importlib.util.spec_from_file_location("sdlc_gate_g3_mod", GATE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert mod.G3_STRUCTURAL_ONLY_STATEMENT == (
            "structural only — judgment ยังเป็นของ Product/CTO/CyberSec"
        )
        assert "\u2014" in mod.G3_STRUCTURAL_ONLY_STATEMENT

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
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []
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
            "mod.G3_STRUCTURAL_ONLY_STATEMENT = 'wrong statement'; "
            "sys.exit(mod.main(sys.argv[1:]))"
        )
        args = [
            sys.executable,
            "-c",
            code,
            "g3",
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
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


# ── AC-13 — C7 maker≠checker + audit-log guard ─────────────────────────


class TestC7MakerCheckerM4G3:
    def test_entry_requires_product_and_cto_checkers(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        roles = [c["role"] for c in entry["checker"]]
        assert roles == ["product", "cto"]

        sub = tmp_path / "missing_product"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        fx2["product_path"].unlink()
        _rebuild_sums(fx2)
        proc = _run_gate(fx2, mode=None)
        assert proc.returncode == 1
        assert "C7_CHECKER_PRODUCT_MISSING" in _codes(proc)

        sub2 = tmp_path / "missing_cto"
        sub2.mkdir()
        fx3 = _make_fixture(sub2)
        fx3["cto_path"].unlink()
        _rebuild_sums(fx3)
        proc3 = _run_gate(fx3, mode=None)
        assert proc3.returncode == 1
        assert "C7_CHECKER_CTO_MISSING" in _codes(proc3)

    def test_actor_is_engineering_role_engineering(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        ok = _run_gate(fx, mode="--apply")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        entry = json.loads(_lines(fx["d"] / "transitions.jsonl")[-1])
        assert entry["actor"]["id"] == "engineering-changful"
        assert entry["actor"]["role"] == "engineering"
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr

        sub = tmp_path / "actor_drift"
        sub.mkdir()
        fx2 = _make_fixture(sub)
        cfg = _write_config_variant(
            fx2,
            "cfg-maker-drift.json",
            lambda c: c["gate_roles"]["G3"].update({"maker_roles": ["qa"]}),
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
        _mutate_cto(
            fx,
            lambda r: r.update(
                {"verifier": {"id": "product-produck", "role": "product"}}
            ),
        )
        proc = _run_gate(fx, mode=None)
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "C7_CHECKER_IDS_NOT_DISTINCT" in _codes(proc)

        sub2 = tmp_path / "actor_checker"
        sub2.mkdir()
        fx2 = _make_fixture(sub2)
        _mutate_product(
            fx2,
            lambda r: r.update(
                {"verifier": {"id": "engineering-changful", "role": "engineering"}}
            ),
        )
        proc2 = _run_gate(fx2, mode=None)
        assert proc2.returncode == 1, proc2.stdout + proc2.stderr
        assert "C7_SELF_APPROVAL" in _codes(proc2)

    def test_self_approval_blocks(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        _mutate_product(
            fx,
            lambda r: r.update({"maker": {"id": "product-produck", "role": "product"}}),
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
        _mutate_product(fx, lambda r: r["artifacts"].append(art))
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
        assert json.loads(val.stdout)["cursor"] == "build"


# ── AC-14 — C8 config + pinned sha self-check (I2) ─────────────────────


class TestConfigAndPinnedShaG3:
    def _assert_exit_2_no_side_effects(self, fx: dict, proc) -> None:
        assert proc.returncode == 2, proc.stdout + proc.stderr
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []
        assert len(_lines(fx["d"] / "transitions.jsonl")) == 3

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
        bad = _write(fx["d"] / "automation" / "g3-facts-bad.json", "{bad facts\n")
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
            lambda c: c["gates"]["G3"].update({"required_evidence": evidence}),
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
            lambda c: c["gates"]["G3"].update({"required_checks": checks}),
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
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []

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
        assert list((fx["d"] / "automation").glob("g3-assessment-*.json")) == []
        assert not (fx["d"] / "automation" / "gate-attempts.jsonl").exists()


# ── AC-15 — writer automated G3 records ────────────────────────────────


def _g3_pass_entry(fx: dict) -> dict:
    product_ptr = {"path": PRODUCT_REL, "sha256": _sha_file(fx["product_path"])}
    cto_ptr = {"path": CTO_REL, "sha256": _sha_file(fx["cto_path"])}
    return {
        "schema_version": 1,
        "ts": "2026-12-19T06:00:00Z",
        "recorded_at": "2026-12-19T06:00:00Z",
        "intent": INTENT,
        "gate": "G3",
        "from": "plan",
        "to": "build",
        "verdict": "pass",
        "actor": {
            "id": "engineering-changful",
            "role": "engineering",
            "record": product_ptr,
        },
        "checker": [
            {"id": "product-produck", "role": "product", "record": product_ptr},
            {"id": "architect-songsak", "role": "cto", "record": cto_ptr},
        ],
        "security_record": None,
        "artifacts": [
            {"path": "plan.md", "sha256": _sha_file(fx["d"] / "plan.md")},
            product_ptr,
            cto_ptr,
        ],
        "refs": {"pr": PR_NUMBER, "head": fx["head"], "ci_run": CI_RUN},
        "approval": None,
        "automation": {
            "name": "sdlc-gate-g3",
            "version": "0.1.0",
            "script_sha256": "a" * 64,
            "invoked_by": "qa",
            "attempts_log_sha256": None,
        },
        "recorded_by": "writer",
        "prior_attempts": [],
        "supersedes": None,
        "note": f"automated by sdlc-gate-g3 (N=4) · {STATEMENT}",
    }


class TestWriterAutomatedG3Record:
    def test_automated_g3_pass_requires_product_and_cto_records(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g3_pass_entry(fx)
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "build"

        cases = [
            ("actor_record_null", lambda e: e["actor"].update({"record": None})),
            (
                "product_checker_record_null",
                lambda e: e["checker"][0].update({"record": None}),
            ),
            (
                "cto_checker_record_null",
                lambda e: e["checker"][1].update({"record": None}),
            ),
        ]
        for name, mutate in cases:
            sub = tmp_path / name
            sub.mkdir()
            fxn = _make_fixture(sub)
            e = _g3_pass_entry(fxn)
            mutate(e)
            bad = _append_transition(fxn, e)
            assert bad.returncode == 1, f"{name}: {bad.stdout}\n{bad.stderr}"

    def test_g3_refs_head_required(self, tmp_path: Path) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g3_pass_entry(fx)
        entry["refs"]["head"] = None
        bad = _append_transition(fx, entry)
        assert bad.returncode == 1, bad.stdout + bad.stderr
        assert "REFS_HEAD_REQUIRED" in bad.stdout

    def test_manual_g3_pass_without_refs_head_still_valid_for_legacy(
        self, tmp_path: Path
    ) -> None:
        fx = _make_fixture(tmp_path)
        entry = _g3_pass_entry(fx)
        entry["automation"] = None
        entry["refs"]["head"] = None
        ok = _append_transition(fx, entry)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        val = _validation(fx["d"])
        assert val.returncode == 0, val.stdout + val.stderr
        assert json.loads(val.stdout)["cursor"] == "build"

    def test_automated_g3_role_drift_or_non_pass_rejected(self, tmp_path: Path) -> None:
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
            entry = _g3_pass_entry(fx)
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
                alt = copy.deepcopy(fx["product_rec"])
                alt["verdict"] = "pass-with-notes"
                alt_path = _write_json(fx["d"] / "records" / "g3-product-alt.json", alt)
                ptr = {
                    "path": "records/g3-product-alt.json",
                    "sha256": _sha_file(alt_path),
                }
                entry["actor"]["record"] = ptr
                entry["checker"][0]["record"] = ptr
            else:
                alt = copy.deepcopy(fx["cto_rec"])
                alt["head_sha"] = "b" * 40
                alt_path = _write_json(fx["d"] / "records" / "g3-cto-alt.json", alt)
                ptr = {
                    "path": "records/g3-cto-alt.json",
                    "sha256": _sha_file(alt_path),
                }
                entry["checker"][1]["record"] = ptr
            bad = _append_transition(fx, entry)
            assert bad.returncode == 1, f"{case}: {bad.stdout}\n{bad.stderr}"

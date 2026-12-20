"""Tests for scripts/validate-rehearsal-freshness.py + policy/manifest (P4-5: AC-19..21).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).
Hermetic: tmp fixture roots + subprocess CLI, no network, no skips.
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
SCRIPT = REPO_ROOT / "scripts" / "validate-rehearsal-freshness.py"
REAL_MANIFEST = REPO_ROOT / "docs" / "runbooks" / "rehearsal-manifest.json"
POLICY_DOC = REPO_ROOT / "docs" / "runbooks" / "ROLLBACK-REHEARSAL-POLICY.md"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run(args: list[str]):
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=e,
        timeout=60,
    )


def _make_fixture(tmp_path: Path):
    root = tmp_path / "repo"
    runbook = _write(root / "docs" / "runbooks" / "rollback-a.md", "# rollback A\n")
    script = _write(root / "scripts" / "restart-thing.sh", "#!/bin/sh\necho ok\n")
    auto = _write(root / "scripts" / "validate-auto.py", "print('ok')\n")
    manifest = {
        "schema_version": 1,
        "routes": [
            {
                "id": "route-a",
                "runbook": "docs/runbooks/rollback-a.md",
                "runbook_sha256": _sha(runbook),
                "scripts": [
                    {"path": "scripts/restart-thing.sh", "sha256": _sha(script)}
                ],
                "rehearsal_date": "2026-12-15",
                "evidence_dir": "bus/evidence/2026-12-15/rollback-rehearsal/path-a/",
                "rto_ms": 17,
                "unrehearsed": [],
            }
        ],
        "automation": [
            {
                "id": "auto-1",
                "script": "scripts/validate-auto.py",
                "sha256": _sha(auto),
                "evidence_ref": "bus/evidence/sdlc-loop/phase4/p4-3-pr-intent/hook-tests/",
            }
        ],
        "unrehearsed": ["app :8766 real-process restart — before Phase 5"],
    }
    mpath = root / "docs" / "runbooks" / "rehearsal-manifest.json"
    _write(mpath, json.dumps(manifest))
    return root, mpath, manifest, runbook, script, auto


class TestFreshness:
    def test_fresh_manifest_exit_0(self, tmp_path: Path) -> None:
        root, mpath, manifest, *_ = _make_fixture(tmp_path)
        proc = _run(["--root", str(root), "--manifest", str(mpath)])
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        assert out["ok"] is True
        assert any("8766" in str(u) for u in out["unrehearsed"])

    @pytest.mark.parametrize("target", ["runbook", "script", "automation"])
    def test_modified_pinned_file_is_stale_exit_1(
        self, target: str, tmp_path: Path
    ) -> None:
        root, mpath, manifest, runbook, script, auto = _make_fixture(tmp_path)
        victim = {"runbook": runbook, "script": script, "automation": auto}[target]
        victim.write_text("changed after manifest\n", encoding="utf-8")
        proc = _run(["--root", str(root), "--manifest", str(mpath)])
        assert proc.returncode == 1, proc.stdout + proc.stderr

    @pytest.mark.parametrize("target", ["runbook", "script", "automation"])
    def test_missing_pinned_file_is_stale_exit_1(
        self, target: str, tmp_path: Path
    ) -> None:
        root, mpath, manifest, runbook, script, auto = _make_fixture(tmp_path)
        victim = {"runbook": runbook, "script": script, "automation": auto}[target]
        victim.unlink()
        proc = _run(["--root", str(root), "--manifest", str(mpath)])
        assert proc.returncode == 1, proc.stdout + proc.stderr

    def test_missing_manifest_exit_2(self, tmp_path: Path) -> None:
        proc = _run(["--manifest", str(tmp_path / "nope.json")])
        assert proc.returncode == 2

    def test_bad_json_manifest_exit_2(self, tmp_path: Path) -> None:
        bad = _write(tmp_path / "bad.json", "{not json")
        proc = _run(["--manifest", str(bad)])
        assert proc.returncode == 2

    @pytest.mark.parametrize(
        "mutation",
        [
            "bad_schema_version",
            "missing_routes",
            "route_missing_key",
            "missing_automation",
            "auto_missing_key",
        ],
    )
    def test_schema_error_exit_2(self, mutation: str, tmp_path: Path) -> None:
        root, mpath, manifest, *_ = _make_fixture(tmp_path)
        if mutation == "bad_schema_version":
            manifest["schema_version"] = 2
        elif mutation == "missing_routes":
            manifest.pop("routes")
        elif mutation == "route_missing_key":
            manifest["routes"][0].pop("runbook_sha256")
        elif mutation == "missing_automation":
            manifest.pop("automation")
        elif mutation == "auto_missing_key":
            manifest["automation"][0].pop("sha256")
        _write(mpath, json.dumps(manifest))
        proc = _run(["--root", str(root), "--manifest", str(mpath)])
        assert proc.returncode == 2, f"{mutation}: {proc.stdout} {proc.stderr}"

    def test_usage_error_exit_2(self) -> None:
        proc = _run(["--not-a-flag"])
        assert proc.returncode == 2


class TestPolicyDoc:
    def test_policy_doc_covers_required_sections(self) -> None:
        assert POLICY_DOC.is_file()
        text = POLICY_DOC.read_text(encoding="utf-8").lower()
        for token in (
            "trigger",
            "fail-closed",
            "rehears",
            "sha256",
            "8766",
            "automation",
        ):
            assert token in text, f"policy doc missing {token!r}"


class TestRealManifest:
    def test_shipped_manifest_is_fresh(self) -> None:
        proc = _run([])
        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        assert out["ok"] is True
        unrehearsed = " ".join(str(u) for u in out["unrehearsed"])
        # EX-10 app :8766 real-process rehearsal CLOSED 2026-12-20 (RTO 1044 ms)
        assert "8766" not in unrehearsed
        manifest = json.loads(REAL_MANIFEST.read_text(encoding="utf-8"))
        route = next(r for r in manifest["routes"] if r["id"] == "app-busd-restart")
        assert "8766" not in " ".join(route["unrehearsed"])
        assert "1044" in route["notes"]
        assert "path-c-app" in route["notes"]

    def test_real_manifest_pins_routes_and_phase4_scripts(self) -> None:
        manifest = json.loads(REAL_MANIFEST.read_text(encoding="utf-8"))
        assert manifest["schema_version"] == 1
        runbooks = {r["runbook"] for r in manifest["routes"]}
        assert runbooks == {
            "docs/runbooks/rollback-config-deploy.md",
            "docs/runbooks/rollback-mcp-restart.md",
            "docs/runbooks/rollback-app-busd-restart.md",
        }
        scripts = {a["script"] for a in manifest["automation"]}
        assert scripts == {
            "scripts/sdlc-gate.py",
            "scripts/sdlc-transition.py",
            "scripts/validate-pr-intent.py",
            "scripts/validate-security-veto-label.py",
            "scripts/validate-rehearsal-freshness.py",
        }
        pinned_misc = set()
        for route in manifest["routes"]:
            pinned_misc.update(s["path"] for s in route["scripts"])
        assert "scripts/restart-mcp.sh" in pinned_misc
        assert "scripts/restart-solocorp.sh" in pinned_misc

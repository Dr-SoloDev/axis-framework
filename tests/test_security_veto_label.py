"""Tests for scripts/validate-security-veto-label.py (P4-2: AC-14).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).
Hermetic: pure function + subprocess CLI, no network, no skips.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "validate-security-veto-label.py"
CI_YAML = REPO_ROOT / ".github" / "workflows" / "ci.yml"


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


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "validate_security_veto_label", SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TestLabelCheck:
    def test_evaluate_labels_veto_blocks(self) -> None:
        mod = _load_module()
        code, message = mod.evaluate_labels({"bug", "security-veto"})
        assert code == 1
        assert "security-veto" in message

    def test_evaluate_labels_without_veto_passes(self) -> None:
        mod = _load_module()
        code, _ = mod.evaluate_labels({"bug", "documentation"})
        assert code == 0
        code2, _ = mod.evaluate_labels(set())
        assert code2 == 0

    def test_evaluate_labels_exact_match_only(self) -> None:
        mod = _load_module()
        code, _ = mod.evaluate_labels({"security-veto-adjacent", "not-security-veto"})
        assert code == 0

    def test_parse_labels(self) -> None:
        mod = _load_module()
        assert mod.parse_labels("bug, security-veto ,,enhancement") == {
            "bug",
            "security-veto",
            "enhancement",
        }
        assert mod.parse_labels("") == set()

    def test_cli_labels_veto_exit_1(self) -> None:
        proc = _run(["--labels", "bug,security-veto"])
        assert proc.returncode == 1
        assert "security-veto" in (proc.stdout + proc.stderr)

    def test_cli_labels_clean_exit_0(self) -> None:
        proc = _run(["--labels", "bug,documentation"])
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert _run(["--labels", ""]).returncode == 0

    def test_cli_event_path_with_veto_exit_1(self, tmp_path: Path) -> None:
        event = {
            "pull_request": {"labels": [{"name": "bug"}, {"name": "security-veto"}]}
        }
        p = tmp_path / "event.json"
        p.write_text(json.dumps(event), encoding="utf-8")
        proc = _run(["--event-path", str(p)])
        assert proc.returncode == 1

    def test_cli_event_path_without_veto_exit_0(self, tmp_path: Path) -> None:
        event = {"pull_request": {"labels": [{"name": "bug"}]}}
        p = tmp_path / "event.json"
        p.write_text(json.dumps(event), encoding="utf-8")
        proc = _run(["--event-path", str(p)])
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_cli_input_errors_exit_2(self, tmp_path: Path) -> None:
        assert _run([]).returncode == 2
        assert _run(["--event-path", str(tmp_path / "missing.json")]).returncode == 2
        bad = tmp_path / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        assert _run(["--event-path", str(bad)]).returncode == 2
        no_pr = tmp_path / "no-pr.json"
        no_pr.write_text(json.dumps({"action": "opened"}), encoding="utf-8")
        assert _run(["--event-path", str(no_pr)]).returncode == 2

    def test_ci_workflow_has_security_veto_label_job(self) -> None:
        text = CI_YAML.read_text(encoding="utf-8")
        assert "Security Veto Label Check" in text
        assert "validate-security-veto-label.py" in text
        m = re.search(
            r'name:\s*"Security Veto Label Check"[\s\S]{0,400}?runs-on:',
            text,
        )
        assert m is not None, "Security Veto Label Check job not found"
        block = text[m.start() : m.start() + 600]
        assert "if: github.event_name == 'pull_request'" in block
        assert "permissions:" in block
        assert "pull-requests: read" in block
        assert "gh api" in text

"""Tests for scripts/validate-pr-intent.py + PR template (P4-3: AC-15..18).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).
Hermetic: subprocess CLI + real template/ci.yml reads, no network, no skips.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "validate-pr-intent.py"
TEMPLATE = REPO_ROOT / ".github" / "pull_request_template.md"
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


class TestTemplate:
    def test_template_has_required_fields(self) -> None:
        assert TEMPLATE.is_file()
        text = TEMPLATE.read_text(encoding="utf-8")
        for token in ("Intent", "Spec version", "Plan", "Evidence", "Rollback"):
            assert token in text, f"template missing {token!r}"
        assert not re.search(r"INT-\d{8}-\d{2}", text)
        assert not re.search(r"v\d+\.\d+", text)

    def test_unfilled_template_is_rejected(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")
        proc = _run(["--title", "chore: update", "--body", text])
        assert proc.returncode == 1, proc.stdout + proc.stderr


class TestValidator:
    def test_title_and_body_combined_passes(self) -> None:
        proc = _run(
            [
                "--title",
                "feat: INT-20261215-02 foundation",
                "--body",
                "Spec v0.2 · plan v0.3",
            ]
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_missing_intent_rejected(self) -> None:
        proc = _run(["--title", "feat: something", "--body", "Spec v0.2"])
        assert proc.returncode == 1

    def test_missing_spec_version_rejected(self) -> None:
        proc = _run(["--title", "feat: INT-20261215-02 thing", "--body", "no version"])
        assert proc.returncode == 1

    @pytest.mark.parametrize(
        "bad",
        ["INT-2026-1", "INT-20261215-2", "int-20261215-02", "INT-20261215-2"],
    )
    def test_malformed_intent_rejected(self, bad: str) -> None:
        proc = _run(["--title", f"feat: {bad} thing", "--body", "spec v0.2"])
        assert proc.returncode == 1, f"{bad}: {proc.stdout} {proc.stderr}"

    @pytest.mark.parametrize("bad", ["vX.Y", "V0.2", "v0", "version 0.2"])
    def test_malformed_spec_version_rejected(self, bad: str) -> None:
        proc = _run(["--title", "feat: INT-20261215-02 thing", "--body", bad])
        assert proc.returncode == 1, f"{bad}: {proc.stdout} {proc.stderr}"

    def test_event_path_valid(self, tmp_path: Path) -> None:
        event = {
            "pull_request": {
                "title": "feat: INT-20261215-02 · spec v0.2",
                "body": "Body",
                "labels": [{"name": "bug"}],
                "head": {"ref": "feat/int-20261215-02-phase4-foundations"},
            }
        }
        p = tmp_path / "event.json"
        p.write_text(json.dumps(event), encoding="utf-8")
        proc = _run(["--event-path", str(p)])
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_event_path_missing_intent_rejected(self, tmp_path: Path) -> None:
        event = {
            "pull_request": {
                "title": "feat: no intent",
                "body": "spec v0.2",
                "labels": [],
                "head": {"ref": "feat/x"},
            }
        }
        p = tmp_path / "event.json"
        p.write_text(json.dumps(event), encoding="utf-8")
        proc = _run(["--event-path", str(p)])
        assert proc.returncode == 1

    def test_input_errors_exit_2(self, tmp_path: Path) -> None:
        assert _run([]).returncode == 2
        assert _run(["--event-path", str(tmp_path / "missing.json")]).returncode == 2
        bad = tmp_path / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        assert _run(["--event-path", str(bad)]).returncode == 2
        no_pr = tmp_path / "no-pr.json"
        no_pr.write_text(json.dumps({"action": "opened"}), encoding="utf-8")
        assert _run(["--event-path", str(no_pr)]).returncode == 2


class TestExemptions:
    def test_dependabot_head_ref_exempt(self) -> None:
        proc = _run(
            [
                "--title",
                "Bump foo from 1.0 to 1.1",
                "--body",
                "",
                "--head-ref",
                "dependabot/npm_and_yarn/foo-1.1",
            ]
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_dependabot_nested_ref_exempt(self) -> None:
        proc = _run(
            ["--title", "Bump", "--body", "", "--head-ref", "dependabot/go_modules/x/y"]
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "ref", ["x/dependabot", "dependabot", "dependabot2/foo", "feat/dependabot/x"]
    )
    def test_lookalike_ref_not_exempt(self, ref: str) -> None:
        proc = _run(["--title", "Bump", "--body", "", "--head-ref", ref])
        assert proc.returncode == 1, f"{ref}: {proc.stdout} {proc.stderr}"

    def test_no_intent_label_exempt(self) -> None:
        proc = _run(
            [
                "--title",
                "chore: docs only",
                "--body",
                "",
                "--labels",
                "documentation,no-intent",
            ]
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_normal_pr_with_other_labels_still_requires_tokens(self) -> None:
        proc = _run(
            [
                "--title",
                "chore: docs only",
                "--body",
                "",
                "--labels",
                "bug,documentation",
            ]
        )
        assert proc.returncode == 1

    def test_exemption_does_not_pass_lookalike(self) -> None:
        proc = _run(
            [
                "--title",
                "chore: docs only",
                "--body",
                "",
                "--labels",
                "bug",
                "--head-ref",
                "x/dependabot",
            ]
        )
        assert proc.returncode == 1

    def test_event_path_exemptions(self, tmp_path: Path) -> None:
        dep = {
            "pull_request": {
                "title": "Bump",
                "body": "",
                "labels": [],
                "head": {"ref": "dependabot/pip/x"},
            }
        }
        p = tmp_path / "dep.json"
        p.write_text(json.dumps(dep), encoding="utf-8")
        assert _run(["--event-path", str(p)]).returncode == 0

        lab = {
            "pull_request": {
                "title": "chore",
                "body": "",
                "labels": [{"name": "no-intent"}],
                "head": {"ref": "docs/x"},
            }
        }
        p2 = tmp_path / "lab.json"
        p2.write_text(json.dumps(lab), encoding="utf-8")
        assert _run(["--event-path", str(p2)]).returncode == 0


class TestCiJob:
    def test_ci_workflow_has_pr_intent_job(self) -> None:
        text = CI_YAML.read_text(encoding="utf-8")
        assert "PR Intent / Spec Check" in text
        assert "validate-pr-intent.py" in text
        m = re.search(
            r'name:\s*"PR Intent / Spec Check"[\s\S]{0,400}?runs-on:',
            text,
        )
        assert m is not None, "PR Intent / Spec Check job not found"
        block = text[m.start() : m.start() + 600]
        assert "if: github.event_name == 'pull_request'" in block
        assert "permissions:" in block
        assert "pull-requests: read" in block
        assert "github.event_path" in text

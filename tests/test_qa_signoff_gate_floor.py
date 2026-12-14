"""X4 regression tests — QA sign-off uses the same 9% coverage floor as CI.

ADR-029 X4 (Owner decision 2026-12-08): keep 9% as the mandatory floor first,
raise per module only via a new ADR; do not require 80% today.

NOTE: ``tests/test-qa-signoff.py`` (hyphen) is not collected by the pytest.ini
``test_*.py`` pattern, so this file carries the CI-collected guard tests for
the same change, plus the core sign-off tests ported from that file
(_save_signoff, run_signoff auto-determine, CLI default auto-determine).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

import workers.qa_signoff_gate as gate

REPO_ROOT = Path(__file__).resolve().parent.parent
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
DEPLOY_GATE = REPO_ROOT / "scripts" / "deploy-qa-gate.py"


def _load_deploy_gate():
    spec = importlib.util.spec_from_file_location("deploy_qa_gate_x4", DEPLOY_GATE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_coverage_floor_is_nine_percent() -> None:
    assert gate.COVERAGE_FLOOR == 9
    assert gate.MIN_COVERAGE == 9
    assert gate.CONDITIONAL_MIN_COVERAGE == 9


@pytest.mark.locked
def test_floor_matches_ci_and_deploy_wrapper() -> None:
    """The single standard must be the same value CI and /deploy run."""
    deploy = _load_deploy_gate()
    assert f"--threshold={gate.COVERAGE_FLOOR}" in deploy.CI_QA_GATE_ARGS
    assert f"--threshold={gate.COVERAGE_FLOOR}" in CI_YML.read_text(encoding="utf-8")


def test_validation_accepts_at_and_above_floor() -> None:
    for coverage in (9, 50, 75.3, 80):
        result = gate._validate_signoff(
            {
                "test_coverage": coverage,
                "critical_bugs": 0,
                "high_bugs": 0,
                "medium_bugs": 0,
                "low_bugs": 0,
                "regression_pass": True,
            }
        )
        assert result == "APPROVED", coverage


@pytest.mark.locked
def test_validation_rejects_below_floor() -> None:
    result = gate._validate_signoff(
        {
            "test_coverage": 8,
            "critical_bugs": 0,
            "high_bugs": 0,
            "medium_bugs": 0,
            "low_bugs": 0,
            "regression_pass": True,
        }
    )
    assert result == "REJECTED"


def test_bug_counts_still_conditional_or_rejected() -> None:
    base = {
        "test_coverage": 75,
        "critical_bugs": 0,
        "high_bugs": 0,
        "medium_bugs": 0,
        "low_bugs": 0,
        "regression_pass": True,
    }
    assert gate._validate_signoff({**base, "medium_bugs": 5}) == "CONDITIONAL"
    assert gate._validate_signoff({**base, "high_bugs": 1}) == "REJECTED"
    assert gate._validate_signoff({**base, "critical_bugs": 1}) == "REJECTED"


# ── Ported from tests/test-qa-signoff.py so CI actually runs them (F2) ──────


@pytest.fixture
def signoff_dir(tmp_path, monkeypatch):
    d = tmp_path / "qa-signoff"
    monkeypatch.setattr(gate, "SIGNOFF_DIR", d)
    return d


def test_save_signoff_uses_top_level_feature(signoff_dir):
    """_save_signoff reads record['feature'] (regression: KeyError on qa_signoff.feature)."""
    record = {
        "feature": "checkout/v2",
        "qa_signoff": {
            "date": "2026-12-15T00:00:00+00:00",
            "status": "APPROVED",
        },
    }
    path = gate._save_signoff(record)
    assert path.exists()
    assert path.parent == signoff_dir
    assert path.name == "signoff-checkout-v2-2026-12-15.json"
    assert json.loads(path.read_text(encoding="utf-8"))["feature"] == "checkout/v2"


def test_save_signoff_falls_back_to_qa_signoff_feature(signoff_dir):
    """Fallback: a record without top-level feature still saves (or unknown)."""
    record = {
        "qa_signoff": {
            "feature": "legacy feature",
            "date": "2026-12-15T00:00:00+00:00",
            "status": "APPROVED",
        },
    }
    path = gate._save_signoff(record)
    assert path.exists()
    assert path.name == "signoff-legacy-feature-2026-12-15.json"


def test_run_signoff_auto_determine_approve(signoff_dir):
    """No explicit status -> _validate_signoff decides (75% >= 9% floor)."""
    record = gate.run_signoff(
        feature="auto-approve",
        tester="QA-Bot",
        coverage=75,
        regression_pass=True,
    )
    assert record["qa_signoff"]["status"] == "APPROVED"
    assert record["_filepath"]


def test_run_signoff_auto_determine_reject(signoff_dir):
    """No explicit status -> below the 9% floor is REJECTED."""
    record = gate.run_signoff(
        feature="auto-reject",
        tester="QA-Bot",
        coverage=8,
        regression_pass=True,
    )
    assert record["qa_signoff"]["status"] == "REJECTED"


def test_cli_default_status_is_none_auto_determine():
    args = gate.parse_args(["--feature", "checkout"])
    assert args.status is None
    assert args.tester == "unknown"


def test_cli_without_status_auto_determines_approved(signoff_dir, monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "qa-signoff",
            "--feature",
            "cli-auto",
            "--tester",
            "t",
            "--coverage",
            "75",
            "--regression-pass",
        ],
    )
    assert gate.main() == 0  # APPROVED -> exit 0
    saved = list(signoff_dir.glob("signoff-cli-auto-*.json"))
    assert saved, "sign-off record should be saved"
    assert json.loads(saved[0].read_text(encoding="utf-8"))["qa_signoff"]["status"] == "APPROVED"


def test_cli_without_status_auto_determines_rejected(signoff_dir, monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "qa-signoff",
            "--feature",
            "cli-auto-reject",
            "--tester",
            "t",
            "--coverage",
            "8",
            "--regression-pass",
        ],
    )
    assert gate.main() == 1  # REJECTED -> exit 1


def test_cli_explicit_status_still_overrides(signoff_dir, monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "qa-signoff",
            "--feature",
            "cli-explicit",
            "--status",
            "CONDITIONAL",
            "--tester",
            "t",
            "--coverage",
            "75",
            "--regression-pass",
        ],
    )
    assert gate.main() == 2  # CONDITIONAL -> exit 2

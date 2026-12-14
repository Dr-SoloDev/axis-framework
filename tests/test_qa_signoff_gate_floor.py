"""X4 regression tests — QA sign-off uses the same 9% coverage floor as CI.

ADR-029 X4 (Owner decision 2026-12-08): keep 9% as the mandatory floor first,
raise per module only via a new ADR; do not require 80% today.

NOTE: ``tests/test-qa-signoff.py`` (hyphen) is not collected by the pytest.ini
``test_*.py`` pattern, so this file carries the CI-collected guard tests for
the same change.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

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

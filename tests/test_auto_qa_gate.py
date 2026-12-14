"""B2 regression tests — auto_qa_gate must fail closed when coverage is unreadable.

pytest itself is never run: ``run_tests`` and ``record_evidence`` are faked.
See docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md §4.3 (B2).
"""

import sys

import pytest

import workers.auto_qa_gate as G


def _result(returncode=0, coverage_data=None):
    return {
        "returncode": returncode,
        "stdout": "",
        "stderr": "",
        "coverage_file": None,
        "coverage_data": coverage_data if coverage_data is not None else {},
    }


def _run_gate(monkeypatch, tmp_path, result, threshold=9):
    monkeypatch.setattr(G, "run_tests", lambda test_path=None: result)
    monkeypatch.setattr(
        G, "record_evidence", lambda *a, **k: tmp_path / "evidence.json"
    )
    monkeypatch.setattr(sys, "argv", ["auto_qa_gate", f"--threshold={threshold}"])
    return G.main()


@pytest.mark.locked
def test_gate_fails_closed_when_coverage_missing(monkeypatch, tmp_path, capsys):
    rc = _run_gate(monkeypatch, tmp_path, _result(0, {}))
    out = capsys.readouterr().out

    assert rc == 1
    assert "🔴 FAIL" in out
    assert "could not extract" in out


def test_gate_fails_closed_when_coverage_unparseable(monkeypatch, tmp_path, capsys):
    rc = _run_gate(monkeypatch, tmp_path, _result(0, {"totals": "garbage"}))

    assert rc == 1
    assert "could not extract" in capsys.readouterr().out


def test_gate_passes_with_coverage_above_threshold(monkeypatch, tmp_path):
    rc = _run_gate(
        monkeypatch, tmp_path, _result(0, {"totals": {"percent_covered": 50.0}})
    )

    assert rc == 0


def test_gate_fails_with_coverage_below_threshold(monkeypatch, tmp_path):
    rc = _run_gate(
        monkeypatch, tmp_path, _result(0, {"totals": {"percent_covered": 5.0}})
    )

    assert rc == 1


def test_gate_fails_when_tests_fail_even_with_coverage(monkeypatch, tmp_path):
    rc = _run_gate(
        monkeypatch, tmp_path, _result(1, {"totals": {"percent_covered": 50.0}})
    )

    assert rc == 1


def test_extract_coverage_formats():
    # format 2/3: totals dict with percent_covered
    assert G.extract_coverage_percent({"totals": {"percent_covered": 42.5}}) == 42.5
    # format 2/3: totals dict without percent_covered -> compute from lines
    assert (
        G.extract_coverage_percent(
            {"totals": {"covered_lines": 1, "num_statements": 4}}
        )
        == 25.0
    )
    # format 1: totals list
    assert G.extract_coverage_percent({"totals": [3, 4, 75.0]}) == 75.0
    # fallback: per-file summaries
    assert (
        G.extract_coverage_percent(
            {"files": {"a.py": {"summary": {"covered_lines": 1, "num_statements": 2}}}}
        )
        == 50.0
    )
    # unreadable / empty
    assert G.extract_coverage_percent({}) is None
    assert G.extract_coverage_percent({"totals": "garbage"}) is None

def test_default_threshold_is_ci_floor_nine():
    """Default threshold must match the single 9% CI floor (ADR-029 X4)."""
    assert G.DEFAULT_THRESHOLD == 9

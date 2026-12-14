"""Tests for scripts/deploy-qa-gate.py — the /deploy QA gate wrapper.

The real gate is never executed here: ``subprocess.run`` is faked, so no
provider/network is touched. The tests prove three things:
1. the wrapper runs the exact CI invocation (9% floor, same project/test paths),
2. a failing gate returns a non-zero exit code unchanged (deploy stops),
3. skipping never happens by default and requires --skip plus --reason.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "deploy-qa-gate.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("deploy_qa_gate", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


dqg = _load_module()

CI_ARGS = [
    "--threshold=9",
    "--project-id=auto-qa-pipeline",
    "--test-path=tests central_bus/tests",
]


def _fake_run(returncode: int, calls: list[tuple[list[str], str | None]]):
    def run(cmd, cwd=None, **kwargs):
        calls.append((cmd, cwd))
        return SimpleNamespace(returncode=returncode)

    return run


class TestGateInvocation:
    @pytest.mark.locked
    def test_runs_the_exact_ci_invocation(self, monkeypatch) -> None:
        calls: list[tuple[list[str], str | None]] = []
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(0, calls))

        assert dqg.main([]) == 0

        cmd, cwd = calls[0]
        assert cmd[0] == dqg.sys.executable
        assert cmd[1].endswith("workers/auto_qa_gate.py")
        assert cmd[2:] == CI_ARGS
        assert cwd == dqg.REPO_ROOT

    def test_threshold_is_the_ci_floor_and_not_overridable(self, monkeypatch) -> None:
        calls: list[tuple[list[str], str | None]] = []
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(0, calls))
        dqg.main([])
        assert "--threshold=9" in calls[0][0]
        with pytest.raises(SystemExit):
            dqg.main(["--threshold=1"])

    def test_gate_is_not_run_twice(self, monkeypatch) -> None:
        calls: list[tuple[list[str], str | None]] = []
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(0, calls))
        dqg.main([])
        assert len(calls) == 1


class TestStopOnFailure:
    @pytest.mark.locked
    def test_failed_gate_returns_nonzero_unchanged(self, monkeypatch, capsys) -> None:
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(1, []))

        assert dqg.main([]) == 1

        err = capsys.readouterr().err
        assert "หยุด deploy" in err

    def test_exit_code_is_propagated_verbatim(self, monkeypatch) -> None:
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(3, []))
        assert dqg.main([]) == 3

    def test_passed_gate_returns_zero(self, monkeypatch, capsys) -> None:
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(0, []))

        assert dqg.main([]) == 0

        assert "ผ่าน" in capsys.readouterr().out

    def test_missing_gate_script_fails_closed(self, monkeypatch, tmp_path) -> None:
        monkeypatch.setattr(dqg, "GATE_SCRIPT", tmp_path / "missing.py")
        called: list[int] = []
        monkeypatch.setattr(dqg.subprocess, "run", lambda *a, **k: called.append(1))

        assert dqg.main([]) == 2
        assert called == []


class TestSkipIsExplicitOnly:
    def test_default_is_not_skip(self, monkeypatch) -> None:
        calls: list[tuple[list[str], str | None]] = []
        monkeypatch.setattr(dqg.subprocess, "run", _fake_run(0, calls))
        dqg.main([])
        assert len(calls) == 1  # the gate ran

    def test_skip_without_reason_is_refused_and_gate_not_run(
        self, monkeypatch, capsys
    ) -> None:
        called: list[int] = []
        monkeypatch.setattr(dqg.subprocess, "run", lambda *a, **k: called.append(1))

        assert dqg.main(["--skip"]) == 2

        assert called == []
        assert "--reason" in capsys.readouterr().err

    def test_skip_with_reason_warns_and_gate_not_run(self, monkeypatch, capsys) -> None:
        called: list[int] = []
        monkeypatch.setattr(dqg.subprocess, "run", lambda *a, **k: called.append(1))

        assert dqg.main(["--skip", "--reason", "hotfix: broken docs link"]) == 0

        assert called == []
        err = capsys.readouterr().err
        assert "⚠️" in err
        assert "hotfix: broken docs link" in err
        assert "ไม่ถือว่าผ่าน QA" in err

    def test_blank_reason_is_refused(self, monkeypatch) -> None:
        called: list[int] = []
        monkeypatch.setattr(dqg.subprocess, "run", lambda *a, **k: called.append(1))
        assert dqg.main(["--skip", "--reason", "   "]) == 2
        assert called == []

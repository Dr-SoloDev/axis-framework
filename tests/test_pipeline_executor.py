"""B1 regression tests — pipeline_executor must never report a failed run as green.

Hermetic: fake queue, fake subprocess, artifact path redirected under tmp_path
(``pipeline_executor.__file__`` is patched, so nothing is written to ``bus/``).
See docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md §4.2.
"""

from types import SimpleNamespace

import pytest

import loop_runner.loops.pipeline_executor as pe
import loop_runner.verdict_log as V


class FakeMsg:
    type = "task"
    to_dept = "engineering"
    project_id = "test-project"

    def __init__(self, desc: str = "do the thing", trace_id: str = "trace-b1"):
        self.payload = {"description": desc, "task_id": "t-1"}
        self.trace_id = trace_id


class FakeQueue:
    def __init__(self, msgs):
        self._msgs = list(msgs)

    def dequeue(self, priority):
        return self._msgs.pop(0) if self._msgs else None


def _completed(rc, stdout="", stderr=""):
    return SimpleNamespace(returncode=rc, stdout=stdout, stderr=stderr)


def _setup(monkeypatch, tmp_path, msgs, which, run):
    monkeypatch.setattr(pe, "queue", FakeQueue(msgs))
    monkeypatch.setattr(
        pe, "__file__", str(tmp_path / "loop_runner" / "loops" / "pipeline_executor.py")
    )
    monkeypatch.setattr(pe.shutil, "which", which)
    monkeypatch.setattr(pe.subprocess, "run", run)


def test_no_cli_runner_is_fail_not_green(monkeypatch, tmp_path):
    def which(name):
        return "/nonexistent/claude" if name == "claude" else None

    def run(*a, **k):
        pytest.fail("subprocess must not run when no CLI exists")

    _setup(monkeypatch, tmp_path, [FakeMsg()], which, run)
    result = pe.PipelineExecutorLoop().run()

    assert not result.startswith("✅")
    assert V.infer_verdict(result) == "FAIL"


def test_hermes_failure_is_fail_not_green(monkeypatch, tmp_path):
    def which(name):
        return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(1, "", "Error: boom"),
    )
    result = pe.PipelineExecutorLoop().run()

    assert not result.startswith("✅")
    assert V.infer_verdict(result) == "FAIL"


def test_hermes_empty_output_is_not_success(monkeypatch, tmp_path):
    """hermes rc=0 with empty output must not count as a successful run."""

    def which(name):
        return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(0, "", ""),
    )
    result = pe.PipelineExecutorLoop().run()

    assert not result.startswith("✅")
    assert V.infer_verdict(result) == "FAIL"


def test_claude_nonzero_exit_is_fail_not_green(monkeypatch, tmp_path):
    import sys

    def which(name):
        return sys.executable if name == "claude" else None

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(1, "", "claude exploded"),
    )
    result = pe.PipelineExecutorLoop().run()

    assert not result.startswith("✅")
    assert V.infer_verdict(result) == "FAIL"


def test_successful_run_stays_green(monkeypatch, tmp_path):
    def which(name):
        return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(0, "task completed", ""),
    )
    result = pe.PipelineExecutorLoop().run()

    assert result.startswith("✅")
    assert V.infer_verdict(result) == "PASS"


def test_queue_empty_stays_skip(monkeypatch, tmp_path):
    def run(*a, **k):
        pytest.fail("subprocess must not run when the queue is empty")

    _setup(monkeypatch, tmp_path, [], lambda name: None, run)
    result = pe.PipelineExecutorLoop().run()

    assert result.startswith("⏭")
    assert V.infer_verdict(result) == "SKIP"

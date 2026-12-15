"""B1 regression tests — pipeline_executor must never report a failed run as green.

SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1 §4.2: assert invariants only (OQ2 open —
a fail-closed fix may either return a non-success marker or raise for the runner):

- failed / missing CLI => result is not success-wrapped and infer_verdict != PASS
- "queue empty" keeps returning SKIP (⏭)

Hermetic: fake queue, fake subprocess, artifact path redirected under tmp_path
(``pipeline_executor.__file__`` is patched, so nothing is written to ``bus/``).
"""

import sys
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
    """Implements peek_all+dequeue (current) and dequeue-only (pre-fix) shapes."""

    def __init__(self, msgs):
        self._msgs = list(msgs)
        self.parked = []
        self.failed = []

    def peek_all(self, priority):
        return list(self._msgs)

    def dequeue(self, priority):
        return self._msgs.pop(0) if self._msgs else None

    def park(self, msg, reason, **_):
        self.parked.append((msg, reason))
        return None

    def record_failure(self, msg, reason, *, max_attempts=1):
        self.failed.append((msg, reason))
        return False


def _completed(rc, stdout="", stderr=""):
    return SimpleNamespace(returncode=rc, stdout=stdout, stderr=stderr)


def _setup(monkeypatch, tmp_path, msgs, which, run):
    monkeypatch.setattr(pe, "queue", FakeQueue(msgs))
    monkeypatch.setattr(
        pe, "__file__", str(tmp_path / "loop_runner" / "loops" / "pipeline_executor.py")
    )
    monkeypatch.setattr(pe.shutil, "which", which)
    monkeypatch.setattr(pe.subprocess, "run", run)


def _assert_not_green(result):
    assert not result.lstrip().startswith("✅")
    assert V.infer_verdict(result) != "PASS"


def _run_loop():
    """Return run() result; raising is acceptable fail-closed (OQ2 open)."""
    try:
        return pe.PipelineExecutorLoop().run()
    except Exception:
        return None


@pytest.mark.parametrize(
    "case",
    ["no-cli", "hermes-failure", "claude-nonzero"],
)
def test_pipeline_executor_error_not_wrapped_green(monkeypatch, tmp_path, case):
    """B1: CLI failure must not be wrapped as a successful run."""
    if case == "no-cli":

        def which(name):
            return "/nonexistent/claude" if name == "claude" else None

        def run(*a, **k):
            pytest.fail("subprocess must not run when no CLI exists")

    elif case == "hermes-failure":

        def which(name):
            return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

        def run(*a, **k):
            return _completed(1, "", "Error: boom")

    else:  # claude-nonzero

        def which(name):
            return sys.executable if name == "claude" else None

        def run(*a, **k):
            return _completed(1, "", "claude exploded")

    _setup(monkeypatch, tmp_path, [FakeMsg()], which, run)
    result = _run_loop()
    if result is None:
        return
    _assert_not_green(result)


def test_hermes_empty_output_is_not_green(monkeypatch, tmp_path):
    """B1 variant: hermes rc=0 with empty output must not count as success."""

    def which(name):
        return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(0, "", ""),
    )
    result = _run_loop()
    if result is None:
        return
    _assert_not_green(result)


@pytest.mark.parametrize("prefix", ["Error:", "ERROR:", "error:"])
def test_hermes_error_prefix_variants_not_green(monkeypatch, tmp_path, prefix):
    """B1 variant: 'Error:' (hermes check) and 'ERROR:' (fallback marker) are
    different tokens; both (any case) must be treated as failure, not PASS."""
    msg = f"{prefix} something broke"

    def which(name):
        return "/fake/hermes" if name == "hermes" else "/nonexistent/claude"

    _setup(
        monkeypatch,
        tmp_path,
        [FakeMsg()],
        which,
        lambda *a, **k: _completed(0, msg, ""),
    )
    result = _run_loop()
    if result is not None:
        _assert_not_green(result)
    assert V.infer_verdict(msg) != "PASS"


def test_queue_empty_stays_skip(monkeypatch, tmp_path):
    """Unchanged behaviour: an empty queue is SKIP (⏭), never FAIL."""

    def run(*a, **k):
        pytest.fail("subprocess must not run when the queue is empty")

    _setup(monkeypatch, tmp_path, [], lambda name: None, run)
    result = pe.PipelineExecutorLoop().run()

    assert result.lstrip().startswith("⏭")
    assert V.infer_verdict(result) == "SKIP"

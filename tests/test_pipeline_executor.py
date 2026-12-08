"""B1 regression tests — pipeline_executor must never report a failed run as green.

Hermetic: fake queue, fake subprocess, artifact path redirected under tmp_path
(``pipeline_executor.__file__`` is patched, so nothing is written to ``bus/``).
See docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md §4.2.
"""

import json
import subprocess
from types import SimpleNamespace

import pytest

import central_bus.queue as bus_queue
from central_bus.models import BusMessage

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
        self.parked = []
        self.failed = []

    def dequeue(self, priority):
        return self._msgs.pop(0) if self._msgs else None

    def peek_all(self, priority):
        return list(self._msgs)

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


# ── B3 / B4 regression tests (real JSONL queue, redirected under tmp_path) ──


def _msg(
    *,
    type_="task",
    desc="do the thing",
    trace="trace-x",
    priority="normal",
    task_id="t-1",
):
    payload = {"task_id": task_id}
    if desc is not None:
        payload["description"] = desc
    return BusMessage(
        from_dept="ceo",
        to_dept="engineering",
        type=type_,
        project_id="test-project",
        phase="dev",
        payload=payload,
        trace_id=trace,
        priority=priority,
    )


@pytest.fixture
def jsonl_queue(monkeypatch, tmp_path):
    """Point the real JSONL queue at tmp_path so tests never touch bus/queue."""
    qdir = tmp_path / "queue"
    monkeypatch.setattr(bus_queue, "QUEUE_DIR", qdir)
    monkeypatch.setattr(bus_queue, "DEAD_LETTER_DIR", qdir / "dead_letter")
    return qdir


def _parked(qdir):
    path = qdir / "parked.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _dead_letters(qdir):
    out = []
    dead_dir = qdir / "dead_letter"
    if not dead_dir.exists():
        return out
    for path in sorted(dead_dir.glob("*.jsonl")):
        out += [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    return out


def _hermes_ok(monkeypatch, tmp_path):
    monkeypatch.setattr(
        pe, "__file__", str(tmp_path / "loop_runner" / "loops" / "pipeline_executor.py")
    )
    monkeypatch.setattr(
        pe.shutil, "which", lambda name: "/fake/hermes" if name == "hermes" else None
    )
    monkeypatch.setattr(
        pe.subprocess, "run", lambda *a, **k: _completed(0, "task completed", "")
    )


def test_non_task_message_is_left_in_queue_not_dropped(monkeypatch, jsonl_queue):
    """B3: a non-task message at the head must not be dequeued and silently dropped."""
    monkeypatch.setattr(pe.shutil, "which", lambda name: None)
    monkeypatch.setattr(
        pe.subprocess, "run", lambda *a, **k: pytest.fail("must not dispatch non-task")
    )
    bus_queue.enqueue(_msg(type_="HANDOFF", desc=None, trace="trace-handoff"))

    result = pe.PipelineExecutorLoop().run()

    assert result.startswith("⏭")
    left = bus_queue.dequeue("normal")
    assert left is not None, "non-task message was silently dropped"
    assert left.trace_id == "trace-handoff"


@pytest.mark.parametrize(
    "blocker",
    [
        _msg(type_="HANDOFF", desc=None, trace="trace-blocker"),
        _msg(type_="task", desc="   ", trace="trace-empty-desc"),
    ],
    ids=["non-task-type", "empty-description"],
)
def test_non_task_blocking_a_task_is_parked_not_dropped(
    monkeypatch, tmp_path, jsonl_queue, blocker
):
    """B3: a blocker at the head is parked (inspectable), never discarded."""
    _hermes_ok(monkeypatch, tmp_path)
    bus_queue.enqueue(blocker)
    bus_queue.enqueue(_msg(type_="task", desc="real work", trace="trace-task"))

    result = pe.PipelineExecutorLoop().run()

    assert "✅" in result
    parked = _parked(jsonl_queue)
    assert len(parked) == 1
    assert parked[0]["message"]["trace_id"] == blocker.trace_id
    assert parked[0]["reason"]


def test_dispatch_raise_does_not_lose_task(monkeypatch, tmp_path, jsonl_queue):
    """B4: when _dispatch raises, the task must remain inspectable (retry or dead letter)."""

    def boom(*a, **k):
        raise subprocess.TimeoutExpired(cmd="hermes", timeout=300)

    monkeypatch.setattr(
        pe, "__file__", str(tmp_path / "loop_runner" / "loops" / "pipeline_executor.py")
    )
    monkeypatch.setattr(
        pe.shutil, "which", lambda name: "/fake/hermes" if name == "hermes" else None
    )
    monkeypatch.setattr(pe.subprocess, "run", boom)
    bus_queue.enqueue(_msg(trace="trace-b4"))

    result = pe.PipelineExecutorLoop().run()

    assert V.infer_verdict(result) == "FAIL"
    remaining = bus_queue.peek_all("normal")
    dead = _dead_letters(jsonl_queue)
    traces = [m.trace_id for m in remaining] + [d["message"]["trace_id"] for d in dead]
    assert "trace-b4" in traces, "task vanished after _dispatch raised"
    assert dead and "TimeoutExpired" in dead[0]["reason"]


def test_dispatch_raise_retries_at_most_once(monkeypatch, tmp_path, jsonl_queue):
    """B4: at most one retry, then the message is dead-lettered (not lost)."""
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise subprocess.TimeoutExpired(cmd="hermes", timeout=300)
        return _completed(0, "task completed", "")

    monkeypatch.setattr(
        pe, "__file__", str(tmp_path / "loop_runner" / "loops" / "pipeline_executor.py")
    )
    monkeypatch.setattr(
        pe.shutil, "which", lambda name: "/fake/hermes" if name == "hermes" else None
    )
    monkeypatch.setattr(pe.subprocess, "run", flaky)
    bus_queue.enqueue(_msg(trace="trace-retry"))

    result = pe.PipelineExecutorLoop().run()

    assert calls["n"] == 2, "exactly one retry is allowed"
    assert V.infer_verdict(result) == "FAIL"  # fail-closed: an attempt failed
    assert bus_queue.peek_all("normal") == []
    assert _dead_letters(jsonl_queue) == []

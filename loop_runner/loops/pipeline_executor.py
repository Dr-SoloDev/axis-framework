import logging
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

from ..runner import Loop

import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from central_bus import queue, state

import os

log = logging.getLogger(__name__)

PROJECT_PATHS = {
    "bangkok-pos": os.environ.get("BKK_POS_PATH", "/tmp/bangkok-pos"),
}

AGENT_PERSONA = {
    "engineering": "คุณคือ ช่างฟูล (Head of Engineering) ของ SoloCorp — full-stack developer",
    "ui_designer": "คุณคือ UI Designer ของ SoloCorp — สร้าง component และ wireframe",
    "qa": "คุณคือ QA ทีม ของ SoloCorp — ทดสอบและรายงาน bug",
    "design": "คุณคือ ครีเอท (Creative Director) ของ SoloCorp — ออกแบบ UI/UX",
    "product": "คุณคือ โปรดัค (Product Manager) ของ SoloCorp — เขียน PRD และ spec",
}

# Map department → Hermes model_alias (from config.yaml)
# Used when routing via Hermes; falls back to Claude CLI if hermes unavailable
AGENT_MODEL = {
    "engineering": "deepseek-v4-pro",
    "ui_designer": "deepseek-v4-flash",
    "qa": "deepseek-v4-flash",
    "design": "deepseek-v4-flash",
    "product": "deepseek-v4-flash",
}

MAX_TASKS_PER_RUN = 2  # conservative — each task may take minutes


class PipelineExecutorLoop(Loop):
    loop_id = "pipeline_executor"
    interval = timedelta(minutes=30)
    trust_level = 4  # L4 — auto-execute without approval
    model_hint = (
        "glm-5.2"  # cron scheduler sub-agent; individual tasks use AGENT_MODEL per dept
    )

    def run(self) -> str:
        executed: list[str] = []
        notes: list[str] = []
        failed = 0
        for priority in ("high", "normal"):
            while len(executed) < MAX_TASKS_PER_RUN:
                pending = queue.peek_all(priority)
                if not pending:
                    break
                head = pending[0]
                # B3: non-task / empty-description messages are never consumed
                # and silently dropped. Peek first; leave them in the queue for
                # other consumers unless they block a runnable task.
                if not self._is_runnable_task(head):
                    log.warning(
                        "pipeline_executor: non-task message at head of %s queue "
                        "(type=%s trace_id=%s) — not consumed",
                        priority,
                        getattr(head, "type", "?"),
                        getattr(head, "trace_id", "?"),
                    )
                    if not any(self._is_runnable_task(m) for m in pending[1:]):
                        notes.append(
                            f"⏸ non-task message left in {priority} queue "
                            f"(type={getattr(head, 'type', '?')}, "
                            f"trace={getattr(head, 'trace_id', '?')})"
                        )
                        break
                    blocker = queue.dequeue(priority)
                    if blocker is None:
                        break
                    queue.park(
                        blocker,
                        reason="non-task message blocking pipeline_executor queue head",
                        parked_by="pipeline_executor",
                    )
                    notes.append(
                        f"📦 parked non-task {getattr(blocker, 'type', '?')} "
                        f"trace={getattr(blocker, 'trace_id', '?')} "
                        f"(kept in bus/queue/parked.jsonl)"
                    )
                    continue

                msg = queue.dequeue(priority)
                if msg is None:
                    break
                if not self._is_runnable_task(msg):
                    # race: the head changed between peek and dequeue
                    queue.park(
                        msg,
                        reason="non-task message dequeued by pipeline_executor",
                        parked_by="pipeline_executor",
                    )
                    notes.append(
                        f"📦 parked non-task {getattr(msg, 'type', '?')} "
                        f"trace={getattr(msg, 'trace_id', '?')} (race at dequeue)"
                    )
                    continue

                # B4: a raised dispatch (e.g. TimeoutExpired) must not make the
                # task vanish. Record the failure in the queue: one retry at
                # most, then dead-letter with the reason.
                try:
                    ok, result = self._dispatch(msg)
                except Exception as e:
                    reason = f"{type(e).__name__}: {e}"
                    requeued = queue.record_failure(msg, reason, max_attempts=1)
                    failed += 1
                    executed.append(
                        f"❌ [{msg.to_dept}] {msg.payload.get('task_id', '?')}: "
                        f"dispatch raised {reason} → "
                        f"{'requeued for 1 retry' if requeued else 'dead-lettered'}"
                    )
                    continue

                if not ok:
                    failed += 1
                executed.append(
                    f"{'✅' if ok else '❌'} [{msg.to_dept}] "
                    f"{msg.payload.get('task_id', '?')}: {result[:120]}"
                )

        tail = ("\n" + "\n".join(notes)) if notes else ""
        if not executed:
            if notes:
                return "⏭ pipeline_executor: nothing runnable" + tail
            return "⏭ pipeline_executor: queue empty — nothing to run"
        if failed:
            # fail-closed: never wrap a failed task in the green marker
            return (
                f"⚠️ pipeline_executor ran {len(executed)} tasks, {failed} failed:\n"
                + "\n".join(executed)
                + tail
            )
        return (
            "✅ pipeline_executor ran "
            + str(len(executed))
            + " tasks:\n"
            + "\n".join(executed)
            + tail
        )

    @staticmethod
    def _is_runnable_task(msg) -> bool:
        """A message the executor may act on: type 'task' with a description."""
        if getattr(msg, "type", "") != "task":
            return False
        desc = (msg.payload or {}).get("description", "")
        return bool(str(desc).strip())

    def _dispatch(self, msg) -> tuple[bool, str]:
        persona = AGENT_PERSONA.get(
            msg.to_dept, f"คุณคือ {msg.to_dept} agent ของ SoloCorp"
        )
        model_alias = AGENT_MODEL.get(msg.to_dept, "deepseek-v4-flash")
        proj_path = PROJECT_PATHS.get(msg.project_id)
        task_id = msg.payload.get("task_id", "")
        desc = msg.payload.get("description", "")

        prompt = (
            f"{persona}\n\n"
            f"Project: {msg.project_id}\n"
            f"Task {task_id}: {desc}\n\n"
            f"ทำ task นี้ให้เสร็จสมบูรณ์ รายงานผลเมื่อเสร็จ"
        )

        # Try Hermes first (routes through department's assigned model),
        # fallback to Claude CLI
        # Resolve CLI paths — nvm/pyenv may not be in subprocess PATH
        hermes = shutil.which("hermes")
        claude = (
            shutil.which("claude")
            or "/home/drsolodev/.nvm/versions/node/v24.14.1/bin/claude"
        )

        output = None
        if hermes:
            r = subprocess.run(
                [hermes, "chat", "-q", prompt, "-Q", "--yolo", "-m", model_alias],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=proj_path,
            )
            raw = (r.stdout or r.stderr or "").strip()
            # rc=0 alone is not success: empty output or an error report is a failure
            if r.returncode == 0 and raw and not raw.upper().startswith("ERROR"):
                output = raw

        if output is None and Path(claude).exists():
            r = subprocess.run(
                [claude, "--dangerously-skip-permissions", "-p", prompt],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=proj_path,
            )
            raw = (r.stdout or r.stderr or "").strip()
            if r.returncode == 0 and raw:
                output = raw
            else:
                output = (
                    f"ERROR: claude CLI failed (rc={r.returncode}): "
                    f"{raw[:300] or 'no output'}"
                )

        if output is None:
            output = (
                f"ERROR: no CLI runner available (hermes={hermes}, claude={claude})"
            )

        # Persist artifact
        artifact_dir = (
            Path(__file__).parent.parent.parent
            / "bus"
            / "projects"
            / msg.project_id
            / "artifacts"
        )
        artifact_dir.mkdir(parents=True, exist_ok=True)
        (artifact_dir / f"{msg.trace_id}.txt").write_text(output)

        ok = not output.upper().startswith("ERROR")
        return ok, output

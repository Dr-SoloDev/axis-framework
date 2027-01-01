"""App runtime: one object that owns the registry, the module host and polling.

The runtime is the only place the app talks to modules. It never imports a
department's code and it never invents status words: configured intent comes
from ``ModuleRegistry.module_config()`` (``enabled``/``disabled``) and the live
observation comes from the registry's state file (``connecting`` /
``connected`` / ``error``), exactly as the design note §5.3 requires.

Phase 1 deliberately does **not** auto-connect every enabled module at startup:
starting five stdio processes on boot would make the shell slow and noisy, and
the gate only needs a working toggle. A module connects when the user enables
it and is probed while a connection exists.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from axis_mcp import paths
from axis_mcp.module_host import ModuleHost, ModuleHostError
from axis_mcp.module_registry import CORE_MODULE_IDS, ModuleRegistry, is_core_module
from axis_mcp.module_registry_schema import RUNTIME_STATUSES
from axis_mcp.task_tracking import TaskTracker

from . import APP_VERSION
from .ceo_loop import (
    CEO_TURN_BUDGET_S,
    artifact_candidates,
    is_content_request,
    map_error,
    no_artifact_error,
    no_route_reply,
    payload_error,
    redact_brief_for_api,
    route_brief,
    SMALL_TALK_REPLY,
    ceo_quick_intent,
    ceo_quick_reply,
    timeout_for_tool,
    is_small_talk,
    validate_brief,
)

from .dept_router import (
    DepartmentDecision,
    available_route_summary,
    department_tool_timeout,
    route_department,
    tool_output_text,
    write_department_artifact,
)
from .llm import build_system_prompt
from .provider import ProviderStore

DEFAULT_HEALTH_INTERVAL = 5.0


class UnknownModuleError(LookupError):
    """The requested module id is not declared in the registry config."""


class AppRuntime:
    """Registry + module host + health polling behind one small interface."""

    def __init__(
        self,
        *,
        registry: ModuleRegistry | None = None,
        host: ModuleHost | None = None,
        provider: ProviderStore | None = None,
        tracker: TaskTracker | None = None,
        health_interval: float = DEFAULT_HEALTH_INTERVAL,
    ) -> None:
        self.registry = registry or ModuleRegistry()
        self.host = host or ModuleHost(self.registry)
        self.provider = provider or ProviderStore()
        self.tracker = tracker
        self.health_interval = health_interval
        self._stop_event = threading.Event()
        self._poll_thread: threading.Thread | None = None
        self._connect_pool = ThreadPoolExecutor(
            max_workers=2, thread_name_prefix="solocorp-connect"
        )
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- module

    def modules(self) -> list[dict[str, Any]]:
        """Merged per-module view for the Modules page and ``/api/modules``."""

        status = self.registry.status()
        merged = status.get("modules", {})
        view: list[dict[str, Any]] = []
        for module_id in sorted(merged):
            config = self.registry.module_config(module_id) or {}
            live = merged[module_id]
            observation = (
                live.get("status") if live.get("status") in RUNTIME_STATUSES else None
            )
            enabled = config.get("status") == "enabled"
            view.append(
                {
                    "id": module_id,
                    "name": config.get("name") or module_id,
                    "description": config.get("description") or "",
                    "version": config.get("version"),
                    "transport": config.get("transport"),
                    "capabilities": config.get("capabilities") or [],
                    "dependencies": config.get("dependencies") or [],
                    "permissions": config.get("permissions") or [],
                    "entry_repo": config.get("entry_repo"),
                    "enabled": enabled,
                    "core": is_core_module(module_id),
                    "intent": config.get("status") or "unknown",
                    "observation": observation,
                    "status_text": _status_text(enabled, observation),
                    "last_checked": live.get("last_checked") if observation else None,
                    "response_time_ms": (
                        live.get("response_time_ms") if observation else None
                    ),
                    "last_error": live.get("last_error") if observation else None,
                }
            )
        return view

    def counts(self) -> dict[str, int]:
        modules = self.modules()
        return {
            "total": len(modules),
            "enabled": sum(1 for module in modules if module["enabled"]),
            "disabled": sum(1 for module in modules if not module["enabled"]),
            "connected": sum(
                1 for module in modules if module["observation"] == "connected"
            ),
            "error": sum(1 for module in modules if module["observation"] == "error"),
        }

    def tools_catalog(self) -> list[dict[str, Any]]:
        """List ``tools/list`` per connected MCP — fail-open per module.

        Read-only: only modules the registry already reports as ``connected``
        are asked, on their existing host connection (never a new process).
        One failing MCP never hides the others; the response carries only
        ``id, name, status_text, tools[{name, description}], error`` so no
        command, key or brief can leak.
        """

        out: list[dict[str, Any]] = []
        for module in self.modules():
            if module.get("observation") != "connected":
                continue
            module_id = str(module.get("id") or "")
            name = str(module.get("name") or module_id)
            status_text = str(module.get("status_text") or "connected")
            try:
                client = self.host.get_client(module_id)
                if client is None:
                    raise RuntimeError("module not connected")
                response = client.request("tools/list", {}, timeout=5.0)
                tools = response.get("tools") if isinstance(response, dict) else None
                if not isinstance(tools, list):
                    raise ValueError(
                        "MCP server returned an invalid tools/list response"
                    )
                normalized: list[dict[str, str]] = []
                for entry in tools:
                    if not isinstance(entry, dict):
                        continue
                    tool_name = entry.get("name")
                    if not isinstance(tool_name, str) or not tool_name.strip():
                        continue
                    description = entry.get("description")
                    normalized.append(
                        {
                            "name": tool_name,
                            "description": description
                            if isinstance(description, str)
                            else "",
                        }
                    )
                out.append(
                    {
                        "id": module_id,
                        "name": name,
                        "status_text": status_text,
                        "tools": normalized,
                        "error": None,
                    }
                )
            except Exception as exc:  # noqa: BLE001 - per-module fail-open
                out.append(
                    {
                        "id": module_id,
                        "name": name,
                        "status_text": status_text,
                        "tools": [],
                        "error": f"{type(exc).__name__}: {exc}"[:200],
                    }
                )
        return out

    def registry_health(self) -> dict[str, Any]:
        """Registry validity + derived-state warnings, without touching modules."""

        status = self.registry.status()
        return {
            "valid": status.get("valid", False),
            "errors": status.get("errors", []),
            "warnings": status.get("warnings", []),
            "registry_path": status.get("registry_path"),
            "state_path": status.get("state_path"),
            "last_updated": status.get("last_updated"),
        }

    def set_enabled(self, module_id: str, enabled: bool) -> dict[str, Any]:
        """Persist the operator's intent, then reconcile the live connection.

        ``enabled``/``disabled`` is written by ``ModuleRegistry.update`` to the
        tracked config only. Disabling disconnects and clears the observation;
        enabling schedules a connect on a worker thread so the request returns
        immediately while the state file moves ``connecting`` → ``connected``
        (or ``error``).
        """

        config = self.registry.module_config(module_id)
        if config is None:
            raise UnknownModuleError(module_id)
        if not enabled and is_core_module(module_id):
            # Defence in depth: the HTTP route refuses first with a "locked"
            # notice; this guard keeps any other caller from turning a locked
            # default off as well.
            raise ValueError(f"module {module_id} is locked and always enabled")

        target_status = "enabled" if enabled else "disabled"
        self.registry.update(module_id, target_status)

        if not enabled:
            self.host.disconnect(module_id)
            return {
                "module_id": module_id,
                "intent": target_status,
                "observation": None,
                "status_text": "disabled",
            }

        with self._lock:
            self._connect_pool.submit(self._connect_safely, module_id)
        return {
            "module_id": module_id,
            "intent": target_status,
            "observation": "connecting",
            "status_text": "connecting",
        }

    def check_health(self, module_id: str) -> dict[str, Any]:
        """Probe one module: no-op when disabled, connect when enabled and idle."""

        config = self.registry.module_config(module_id)
        if config is None:
            raise UnknownModuleError(module_id)
        if config.get("status") != "enabled":
            self.host.disconnect(module_id)
            return {"module_id": module_id, "status": "disabled", "connected": False}

        observation = self._observation(module_id)
        if observation == "connected":
            return self.host.health(module_id)

        with self._lock:
            self._connect_pool.submit(self._connect_safely, module_id)
        return {
            "module_id": module_id,
            "status": "connecting",
            "connected": False,
            "note": "starting module process",
        }

    def check_all(self) -> list[dict[str, Any]]:
        """Probe every live connection; report what was probed."""

        try:
            return self.host.health_all()
        except Exception as exc:  # noqa: BLE001 - report, never crash the page
            return [{"status": "error", "error": f"{type(exc).__name__}: {exc}"}]

    def call_tool(
        self,
        module_id: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout: float = 60.0,
    ) -> Any:
        """Pass-through used by the Phase 2 CEO loop; kept on the same interface."""

        return self.host.call_tool(module_id, tool_name, arguments, timeout=timeout)

    def run_ceo_turn(
        self,
        brief: str,
        *,
        draft_args: dict[str, Any] | None = None,
        submitted_args: dict[str, Any] | None = None,
        submitted_tool: str | None = None,
    ) -> dict[str, Any]:
        """One synchronous CEO turn: brief → route → tool → artifact → provider.

        D7 sync only: no worker, no queue, no retry.

        Fail-closed (Rung 1 F1): a task becomes ``completed`` only when the tool
        returned a path that resolves to a real file under the data root. The
        file's sha256 and size are recorded with the task, so the UI and any
        checker can re-verify the result. A successful tool call with no file is
        a ``failed`` task with ``NO_ARTIFACT`` — never a placeholder ref.

        ``draft_args`` lets the CLI pass explicit title/topic/audience instead
        of the values derived from the brief text.
        """

        trimmed = validate_brief(brief)
        # CEO quick intents first: the home shortcuts are AXIS Core level
        # commands answered from local app state only. This check must run
        # before small_talk ("ดูงานค้าง" is short) and before any department
        # routing/tool/provider call, and it never creates a task.
        quick_intent = ceo_quick_intent(trimmed)
        if quick_intent is not None:
            return {
                "task": None,
                "route_reason": f"ceo_quick_status:{quick_intent}",
                "result": None,
                "error": None,
                "artifacts": [],
                "provider": {
                    "state": "ceo_quick",
                    "provider": None,
                    "model": None,
                    "text": ceo_quick_reply(quick_intent, self._ceo_quick_stats()),
                    "error": None,
                    "usage": None,
                    "estimate": None,
                    "duration_ms": 0.0,
                },
            }
        if is_small_talk(trimmed):
            return {
                "task": None,
                "route_reason": "small_talk",
                "result": None,
                "error": None,
                "artifacts": [],
                "provider": {
                    "state": "small_talk",
                    "provider": None,
                    "model": None,
                    "text": SMALL_TALK_REPLY,
                    "error": None,
                    "usage": None,
                    "estimate": None,
                    "duration_ms": 0.0,
                },
            }
        modules_view = self.modules()
        classifier, extractor = self._intent_helpers()
        dept = route_department(
            trimmed,
            modules_view,
            self.host,
            classifier=classifier,
            extractor=extractor,
            submitted_args=submitted_args,
            requested_tool=submitted_tool,
        )
        tracker = self.tracker or TaskTracker()

        auto_enabled: list[str] = []
        if (
            dept is not None
            and dept.error is not None
            and dept.error.get("code") == "DEPARTMENT_DISABLED"
        ):
            # Owner intent (2026-12-08): a brief that names a real but
            # disabled department enables exactly that department once, then
            # routes normally. Only the matched module is touched.
            outcome = self._enable_matched_department(dept.module_id)
            if outcome.get("enabled"):
                auto_enabled.append(dept.module_id)
                modules_view = self.modules()
                dept = route_department(
                    trimmed,
                    modules_view,
                    self.host,
                    classifier=classifier,
                    extractor=extractor,
                    submitted_args=submitted_args,
                    requested_tool=submitted_tool,
                    module_id=dept.module_id,
                )
            else:
                detail = str(outcome.get("error") or "unknown error")[:200]
                error = {
                    "code": "DEPARTMENT_UNAVAILABLE",
                    "message": (f"เปิดแผนก {dept.module_id} ไม่สำเร็จ: {detail}")[:300],
                    "hint": (
                        f"เปิดเองได้ที่หน้า MCP (/modules) ที่ {dept.module_id} แล้วลองใหม่"
                    )[:300],
                }
                turn = self._failed_department_turn(tracker, dept, trimmed, error)
                turn["notice"] = f"ลองเปิดแผนก {dept.module_id} ให้แล้วแต่ไม่สำเร็จ"
                return turn

        extra: dict[str, Any] = {}
        if auto_enabled:
            extra["auto_enabled"] = list(auto_enabled)
            extra["notice"] = f"เปิดแผนก {', '.join(auto_enabled)} ให้แล้ว"

        if dept is not None and dept.error is not None:
            return {
                **self._failed_department_turn(tracker, dept, trimmed, dept.error),
                **extra,
            }

        if dept is not None and dept.args_request is not None:
            # B4: never call a tool with guessed values. The UI renders a form
            # from args_request.fields; the next submit carries the values.
            return {
                "task": None,
                "route_reason": "args_required",
                "result": None,
                "error": None,
                "artifacts": [],
                "provider": None,
                "module": dept.module_id,
                "tool": dept.tool_name,
                "args_request": dept.args_request,
                **extra,
            }

        if dept is not None and dept.tool_name:
            module_id = dept.module_id
            tool_name = dept.tool_name
            args: dict[str, Any] = dict(dept.args)
            route_reason = _with_auto_enabled(dept.reason, auto_enabled)
            task_type = "department"
            dept_name = module_id
        elif dept is not None:
            # The department exists but has no usable tool right now. Report
            # it as a failed department task; never hop to Content.
            error = {
                "code": "DEPARTMENT_UNAVAILABLE",
                "message": f"{dept.module_id} ยังรันงานนี้ไม่ได้: {dept.reason}"[:300],
                "hint": (f"ตรวจ MCP ที่หน้า MCP (/modules) ที่ {dept.module_id} แล้วลองใหม่")[
                    :300
                ],
            }
            return {
                **self._failed_department_turn(tracker, dept, trimmed, error),
                **extra,
            }
        elif draft_args is not None or is_content_request(trimmed):
            module_id, tool_name, args, route_reason = route_brief(
                trimmed, modules_view
            )
            if draft_args:
                args = {
                    **args,
                    **{k: v for k, v in draft_args.items() if v is not None},
                }
            task_type = "content"
            dept_name = "content"
        else:
            # Nothing matched and this is not an explicit Content request:
            # the CEO answers from app state instead of creating a task.
            # With a configured provider the CEO answers as a real
            # conversation first; the canned reply stays as the fallback.
            conversation = self._conversation_turn(trimmed)
            if conversation is not None:
                return conversation
            return self._no_route_turn(modules_view)

        observation: str | None = None
        for module in modules_view:
            if isinstance(module, dict) and module.get("id") == module_id:
                observation = module.get("observation")
                break

        record = tracker.create(
            dept=dept_name,
            module=module_id,
            brief=trimmed,
            task_type=task_type,
            route_reason=route_reason,
            app_version=APP_VERSION,
        )
        task_id = record["task_id"]
        tracker.update_status(task_id, "running")

        deadline = time.monotonic() + CEO_TURN_BUDGET_S

        # The provider is called only after the module produced a verified
        # artifact: a failed or empty turn must not spend the operator's money.
        provider_turn: dict[str, Any] | None = None

        remaining = max(1.0, deadline - time.monotonic())
        if task_type == "department":
            timeout = department_tool_timeout(tool_name, remaining)
        else:
            timeout = timeout_for_tool(tool_name, remaining)

        def dept_unavailable(detail: str) -> dict[str, str]:
            return {
                "code": "DEPARTMENT_UNAVAILABLE",
                "message": detail[:300],
                "hint": (
                    f"เชื่อมต่อ/เรียก {module_id} ไม่ได้ — ตรวจ MCP ที่หน้า MCP "
                    f"(/modules) ที่ {module_id} แล้วลองใหม่"
                )[:300],
            }

        def failed(error: dict[str, Any]) -> dict[str, Any]:
            final = tracker.update_status(task_id, "failed", error=error)
            return {
                "task": _redacted_task_for_api(final),
                "route_reason": route_reason,
                "result": None,
                "error": error,
                "artifacts": [],
                "provider": provider_turn,
                "module": module_id,
                "tool": tool_name,
                **extra,
            }

        try:
            result = self.host.call_tool(module_id, tool_name, args, timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - every failure is a failed task
            low = str(exc).lower()
            if (
                "timed out" in low
                or "timeout" in low
                or "exited" in low
                or "malformed" in low
            ):
                try:
                    self.host.disconnect(module_id)
                except Exception:  # noqa: BLE001 - disconnect is best-effort
                    pass
            if task_type == "department":
                return failed(dept_unavailable(f"{type(exc).__name__}: {exc}"))
            return failed(map_error(exc, module_id, observation))

        if isinstance(result, dict) and result.get("isError"):
            detail = str(result.get("message", "tool failed"))[:200]
            if task_type == "department":
                return failed(dept_unavailable(detail))
            return failed(map_error(ModuleHostError(detail), module_id, observation))

        reported = payload_error(result)
        if reported is not None:
            if task_type == "department":
                return failed(dept_unavailable(reported))
            return failed(map_error(ModuleHostError(reported), module_id, observation))

        if task_type == "department":
            output = tool_output_text(result)
            if not output:
                return failed(
                    {
                        "code": "NO_TOOL_OUTPUT",
                        "message": f"{module_id} tool {tool_name} returned no output",
                        "hint": (
                            f"ตรวจ MCP ที่หน้า MCP (/modules) ที่ {module_id} แล้วลองใหม่"
                        )[:300],
                    }
                )
            artifact = write_department_artifact(
                trimmed,
                module_id,
                tool_name,
                output,
                task_id=task_id,
            )
            artifacts = self._resolve_artifacts(
                {"result": json.dumps({"path": artifact["path"]})}
            )
        else:
            artifacts = self._resolve_artifacts(result)

        if not artifacts:
            return failed(no_artifact_error(module_id, tool_name))

        system_context = (
            f"brief: {trimmed} · route: {module_id} → {tool_name} · "
            f"task: {task_id} · artifact: {artifacts[0]['path']} · "
            "สถานะ: completed"
        )
        provider_turn = self._provider_turn(
            trimmed,
            remaining=deadline - time.monotonic(),
            system_context=system_context,
        )

        artifact_refs = [artifact["path"] for artifact in artifacts]
        final = tracker.update_status(
            task_id,
            "completed",
            artifact_refs=artifact_refs,
            artifacts=artifacts,
            provider=_provider_summary(provider_turn),
        )
        # P2-08: raw stays on disk for debug; API echo gets redacted brief.
        return {
            "task": _redacted_task_for_api(final),
            "route_reason": route_reason,
            "result": result,
            "error": None,
            "artifacts": artifacts,
            "provider": provider_turn,
            "module": module_id,
            "tool": tool_name,
            **extra,
        }

    def _failed_department_turn(
        self,
        tracker: TaskTracker,
        dept: DepartmentDecision,
        brief: str,
        error: dict[str, Any],
    ) -> dict[str, Any]:
        """Record a failed department task: no Content hop, no provider call."""

        route_reason = str(dept.reason or error.get("code") or "")[:500]
        record = tracker.create(
            dept=dept.module_id,
            module=dept.module_id,
            brief=brief,
            task_type="department",
            route_reason=route_reason,
            app_version=APP_VERSION,
        )
        task_id = record["task_id"]
        tracker.update_status(task_id, "running")
        final = tracker.update_status(task_id, "failed", error=error)
        return {
            "task": _redacted_task_for_api(final),
            "route_reason": route_reason,
            "result": None,
            "error": error,
            "artifacts": [],
            "provider": None,
            "module": dept.module_id,
            "tool": None,
        }

    def _enable_matched_department(self, module_id: str) -> dict[str, Any]:
        """Enable exactly the department the brief matched; report the outcome.

        Guard: the caller passes the single module ``route_department``
        matched, so this never loops over the registry or enables unrelated
        departments. An already-enabled module is left alone. The normal
        lazy-connect path still starts the module on its first tool call.
        """

        outcome: dict[str, Any] = {
            "module": module_id,
            "enabled": False,
            "already_enabled": False,
            "error": None,
        }
        try:
            config = self.registry.module_config(module_id)
        except Exception as exc:  # noqa: BLE001 - report, never crash the turn
            outcome["error"] = f"{type(exc).__name__}: {exc}"[:200]
            return outcome
        if config is None:
            outcome["error"] = f"module {module_id} not found in registry"
            return outcome
        if config.get("status") == "enabled":
            outcome["enabled"] = True
            outcome["already_enabled"] = True
            return outcome
        try:
            self.set_enabled(module_id, True)
        except Exception as exc:  # noqa: BLE001 - the turn reports the real limit
            outcome["error"] = f"{type(exc).__name__}: {exc}"[:200]
            return outcome
        try:
            saved = self.registry.module_config(module_id) or {}
        except Exception:  # noqa: BLE001 - read-back is best effort
            saved = {}
        outcome["enabled"] = saved.get("status") == "enabled"
        if not outcome["enabled"]:
            outcome["error"] = "registry did not persist the enabled state"
        return outcome

    def _conversation_turn(self, brief: str) -> dict[str, Any] | None:
        """Free-form CEO answer through the configured provider, or ``None``.

        Only used when no department matched: the CEO keeps the conversation
        going instead of returning the same canned line to every message.
        It creates no task and no artifact and never claims a department ran.
        An unconfigured provider or a failed completion returns ``None`` so
        the caller keeps the canned no-route reply (nothing regresses).
        """

        try:
            status = self.provider.status()
        except Exception:  # noqa: BLE001 - status must never break a turn
            return None
        if status.get("state") != "configured":
            return None
        turn = self._provider_turn(
            brief,
            remaining=CEO_TURN_BUDGET_S,
            system_context=(
                "ไม่มีแผนกรับงานนี้: ตอบในนาม AXIS Core จากข้อมูลระบบเท่านั้น "
                "ห้ามอ้างว่ารันเครื่องมือหรือสร้างไฟล์แล้ว"
            ),
        )
        if not isinstance(turn, dict) or not turn.get("text"):
            return None
        return {
            "task": None,
            "route_reason": "ceo_conversation",
            "result": None,
            "error": None,
            "artifacts": [],
            "provider": turn,
        }

    def _no_route_turn(self, modules_view: list[dict[str, Any]]) -> dict[str, Any]:
        """CEO answer when nothing matched: no task, no artifact, no provider.

        Enabled departments come fail-soft from the registry view as context.
        """

        enabled: list[str] = []
        try:
            for module in modules_view or []:
                if not isinstance(module, dict) or not module.get("enabled"):
                    continue
                if module.get("core"):
                    continue
                name = str(module.get("name") or module.get("id") or "").strip()
                if name:
                    enabled.append(name)
        except Exception:  # noqa: BLE001 - context is optional
            enabled = []
        return {
            "task": None,
            "route_reason": "ceo_no_route",
            "result": None,
            "error": None,
            "artifacts": [],
            "provider": {
                "state": "ceo_no_route",
                "provider": None,
                "model": None,
                "text": no_route_reply(enabled),
                "error": None,
                "usage": None,
                "estimate": None,
                "duration_ms": 0.0,
            },
        }

    def _ceo_quick_stats(self) -> dict[str, Any]:
        """Local-only stats for CEO quick replies; every source fails to None.

        Never calls a department tool or provider: counts come from the
        registry view, tasks from the tracker and queue depth from the
        fail-open bus queue reader. Unreadable sources stay ``None`` so the
        reply renders ``—`` instead of inventing a number.
        """

        stats: dict[str, Any] = {
            "modules_enabled": None,
            "modules_connected": None,
            "modules_total": None,
            "tasks_total": None,
            "tasks_pending": None,
            "queue_depth": None,
        }
        try:
            counts = self.counts()
            stats["modules_enabled"] = counts.get("enabled")
            stats["modules_connected"] = counts.get("connected")
            stats["modules_total"] = counts.get("total")
        except Exception:  # noqa: BLE001 - a status reply must never crash
            pass
        try:
            tasks = self.tasks()
            stats["tasks_total"] = len(tasks)
            stats["tasks_pending"] = sum(
                1
                for task in tasks
                if str(task.get("status") or "") in {"pending", "running", "routed"}
            )
        except Exception:  # noqa: BLE001
            pass
        try:
            from .live import queue_depths

            queue = queue_depths()
            if str(queue.get("queue_source") or "") != "unavailable":
                stats["queue_depth"] = queue.get("total")
        except Exception:  # noqa: BLE001
            pass
        return stats

    def _intent_helpers(self) -> tuple[Any, Any]:
        """B3/B4: return (classifier, extractor) or (None, None).

        ``SOLOCORP_INTENT_ROUTER``: ``auto`` (default, model only when a
        provider is configured), ``llm`` (always try, keyword still falls
        back), ``keyword`` (never call a model). A model answer is validated
        downstream, so a bad answer can never invent a department or call a
        tool with unchecked arguments.
        """

        mode = os.environ.get("SOLOCORP_INTENT_ROUTER", "auto").strip().lower()
        if mode not in {"auto", "llm", "keyword"}:
            mode = "auto"
        if mode == "keyword":
            return None, None
        try:
            status = self.provider.status()
        except Exception:  # noqa: BLE001 - routing must never depend on this
            status = {}
        if mode == "auto" and status.get("state") != "configured":
            return None, None
        try:
            from .llm import ProviderClient

            client = ProviderClient(self.provider)
        except Exception:  # noqa: BLE001 - fall back to keyword routing
            return None, None
        return client.classify_department, client.extract_arguments

    def _system_prompt(self) -> str:
        """CEO persona rendered with the runtime's real department/provider state."""

        try:
            modules = self.modules()
        except Exception:  # noqa: BLE001 - prompt falls back to dashes
            modules = []
        enabled = " · ".join(
            str(module.get("name") or module.get("id"))
            for module in modules
            if module.get("enabled")
        )
        connected = " · ".join(
            str(module.get("name") or module.get("id"))
            for module in modules
            if module.get("enabled") and module.get("observation") == "connected"
        )
        try:
            status = self.provider.status()
        except Exception:  # noqa: BLE001 - prompt falls back to dashes
            status = {}
        routes = available_route_summary(self.host, modules)
        return build_system_prompt(
            routes=routes or "—",
            enabled=enabled or "—",
            connected=connected or "—",
            provider=status.get("provider"),
            model=status.get("model"),
        )

    def _provider_turn(
        self,
        brief: str,
        *,
        remaining: float,
        system_context: str | None = None,
    ) -> dict[str, Any]:
        """One provider completion, best effort. Never raises.

        The pre-run estimate (E7) is computed first from the same configured
        provider and passed along, so the usage log and the task record can
        compare estimate vs actual without a second code path.
        """

        estimate: dict[str, Any] | None = None
        try:
            from .cost import estimate_from_store

            estimate = estimate_from_store(self.provider, brief)
        except Exception:  # noqa: BLE001 - an estimate must never break a turn
            estimate = None

        try:
            from .llm import ProviderClient

            return ProviderClient(self.provider).complete(
                brief,
                remaining_budget=remaining,
                estimate=estimate,
                system_prompt=self._system_prompt(),
                system_context=system_context,
            )
        except Exception as exc:  # noqa: BLE001 - a turn must not crash on this
            return {
                "state": "failed",
                "provider": None,
                "model": None,
                "text": None,
                "error": {
                    "code": "PROVIDER_ERROR",
                    "message": f"{type(exc).__name__}: {exc}"[:300],
                    "hint": "ตรวจ provider ใน /settings แล้วลองใหม่",
                },
                "usage": None,
                "estimate": estimate,
                "duration_ms": 0.0,
            }

    def _resolve_artifacts(self, result: Any) -> list[dict[str, Any]]:
        """Verify every candidate path: must exist under the data root.

        Returns ``[{"path", "sha256", "bytes"}]``; an empty list is the
        fail-closed signal for the caller.
        """

        roots = []
        for root in (paths.data_root(), paths.central_bus_dir()):
            try:
                roots.append(Path(root).resolve())
            except OSError:  # pragma: no cover - unresolvable root
                continue

        resolved: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in artifact_candidates(result):
            candidate = Path(raw)
            options = (
                [candidate]
                if candidate.is_absolute()
                else [Path(root) / candidate for root in roots]
            )
            for option in options:
                try:
                    path = option.resolve()
                except OSError:
                    continue
                if not path.is_file():
                    continue
                if not any(_is_within(path, root) for root in roots):
                    # A module must not turn an arbitrary host file into an
                    # "artifact"; only the app's data root is writable truth.
                    continue
                key = str(path)
                if key in seen:
                    break
                seen.add(key)
                resolved.append(
                    {
                        "path": key,
                        "sha256": _sha256(path),
                        "bytes": path.stat().st_size,
                    }
                )
                break
        return resolved

    def _observation(self, module_id: str) -> str | None:
        for module in self.modules():
            if module["id"] == module_id:
                return module["observation"]
        return None

    def _connect_safely(self, module_id: str) -> None:
        """Worker-thread connect: record failure in state, never raise outward."""

        try:
            self.host.connect(module_id)
        except (ModuleHostError, ValueError):
            # host.connect already recorded the observation for these.
            return
        except Exception as exc:  # noqa: BLE001 - a worker must not die silently
            detail = f"{type(exc).__name__}: {exc}"[:200]
            try:
                self.registry.record_runtime_state(
                    module_id, "error", last_error=detail
                )
            except Exception:  # noqa: BLE001 - registry may be unreadable
                pass

    # ------------------------------------------------------------------ tasks

    def tasks(self) -> list[dict[str, Any]]:
        """Task history for the Task History page (brief stays hidden)."""

        tracker = self.tracker or TaskTracker()
        try:
            return tracker.list_tasks()
        except OSError:
            return []

    def tasks_summary(self, *, cap: int = 200) -> dict[str, Any]:
        """Count TaskTracker by status with a cap (PR2.1 Product v1.0 — D4).

        Read-only aggregate for ``/api/live/status`` contract v1.0::

            {"total": int, "by_status": {status: count}, "updated_at": iso}

        Single source of truth = :meth:`tasks` (TaskTracker JSON). Never
        raises — a broken tracker reads as all-zero, never a 500.
        Does not touch :meth:`tasks` behavior.
        """

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            tasks = self.tasks()
        except Exception:  # noqa: BLE001 - fail-open for the dashboard
            return {"total": 0, "by_status": {}, "updated_at": now}
        if not isinstance(tasks, list):
            return {"total": 0, "by_status": {}, "updated_at": now}
        by_status: dict[str, int] = {}
        for record in tasks[: max(1, cap)]:
            status = record.get("status") if isinstance(record, dict) else None
            key = str(status) if status else "pending"
            by_status[key] = by_status.get(key, 0) + 1
        return {"total": len(tasks), "by_status": by_status, "updated_at": now}

    # -------------------------------------------------------------- lifecycle

    def start(self) -> None:
        """Re-assert the locked defaults, reset stale observations, poll.

        A ``connected`` entry in the state file means *this host process* had a
        live module process. After a restart nothing is connected, so any
        observation left by a previous run is stale by definition — and since
        the poller only re-probes modules this host owns, a stale ``connected``
        would otherwise be displayed forever (a failure reported as success,
        PRD §9). Clearing at startup makes the first render true.

        The locked AXIS default modules are forced back to ``enabled`` first,
        so the first page already tells the truth even when someone edited the
        config to disable one of them.
        """

        self._ensure_core_modules_enabled()
        self._reset_stale_observations()
        self._reconcile_interrupted_tasks()

        if self.health_interval <= 0 or self._poll_thread is not None:
            return
        self._stop_event.clear()
        thread = threading.Thread(
            target=self._poll_loop, name="solocorp-health", daemon=True
        )
        self._poll_thread = thread
        thread.start()

    def _ensure_core_modules_enabled(self) -> list[str]:
        """Force the locked AXIS default modules back to ``enabled``.

        Owner policy: the default trio is always on, so every app start
        repairs a config that was edited (or corrupted) to disable one of
        them. Writes only when the stored status differs, touches only the
        core modules and never spawns a process — the module still connects
        lazily through the normal path. Fail-soft per module: an unreadable or
        unwritable registry must never stop the app from starting; the normal
        registry error still surfaces on the MCP hub.
        """

        repaired: list[str] = []
        for module_id in CORE_MODULE_IDS:
            try:
                config = self.registry.module_config(module_id)
                if config is None or config.get("status") == "enabled":
                    continue
                self.registry.update(module_id, "enabled")
            except Exception:  # noqa: BLE001 - startup must never fail here
                continue
            repaired.append(module_id)
        return repaired

    def _reset_stale_observations(self) -> int:
        """Drop observations for modules this host is not connected to."""

        cleared = 0
        for module in self.modules():
            if module["observation"] is None:
                continue
            try:
                self.registry.clear_runtime_state(module["id"])
            except (ValueError, OSError):
                continue
            cleared += 1
        return cleared

    def _reconcile_interrupted_tasks(self) -> int:
        """Fail tasks left ``running`` by a previous process (restart policy).

        A task is updated by the process serving it. After a restart nothing
        is executing any more, so a ``running`` record is stale by definition
        — leaving it would show a phantom in-progress task forever (a failure
        displayed as work in progress, same principle as stale observations
        above). ``running`` is the only status reconciled: ``pending`` tasks
        may still be picked up later and terminal statuses are history.

        No new status is invented (the task schema has no ``interrupted``):
        the record becomes ``failed`` with ``error.code == "INTERRUPTED"`` and
        the original timing stays in the record for audit. Fail-soft per task:
        an unreadable or unwritable record must never stop the app.
        """

        if self.tracker is None:
            return 0
        reconciled = 0
        try:
            tasks = self.tracker.list_tasks()
        except Exception:  # noqa: BLE001 - startup must never fail here
            return 0
        for task in tasks:
            if not isinstance(task, dict):
                continue
            if str(task.get("status") or "") != "running":
                continue
            task_id = str(task.get("task_id") or "")
            try:
                self.tracker.update_status(
                    task_id,
                    "failed",
                    error={
                        "code": "INTERRUPTED",
                        "message": (
                            "task was still running when the app restarted; "
                            "marked failed at startup"
                        ),
                        "hint": "รัน brief ใหม่อีกครั้ง",
                    },
                )
            except Exception:  # noqa: BLE001 - one bad record must not stop startup
                continue
            reconciled += 1
        return reconciled

    def _poll_loop(self) -> None:
        while not self._stop_event.wait(self.health_interval):
            try:
                self.host.health_all()
            except Exception:  # noqa: BLE001 - one bad module must not stop polling
                continue

    def close(self) -> None:
        """Stop polling, disconnect every module and drain the worker pool."""

        self._stop_event.set()
        thread, self._poll_thread = self._poll_thread, None
        if thread is not None:
            thread.join(timeout=max(self.health_interval * 2, 1.0))
        try:
            self.host.close_all()
        finally:
            self._connect_pool.shutdown(wait=False, cancel_futures=True)


def _provider_summary(turn: dict[str, Any] | None) -> dict[str, Any] | None:
    """The provider facts worth keeping on the task record (no prompt/reply)."""

    if not isinstance(turn, dict):
        return None
    return {
        "state": turn.get("state"),
        "provider": turn.get("provider"),
        "model": turn.get("model"),
        "base_url": turn.get("base_url"),
        "provider_mode": turn.get("provider_mode"),
        "local_stub": turn.get("local_stub"),
        "credential_source": turn.get("credential_source"),
        "usage": turn.get("usage"),
        "estimate": turn.get("estimate"),
        "error": turn.get("error"),
    }


def _with_auto_enabled(reason: str, auto_enabled: list[str]) -> str:
    """Prefix a route reason with the departments this turn enabled."""

    text = str(reason or "")
    if not auto_enabled:
        return text[:500]
    return (f"auto-enabled {', '.join(auto_enabled)}; {text}")[:500]


def _is_within(path: Path, root: Path) -> bool:
    try:
        return path.is_relative_to(root)
    except ValueError:  # pragma: no cover - python < 3.9 fallback
        return False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _redacted_task_for_api(task: dict[str, Any] | None) -> dict[str, Any] | None:
    """Copy a task record with the brief redacted for API echo.

    P2-08: TaskTracker JSON on disk keeps the raw brief for debug; the
    single-task JSON (``POST /chat`` response) must never echo it fully.
    Only ``brief`` is touched — envelope v2 (route_reason/artifact_refs/
    app_version/error/result_ref/error_detail) passes through unchanged.
    """

    if not isinstance(task, dict):
        return task
    if "brief" not in task:
        return task
    safe = dict(task)
    safe["brief"] = redact_brief_for_api(safe.get("brief"))
    return safe


def _status_text(enabled: bool, observation: str | None) -> str:
    """One label per module state, derived from the two status layers."""

    if observation == "connected":
        return "connected"
    if observation == "connecting":
        return "connecting"
    if observation == "error":
        return "error"
    return "enabled" if enabled else "disabled"

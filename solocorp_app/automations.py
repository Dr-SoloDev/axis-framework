"""Automations — our own take on the OpenCode automations concept.

The idea (from ``skills/@axis/platform/automations``): a rule pairs a
**trigger** (``at`` / ``every`` / ``cron``) with an **action**, and a scheduler
fires it while the app runs, recording ``last_outcome`` so a run is never
silent.

Our version keeps only what this app can honestly do:

* **Action = task.** A due rule runs its brief through the same tracked path
  as typing it in chat (``AppRuntime.run_ceo_turn``), so every run lands in
  Task History with its artifact and error. There is deliberately no
  ``shell``/``code`` action: a web form must not be able to execute arbitrary
  commands, and the task path already has the app's safety rails.
* **Storage = files.** Rules live in ``central_bus/automations/index.json``
  (atomic writes, one lock), inspectable like every other local record.
* **Runner = in-process.** The scheduler is an asyncio loop started by the
  app lifespan: like OpenCode, nothing fires while the app is closed. ``at``
  rules missed while closed run once on return; ``every``/``cron`` rules move
  to the next slot instead of storming the backlog.
* **One at a time.** A single-flight lock means at most one automation run
  executes at once (the MCP host is the shared resource), and a rule never
  overlaps itself.

Deliberate differences from the OpenCode original: no ``event`` trigger (this
host exposes no push events), no ``code`` action, and a failed ``at`` rule is
closed after ``MAX_AT_FAILURES`` instead of retrying forever (a one-shot that
keeps charging tokens every 5 minutes is a bug, not a feature).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4
from zoneinfo import ZoneInfo

from axis_mcp import paths

from .i18n import strings_for

DEFAULT_TZ = "Asia/Bangkok"
VALID_TRIGGER_TYPES = ("at", "every", "cron")
ACTIVE = "active"
PAUSED = "paused"
DONE = "done"
VALID_STATUSES = (ACTIVE, PAUSED, DONE)
#: Same vocabulary as the OpenCode runtime: one word says what happened.
VALID_OUTCOMES = ("fired", "late", "skipped", "failed", "expired", "disabled")

MAX_NAME = 80
MAX_BRIEF = 2000
MIN_EVERY_SECONDS = 60
MAX_EVERY_SECONDS = 365 * 24 * 3600
#: A run starting this long after its due time is recorded as ``late``.
LATE_THRESHOLD = timedelta(seconds=60)
#: A failed rule retries this soon (once) before returning to its slot.
RETRY_DELAY = timedelta(minutes=5)
#: A failing one-shot closes instead of retrying forever.
MAX_AT_FAILURES = 3
#: Highest minute we walk when looking for the next cron slot.
CRON_SEARCH_LIMIT = timedelta(days=366)
#: Output kept on the record; long tool errors are truncated.
MAX_OUTPUT = 300

_EVERY_RE = re.compile(r"^(\d+)\s*(s|m|h|d)?$", re.IGNORECASE)
_AUTOMATION_ID_RE = re.compile(r"^aut_[0-9a-f]{12}$")
_CRON_FIELD_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 6))


class AutomationError(ValueError):
    """A user-facing validation failure (message is safe to show)."""


# --------------------------------------------------------------------- time


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def parse_iso(value: Any) -> datetime | None:
    """Parse a stored timestamp; anything unreadable is ``None``, not a lie."""

    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _zone(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or DEFAULT_TZ)
    except Exception:  # noqa: BLE001 - a bad tz falls back to the default
        return ZoneInfo(DEFAULT_TZ)


# ----------------------------------------------------------------- triggers


def parse_every(text: str) -> int:
    """``90m`` / ``5 minutes``-style duration → seconds (validated range)."""

    raw = str(text or "").strip()
    match = _EVERY_RE.fullmatch(raw)
    if not match:
        raise AutomationError("ช่วงเวลาต้องเป็นตัวเลข + หน่วย: 60s, 90m, 2h, 1d")
    amount = int(match.group(1))
    unit = (match.group(2) or "m").lower()
    seconds = amount * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    if not MIN_EVERY_SECONDS <= seconds <= MAX_EVERY_SECONDS:
        raise AutomationError("ช่วงเวลาต้องอยู่ระหว่าง 60 วินาที และ 365 วัน")
    return seconds


def describe_every(seconds: int, locale: str = "th") -> str:
    template = strings_for(locale)["trigger_every_fmt"]
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if seconds % size == 0:
            return template.format(value=f"{seconds // size}{unit}")
    return template.format(value=f"{seconds}s")


def _parse_cron_field(text: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            raise AutomationError(f"cron field ว่าง: {text!r}")
        step = 1
        if "/" in part:
            part, step_text = part.split("/", 1)
            if not step_text.isdigit() or int(step_text) <= 0:
                raise AutomationError(f"cron step ไม่ถูกต้อง: {part}/{step_text}")
            step = int(step_text)
        if part in ("*", ""):
            start, end = low, high
        elif "-" in part:
            a, b = part.split("-", 1)
            if not (a.isdigit() and b.isdigit()):
                raise AutomationError(f"cron range ไม่ถูกต้อง: {part}")
            start, end = int(a), int(b)
        elif part.isdigit():
            start = end = int(part)
            if step != 1:
                end = high
        else:
            raise AutomationError(f"cron field ไม่รองรับ: {part!r} (ใช้เลข, *, a-b, */n)")
        if start < low or end > high or start > end:
            raise AutomationError(f"cron ค่า {part!r} นอกช่วง {low}-{high}")
        values.update(range(start, end + 1, step))
    return values


def parse_cron(expression: str) -> tuple[set[int], ...]:
    """Validate a 5-field cron expression and return its matching sets."""

    fields = str(expression or "").split()
    if len(fields) != 5:
        raise AutomationError("cron ต้องมี 5 ช่อง: นาที ชั่วโมง วัน เดือน วันในสัปดาห์")
    return tuple(
        _parse_cron_field(field, low, high)
        for field, (low, high) in zip(fields, _CRON_FIELD_RANGES)
    )


def cron_matches(expression: str, moment: datetime) -> bool:
    minutes, hours, days, months, weekdays = parse_cron(expression)
    # Standard cron: when both day fields are restricted, either may match.
    day_ok = moment.day in days
    weekday_ok = (moment.isoweekday() % 7) in weekdays  # Sunday = 0
    day_field_restricted = days != set(range(1, 32))
    weekday_field_restricted = weekdays != set(range(0, 7))
    if day_field_restricted and weekday_field_restricted:
        day_match = day_ok or weekday_ok
    else:
        day_match = day_ok and weekday_ok
    return (
        moment.minute in minutes
        and moment.hour in hours
        and day_match
        and moment.month in months
    )


def next_cron(expression: str, after: datetime, tz: ZoneInfo) -> datetime | None:
    """First matching minute strictly after ``after`` (UTC), or None."""

    parse_cron(expression)  # fail fast on a bad expression
    moment = after.astimezone(tz).replace(second=0, microsecond=0) + timedelta(
        minutes=1
    )
    limit = moment + CRON_SEARCH_LIMIT
    while moment <= limit:
        if cron_matches(expression, moment):
            return moment.astimezone(timezone.utc)
        moment += timedelta(minutes=1)
    return None


def validate_trigger(
    kind: str, schedule: str, *, tz: str = DEFAULT_TZ
) -> dict[str, Any]:
    """Turn form input into a stored trigger dict, or raise AutomationError."""

    kind = str(kind or "").strip().lower()
    if kind not in VALID_TRIGGER_TYPES:
        raise AutomationError("trigger ต้องเป็น at, every หรือ cron")
    text = str(schedule or "").strip()
    if kind == "every":
        return {"type": "every", "seconds": parse_every(text)}
    if kind == "cron":
        parse_cron(text)
        return {"type": "cron", "cron": " ".join(text.split()), "tz": tz}
    # at: ISO datetime. Without an offset it means local time in ``tz``.
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AutomationError(
            "เวลาแบบ at ต้องเป็น ISO: 2026-12-09T09:00 หรือ 2026-12-09T09:00+07:00"
        ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_zone(tz))
    return {"type": "at", "at": to_iso(parsed)}


def describe_trigger(trigger: dict[str, Any], locale: str = "th") -> str:
    kind = trigger.get("type")
    if kind == "every":
        return describe_every(int(trigger.get("seconds") or 0), locale)
    if kind == "cron":
        return f"cron {trigger.get('cron')} ({trigger.get('tz') or DEFAULT_TZ})"
    if kind == "at":
        return strings_for(locale)["trigger_at_fmt"].format(at=trigger.get("at"))
    return "?"


def compute_next_due(trigger: dict[str, Any], after: datetime) -> datetime | None:
    """Next due time strictly after ``after`` (UTC), or None when exhausted."""

    kind = trigger.get("type")
    if kind == "every":
        seconds = int(trigger.get("seconds") or 0)
        if seconds <= 0:
            return None
        return after + timedelta(seconds=seconds)
    if kind == "cron":
        expression = str(trigger.get("cron") or "")
        try:
            return next_cron(expression, after, _zone(trigger.get("tz")))
        except AutomationError:
            return None
    if kind == "at":
        at = parse_iso(trigger.get("at"))
        if at is None:
            return None
        return at if at > after else None
    return None


# -------------------------------------------------------------------- store


def _validate_id(automation_id: str) -> str:
    if not isinstance(automation_id, str) or not _AUTOMATION_ID_RE.fullmatch(
        automation_id
    ):
        raise AutomationError(f"invalid automation id: {automation_id!r}")
    return automation_id


class AutomationStore:
    """File-backed rule store: one JSON list, atomic writes, one lock."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (
            Path(root) if root is not None else paths.central_bus_dir() / "automations"
        )
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "index.json"
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- io

    def _read(self) -> list[dict[str, Any]]:
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    def _write(self, items: list[dict[str, Any]]) -> None:
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(self.path.parent),
            prefix=f".{self.path.name}.",
            suffix=".tmp",
            delete=False,
        )
        temp = Path(handle.name)
        try:
            with handle:
                json.dump(items, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self.path)
        except BaseException:
            try:
                temp.unlink()
            except OSError:
                pass
            raise

    # -------------------------------------------------------------- reads

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            items = self._read()
        items.sort(key=lambda item: str(item.get("created_at") or ""))
        return items

    def get(self, automation_id: str) -> dict[str, Any] | None:
        try:
            _validate_id(automation_id)
        except AutomationError:
            return None
        for item in self.list():
            if item.get("id") == automation_id:
                return item
        return None

    # ------------------------------------------------------------- writes

    def create(
        self,
        *,
        name: str,
        brief: str,
        trigger: dict[str, Any],
        expires_at: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        moment = now or now_utc()
        next_due = compute_next_due(trigger, moment)
        if next_due is None:
            raise AutomationError("trigger นี้ไม่มีเวลารันถัดไป (at ต้องอยู่ในอนาคต)")
        record = {
            "id": f"aut_{uuid4().hex[:12]}",
            "name": name,
            "trigger": trigger,
            "action": {"type": "task", "brief": brief},
            "status": ACTIVE,
            "expires_at": expires_at,
            "next_due_at": to_iso(next_due),
            "retry_at": None,
            "run_count": 0,
            "failures": 0,
            "last_run_at": None,
            "last_outcome": None,
            "last_output": None,
            "last_task_id": None,
            "state": None,
            "created_at": to_iso(moment),
            "updated_at": to_iso(moment),
        }
        with self._lock:
            items = self._read()
            items.append(record)
            self._write(items)
        return record

    def update(self, automation_id: str, **fields: Any) -> dict[str, Any] | None:
        _validate_id(automation_id)
        with self._lock:
            items = self._read()
            updated = None
            for item in items:
                if item.get("id") != automation_id:
                    continue
                item.update(fields)
                item["updated_at"] = to_iso(now_utc())
                updated = dict(item)
            if updated is not None:
                self._write(items)
        return updated

    def delete(self, automation_id: str) -> bool:
        _validate_id(automation_id)
        with self._lock:
            items = self._read()
            kept = [item for item in items if item.get("id") != automation_id]
            if len(kept) == len(items):
                return False
            self._write(kept)
        return True


# ------------------------------------------------------------------- runner


def due_at(record: dict[str, Any]) -> datetime | None:
    """When this rule should run next: a retry wins over its schedule slot."""

    retry = parse_iso(record.get("retry_at"))
    if retry is not None:
        return retry
    return parse_iso(record.get("next_due_at"))


class AutomationRunner:
    """Single-flight executor: due rule → one CEO turn → recorded outcome."""

    def __init__(
        self,
        store: AutomationStore,
        execute_brief: Callable[[str], dict[str, Any]],
        *,
        clock: Callable[[], datetime] = now_utc,
    ) -> None:
        self.store = store
        self.execute_brief = execute_brief
        self._clock = clock
        self._lock = threading.Lock()
        self._running: set[str] = set()

    def due(self, now: datetime | None = None) -> list[dict[str, Any]]:
        moment = now or self._clock()
        result = []
        for record in self.store.list():
            if record.get("status") != ACTIVE:
                continue
            when = due_at(record)
            if when is not None and when <= moment:
                result.append(record)
        return result

    def run_due(self, now: datetime | None = None) -> list[dict[str, Any]]:
        """Run every due rule once. Overlapping ticks return [] (no pile-up)."""

        if not self._lock.acquire(blocking=False):
            return []
        try:
            moment = now or self._clock()
            results = []
            for record in self.due(moment):
                automation_id = str(record.get("id") or "")
                if automation_id in self._running:
                    continue
                self._running.add(automation_id)
                try:
                    results.append(self._run_one(record, moment))
                finally:
                    self._running.discard(automation_id)
            return results
        finally:
            self._lock.release()

    def run_now(
        self, automation_id: str, now: datetime | None = None
    ) -> dict[str, Any] | None:
        """Queue a rule for the next tick (the runner executes it, not the web request)."""

        record = self.store.get(automation_id)
        if record is None or record.get("status") not in (ACTIVE, PAUSED):
            return None
        moment = now or self._clock()
        return self.store.update(
            automation_id,
            status=ACTIVE,
            next_due_at=to_iso(moment),
            retry_at=None,
        )

    # ------------------------------------------------------------- internal

    def _run_one(self, record: dict[str, Any], moment: datetime) -> dict[str, Any]:
        automation_id = str(record["id"])
        trigger = record.get("trigger") or {}
        due = due_at(record)
        expires = parse_iso(record.get("expires_at"))
        if expires is not None and moment >= expires:
            return (
                self.store.update(
                    automation_id,
                    status=DONE,
                    last_outcome="expired",
                    last_output="ถึงเวลาหมดอายุแล้ว",
                    next_due_at=None,
                    retry_at=None,
                )
                or record
            )

        brief = str((record.get("action") or {}).get("brief") or "")
        try:
            turn = self.execute_brief(brief)
        except ValueError as exc:
            return self._settle(
                record, moment, outcome="skipped", output=f"brief ไม่ผ่าน: {exc}"
            )
        except Exception as exc:  # noqa: BLE001 - every failure is recorded
            return self._fail(record, moment, f"{type(exc).__name__}: {exc}")

        turn = turn if isinstance(turn, dict) else {}
        task = turn.get("task") if isinstance(turn.get("task"), dict) else {}
        task_status = str(task.get("status") or "")
        task_id = task.get("task_id")
        error = turn.get("error")
        if error or task_status == "failed":
            message = (
                error.get("message")
                if isinstance(error, dict)
                else (str(error) if error else "task failed")
            )
            return self._fail(
                record, moment, str(message or "task failed"), task_id=task_id
            )

        route = str(turn.get("route_reason") or "")
        output = route[:MAX_OUTPUT] or (task_status or "completed")
        outcome = (
            "late" if due is not None and moment - due >= LATE_THRESHOLD else "fired"
        )
        return self._settle(
            record, moment, outcome=outcome, output=output, task_id=task_id
        )

    def _settle(
        self,
        record: dict[str, Any],
        moment: datetime,
        *,
        outcome: str,
        output: str,
        task_id: Any = None,
    ) -> dict[str, Any]:
        automation_id = str(record["id"])
        trigger = record.get("trigger") or {}
        if trigger.get("type") == "at":
            status, next_due = DONE, None
        else:
            status = record.get("status") or ACTIVE
            next_due = compute_next_due(trigger, moment)
        updated = self.store.update(
            automation_id,
            status=status,
            next_due_at=to_iso(next_due) if next_due else None,
            retry_at=None,
            run_count=int(record.get("run_count") or 0) + 1,
            last_run_at=to_iso(moment),
            last_outcome=outcome,
            last_output=str(output)[:MAX_OUTPUT],
            last_task_id=task_id,
        )
        return updated or record

    def _fail(
        self,
        record: dict[str, Any],
        moment: datetime,
        message: str,
        *,
        task_id: Any = None,
    ) -> dict[str, Any]:
        automation_id = str(record["id"])
        failures = int(record.get("failures") or 0) + 1
        trigger = record.get("trigger") or {}
        closing = trigger.get("type") == "at" and failures >= MAX_AT_FAILURES
        fields: dict[str, Any] = {
            "failures": failures,
            "last_run_at": to_iso(moment),
            "last_outcome": "failed",
            "last_output": str(message)[:MAX_OUTPUT],
            "last_task_id": task_id,
            "retry_at": None if closing else to_iso(moment + RETRY_DELAY),
        }
        if closing:
            fields.update(status=DONE, next_due_at=None)
        elif (
            trigger.get("type") == "at" and parse_iso(record.get("next_due_at")) is None
        ):
            fields["next_due_at"] = to_iso(moment)
        updated = self.store.update(automation_id, **fields)
        return updated or record


async def run_forever(
    runner: AutomationRunner,
    *,
    tick_seconds: float = 5.0,
    stop_event: asyncio.Event | None = None,
) -> None:
    """Scheduler loop for the app lifespan (runs only while the app is open)."""

    while stop_event is None or not stop_event.is_set():
        try:
            await asyncio.to_thread(runner.run_due)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - the loop outlives one bad rule
            pass
        await asyncio.sleep(max(0.5, tick_seconds))


# ----------------------------------------------------------------- helpers


def _automation_view(record: dict[str, Any], locale: str = "th") -> dict[str, Any]:
    """Add read-only display fields; the stored record is unchanged."""

    view = dict(record)
    view["trigger_text"] = describe_trigger(record.get("trigger") or {}, locale)
    view["brief"] = str((record.get("action") or {}).get("brief") or "")
    return view


def list_with_views(store: AutomationStore, locale: str = "th") -> list[dict[str, Any]]:
    return [_automation_view(record, locale) for record in store.list()]


def build_record_input(
    *,
    name: Any,
    brief: Any,
    trigger_type: Any,
    schedule: Any,
    expires: Any = "",
    tz: str = DEFAULT_TZ,
) -> dict[str, Any]:
    """Validate form/JSON input once, for the web layer and its tests."""

    clean_name = " ".join(str(name or "").split())
    if not clean_name:
        raise AutomationError("ต้องมีชื่อ automation")
    if len(clean_name) > MAX_NAME:
        raise AutomationError(f"ชื่อยาวเกิน {MAX_NAME} ตัวอักษร")
    clean_brief = str(brief or "").strip()
    if not 1 <= len(clean_brief) <= MAX_BRIEF:
        raise AutomationError(f"brief ต้องมี 1–{MAX_BRIEF} ตัวอักษร")
    trigger = validate_trigger(str(trigger_type or ""), str(schedule or ""), tz=tz)
    expires_at = None
    expires_text = str(expires or "").strip()
    if expires_text:
        try:
            parsed = datetime.fromisoformat(expires_text)
        except ValueError as exc:
            raise AutomationError(
                "หมดอายุต้องเป็น ISO: 2026-12-31T23:59 หรือเว้นว่าง"
            ) from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_zone(tz))
        expires_at = to_iso(parsed)
    return {
        "name": clean_name,
        "brief": clean_brief,
        "trigger": trigger,
        "expires_at": expires_at,
    }

"""Automations — schedule math, store, single-flight runner, web wiring.

The feature is our own version of the OpenCode automations concept: an
``at`` / ``every`` / ``cron`` trigger whose action is a tracked CEO task.
These tests pin the semantics that matter:

* missed runs never storm (``every``/``cron`` move to the next slot,
  a one-shot ``at`` runs once),
* a failed rule retries in 5 minutes and is recorded as ``failed``,
* one run at a time (overlapping ticks return nothing),
* the web layer validates input, requires CSRF, and never executes a turn
  inside the request.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.automations import (
    ACTIVE,
    DONE,
    LATE_THRESHOLD,
    MAX_AT_FAILURES,
    RETRY_DELAY,
    AutomationError,
    AutomationRunner,
    AutomationStore,
    build_record_input,
    compute_next_due,
    cron_matches,
    describe_trigger,
    next_cron,
    parse_cron,
    parse_every,
    validate_trigger,
)
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
BASE_URL = "http://127.0.0.1:8766"
BANGKOK = "Asia/Bangkok"


def _store(tmp_path: Path) -> AutomationStore:
    return AutomationStore(tmp_path / "automations")


def _runner(
    store: AutomationStore,
    *,
    result: dict | Exception | None = None,
    clock=NOW,
):
    calls: list[str] = []

    def execute(brief: str) -> dict:
        calls.append(brief)
        if isinstance(result, Exception):
            raise result
        if result is not None:
            return result
        return {
            "task": {"task_id": "task-abc123", "status": "completed"},
            "route_reason": "content:create_content_draft",
            "error": None,
        }

    return AutomationRunner(store, execute, clock=lambda: clock), calls


def _every(store: AutomationStore, seconds: int = 3600, brief: str = "ทำงาน"):
    return store.create(
        name="t",
        brief=brief,
        trigger={"type": "every", "seconds": seconds},
        now=NOW,
    )


# --------------------------------------------------------------- schedules


def test_parse_every_units():
    assert parse_every("90m") == 5400
    assert parse_every("2h") == 7200
    assert parse_every("1d") == 86400
    assert parse_every("5") == 300  # bare number = minutes


@pytest.mark.parametrize("value", ["45s", "abc", "0m", "400d", "-5m"])
def test_parse_every_rejects_out_of_contract(value):
    with pytest.raises(AutomationError):
        parse_every(value)


def test_parse_cron_validates_structure():
    assert parse_cron("0 9 * * 1-5")[0] == {0}
    with pytest.raises(AutomationError):
        parse_cron("0 9 * *")  # four fields
    with pytest.raises(AutomationError):
        parse_cron("61 9 * * *")  # minute out of range
    with pytest.raises(AutomationError):
        parse_cron("*/0 9 * * *")  # zero step


def _bangkok(moment: datetime) -> datetime:
    from zoneinfo import ZoneInfo

    return moment.astimezone(ZoneInfo(BANGKOK))


def test_cron_matches_weekday_hour():
    monday_9 = _bangkok(datetime(2026, 12, 7, 2, 0, tzinfo=timezone.utc))
    sunday_9 = _bangkok(datetime(2026, 12, 6, 2, 0, tzinfo=timezone.utc))
    assert cron_matches("0 9 * * 1-5", monday_9)
    assert not cron_matches("0 9 * * 1-5", sunday_9)
    assert not cron_matches("0 9 * * 1-5", monday_9.replace(minute=1))


def test_next_cron_skips_the_weekend():
    from zoneinfo import ZoneInfo

    saturday = datetime(2026, 12, 5, 3, 0, tzinfo=timezone.utc)
    nxt = next_cron("0 9 * * 1-5", saturday, ZoneInfo(BANGKOK))
    assert nxt == datetime(2026, 12, 7, 2, 0, tzinfo=timezone.utc)  # Mon 09:00 +07


def test_compute_next_due_per_trigger():
    every = {"type": "every", "seconds": 120}
    assert compute_next_due(every, NOW) == NOW + timedelta(seconds=120)
    at = {"type": "at", "at": (NOW + timedelta(hours=1)).isoformat()}
    assert compute_next_due(at, NOW) == NOW + timedelta(hours=1)
    assert compute_next_due(at, NOW + timedelta(hours=2)) is None
    assert compute_next_due(
        {"type": "cron", "cron": "0 9 * * *", "tz": BANGKOK}, NOW
    ) == datetime(2026, 12, 9, 2, 0, tzinfo=timezone.utc)


def test_describe_trigger_is_honest():
    assert describe_trigger({"type": "every", "seconds": 7200}) == "ทุก 2h"
    assert "cron" in describe_trigger(
        {"type": "cron", "cron": "0 9 * * *", "tz": BANGKOK}
    )
    assert describe_trigger({}) == "?"


def test_validate_trigger_at_is_normalized_to_utc():
    trigger = validate_trigger("at", "2026-12-09T09:00", tz=BANGKOK)
    assert trigger["at"] == "2026-12-09T02:00:00+00:00"


# ------------------------------------------------------------------- store


def test_store_crud_roundtrip(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    assert record["id"].startswith("aut_")
    assert store.get(record["id"])["name"] == "t"
    assert len(store.list()) == 1
    updated = store.update(record["id"], status="paused")
    assert updated["status"] == "paused"
    assert store.delete(record["id"]) is True
    assert store.list() == []
    assert store.delete(record["id"]) is False


def test_store_rejects_at_in_the_past(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(AutomationError):
        store.create(
            name="t",
            brief="b",
            trigger={"type": "at", "at": (NOW - timedelta(minutes=1)).isoformat()},
            now=NOW,
        )


def test_store_get_invalid_id_is_none(tmp_path):
    store = _store(tmp_path)
    assert store.get("../../etc/passwd") is None
    with pytest.raises(AutomationError):
        store.delete("not-an-id")


def test_store_survives_a_corrupt_index(tmp_path):
    store = _store(tmp_path)
    store.path.write_text("{not json", encoding="utf-8")
    assert store.list() == []
    record = _every(store)  # a corrupt read must not block a new write
    assert store.get(record["id"]) is not None


# ------------------------------------------------------------------ runner


def test_due_only_lists_active_and_due(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    runner, _ = _runner(store)
    assert runner.due(now=NOW + timedelta(minutes=30)) == []
    assert [item["id"] for item in runner.due(now=NOW + timedelta(hours=1))] == [
        record["id"]
    ]
    store.update(record["id"], status="paused")
    assert runner.due(now=NOW + timedelta(hours=2)) == []


def test_run_due_fires_once_and_advances_slot(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    runner, calls = _runner(store)
    results = runner.run_due(now=NOW + timedelta(hours=1))
    assert calls == ["ทำงาน"]
    assert results[0]["run_count"] == 1
    assert results[0]["last_outcome"] == "fired"
    assert results[0]["last_task_id"] == "task-abc123"
    # No backlog: a late tick runs once and the next slot starts from now.
    assert results[0]["next_due_at"] == (NOW + timedelta(hours=2)).isoformat()
    stored = store.get(record["id"])
    assert stored["run_count"] == 1 and stored["failures"] == 0


def test_missed_slots_do_not_storm(tmp_path):
    store = _store(tmp_path)
    _every(store, seconds=60)
    runner, calls = _runner(store)
    runner.run_due(now=NOW + timedelta(hours=5))
    assert len(calls) == 1


def test_late_outcome_when_started_after_threshold(tmp_path):
    store = _store(tmp_path)
    _every(store)
    runner, _ = _runner(store)
    late = NOW + timedelta(hours=1) + LATE_THRESHOLD + timedelta(seconds=1)
    assert runner.run_due(now=late)[0]["last_outcome"] == "late"


def test_at_rule_is_done_after_one_run(tmp_path):
    store = _store(tmp_path)
    record = store.create(
        name="one-shot",
        brief="b",
        trigger={"type": "at", "at": (NOW + timedelta(minutes=10)).isoformat()},
        now=NOW,
    )
    runner, calls = _runner(store)
    runner.run_due(now=NOW + timedelta(minutes=11))
    assert calls == ["b"]
    stored = store.get(record["id"])
    assert stored["status"] == DONE
    assert stored["next_due_at"] is None
    runner.run_due(now=NOW + timedelta(hours=2))
    assert calls == ["b"]  # never again


def test_failed_task_records_failure_and_retries_in_five_minutes(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    failed_turn = {
        "task": {"task_id": "task-bad", "status": "failed"},
        "route_reason": "content",
        "error": {"code": "DEPARTMENT_UNAVAILABLE", "message": "module down"},
    }
    runner, _ = _runner(store, result=failed_turn)
    runner.run_due(now=NOW + timedelta(hours=1))
    stored = store.get(record["id"])
    assert stored["last_outcome"] == "failed"
    assert stored["failures"] == 1
    assert stored["retry_at"] == (NOW + timedelta(hours=1) + RETRY_DELAY).isoformat()
    assert "module down" in stored["last_output"]


def test_retry_wins_over_the_schedule_slot(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    runner, _ = _runner(store, result={"error": {"message": "boom"}})
    runner.run_due(now=NOW + timedelta(hours=1))
    stored = store.get(record["id"])
    retry = datetime.fromisoformat(stored["retry_at"])
    assert runner.due(now=retry)  # due again at the retry time
    assert not runner.due(now=retry - timedelta(seconds=1))


def test_at_rule_closes_after_max_failures(tmp_path):
    store = _store(tmp_path)
    record = store.create(
        name="one-shot",
        brief="b",
        trigger={"type": "at", "at": (NOW + timedelta(minutes=1)).isoformat()},
        now=NOW,
    )
    runner, _ = _runner(store, result=RuntimeError("provider down"))
    moment = NOW + timedelta(minutes=2)
    for _ in range(MAX_AT_FAILURES):
        runner.run_due(now=moment)
        moment += RETRY_DELAY
    stored = store.get(record["id"])
    assert stored["status"] == DONE
    assert stored["failures"] == MAX_AT_FAILURES
    assert stored["retry_at"] is None


def test_expired_rule_is_closed_without_running(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    store.update(record["id"], expires_at=(NOW + timedelta(minutes=30)).isoformat())
    runner, calls = _runner(store)
    runner.run_due(now=NOW + timedelta(hours=1))
    assert calls == []
    stored = store.get(record["id"])
    assert stored["status"] == DONE
    assert stored["last_outcome"] == "expired"


def test_executor_value_error_is_skipped_and_executor_crash_is_failed(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    runner, _ = _runner(store, result=ValueError("brief must be 1-2000"))
    assert runner.run_due(now=NOW + timedelta(hours=1))[0]["last_outcome"] == "skipped"

    crash = _runner(store, result=OSError("disk gone"))
    assert crash[0].run_due(now=NOW + timedelta(hours=2))[0]["last_outcome"] == "failed"
    assert store.get(record["id"])["failures"] == 1


def test_overlapping_tick_is_refused(tmp_path):
    store = _store(tmp_path)
    _every(store)
    inner: list[list] = []

    def execute(brief: str) -> dict:
        inner.append(runner.run_due(now=NOW + timedelta(hours=1)))
        return {"task": {"task_id": "task-abc123", "status": "completed"}}

    runner = AutomationRunner(store, execute, clock=lambda: NOW)
    runner.run_due(now=NOW + timedelta(hours=1))
    assert inner == [[]]  # the re-entrant tick did nothing


def test_run_now_queues_the_rule(tmp_path):
    store = _store(tmp_path)
    record = _every(store)
    runner, _ = _runner(store)
    queued = runner.run_now(record["id"], now=NOW)
    assert queued["next_due_at"] == NOW.isoformat()
    assert queued["status"] == ACTIVE
    assert runner.run_now("aut_000000000000") is None


# -------------------------------------------------------------------- input


def test_build_record_input_validates_every_field():
    good = build_record_input(
        name=" nightly ",
        brief="สรุปงาน",
        trigger_type="every",
        schedule="2h",
    )
    assert good["name"] == "nightly"
    assert good["trigger"] == {"type": "every", "seconds": 7200}
    for bad in (
        dict(name="", brief="b", trigger_type="every", schedule="1h"),
        dict(name="n", brief="", trigger_type="every", schedule="1h"),
        dict(name="n", brief="b", trigger_type="nope", schedule="1h"),
        dict(name="n", brief="b", trigger_type="every", schedule="1s"),
        dict(name="n" * 81, brief="b", trigger_type="every", schedule="1h"),
        dict(name="n", brief="b", trigger_type="every", schedule="1h", expires="nope"),
    ):
        with pytest.raises(AutomationError):
            build_record_input(**bad)


# ---------------------------------------------------------------- web layer


@pytest.fixture
def shell(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    registry.update("content-creator", "enabled")
    host = ModuleHost(registry, client_factory=lambda command, **kw: None)
    runtime = AppRuntime(
        registry=registry,
        host=host,
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    runtime.automations = AutomationStore(tmp_path / "automations")
    runtime.automation_runner = AutomationRunner(
        runtime.automations,
        lambda brief: {"task": {"status": "completed"}},
        clock=lambda: NOW,
    )
    app = create_app(runtime, install_lifespan=False)
    with TestClient(app, base_url=BASE_URL) as client:
        yield SimpleNamespace(client=client, runtime=runtime, store=runtime.automations)


def _csrf(client: TestClient) -> str:
    token = client.cookies.get("solocorp_csrf")
    if not token:
        client.get("/automations")
        token = client.cookies.get("solocorp_csrf")
    return token or ""


def test_automations_page_renders_nav_and_form(shell):
    response = shell.client.get("/automations")
    assert response.status_code == 200
    assert "Automations" in response.text
    assert 'href="/automations"' in response.text
    assert "สร้าง automation" in response.text


def test_form_create_requires_csrf(shell):
    response = shell.client.post(
        "/api/automations",
        data={"name": "n", "brief": "b", "trigger_type": "every", "schedule": "1h"},
        follow_redirects=False,
    )
    assert response.status_code == 403
    assert shell.store.list() == []


def test_form_create_redirects_and_persists(shell):
    token = _csrf(shell.client)
    response = shell.client.post(
        "/api/automations",
        data={
            "csrf_token": token,
            "name": " สรุปเช้า ",
            "brief": "สรุปงานค้าง",
            "trigger_type": "cron",
            "schedule": "0 9 * * 1-5",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/automations"
    records = shell.store.list()
    assert len(records) == 1
    assert records[0]["name"] == "สรุปเช้า"
    assert records[0]["trigger"]["type"] == "cron"


def test_form_create_invalid_rerenders_with_error(shell):
    token = _csrf(shell.client)
    response = shell.client.post(
        "/api/automations",
        data={
            "csrf_token": token,
            "name": "n",
            "brief": "b",
            "trigger_type": "every",
            "schedule": "1s",
        },
    )
    assert response.status_code == 400
    assert "60 วินาที" in response.text
    assert shell.store.list() == []


def test_json_create_and_list(shell):
    token = _csrf(shell.client)
    created = shell.client.post(
        "/api/automations",
        json={
            "name": "api rule",
            "brief": "ทำงาน",
            "trigger_type": "every",
            "schedule": "30m",
        },
        headers={"X-CSRF-Token": token},
    )
    assert created.status_code == 201
    record = created.json()
    assert record["status"] == "active"

    listed = shell.client.get("/api/automations").json()
    assert listed["items"][0]["id"] == record["id"]
    assert listed["items"][0]["trigger_text"] == "ทุก 30m"
    assert listed["items"][0]["due_at"]

    bad = shell.client.post(
        "/api/automations",
        json={"name": "x", "brief": "b", "trigger_type": "every", "schedule": "0s"},
        headers={"X-CSRF-Token": token},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "AUTOMATION_INVALID"


def test_toggle_run_now_and_delete(shell):
    token = _csrf(shell.client)
    record = shell.store.create(
        name="n", brief="b", trigger={"type": "every", "seconds": 3600}
    )
    paused = shell.client.post(
        f"/api/automations/{record['id']}/toggle",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert paused.status_code == 303
    assert shell.store.get(record["id"])["status"] == "paused"

    shell.client.post(
        f"/api/automations/{record['id']}/toggle", data={"csrf_token": token}
    )
    assert shell.store.get(record["id"])["status"] == "active"

    shell.client.post(
        f"/api/automations/{record['id']}/run", data={"csrf_token": token}
    )
    assert shell.store.get(record["id"])["next_due_at"] == NOW.isoformat()

    shell.client.post(
        f"/api/automations/{record['id']}/delete", data={"csrf_token": token}
    )
    assert shell.store.list() == []


def test_run_now_never_executes_inside_the_request(shell):
    """The web request only queues; execution belongs to the runner."""
    executed: list[str] = []
    shell.runtime.automation_runner.execute_brief = lambda brief: (
        executed.append(brief) or {}
    )
    token = _csrf(shell.client)
    record = shell.store.create(
        name="n", brief="b", trigger={"type": "every", "seconds": 3600}
    )
    shell.client.post(
        f"/api/automations/{record['id']}/run", data={"csrf_token": token}
    )
    assert executed == []
    assert shell.runtime.automation_runner.due()


def test_run_forever_fires_due_rules_and_stops(tmp_path):
    """The lifespan loop is the scheduler: prove it executes and stops cleanly."""

    import asyncio

    from solocorp_app.automations import run_forever

    async def scenario() -> list[str]:
        store = _store(tmp_path)
        record = _every(store, seconds=60)
        store.update(record["id"], next_due_at=(NOW - timedelta(seconds=1)).isoformat())
        runner, calls = _runner(store)
        stop = asyncio.Event()
        task = asyncio.create_task(
            run_forever(runner, tick_seconds=0.1, stop_event=stop)
        )
        for _ in range(100):
            if calls:
                break
            await asyncio.sleep(0.05)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        return calls

    assert asyncio.run(scenario()) == ["ทำงาน"]

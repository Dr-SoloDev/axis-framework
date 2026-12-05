"""CAIO Phase 2B — guarded apply/revert/status and the worker consumer."""

from __future__ import annotations

import json
import os
import stat
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from axis_mcp.caio import override
from workers import llm_provider

NOW = datetime.now(timezone.utc)
TARGET = "openai/gpt-4.1-mini"  # first coding fallback in config/model-routing.json


def _payload(text: str) -> dict:
    return json.loads(text)


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    data = tmp_path / "data"
    bus = tmp_path / "bus"
    config = tmp_path / "config"
    for path in (data, bus, config):
        path.mkdir(parents=True)
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.setenv("SOLOCORP_BUS_DIR", str(bus))
    monkeypatch.setenv("SOLOCORP_CONFIG_DIR", str(config))
    monkeypatch.delenv("SOLOCORP_LLM_MODEL", raising=False)
    return {"root": tmp_path, "data": data, "bus": bus, "config": config}


def _lock(
    env, *, reason: str = "429", minutes: int = 10, model: str = "gpt-4o-mini"
) -> Path:
    path = env["bus"] / "system" / "llm_quota.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    until = int((NOW + timedelta(minutes=minutes)).timestamp() * 1000)
    path.write_text(
        json.dumps({"locked_until_ms": until, "reason": reason, "model": model}),
        encoding="utf-8",
    )
    return path


def _override_file(env) -> Path:
    return env["bus"] / "system" / "model-override.json"


def _write_override(env, document: dict) -> Path:
    path = _override_file(env)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _log(env) -> list[dict]:
    path = env["bus"] / "evidence" / "caio" / "route-switches.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def test_apply_with_lock_writes_0600_and_logs(env) -> None:
    _lock(env)

    data = _payload(
        override.caio_apply_route("coding", reason="primary 429", ttl_minutes=30)
    )

    assert data["status"] == "ok"
    assert data["applied"] is True
    assert data["model"] == TARGET
    assert data["task_kind"] == "coding"
    path = _override_file(env)
    assert path.is_file()
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["schema_version"] == 1
    assert document["model"] == TARGET
    assert document["provider"] == "openai"
    assert document["actor"] == "caio"
    assert document["evidence"]["lock"]["locked"] is True
    assert document["switched_at"] < document["expires_at"]
    assert document["previous"]["model"] is None
    entries = _log(env)
    assert entries[-1]["action"] == "apply"
    assert entries[-1]["to_model"] == TARGET
    assert entries[-1]["guard"] is None

    status = _payload(override.caio_route_status())
    assert status["active"] is True
    assert status["remaining_s"] > 0
    assert status["recent"][-1]["action"] == "apply"


def test_apply_without_lock_refuses(env) -> None:
    data = _payload(override.caio_apply_route("coding", reason="no lock"))

    assert data["status"] == "error"
    assert data["error"] == "LOCK_REQUIRED"
    assert not _override_file(env).exists()
    assert _log(env)[-1]["action"] == "refuse"
    assert _log(env)[-1]["guard"] == "LOCK_REQUIRED"


def test_force_requires_reason_then_applies(env) -> None:
    refused = _payload(override.caio_apply_route("coding", force=True))
    assert refused["error"] == "FORCE_REASON_REQUIRED"
    assert not _override_file(env).exists()

    forced = _payload(
        override.caio_apply_route("coding", reason="owner approved outage", force=True)
    )
    assert forced["status"] == "ok"
    assert forced["forced"] is True
    assert _override_file(env).is_file()


def test_model_outside_routing_config_refused(env) -> None:
    _lock(env)

    data = _payload(
        override.caio_apply_route("coding", reason="x", model="made-up/model")
    )

    assert data["status"] == "error"
    assert data["error"] == "MODEL_NOT_IN_CONFIG"
    assert not _override_file(env).exists()


def test_ttl_out_of_range_refused(env) -> None:
    _lock(env)

    assert (
        _payload(override.caio_apply_route("coding", ttl_minutes=0))["error"]
        == "INVALID_TTL"
    )
    assert (
        _payload(override.caio_apply_route("coding", ttl_minutes=181))["error"]
        == "INVALID_TTL"
    )


def test_fourth_apply_in_an_hour_refused(env) -> None:
    _lock(env)
    for _ in range(3):
        assert (
            _payload(override.caio_apply_route("coding", reason="429"))["status"]
            == "ok"
        )
        assert _payload(override.caio_revert_route("cycle"))["status"] == "ok"

    blocked = _payload(override.caio_apply_route("coding", reason="429 again"))

    assert blocked["status"] == "error"
    assert blocked["error"] == "THRASH_GUARD"
    assert blocked["recent_applies"] == 3
    assert not _override_file(env).exists()


def test_active_override_refuses_second_apply(env) -> None:
    _lock(env)
    assert _payload(override.caio_apply_route("coding", reason="429"))["status"] == "ok"

    second = _payload(override.caio_apply_route("coding", reason="429"))

    assert second["status"] == "error"
    assert second["error"] == "OVERRIDE_ACTIVE"
    assert second["active_model"] == TARGET


def test_revert_removes_file_and_logs(env) -> None:
    _lock(env)
    applied = _payload(override.caio_apply_route("coding", reason="429"))

    reverted = _payload(override.caio_revert_route("recovered"))

    assert reverted["status"] == "ok"
    assert reverted["from_model"] == applied["model"]
    assert reverted["to_model"] is None
    assert not _override_file(env).exists()
    entry = _log(env)[-1]
    assert entry["action"] == "revert"
    assert entry["from_model"] == applied["model"]
    assert _payload(override.caio_route_status())["active"] is False


def test_revert_restores_previous_override(env) -> None:
    previous = {
        "schema_version": 1,
        "model": "opencode/deepseek-v4.1-flash-free",
        "task_kind": "coding",
        "reason": "earlier",
        "switched_at": NOW.isoformat(),
        "expires_at": (NOW + timedelta(minutes=30)).isoformat(),
        "actor": "caio",
    }
    _write_override(
        env,
        {
            "schema_version": 1,
            "model": TARGET,
            "task_kind": "coding",
            "reason": "current",
            "previous": {"model": previous["model"], "override": previous},
            "switched_at": NOW.isoformat(),
            "expires_at": (NOW + timedelta(minutes=30)).isoformat(),
            "actor": "caio",
        },
    )

    data = _payload(override.caio_revert_route("back"))

    assert data["restored_previous"] is True
    assert (
        json.loads(_override_file(env).read_text(encoding="utf-8"))["model"]
        == previous["model"]
    )


def test_expired_override_ignored_removed_and_logged(env) -> None:
    _write_override(
        env,
        {
            "schema_version": 1,
            "model": "opencode/deepseek-v4.1-flash-free",
            "task_kind": "coding",
            "reason": "old",
            "switched_at": (NOW - timedelta(minutes=60)).isoformat(),
            "expires_at": (NOW - timedelta(minutes=30)).isoformat(),
            "actor": "caio",
        },
    )

    assert llm_provider.resolve_caio_override() is None
    assert not _override_file(env).exists()
    entry = _log(env)[-1]
    assert entry["action"] == "expire"
    assert entry["guard"] == "TTL_EXPIRED"


def test_consumer_precedence_and_model_allowlist(env, monkeypatch) -> None:
    _write_override(
        env,
        {
            "schema_version": 1,
            "model": "opencode/deepseek-v4.1-flash-free",
            "task_kind": "coding",
            "reason": "429",
            "switched_at": NOW.isoformat(),
            "expires_at": (NOW + timedelta(minutes=30)).isoformat(),
            "actor": "caio",
        },
    )

    assert llm_provider.resolve_caio_override("env-wins") is None
    document = llm_provider.resolve_caio_override()
    assert document is not None
    assert document["model"] == "opencode/deepseek-v4.1-flash-free"

    # routing-only model: not in MODEL_FALLBACKS but named by the policy
    _write_override(
        env,
        {
            "schema_version": 1,
            "model": "openai/gpt-4.1",
            "task_kind": "coding",
            "reason": "429",
            "switched_at": NOW.isoformat(),
            "expires_at": (NOW + timedelta(minutes=30)).isoformat(),
            "actor": "caio",
        },
    )
    assert llm_provider.resolve_caio_override() is not None

    # unknown model: ignored, never guessed
    _write_override(
        env,
        {
            "schema_version": 1,
            "model": "nobody/nothing",
            "task_kind": "coding",
            "reason": "429",
            "switched_at": NOW.isoformat(),
            "expires_at": (NOW + timedelta(minutes=30)).isoformat(),
            "actor": "caio",
        },
    )
    assert llm_provider.resolve_caio_override() is None


def test_override_tools_never_call_network(env, monkeypatch) -> None:
    _lock(env)
    calls = {"count": 0}

    def explode(*args, **kwargs):
        calls["count"] += 1
        raise AssertionError("override tools must not touch the network")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    assert _payload(override.caio_apply_route("coding", reason="429"))["status"] == "ok"
    assert _payload(override.caio_route_status())["status"] == "ok"
    assert _payload(override.caio_revert_route("done"))["status"] == "ok"
    assert calls["count"] == 0

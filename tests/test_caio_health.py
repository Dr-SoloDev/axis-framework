"""CAIO Phase 3a - AI health handoff (bus fact) and COO digest section."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from axis_mcp import coo
from axis_mcp.caio import tools


def _payload(text: str) -> dict:
    return json.loads(text)


def _iso(minutes_ago: float) -> str:
    moment = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    return moment.isoformat(timespec="seconds")


# ---------------------------------------------------------------- CAIO side
def test_publish_writes_fact(monkeypatch) -> None:
    calls = []

    def fake_bus(method, path, payload=None):
        calls.append((method, path, payload))
        return {"status": "ok", "key": tools.HEALTH_FACT_KEY,
                "version": 2, "updated_at": _iso(0)}

    monkeypatch.setattr(tools, "_bus_request", fake_bus)
    data = _payload(tools.caio_publish_health(ttl_minutes=15))
    assert data["status"] == "ok"
    assert data["ttl_minutes"] == 15
    assert data["dry_run"] is False
    method, path, payload = calls[0]
    assert (method, path) == ("POST", "/v1/facts")
    assert payload["key"] == tools.HEALTH_FACT_KEY
    assert payload["metadata"] == tools.HEALTH_FACT_METADATA
    assert payload["updated_by"] == "caio"
    snapshot = json.loads(payload["value"])
    for key in ("generated_at", "ttl_minutes", "provider", "quota", "override"):
        assert key in snapshot
    assert "credential" not in json.dumps(snapshot.get("provider")).replace(
        "credential_present", "").replace("credential_source", "")


def test_publish_dry_run_sends_nothing(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(tools, "_bus_request",
                        lambda *a, **k: calls.append(a) or {})
    data = _payload(tools.caio_publish_health(dry_run=True))
    assert data["dry_run"] is True
    assert data["key"] == tools.HEALTH_FACT_KEY
    assert calls == []


def test_publish_bus_down_is_reported(monkeypatch) -> None:
    monkeypatch.setattr(tools, "_bus_request", lambda *a, **k: {
        "status": "error", "error": "bus_unavailable", "message": "refused"})
    data = _payload(tools.caio_publish_health())
    assert data["status"] == "error"
    assert data["error"] == "bus_unavailable"
    assert "hint" in data


def test_publish_rejects_bad_ttl(monkeypatch) -> None:
    monkeypatch.setattr(tools, "_bus_request", lambda *a, **k: {})
    for bad in (0, 181, "x"):
        data = _payload(tools.caio_publish_health(ttl_minutes=bad))
        assert data["status"] == "error"
        assert data["error"] == "INVALID_TTL"


# ----------------------------------------------------------------- COO side
SNAPSHOT = {
    "generated_at": "2026-12-06T10:00:00+00:00",
    "ttl_minutes": 30,
    "provider": {"status": "configured", "credential_present": True},
    "quota": {"today": {"requests": 3}, "lock": {"locked": False}},
    "override": {"active": True, "model": "openai/gpt-4.1-mini", "remaining_s": 60},
    "overlap_risk": False,
}


def _digest(monkeypatch, fact_rows=None, error=None) -> dict:
    def fake_request(method, path, payload=None):
        if path.startswith("/v1/health"):
            return {"db": {"queue_pending": 0, "queue_failed": 0, "queue_dead": 0}}
        if path.startswith("/v1/handoff?"):
            return {"count": 0}
        if path.startswith("/v1/handoff/sla"):
            return {"overdue": 0, "oldest_age_hours": None, "sla_hours": 24}
        if path.startswith("/v1/facts"):
            if error:
                return error
            return {"count": len(fact_rows or []), "facts": fact_rows or []}
        return {}

    monkeypatch.setattr(coo, "_request", fake_request)
    return _payload(coo.coo_daily_digest())


def _fact(minutes_ago: float, value=None) -> dict:
    return {
        "key": "ai.health.snapshot",
        "value": json.dumps(value or SNAPSHOT, ensure_ascii=False),
        "updated_at": _iso(minutes_ago),
    }


def test_digest_shows_fresh_ai_health(monkeypatch) -> None:
    data = _digest(monkeypatch, fact_rows=[_fact(5)])
    assert data["status"] == "ok"
    health = data["ai_health"]
    assert health["status"] == "ok"
    assert health["age_minutes"] <= 30
    assert health["override"]["model"] == "openai/gpt-4.1-mini"
    assert data["queue"] == {"pending": 0, "failed": 0, "dead": 0}


def test_digest_without_fact(monkeypatch) -> None:
    data = _digest(monkeypatch, fact_rows=[])
    assert data["status"] == "ok"
    assert data["ai_health"]["status"] == "no_data"


def test_digest_ignores_stale_fact(monkeypatch) -> None:
    data = _digest(monkeypatch, fact_rows=[_fact(45)])
    assert data["ai_health"]["status"] == "stale"
    assert data["ai_health"]["ttl_minutes"] == 30


def test_digest_bus_error_does_not_break_digest(monkeypatch) -> None:
    data = _digest(monkeypatch, error={"status": "error", "error": "bus_unavailable"})
    assert data["ai_health"]["status"] == "unavailable"
    assert data["status"] == "ok"

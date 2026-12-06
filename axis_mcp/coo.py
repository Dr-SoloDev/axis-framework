"""COO MCP server — the L3 gatekeeper's control-layer tools.

The COO owns the handoff rules; **busd enforces them** (decision B1b,
2026-11-30). This server therefore holds no state and carries no artifact
bytes: every tool is a small call to the bus, so a COO outage cannot stop
cross-department work and the COO never becomes the data path.

Tools (see ``docs/certification/D1-coo-mcp.md``):

* ``coo_bus_policy``      — the rules currently enforced
* ``coo_daily_digest``    — queue + pending handoffs + overdue (read-only)
* ``coo_dispatch_handoff``— validate and deliver a handoff
* ``coo_inbox``           — handoffs addressed to a department
* ``coo_ack``             — accept / reject / close a handoff
* ``coo_sla_report``      — age of unacknowledged handoffs
* ``coo_escalate``        — raise an overdue handoff to the CEO

Run standalone: ``python -m axis_mcp.coo``
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from mcp.server.mcpserver import MCPServer

from .bus_store import as_json
from .runtime_freshness import freshness

DEFAULT_BUS_URL = "http://127.0.0.1:8099"

mcp = MCPServer(
    "coo",
    instructions=(
        "SoloCorp COO (กิจ) — L3 gatekeeper on the Control Layer. Owns daily "
        "ops, workflow verification and handoff governance. It never reads "
        "artifact bytes, never approves budget/legal/publish/certification, and "
        "never overrides a safety block. Handoff rules are enforced by busd, so "
        "this server can be down without stopping work."
    ),
)


def _bus_url() -> str:
    return os.environ.get("SOLOCORP_BUS_URL", DEFAULT_BUS_URL).rstrip("/")


def _api_key() -> str:
    # Operator env wins; otherwise the per-install generated key is used. No
    # credential is compiled into the server (see solocorp_secrets).
    from solocorp_secrets import admin_key

    return os.environ.get("SOLOCORP_API_KEY") or admin_key()


def _request(
    method: str, path: str, payload: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Call busd. Injected in tests; never raises for an HTTP/network error."""

    url = f"{_bus_url()}{path}"
    data = (
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None
    )
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("X-API-Key", _api_key())
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310 (loopback only)
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(detail)
        except json.JSONDecodeError:
            parsed = {"raw": detail[:500]}
        return {"status": "error", "http_status": exc.code, **parsed}
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        return {
            "status": "error",
            "error": "bus_unavailable",
            "message": f"{type(exc).__name__}: {exc}",
            "bus_url": _bus_url(),
        }


def _fail(reason: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": reason, "message": message, **extra})


@mcp.tool()
def coo_bus_policy() -> str:
    """Show the handoff rules busd is enforcing (departments, SLA, limits)."""

    result = _request("GET", "/v1/handoff/policy")
    return as_json(
        {
            "status": "ok" if "error" not in result else "error",
            "runtime": freshness(),
            **result,
        }
    )


AI_HEALTH_FACT = "ai.health.snapshot"
AI_HEALTH_DEFAULT_TTL_MINUTES = 30


def _age_minutes(value: Any) -> float | None:
    """Age of an ISO timestamp in minutes, or None when it cannot be parsed."""

    text = str(value or "").strip()
    if not text:
        return None
    try:
        from datetime import datetime, timezone

        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return max(
            0.0,
            (datetime.now(timezone.utc) - moment).total_seconds() / 60.0,
        )
    except ValueError:
        return None


def _ai_health() -> dict[str, Any]:
    """Latest CAIO snapshot. Fail-open: the digest never depends on CAIO."""

    result = _request(
        "GET", f"/v1/facts?prefix={urllib.parse.quote(AI_HEALTH_FACT)}&limit=1"
    )
    if result.get("error") or result.get("status") == "error":
        return {
            "status": "unavailable",
            "message": result.get("message") or result.get("error") or "bus error",
        }
    rows = result.get("facts") or []
    if not rows:
        return {"status": "no_data", "message": "no CAIO snapshot yet"}
    row = rows[0]
    value = row.get("value")
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return {"status": "invalid", "message": "snapshot is not JSON"}
    if not isinstance(value, dict):
        return {"status": "invalid", "message": "snapshot has no object"}
    age = _age_minutes(row.get("updated_at"))
    ttl = int(value.get("ttl_minutes") or AI_HEALTH_DEFAULT_TTL_MINUTES)
    if age is None or age > ttl:
        return {
            "status": "stale",
            "age_minutes": None if age is None else round(age, 1),
            "ttl_minutes": ttl,
        }
    return {
        "status": "ok",
        "age_minutes": round(age, 1),
        "ttl_minutes": ttl,
        "provider": value.get("provider"),
        "quota": value.get("quota"),
        "override": value.get("override"),
        "overlap_risk": value.get("overlap_risk"),
    }


@mcp.tool()
def coo_daily_digest() -> str:
    """Daily ops snapshot: queue, pending handoffs, overdue, dead letters."""

    health = _request("GET", "/v1/health")
    if health.get("error"):
        return as_json(health)
    pending = _request("GET", "/v1/handoff?status=pending&limit=200")
    sla = _request("GET", "/v1/handoff/sla/report")

    queue = health.get("db", {})
    digest = {
        "status": "ok",
        "department": "coo",
        "runtime": freshness(),
        "queue": {
            "pending": queue.get("queue_pending"),
            "failed": queue.get("queue_failed"),
            "dead": queue.get("queue_dead"),
        },
        "handoffs": {
            "pending": pending.get("count", 0),
            "overdue": sla.get("overdue", 0),
            "oldest_age_hours": sla.get("oldest_age_hours"),
            "sla_hours": sla.get("sla_hours"),
        },
        "needs_attention": bool(
            queue.get("queue_failed") or queue.get("queue_dead") or sla.get("overdue")
        ),
        "ai_health": _ai_health(),
    }
    return as_json(digest)


@mcp.tool()
def coo_dispatch_handoff(
    from_dept: str,
    to_dept: str,
    work_item: str,
    artifacts: list[str] | None = None,
    deadline: str | None = None,
    priority: str = "P2",
    trace_id: str | None = None,
    note: str = "",
) -> str:
    """Send a handoff to another operational department (paths, not payloads)."""

    body = {
        "from_dept": from_dept,
        "to_dept": to_dept,
        "work_item": work_item,
        "artifacts": artifacts or [],
        "deadline": deadline,
        "priority": priority,
        "trace_id": trace_id,
        "note": note,
    }
    result = _request("POST", "/v1/handoff", body)
    if result.get("error") or result.get("http_status"):
        return as_json(result)
    return as_json({"status": "ok", "handoff": result})


@mcp.tool()
def coo_inbox(dept: str, status: str | None = None) -> str:
    """Handoffs addressed to a department (newest first)."""

    query = f"/v1/handoff?dept={urllib.parse.quote(dept)}"
    if status:
        query += f"&status={urllib.parse.quote(status)}"
    result = _request("GET", query)
    return as_json({"status": "ok" if "error" not in result else "error", **result})


@mcp.tool()
def coo_ack(
    handoff_id: str, status: str = "accepted", note: str = "", agent_id: str = ""
) -> str:
    """Acknowledge a handoff: accepted | rejected | done."""

    result = _request(
        "POST",
        f"/v1/handoff/{urllib.parse.quote(handoff_id)}/ack",
        {"status": status, "note": note, "agent_id": agent_id},
    )
    if result.get("error") or result.get("http_status"):
        return as_json(result)
    return as_json({"status": "ok", "handoff": result})


@mcp.tool()
def coo_sla_report() -> str:
    """Pending handoffs with age, overdue flag, riskiest first."""

    result = _request("GET", "/v1/handoff/sla/report")
    return as_json({"status": "ok" if "error" not in result else "error", **result})


@mcp.tool()
def coo_escalate(handoff_id: str, reason: str, severity: str = "warning") -> str:
    """Raise one handoff to the CEO with a reason (never decides the work)."""

    handoff = _request("GET", f"/v1/handoff/{urllib.parse.quote(handoff_id)}")
    if handoff.get("error") or handoff.get("http_status"):
        return as_json(handoff)
    title = f"Handoff overdue: {handoff.get('from_dept')} → {handoff.get('to_dept')} ({handoff_id})"
    detail = (
        f"reason: {reason}\n"
        f"work_item: {handoff.get('work_item')}\n"
        f"status: {handoff.get('status')} · age_hours: {handoff.get('age_hours')} "
        f"· deadline: {handoff.get('deadline')}\n"
        f"artifacts: {', '.join(handoff.get('artifacts') or []) or '(none)'}"
    )
    result = _request(
        "POST",
        "/v1/escalations",
        {"source": "coo", "title": title, "detail": detail, "severity": severity},
    )
    if result.get("error") or result.get("http_status"):
        return as_json(result)
    return as_json({"status": "ok", "handoff_id": handoff_id, "escalation": result})


if __name__ == "__main__":
    mcp.run()

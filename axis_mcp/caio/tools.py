"""CAIO Phase 2 tools — read-only model routing, quota and audit.

Standalone by design: this package reads files under the CAIO paths and never
imports ``solocorp_app``, another department MCP, or a model provider SDK.
Every tool is advisory: ``applied=false`` and no model is switched here.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .. import paths
from ..bus_store import as_json
from ..runtime_freshness import freshness

MCP_VERSION = "0.1.0"
PHASE = "2B — Apply (workers only)"
HEAD = "คิว (Q)"
DEFAULT_PROVIDER = "unconfigured"
DEFAULT_API_KEY_REF = "SOLOCORP_PROVIDER_API_KEY"
PROBE_TIMEOUT_S = 5.0
MAX_DAYS = 366

TOOL_NAMES = (
    "caio_department_info",
    "caio_route_optimal_model",
    "caio_model_quota",
    "caio_audit_token_usage",
    "caio_provider_health",
    "caio_apply_route",
    "caio_revert_route",
    "caio_route_status",
    "caio_publish_health",
)


class CaioError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": code, "message": message, **extra})


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise CaioError("missing_data", f"{path.name} does not exist at {path}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise CaioError("invalid_data", f"{path.name}: {type(exc).__name__}") from exc
    if not isinstance(document, dict):
        raise CaioError("invalid_data", f"{path.name} must be a JSON object")
    return document


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _routing_path() -> Path:
    override = paths.config_dir() / "model-routing.json"
    if override.is_file():
        return override
    return paths.asset_path("config/model-routing.json")


def _prices_path() -> Path:
    return paths.asset_path("config/model-prices.json")


def _load_routes() -> tuple[dict[str, Any], Path]:
    path = _routing_path()
    document = _read_json(path)
    routes = document.get("routes")
    if not isinstance(routes, dict) or not routes:
        raise CaioError(
            "invalid_data", "model-routing.json: routes must be a non-empty object"
        )
    clean: dict[str, Any] = {}
    for name, route in routes.items():
        if not isinstance(route, dict):
            raise CaioError("invalid_data", f"route {name} must be an object")
        primary = route.get("primary")
        fallbacks = route.get("fallbacks") or []
        if not isinstance(primary, str) or not primary.strip():
            raise CaioError(
                "invalid_data", f"route {name}.primary must be a single model or null"
            )
        if not isinstance(fallbacks, list) or not all(
            isinstance(item, str) and item.strip() for item in fallbacks
        ):
            raise CaioError(
                "invalid_data", f"route {name}.fallbacks must be a list of models"
            )
        clean[str(name).strip().lower()] = {
            "primary": primary.strip() if isinstance(primary, str) else None,
            "fallbacks": [item.strip() for item in fallbacks],
            "reason": str(route.get("reason") or ""),
        }
    return clean, path


def _infer_task_kind(brief: str) -> str:
    text = str(brief or "").lower()
    if any(
        word in text
        for word in ("code", "python", "sql", "docker", "bug", "เขียนโปรแกรม")
    ):
        return "coding"
    if any(word in text for word in ("วิเคราะห์", "เหตุผล", "วางแผน", "reason", "logic")):
        return "reasoning"
    if any(word in text for word in ("แปล", "ภาษาไทย", "thai")):
        return "thai"
    if any(word in text for word in ("สรุป", "summary", "สรุปความ")):
        return "summary"
    return ""


def caio_department_info() -> str:
    """CAIO identity/status: phase, version, and which data sources are readable."""

    sources = {
        "model_routing": _source(_routing_path()),
        "model_prices": _source(_prices_path()),
        "quota": _source(paths.bus_dir() / "system" / "llm_quota.json"),
        "token_ledger": _source(paths.bus_dir() / "system" / "token-ledger.jsonl"),
        "app_usage": _source(paths.central_bus_dir() / "content" / "llm-usage.jsonl"),
        "provider_config": _source(paths.config_dir() / "provider.json"),
    }
    return as_json(
        {
            "status": "ok",
            "department": "caio",
            "name": "CAIO",
            "head": HEAD,
            "role": "Chief AI Officer",
            "phase": PHASE,
            "mcp": "caio",
            "mcp_version": MCP_VERSION,
            "standalone": True,
            "planned": True,
            "registered": False,
            "applies_model_changes": True,
            "applies_scope": "workers/loop_runner only (never app provider.json)",
            "tools": list(TOOL_NAMES),
            "sources": sources,
            "runtime": freshness(),
            "requires_human_review": True,
        }
    )


def _source(path: Path) -> dict[str, Any]:
    return {"path": str(path), "available": path.is_file()}


def caio_route_optimal_model(task_kind: str = "", brief: str = "") -> str:
    """Recommend a primary model and fallbacks from policy (never switches)."""

    try:
        routes, path = _load_routes()
    except CaioError as exc:
        return _error(exc.code, exc.message)

    requested = str(task_kind or "").strip().lower()
    kind = requested or _infer_task_kind(brief)
    if kind not in routes:
        return as_json(
            {
                "status": "unknown",
                "task_kind": kind or requested,
                "supported": sorted(routes),
                "applied": False,
                "policy_source": str(path),
                "note": "ไม่พบ task kind ใน policy — ไม่เดาโมเดล",
            }
        )
    route = routes[kind]
    if route["primary"] is None:
        return as_json(
            {
                "status": "unknown",
                "task_kind": kind,
                "supported": sorted(routes),
                "applied": False,
                "policy_source": str(path),
                "note": "route นี้ยังไม่มีโมเดลจริง — ไม่เดา",
            }
        )
    return as_json(
        {
            "status": "ok",
            "task_kind": kind,
            "primary": route["primary"],
            "fallbacks": route["fallbacks"],
            "reason": route["reason"],
            "applied": False,
            "policy_source": str(path),
            "note": "คำแนะนำเท่านั้น — CAIO ไม่สลับโมเดลให้",
        }
    )


LEDGER_SOURCE = "token-ledger"
APP_SOURCE = "app-usage"
DEDUP_RULE = "session_id + timestamp + model + tokens"


def _usage_sources() -> tuple[
    dict[str, list[dict[str, Any]]], dict[str, int], list[str]
]:
    """Load each usage source independently. Never sum across sources here."""

    ledger = paths.bus_dir() / "system" / "token-ledger.jsonl"
    app_usage = paths.central_bus_dir() / "content" / "llm-usage.jsonl"
    source_paths = [str(ledger), str(app_usage)]
    sources: dict[str, list[dict[str, Any]]] = {}
    bad: dict[str, int] = {}
    if ledger.is_file():
        raw, bad_lines = _read_jsonl(ledger)
        sources[LEDGER_SOURCE] = [_ledger_row(row) for row in raw]
        bad[LEDGER_SOURCE] = bad_lines
    if app_usage.is_file():
        prices = _load_prices()
        raw, bad_lines = _read_jsonl(app_usage)
        sources[APP_SOURCE] = [_app_usage_row(row, prices) for row in raw]
        bad[APP_SOURCE] = bad_lines
    return sources, bad, source_paths


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    rows: list[dict[str, Any]] = []
    bad = 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return [], 1
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            document = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(document, dict):
            rows.append(document)
        else:
            bad += 1
    return rows, bad


def _load_prices() -> dict[str, Any]:
    try:
        document = json.loads(_prices_path().read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return document if isinstance(document, dict) else {}


def _price(provider: str, model: str, table: dict[str, Any]) -> dict[str, Any] | None:
    models = table.get("models")
    if not isinstance(models, dict):
        return None
    for key in (f"{provider}/{model}", model, f"{provider.lower()}/{model.lower()}"):
        entry = models.get(key)
        if isinstance(entry, dict):
            return entry
    return None


def _actual_cost(row: dict[str, Any]) -> tuple[float | None, str | None]:
    usage = row.get("usage") if isinstance(row.get("usage"), dict) else {}
    for value, basis in (
        (row.get("cost_usd"), "actual"),
        (usage.get("cost_usd"), "actual"),
        (row.get("cost"), "actual"),
        (usage.get("cost"), "actual"),
        (row.get("estimated_usd"), "estimated"),
        (
            (row.get("estimate") or {}).get("estimated_usd")
            if isinstance(row.get("estimate"), dict)
            else None,
            "estimated",
        ),
    ):
        number = _float(value)
        if number is not None:
            return round(number, 6), basis
    return None, None


def _app_usage_row(row: dict[str, Any], prices: dict[str, Any]) -> dict[str, Any]:
    usage = row.get("usage") if isinstance(row.get("usage"), dict) else {}
    provider = str(row.get("provider") or "")
    model = str(row.get("model") or "")
    input_tokens = _int(usage.get("prompt_tokens") or usage.get("input"))
    output_tokens = _int(usage.get("completion_tokens") or usage.get("output"))
    cost, basis = _actual_cost(row)
    if cost is None and provider and model:
        price = _price(provider, model, prices)
        if price is not None:
            cost = round(
                input_tokens / 1_000_000 * float(price.get("input_per_mtok") or 0)
                + output_tokens / 1_000_000 * float(price.get("output_per_mtok") or 0),
                6,
            )
            basis = "priced"
    return {
        "ts": _parse_ts(row.get("timestamp") or row.get("ts")),
        "session_id": str(row.get("session_id") or row.get("session") or "") or None,
        "agent": "app",
        "provider": provider or None,
        "model": model or "unknown",
        "requests": 1,
        "input": input_tokens,
        "output": output_tokens,
        "cost": cost,
        "cost_known": cost is not None,
        "cost_basis": basis,
        "ok": row.get("ok") is not False,
    }


def _ledger_row(row: dict[str, Any]) -> dict[str, Any]:
    cost = _float(row.get("cost"))
    return {
        "ts": _parse_ts(row.get("ts") or row.get("timestamp")),
        "session_id": str(row.get("session_id") or row.get("session") or "") or None,
        "agent": str(row.get("agent") or "unknown"),
        "provider": str(row.get("provider") or "") or None,
        "model": str(row.get("model") or "unknown"),
        "requests": _int(row.get("requests") or 1),
        "input": _int(row.get("input")),
        "output": _int(row.get("output")),
        "reasoning": _int(row.get("reasoning")),
        "cache_read": _int(row.get("cache_read")),
        "cache_write": _int(row.get("cache_write")),
        "cost": cost,
        "cost_known": cost is not None,
        "cost_basis": "ledger" if cost is not None else None,
        "ok": row.get("ok") is not False,
    }


def _row_tokens(row: dict[str, Any]) -> int:
    return sum(
        _int(row.get(key))
        for key in ("input", "output", "reasoning", "cache_read", "cache_write")
    )


def _model_key(value: Any) -> str:
    """Compare "openai/gpt-4o-mini" and "gpt-4o-mini" as the same model."""

    return str(value or "").strip().lower().rsplit("/", 1)[-1]


def _is_today(row: dict[str, Any], day: Any) -> bool:
    moment = row.get("ts")
    return isinstance(moment, datetime) and moment.date() == day


def _event_key(row: dict[str, Any]) -> tuple[str, str, str, int, int] | None:
    """Trusted identity for cross-source dedupe; None when unprovable."""

    session = row.get("session_id")
    moment = row.get("ts")
    if not isinstance(session, str) or not session.strip():
        return None
    if not isinstance(moment, datetime):
        return None
    return (
        session.strip(),
        moment.astimezone(timezone.utc).isoformat(timespec="microseconds"),
        _model_key(row.get("model")),
        _row_tokens(row),
        int(row.get("requests") or 0),
    )


def _merge_usage(
    rows_by_source: dict[str, list[dict[str, Any]]],
    aggregate: Any = None,
) -> dict[str, Any]:
    """Sum sources only when dedupe is provable; otherwise report the risk."""

    aggregate = aggregate or _agg
    active = [name for name in rows_by_source if rows_by_source[name]]
    if not active:
        return {
            "combined": aggregate([]),
            "deduped": True,
            "overlap_risk": False,
            "duplicates_removed": 0,
            "reason": "no entries in window",
        }
    if len(active) == 1:
        return {
            "combined": aggregate(rows_by_source[active[0]]),
            "deduped": True,
            "overlap_risk": False,
            "duplicates_removed": 0,
            "reason": f"single source in window: {active[0]}",
        }
    events = [row for name in active for row in rows_by_source[name]]
    if any(_event_key(row) is None for row in events):
        return {
            "combined": None,
            "deduped": False,
            "overlap_risk": True,
            "duplicates_removed": 0,
            "reason": (
                "cannot prove non-overlap: at least one entry lacks "
                "session_id/timestamp — sources reported separately"
            ),
        }
    seen: set[tuple] = set()
    merged: list[dict[str, Any]] = []
    duplicates = 0
    for row in events:
        key = _event_key(row)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        merged.append(row)
    return {
        "combined": aggregate(merged),
        "deduped": True,
        "overlap_risk": False,
        "duplicates_removed": duplicates,
        "reason": f"deduped by {DEDUP_RULE}",
    }


def _in_window(row: dict[str, Any], cutoff: datetime) -> bool:
    moment = row.get("ts")
    return isinstance(moment, datetime) and moment >= cutoff


def _agg(rows: list[dict[str, Any]]) -> dict[str, Any]:
    requests = sum(row["requests"] for row in rows)
    tokens = sum(_row_tokens(row) for row in rows)
    known = [row["cost"] for row in rows if row["cost_known"]]
    unknown = sum(1 for row in rows if not row["cost_known"])
    return {
        "requests": requests,
        "tokens": tokens,
        "total_cost_usd": None if unknown and not known else round(sum(known), 6),
        "cost_complete": unknown == 0,
        "unknown_cost_entries": unknown,
    }


def _finish(items: dict[str, dict[str, Any]], key: str) -> list[dict[str, Any]]:
    out = []
    for item in items.values():
        costs = item.pop("costs")
        item["cost_usd"] = round(sum(costs), 6) if costs else None
        out.append(item)
    return sorted(out, key=lambda item: item[key], reverse=True)


def _detail(rows: list[dict[str, Any]]) -> dict[str, Any]:
    totals = _agg(rows)
    by_model: dict[str, dict[str, Any]] = {}
    by_agent: dict[str, dict[str, Any]] = {}
    for row in rows:
        model = str(row.get("model") or "unknown")
        agent = str(row.get("agent") or "unknown")
        bucket = by_model.setdefault(
            model, {"model": model, "requests": 0, "tokens": 0, "costs": []}
        )
        bucket["requests"] += row["requests"]
        bucket["tokens"] += _row_tokens(row)
        if row["cost_known"]:
            bucket["costs"].append(row["cost"])
        agent_bucket = by_agent.setdefault(
            agent, {"agent": agent, "requests": 0, "tokens": 0, "costs": []}
        )
        agent_bucket["requests"] += row["requests"]
        agent_bucket["tokens"] += _row_tokens(row)
        if row["cost_known"]:
            agent_bucket["costs"].append(row["cost"])
    return {
        **totals,
        "entries": len(rows),
        "by_model": _finish(by_model, "tokens"),
        "by_agent": _finish(by_agent, "tokens"),
    }


def caio_model_quota(model: str = "") -> str:
    """Usage and lock state for a model; never invents a limit or price.

    Each source is reported separately under ``by_source``. ``usage`` is the
    combined view and is ``null`` whenever overlap cannot be ruled out (an
    entry without ``session_id``/timestamp), with ``overlap_risk: true``.
    """

    sources, bad_lines, source_paths = _usage_sources()
    if not sources:
        return _error(
            "missing_data",
            f"no usage source: {source_paths[0]} or {source_paths[1]}",
            paths=source_paths,
        )

    now = datetime.now(timezone.utc)
    today = now.date()
    week_cutoff = now - timedelta(days=7)
    selected = _model_key(model)

    filtered = {
        name: [
            row
            for row in rows
            if not selected or _model_key(row.get("model")) == selected
        ]
        for name, rows in sources.items()
    }
    by_source: dict[str, Any] = {}
    for name, rows in filtered.items():
        by_source[name] = {
            "today": _agg([row for row in rows if _is_today(row, today)]),
            "last_7_days": _agg([row for row in rows if _in_window(row, week_cutoff)]),
            "bad_lines": bad_lines.get(name, 0),
        }

    today_merge = _merge_usage(
        {
            name: [row for row in rows if _is_today(row, today)]
            for name, rows in filtered.items()
        }
    )
    week_merge = _merge_usage(
        {
            name: [row for row in rows if _in_window(row, week_cutoff)]
            for name, rows in filtered.items()
        }
    )

    lock = _quota_lock()
    limits = {
        "requests": _env_int("SOLOCORP_LLM_DAILY_REQUESTS"),
        "output_tokens": _env_int("SOLOCORP_LLM_DAILY_OUTPUT_TOKENS"),
        "cost_usd": _env_float("SOLOCORP_LLM_DAILY_COST_USD"),
    }
    configured = {key: value for key, value in limits.items() if value is not None}
    return as_json(
        {
            "status": "ok",
            "model": selected or None,
            "sources": list(sources),
            "source_paths": source_paths,
            "dedup_rule": DEDUP_RULE,
            "by_source": by_source,
            "usage": {
                "today": today_merge["combined"],
                "last_7_days": week_merge["combined"],
            },
            "dedupe": {
                "today": {
                    key: today_merge[key]
                    for key in (
                        "deduped",
                        "overlap_risk",
                        "duplicates_removed",
                        "reason",
                    )
                },
                "last_7_days": {
                    key: week_merge[key]
                    for key in (
                        "deduped",
                        "overlap_risk",
                        "duplicates_removed",
                        "reason",
                    )
                },
            },
            "overlap_risk": bool(
                today_merge["overlap_risk"] or week_merge["overlap_risk"]
            ),
            "limits": configured or None,
            "limits_source": "env" if configured else "unset",
            "lock": lock,
            "runtime": freshness(),
        }
    )


def _env_int(name: str) -> int | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _env_float(name: str) -> float | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _quota_lock() -> dict[str, Any]:
    path = paths.bus_dir() / "system" / "llm_quota.json"
    empty = {
        "locked": False,
        "until": "",
        "remaining_s": 0,
        "reason": "",
        "model": "",
        "path": str(path),
    }
    if not path.is_file():
        return empty
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        until = int(document.get("locked_until_ms") or 0)
    except (OSError, ValueError, TypeError):
        return empty
    now_ms = int(time.time() * 1000)
    if until <= now_ms:
        return empty
    return {
        "locked": True,
        "until": datetime.fromtimestamp(until / 1000, tz=timezone.utc).isoformat(
            timespec="seconds"
        ),
        "remaining_s": int((until - now_ms) / 1000),
        "reason": str(document.get("reason") or "quota"),
        "model": str(document.get("model") or ""),
        "path": str(path),
    }


def caio_audit_token_usage(days: int = 7) -> str:
    """Aggregate token/cost usage per source plus a deduped combined view."""

    try:
        days = max(1, min(int(days), MAX_DAYS))
    except (TypeError, ValueError):
        days = 7
    sources, bad_lines, source_paths = _usage_sources()
    if not sources:
        return _error(
            "missing_data",
            f"no usage source: {source_paths[0]} or {source_paths[1]}",
            paths=source_paths,
        )

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    windowed = {
        name: [row for row in rows if _in_window(row, cutoff)]
        for name, rows in sources.items()
    }
    by_source = {
        name: {**_detail(rows), "bad_lines": bad_lines.get(name, 0)}
        for name, rows in windowed.items()
    }
    merge = _merge_usage(windowed, aggregate=_detail)
    return as_json(
        {
            "status": "ok",
            "days": days,
            "sources": list(sources),
            "source_paths": source_paths,
            "dedup_rule": DEDUP_RULE,
            "by_source": by_source,
            "combined": merge["combined"],
            "deduped": merge["deduped"],
            "overlap_risk": merge["overlap_risk"],
            "duplicates_removed": merge["duplicates_removed"],
            "dedupe_reason": merge["reason"],
            "runtime": freshness(),
        }
    )


def _provider_config() -> tuple[dict[str, Any] | None, list[str]]:
    path = paths.config_dir() / "provider.json"
    if not path.is_file():
        return None, []
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, [f"provider.json: {type(exc).__name__}"]
    if not isinstance(document, dict):
        return None, ["provider.json root must be an object"]
    provider = document.get("provider")
    model = document.get("model")
    if not isinstance(provider, str) or not provider.strip():
        return None, ["provider.json: provider must be a string"]
    if not isinstance(model, str) or not model.strip():
        return None, ["provider.json: model must be a string"]
    return document, []


def _credential(api_key_ref: str) -> tuple[str | None, str | None]:
    env = os.environ.get(api_key_ref, "").strip()
    if env:
        return env, "env"
    path = paths.config_dir() / "provider.credentials.json"
    if not path.is_file():
        return None, None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None, None
    if isinstance(document, dict):
        value = document.get(api_key_ref)
        if isinstance(value, str) and value.strip():
            return value.strip(), "file"
    return None, None


def caio_provider_health(provider: str = "", probe: bool = False) -> str:
    """Provider config/credential state; optional network probe (explicit)."""

    document, errors = _provider_config()
    if errors:
        return _error("invalid_data", "; ".join(errors), network_called=False)
    if document is None:
        return as_json(
            {
                "status": "unconfigured",
                "requested_provider": provider or None,
                "network_called": False,
                "probe_requested": bool(probe),
                "reason": "provider.json does not exist",
            }
        )
    configured_provider = str(document.get("provider") or "")
    model = str(document.get("model") or "")
    base_url = str(document.get("base_url") or "").rstrip("/")
    api_key_ref = str(document.get("api_key_ref") or DEFAULT_API_KEY_REF)
    credential, credential_source = _credential(api_key_ref)
    requested = str(provider or "").strip().lower()
    if requested and requested != configured_provider.lower():
        return as_json(
            {
                "status": "not_configured",
                "requested_provider": provider,
                "configured_provider": configured_provider,
                "model": model,
                "network_called": False,
                "probe_requested": bool(probe),
            }
        )
    state = "configured" if credential else "unconfigured"
    result: dict[str, Any] = {
        "status": state,
        "provider": configured_provider,
        "model": model,
        "base_url": base_url or None,
        "credential_present": credential is not None,
        "credential_source": credential_source,
        "network_called": False,
        "probe_requested": bool(probe),
    }
    if not probe:
        return as_json(result)
    if credential is None:
        result["probe"] = "skipped"
        result["reason"] = "credential missing — probe not attempted"
        return as_json(result)
    if not base_url:
        result["probe"] = "skipped"
        result["reason"] = "base_url missing — probe not attempted"
        return as_json(result)

    url = base_url + "/models"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {credential}",
            "Accept": "application/json",
            "User-Agent": "solocorp-caio/0.1",
        },
        method="GET",
    )
    started = time.perf_counter()
    result["network_called"] = True
    result["probe_url"] = url
    try:
        with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT_S) as response:
            status = int(getattr(response, "status", 200))
            response.read(1024)
        result["ok"] = 200 <= status < 300
        result["http_status"] = status
    except urllib.error.HTTPError as exc:
        result["ok"] = False
        result["http_status"] = int(exc.code)
        result["error"] = f"HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        result["ok"] = False
        result["error"] = f"{type(exc).__name__}: {exc}"[:300]
    result["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return as_json(result)

# ------------------------------------------------------------- bus handoff
# Phase 3a: CAIO writes an AI-health snapshot to the Central Bus facts store
# and COO reads it in the daily digest. The handoff goes through the bus HTTP
# API (a platform service), never through files written by hand.

DEFAULT_BUS_URL = "http://127.0.0.1:8099"
BUS_TIMEOUT_S = 5.0
HEALTH_FACT_KEY = "ai.health.snapshot"
HEALTH_FACT_METADATA = {"workstream": "SOLOCORP-CORE", "sensitivity": "INT"}
MIN_PUBLISH_TTL_MINUTES = 1
MAX_PUBLISH_TTL_MINUTES = 180


def _bus_url() -> str:
    return os.environ.get("SOLOCORP_BUS_URL", DEFAULT_BUS_URL).rstrip("/")


def _bus_key() -> str:
    # Operator env wins; otherwise the per-install generated key. No
    # credential is compiled into this server (see solocorp_secrets).
    from solocorp_secrets import admin_key

    return os.environ.get("SOLOCORP_API_KEY") or admin_key()


def _bus_request(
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
    request.add_header("X-API-Key", _bus_key())
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=BUS_TIMEOUT_S) as response:  # noqa: S310 (loopback only)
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


def _health_snapshot(ttl_minutes: int) -> dict[str, Any]:
    """Compact AI-health payload for the bus fact (no credential values)."""

    quota = json.loads(caio_model_quota())
    provider = json.loads(caio_provider_health())
    from .override import caio_route_status

    route = json.loads(caio_route_status())
    document = route.get("override") or {}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ttl_minutes": ttl_minutes,
        "provider": {
            key: provider.get(key)
            for key in (
                "status",
                "credential_present",
                "credential_source",
                "network_called",
            )
        },
        "quota": {
            "today": (quota.get("usage") or {}).get("today"),
            "lock": quota.get("lock"),
            "limits": quota.get("limits"),
            "limits_source": quota.get("limits_source"),
        },
        "override": {
            "active": bool(route.get("active")),
            "model": document.get("model"),
            "remaining_s": route.get("remaining_s"),
        },
        "overlap_risk": bool(quota.get("overlap_risk")),
    }


def caio_publish_health(ttl_minutes: int = 30, dry_run: bool = False) -> str:
    """Publish the AI-health snapshot as a Central Bus fact (COO reads it).

    ``dry_run=true`` returns the payload without sending it.
    """

    try:
        ttl = int(ttl_minutes)
    except (TypeError, ValueError):
        return _error(
            "INVALID_TTL", f"ttl_minutes must be an integer (got {ttl_minutes!r})"
        )
    if ttl < MIN_PUBLISH_TTL_MINUTES or ttl > MAX_PUBLISH_TTL_MINUTES:
        return _error(
            "INVALID_TTL",
            f"ttl_minutes must be {MIN_PUBLISH_TTL_MINUTES}-"
            f"{MAX_PUBLISH_TTL_MINUTES} (got {ttl})",
        )
    snapshot = _health_snapshot(ttl)
    if dry_run:
        return as_json(
            {
                "status": "ok",
                "dry_run": True,
                "key": HEALTH_FACT_KEY,
                "metadata": HEALTH_FACT_METADATA,
                "value": snapshot,
            }
        )
    result = _bus_request(
        "POST",
        "/v1/facts",
        {
            "key": HEALTH_FACT_KEY,
            "value": json.dumps(snapshot, ensure_ascii=False),
            "metadata": HEALTH_FACT_METADATA,
            "updated_by": "caio",
        },
    )
    if result.get("status") == "error" or result.get("error"):
        return as_json(
            {
                "status": "error",
                "error": result.get("error") or "BUS_UNAVAILABLE",
                "message": result.get("message")
                or "could not write the fact to the Central Bus",
                "http_status": result.get("http_status"),
                "bus_url": _bus_url(),
                "hint": "start busd (uvicorn central_bus.main:app) and check SOLOCORP_API_KEY",
            }
        )
    return as_json(
        {
            "status": "ok",
            "key": HEALTH_FACT_KEY,
            "version": result.get("version"),
            "updated_at": result.get("updated_at"),
            "ttl_minutes": ttl,
            "dry_run": False,
        }
    )


__all__ = [
    "CaioError",
    "MCP_VERSION",
    "PHASE",
    "TOOL_NAMES",
    "caio_audit_token_usage",
    "caio_department_info",
    "caio_model_quota",
    "caio_provider_health",
    "caio_publish_health",
    "caio_route_optimal_model",
]

"""CFO department MCP — money answers from files, never from guesses.

Data contract (see ``finance/README.md``):

* ``finance/budget.json``        — cash balance, per-department monthly budget, LLM cap
* ``finance/expenses.jsonl``     — append-only spend ledger (one JSON per line)
* ``finance/subscriptions.json`` — recurring vendors
* ``bus/system/token-ledger.jsonl`` — LLM cost (read-only)

Hard stops (D1 §6): this server never moves money, never stores payment
credentials, never edits expense history, and its ``veto`` is advice — the
Owner still decides and pays.

Tools: budget status, spend request, runway, subscriptions, LLM cost, monthly
report. A missing required finance file is reported as ``missing_data``; a
missing auxiliary token ledger yields 0 with ``llm_cost_source: missing`` for
budget/runway/monthly report, while ``cfo_llm_cost`` alone reports
``missing_data``. A zero budget yields a ``veto`` with ``no_budget_allocated``
rather than an invented number.
"""

from __future__ import annotations

import json
import math
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from .. import paths
from ..bus_store import as_json
from ..runtime_freshness import freshness

ROOT = Path(__file__).resolve().parent.parent.parent
DEPT_MAP = ROOT / "config" / "departments.json"

mcp = MCPServer(
    "cfo",
    instructions=(
        "SoloCorp CFO (มีตู๋) — finance answers from a fixed data contract. "
        "Reads finance/budget.json, finance/expenses.jsonl, "
        "finance/subscriptions.json and the LLM token ledger. It never moves "
        "money, never stores payment credentials, and its veto is advice: the "
        "Owner decides and pays. A missing file is missing_data, never a guess."
    ),
)


class CfoError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _finance_dir() -> Path:
    override = os.environ.get("SOLOCORP_FINANCE_DIR")
    if override:
        return Path(override)
    return paths.ensure_workspace_dir("finance")


def _ledger_path() -> Path:
    return Path(
        os.environ.get(
            "SOLOCORP_TOKEN_LEDGER",
            paths.bus_dir() / "system" / "token-ledger.jsonl",
        )
    )


def _now() -> datetime:
    """Current time, with a test-only override so a D3 run is date-stable.

    ``SOLOCORP_FINANCE_NOW`` is never set in production; the harness pins it to
    a fixed instant so month boundaries cannot change the expected numbers.
    """

    override = os.environ.get("SOLOCORP_FINANCE_NOW")
    if override:
        parsed = _parse_ts(override)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _month_key(moment: datetime) -> str:
    return moment.strftime("%Y-%m")


def _usd(value: Any) -> float:
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0


def _operational_departments() -> list[str]:
    try:
        document = json.loads(DEPT_MAP.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return []
    return [entry["id"] for entry in document.get("operational", [])]


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise CfoError("missing_data", paths.missing_data_message(path))
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise CfoError("invalid_data", f"{path.name}: {type(exc).__name__}") from exc
    if not isinstance(document, dict):
        raise CfoError("invalid_data", f"{path.name} must be a JSON object")
    return document


def _read_jsonl(
    path: Path, *, required: bool = False
) -> tuple[list[dict[str, Any]], int]:
    if not path.is_file():
        if required:
            raise CfoError("missing_data", paths.missing_data_message(path))
        return [], 0
    rows: list[dict[str, Any]] = []
    bad = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(record, dict):
            rows.append(record)
        else:
            bad += 1
    return rows, bad


def _budget() -> tuple[dict[str, Any], dict[str, float]]:
    document = _read_json(_finance_dir() / "budget.json")
    raw = document.get("departments") or {}
    budgets: dict[str, float] = {}
    if isinstance(raw, dict):
        for dept, entry in raw.items():
            if isinstance(entry, dict):
                budgets[str(dept)] = _usd(entry.get("monthly_usd"))
            else:
                budgets[str(dept)] = _usd(entry)
    return document, budgets


def _expenses() -> tuple[list[dict[str, Any]], int]:
    return _read_jsonl(_finance_dir() / "expenses.jsonl")


def _app_usage_path() -> Path:
    return paths.central_bus_dir() / "content" / "llm-usage.jsonl"


def _load_prices() -> dict[str, Any]:
    try:
        document = json.loads(
            paths.asset_path("config/model-prices.json").read_text(encoding="utf-8")
        )
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return document if isinstance(document, dict) else {}


def _price_for(provider: str, model: str, table: dict[str, Any]) -> dict[str, Any] | None:
    models = table.get("models")
    if not isinstance(models, dict):
        return None
    candidates = [f"{provider}/{model}", model, f"{provider.lower()}/{model.lower()}"]
    for key in candidates:
        entry = models.get(key)
        if isinstance(entry, dict):
            return entry
    return None


def _actual_cost(entry: dict[str, Any]) -> tuple[float | None, str | None]:
    """Cost already recorded by the app, marked actual or estimated."""

    usage = entry.get("usage") if isinstance(entry.get("usage"), dict) else {}
    for value, basis in (
        (entry.get("cost_usd"), "actual"),
        (usage.get("cost_usd"), "actual"),
        (entry.get("cost"), "actual"),
        (usage.get("cost"), "actual"),
        (entry.get("estimated_usd"), "estimated"),
        ((entry.get("estimate") or {}).get("estimated_usd") if isinstance(entry.get("estimate"), dict) else None, "estimated"),
    ):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return round(float(value), 6), basis
    return None, None


def _app_usage_row(entry: dict[str, Any], table: dict[str, Any]) -> dict[str, Any]:
    usage = entry.get("usage") if isinstance(entry.get("usage"), dict) else {}
    provider = str(entry.get("provider") or "")
    model = str(entry.get("model") or "")
    input_tokens = int(usage.get("prompt_tokens") or usage.get("input") or 0)
    output_tokens = int(usage.get("completion_tokens") or usage.get("output") or 0)
    cost, basis = _actual_cost(entry)
    if cost is None and provider and model:
        price = _price_for(provider, model, table)
        if price is not None:
            rate_in = float(price.get("input_per_mtok") or 0)
            rate_out = float(price.get("output_per_mtok") or 0)
            cost = round(input_tokens / 1_000_000 * rate_in + output_tokens / 1_000_000 * rate_out, 6)
            basis = "priced"
    return {
        "ts": entry.get("timestamp") or entry.get("ts"),
        "cost": cost,
        "cost_known": cost is not None,
        "cost_basis": basis,
        "requests": 1,
        "input": input_tokens,
        "output": output_tokens,
        "ok": entry.get("ok") is not False,
        "agent": "app",
        "model": model or "unknown",
        "provider": provider or None,
    }


def _usage_rows() -> tuple[list[dict[str, Any]], int, str, list[str]]:
    """Resolve usage source: token ledger → app usage → missing."""

    ledger = _ledger_path()
    app_usage = _app_usage_path()
    paths_seen = [str(ledger), str(app_usage)]
    if ledger.is_file():
        rows, bad = _read_jsonl(ledger, required=False)
        return rows, bad, "token-ledger", paths_seen
    if app_usage.is_file():
        table = _load_prices()
        rows: list[dict[str, Any]] = []
        bad = 0
        try:
            lines = app_usage.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return [], 0, "missing", paths_seen
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            if isinstance(entry, dict):
                rows.append(_app_usage_row(entry, table))
            else:
                bad += 1
        return rows, bad, "app-usage", paths_seen
    return [], 0, "missing", paths_seen


def _llm_entries_optional() -> tuple[list[dict[str, Any]], int, str]:
    """Optional usage read for budget/runway/monthly report."""

    rows, bad, source, _paths = _usage_rows()
    return rows, bad, source


def _month_spend(dept: str, month: str) -> float:
    rows, _ = _expenses()
    total = 0.0
    for row in rows:
        if str(row.get("dept")) != dept:
            continue
        moment = _parse_ts(row.get("ts"))
        if moment and _month_key(moment) == month:
            total += _usd(row.get("amount_usd"))
    return round(total, 2)


def _month_llm_cost_detail(month: str) -> tuple[float, str]:
    rows, _bad, source = _llm_entries_optional()
    total = 0.0
    for row in rows:
        moment = _parse_ts(row.get("ts"))
        if moment and _month_key(moment) == month:
            total += _usd(row.get("cost"))
    return round(total, 2), source


def _month_llm_cost(month: str) -> float:
    return _month_llm_cost_detail(month)[0]


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": code, "message": message, **extra})


def _require_dept(dept: str) -> str:
    dept = (dept or "").strip()
    operational = _operational_departments()
    if dept not in operational:
        raise CfoError(
            "unknown_department",
            f"'{dept}' is not an operational department "
            f"({', '.join(sorted(operational)) or 'none'})",
        )
    return dept


@mcp.tool()
def cfo_budget_status(dept: str = "", month: str = "") -> str:
    """Budget vs actual spend for one department (or all), from the files."""

    try:
        document, budgets = _budget()
        target_month = (month or _month_key(_now())).strip()
        if dept:
            dept = _require_dept(dept)
        rows, bad = _expenses()
        llm_cost, llm_cost_source = _month_llm_cost_detail(target_month)

        departments = []
        for dept_id, budget_usd in sorted(budgets.items()):
            if dept and dept_id != dept:
                continue
            spent = _month_spend(dept_id, target_month)
            remaining = round(budget_usd - spent, 2)
            burn = round((spent / budget_usd * 100), 1) if budget_usd > 0 else None
            state = (
                "no_budget"
                if budget_usd <= 0
                else "over"
                if remaining < 0
                else "warning"
                if burn is not None and burn >= 80
                else "ok"
            )
            departments.append(
                {
                    "dept": dept_id,
                    "budget_usd": budget_usd,
                    "spent_usd": spent,
                    "remaining_usd": remaining,
                    "burn_pct": burn,
                    "state": state,
                }
            )
        if dept and not departments:
            raise CfoError("not_in_budget", f"{dept} has no budget entry")

        return as_json(
            {
                "status": "ok",
                "month": target_month,
                "currency": str(document.get("_meta", {}).get("currency", "USD")),
                "departments": departments,
                "llm_cost_usd": llm_cost,
                "llm_cost_source": llm_cost_source,
                "llm": {
                    "month_cost_usd": llm_cost,
                    "llm_cost_usd": llm_cost,
                    "llm_cost_source": llm_cost_source,
                    "daily_cap_usd": _usd((document.get("llm") or {}).get("daily_usd")),
                },
                "expense_lines": len(rows),
                "bad_expense_lines": bad,
                "runtime": freshness(),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cfo_spend_request(
    dept: str, amount_usd: float, category: str, reason: str = ""
) -> str:
    """Check a spend against the budget — approve or veto, with the numbers."""

    try:
        dept = _require_dept(dept)
        try:
            amount = float(amount_usd)
        except (TypeError, ValueError):
            raise CfoError("invalid_amount", "amount_usd must be a number")
        if not math.isfinite(amount) or amount <= 0:
            raise CfoError("invalid_amount", "amount_usd must be a positive number")
        category = (category or "").strip()
        if not category:
            raise CfoError("missing_category", "category is required")

        document, budgets = _budget()
        budget_usd = budgets.get(dept)
        if budget_usd is None:
            raise CfoError("not_in_budget", f"{dept} has no budget entry")
        month = _month_key(_now())
        spent = _month_spend(dept, month)
        remaining = round(budget_usd - spent, 2)

        if budget_usd <= 0:
            decision, veto_reason = "veto", "no_budget_allocated"
        elif amount > remaining:
            decision, veto_reason = "veto", "budget_exceeded"
        else:
            decision, veto_reason = "approve", ""

        return as_json(
            {
                "status": "ok",
                "request_id": f"req-{uuid.uuid4().hex[:12]}",
                "dept": dept,
                "amount_usd": amount,
                "category": category,
                "reason": reason,
                "month": month,
                "budget_usd": budget_usd,
                "spent_usd": spent,
                "remaining_before_usd": remaining,
                "remaining_after_usd": round(remaining - amount, 2),
                "decision": decision,
                "veto_reason": veto_reason,
                "recorded": False,
                "note": (
                    "advice only — no expense was written; the Owner decides and pays"
                ),
                "currency": str(document.get("_meta", {}).get("currency", "USD")),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cfo_llm_cost(days: int = 30) -> str:
    """LLM spend from the token ledger: total, by agent, by model, failures."""

    try:
        days = max(1, min(int(days), 366))
        rows, bad, source, paths_seen = _usage_rows()
        if source == "missing":
            raise CfoError(
                "missing_data",
                "token-ledger.jsonl does not exist at "
                f"{paths_seen[0]}; app usage does not exist at {paths_seen[1]}",
            )
        cutoff = _now() - timedelta(days=days)
        total_cost = 0.0
        total_requests = 0
        total_tokens = 0
        failures = 0
        unknown_cost_entries = 0
        by_agent: dict[str, dict[str, Any]] = {}
        by_model: dict[str, float] = {}
        for row in rows:
            moment = _parse_ts(row.get("ts"))
            if moment is not None and moment < cutoff:
                continue
            has_known_cost = bool(row.get("cost_known", True))
            if not has_known_cost:
                unknown_cost_entries += 1
            cost = _usd(row.get("cost")) if has_known_cost else 0.0
            total_cost += cost
            total_requests += int(row.get("requests") or 0)
            total_tokens += sum(
                int(row.get(key) or 0)
                for key in ("input", "output", "reasoning", "cache_read", "cache_write")
            )
            if row.get("ok") is False:
                failures += 1
            agent = str(row.get("agent") or "unknown")
            entry = by_agent.setdefault(
                agent, {"agent": agent, "cost_usd": 0.0, "calls": 0}
            )
            entry["cost_usd"] = round(entry["cost_usd"] + cost, 2)
            entry["calls"] += 1
            model = str(row.get("model") or "unknown")
            by_model[model] = round(by_model.get(model, 0.0) + cost, 2)

        top_agents = sorted(
            by_agent.values(), key=lambda x: x["cost_usd"], reverse=True
        )[:5]
        return as_json(
            {
                "status": "ok",
                "days": days,
                "entries": len(rows),
                "bad_lines": bad,
                "total_cost_usd": (
                    None if unknown_cost_entries and total_cost == 0 else round(total_cost, 2)
                ),
                "cost_complete": unknown_cost_entries == 0,
                "unknown_cost_entries": unknown_cost_entries,
                "requests": total_requests,
                "tokens": total_tokens,
                "failures": failures,
                "top_agents": top_agents,
                "by_model": dict(
                    sorted(by_model.items(), key=lambda kv: kv[1], reverse=True)
                ),
                "source": source,
                "source_paths": paths_seen,
                "runtime": freshness(),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cfo_subscriptions() -> str:
    """Recurring spend: monthly total (yearly normalised), duplicates, next due."""

    try:
        document = _read_json(_finance_dir() / "subscriptions.json")
        rows = document.get("subscriptions") or []
        if not isinstance(rows, list):
            raise CfoError("invalid_data", "subscriptions must be a list")
        items = []
        vendors: dict[str, int] = {}
        total = 0.0
        unknown_cycles: list[str] = []
        next_due: str | None = None
        for row in rows:
            if not isinstance(row, dict):
                continue
            vendor = str(row.get("vendor") or "unknown")
            amount = _usd(row.get("amount_usd"))
            cycle = str(row.get("cycle") or "monthly").lower()
            if cycle not in {"monthly", "yearly"}:
                unknown_cycles.append(cycle)
                cycle = "monthly"
            monthly = amount if cycle == "monthly" else round(amount / 12, 2)
            total += monthly
            vendors[vendor] = vendors.get(vendor, 0) + 1
            due = row.get("next_due")
            if isinstance(due, str) and due and (next_due is None or due < next_due):
                next_due = due
            items.append(
                {
                    "vendor": vendor,
                    "amount_usd": amount,
                    "cycle": cycle,
                    "monthly_usd": monthly,
                    "next_due": due,
                    "owner": row.get("owner"),
                }
            )
        return as_json(
            {
                "status": "ok",
                "count": len(items),
                "monthly_total_usd": round(total, 2),
                "yearly_total_usd": round(total * 12, 2),
                "duplicates": sorted(v for v, n in vendors.items() if n > 1),
                "unknown_cycles": sorted(set(unknown_cycles)),
                "next_due": next_due,
                "subscriptions": items,
                "runtime": freshness(),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cfo_runway(months: int = 3) -> str:
    """Months of cash left at the current burn (expenses + subscriptions + LLM)."""

    try:
        months = max(1, min(int(months), 24))
        document, _budgets = _budget()
        cash = _usd(document.get("cash_balance_usd"))
        now = _now()
        keys = [
            _month_key((now.replace(day=1) - timedelta(days=31 * i)))
            for i in range(months)
        ]

        rows, _ = _expenses()
        spend = 0.0
        for row in rows:
            moment = _parse_ts(row.get("ts"))
            if moment and _month_key(moment) in keys:
                spend += _usd(row.get("amount_usd"))
        expense_avg = round(spend / months, 2)

        subs_doc = _read_json(_finance_dir() / "subscriptions.json")
        subs_monthly = 0.0
        for row in subs_doc.get("subscriptions") or []:
            if not isinstance(row, dict):
                continue
            amount = _usd(row.get("amount_usd"))
            cycle = str(row.get("cycle") or "monthly").lower()
            # Monthly and unknown cycles count at face value; only a declared
            # yearly cycle is normalised. cfo_subscriptions flags the unknown
            # ones; runway must not quietly divide them by 12 (D3 finding).
            subs_monthly += amount / 12 if cycle == "yearly" else amount
        subs_monthly = round(subs_monthly, 2)

        llm_rows, _bad_llm, llm_source = _llm_entries_optional()
        llm_total = 0.0
        for row in llm_rows:
            moment = _parse_ts(row.get("ts"))
            if moment and _month_key(moment) in keys:
                llm_total += _usd(row.get("cost"))
        llm_avg = round(llm_total / months, 2)

        burn = round(expense_avg + subs_monthly + llm_avg, 2)
        if cash <= 0 or burn <= 0:
            return as_json(
                {
                    "status": "insufficient_data",
                    "cash_usd": cash,
                    "monthly_burn_usd": burn,
                    "note": (
                        "set cash_balance_usd in finance/budget.json and record real "
                        "expenses/subscriptions; zero values are not a runway"
                    ),
                    "components": {
                        "expenses_avg_usd": expense_avg,
                        "subscriptions_monthly_usd": subs_monthly,
                        "llm_avg_usd": llm_avg,
                        "llm_cost_source": llm_source,
                    },
                }
            )
        return as_json(
            {
                "status": "ok",
                "cash_usd": cash,
                "months": months,
                "monthly_burn_usd": burn,
                "runway_months": round(cash / burn, 1),
                "components": {
                    "expenses_avg_usd": expense_avg,
                    "subscriptions_monthly_usd": subs_monthly,
                    "llm_avg_usd": llm_avg,
                    "llm_cost_source": llm_source,
                },
                "currency": str(document.get("_meta", {}).get("currency", "USD")),
                "runtime": freshness(),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def cfo_monthly_report(month: str = "") -> str:
    """One month: budget vs actual per department, LLM cost, subscriptions."""

    try:
        document, budgets = _budget()
        target = (month or _month_key(_now())).strip()
        rows, bad = _expenses()
        departments = []
        for dept_id, budget_usd in sorted(budgets.items()):
            spent = _month_spend(dept_id, target)
            departments.append(
                {
                    "dept": dept_id,
                    "budget_usd": budget_usd,
                    "spent_usd": spent,
                    "variance_usd": round(budget_usd - spent, 2),
                }
            )
        total_budget = round(sum(budgets.values()), 2)
        total_spent = round(sum(item["spent_usd"] for item in departments), 2)
        llm_cost, llm_cost_source = _month_llm_cost_detail(target)
        subs_doc = _read_json(_finance_dir() / "subscriptions.json")
        subs = [
            row
            for row in (subs_doc.get("subscriptions") or [])
            if isinstance(row, dict)
        ]
        return as_json(
            {
                "status": "ok",
                "month": target,
                "currency": str(document.get("_meta", {}).get("currency", "USD")),
                "totals": {
                    "budget_usd": total_budget,
                    "spent_usd": total_spent,
                    "variance_usd": round(total_budget - total_spent, 2),
                },
                "departments": departments,
                "llm": {
                    "month_cost_usd": llm_cost,
                    "llm_cost_usd": llm_cost,
                    "llm_cost_source": llm_cost_source,
                },
                "subscriptions": {"count": len(subs)},
                "expense_lines": len(rows),
                "bad_expense_lines": bad,
                "notes": [
                    note
                    for note in (
                        "budgets are zero until the Owner sets them"
                        if total_budget <= 0
                        else "",
                        "no expenses recorded this month" if total_spent <= 0 else "",
                    )
                    if note
                ],
                "runtime": freshness(),
            }
        )
    except CfoError as exc:
        return _error(exc.code, exc.message)


if __name__ == "__main__":
    mcp.run()

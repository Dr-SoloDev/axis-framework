"""CFO MCP — money answers from the finance contract, never from guesses."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from axis_mcp.departments import cfo_mcp


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@pytest.fixture
def finance(tmp_path, monkeypatch):
    directory = tmp_path / "finance"
    directory.mkdir()
    (directory / "budget.json").write_text(
        json.dumps(
            {
                "_meta": {"schema_version": 1, "currency": "USD"},
                "cash_balance_usd": 600,
                "departments": {
                    "cto": {"monthly_usd": 100},
                    "product": {"monthly_usd": 100},
                    "legal": {"monthly_usd": 0},
                },
                "llm": {"daily_usd": 1.0},
            }
        ),
        encoding="utf-8",
    )
    (directory / "subscriptions.json").write_text(
        json.dumps(
            {
                "subscriptions": [
                    {
                        "vendor": "A",
                        "amount_usd": 20,
                        "cycle": "monthly",
                        "next_due": "2026-12-01",
                    },
                    {
                        "vendor": "A",
                        "amount_usd": 120,
                        "cycle": "yearly",
                        "next_due": "2027-01-01",
                    },
                    {"vendor": "B", "amount_usd": 10, "cycle": "monthly"},
                ]
            }
        ),
        encoding="utf-8",
    )
    (directory / "expenses.jsonl").write_text(
        "\n".join(
            [
                json.dumps(
                    {"dept": "cto", "amount_usd": 30, "ts": _now(), "category": "api"}
                ),
                json.dumps(
                    {
                        "dept": "product",
                        "amount_usd": 20,
                        "ts": _now(),
                        "category": "tools",
                    }
                ),
                "{not json",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "agent": "coo-kit",
                        "model": "m1",
                        "cost": 0.5,
                        "ok": True,
                        "requests": 2,
                        "input": 100,
                        "ts": _now(),
                    }
                ),
                json.dumps(
                    {
                        "agent": "old",
                        "model": "m2",
                        "cost": 5.0,
                        "ok": False,
                        "requests": 0,
                        "ts": (
                            datetime.now(timezone.utc) - timedelta(days=60)
                        ).isoformat(),
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLOCORP_FINANCE_DIR", str(directory))
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(ledger))
    return directory


def _payload(text: str) -> dict:
    return json.loads(text)


def test_budget_status_reports_remaining(finance) -> None:
    data = _payload(cfo_mcp.cfo_budget_status("cto"))
    cto = data["departments"][0]
    assert (cto["budget_usd"], cto["spent_usd"], cto["remaining_usd"]) == (100, 30, 70)
    assert cto["state"] == "ok"
    assert data["bad_expense_lines"] == 1
    assert data["llm_cost_source"] == "token-ledger"
    assert data["llm_cost_usd"] == 0.5


def test_budget_status_flags_over_spend(finance) -> None:
    with (finance / "expenses.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps({"dept": "cto", "amount_usd": 100, "ts": _now()}) + "\n"
        )
    cto = _payload(cfo_mcp.cfo_budget_status("cto"))["departments"][0]
    assert cto["remaining_usd"] < 0 and cto["state"] == "over"


def test_budget_status_zero_budget_is_no_budget(finance) -> None:
    legal = _payload(cfo_mcp.cfo_budget_status("legal"))["departments"][0]
    assert legal["state"] == "no_budget" and legal["burn_pct"] is None


def test_unknown_department_is_refused(finance) -> None:
    data = _payload(cfo_mcp.cfo_budget_status("marketing"))
    assert data["status"] == "error" and data["error"] == "unknown_department"


def test_budget_status_without_ledger_uses_zero(finance, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))

    data = _payload(cfo_mcp.cfo_budget_status("cto"))

    assert data["status"] == "ok"
    assert data["llm_cost_usd"] == 0.0
    assert data["llm_cost_source"] == "missing"
    assert data["llm"]["llm_cost_source"] == "missing"
    assert data["departments"][0]["budget_usd"] == 100


def test_llm_cost_without_ledger_is_missing_data(finance, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))

    data = _payload(cfo_mcp.cfo_llm_cost())

    assert data["status"] == "error"
    assert data["error"] == "missing_data"


def test_runway_without_ledger_still_succeeds(finance, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))

    data = _payload(cfo_mcp.cfo_runway())

    assert data["status"] == "ok"
    assert data["components"]["llm_avg_usd"] == 0
    assert data["components"]["llm_cost_source"] == "missing"


def test_monthly_report_without_ledger_still_succeeds(finance, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))

    data = _payload(cfo_mcp.cfo_monthly_report())

    assert data["status"] == "ok"
    assert data["llm"]["llm_cost_usd"] == 0
    assert data["llm"]["llm_cost_source"] == "missing"


def _write_app_usage(tmp_path, monkeypatch, rows):
    data = tmp_path / "data"
    usage = data / "central_bus" / "content" / "llm-usage.jsonl"
    usage.parent.mkdir(parents=True)
    usage.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(data))
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))
    return usage


def test_llm_cost_falls_back_to_app_usage(finance, tmp_path, monkeypatch) -> None:
    usage = _write_app_usage(
        tmp_path,
        monkeypatch,
        [
            {
                "timestamp": _now(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                "cost_usd": 0.25,
            },
            {
                "timestamp": _now(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000},
                "cost_usd": None,
            },
            {
                "timestamp": _now(),
                "ok": True,
                "provider": "unknown",
                "model": "not-priced",
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        ],
    )

    data = _payload(cfo_mcp.cfo_llm_cost())

    assert usage.is_file()
    assert data["status"] == "ok"
    assert data["source"] == "app-usage"
    assert data["entries"] == 3
    assert data["total_cost_usd"] == 1.0
    assert data["cost_complete"] is False
    assert data["unknown_cost_entries"] == 1
    assert data["tokens"] == 2_000_165
    assert data["source_paths"][1] == str(usage)


def test_budget_status_uses_app_usage_as_llm_source(finance, tmp_path, monkeypatch) -> None:
    _write_app_usage(
        tmp_path,
        monkeypatch,
        [
            {
                "timestamp": _now(),
                "ok": True,
                "provider": "openai",
                "model": "gpt-4o-mini",
                "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0},
            }
        ],
    )

    data = _payload(cfo_mcp.cfo_budget_status("cto"))

    assert data["status"] == "ok"
    assert data["llm_cost_source"] == "app-usage"
    assert data["llm_cost_usd"] == 0.15


def test_llm_cost_missing_both_sources_reports_both_paths(
    finance, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "empty-data"))
    monkeypatch.setenv("SOLOCORP_TOKEN_LEDGER", str(tmp_path / "no-ledger.jsonl"))

    data = _payload(cfo_mcp.cfo_llm_cost())

    assert data["status"] == "error"
    assert data["error"] == "missing_data"
    assert "no-ledger.jsonl" in data["message"]
    assert "llm-usage.jsonl" in data["message"]


def test_missing_budget_is_missing_data(finance) -> None:
    (finance / "budget.json").unlink()
    data = _payload(cfo_mcp.cfo_budget_status("cto"))
    assert data["error"] == "missing_data"


def test_spend_request_approves_within_budget(finance) -> None:
    data = _payload(cfo_mcp.cfo_spend_request("cto", 50, "api", "test"))
    assert data["decision"] == "approve"
    assert data["remaining_before_usd"] == 70
    assert data["remaining_after_usd"] == 20
    assert data["recorded"] is False


def test_spend_request_vetoes_over_budget(finance) -> None:
    data = _payload(cfo_mcp.cfo_spend_request("cto", 500, "api"))
    assert data["decision"] == "veto" and data["veto_reason"] == "budget_exceeded"


def test_spend_request_vetoes_without_budget(finance) -> None:
    data = _payload(cfo_mcp.cfo_spend_request("legal", 10, "api"))
    assert data["decision"] == "veto" and data["veto_reason"] == "no_budget_allocated"


def test_spend_request_validates_amount(finance) -> None:
    assert (
        _payload(cfo_mcp.cfo_spend_request("cto", 0, "api"))["error"]
        == "invalid_amount"
    )
    assert (
        _payload(cfo_mcp.cfo_spend_request("cto", -5, "api"))["error"]
        == "invalid_amount"
    )
    assert (
        _payload(cfo_mcp.cfo_spend_request("cto", 5, " "))["error"]
        == "missing_category"
    )


def test_llm_cost_uses_the_window(finance) -> None:
    data = _payload(cfo_mcp.cfo_llm_cost(30))
    assert data["source"] == "token-ledger"
    assert data["entries"] == 2
    assert data["total_cost_usd"] == 0.5  # the 60-day-old entry is excluded
    assert data["failures"] == 0
    assert data["top_agents"][0]["agent"] == "coo-kit"


def test_subscriptions_normalise_cycles_and_flag_duplicates(finance) -> None:
    data = _payload(cfo_mcp.cfo_subscriptions())
    assert data["count"] == 3
    assert data["monthly_total_usd"] == pytest.approx(20 + 10 + 10)
    assert data["duplicates"] == ["A"]
    assert data["next_due"] == "2026-12-01"


def test_runway_uses_all_components(finance) -> None:
    data = _payload(cfo_mcp.cfo_runway(3))
    assert data["status"] == "ok"
    assert data["cash_usd"] == 600
    assert data["monthly_burn_usd"] > 0
    assert data["runway_months"] > 5


def test_runway_counts_unknown_cycles_at_face_value(finance) -> None:
    """D3 finding: a 'weekly' cycle was divided by 12 in runway but not in subscriptions.

    The shared fixture has no unknown cycle, so this test writes one: with the
    old code the component is 40.42 (5/12) and this assertion fails.
    """

    document = json.loads((finance / "subscriptions.json").read_text(encoding="utf-8"))
    document["subscriptions"].append(
        {"vendor": "C", "amount_usd": 5, "cycle": "weekly"}
    )
    (finance / "subscriptions.json").write_text(json.dumps(document), encoding="utf-8")

    data = _payload(cfo_mcp.cfo_runway(3))
    assert data["components"]["subscriptions_monthly_usd"] == 45  # 20 + 10 + 10 + 5


def test_runway_without_cash_is_insufficient_data(finance) -> None:
    budget = json.loads((finance / "budget.json").read_text())
    budget["cash_balance_usd"] = 0
    (finance / "budget.json").write_text(json.dumps(budget))
    data = _payload(cfo_mcp.cfo_runway())
    assert data["status"] == "insufficient_data"


def test_monthly_report_totals(finance) -> None:
    data = _payload(cfo_mcp.cfo_monthly_report())
    assert data["totals"]["budget_usd"] == 200
    assert data["totals"]["spent_usd"] == 50
    assert data["totals"]["variance_usd"] == 150
    assert data["llm"]["month_cost_usd"] == 0.5

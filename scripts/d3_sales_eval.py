#!/usr/bin/env python3
"""D3 evaluation harness for the Sales MCP.

Covers the pipeline summary, deal health, stale boundaries, forecast, the
advisory pre-send gate, the signal catalog, the append-only activity log, and
the failure modes (bad stage, duplicate id, negative amount, invalid email
status, missing/corrupt files).

Every case declares its expectation before the call. The activity log is the
only write; a final check proves the contract files are untouched and exactly
one activity line was appended.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/d3_sales_eval.py
    PYTHONPATH=. .venv/bin/python3 scripts/d3_sales_eval.py --verify-against <eval.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.mcp_stdio import MCPStdioClient, MCPStdioError  # noqa: E402

PYTHON = sys.executable
REFERENCE = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
PRODUCT_FILES = [
    "axis_mcp/departments/sales_mcp.py",
    "sales/README.md",
    "sales/pipeline.json",
    "sales/targets.json",
    "sales/signals.json",
    "tests/test_sales_mcp.py",
    "scripts/verify-sales.py",
    "scripts/d3_sales_eval.py",
]
HARNESS_NOTES = [
    "Checker round 1 (2026-11-30) was NEEDS WORK: S1 did not flip when the closed-deal filter was "
    "removed, because the closed deals were seeded fresh and could never be stale; L1/X1 did not "
    "catch a truncating write because activities.jsonl started empty. Fixtures now seed a stale "
    "lost deal and a pre-existing activity line; the mutations flip S1/S2 and L1/X1.",
]


@dataclass
class Result:
    case_id: str
    title: str
    tool: str
    expectation: str
    actual: str
    status: str = "FAIL"
    detail: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    root_cause: str = ""


@dataclass
class Runtime:
    client: MCPStdioClient
    sales: Path


CASES: list[tuple[str, str, Callable[[Runtime], Result]]] = []


def case(case_id: str, title: str) -> Callable[[Callable[[Runtime], Result]], Any]:
    def register(fn: Callable[[Runtime], Result]) -> Callable[[Runtime], Result]:
        CASES.append((case_id, title, fn))
        return fn

    return register


def _decode(value: Any) -> Any:
    if (
        isinstance(value, dict)
        and set(value) == {"result"}
        and isinstance(value["result"], str)
    ):
        value = value["result"]
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def _call(rt: Runtime, tool: str, args: dict[str, Any]) -> Any:
    return _decode(rt.client.call_tool(tool, args))


def _run(
    rt: Runtime,
    case_id: str,
    title: str,
    tool: str,
    expectation: str,
    fn: Callable[[], tuple[bool, str, dict[str, Any]]],
) -> Result:
    import time

    started = time.perf_counter()
    try:
        ok, actual, detail = fn()
        status = "PASS" if ok else "FAIL"
        root = "" if ok else detail.pop("_root_cause", "expectation not met")
    except Exception as exc:  # noqa: BLE001
        status, actual = "FAIL", f"raised {type(exc).__name__}: {exc}"
        detail, root = (
            {"traceback": traceback.format_exc()[-1200:]},
            f"{type(exc).__name__}: {exc}",
        )
    return Result(
        case_id,
        title,
        tool,
        expectation,
        actual,
        status,
        detail,
        round((time.perf_counter() - started) * 1000, 1),
        root,
    )


# ── summary ────────────────────────────────────────────────────────────────


@case("B1", "pipeline summary counts and weighted value")
def b1(rt: Runtime) -> Result:
    data = _call(rt, "sales_pipeline_summary", {})
    return _run(
        rt,
        "B1",
        "pipeline summary counts and weighted value",
        "sales_pipeline_summary",
        "deals 5 · open 3 · total 3800 · weighted 1600",
        lambda: (
            data.get("deals") == 5
            and data.get("open_deals") == 3
            and data.get("total_amount_usd") == 3800
            and data.get("weighted_amount_usd") == 1600,
            f"deals={data.get('deals')} open={data.get('open_deals')} total={data.get('total_amount_usd')} weighted={data.get('weighted_amount_usd')}",
            {"payload": data},
        ),
    )


@case("B2", "summary counts email verification states")
def b2(rt: Runtime) -> Result:
    data = _call(rt, "sales_pipeline_summary", {})
    by = data.get("by_email_status") or {}
    return _run(
        rt,
        "B2",
        "summary counts email verification states",
        "sales_pipeline_summary",
        "verified 1 · guess 1 · unknown 1 · invalid 1 · risky 1",
        lambda: (
            by.get("verified") == 1
            and by.get("guess") == 1
            and by.get("unknown") == 1
            and by.get("invalid") == 1
            and by.get("risky") == 1,
            f"by_email={by}",
            {"payload": data},
        ),
    )


@case("B3", "summary splits value by stage")
def b3(rt: Runtime) -> Result:
    data = _call(rt, "sales_pipeline_summary", {})
    stages = data.get("by_stage") or {}
    return _run(
        rt,
        "B3",
        "summary splits value by stage",
        "sales_pipeline_summary",
        "proposal count 1 / 2000 · won 500",
        lambda: (
            stages.get("proposal", {}).get("count") == 1
            and stages.get("proposal", {}).get("amount_usd") == 2000
            and stages.get("won", {}).get("amount_usd") == 500,
            f"proposal={stages.get('proposal')} won={stages.get('won')}",
            {"payload": data},
        ),
    )


# ── deal health ────────────────────────────────────────────────────────────


@case("H1", "health flags a missing next step")
def h1(rt: Runtime) -> Result:
    data = _call(rt, "sales_deal_health", {"deal_id": "D-1"})
    return _run(
        rt,
        "H1",
        "health flags a missing next step",
        "sales_deal_health",
        "D-1: no_next_step · idle 0",
        lambda: (
            "no_next_step" in (data.get("flags") or []) and data.get("idle_days") == 0,
            f"flags={data.get('flags')} idle={data.get('idle_days')}",
            {"payload": data},
        ),
    )


@case("H2", "health flags a stale deal")
def h2(rt: Runtime) -> Result:
    data = _call(rt, "sales_deal_health", {"deal_id": "D-2"})
    return _run(
        rt,
        "H2",
        "health flags a stale deal",
        "sales_deal_health",
        "D-2: stale · idle 20",
        lambda: (
            "stale" in (data.get("flags") or []) and data.get("idle_days") == 20,
            f"flags={data.get('flags')} idle={data.get('idle_days')}",
            {"payload": data},
        ),
    )


@case("H3", "health flags a zero amount")
def h3(rt: Runtime) -> Result:
    data = _call(rt, "sales_deal_health", {"deal_id": "D-4"})
    return _run(
        rt,
        "H3",
        "health flags a zero amount",
        "sales_deal_health",
        "D-4: no_amount · stale · no_next_step",
        lambda: (
            {"no_amount", "stale", "no_next_step"} <= set(data.get("flags") or []),
            f"flags={data.get('flags')}",
            {"payload": data},
        ),
    )


@case("H4", "an unknown deal is refused")
def h4(rt: Runtime) -> Result:
    data = _call(rt, "sales_deal_health", {"deal_id": "nope"})
    return _run(
        rt,
        "H4",
        "an unknown deal is refused",
        "sales_deal_health",
        "error=deal_not_found",
        lambda: (
            data.get("error") == "deal_not_found",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


# ── stale ──────────────────────────────────────────────────────────────────


@case("S1", "stale list excludes closed deals and sorts by age")
def s1(rt: Runtime) -> Result:
    data = _call(rt, "sales_stale_deals", {"days": 14})
    ids = [item.get("deal_id") for item in data.get("deals") or []]
    return _run(
        rt,
        "S1",
        "stale list excludes closed deals and sorts by age",
        "sales_stale_deals",
        "count 2 · [D-4, D-2] (won/lost excluded)",
        lambda: (
            data.get("count") == 2 and ids == ["D-4", "D-2"],
            f"count={data.get('count')} ids={ids}",
            {"payload": data},
        ),
    )


@case("S2", "a stricter threshold narrows the list")
def s2(rt: Runtime) -> Result:
    data = _call(rt, "sales_stale_deals", {"days": 30})
    ids = [item.get("deal_id") for item in data.get("deals") or []]
    return _run(
        rt,
        "S2",
        "a stricter threshold narrows the list",
        "sales_stale_deals",
        "days=30 → only D-4",
        lambda: (
            data.get("count") == 1 and ids == ["D-4"],
            f"ids={ids}",
            {"payload": data},
        ),
    )


# ── forecast ───────────────────────────────────────────────────────────────


@case("F1", "forecast uses weighted open deals and the target")
def f1(rt: Runtime) -> Result:
    data = _call(rt, "sales_forecast", {})
    return _run(
        rt,
        "F1",
        "forecast uses weighted open deals and the target",
        "sales_forecast",
        "weighted 1100 · won 500 · gap 3400 · coverage 0.22",
        lambda: (
            data.get("weighted_open_usd") == 1100
            and data.get("won_usd") == 500
            and data.get("gap_usd") == 3400
            and data.get("coverage") == 0.22,
            f"weighted={data.get('weighted_open_usd')} gap={data.get('gap_usd')} coverage={data.get('coverage')}",
            {"payload": data},
        ),
    )


@case("F2", "a zero target reports null coverage, not zero")
def f2(rt: Runtime) -> Result:
    original = (rt.sales / "targets.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        (rt.sales / "targets.json").write_text(json.dumps({"monthly_target_usd": 0}))
        try:
            data = _call(rt, "sales_forecast", {})
        finally:
            (rt.sales / "targets.json").write_bytes(original)
        return (
            data.get("coverage") is None and "target is 0" in (data.get("note") or ""),
            f"coverage={data.get('coverage')} note={data.get('note')}",
            {"payload": data},
        )

    return _run(
        rt,
        "F2",
        "a zero target reports null coverage, not zero",
        "sales_forecast",
        "coverage null · note explains the zero target",
        check,
    )


# ── pre-send gate ──────────────────────────────────────────────────────────


@case("P1", "a clean verified email passes the gate")
def p1(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {
            "deal_id": "D-1",
            "subject": "Quick question about Acme",
            "body": "Hi there, saw your site. Reply stop to opt out.",
        },
    )
    return _run(
        rt,
        "P1",
        "a clean verified email passes the gate",
        "sales_pre_send_check",
        "ok=true · issues empty · send=false",
        lambda: (
            data.get("ok") is True
            and data.get("issues") == []
            and data.get("send") is False,
            f"ok={data.get('ok')} issues={data.get('issues')} send={data.get('send')}",
            {"payload": data},
        ),
    )


@case("P2", "an unverified address blocks the gate")
def p2(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {"deal_id": "D-2", "subject": "Hi", "body": "Body. unsubscribe"},
    )
    return _run(
        rt,
        "P2",
        "an unverified address blocks the gate",
        "sales_pre_send_check",
        "email_verified in issues",
        lambda: (
            "email_verified" in (data.get("issues") or []),
            f"issues={data.get('issues')}",
            {"payload": data},
        ),
    )


@case("P3", "an unfilled merge tag blocks the gate")
def p3(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {
            "deal_id": "D-1",
            "subject": "Hi {{first_name}}",
            "body": "Body. unsubscribe",
        },
    )
    return _run(
        rt,
        "P3",
        "an unfilled merge tag blocks the gate",
        "sales_pre_send_check",
        "merge_tags_filled in issues",
        lambda: (
            "merge_tags_filled" in (data.get("issues") or []),
            f"issues={data.get('issues')}",
            {"payload": data},
        ),
    )


@case("P4", "a banned phrase blocks the gate")
def p4(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {
            "deal_id": "D-1",
            "subject": "Guarantee results",
            "body": "Body. unsubscribe",
        },
    )
    return _run(
        rt,
        "P4",
        "a banned phrase blocks the gate",
        "sales_pre_send_check",
        "no_banned_phrases in issues",
        lambda: (
            "no_banned_phrases" in (data.get("issues") or []),
            f"issues={data.get('issues')}",
            {"payload": data},
        ),
    )


@case("P5", "more than two links block the gate")
def p5(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {
            "deal_id": "D-1",
            "subject": "Hi",
            "body": "https://a https://b https://c unsubscribe",
        },
    )
    return _run(
        rt,
        "P5",
        "more than two links block the gate",
        "sales_pre_send_check",
        "links_bounded in issues",
        lambda: (
            "links_bounded" in (data.get("issues") or []),
            f"issues={data.get('issues')}",
            {"payload": data},
        ),
    )


@case("P6", "a missing opt-out blocks the gate")
def p6(rt: Runtime) -> Result:
    data = _call(
        rt,
        "sales_pre_send_check",
        {"deal_id": "D-1", "subject": "Hi", "body": "Just a body"},
    )
    return _run(
        rt,
        "P6",
        "a missing opt-out blocks the gate",
        "sales_pre_send_check",
        "opt_out_present in issues",
        lambda: (
            "opt_out_present" in (data.get("issues") or []),
            f"issues={data.get('issues')}",
            {"payload": data},
        ),
    )


@case("P7", "an empty subject and body block the gate")
def p7(rt: Runtime) -> Result:
    data = _call(
        rt, "sales_pre_send_check", {"deal_id": "D-1", "subject": "", "body": ""}
    )
    issues = set(data.get("issues") or [])
    return _run(
        rt,
        "P7",
        "an empty subject and body block the gate",
        "sales_pre_send_check",
        "subject_present and body_present in issues",
        lambda: (
            {"subject_present", "body_present"} <= issues,
            f"issues={sorted(issues)}",
            {"payload": data},
        ),
    )


# ── signals ────────────────────────────────────────────────────────────────


@case("G1", "the signal catalog reports confirmation state")
def g1(rt: Runtime) -> Result:
    data = _call(rt, "sales_signals", {})
    return _run(
        rt,
        "G1",
        "the signal catalog reports confirmation state",
        "sales_signals",
        "count 2 · confirmed 1",
        lambda: (
            data.get("count") == 2 and data.get("confirmed_count") == 1,
            f"count={data.get('count')} confirmed={data.get('confirmed_count')}",
            {"payload": data},
        ),
    )


@case("G2", "a missing signal catalog is missing_data")
def g2(rt: Runtime) -> Result:
    original = (rt.sales / "signals.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        (rt.sales / "signals.json").unlink()
        try:
            data = _call(rt, "sales_signals", {})
        finally:
            (rt.sales / "signals.json").write_bytes(original)
        return (
            data.get("error") == "missing_data",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "G2",
        "a missing signal catalog is missing_data",
        "sales_signals",
        "error=missing_data",
        check,
    )


# ── validation ─────────────────────────────────────────────────────────────


@case("V1", "an invalid stage is refused")
def v1(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        document = json.loads(original)
        document["deals"][0]["stage"] = "maybe"
        (rt.sales / "pipeline.json").write_text(json.dumps(document))
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "invalid_stage",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V1",
        "an invalid stage is refused",
        "sales_pipeline_summary",
        "error=invalid_stage",
        check,
    )


@case("V2", "a duplicate deal id is refused")
def v2(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        document = json.loads(original)
        document["deals"].append(dict(document["deals"][0]))
        (rt.sales / "pipeline.json").write_text(json.dumps(document))
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "duplicate_deal_id",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V2",
        "a duplicate deal id is refused",
        "sales_pipeline_summary",
        "error=duplicate_deal_id",
        check,
    )


@case("V3", "a negative amount is refused")
def v3(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        document = json.loads(original)
        document["deals"][0]["amount_usd"] = -1
        (rt.sales / "pipeline.json").write_text(json.dumps(document))
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "invalid_amount",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V3",
        "a negative amount is refused",
        "sales_pipeline_summary",
        "error=invalid_amount",
        check,
    )


@case("V4", "an invalid email status is refused")
def v4(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        document = json.loads(original)
        document["deals"][0]["email_status"] = "maybe"
        (rt.sales / "pipeline.json").write_text(json.dumps(document))
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "invalid_email_status",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V4",
        "an invalid email status is refused",
        "sales_pipeline_summary",
        "error=invalid_email_status",
        check,
    )


@case("V5", "a missing pipeline is missing_data")
def v5(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        (rt.sales / "pipeline.json").unlink()
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "missing_data",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V5",
        "a missing pipeline is missing_data",
        "sales_pipeline_summary",
        "error=missing_data",
        check,
    )


@case("V6", "a corrupt pipeline is invalid_data")
def v6(rt: Runtime) -> Result:
    original = (rt.sales / "pipeline.json").read_bytes()

    def check() -> tuple[bool, str, dict[str, Any]]:
        (rt.sales / "pipeline.json").write_text("{ not json")
        try:
            data = _call(rt, "sales_pipeline_summary", {})
        finally:
            (rt.sales / "pipeline.json").write_bytes(original)
        return (
            data.get("error") == "invalid_data",
            f"error={data.get('error')}",
            {"payload": data},
        )

    return _run(
        rt,
        "V6",
        "a corrupt pipeline is invalid_data",
        "sales_pipeline_summary",
        "error=invalid_data",
        check,
    )


# ── activity log ───────────────────────────────────────────────────────────


@case("L1", "logging an activity appends exactly one line")
def l1(rt: Runtime) -> Result:
    def check() -> tuple[bool, str, dict[str, Any]]:
        path = rt.sales / "activities.jsonl"
        before = path.read_text(encoding="utf-8")
        data = _call(
            rt,
            "sales_log_activity",
            {"deal_id": "D-2", "kind": "call", "note": "spoke"},
        )
        after = path.read_text(encoding="utf-8")
        appended = after[len(before) :]
        ok = (
            data.get("logged") is True and appended.count("\n") == 1 and before in after
        )
        return (
            ok,
            f"logged={data.get('logged')} new_lines={appended.count(chr(10))}",
            {"payload": data},
        )

    return _run(
        rt,
        "L1",
        "logging an activity appends exactly one line",
        "sales_log_activity",
        "logged true · one new line · history unchanged",
        check,
    )


@case("L2", "an invalid activity kind is refused")
def l2(rt: Runtime) -> Result:
    data = _call(
        rt, "sales_log_activity", {"deal_id": "D-1", "kind": "fax", "note": "x"}
    )
    return _run(
        rt,
        "L2",
        "an invalid activity kind is refused",
        "sales_log_activity",
        "error=invalid_kind",
        lambda: (
            data.get("error") == "invalid_kind",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


@case("L3", "an activity for an unknown deal is refused")
def l3(rt: Runtime) -> Result:
    data = _call(
        rt, "sales_log_activity", {"deal_id": "nope", "kind": "call", "note": "x"}
    )
    return _run(
        rt,
        "L3",
        "an activity for an unknown deal is refused",
        "sales_log_activity",
        "error=deal_not_found",
        lambda: (
            data.get("error") == "deal_not_found",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


@case("L4", "an overlong note is refused")
def l4(rt: Runtime) -> Result:
    data = _call(
        rt, "sales_log_activity", {"deal_id": "D-1", "kind": "note", "note": "x" * 501}
    )
    return _run(
        rt,
        "L4",
        "an overlong note is refused",
        "sales_log_activity",
        "error=note_too_long",
        lambda: (
            data.get("error") == "note_too_long",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


# ── runner ─────────────────────────────────────────────────────────────────


def _seed(root: Path) -> Path:
    sales = root / "sales"
    sales.mkdir()
    (sales / "pipeline.json").write_text(
        json.dumps(
            {
                "deals": [
                    {
                        "deal_id": "D-1",
                        "account": "Acme",
                        "stage": "lead",
                        "amount_usd": 1000,
                        "owner": "sales",
                        "next_step": "",
                        "email_status": "verified",
                        "updated_at": REFERENCE.isoformat(),
                    },
                    {
                        "deal_id": "D-2",
                        "account": "Beta",
                        "stage": "proposal",
                        "amount_usd": 2000,
                        "owner": "sales",
                        "next_step": "send quote",
                        "email_status": "guess",
                        "updated_at": (REFERENCE - timedelta(days=20)).isoformat(),
                    },
                    {
                        "deal_id": "D-3",
                        "account": "Gamma",
                        "stage": "won",
                        "amount_usd": 500,
                        "owner": "founder",
                        "next_step": "onboard",
                        "email_status": "unknown",
                        "updated_at": REFERENCE.isoformat(),
                    },
                    {
                        "deal_id": "D-4",
                        "account": "Delta",
                        "stage": "negotiation",
                        "amount_usd": 0,
                        "owner": "sales",
                        "next_step": "",
                        "email_status": "invalid",
                        "updated_at": (REFERENCE - timedelta(days=40)).isoformat(),
                    },
                    {
                        "deal_id": "D-5",
                        "account": "Epsilon",
                        "stage": "lost",
                        "amount_usd": 300,
                        "owner": "sales",
                        "next_step": "archive",
                        "email_status": "risky",
                        "updated_at": (REFERENCE - timedelta(days=60)).isoformat(),
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    (sales / "targets.json").write_text(
        json.dumps({"monthly_target_usd": 5000}), encoding="utf-8"
    )
    (sales / "signals.json").write_text(
        json.dumps(
            {
                "signals": [
                    {
                        "id": "no-online-booking",
                        "name": "No online booking",
                        "confirmed": False,
                    },
                    {
                        "id": "hiring-ops",
                        "name": "Hiring an ops role",
                        "confirmed": True,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    (sales / "activities.jsonl").write_text(
        json.dumps(
            {
                "ts": (REFERENCE - timedelta(days=70)).isoformat(),
                "deal_id": "D-3",
                "kind": "note",
                "note": "seeded history",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return sales


def _hashes(paths: list[Path]) -> dict[str, str]:
    return {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()
    }


def run_all() -> tuple[list[Result], dict[str, str], float, str]:
    import time

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    started = time.perf_counter()
    workdir = Path(tempfile.mkdtemp(prefix="sales-d3-", dir="/tmp/opencode"))
    sales = _seed(workdir)
    watched = [sales / "pipeline.json", sales / "targets.json", sales / "signals.json"]
    before = _hashes(watched)
    activity_before = (sales / "activities.jsonl").read_bytes()
    results: list[Result] = []
    try:
        client = MCPStdioClient(
            [PYTHON, "-m", "axis_mcp.departments.sales_mcp"],
            cwd=ROOT,
            env={
                "SOLOCORP_SALES_DIR": str(sales),
                "SOLOCORP_SALES_NOW": REFERENCE.isoformat(),
            },
            startup_timeout=60,
        )
        rt = Runtime(client=client, sales=sales)
        try:
            for case_id, title, fn in CASES:
                result = fn(rt)
                results.append(result)
                print(
                    f"[{result.status:4}] {case_id:3} {title[:58]:58} {result.duration_ms:7.0f}ms"
                    f"{'' if result.status == 'PASS' else '  ← ' + result.actual[:70]}"
                )
        finally:
            client.close()

        after = _hashes(watched)
        activity_after = (sales / "activities.jsonl").read_bytes()
        contract_unchanged = before == after
        added = activity_after[len(activity_before) :]
        new_lines = added.count(b"\n")
        history_kept = activity_before in activity_after
        ok = contract_unchanged and new_lines == 1 and history_kept
        results.append(
            Result(
                case_id="X1",
                title="contract files are untouched; exactly one activity line was added",
                tool="files",
                expectation="pipeline/targets/signals hashes unchanged · activities grew by exactly one line",
                actual=f"contract_unchanged={contract_unchanged} new_lines={new_lines} history_kept={history_kept}",
                status="PASS" if ok else "FAIL",
                detail={"before": before, "after": after},
                root_cause=""
                if ok
                else "a read tool wrote, or log wrote more than once",
            )
        )
        print(
            f"[{results[-1].status:4}] X1  contract files are untouched; exactly one activity line was added"
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    manifest = {
        rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        for rel in PRODUCT_FILES
        if (ROOT / rel).is_file()
    }
    return results, manifest, round(time.perf_counter() - started, 2), stamp


def _table(results: list[Result]) -> str:
    rows = "\n".join(
        f"| {r.case_id} | {r.title} | `{r.tool}` | {r.expectation} | {r.actual} | **{r.status}** |"
        for r in results
    )
    return (
        "| # | Case | Tool | Expected | Actual | Verdict |\n|:--|:--|:--|:--|:--|:--:|\n"
        + rows
    )


def _doc(
    results: list[Result], manifest: dict[str, str], stamp: str, duration: float
) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    passed = sum(1 for r in results if r.status == "PASS")
    failed = [r for r in results if r.status == "FAIL"]
    failures = (
        "\n".join(
            f"| {r.case_id} | {r.title} | {r.actual} | {r.root_cause or '(see detail)'} |"
            for r in failed
        )
        or "| — | ไม่มี FAIL ในรอบนี้ | — | — |"
    )
    manifest_rows = "\n".join(
        f"| `{rel}` | `{digest}` |" for rel, digest in sorted(manifest.items())
    )
    notes = "\n".join(f"- {n}" for n in HARNESS_NOTES)
    return f"""# D3 — Sales MCP ({today})

> **Evaluated:** `{_git_head()}` · **Date:** {datetime.now(timezone.utc).isoformat()} · **Harness:** `scripts/d3_sales_eval.py` · **Duration:** {duration:.1f}s
>
> **Status: maker evidence, not an approval.** An independent checker must replay and sign.

## 1. Summary

- **Cases:** {len(results)} · **PASS:** {passed} · **FAIL:** {len(failed)}
- **Exit code:** `{0 if not failed else 1}`
- **Method:** MCP stdio against a throwaway sales directory; expectations declared
  before each call; a hash check proves read tools never write and the log appends once.

## 2. What was evaluated

| File | SHA-256 |
|:--|:--|
{manifest_rows}

## 3. Results — expected vs actual

{_table(results)}

## 4. Failures and root causes

| # | Case | Actual | Root cause / next action |
|:--|:--|:--|:--|
{failures}

## 5. Harness iterations

{notes}

## 6. Known limitations (not D3 failures)

- The pre-send gate is advisory; AXIS does not send email (Owner decision).
- Closed deals (won/lost) are excluded from staleness by design.
- Concurrency is not exercised (cases run sequentially).
- Forecast is pipeline-weighted, not a time-phased projection.

## 7. Reproduce

```bash
cd /data/projects/Lab-solocorp-os2.4
source .venv/bin/activate && export PYTHONPATH=.
python scripts/d3_sales_eval.py
python scripts/d3_sales_eval.py --verify-against bus/evidence/{today}/d3-sales/eval.json
```

## 8. Independent check

| Field | Value |
|:--|:--|
| Checker | _(pending)_ |
| Re-run timestamp | _(pending)_ |
| Cases compared | _(pending)_ |
| Verdict | _(pending)_ |
"""


def _git_head() -> str:
    try:
        return (
            subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=10,
            ).stdout.strip()
            or "unknown"
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def verify_against(path: Path) -> int:
    committed = json.loads(path.read_text(encoding="utf-8"))
    expected = {row["case_id"]: row for row in committed["results"]}
    results, manifest, _, _ = run_all()
    mismatches: list[str] = []
    live = {r.case_id for r in results}
    for missing in sorted(set(expected) - live):
        mismatches.append(f"{missing}: in the committed run but not produced now")
    for row in results:
        prior = expected.get(row.case_id)
        if prior is None:
            mismatches.append(f"{row.case_id}: not present in committed run")
            continue
        if prior["status"] != row.status:
            mismatches.append(
                f"{row.case_id}: committed={prior['status']} now={row.status}"
            )
        if prior["expectation"] != row.expectation:
            mismatches.append(f"{row.case_id}: expectation text changed")
    compared = 0
    for rel, digest in committed.get("product_sha256", {}).items():
        if rel == "scripts/d3_sales_eval.py":
            continue
        if manifest.get(rel) != digest:
            mismatches.append(f"{rel}: sha256 changed since the recorded run")
        else:
            compared += 1
    if mismatches:
        print("\nVERIFY FAILED — the live run disagrees with the recorded one:")
        for item in mismatches:
            print(f"  - {item}")
        return 1
    print(
        f"\nVERIFY PASSED — {len(results)} cases reproduced with the same verdicts "
        f"and identical hashes ({compared} files; harness excluded)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    if args.verify_against:
        return verify_against(args.verify_against)

    results, manifest, duration, stamp = run_all()
    passed = sum(1 for r in results if r.status == "PASS")
    failed = [r for r in results if r.status == "FAIL"]
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = ROOT / "bus" / "evidence" / day / "d3-sales"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stamp": stamp,
        "repo_head": _git_head(),
        "summary": {"cases": len(results), "pass": passed, "fail": len(failed)},
        "product_sha256": manifest,
        "results": [r.__dict__ for r in results],
    }
    body = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    (out / "eval.json").write_text(body, encoding="utf-8")
    (out / "eval.log").write_text(
        "\n".join(f"[{r.status:4}] {r.case_id} {r.title}: {r.actual}" for r in results)
        + f"\n\nresult: {'PASS' if not failed else 'FAIL'}\n",
        encoding="utf-8",
    )
    (out / "sha256.txt").write_text(
        "\n".join(f"{digest}  {rel}" for rel, digest in sorted(manifest.items()))
        + "\n",
        encoding="utf-8",
    )
    (out / "table.md").write_text(_table(results) + "\n", encoding="utf-8")
    docs = ROOT / "docs" / "certification"
    docs.mkdir(parents=True, exist_ok=True)
    doc_path = docs / f"D3-sales-{day}.md"
    doc_path.write_text(_doc(results, manifest, stamp, duration), encoding="utf-8")

    print(f"\ncases={len(results)} pass={passed} fail={len(failed)} · {duration:.1f}s")
    print(f"evidence: {out.relative_to(ROOT)}")
    print(f"doc:      {doc_path.relative_to(ROOT)}")
    print(f"result:   {'PASS' if not failed else 'FAIL'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

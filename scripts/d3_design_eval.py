#!/usr/bin/env python3
"""D3 evaluation harness for the Design MCP.

Every case declares its expectation before the call, runs through the real MCP
stdio protocol, and records expected vs actual. Success cases write real
artifacts under the repository's ``central_bus/design/`` (the D3 evidence points
at artifact ids + sha256); refusal cases assert the error code and that nothing
was written. ``--mutate`` proves the guards are real: it injects one defect at a
time into the MCP source and requires the designated cases to fail.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/d3_design_eval.py
    PYTHONPATH=. .venv/bin/python3 scripts/d3_design_eval.py --write-evidence
    PYTHONPATH=. .venv/bin/python3 scripts/d3_design_eval.py --mutate
    PYTHONPATH=. .venv/bin/python3 scripts/d3_design_eval.py --verify-against <eval.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.mcp_stdio import MCPStdioClient, MCPStdioError  # noqa: E402

PYTHON = sys.executable
REFERENCE = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
SOURCE = "axis_mcp/departments/design_mcp.py"
PRODUCT_FILES = [
    "axis_mcp/departments/design_mcp.py",
    "tests/test_design_mcp.py",
    "scripts/verify-design.py",
    "scripts/d3_design_eval.py",
]
REFUSAL_CASE_IDS = {
    "B3",
    "B4",
    "B5",
    "F2",
    "F3",
    "F4",
    "S2",
    "S3",
    "U2",
    "U3",
    "A3",
    "C4",
    "H3",
    "H4",
}
HARNESS_NOTES = [
    "Round 1 (2026-12-20): first run was FAIL — case B2 (a Thai title keeps a readable "
    "unicode slug) found a real defect: _slug used re.sub(r'[^\\w]+', ...) and Python's "
    "\\w does not match Thai combining marks (Mn/Mc), so 'หน้าจอเข้าสู่ระบบ' became "
    "'หน-าจอเข-าส-ระบบ'; the same check would have refused Thai artifact ids in "
    "_resolve_artifact. Fixed: _slug and _resolve_artifact now accept letters, digits, "
    "'_' and '-' plus Mn/Mc marks, and test "
    "test_thai_title_keeps_its_vowels_and_marks_in_the_slug pins it. Round 2 (the "
    "recorded run): 29/29 PASS.",
    "The harness runs against the worktree's real central_bus/design/ so every artifact "
    "named in this table exists on disk and can be re-hashed; refusal cases assert both "
    "the error code and that the file count did not change.",
    "Round 3 (2026-12-28): after registration (ADR-049) the department info reads the "
    "registration flag from config at call time — case I2 now expects registered=true with "
    "module_status=disabled (module is registered but off by default). The 2026-12-20 "
    "run recorded the pre-registration state (registered=false) and stays as history.",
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
    design: Path
    workdir: Path
    ctx: dict[str, Any] = field(default_factory=dict)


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
    try:
        return _decode(rt.client.call_tool(tool, args))
    except MCPStdioError as exc:
        return {"error": "tool_raised", "message": str(exc)[:400]}


def _run(
    rt: Runtime,
    case_id: str,
    title: str,
    tool: str,
    expectation: str,
    fn: Callable[[], tuple[bool, str, dict[str, Any]]],
) -> Result:
    started = time.perf_counter()
    try:
        ok, actual, detail = fn()
        status = "PASS" if ok else "FAIL"
        root = "" if ok else str(detail.pop("_root_cause", "expectation not met"))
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


def _files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file())


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _artifact(rt: Runtime, payload: dict, key: str, folder: str) -> tuple[bool, str]:
    """Shared artifact check: ok, file under the expected folder, sha matches."""

    path = Path(str(payload.get("path", "")))
    if not path.is_absolute():
        path = ROOT / path
    inside = path.resolve().is_relative_to((rt.design / folder).resolve())
    exists = path.is_file()
    digest_ok = exists and _sha_file(path) == payload.get("sha256")
    body_ok = exists and f"**Artifact ID:** {payload.get(key)}" in path.read_text(
        encoding="utf-8"
    )
    ok = (
        payload.get("status") == "ok"
        and bool(payload.get(key))
        and inside
        and exists
        and digest_ok
        and body_ok
        and payload.get("review_required") is True
        and payload.get("approved") is False
    )
    actual = (
        f"{payload.get(key)} · path={payload.get('path')} · "
        f"sha256={str(payload.get('sha256'))[:16]}… · file={exists} digest={digest_ok} "
        f"id_in_file={body_ok}"
    )
    return ok, actual


BRIEF = {
    "title": "Onboarding flow",
    "problem": "new users drop off before the first task",
    "users": "solo founders on mobile",
    "constraints": "mobile-first, no backend change",
    "success_metric": "activation rate above 40%",
}


# ── identity ───────────────────────────────────────────────────────────────


@case("I1", "department identity: head, function profile, six specialists, data root")
def i1(rt: Runtime) -> Result:
    data = _call(rt, "design_department_info", {})
    ids = [item.get("id") for item in data.get("specialists") or []]
    return _run(
        rt,
        "I1",
        "department identity: head, function profile, six specialists, data root",
        "design_department_info",
        "head design-kreet · function 09-ui-designer · 6 specialists · "
        "data_root central_bus/design/ · review_required true",
        lambda: (
            data.get("department") == "design"
            and (data.get("head") or {}).get("id") == "design-kreet"
            and (data.get("head") or {}).get("profile") == "profiles/08-design/SOUL.md"
            and (data.get("function_profile") or {}).get("id") == "09-ui-designer"
            and len(ids) == 6
            and "nak-wijai-ux" in ids
            and "ui-designer" in ids
            and data.get("data_root") == "central_bus/design/"
            and data.get("review_required") is True,
            f"head={(data.get('head') or {}).get('id')} function="
            f"{(data.get('function_profile') or {}).get('id')} specialists={len(ids)} "
            f"data_root={data.get('data_root')}",
            {"payload": data},
        ),
    )


@case("I2", "department boundary: registration present, hard stops, runtime freshness")
def i2(rt: Runtime) -> Result:
    data = _call(rt, "design_department_info", {})
    stops = " ".join(str(item) for item in data.get("hard_stops") or [])
    runtime = data.get("runtime") or {}
    return _run(
        rt,
        "I2",
        "department boundary: registration present, hard stops, runtime freshness",
        "design_department_info",
        "registered true · module_status disabled · hard stops cover "
        "code/deploy/publish/approval/LLM · runtime has restart_required",
        lambda: (
            (data.get("registration") or {}).get("registered") is True
            and (data.get("registration") or {}).get("module_status") == "disabled"
            and "no code" in stops
            and "no deployment" in stops
            and "no publishing" in stops
            and "no approval" in stops
            and "no LLM" in stops
            and "restart_required" in runtime,
            f"registered={(data.get('registration') or {}).get('registered')} "
            f"module_status={(data.get('registration') or {}).get('module_status')} "
            f"runtime={runtime.get('status')} hard_stops={len(data.get('hard_stops') or [])}",
            {"payload": data},
        ),
    )


# ── design brief ───────────────────────────────────────────────────────────


@case("B1", "brief is written under briefs/ with matching sha256 and review flag")
def b1(rt: Runtime) -> Result:
    data = _call(rt, "design_create_brief", dict(BRIEF))
    rt.ctx["brief"] = data
    ok, actual = _artifact(rt, data, "brief_id", "briefs")
    return _run(
        rt,
        "B1",
        "brief is written under briefs/ with matching sha256 and review flag",
        "design_create_brief",
        "ok · artifact under briefs/ · sha256 matches file · id in file · "
        "review_required true · approved false",
        lambda: (ok, actual, {"payload": data}),
    )


@case("B2", "a Thai title keeps a readable unicode slug")
def b2(rt: Runtime) -> Result:
    data = _call(
        rt,
        "design_create_brief",
        {
            "title": "หน้าจอเข้าสู่ระบบ",
            "problem": "ผู้ใช้ใหม่หลุดก่อนทำงานแรก",
            "users": "ผู้ก่อตั้งเดี่ยวบนมือถือ",
            "constraints": "mobile-first",
            "success_metric": "activation > 40%",
        },
    )
    rt.ctx["brief_th"] = data
    ok, actual = _artifact(rt, data, "brief_id", "briefs")
    slug_ok = "หน้าจอเข้าสู่ระบบ" in str(data.get("artifact_id", ""))
    return _run(
        rt,
        "B2",
        "a Thai title keeps a readable unicode slug",
        "design_create_brief",
        "ok · artifact id keeps the Thai slug · file written · review_required true",
        lambda: (
            ok and slug_ok,
            actual + f" thai_slug={slug_ok}",
            {"payload": data},
        ),
    )


@case("B3", "missing constraints is refused and nothing is written")
def b3(rt: Runtime) -> Result:
    before = len(_files(rt.design))
    data = _call(
        rt,
        "design_create_brief",
        {
            "title": "Onboarding",
            "problem": "problem",
            "users": "users",
            "constraints": "",
            "success_metric": "metric",
        },
    )
    after = len(_files(rt.design))
    return _run(
        rt,
        "B3",
        "missing constraints is refused and nothing is written",
        "design_create_brief",
        "error missing_field · missing ['constraints'] · file count unchanged",
        lambda: (
            data.get("status") == "error"
            and data.get("error") == "missing_field"
            and data.get("missing") == ["constraints"]
            and data.get("review_required") is True
            and after == before,
            f"error={data.get('error')} missing={data.get('missing')} "
            f"files {before}->{after}",
            {"payload": data},
        ),
    )


@case("B4", "line breaks and exotic separators in a brief field are refused")
def b4(rt: Runtime) -> Result:
    before = len(_files(rt.design))
    seen: dict[str, Any] = {}
    for label, separator in (
        ("lf", "\n"),
        ("u2028", "\u2028"),
        ("u2029", "\u2029"),
        ("vt", "\v"),
        ("ff", "\f"),
        ("cr", "\r"),
    ):
        args = dict(BRIEF)
        args["title"] = f"Onboarding{separator}## Guardrails"
        seen[label] = _call(rt, "design_create_brief", args).get("error")
    after = len(_files(rt.design))
    return _run(
        rt,
        "B4",
        "line breaks and exotic separators in a brief field are refused",
        "design_create_brief",
        "6 separators → all invalid_text · nothing written",
        lambda: (
            all(value == "invalid_text" for value in seen.values()) and after == before,
            f"errors={seen} files {before}->{after}",
            {
                "payload": seen,
                "_root_cause": "a newline forged a heading in the brief",
            },
        ),
    )


@case("B5", "a title that cannot slug is refused")
def b5(rt: Runtime) -> Result:
    data = _call(
        rt,
        "design_create_brief",
        {
            "title": "!!!",
            "problem": "p",
            "users": "u",
            "constraints": "c",
            "success_metric": "m",
        },
    )
    return _run(
        rt,
        "B5",
        "a title that cannot slug is refused",
        "design_create_brief",
        "error invalid_slug",
        lambda: (
            data.get("status") == "error" and data.get("error") == "invalid_slug",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


# ── UX flow ────────────────────────────────────────────────────────────────


@case("F1", "flow spec is written and records the referenced brief hash")
def f1(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    data = _call(
        rt,
        "design_ux_flow_spec",
        {
            "title": "Signup",
            "steps": "User opens the app\nUser creates an account",
            "screens": "Welcome, Home",
            "brief_id": brief["artifact_id"],
        },
    )
    rt.ctx["flow"] = data
    ok, actual = _artifact(rt, data, "flow_id", "flows")
    brief_ok = (data.get("brief") or {}).get("artifact_id") == brief[
        "artifact_id"
    ] and (data.get("brief") or {}).get("sha256") == brief["sha256"]
    return _run(
        rt,
        "F1",
        "flow spec is written and records the referenced brief hash",
        "design_ux_flow_spec",
        "ok · 2 steps · 2 screens · brief sha256 matches · artifact under flows/",
        lambda: (
            ok
            and brief_ok
            and data.get("step_count") == 2
            and data.get("screen_count") == 2,
            actual + f" brief_sha_match={brief_ok} steps={data.get('step_count')} "
            f"screens={data.get('screen_count')}",
            {"payload": data},
        ),
    )


@case("F2", "flow without steps or with 51 steps is refused")
def f2(rt: Runtime) -> Result:
    empty = _call(rt, "design_ux_flow_spec", {"title": "Signup", "steps": "  "})
    many = _call(
        rt,
        "design_ux_flow_spec",
        {
            "title": "Signup",
            "steps": "\n".join(f"step {index}" for index in range(51)),
        },
    )
    return _run(
        rt,
        "F2",
        "flow without steps or with 51 steps is refused",
        "design_ux_flow_spec",
        "empty steps → missing_steps · 51 steps → too_many_items",
        lambda: (
            empty.get("error") == "missing_steps"
            and many.get("error") == "too_many_items",
            f"empty={empty.get('error')} many={many.get('error')}",
            {"payload": {"empty": empty, "many": many}},
        ),
    )


@case("F3", "flow referencing an unknown brief is refused")
def f3(rt: Runtime) -> Result:
    data = _call(
        rt,
        "design_ux_flow_spec",
        {
            "title": "Signup",
            "steps": "one step",
            "brief_id": "design-brief-ghost-00000000",
        },
    )
    return _run(
        rt,
        "F3",
        "flow referencing an unknown brief is refused",
        "design_ux_flow_spec",
        "error missing_artifact · missing ['design-brief-ghost-00000000']",
        lambda: (
            data.get("error") == "missing_artifact"
            and data.get("missing") == ["design-brief-ghost-00000000"],
            f"error={data.get('error')} missing={data.get('missing')}",
            {"payload": data},
        ),
    )


# ── design system ──────────────────────────────────────────────────────────


@case("S1", "design-system spec is written with token counts and components")
def s1(rt: Runtime) -> Result:
    data = _call(
        rt,
        "design_design_system_spec",
        {
            "name": "Axis Core",
            "color_tokens": "bg=#0b0f14\nfg=#f5f7fa",
            "typography_tokens": "font-sans=Inter",
            "spacing_tokens": "sm=4px",
            "radius_tokens": "md=8px",
            "components": "Button, Input",
        },
    )
    rt.ctx["system"] = data
    ok, actual = _artifact(rt, data, "system_id", "system")
    counts = data.get("token_counts") or {}
    return _run(
        rt,
        "S1",
        "design-system spec is written with token counts and components",
        "design_design_system_spec",
        "ok · color 2 · typography 1 · spacing 1 · radius 1 · 2 components · under system/",
        lambda: (
            ok
            and counts == {"color": 2, "typography": 1, "spacing": 1, "radius": 1}
            and data.get("component_count") == 2,
            actual + f" counts={counts} components={data.get('component_count')}",
            {"payload": data},
        ),
    )


@case("S2", "duplicate token names are refused")
def s2(rt: Runtime) -> Result:
    data = _call(
        rt,
        "design_design_system_spec",
        {
            "name": "Core",
            "color_tokens": "bg=#000\nbg=#fff",
            "typography_tokens": "font=Inter",
        },
    )
    return _run(
        rt,
        "S2",
        "duplicate token names are refused",
        "design_design_system_spec",
        "error duplicate_token",
        lambda: (
            data.get("error") == "duplicate_token",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


@case("S3", "bad token name and missing typography are refused")
def s3(rt: Runtime) -> Result:
    bad_name = _call(
        rt,
        "design_design_system_spec",
        {
            "name": "Core",
            "color_tokens": "1bad=#000",
            "typography_tokens": "font=Inter",
        },
    )
    no_value = _call(
        rt,
        "design_design_system_spec",
        {"name": "Core", "color_tokens": "bg=", "typography_tokens": "font=Inter"},
    )
    no_sep = _call(
        rt,
        "design_design_system_spec",
        {"name": "Core", "color_tokens": "bg #000", "typography_tokens": "font=Inter"},
    )
    missing_type = _call(
        rt,
        "design_design_system_spec",
        {"name": "Core", "color_tokens": "bg=#000", "typography_tokens": ""},
    )
    codes = {
        "bad_name": bad_name.get("error"),
        "no_value": no_value.get("error"),
        "no_separator": no_sep.get("error"),
        "missing_typography": missing_type.get("error"),
    }
    return _run(
        rt,
        "S3",
        "bad token name and missing typography are refused",
        "design_design_system_spec",
        "invalid_token ×3 · missing_tokens",
        lambda: (
            codes
            == {
                "bad_name": "invalid_token",
                "no_value": "invalid_token",
                "no_separator": "invalid_token",
                "missing_typography": "missing_tokens",
            },
            f"codes={codes}",
            {"payload": codes},
        ),
    )


@case("F4", "flow referencing a non-brief artifact is refused")
def f4(rt: Runtime) -> Result:
    system = rt.ctx.get("system") or _call(
        rt,
        "design_design_system_spec",
        {
            "name": "Ref Check",
            "color_tokens": "bg=#000",
            "typography_tokens": "font=Inter",
        },
    )
    data = _call(
        rt,
        "design_ux_flow_spec",
        {"title": "Signup", "steps": "one step", "brief_id": system["artifact_id"]},
    )
    return _run(
        rt,
        "F4",
        "flow referencing a non-brief artifact is refused",
        "design_ux_flow_spec",
        "error invalid_reference (a design_system id is not a brief)",
        lambda: (
            data.get("error") == "invalid_reference",
            f"error={data.get('error')} message={str(data.get('message'))[:90]}",
            {"payload": data},
        ),
    )


# ── UI screen ──────────────────────────────────────────────────────────────


@case("U1", "screen spec is written and records the design-system hash")
def u1(rt: Runtime) -> Result:
    system = rt.ctx["system"]
    data = _call(
        rt,
        "design_ui_screen_spec",
        {
            "screen_name": "Login",
            "layout": "centered card",
            "states": "default, loading, empty, error",
            "responsive": "mobile=360\ntablet=768\ndesktop=1280",
            "copy_slots": "headline, cta",
            "system_id": system["artifact_id"],
        },
    )
    rt.ctx["screen"] = data
    ok, actual = _artifact(rt, data, "screen_id", "screens")
    system_ok = (data.get("system") or {}).get("artifact_id") == system[
        "artifact_id"
    ] and (data.get("system") or {}).get("sha256") == system["sha256"]
    return _run(
        rt,
        "U1",
        "screen spec is written and records the design-system hash",
        "design_ui_screen_spec",
        "ok · 4 states · 3 breakpoints · 2 copy slots · system sha matches · under screens/",
        lambda: (
            ok
            and system_ok
            and data.get("state_count") == 4
            and data.get("responsive_count") == 3
            and data.get("copy_slot_count") == 2,
            actual + f" system_sha_match={system_ok} states={data.get('state_count')} "
            f"responsive={data.get('responsive_count')} copy={data.get('copy_slot_count')}",
            {"payload": data},
        ),
    )


@case("U2", "screen without a default state or without responsive rules is refused")
def u2(rt: Runtime) -> Result:
    no_default = _call(
        rt,
        "design_ui_screen_spec",
        {
            "screen_name": "Login",
            "layout": "card",
            "states": "loading, error",
            "responsive": "mobile=360",
        },
    )
    no_responsive = _call(
        rt,
        "design_ui_screen_spec",
        {
            "screen_name": "Login",
            "layout": "card",
            "states": "default",
            "responsive": "",
        },
    )
    return _run(
        rt,
        "U2",
        "screen without a default state or without responsive rules is refused",
        "design_ui_screen_spec",
        "no default → missing_default_state · no responsive → missing_responsive",
        lambda: (
            no_default.get("error") == "missing_default_state"
            and no_responsive.get("error") == "missing_responsive",
            f"no_default={no_default.get('error')} "
            f"no_responsive={no_responsive.get('error')}",
            {"payload": {"no_default": no_default, "no_responsive": no_responsive}},
        ),
    )


@case("U3", "screen referencing a non-system artifact is refused")
def u3(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    data = _call(
        rt,
        "design_ui_screen_spec",
        {
            "screen_name": "Login",
            "layout": "card",
            "states": "default",
            "responsive": "mobile=360",
            "system_id": brief["artifact_id"],
        },
    )
    return _run(
        rt,
        "U3",
        "screen referencing a non-system artifact is refused",
        "design_ui_screen_spec",
        "error invalid_reference (a brief id is not a design_system)",
        lambda: (
            data.get("error") == "invalid_reference",
            f"error={data.get('error')}",
            {"payload": data},
        ),
    )


# ── accessibility review ───────────────────────────────────────────────────


@case("A1", "accessibility review with a high finding returns verdict block")
def a1(rt: Runtime) -> Result:
    screen = rt.ctx["screen"]
    data = _call(
        rt,
        "design_accessibility_review",
        {
            "target": screen["artifact_id"],
            "findings": "1.4.3|high|contrast 2.9:1 on body text|CTA button",
        },
    )
    rt.ctx["a11y"] = data
    ok, actual = _artifact(rt, data, "review_id", "reviews")
    return _run(
        rt,
        "A1",
        "accessibility review with a high finding returns verdict block",
        "design_accessibility_review",
        "ok · verdict block · high 1 · checklist 18 · automated_check false · "
        "approved false · under reviews/",
        lambda: (
            ok
            and data.get("verdict") == "block"
            and (data.get("severity_counts") or {}).get("high") == 1
            and data.get("checklist_size") == 18
            and data.get("automated_check") is False,
            actual
            + f" verdict={data.get('verdict')} counts={data.get('severity_counts')} "
            f"checklist={data.get('checklist_size')}",
            {"payload": data},
        ),
    )


@case("A2", "accessibility review with no findings is not a pass")
def a2(rt: Runtime) -> Result:
    screen = rt.ctx["screen"]
    data = _call(
        rt,
        "design_accessibility_review",
        {"target": screen["artifact_id"], "findings": ""},
    )
    rt.ctx["a11y_empty"] = data
    ok, actual = _artifact(rt, data, "review_id", "reviews")
    return _run(
        rt,
        "A2",
        "accessibility review with no findings is not a pass",
        "design_accessibility_review",
        "ok · verdict no_findings_recorded · approved false · review_required true",
        lambda: (
            ok and data.get("verdict") == "no_findings_recorded",
            actual + f" verdict={data.get('verdict')} approved={data.get('approved')}",
            {"payload": data},
        ),
    )


@case("A3", "malformed findings are refused (severity, evidence, shape)")
def a3(rt: Runtime) -> Result:
    bad_severity = _call(
        rt,
        "design_accessibility_review",
        {"target": "Login", "findings": "1.4.3|urgent|evidence"},
    )
    no_evidence = _call(
        rt,
        "design_accessibility_review",
        {"target": "Login", "findings": "1.4.3|high|"},
    )
    malformed = _call(
        rt,
        "design_accessibility_review",
        {"target": "Login", "findings": "just a sentence"},
    )
    control = _call(
        rt,
        "design_accessibility_review",
        {"target": "Login", "findings": "1.4.3|high|evi\x00dence"},
    )
    codes = {
        "severity": bad_severity.get("error"),
        "evidence": no_evidence.get("error"),
        "malformed": malformed.get("error"),
        "control": control.get("error"),
    }
    return _run(
        rt,
        "A3",
        "malformed findings are refused (severity, evidence, shape)",
        "design_accessibility_review",
        "invalid_severity · missing_evidence · invalid_finding · invalid_text",
        lambda: (
            codes
            == {
                "severity": "invalid_severity",
                "evidence": "missing_evidence",
                "malformed": "invalid_finding",
                "control": "invalid_text",
            },
            f"codes={codes}",
            {"payload": codes},
        ),
    )


# ── critique ───────────────────────────────────────────────────────────────


@case(
    "C1", "critique against a design system records the token hash and verdict revise"
)
def c1(rt: Runtime) -> Result:
    screen = rt.ctx["screen"]
    system = rt.ctx["system"]
    data = _call(
        rt,
        "design_critique",
        {
            "target": screen["artifact_id"],
            "findings": "spacing|medium|off-grid 5px|suggest 8px",
            "system_id": system["artifact_id"],
        },
    )
    rt.ctx["critique"] = data
    ok, actual = _artifact(rt, data, "critique_id", "reviews")
    tokens_ok = (data.get("tokens_checked") or {}).get("sha256") == system["sha256"]
    return _run(
        rt,
        "C1",
        "critique against a design system records the token hash and verdict revise",
        "design_critique",
        "ok · verdict revise · tokens_checked sha256 matches system · under reviews/",
        lambda: (
            ok and data.get("verdict") == "revise" and tokens_ok,
            actual + f" verdict={data.get('verdict')} tokens_sha_match={tokens_ok}",
            {"payload": data},
        ),
    )


@case("C2", "critique with a critical finding returns verdict block")
def c2(rt: Runtime) -> Result:
    screen = rt.ctx["screen"]
    data = _call(
        rt,
        "design_critique",
        {
            "target": screen["artifact_id"],
            "findings": "color|critical|primary button uses off-token blue",
        },
    )
    rt.ctx["critique_block"] = data
    ok, actual = _artifact(rt, data, "critique_id", "reviews")
    return _run(
        rt,
        "C2",
        "critique with a critical finding returns verdict block",
        "design_critique",
        "ok · verdict block · critical 1 · tokens_checked null",
        lambda: (
            ok
            and data.get("verdict") == "block"
            and (data.get("severity_counts") or {}).get("critical") == 1
            and data.get("tokens_checked") is None,
            actual
            + f" verdict={data.get('verdict')} tokens={data.get('tokens_checked')}",
            {"payload": data},
        ),
    )


@case("C3", "critique without findings is not a pass")
def c3(rt: Runtime) -> Result:
    screen = rt.ctx["screen"]
    data = _call(
        rt, "design_critique", {"target": screen["artifact_id"], "findings": ""}
    )
    rt.ctx["critique_empty"] = data
    ok, actual = _artifact(rt, data, "critique_id", "reviews")
    return _run(
        rt,
        "C3",
        "critique without findings is not a pass",
        "design_critique",
        "ok · verdict no_findings_recorded · approved false",
        lambda: (
            ok and data.get("verdict") == "no_findings_recorded",
            actual + f" verdict={data.get('verdict')}",
            {"payload": data},
        ),
    )


@case("C4", "critique referencing unknown or wrong-type system is refused")
def c4(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    unknown = _call(
        rt,
        "design_critique",
        {"target": "Login", "system_id": "design-system-ghost-00000000"},
    )
    wrong = _call(
        rt,
        "design_critique",
        {"target": "Login", "system_id": brief["artifact_id"]},
    )
    return _run(
        rt,
        "C4",
        "critique referencing unknown or wrong-type system is refused",
        "design_critique",
        "unknown → missing_artifact · brief id → invalid_reference",
        lambda: (
            unknown.get("error") == "missing_artifact"
            and wrong.get("error") == "invalid_reference",
            f"unknown={unknown.get('error')} wrong={wrong.get('error')}",
            {"payload": {"unknown": unknown, "wrong": wrong}},
        ),
    )


# ── handoff pack ───────────────────────────────────────────────────────────


@case("H1", "handoff pack manifests five artifacts with matching hashes")
def h1(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    system = rt.ctx["system"]
    screen = rt.ctx["screen"]
    a11y = rt.ctx["a11y"]
    critique = rt.ctx["critique"]
    ids = [brief, system, screen, a11y, critique]
    data = _call(
        rt,
        "design_handoff_pack",
        {
            "work_id": "login-screen",
            "summary": "Login screen ready for build",
            "artifact_ids": ",".join(item["artifact_id"] for item in ids),
        },
    )
    rt.ctx["handoff"] = data
    ok, actual = _artifact(rt, data, "handoff_id", "handoffs")
    manifest = {item.get("artifact_id"): item for item in data.get("artifacts") or []}
    hashes_ok = set(manifest) == {item["artifact_id"] for item in ids} and all(
        manifest[item["artifact_id"]].get("sha256") == item["sha256"] for item in ids
    )
    return _run(
        rt,
        "H1",
        "handoff pack manifests five artifacts with matching hashes",
        "design_handoff_pack",
        "ok · handoff_to cto · 5 artifacts · every sha256 matches · "
        "published false · approved false · under handoffs/",
        lambda: (
            ok
            and data.get("handoff_to") == "cto"
            and data.get("artifact_count") == 5
            and data.get("published") is False
            and hashes_ok,
            actual
            + f" handoff_to={data.get('handoff_to')} count={data.get('artifact_count')} "
            f"manifest_hashes={hashes_ok} published={data.get('published')}",
            {"payload": data},
        ),
    )


@case("H2", "repeated artifact ids are deduplicated in the manifest")
def h2(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    data = _call(
        rt,
        "design_handoff_pack",
        {
            "work_id": "login-dedupe",
            "summary": "dedupe check",
            "artifact_ids": f"{brief['artifact_id']}, {brief['artifact_id']}",
        },
    )
    rt.ctx["handoff_dedupe"] = data
    ok, actual = _artifact(rt, data, "handoff_id", "handoffs")
    return _run(
        rt,
        "H2",
        "repeated artifact ids are deduplicated in the manifest",
        "design_handoff_pack",
        "ok · artifact_count 1",
        lambda: (
            ok and data.get("artifact_count") == 1,
            actual + f" count={data.get('artifact_count')}",
            {"payload": data},
        ),
    )


@case("H3", "handoff with an unknown artifact is refused and writes nothing")
def h3(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    before = len(_files(rt.design))
    data = _call(
        rt,
        "design_handoff_pack",
        {
            "work_id": "login-missing",
            "summary": "missing artifact",
            "artifact_ids": f"{brief['artifact_id']}\ndesign-brief-ghost-00000000",
        },
    )
    after = len(_files(rt.design))
    return _run(
        rt,
        "H3",
        "handoff with an unknown artifact is refused and writes nothing",
        "design_handoff_pack",
        "error missing_artifact · missing ['design-brief-ghost-00000000'] · file count unchanged",
        lambda: (
            data.get("error") == "missing_artifact"
            and data.get("missing") == ["design-brief-ghost-00000000"]
            and after == before,
            f"error={data.get('error')} missing={data.get('missing')} files {before}->{after}",
            {"payload": data},
        ),
    )


@case("H4", "handoff refuses other targets, traversal ids and empty ids")
def h4(rt: Runtime) -> Result:
    brief = rt.ctx["brief"]
    before = len(_files(rt.design))
    bad_target = _call(
        rt,
        "design_handoff_pack",
        {
            "work_id": "login",
            "summary": "target",
            "artifact_ids": brief["artifact_id"],
            "handoff_to": "engineering",
        },
    )
    traversal = _call(
        rt,
        "design_handoff_pack",
        {
            "work_id": "login",
            "summary": "traversal",
            "artifact_ids": "../../etc/passwd",
        },
    )
    empty = _call(
        rt,
        "design_handoff_pack",
        {"work_id": "login", "summary": "empty", "artifact_ids": "  "},
    )
    after = len(_files(rt.design))
    codes = {
        "target": bad_target.get("error"),
        "traversal": traversal.get("error"),
        "empty": empty.get("error"),
    }
    return _run(
        rt,
        "H4",
        "handoff refuses other targets, traversal ids and empty ids",
        "design_handoff_pack",
        "engineering → invalid_handoff_target · ../../etc/passwd → invalid_artifact_id · "
        "empty → missing_artifacts · nothing written",
        lambda: (
            codes
            == {
                "target": "invalid_handoff_target",
                "traversal": "invalid_artifact_id",
                "empty": "missing_artifacts",
            }
            and after == before,
            f"codes={codes} files {before}->{after}",
            {"payload": codes},
        ),
    )


# ── fixture ────────────────────────────────────────────────────────────────


def _run_all(
    *, quiet: bool, design: Path, watch: bool = True
) -> tuple[list[Result], dict[str, str], float, str]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    started = time.perf_counter()
    watched = [
        ROOT / "config" / "departments.json",
        ROOT / "config" / "module-registry.json",
        ROOT / "opencode.jsonc",
        ROOT / "profiles" / "08-design" / "SOUL.md",
    ]
    before_hashes = {str(p): _sha_file(p) for p in watched if p.is_file()}
    before_files = set(_files(design)) if design.is_dir() else set()
    results: list[Result] = []
    try:
        client = MCPStdioClient(
            [PYTHON, "-m", "axis_mcp.departments.design_mcp"],
            cwd=ROOT,
            env={
                "SOLOCORP_DESIGN_DIR": str(design),
                "SOLOCORP_DESIGN_NOW": REFERENCE.isoformat(),
            },
            unset_env=("SOLOCORP_BUS_ROOT", "SOLOCORP_DATA_DIR"),
            startup_timeout=60,
        )
        rt = Runtime(client=client, design=design, workdir=design.parent.parent)
        try:
            for case_id, title, fn in CASES:
                result = fn(rt)
                results.append(result)
                if not quiet:
                    print(
                        f"[{result.status:4}] {case_id:3} {title[:60]:60} "
                        f"{result.duration_ms:6.0f}ms"
                        f"{'' if result.status == 'PASS' else '  ← ' + result.actual[:70]}"
                    )
        finally:
            client.close()

        after_hashes = {str(p): _sha_file(p) for p in watched if p.is_file()}
        new_files = (
            sorted(set(_files(design)) - before_files) if design.is_dir() else []
        )
        inside = all(
            path.resolve().is_relative_to(design.resolve()) for path in new_files
        )
        artifacts = sorted(
            path.name for path in _files(design) if path in set(new_files)
        )
        expected_count = 12
        ok = (
            before_hashes == after_hashes
            and inside
            and len(new_files) == expected_count
            and len(artifacts) == expected_count
        )
        results.append(
            Result(
                case_id="X1",
                title="all writes stay under central_bus/design; watched config files unchanged",
                tool="files",
                expectation=(
                    "12 new artifact files, all under central_bus/design/ · "
                    "config/departments.json, config/module-registry.json, opencode.jsonc, "
                    "profiles/08-design/SOUL.md hashes unchanged"
                ),
                actual=(
                    f"new_files={len(new_files)} inside={inside} "
                    f"watched_unchanged={before_hashes == after_hashes} "
                    f"files={artifacts}"
                ),
                status="PASS" if ok else "FAIL",
                detail={
                    "new_files": [str(path.relative_to(design)) for path in new_files],
                    "watched_unchanged": before_hashes == after_hashes,
                },
                root_cause=""
                if ok
                else "a write escaped the design root, a watched config changed, or the "
                "artifact count differs from the 12 success writes",
            )
        )
        if not quiet:
            print(f"[{results[-1].status:4}] X1  {results[-1].title}")
    finally:
        pass

    manifest = {
        rel: _sha_file(ROOT / rel) for rel in PRODUCT_FILES if (ROOT / rel).is_file()
    }
    return results, manifest, round(time.perf_counter() - started, 2), stamp


# ── mutations ──────────────────────────────────────────────────────────────


MUTATIONS: list[dict[str, Any]] = [
    {
        "id": "M1",
        "defect": "a missing brief field is accepted",
        "old": '        if missing:\n            raise DesignError(\n                "missing_field",',
        "new": '        if False:\n            raise DesignError(\n                "missing_field",',
        "flip": ["B3"],
    },
    {
        "id": "M2",
        "defect": "a newline in a field is accepted again",
        "old": (
            "    if text and (\n"
            "        len(text.splitlines()) != 1\n"
            '        or any(unicodedata.category(ch) in {"Cc", "Zl", "Zp"} for ch in text)\n'
            "    ):"
        ),
        "new": "    if False:",
        "flip": ["B4"],
    },
    {
        "id": "M3",
        "defect": "a high finding no longer blocks",
        "old": '    if counts["critical"] or counts["high"]:\n        return "block"',
        "new": '    if False:\n        return "block"',
        "flip": ["A1", "C2"],
    },
    {
        "id": "M4",
        "defect": "any handoff target is accepted",
        "old": "        if target not in HANDOFF_TARGETS:",
        "new": "        if False:",
        "flip": ["H4"],
    },
    {
        "id": "M5",
        "defect": "duplicate token names are accepted",
        "old": "        if name in seen:",
        "new": "        if False:",
        "flip": ["S2"],
    },
    {
        "id": "M6",
        "defect": "a screen without a default state is accepted",
        "old": '        if not any(state.lower() == "default" for state in state_list):',
        "new": "        if False:",
        "flip": ["U2"],
    },
    {
        "id": "M7",
        "defect": "a finding without evidence is accepted",
        "old": '        if not evidence:\n            raise DesignError(\n                "missing_evidence",',
        "new": '        if False:\n            raise DesignError(\n                "missing_evidence",',
        "flip": ["A3"],
    },
]


def _run_harness_statuses() -> dict[str, str]:
    proc = subprocess.run(
        [PYTHON, str(Path(__file__).resolve()), "--json-only"],
        cwd=str(ROOT),
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(
            f"harness exited {proc.returncode}: {proc.stderr.strip()[-600:]}"
        )
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    return payload["statuses"]


def mutate(force: bool = False) -> int:
    source = ROOT / SOURCE
    original = source.read_bytes()
    original_sha = hashlib.sha256(original).hexdigest()
    text = original.decode("utf-8")
    out = ROOT / "bus" / "evidence" / _day() / "design-mcp"
    target = out / "D3-mutation.json"
    if target.exists() and not force:
        print(f"\nrefusing to overwrite {target.relative_to(ROOT)} — use --force")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    try:
        for mutation in MUTATIONS:
            assert text.count(mutation["old"]) == 1, mutation["id"]
            source.write_text(
                text.replace(mutation["old"], mutation["new"], 1), encoding="utf-8"
            )
            try:
                statuses = _run_harness_statuses()
            finally:
                source.write_bytes(original)
            flipped = {cid: statuses.get(cid) for cid in mutation["flip"]}
            others = [v for k, v in statuses.items() if k not in mutation["flip"]]
            pass_ratio = sum(1 for v in others if v == "PASS") / max(len(others), 1)
            ok = all(v == "FAIL" for v in flipped.values()) and pass_ratio >= 0.8
            rows.append(
                {
                    "id": mutation["id"],
                    "defect": mutation["defect"],
                    "flip": mutation["flip"],
                    "observed": flipped,
                    "other_pass_ratio": round(pass_ratio, 3),
                    "ok": ok,
                }
            )
            print(
                f"[{'ok' if ok else 'FAIL':4}] {mutation['id']} {mutation['defect']}: "
                f"{flipped} others_pass={pass_ratio:.0%}"
            )
    finally:
        source.write_bytes(original)

    restored = hashlib.sha256(source.read_bytes()).hexdigest() == original_sha
    payload = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repo_head": _git_head(),
        "source": SOURCE,
        "source_sha256": original_sha,
        "restored": restored,
        "mutations": rows,
        "passed": restored and all(row["ok"] for row in rows),
    }
    (out / "D3-mutation.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(
        f"\nmutations={len(rows)} ok={sum(1 for r in rows if r['ok'])} restored={restored}"
    )
    print(f"evidence: {(out / 'D3-mutation.json').relative_to(ROOT)}")
    print(f"result: {'PASS' if payload['passed'] else 'FAIL'}")
    return 0 if payload["passed"] else 1


# ── reporting ──────────────────────────────────────────────────────────────


def _day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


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
    workdir = Path(tempfile.mkdtemp(prefix="design-d3-verify-", dir="/tmp/opencode"))
    try:
        results, manifest, _, _ = _run_all(quiet=True, design=workdir / "design")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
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
        if rel == "scripts/d3_design_eval.py":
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


def _table(results: list[Result]) -> str:
    rows = "\n".join(
        f"| {r.case_id} | {r.title} | {r.expectation} | {r.actual} | **{r.status}** | "
        f"{r.root_cause or '—'} |"
        for r in results
    )
    return (
        "| # | งานที่สั่ง | คาดว่าได้อะไร | ได้จริงอะไร | ผล | พังเพราะอะไร (root cause) |\n"
        "|:--|:--|:--|:--|:--:|:--|\n" + rows
    )


def _mutation_section(out: Path) -> str:
    path = out / "D3-mutation.json"
    if not path.is_file():
        return (
            "> **Not run yet.** `python scripts/d3_design_eval.py --mutate` writes "
            "`D3-mutation.json`; the next green run embeds the table here.\n"
        )
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = "\n".join(
        f"| {row['id']} | {row['defect']} | {', '.join(row['flip'])} | "
        f"{row['other_pass_ratio']:.0%} | **{'ok' if row['ok'] else 'FAIL'}** |"
        for row in payload["mutations"]
    )
    return (
        f"Source `{payload['source']}` · sha256 `{payload['source_sha256'][:16]}…` · "
        f"restored `{payload['restored']}`\n\n"
        "| Id | Injected defect | Must flip | Other cases pass | Verdict |\n"
        "|:--|:--|:--|:--:|:--:|\n" + rows + "\n"
    )


def _doc(
    results: list[Result], manifest: dict[str, str], stamp: str, duration: float
) -> str:
    day = _day()
    out = ROOT / "bus" / "evidence" / day / "design-mcp"
    passed = sum(1 for r in results if r.status == "PASS")
    failed = [r for r in results if r.status == "FAIL"]
    refusals = [r for r in results if r.case_id in REFUSAL_CASE_IDS]
    successes = [r for r in results if r not in refusals]
    failures = (
        "\n".join(
            f"| {r.case_id} | {r.title} | {r.actual} | {r.root_cause or '(see detail)'} |"
            for r in failed
        )
        or "| — | ไม่มี FAIL ในรอบนี้ (ทุก case ตรงกับ expectation ที่ประกาศไว้ก่อนเรียก) | — | — |"
    )
    manifest_rows = "\n".join(
        f"| `{rel}` | `{digest}` |" for rel, digest in sorted(manifest.items())
    )
    notes = "\n".join(f"- {n}" for n in HARNESS_NOTES)
    return f"""# D3 — Design MCP ({day})

> **Evaluated:** `{_git_head()}` · **Date:** {datetime.now(timezone.utc).isoformat()} · **Harness:** `scripts/d3_design_eval.py` · **Duration:** {duration:.1f}s
>
> **Status: maker evidence, not an approval.** An independent checker must replay and sign.
> **D1:** `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` · **D2:** `scripts/verify-design.py` · **D4:** `docs/runbooks/DESIGN-MCP.md`

## 1. Summary

- **Cases:** {len(results)} · **PASS:** {passed} · **FAIL:** {len(failed)}
- **Success paths:** {len(successes)} · **Refusal paths:** {len(refusals)}
- **Exit code:** `{0 if not failed else 1}`
- **Method:** real MCP stdio (`python -m axis_mcp.departments.design_mcp`) against the
  worktree's `central_bus/design/` with `SOLOCORP_DESIGN_NOW` pinned to 2026-12-20T12:00Z.
  Every expectation is declared before the call. Success cases leave real artifact
  files (id + sha256 below); refusal cases assert the error code **and** that the file
  count did not change.

## 2. What was evaluated

| File | SHA-256 |
|:--|:--|
{manifest_rows}

## 3. Results — expected vs actual ({len(results)} cases)

{_table(results)}

## 4. Failures and root causes

| # | Case | Actual | Root cause / next action |
|:--|:--|:--|:--|
{failures}

> Note: a **FAIL** verdict means the tool disagreed with the expectation declared before
> the call. A refusal case that returns the right error is a **PASS** — it is a failure
> path of the tool, not a failure of the evaluation.

## 5. Harness iterations

{notes}

## 6. Mutation check — the guards go red when a defect returns

{_mutation_section(out)}

## 7. Artifacts on disk (verifiable)

All artifacts named in the table exist under `central_bus/design/` in this worktree.
Re-hash one with::

    sha256sum central_bus/design/<folder>/<artifact-id>.md

## 8. Known limitations (not D3 failures)

- Accessibility review is advisory: the tool runs no automated check and
  `no_findings_recorded` is never reported as a pass.
- `handoff_to` accepts only `cto` (CEO-confirmed 2026-12-20; opening it later is a scope change).
- Concurrency is not exercised (cases run sequentially).
- The department is registered as an operational department in `config/departments.json`
  (mcp `design`) and as module `design` in `config/module-registry.json` (ADR-049,
  2026-12-28); the module is registered `disabled` by default and is enabled from the MCP hub.
- Artifact ids carry a random 8-hex suffix, so a replay produces new ids; `--verify-against`
  compares verdicts, expectations and source hashes, not artifact ids.

## 9. Reproduce

```bash
cd /tmp/opencode/design-mcp            # or the repo root after merge
source /data/projects/Lab-solocorp-os2.4/.venv/bin/activate
export PYTHONPATH=.
python scripts/d3_design_eval.py                       # evaluate; writes no evidence files (writes 12 new artifacts under central_bus/design/)
python scripts/d3_design_eval.py --write-evidence      # record after a code commit
python scripts/d3_design_eval.py --mutate              # 7 defects must flip their cases
python scripts/d3_design_eval.py --verify-against bus/evidence/{day}/design-mcp/D3-eval.json
```

A plain run never overwrites recorded evidence; `--write-evidence` refuses without `--force`.

## 10. Independent check

| Field | Value |
|:--|:--|
| Checker | _(pending — ต้องเป็นคนละตัวกับ maker)_ |
| Re-run timestamp | _(pending)_ |
| Cases compared | _(pending)_ |
| Verdict | _(pending)_ |
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-against", type=Path)
    parser.add_argument("--mutate", action="store_true")
    parser.add_argument("--json-only", action="store_true")
    parser.add_argument(
        "--write-evidence",
        action="store_true",
        help="record eval/doc under bus/evidence/<day>/design-mcp/",
    )
    parser.add_argument(
        "--force", action="store_true", help="allow --write-evidence to overwrite"
    )
    args = parser.parse_args()
    if args.verify_against:
        return verify_against(args.verify_against)
    if args.mutate:
        return mutate(force=args.force)

    if args.json_only:
        workdir = Path(tempfile.mkdtemp(prefix="design-d3-json-", dir="/tmp/opencode"))
        try:
            results, _, _, _ = _run_all(quiet=True, design=workdir / "design")
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
        print(
            json.dumps(
                {"statuses": {r.case_id: r.status for r in results}}, ensure_ascii=False
            )
        )
        return 0 if all(r.status == "PASS" for r in results) else 1

    design = ROOT / "central_bus" / "design"
    results, manifest, duration, stamp = _run_all(quiet=False, design=design)
    passed = sum(1 for r in results if r.status == "PASS")
    failed = [r for r in results if r.status == "FAIL"]
    out = ROOT / "bus" / "evidence" / _day() / "design-mcp"
    if not args.write_evidence:
        print(
            f"\ncases={len(results)} pass={passed} fail={len(failed)} · {duration:.1f}s"
        )
        print("evidence: not written (a plain run never overwrites recorded evidence)")
        print("result:   " + ("PASS" if not failed else "FAIL"))
        return 0 if not failed else 1
    if (out / "D3-eval.json").exists() and not args.force:
        print(
            f"\nrefusing to overwrite {out.relative_to(ROOT)}/D3-eval.json — use --force"
        )
        return 1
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
    (out / "D3-eval.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    (out / "D3-eval.log").write_text(
        "\n".join(f"[{r.status:4}] {r.case_id} {r.title}: {r.actual}" for r in results)
        + f"\n\nresult: {'PASS' if not failed else 'FAIL'}\n",
        encoding="utf-8",
    )
    (out / "D3-table.md").write_text(_table(results) + "\n", encoding="utf-8")
    doc_path = out / "D3-design-mcp.md"
    doc_path.write_text(_doc(results, manifest, stamp, duration), encoding="utf-8")
    print(f"\ncases={len(results)} pass={passed} fail={len(failed)} · {duration:.1f}s")
    print(f"evidence: {out.relative_to(ROOT)}")
    print(f"doc:      {doc_path.relative_to(ROOT)}")
    print(f"result:   {'PASS' if not failed else 'FAIL'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

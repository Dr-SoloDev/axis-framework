#!/usr/bin/env python3
"""D3 evaluation harness for the CAIO MCP.

D3 asks whether the AI-operations answers are right at the edges: a corrupt
routing policy, a null primary, cross-source dedupe that cannot be proven, a
bad JSONL line, an expired quota lock, an unconfigured provider, an override
that must refuse (lock, TTL, thrash, active), a revert that restores the
previous chain, and a bus handoff that must fail loudly on a dead bus while
still working against a real HTTP bus.

Every case declares its expectation before the call. The last cases hash the
provider config and routing policy before and after the run to prove that the
write-capable tools never touched them.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/d3_caio_eval.py
    PYTHONPATH=. .venv/bin/python3 scripts/d3_caio_eval.py --verify-against <eval.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.mcp_stdio import MCPStdioClient, MCPStdioError  # noqa: E402

PYTHON = sys.executable
DEAD_BUS = "http://127.0.0.1:1"
PRODUCT_FILES = [
    "axis_mcp/caio/tools.py",
    "axis_mcp/caio/override.py",
    "axis_mcp/caio/server.py",
    "config/model-routing.json",
    "scripts/verify-caio.py",
    "scripts/d3_caio_eval.py",
    "opencode.jsonc",
    "tests/test_caio_mcp.py",
    "tests/test_caio_override.py",
    "tests/test_caio_health.py",
]

HARNESS_NOTES = [
    "Run #1 (2026-12-05) had two FAILs, both harness bugs, not product bugs: "
    "A2 wrongly expected routing to be unavailable when the data copy is hidden "
    "(the shipped config/model-routing.json asset is the documented fallback), and "
    "P3 re-added SOLOCORP_PROVIDER_API_KEY after asking for it to be unset. Both "
    "expectations/env handling were fixed; the tools behaved as designed.",
    "Checker round 1 (2026-12-06, independent Reality Checker) signed D1/D2/D3 with "
    "non-blocking findings F1-F8. Addressed here: F3 forced-apply success path "
    "(O3b), F4 real probe against a local HTTP server (P5), F5 the real busd "
    "contract (B6, uvicorn subprocess with an isolated DB), F6 TTL 0/-5 and "
    "revert-without-override (O2, O8), F8 the D3 doc is only rewritten with "
    "--update-doc. F1 (durable evidence copy) and F7 (D1 metadata) are fixed in "
    "the docs; F2 was a stale HEAD in the D3 header, regenerated.",
    "B6 lesson: central_bus db_path is CWD-relative, so the busd subprocess must "
    "receive CENTRAL_BUS_DB_PATH; without it a test would write to the real "
    "central_bus/bus.db (observed once: the fact upserted at version 2).",
    "Checker D4 finding F4 (X1 hash scope) is addressed: X1 now hashes "
    "provider.credentials.json and opencode.jsonc too, and P3 restores the "
    "seeded credential instead of deleting it.",
    "R7: a null primary is rejected as invalid_data by _load_routes, so the "
    "`route['primary'] is None` branch in caio_route_optimal_model is unreachable "
    "(dead code). Noted, not blocking.",
    "O9: reverting an override that replaced an already-expired document restores "
    "that expired document (restored_previous=true, active=false). This matches "
    "the revert docstring; the second revert removes it.",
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
    root: Path
    files: dict[str, Path]
    fake: "FakeBus"
    before: dict[str, str]


CASES: list[tuple[str, str, Callable[[Runtime], Result]]] = []


def case(case_id: str, title: str) -> Callable[[Callable[[Runtime], Result]], Any]:
    def register(fn: Callable[[Runtime], Result]) -> Callable[[Runtime], Result]:
        CASES.append((case_id, title, fn))
        return fn

    return register


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.isoformat()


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


def call(rt: Runtime, name: str, arguments: dict[str, Any] | None = None) -> Any:
    return _decode(rt.client.call_tool(name, arguments or {}))


def _r(
    case_id: str,
    title: str,
    tool: str,
    expectation: str,
    ok: bool,
    actual: str,
    detail: dict[str, Any] | None = None,
    root_cause: str = "",
) -> Result:
    return Result(
        case_id=case_id,
        title=title,
        tool=tool,
        expectation=expectation,
        actual=actual,
        status="PASS" if ok else "FAIL",
        detail=detail or {},
        root_cause=root_cause,
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def _swap(path: Path, content: str) -> Iterator[None]:
    original = path.read_bytes() if path.is_file() else None
    path.write_text(content, encoding="utf-8")
    try:
        yield
    finally:
        if original is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(original)


@contextmanager
def _hide(path: Path) -> Iterator[None]:
    hidden = path.with_suffix(path.suffix + ".hidden")
    path.rename(hidden)
    try:
        yield
    finally:
        hidden.rename(path)


# ── Fixtures ───────────────────────────────────────────────────────────


def _seed(root: Path) -> dict[str, Path]:
    config = root / "config"
    config.mkdir(parents=True)
    routing = config / "model-routing.json"
    routing.write_text(
        json.dumps(
            {
                "routes": {
                    "coding": {
                        "primary": "prov/alpha",
                        "fallbacks": ["prov/beta"],
                        "reason": "d3 coding",
                    },
                    "reasoning": {
                        "primary": "prov/gamma",
                        "fallbacks": ["prov/alpha"],
                        "reason": "d3 reasoning",
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    provider = config / "provider.json"
    provider.write_text(
        json.dumps(
            {
                "provider": "testprov",
                "model": "test-model",
                "base_url": DEAD_BUS,
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
            }
        ),
        encoding="utf-8",
    )
    bus = root / "bus" / "system"
    bus.mkdir(parents=True)
    stamp = _iso(_now())
    ledger = bus / "token-ledger.jsonl"
    ledger.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "ts": stamp,
                        "session_id": "ses_d3_shared",
                        "agent": "coo-kit",
                        "model": "m1",
                        "requests": 1,
                        "input": 100,
                        "output": 50,
                        "cost": 0.5,
                        "ok": True,
                    }
                ),
                json.dumps(
                    {
                        "ts": stamp,
                        "session_id": "ses_d3_second",
                        "agent": "cto",
                        "model": "m2",
                        "requests": 1,
                        "input": 10,
                        "output": 5,
                        "cost": 0.25,
                        "ok": True,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    usage = root / "central_bus" / "content" / "llm-usage.jsonl"
    usage.parent.mkdir(parents=True)
    usage.write_text(
        json.dumps(
            {
                "timestamp": stamp,
                "session_id": "ses_d3_shared",
                "provider": "testprov",
                "model": "m1",
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                "cost_usd": 0.5,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    credentials = config / "provider.credentials.json"
    credentials.write_text(
        json.dumps({"SOLOCORP_PROVIDER_API_KEY": "d3-file-secret"}),
        encoding="utf-8",
    )
    quota = bus / "llm_quota.json"
    quota.write_text(
        json.dumps(
            {
                "locked_until_ms": int(time.time() * 1000) + 600_000,
                "reason": "429 rate limited",
                "model": "prov/alpha",
            }
        ),
        encoding="utf-8",
    )
    return {
        "routing": routing,
        "provider": provider,
        "ledger": ledger,
        "usage": usage,
        "quota": quota,
        "credentials": credentials,
        "override": root / "bus" / "system" / "model-override.json",
    }


class FakeBus:
    """A real HTTP server that records what CAIO posts to /v1/facts."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.mode = "ok"
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802 (stdlib naming)
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length)
                try:
                    body = json.loads(raw or b"{}")
                except json.JSONDecodeError:
                    body = {"raw": raw.decode("utf-8", "replace")[:200]}
                outer.requests.append(
                    {
                        "path": self.path,
                        "headers": {
                            key.lower(): value for key, value in self.headers.items()
                        },
                        "body": body,
                    }
                )
                if outer.mode == "error":
                    payload = json.dumps({"detail": "fact rejected"}).encode()
                    self.send_response(422)
                else:
                    payload = json.dumps(
                        {"version": 7, "updated_at": "2026-12-06T00:00:00+00:00"}
                    ).encode()
                    self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
                outer.requests.append(
                    {
                        "path": self.path,
                        "headers": {
                            key.lower(): value for key, value in self.headers.items()
                        },
                        "body": None,
                    }
                )
                if self.path.endswith("/models") and outer.mode == "ok":
                    payload = json.dumps({"data": [{"id": "test-model"}]}).encode()
                    self.send_response(200)
                elif self.path.endswith("/models") and outer.mode == "probe_error":
                    payload = json.dumps({"detail": "invalid token"}).encode()
                    self.send_response(401)
                else:
                    payload = b"{}"
                    self.send_response(404)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args: Any) -> None:
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _spawn(
    root: Path, overrides: dict[str, str] | None = None, unset: tuple[str, ...] = ()
) -> MCPStdioClient:
    env = {
        "SOLOCORP_DATA_DIR": str(root),
        "SOLOCORP_PROVIDER_API_KEY": "d3-test-secret",
        "SOLOCORP_API_KEY": "d3-test-key",
        "SOLOCORP_BUS_URL": DEAD_BUS,
    }
    env.update(overrides or {})
    for key in unset:
        env.pop(key, None)
    return MCPStdioClient(
        [PYTHON, "-m", "axis_mcp.caio.server"],
        cwd=ROOT,
        env=env,
        unset_env=(
            "SOLOCORP_LLM_DAILY_REQUESTS",
            "SOLOCORP_LLM_DAILY_OUTPUT_TOKENS",
            "SOLOCORP_LLM_DAILY_COST_USD",
            *unset,
        ),
        startup_timeout=60,
    )


# ── Cases: identity ────────────────────────────────────────────────────


@case("A1", "department info advertises all 9 tools and its phase")
def a1(rt: Runtime) -> Result:
    info = call(rt, "caio_department_info")
    tools = info.get("tools") or []
    ok = (
        len(tools) == 9
        and info.get("head") == "คิว (Q)"
        and info.get("planned") is True
        and str(info.get("phase") or "").startswith("2B")
    )
    return _r(
        "A1",
        "department info advertises all 9 tools and its phase",
        "caio_department_info",
        "tools=9 · head=คิว (Q) · planned=true · phase starts 2B",
        ok,
        f"tools={len(tools)} head={info.get('head')} phase={info.get('phase')}",
    )


@case("A2", "missing data sources are unavailable; shipped policy assets stay readable")
def a2(rt: Runtime) -> Result:
    paths = list(rt.files.values())
    hidden = [path for path in paths if path.is_file()]
    for path in hidden:
        path.rename(path.with_suffix(path.suffix + ".hidden"))
    try:
        info = call(rt, "caio_department_info")
    finally:
        for path in hidden:
            path.with_suffix(path.suffix + ".hidden").rename(path)
    sources = info.get("sources") or {}
    unavailable = sorted(
        name for name, item in sources.items() if not item.get("available")
    )
    available = sorted(name for name, item in sources.items() if item.get("available"))
    ok = unavailable == ["app_usage", "provider_config", "quota", "token_ledger"] and (
        available == ["model_prices", "model_routing"]
    )
    return _r(
        "A2",
        "missing data sources are unavailable; shipped policy assets stay readable",
        "caio_department_info",
        "data sources false when absent · routing/prices stay available via the repo asset",
        ok,
        f"unavailable={unavailable} available={available}",
    )


# ── Cases: routing ────────────────────────────────────────────────────


@case("R1", "a known kind returns the policy route without applying it")
def r1(rt: Runtime) -> Result:
    route = call(rt, "caio_route_optimal_model", {"task_kind": "coding"})
    ok = (
        route.get("primary") == "prov/alpha"
        and route.get("fallbacks") == ["prov/beta"]
        and route.get("applied") is False
    )
    return _r(
        "R1",
        "a known kind returns the policy route without applying it",
        "caio_route_optimal_model",
        "primary=prov/alpha · fallbacks=[prov/beta] · applied=false",
        ok,
        f"primary={route.get('primary')} applied={route.get('applied')}",
    )


@case("R2", "an unknown kind is refused, not guessed")
def r2(rt: Runtime) -> Result:
    route = call(rt, "caio_route_optimal_model", {"task_kind": "marketing"})
    ok = (
        route.get("status") == "unknown"
        and route.get("applied") is False
        and route.get("supported") == ["coding", "reasoning"]
    )
    return _r(
        "R2",
        "an unknown kind is refused, not guessed",
        "caio_route_optimal_model",
        "status=unknown · applied=false · supported=[coding, reasoning]",
        ok,
        f"status={route.get('status')} supported={route.get('supported')}",
    )


@case("R3", "a mixed brief follows the documented keyword priority")
def r3(rt: Runtime) -> Result:
    route = call(rt, "caio_route_optimal_model", {"brief": "write code and สรุปให้หน่อย"})
    ok = route.get("task_kind") == "coding"
    return _r(
        "R3",
        "a mixed brief follows the documented keyword priority",
        "caio_route_optimal_model",
        "brief with code + สรุป → coding (coding is checked first)",
        ok,
        f"task_kind={route.get('task_kind')}",
    )


@case("R4", "an empty request returns unknown with an empty kind")
def r4(rt: Runtime) -> Result:
    route = call(rt, "caio_route_optimal_model", {})
    ok = route.get("status") == "unknown" and route.get("task_kind") == ""
    return _r(
        "R4",
        "an empty request returns unknown with an empty kind",
        "caio_route_optimal_model",
        "status=unknown · task_kind=''",
        ok,
        f"status={route.get('status')} kind={route.get('task_kind')!r}",
    )


@case("R5", "a corrupt routing policy is invalid_data")
def r5(rt: Runtime) -> Result:
    with _swap(rt.files["routing"], "{not json"):
        route = call(rt, "caio_route_optimal_model", {"task_kind": "coding"})
    ok = route.get("error") == "invalid_data"
    return _r(
        "R5",
        "a corrupt routing policy is invalid_data",
        "caio_route_optimal_model",
        "error=invalid_data",
        ok,
        f"error={route.get('error')}",
    )


@case("R6", "a null primary is invalid policy, not a guess")
def r6(rt: Runtime) -> Result:
    document = json.loads(rt.files["routing"].read_text(encoding="utf-8"))
    document["routes"]["coding"]["primary"] = None
    with _swap(rt.files["routing"], json.dumps(document)):
        route = call(rt, "caio_route_optimal_model", {"task_kind": "coding"})
    ok = route.get("error") == "invalid_data"
    return _r(
        "R6",
        "a null primary is invalid policy, not a guess",
        "caio_route_optimal_model",
        "error=invalid_data (the unknown branch is unreachable dead code)",
        ok,
        f"error={route.get('error')}",
        root_cause="" if ok else "expected a refusal instead of a model guess",
    )


# ── Cases: quota ─────────────────────────────────────────────────────


@case("Q1", "cross-source usage is deduped only when provable")
def q1(rt: Runtime) -> Result:
    quota = call(rt, "caio_model_quota", {})
    today = (quota.get("usage") or {}).get("today") or {}
    dedupe = (quota.get("dedupe") or {}).get("today") or {}
    ok = (
        today.get("requests") == 2
        and today.get("tokens") == 165
        and today.get("total_cost_usd") == 0.75
        and dedupe.get("duplicates_removed") == 1
        and quota.get("overlap_risk") is False
    )
    return _r(
        "Q1",
        "cross-source usage is deduped only when provable",
        "caio_model_quota",
        "requests=2 · tokens=165 · cost=0.75 · duplicates=1 · no overlap risk",
        ok,
        f"today={today} dupes={dedupe.get('duplicates_removed')}",
    )


@case("Q2", "unprovable overlap returns null, never a wrong sum")
def q2(rt: Runtime) -> Result:
    with rt.files["usage"].open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "timestamp": _iso(_now()),
                    "model": "m3",
                    "usage": {"prompt_tokens": 7, "completion_tokens": 3},
                }
            )
            + "\n"
        )
    try:
        quota = call(rt, "caio_model_quota", {})
    finally:
        lines = rt.files["usage"].read_text(encoding="utf-8").splitlines()
        rt.files["usage"].write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    ok = (
        quota.get("overlap_risk") is True
        and (quota.get("usage") or {}).get("today") is None
    )
    return _r(
        "Q2",
        "unprovable overlap returns null, never a wrong sum",
        "caio_model_quota",
        "overlap_risk=true · usage.today=null",
        ok,
        f"risk={quota.get('overlap_risk')} today={(quota.get('usage') or {}).get('today')}",
    )


@case("Q3", "a single source is summed without fake dedupe")
def q3(rt: Runtime) -> Result:
    with _hide(rt.files["usage"]):
        quota = call(rt, "caio_model_quota", {})
    today = (quota.get("usage") or {}).get("today") or {}
    reason = ((quota.get("dedupe") or {}).get("today") or {}).get("reason") or ""
    ok = (
        today.get("requests") == 2
        and today.get("tokens") == 165
        and "single source" in reason
    )
    return _r(
        "Q3",
        "a single source is summed without fake dedupe",
        "caio_model_quota",
        "ledger only → requests=2 · tokens=165 · reason mentions single source",
        ok,
        f"today={today} reason={reason[:40]}",
    )


@case("Q4", "a bad JSONL line is counted, not fatal")
def q4(rt: Runtime) -> Result:
    original = rt.files["ledger"].read_text(encoding="utf-8")
    rt.files["ledger"].write_text(original + "{broken line\n", encoding="utf-8")
    try:
        quota = call(rt, "caio_model_quota", {})
    finally:
        rt.files["ledger"].write_text(original, encoding="utf-8")
    bad = ((quota.get("by_source") or {}).get("token-ledger") or {}).get("bad_lines")
    ok = quota.get("status") == "ok" and bad == 1
    return _r(
        "Q4",
        "a bad JSONL line is counted, not fatal",
        "caio_model_quota",
        "status=ok · token-ledger bad_lines=1",
        ok,
        f"status={quota.get('status')} bad={bad}",
    )


@case("Q5", "a model filter normalises the provider prefix")
def q5(rt: Runtime) -> Result:
    quota = call(rt, "caio_model_quota", {"model": "prov/m1"})
    today = ((quota.get("by_source") or {}).get("token-ledger") or {}).get(
        "today"
    ) or {}
    ok = today.get("requests") == 1 and today.get("tokens") == 150
    return _r(
        "Q5",
        "a model filter normalises the provider prefix",
        "caio_model_quota",
        "model=prov/m1 matches m1 → ledger today requests=1 · tokens=150",
        ok,
        f"requests={today.get('requests')} tokens={today.get('tokens')}",
    )


@case("Q6", "an expired quota lock is not reported as locked")
def q6(rt: Runtime) -> Result:
    expired = json.dumps(
        {
            "locked_until_ms": int(time.time() * 1000) - 1000,
            "reason": "429 old",
            "model": "prov/alpha",
        }
    )
    with _swap(rt.files["quota"], expired):
        quota = call(rt, "caio_model_quota", {})
    lock = quota.get("lock") or {}
    ok = lock.get("locked") is False
    return _r(
        "Q6",
        "an expired quota lock is not reported as locked",
        "caio_model_quota",
        "lock.locked=false",
        ok,
        f"locked={lock.get('locked')}",
    )


@case("Q7", "unset limits are null, never invented")
def q7(rt: Runtime) -> Result:
    quota = call(rt, "caio_model_quota", {})
    ok = quota.get("limits") is None and quota.get("limits_source") == "unset"
    return _r(
        "Q7",
        "unset limits are null, never invented",
        "caio_model_quota",
        "limits=null · limits_source=unset",
        ok,
        f"limits={quota.get('limits')} source={quota.get('limits_source')}",
    )


@case("Q8", "no usage source at all is missing_data")
def q8(rt: Runtime) -> Result:
    with _hide(rt.files["usage"]), _hide(rt.files["ledger"]):
        quota = call(rt, "caio_model_quota", {})
    ok = quota.get("error") == "missing_data"
    return _r(
        "Q8",
        "no usage source at all is missing_data",
        "caio_model_quota",
        "error=missing_data",
        ok,
        f"error={quota.get('error')}",
    )


@case("Q9", "an entry without cost keeps the total honest")
def q9(rt: Runtime) -> Result:
    original = rt.files["ledger"].read_text(encoding="utf-8")
    rt.files["ledger"].write_text(
        original
        + json.dumps(
            {
                "ts": _iso(_now()),
                "session_id": "ses_nocost",
                "model": "m9",
                "requests": 1,
                "input": 5,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        audit = call(rt, "caio_audit_token_usage", {})
    finally:
        rt.files["ledger"].write_text(original, encoding="utf-8")
    combined = audit.get("combined") or {}
    ok = (
        combined.get("total_cost_usd") == 0.75
        and combined.get("cost_complete") is False
        and combined.get("unknown_cost_entries") == 1
    )
    return _r(
        "Q9",
        "an entry without cost keeps the total honest",
        "caio_audit_token_usage",
        "cost=0.75 known · cost_complete=false · unknown=1",
        ok,
        f"cost={combined.get('total_cost_usd')} complete={combined.get('cost_complete')}",
    )


@case("Q10", "a negative cost is treated as unknown, not subtracted")
def q10(rt: Runtime) -> Result:
    original = rt.files["ledger"].read_text(encoding="utf-8")
    rt.files["ledger"].write_text(
        original
        + json.dumps(
            {
                "ts": _iso(_now()),
                "session_id": "ses_neg",
                "model": "m8",
                "requests": 1,
                "input": 5,
                "cost": -5,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        audit = call(rt, "caio_audit_token_usage", {})
    finally:
        rt.files["ledger"].write_text(original, encoding="utf-8")
    combined = audit.get("combined") or {}
    ok = (
        combined.get("total_cost_usd") == 0.75
        and combined.get("unknown_cost_entries") == 1
    )
    return _r(
        "Q10",
        "a negative cost is treated as unknown, not subtracted",
        "caio_audit_token_usage",
        "cost stays 0.75 · unknown_cost_entries=1",
        ok,
        f"cost={combined.get('total_cost_usd')} unknown={combined.get('unknown_cost_entries')}",
    )


# ── Cases: audit ─────────────────────────────────────────────────────


@case("U1", "days below one is clamped to one")
def u1(rt: Runtime) -> Result:
    audit = call(rt, "caio_audit_token_usage", {"days": 0})
    ok = audit.get("days") == 1
    return _r(
        "U1",
        "days below one is clamped to one",
        "caio_audit_token_usage",
        "days=0 → days=1",
        ok,
        f"days={audit.get('days')}",
    )


@case("U2", "days above a year is clamped to 366")
def u2(rt: Runtime) -> Result:
    audit = call(rt, "caio_audit_token_usage", {"days": 9999})
    ok = audit.get("days") == 366
    return _r(
        "U2",
        "days above a year is clamped to 366",
        "caio_audit_token_usage",
        "days=9999 → days=366",
        ok,
        f"days={audit.get('days')}",
    )


@case("U3", "audit reports per-source and deduped totals together")
def u3(rt: Runtime) -> Result:
    audit = call(rt, "caio_audit_token_usage", {"days": 7})
    combined = audit.get("combined") or {}
    by_source = audit.get("by_source") or {}
    ok = (
        combined.get("requests") == 2
        and audit.get("duplicates_removed") == 1
        and (by_source.get("token-ledger") or {}).get("entries") == 2
        and (by_source.get("app-usage") or {}).get("entries") == 1
    )
    return _r(
        "U3",
        "audit reports per-source and deduped totals together",
        "caio_audit_token_usage",
        "combined requests=2 · duplicates=1 · ledger entries=2 · app entries=1",
        ok,
        f"combined={combined.get('requests')} dupes={audit.get('duplicates_removed')}",
    )


# ── Cases: provider ───────────────────────────────────────────────────


@case("P1", "a missing provider config is unconfigured")
def p1(rt: Runtime) -> Result:
    with _hide(rt.files["provider"]):
        provider = call(rt, "caio_provider_health", {})
    ok = (
        provider.get("status") == "unconfigured"
        and provider.get("network_called") is False
    )
    return _r(
        "P1",
        "a missing provider config is unconfigured",
        "caio_provider_health",
        "status=unconfigured · network_called=false",
        ok,
        f"status={provider.get('status')}",
    )


@case("P2", "a corrupt provider config is invalid_data")
def p2(rt: Runtime) -> Result:
    with _swap(rt.files["provider"], "{not json"):
        provider = call(rt, "caio_provider_health", {})
    ok = provider.get("error") == "invalid_data"
    return _r(
        "P2",
        "a corrupt provider config is invalid_data",
        "caio_provider_health",
        "error=invalid_data",
        ok,
        f"error={provider.get('error')}",
    )


@case("P3", "a credential can come from the 0600 file instead of env")
def p3(rt: Runtime) -> Result:
    credentials = rt.files["credentials"]
    original = credentials.read_bytes() if credentials.is_file() else None
    try:
        credentials.write_text(
            json.dumps({"SOLOCORP_PROVIDER_API_KEY": "file-secret"}), encoding="utf-8"
        )
        with _spawn(rt.root, unset=("SOLOCORP_PROVIDER_API_KEY",)) as client:
            provider = _decode(client.call_tool("caio_provider_health", {}))
    finally:
        if original is None:
            credentials.unlink(missing_ok=True)
        else:
            credentials.write_bytes(original)
    ok = (
        provider.get("status") == "configured"
        and provider.get("credential_source") == "file"
    )
    return _r(
        "P3",
        "a credential can come from the 0600 file instead of env",
        "caio_provider_health",
        "status=configured · credential_source=file",
        ok,
        f"status={provider.get('status')} source={provider.get('credential_source')}",
    )


@case("P4", "a probe without base_url is skipped, not called")
def p4(rt: Runtime) -> Result:
    document = json.loads(rt.files["provider"].read_text(encoding="utf-8"))
    document["base_url"] = ""
    with _swap(rt.files["provider"], json.dumps(document)):
        provider = call(rt, "caio_provider_health", {"probe": True})
    ok = provider.get("probe") == "skipped" and provider.get("network_called") is False
    return _r(
        "P4",
        "a probe without base_url is skipped, not called",
        "caio_provider_health",
        "probe=skipped · network_called=false",
        ok,
        f"probe={provider.get('probe')} network={provider.get('network_called')}",
    )


@case("P5", "an explicit probe really calls the provider and reports it")
def p5(rt: Runtime) -> Result:
    document = json.loads(rt.files["provider"].read_text(encoding="utf-8"))
    document["base_url"] = rt.fake.url
    before = len(rt.fake.requests)
    with _swap(rt.files["provider"], json.dumps(document)):
        provider = call(rt, "caio_provider_health", {"probe": True})
    request = rt.fake.requests[before] if len(rt.fake.requests) > before else {}
    headers = request.get("headers") or {}
    ok = (
        provider.get("network_called") is True
        and provider.get("ok") is True
        and provider.get("http_status") == 200
        and provider.get("latency_ms") is not None
        and request.get("path") == "/models"
        and headers.get("authorization") == "Bearer d3-test-secret"
    )
    return _r(
        "P5",
        "an explicit probe really calls the provider and reports it",
        "caio_provider_health",
        "probe=true → GET /models · 200 · network_called=true · latency reported",
        ok,
        f"network={provider.get('network_called')} status={provider.get('http_status')} "
        f"path={request.get('path')}",
    )


@case("P6", "a probe HTTP error is surfaced with its status")
def p6(rt: Runtime) -> Result:
    document = json.loads(rt.files["provider"].read_text(encoding="utf-8"))
    document["base_url"] = rt.fake.url
    rt.fake.mode = "probe_error"
    try:
        with _swap(rt.files["provider"], json.dumps(document)):
            provider = call(rt, "caio_provider_health", {"probe": True})
    finally:
        rt.fake.mode = "ok"
    ok = (
        provider.get("network_called") is True
        and provider.get("ok") is False
        and provider.get("http_status") == 401
    )
    return _r(
        "P6",
        "a probe HTTP error is surfaced with its status",
        "caio_provider_health",
        "probe=true → 401 · ok=false · http_status=401 · network_called=true",
        ok,
        f"ok={provider.get('ok')} http={provider.get('http_status')} "
        f"network={provider.get('network_called')}",
    )


@case("P7", "a probe connection failure is reported, not raised")
def p7(rt: Runtime) -> Result:
    provider = call(rt, "caio_provider_health", {"probe": True})  # base_url = dead port
    ok = (
        provider.get("network_called") is True
        and provider.get("ok") is False
        and isinstance(provider.get("error"), str)
        and "http_status" not in provider
    )
    return _r(
        "P7",
        "a probe connection failure is reported, not raised",
        "caio_provider_health",
        "probe to a closed port → ok=false · error string · no http_status",
        ok,
        f"ok={provider.get('ok')} error={str(provider.get('error'))[:40]}",
    )


# ── Cases: override ──────────────────────────────────────────────────


@case("O1", "apply refuses without a 429/402 quota lock")
def o1(rt: Runtime) -> Result:
    with _hide(rt.files["quota"]):
        result = call(rt, "caio_apply_route", {"task_kind": "coding"})
        forced = call(rt, "caio_apply_route", {"task_kind": "coding", "force": True})
    ok = (
        result.get("error") == "LOCK_REQUIRED"
        and forced.get("error") == "FORCE_REASON_REQUIRED"
    )
    return _r(
        "O1",
        "apply refuses without a 429/402 quota lock",
        "caio_apply_route",
        "no lock → LOCK_REQUIRED · force without reason → FORCE_REASON_REQUIRED",
        ok,
        f"no_lock={result.get('error')} forced={forced.get('error')}",
    )


@case("O2", "apply refuses an unknown kind and an out-of-range TTL")
def o2(rt: Runtime) -> Result:
    kind = call(rt, "caio_apply_route", {"task_kind": "sales"})
    high = call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 181})
    zero = call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 0})
    negative = call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": -5})
    ok = (
        kind.get("error") == "UNKNOWN_TASK_KIND"
        and high.get("error") == "INVALID_TTL"
        and zero.get("error") == "INVALID_TTL"
        and negative.get("error") == "INVALID_TTL"
    )
    return _r(
        "O2",
        "apply refuses an unknown kind and an out-of-range TTL",
        "caio_apply_route",
        "sales → UNKNOWN_TASK_KIND · ttl 181/0/-5 → INVALID_TTL",
        ok,
        f"kind={kind.get('error')} ttl181={high.get('error')} "
        f"ttl0={zero.get('error')} ttl-5={negative.get('error')}",
    )


@case("O3", "apply refuses a model that is not in the routing policy")
def o3(rt: Runtime) -> Result:
    result = call(
        rt, "caio_apply_route", {"task_kind": "coding", "model": "free/random"}
    )
    ok = result.get("error") == "MODEL_NOT_IN_CONFIG"
    return _r(
        "O3",
        "apply refuses a model that is not in the routing policy",
        "caio_apply_route",
        "model=free/random → MODEL_NOT_IN_CONFIG",
        ok,
        f"error={result.get('error')}",
    )


@case("O3b", "a forced apply bypasses the lock and is audited as forced")
def o3b(rt: Runtime) -> Result:
    with _hide(rt.files["quota"]):
        forced = call(
            rt,
            "caio_apply_route",
            {
                "task_kind": "reasoning",
                "force": True,
                "reason": "d3 forced",
                "ttl_minutes": 5,
            },
        )
    log = rt.root / "bus" / "evidence" / "caio" / "route-switches.jsonl"
    entries = (
        [
            json.loads(line)
            for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if log.is_file()
        else []
    )
    last_apply = next(
        (row for row in reversed(entries) if row.get("action") == "apply"), {}
    )
    reverted = call(rt, "caio_revert_route", {"reason": "d3 forced cleanup"})
    ok = (
        forced.get("applied") is True
        and forced.get("forced") is True
        and last_apply.get("forced") is True
        and reverted.get("reverted") is True
    )
    return _r(
        "O3b",
        "a forced apply bypasses the lock and is audited as forced",
        "caio_apply_route",
        "no lock + force + reason → applied · forced=true · log forced=true",
        ok,
        f"applied={forced.get('applied')} forced={forced.get('forced')} "
        f"log_forced={last_apply.get('forced')}",
    )


@case("O4", "apply switches to the fallback, never the locked model")
def o4(rt: Runtime) -> Result:
    applied = call(
        rt,
        "caio_apply_route",
        {"task_kind": "coding", "reason": "d3 fallback", "ttl_minutes": 5},
    )
    status = call(rt, "caio_route_status", {})
    ok = (
        applied.get("applied") is True
        and applied.get("model") == "prov/beta"
        and status.get("active") is True
        and status.get("mode") == "0o600"
        and 0 < int(status.get("remaining_s") or 0) <= 300
    )
    return _r(
        "O4",
        "apply switches to the fallback, never the locked model",
        "caio_apply_route",
        "locked prov/alpha → applied prov/beta · active · mode 0600 · ttl≤300",
        ok,
        f"model={applied.get('model')} mode={status.get('mode')} ttl={status.get('remaining_s')}",
    )


@case("O5", "an active override cannot be replaced")
def o5(rt: Runtime) -> Result:
    result = call(rt, "caio_apply_route", {"task_kind": "reasoning", "ttl_minutes": 5})
    ok = result.get("error") == "OVERRIDE_ACTIVE"
    return _r(
        "O5",
        "an active override cannot be replaced",
        "caio_apply_route",
        "second apply → OVERRIDE_ACTIVE",
        ok,
        f"error={result.get('error')}",
    )


@case("O6", "revert restores the previous chain, then removes it")
def o6(rt: Runtime) -> Result:
    call(rt, "caio_revert_route", {"reason": "d3 clear"})
    expired = {
        "schema_version": 1,
        "model": "prov/old",
        "task_kind": "coding",
        "switched_at": _iso(_now() - timedelta(hours=2)),
        "expires_at": _iso(_now() - timedelta(hours=1)),
        "actor": "caio",
    }
    rt.files["override"].parent.mkdir(parents=True, exist_ok=True)
    rt.files["override"].write_text(json.dumps(expired), encoding="utf-8")
    applied = call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 5})
    first = call(rt, "caio_revert_route", {"reason": "d3 restore"})
    restored = (
        json.loads(rt.files["override"].read_text(encoding="utf-8"))
        if rt.files["override"].is_file()
        else {}
    )
    status = call(rt, "caio_route_status", {})
    second = call(rt, "caio_revert_route", {"reason": "d3 remove"})
    ok = (
        applied.get("applied") is True
        and first.get("restored_previous") is True
        and restored.get("model") == "prov/old"
        and status.get("active") is False
        and second.get("reverted") is True
        and not rt.files["override"].exists()
    )
    return _r(
        "O6",
        "revert restores the previous chain, then removes it",
        "caio_revert_route",
        "apply over expired doc → revert restores it (inactive) → revert removes",
        ok,
        f"restored={restored.get('model')} active={status.get('active')}",
    )


@case("O7", "more than 3 applies in an hour is refused")
def o7(rt: Runtime) -> Result:
    call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 5})
    call(rt, "caio_revert_route", {})
    result = call(rt, "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 5})
    ok = result.get("error") == "THRASH_GUARD"
    return _r(
        "O7",
        "more than 3 applies in an hour is refused",
        "caio_apply_route",
        "4th apply within 60 min → THRASH_GUARD",
        ok,
        f"error={result.get('error')}",
    )


@case("O8", "a corrupt override file is ignored; revert without one refuses")
def o8(rt: Runtime) -> Result:
    rt.files["override"].write_text("{broken", encoding="utf-8")
    status = call(rt, "caio_route_status", {})
    rt.files["override"].unlink()
    nothing = call(rt, "caio_revert_route", {})
    ok = (
        status.get("active") is False
        and status.get("override") is None
        and nothing.get("error") == "NO_OVERRIDE"
    )
    return _r(
        "O8",
        "a corrupt override file is ignored; revert without one refuses",
        "caio_route_status",
        "corrupt file → active=false · override=null · revert → NO_OVERRIDE",
        ok,
        f"active={status.get('active')} revert={nothing.get('error')}",
    )


@case("O9", "every switch decision is audited with the actor")
def o9(rt: Runtime) -> Result:
    log = rt.root / "bus" / "evidence" / "caio" / "route-switches.jsonl"
    entries = (
        [
            json.loads(line)
            for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if log.is_file()
        else []
    )
    actions = {row.get("action") for row in entries}
    ok = {"apply", "revert", "refuse"} <= actions and all(
        row.get("actor") == "caio" for row in entries
    )
    return _r(
        "O9",
        "every switch decision is audited with the actor",
        "route-switches.jsonl",
        "actions include apply/revert/refuse · actor=caio on every line",
        ok,
        f"entries={len(entries)} actions={sorted(actions)}",
    )


# ── Cases: bus handoff ──────────────────────────────────────────────


@case("B1", "a dry run publishes nothing but shows the payload")
def b1(rt: Runtime) -> Result:
    before = len(rt.fake.requests)
    dry = call(rt, "caio_publish_health", {"dry_run": True, "ttl_minutes": 15})
    snapshot = dry.get("value") or {}
    ok = (
        dry.get("status") == "ok"
        and dry.get("key") == "ai.health.snapshot"
        and snapshot.get("ttl_minutes") == 15
        and {"provider", "quota", "override"} <= set(snapshot)
        and len(rt.fake.requests) == before
    )
    return _r(
        "B1",
        "a dry run publishes nothing but shows the payload",
        "caio_publish_health",
        "status=ok · key=ai.health.snapshot · ttl=15 · no HTTP request",
        ok,
        f"key={dry.get('key')} requests={len(rt.fake.requests) - before}",
    )


@case("B2", "an out-of-range publish TTL is refused")
def b2(rt: Runtime) -> Result:
    low = call(rt, "caio_publish_health", {"ttl_minutes": 0})
    high = call(rt, "caio_publish_health", {"ttl_minutes": 181})
    ok = low.get("error") == "INVALID_TTL" and high.get("error") == "INVALID_TTL"
    return _r(
        "B2",
        "an out-of-range publish TTL is refused",
        "caio_publish_health",
        "0 → INVALID_TTL · 181 → INVALID_TTL",
        ok,
        f"low={low.get('error')} high={high.get('error')}",
    )


@case("B3", "a dead bus is an error, never a false success")
def b3(rt: Runtime) -> Result:
    result = call(rt, "caio_publish_health", {"ttl_minutes": 5})
    ok = result.get("status") == "error" and result.get("error") == "bus_unavailable"
    return _r(
        "B3",
        "a dead bus is an error, never a false success",
        "caio_publish_health",
        "status=error · error=bus_unavailable",
        ok,
        f"status={result.get('status')} error={result.get('error')}",
    )


@case("B4", "a real bus receives the documented fact envelope")
def b4(rt: Runtime) -> Result:
    rt.fake.mode = "ok"
    before = len(rt.fake.requests)
    with _spawn(rt.root, overrides={"SOLOCORP_BUS_URL": rt.fake.url}) as client:
        result = _decode(client.call_tool("caio_publish_health", {"ttl_minutes": 20}))
    request = rt.fake.requests[before] if len(rt.fake.requests) > before else {}
    body = request.get("body") or {}
    headers = request.get("headers") or {}
    value = json.loads(body.get("value") or "{}")
    ok = (
        result.get("status") == "ok"
        and result.get("version") == 7
        and request.get("path") == "/v1/facts"
        and body.get("key") == "ai.health.snapshot"
        and body.get("updated_by") == "caio"
        and (body.get("metadata") or {}).get("sensitivity") == "INT"
        and headers.get("x-api-key") == "d3-test-key"
        and value.get("ttl_minutes") == 20
    )
    return _r(
        "B4",
        "a real bus receives the documented fact envelope",
        "caio_publish_health",
        "POST /v1/facts · key · metadata INT · updated_by=caio · X-API-Key · version=7",
        ok,
        f"status={result.get('status')} version={result.get('version')} path={request.get('path')}",
    )


@case("B5", "an HTTP refusal is surfaced with its status")
def b5(rt: Runtime) -> Result:
    rt.fake.mode = "error"
    try:
        with _spawn(rt.root, overrides={"SOLOCORP_BUS_URL": rt.fake.url}) as client:
            result = _decode(
                client.call_tool("caio_publish_health", {"ttl_minutes": 5})
            )
    finally:
        rt.fake.mode = "ok"
    ok = result.get("status") == "error" and result.get("http_status") == 422
    return _r(
        "B5",
        "an HTTP refusal is surfaced with its status",
        "caio_publish_health",
        "bus 422 → status=error · http_status=422",
        ok,
        f"status={result.get('status')} http={result.get('http_status')}",
    )


@case("B6", "the real busd accepts the fact and refuses a bad key")
def b6(rt: Runtime) -> Result:
    port = _free_port()
    data = rt.root / "busd"
    data.mkdir()
    env = {
        **os.environ,
        "SOLOCORP_DATA_DIR": str(data),
        "SOLOCORP_API_KEY": "d3-test-key",
        "CENTRAL_BUS_DB_PATH": str(data / "bus.db"),
    }
    process = subprocess.Popen(
        [
            PYTHON,
            "-m",
            "uvicorn",
            "central_bus.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    up = False
    deadline = time.monotonic() + 30
    try:
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(base + "/v1/health", timeout=1) as response:
                    up = response.status == 200
                    break
            except (urllib.error.URLError, OSError):
                if process.poll() is not None:
                    break
                time.sleep(0.2)
        if not up:
            error = (
                process.stderr.read()[-500:]
                if process.poll() is not None
                else "timeout"
            )
            return _r(
                "B6",
                "the real busd accepts the fact and stores it",
                "caio_publish_health",
                "real busd → publish ok · fact readable",
                False,
                "busd did not start",
                root_cause=error.strip(),
            )
        with _spawn(rt.root, overrides={"SOLOCORP_BUS_URL": base}) as client:
            result = _decode(
                client.call_tool("caio_publish_health", {"ttl_minutes": 25})
            )
        with _spawn(
            rt.root,
            overrides={"SOLOCORP_BUS_URL": base, "SOLOCORP_API_KEY": "wrong-key"},
        ) as client:
            refused = _decode(
                client.call_tool("caio_publish_health", {"ttl_minutes": 5})
            )
        request = urllib.request.Request(base + "/v1/facts?prefix=ai.health.snapshot")
        request.add_header("X-API-Key", "d3-test-key")
        with urllib.request.urlopen(request, timeout=5) as response:
            facts = json.loads(response.read().decode("utf-8"))
        stored = (facts.get("facts") or [{}])[0]
        value = json.loads(stored.get("value") or "{}")
        ok = (
            result.get("status") == "ok"
            and result.get("version") == 1
            and stored.get("key") == "ai.health.snapshot"
            and stored.get("updated_by") == "caio"
            and value.get("ttl_minutes") == 25
            and refused.get("status") == "error"
            and refused.get("http_status") == 401
        )
        return _r(
            "B6",
            "the real busd accepts the fact and refuses a bad key",
            "caio_publish_health",
            "real busd → publish ok version=1 · fact readable · wrong key → 401",
            ok,
            f"status={result.get('status')} version={result.get('version')} "
            f"stored={stored.get('key')} refused={refused.get('http_status')}",
        )
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


# ── Cases: boundaries ────────────────────────────────────────────────


@case("X1", "the provider config, credential, routing policy and opencode.jsonc were never modified")
def x1(rt: Runtime) -> Result:
    now = {
        "provider": _sha256(rt.files["provider"]),
        "routing": _sha256(rt.files["routing"]),
        "credentials": _sha256(rt.files["credentials"]),
        "opencode_jsonc": _sha256(ROOT / "opencode.jsonc"),
    }
    ok = now == rt.before
    return _r(
        "X1",
        "the provider config, credential, routing policy and opencode.jsonc were never modified",
        "files",
        "sha256(provider.json, model-routing.json, provider.credentials.json, "
        "opencode.jsonc) identical before and after",
        ok,
        " ".join(f"{name}={digest[:8]}" for name, digest in now.items()),
        detail={"before": rt.before, "after": now},
    )


@case("X2", "no override or temp file is left behind")
def x2(rt: Runtime) -> Result:
    system = rt.root / "bus" / "system"
    leftovers = sorted(
        path.name
        for path in system.iterdir()
        if path.name.startswith("model-override") or path.suffix == ".tmp"
    )
    ok = not leftovers
    return _r(
        "X2",
        "no override or temp file is left behind",
        "files",
        "no model-override.json and no *.tmp under bus/system",
        ok,
        f"leftovers={leftovers}",
    )


# ── Runner ────────────────────────────────────────────────────────────


def run_all() -> tuple[list[Result], dict[str, str], float, str]:
    stamp = _now().strftime("%Y%m%dT%H%M%SZ")
    started = time.perf_counter()
    workdir = Path(tempfile.mkdtemp(prefix="caio-d3-", dir="/tmp/opencode"))
    files = _seed(workdir)
    fake = FakeBus()
    before = {
        "provider": _sha256(files["provider"]),
        "routing": _sha256(files["routing"]),
        "credentials": _sha256(files["credentials"]),
        "opencode_jsonc": _sha256(ROOT / "opencode.jsonc"),
    }
    results: list[Result] = []
    try:
        with _spawn(workdir) as client:
            rt = Runtime(
                client=client, root=workdir, files=files, fake=fake, before=before
            )
            for case_id, title, fn in CASES:
                begin = time.perf_counter()
                try:
                    result = fn(rt)
                except (MCPStdioError, OSError, KeyError, ValueError) as exc:
                    result = Result(
                        case_id=case_id,
                        title=title,
                        tool="?",
                        expectation="case runs",
                        actual=f"{type(exc).__name__}: {exc}",
                        status="FAIL",
                        root_cause=traceback.format_exc(limit=2),
                    )
                result.duration_ms = (time.perf_counter() - begin) * 1000
                results.append(result)
                print(
                    f"[{result.status:4}] {result.case_id:3} {title[:56]:56}"
                    f"{result.duration_ms:7.0f}ms"
                    f"{'' if result.status == 'PASS' else '  ← ' + result.actual[:70]}"
                )
    finally:
        fake.close()
        shutil.rmtree(workdir, ignore_errors=True)
    duration = time.perf_counter() - started
    manifest = {}
    for rel in PRODUCT_FILES:
        path = ROOT / rel
        manifest[rel] = _sha256(path) if path.is_file() else "missing"
    return results, manifest, duration, stamp


def _table(results: list[Result]) -> str:
    lines = [
        "| # | Case | Tool | Expected | Actual | Verdict |",
        "|:--|:--|:--|:--|:--|:--:|",
    ]
    for row in results:
        actual = row.actual.replace("|", "/")
        expected = row.expectation.replace("|", "/")
        lines.append(
            f"| {row.case_id} | {row.title} | `{row.tool}` | {expected} | {actual} "
            f"| **{row.status}** |"
        )
    return "\n".join(lines)


def _doc(
    results: list[Result], manifest: dict[str, str], stamp: str, duration: float
) -> str:
    passed = sum(1 for row in results if row.status == "PASS")
    failed = [row for row in results if row.status == "FAIL"]
    head = _git_head()
    notes = "\n".join(f"- {note}" for note in HARNESS_NOTES)
    hashes = "\n".join(
        f"| `{rel}` | `{digest}` |" for rel, digest in sorted(manifest.items())
    )
    failures = (
        "\n".join(
            f"| {row.case_id} | {row.actual} | {row.root_cause or 'see expectation'} |"
            for row in failed
        )
        or "| — | none | — |"
    )
    return f"""# D3 — CAIO MCP ({stamp[:4]}-{stamp[4:6]}-{stamp[6:8]})

> **Evaluated:** `{head}` (HEAD at run time; the commit that carries this evidence may be one later) · **Stamp:** {stamp} · **Harness:** `scripts/d3_caio_eval.py` · **Duration:** {duration:.1f}s
>
> **Status: maker evidence, not an approval.** An independent checker must replay and sign.

## 1. Summary

- **Cases:** {len(results)} · **PASS:** {passed} · **FAIL:** {len(failed)}
- **Exit code:** `{0 if not failed else 1}`
- **Method:** MCP stdio against a throwaway data root; every expectation is declared
  before the call; the bus handoff is exercised against a real local HTTP server, a real
  busd (uvicorn, isolated DB) and a dead port; the provider probe runs against a local
  HTTP server (success and 401) and a closed port.

## 2. What was evaluated

| File | SHA-256 |
|:--|:--|
{hashes}

## 3. Results — expected vs actual

{_table(results)}

## 4. Failures and root causes

| # | Actual | Root cause / next action |
|:--|:--|:--|
{failures}

## 5. Harness notes

{notes}

## 6. Replay

```bash
PYTHONPATH=. .venv/bin/python3 scripts/d3_caio_eval.py
python scripts/d3_caio_eval.py --verify-against bus/evidence/{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}/d3-caio/eval.json
```
"""


def verify_against(path: Path) -> int:
    committed = json.loads(path.read_text(encoding="utf-8"))
    expected = {row["case_id"]: row for row in committed["results"]}
    results, manifest, _, _ = run_all()
    mismatches: list[str] = []
    live = {row.case_id for row in results}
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
        if rel == "scripts/d3_caio_eval.py":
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-against", type=Path)
    parser.add_argument(
        "--update-doc",
        action="store_true",
        help="rewrite docs/certification/D3-caio-<date>.md (maker only; a checker replay must not)",
    )
    args = parser.parse_args()
    if args.verify_against:
        return verify_against(args.verify_against)

    results, manifest, duration, stamp = run_all()
    passed = sum(1 for row in results if row.status == "PASS")
    failed = [row for row in results if row.status == "FAIL"]
    day = _now().strftime("%Y-%m-%d")
    out = ROOT / "bus" / "evidence" / day / "d3-caio"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "generated_at": _now().isoformat(),
        "stamp": stamp,
        "repo_head": _git_head(),
        "summary": {"cases": len(results), "pass": passed, "fail": len(failed)},
        "product_sha256": manifest,
        "results": [row.__dict__ for row in results],
    }
    (out / "eval.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    (out / "eval.log").write_text(
        "\n".join(
            f"[{row.status:4}] {row.case_id} {row.title}: {row.actual}"
            for row in results
        )
        + f"\n\nresult: {'PASS' if not failed else 'FAIL'}\n",
        encoding="utf-8",
    )
    (out / "sha256.txt").write_text(
        "\n".join(f"{digest}  {rel}" for rel, digest in sorted(manifest.items()))
        + "\n",
        encoding="utf-8",
    )
    (out / "table.md").write_text(_table(results) + "\n", encoding="utf-8")
    doc_path = None
    if args.update_doc:
        docs = ROOT / "docs" / "certification"
        docs.mkdir(parents=True, exist_ok=True)
        doc_path = docs / f"D3-caio-{day}.md"
        doc_path.write_text(_doc(results, manifest, stamp, duration), encoding="utf-8")

    print(f"\ncases={len(results)} pass={passed} fail={len(failed)} · {duration:.1f}s")
    print(f"evidence: {out.relative_to(ROOT)}")
    if doc_path is not None:
        print(f"doc:      {doc_path.relative_to(ROOT)}")
    print(f"result:   {'PASS' if not failed else 'FAIL'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

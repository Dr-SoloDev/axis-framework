#!/usr/bin/env python3
"""Stdio smoke test — a real MCP client drives `python -m cto_mcp.server`.

Run from cto-mcp/:  python evals/smoke_stdio.py
Expected: prints results and ends with "SMOKE PASS exit 0".
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PKG_ROOT = Path(__file__).resolve().parents[1]


def build_project() -> Path:
    root = Path(tempfile.mkdtemp(prefix="cto-mcp-smoke-"))
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "test_ok.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8"
    )
    cfg = {
        "schema": "cto-mcp.config/1",
        "root": ".",
        "storage": ".cto-mcp",
        "safety": {"max_output_chars": 2000, "timeout_seconds": 120},
        "test_run": {
            "suites": {
                "ok-suite": {"paths": ["tests/test_ok.py"], "timeout_seconds": 60}
            }
        },
        "gates": {
            "default": {
                "require_evidence": True,
                "min_evidence": 1,
                "forbid_failed": True,
                "require_hash_match": True,
            }
        },
        "veto": {"blocking_statuses": ["failed", "blocked"]},
    }
    (root / "cto.config.json").write_text(json.dumps(cfg), encoding="utf-8")
    return root


def text_of(result) -> dict:
    try:
        return json.loads(result.content[0].text)
    except Exception:
        return {"raw": str(result)[:300]}


async def main() -> int:
    root = build_project()
    env = dict(os.environ)
    env["CTO_MCP_CONFIG"] = str(root / "cto.config.json")
    env["PYTHONPATH"] = str(PKG_ROOT)
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "cto_mcp.server"], env=env, cwd=str(root)
    )
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                names = sorted(t.name for t in tools.tools)
                print("tools:", len(names), names)
                assert len(names) == 9, names

                h = text_of(await session.call_tool("cto_health", {}))
                print("health:", h.get("status"), h.get("checks"))
                assert h.get("status") == "healthy"

                handoff = {
                    "id": "H-SMOKE",
                    "from": "ceo",
                    "to": "cto",
                    "title": "smoke",
                    "acceptance_criteria": ["ok-suite passes"],
                    "deadline": "2026-12-31T00:00:00Z",
                    "priority": "P1",
                    "context": "stdio smoke test",
                }
                v = text_of(
                    await session.call_tool("handoff_validate", {"handoff": handoff})
                )
                print("validate:", v.get("ok"))
                assert v.get("ok") is True
                c = text_of(
                    await session.call_tool(
                        "handoff_confirm",
                        {
                            "handoff_id": "H-SMOKE",
                            "status": "acknowledged",
                            "by": "smoke",
                        },
                    )
                )
                print("confirm:", c.get("ok"), c.get("status"))
                assert c.get("ok") is True

                bad = text_of(
                    await session.call_tool(
                        "handoff_confirm",
                        {"handoff_id": "NOPE", "status": "acknowledged", "by": "smoke"},
                    )
                )
                print("confirm-unvalidated:", bad.get("ok"), bad.get("error"))
                assert bad.get("ok") is False

                t = text_of(
                    await session.call_tool(
                        "test_run", {"suite_id": "ok-suite", "task_id": "H-SMOKE"}
                    )
                )
                print("test_run:", t.get("result"), "exit", t.get("exit_code"))
                assert t.get("result") == "passed" and t.get("exit_code") == 0

                g = text_of(
                    await session.call_tool("gate_check", {"task_id": "H-SMOKE"})
                )
                print("gate:", g.get("verdict"))
                assert g.get("verdict") == "PASS"

                tl = text_of(
                    await session.call_tool("handoff_get", {"task_id": "H-SMOKE"})
                )
                print(
                    "handoff_get:", tl.get("found"), "events", len(tl.get("events", []))
                )
                assert tl.get("found") is True

                err = text_of(
                    await session.call_tool("test_run", {"suite_id": "does-not-exist"})
                )
                print("unknown_suite:", err.get("error"))
                assert err.get("error") == "unknown_suite"

        ledger = root / ".cto-mcp" / "ledger.jsonl"
        n = len(ledger.read_text(encoding="utf-8").splitlines())
        print("ledger rows:", n, "ok:", n > 0)
        print("SMOKE PASS exit 0")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

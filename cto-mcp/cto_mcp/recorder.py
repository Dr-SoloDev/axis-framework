"""Tool-call recorder — one ``tool_call`` ledger row per MCP tool call.

Mirrors the 2026-11-30 lesson from the SoloCorp CTO MCP: a tool that does not
record its own calls cannot be audited. Every call appends exactly one row
(success, refusal, or exception); domain events are appended by the tools
themselves.
"""

from __future__ import annotations

import time
from typing import Any, Callable

MAX_SUMMARY_CHARS = 160


def summarize(value: Any, limit: int = MAX_SUMMARY_CHARS) -> str:
    try:
        text = value if isinstance(value, str) else repr(value)
    except Exception:  # noqa: BLE001 - a broken __repr__ must not break logging
        text = "<?>"
    return " ".join(str(text).split())[:limit]


def call_recorded(ctx: Any, tool: str, fn: Callable, *args: Any, **kwargs: Any) -> dict:
    """Run ``fn(ctx, *args, **kwargs)`` and append one ``tool_call`` ledger row."""

    started = time.perf_counter()
    try:
        result = fn(ctx, *args, **kwargs)
    except Exception as exc:  # noqa: BLE001 - record then re-raise
        ctx.ledger.append(
            "tool_call",
            tool=tool,
            ok=False,
            error=f"{type(exc).__name__}: {exc}"[:300],
            args=summarize(args),
            kwargs=summarize(kwargs),
            duration_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        raise
    ok = not (isinstance(result, dict) and result.get("ok") is False)
    ctx.ledger.append(
        "tool_call",
        tool=tool,
        ok=ok,
        args=summarize(args),
        kwargs=summarize(kwargs),
        result=summarize(result),
        duration_ms=round((time.perf_counter() - started) * 1000, 2),
    )
    return result

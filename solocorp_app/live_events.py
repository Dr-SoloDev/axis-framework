"""Live events module for SoloCorp App — SSE streaming of OpenCode events.

Provides real-time event streaming from OpenCode to the browser via SSE.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import AsyncGenerator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

logger = logging.getLogger("solocorp_live_events")

router = APIRouter(prefix="/live", tags=["live"])

OPENCODE_URL = os.environ.get("OPENCODE_URL", "http://127.0.0.1:4096")
OPENCODE_PASSWORD = os.environ.get("OPENCODE_SERVER_PASSWORD", "")


async def opencode_event_stream() -> AsyncGenerator[str, None]:
    """Stream OpenCode SSE events to the browser."""
    import httpx

    auth = ("opencode", OPENCODE_PASSWORD) if OPENCODE_PASSWORD else None
    try:
        async with httpx.AsyncClient(
            auth=auth,
            base_url=OPENCODE_URL,
            timeout=httpx.Timeout(None, connect=10.0),
        ) as client:
            async with client.stream("GET", "/api/event") as resp:
                buffer = ""
                async for chunk in resp.aiter_bytes():
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line.startswith("data:"):
                            data_str = line[5:].strip()
                            if data_str:
                                try:
                                    event = json.loads(data_str)
                                    # Forward as SSE to browser
                                    yield f"data: {json.dumps(event)}\n\n"
                                except json.JSONDecodeError:
                                    yield f"data: {json.dumps({'raw': data_str})}\n\n"
    except Exception as e:
        logger.error(f"OpenCode event stream error: {e}")
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"


@router.get("/events")
async def live_events(request: Request):
    """SSE endpoint for real-time OpenCode events."""
    return StreamingResponse(
        opencode_event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/status")
async def live_status():
    """Get current live status."""
    import httpx

    status = {
        "opencode_connected": False,
        "server_info": None,
        "active_sessions": 0,
    }
    try:
        async with httpx.AsyncClient(
            auth=("opencode", OPENCODE_PASSWORD) if OPENCODE_PASSWORD else None,
            base_url=OPENCODE_URL,
            timeout=5.0,
        ) as client:
            resp = await client.get("/api/info")
            if resp.status_code == 200:
                status["opencode_connected"] = True
                status["server_info"] = resp.json()

            sessions_resp = await client.get("/api/session")
            if sessions_resp.status_code == 200:
                sessions = sessions_resp.json()
                if isinstance(sessions, dict):
                    sessions = sessions.get("data", [])
                status["active_sessions"] = (
                    len(sessions) if isinstance(sessions, list) else 0
                )
    except Exception as e:
        status["error"] = str(e)

    return status


@router.get("/llm-metrics")
async def llm_metrics(days: int = 7):
    """LLM monitoring summary (latency/error/cost by model & agent).

    Data source: bus/system/token-ledger.jsonl via workers.llm_metrics.
    Same aggregation as `scripts/llm-monitor.py` — one source of truth.
    """
    try:
        from workers.llm_metrics import summarize_ledger

        return summarize_ledger(days=max(1, min(days, 90)))
    except Exception as e:  # fail-closed: บอก error ชัดเจน ไม่คืนค่าเดา
        logger.error(f"llm-metrics failed: {e}")
        return {"error": str(e), "overall": {"calls": 0, "error_rate": 0.0}}

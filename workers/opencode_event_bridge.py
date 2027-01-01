"""
OpenCode Event Bridge — subscribes to OpenCode SSE events and forwards to AXIS.

Usage:
    python workers/opencode_event_bridge.py
    
    Or import:
    from workers.opencode_event_bridge import OpenCodeEventBridge
    bridge = OpenCodeEventBridge()
    await bridge.start()  # runs forever
    await bridge.stop()
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Callable, Optional

log = logging.getLogger("opencode_event_bridge")

# Try to import Central Bus client
try:
    import httpx
    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False


class OpenCodeEventBridge:
    """Bridges OpenCode SSE events to AXIS Central Bus."""

    def __init__(
        self,
        opencode_url: str = "http://127.0.0.1:4096",
        opencode_password: str = "",
        central_bus_url: str = "http://127.0.0.1:8099",
        central_bus_api_key: str = "",
    ):
        self.opencode_url = opencode_url.rstrip("/")
        self.opencode_password = opencode_password or os.environ.get("OPENCODE_SERVER_PASSWORD", "")
        self.central_bus_url = central_bus_url.rstrip("/")
        self.central_bus_api_key = central_bus_api_key or os.environ.get("SOLOCORP_API_KEY", "")
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._handlers: dict[str, list[Callable]] = {}
        self._event_count = 0
        self._last_event_time: Optional[datetime] = None

    # ── Event Handlers ───────────────────────────────────────

    def on(self, event_type: str, handler: Callable):
        """Register a handler for a specific event type."""
        self._handlers.setdefault(event_type, []).append(handler)

    def on_any(self, handler: Callable):
        """Register a handler for all events."""
        self._handlers.setdefault("*", []).append(handler)

    async def _dispatch(self, event: dict):
        """Dispatch event to registered handlers."""
        event_type = event.get("type", "unknown")
        self._event_count += 1
        self._last_event_time = datetime.now(timezone.utc)

        # Call specific handlers
        for handler in self._handlers.get(event_type, []):
            try:
                await handler(event)
            except Exception as e:
                log.error(f"Handler error for {event_type}: {e}")

        # Call wildcard handlers
        for handler in self._handlers.get("*", []):
            try:
                await handler(event)
            except Exception as e:
                log.error(f"Wildcard handler error: {e}")

        # Forward to Central Bus
        await self._forward_to_bus(event)

    async def _forward_to_bus(self, event: dict):
        """Forward event to AXIS Central Bus."""
        if not _HTTPX_AVAILABLE:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                headers = {}
                if self.central_bus_api_key:
                    headers["X-API-Key"] = self.central_bus_api_key
                await client.post(
                    f"{self.central_bus_url}/api/events/opencode",
                    json={
                        "event_type": event.get("type"),
                        "event_id": event.get("id"),
                        "data": event.get("data", {}),
                        "location": event.get("location", {}),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                    headers=headers,
                )
        except Exception as e:
            # Central Bus might not be running — that's OK
            log.debug(f"Could not forward to Central Bus: {e}")

    # ── Main Loop ────────────────────────────────────────────

    async def start(self):
        """Start the event bridge (runs forever)."""
        self._running = True
        log.info(f"Starting OpenCode Event Bridge → {self.opencode_url}")
        log.info(f"Forwarding to Central Bus → {self.central_bus_url}")

        while self._running:
            try:
                await self._connect_and_listen()
            except Exception as e:
                log.error(f"Connection error: {e}")
                if self._running:
                    log.info("Reconnecting in 5 seconds...")
                    await asyncio.sleep(5)

    async def _connect_and_listen(self):
        """Connect to OpenCode SSE and listen for events."""
        import httpx
        auth = ("opencode", self.opencode_password) if self.opencode_password else None
        async with httpx.AsyncClient(
            auth=auth,
            base_url=self.opencode_url,
            timeout=httpx.Timeout(None, connect=10.0),
        ) as client:
            async with client.stream("GET", "/api/event") as resp:
                log.info(f"Connected to OpenCode event stream (status={resp.status_code})")
                buffer = ""
                async for chunk in resp.aiter_bytes():
                    if not self._running:
                        break
                    buffer += chunk.decode("utf-8", errors="replace")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line.startswith("data:"):
                            data_str = line[5:].strip()
                            if data_str:
                                try:
                                    event = json.loads(data_str)
                                    await self._dispatch(event)
                                except json.JSONDecodeError:
                                    log.warning(f"Invalid JSON: {data_str[:100]}")

    async def stop(self):
        """Stop the event bridge."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        log.info("Event bridge stopped")

    # ── Status ───────────────────────────────────────────────

    def status(self) -> dict:
        return {
            "running": self._running,
            "event_count": self._event_count,
            "last_event": self._last_event_time.isoformat() if self._last_event_time else None,
            "handlers": {k: len(v) for k, v in self._handlers.items()},
        }


# ── Convenience: run as standalone ───────────────────────────

async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
    bridge = OpenCodeEventBridge()

    # Register some default handlers for logging
    async def log_event(event):
        print(f"[{event.get('type')}] {json.dumps(event.get('data', {}))[:200]}")

    bridge.on_any(log_event)

    await bridge.start()


if __name__ == "__main__":
    asyncio.run(main())

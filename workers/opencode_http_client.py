"""
OpenCode HTTP API Client — replaces subprocess `opencode run` calls.

Usage:
    client = OpenCodeClient()
    session_id = await client.create_session(directory="/workspace")
    result = await client.prompt(session_id, "Hello")
    await client.delete_session(session_id)
"""

import os
import httpx
import json
from typing import Optional, AsyncIterator


class OpenCodeClient:
    """HTTP client for OpenCode v2 API."""

    def __init__(self, base_url: str = "http://127.0.0.1:4096"):
        self.base_url = base_url.rstrip("/")
        self.password = os.environ.get("OPENCODE_SERVER_PASSWORD", "")
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                auth=("opencode", self.password) if self.password else None,
                timeout=httpx.Timeout(120.0, connect=10.0),
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    # ── Server Info ──────────────────────────────────────────

    async def server_info(self) -> dict:
        client = await self._get_client()
        resp = await client.get("/api/info")
        resp.raise_for_status()
        return resp.json()

    # ── Sessions ─────────────────────────────────────────────

    async def create_session(self, directory: str = "/workspace") -> str:
        """Create a new session. Returns session ID."""
        client = await self._get_client()
        resp = await client.post(
            "/api/session",
            json={"location": {"directory": directory}},
        )
        resp.raise_for_status()
        data = resp.json()
        # Handle nested {"data": {"id": "..."}} structure
        if "data" in data and isinstance(data["data"], dict):
            data = data["data"]
        return data.get("id") or data.get("sessionID") or data.get("session_id")

    async def get_session(self, session_id: str) -> dict:
        client = await self._get_client()
        resp = await client.get(f"/api/session/{session_id}")
        resp.raise_for_status()
        return resp.json()

    async def delete_session(self, session_id: str) -> bool:
        client = await self._get_client()
        resp = await client.delete(f"/api/session/{session_id}")
        return resp.status_code == 200

    async def list_sessions(self) -> list:
        client = await self._get_client()
        resp = await client.get("/api/session")
        resp.raise_for_status()
        return resp.json()

    # ── Prompt ───────────────────────────────────────────────

    async def prompt(self, session_id: str, text: str, model: str = None, timeout: float = 120.0) -> dict:
        """Send a prompt and wait for the response."""
        client = await self._get_client()
        body = {"text": text}
        if model:
            body["model"] = model
        resp = await client.post(
            f"/api/session/{session_id}/prompt",
            json=body,
        )
        resp.raise_for_status()

        # Poll for completion
        import asyncio
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            await asyncio.sleep(1)
            msgs_resp = await client.get(f"/api/session/{session_id}/message")
            if msgs_resp.status_code != 200:
                continue
            msgs_data = msgs_resp.json()
            messages = msgs_data.get("data", msgs_data) if isinstance(msgs_data, dict) else msgs_data
            if not isinstance(messages, list):
                messages = messages.get("data", []) if isinstance(messages, dict) else []
            # Check if last message is assistant with finish (completed)
            for msg in reversed(messages):
                if msg.get("type") == "assistant" and msg.get("finish"):
                    return msg
            # Fallback: check for idle
            for msg in reversed(messages):
                if msg.get("type") == "idle":
                    for m in reversed(messages):
                        if m.get("type") == "assistant":
                            return m
                    return {"type": "idle", "content": []}
        raise TimeoutError(f"Prompt timed out after {timeout}s")

    async def prompt_streaming(self, session_id: str, text: str) -> AsyncIterator[str]:
        """Send a prompt and stream the response."""
        client = await self._get_client()
        async with client.stream(
            "POST",
            f"/api/session/{session_id}/prompt",
            json={"text": text},
        ) as resp:
            async for line in resp.aiter_lines():
                if line.strip():
                    yield line

    # ── Generate (one-shot) ──────────────────────────────────

    async def generate_text(self, prompt: str, model: str = None) -> dict:
        """One-shot text generation (no session needed)."""
        client = await self._get_client()
        body = {"prompt": prompt}
        if model:
            body["model"] = model
        resp = await client.post(
            "/api/experimental/generate/text",
            json=body,
        )
        resp.raise_for_status()
        return resp.json()

    # ── Events ───────────────────────────────────────────────
    async def subscribe_events(self) -> AsyncIterator[dict]:
        """Subscribe to OpenCode event stream (SSE format)."""
        client = await self._get_client()
        async with client.stream("GET", "/api/event") as resp:
            buffer = ""
            async for chunk in resp.aiter_bytes():
                buffer += chunk.decode("utf-8", errors="replace")
                while chr(10) in buffer:
                    line, buffer = buffer.split(chr(10), 1)
                    line = line.strip()
                    if line.startswith("data:"):
                        data_str = line[5:].strip()
                        if data_str:
                            try:
                                yield json.loads(data_str)
                            except json.JSONDecodeError:
                                yield {"raw": data_str}

    async def list_models(self) -> list:
        client = await self._get_client()
        resp = await client.get("/api/model")
        resp.raise_for_status()
        return resp.json()

    async def get_default_model(self) -> dict:
        client = await self._get_client()
        resp = await client.get("/api/model/default")
        resp.raise_for_status()
        return resp.json()

    # ── Agents ───────────────────────────────────────────────

    async def list_agents(self) -> list:
        client = await self._get_client()
        resp = await client.get("/api/agent")
        resp.raise_for_status()
        return resp.json()

    # ── MCP ──────────────────────────────────────────────────

    async def list_mcp_servers(self) -> list:
        client = await self._get_client()
        resp = await client.get("/api/mcp")
        resp.raise_for_status()
        return resp.json()

    # ── Worktree ─────────────────────────────────────────────

    async def create_worktree(self, project_id: str, name: str) -> dict:
        client = await self._get_client()
        resp = await client.post(
            "/api/worktree",
            json={"projectID": project_id, "name": name},
        )
        resp.raise_for_status()
        return resp.json()

    async def list_worktrees(self, project_id: str) -> list:
        client = await self._get_client()
        resp = await client.get("/api/worktree", params={"projectID": project_id})
        resp.raise_for_status()
        return resp.json()


# ── Convenience function ─────────────────────────────────────

async def think_http(prompt: str, model: str = None, directory: str = "/workspace") -> str:
    """One-shot: create session → prompt → delete session → return text."""
    client = OpenCodeClient()
    try:
        sid = await client.create_session(directory=directory)
        result = await client.prompt(sid, prompt, model=model)
        await client.delete_session(sid)
        # Extract text from assistant message
        if isinstance(result, dict):
            content = result.get("content", [])
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text":
                        return part.get("text", "")
            # Try nested data
            if "data" in result and isinstance(result["data"], dict):
                return think_http.__wrapped__ if hasattr(think_http, '__wrapped__') else str(result)
            return result.get("text") or str(result)
        return str(result)
    finally:
        await client.close()


if __name__ == "__main__":
    import asyncio

    async def main():
        client = OpenCodeClient()
        try:
            info = await client.server_info()
            print(f"Server info: {info}")
            agents = await client.list_agents()
            print(f"Agents: {len(agents)} available")
            models = await client.list_models()
            print(f"Models: {len(models)} available")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            await client.close()

    asyncio.run(main())

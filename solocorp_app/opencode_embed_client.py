"""Client for the OpenCode Embed Service (Node.js sidecar).

Falls back to the regular OpenCode HTTP client if the embed service
is not available.
"""

from __future__ import annotations

import os
import logging
from typing import Optional

logger = logging.getLogger("opencode_embed_client")

EMBED_URL = os.environ.get("OPENCODE_EMBED_URL", "http://127.0.0.1:4097")


class OpenCodeEmbedClient:
    """Client for the embedded OpenCode service."""

    def __init__(self, base_url: str = EMBED_URL):
        self.base_url = base_url.rstrip("/")
        self._available: Optional[bool] = None

    async def is_available(self) -> bool:
        """Check if the embed service is running."""
        if self._available is not None:
            return self._available
        import httpx
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                self._available = resp.status_code == 200
        except Exception:
            self._available = False
        return self._available

    async def create_session(self, directory: str = "/workspace") -> str:
        import httpx
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/session",
                json={"directory": directory},
            )
            resp.raise_for_status()
            data = resp.json()
            if "data" in data and isinstance(data["data"], dict):
                data = data["data"]
            return data.get("id") or data.get("sessionID") or data.get("session_id")

    async def prompt(self, session_id: str, text: str, model: str = None, timeout: float = 120.0) -> str:
        import httpx, asyncio
        async with httpx.AsyncClient(timeout=timeout + 10) as client:
            body = {"text": text}
            if model:
                body["model"] = model
            resp = await client.post(
                f"{self.base_url}/session/{session_id}/prompt",
                json=body,
                timeout=timeout + 10,
            )
            resp.raise_for_status()
            data = resp.json()
            if "data" in data and isinstance(data["data"], dict):
                data = data["data"]
            # Extract text
            content = data.get("content", [])
            if isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text":
                        return part.get("text", "")
            return data.get("text", str(data))

    async def delete_session(self, session_id: str) -> bool:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.delete(f"{self.base_url}/session/{session_id}")
            return resp.status_code == 200

    async def list_models(self) -> list:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{self.base_url}/models")
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", data) if isinstance(data, dict) else data

    async def list_agents(self) -> list:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{self.base_url}/agents")
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", data) if isinstance(data, dict) else data


async def think_embed(
    prompt: str,
    system_prompt: str = "",
    model: str = None,
    max_tokens: int = 500,
    directory: str = "/data/projects/Lab-solocorp-os2.4",
) -> str:
    """Use embedded OpenCode service (in-memory, no network hop).

    Falls back to HTTP API, then subprocess.
    """
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
    client = OpenCodeEmbedClient()

    if await client.is_available():
        try:
            sid = await client.create_session(directory=directory)
            result = await client.prompt(sid, full_prompt, model=model)
            await client.delete_session(sid)
            if result:
                return result[:max_tokens]
        except Exception as e:
            logger.warning(f"Embed service failed ({e}), falling back")

    # Fallback to HTTP API
    try:
        from workers.opencode_http_client import think_http as _think_http
        return await _think_http(full_prompt, directory=directory)[:max_tokens]
    except Exception:
        pass

    # Fallback to subprocess
    from workers.llm_provider import think as _think
    return await _think(prompt=prompt, system_prompt=system_prompt, model=model or "opencode-go/beam-contributor", max_tokens=max_tokens)

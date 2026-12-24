"""Client for the OpenCode Model Service (Node.js sidecar wrapping @opencode/ai).

Provides multi-provider model calls with fallback, streaming, and token tracking.
Falls back to embed service, then HTTP API, then subprocess.
"""

from __future__ import annotations

import os
import logging
from typing import Optional, AsyncIterator

logger = logging.getLogger("opencode_model_client")

MODEL_SERVICE_URL = os.environ.get("OPENCODE_MODEL_URL", "http://127.0.0.1:4098")


class OpenCodeModelClient:
    """Client for the OpenCode Model Service."""

    def __init__(self, base_url: str = MODEL_SERVICE_URL):
        self.base_url = base_url.rstrip("/")
        self._available: Optional[bool] = None

    async def is_available(self) -> bool:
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

    async def generate_text(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = None,
        max_tokens: int = 500,
    ) -> str:
        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/text",
                json={
                    "prompt": prompt,
                    "system_prompt": system_prompt,
                    "model": model,
                    "max_tokens": max_tokens,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if "data" in data and isinstance(data["data"], dict):
                data = data["data"]
            return data.get("text", str(data))

    async def generate_text_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = None,
    ) -> AsyncIterator[str]:
        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/text/stream",
                json={"prompt": prompt, "system_prompt": system_prompt, "model": model},
            ) as resp:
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
                                    import json
                                    event = json.loads(data_str)
                                    if event.get("type") == "text-delta":
                                        yield event.get("text", "")
                                    elif event.get("type") == "done":
                                        return
                                except Exception:
                                    pass

    async def generate_decision(self, input_text: str, questions: list, model: str = None) -> dict:
        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/decision",
                json={"input": input_text, "questions": questions, "model": model},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", data) if isinstance(data, dict) else data

    async def list_models(self) -> list:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{self.base_url}/models")
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", data) if isinstance(data, dict) else data


async def think_model(
    prompt: str,
    system_prompt: str = "",
    model: str = None,
    max_tokens: int = 500,
    agent: str = "",
) -> str:
    """Use OpenCode Model Service (@opencode/ai) for model calls.

    Fallback chain:
    1. Model Service (@opencode/ai, multi-provider)
    2. Embed Service (in-memory)
    3. HTTP API (network)
    4. Subprocess (legacy)
    """
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
    client = OpenCodeModelClient()

    if await client.is_available():
        try:
            result = await client.generate_text(full_prompt, system_prompt="", model=model, max_tokens=max_tokens)
            if result:
                return result[:max_tokens]
        except Exception as e:
            logger.warning(f"Model service failed ({e}), falling back")

    # Fallback to embed service
    try:
        from solocorp_app.opencode_embed_client import think_embed
        return await think_embed(full_prompt, system_prompt="", model=model, max_tokens=max_tokens)
    except Exception:
        pass

    # Fallback to HTTP API
    try:
        from workers.opencode_http_client import think_http as _think_http
        return await _think_http(full_prompt)[:max_tokens]
    except Exception:
        pass

    # Fallback to subprocess
    from workers.llm_provider import think as _think
    return await _think(prompt=prompt, system_prompt=system_prompt, model=model or "opencode-go/beam-contributor", max_tokens=max_tokens, agent=agent)

"""
AXIS Remote MCP Server — exposes AXIS department tools over HTTP (Streamable HTTP).

Supports:
- Remote MCP connections (Streamable HTTP transport)
- OAuth 2.0 authentication
- Per-department tool routing
- Shared connections (pooling)

Usage:
    python axis_remote_mcp.py --port 8100

    Or configure in opencode.json:
    {
      "mcp": {
        "servers": {
          "axis-cfo": {
            "type": "remote",
            "url": "http://localhost:8100/cfo",
            "oauth": {
              "client_id": "{env:AXIS_MCP_CLIENT_ID}",
              "client_secret": "{env:AXIS_MCP_CLIENT_SECRET}"
            }
          }
        }
      }
    }
"""

from __future__ import annotations

import argparse
import asyncio
import hmac
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("axis_remote_mcp")

# ── OAuth Configuration ──────────────────────────────────────

OAUTH_CLIENT_ID = os.environ.get("AXIS_MCP_CLIENT_ID", "axis-mcp-client")
OAUTH_CLIENT_SECRET = os.environ.get("AXIS_MCP_CLIENT_SECRET", "")
OAUTH_TOKENS: dict[str, dict] = {}  # token -> {client_id, scope, expires_at}


def create_oauth_token(client_id: str, scope: str = "tools:read tools:execute") -> str:
    """Create an OAuth access token that expires (default 1h, AXIS_MCP_TOKEN_TTL_S)."""
    ttl_s = int(os.environ.get("AXIS_MCP_TOKEN_TTL_S", "3600"))
    token = f"axis_{uuid.uuid4().hex}"
    OAUTH_TOKENS[token] = {
        "client_id": client_id,
        "scope": scope,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": time.time() + ttl_s,  # epoch seconds; revoke by deleting the key
    }
    return token


def validate_token(token: str) -> Optional[dict]:
    """Validate an OAuth token; expired tokens are revoked and rejected."""
    info = OAUTH_TOKENS.get(token)
    if info is None:
        return None
    expires_at = info.get("expires_at")
    if expires_at is not None and expires_at <= time.time():
        OAUTH_TOKENS.pop(token, None)
        return None
    return info


async def oauth_middleware(request: Request) -> Optional[dict]:
    """Extract and validate OAuth token from request."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        info = validate_token(token)
        if info:
            return info
    # Also check X-API-Key
    api_key = request.headers.get("X-API-Key", "")
    if api_key and hmac.compare_digest(
        api_key.encode(), os.environ.get("SOLOCORP_API_KEY", "").encode()
    ):
        return {"client_id": "api-key", "scope": "tools:read tools:execute"}
    return None


# ── Department Tool Registry ─────────────────────────────────

DEPARTMENT_TOOLS = {
    "cfo": [
        {
            "name": "budget_check",
            "description": "Check budget status",
            "inputSchema": {
                "type": "object",
                "properties": {"department": {"type": "string"}},
                "required": ["department"],
            },
        },
        {
            "name": "expense_summary",
            "description": "Get expense summary",
            "inputSchema": {
                "type": "object",
                "properties": {"period": {"type": "string"}},
                "required": [],
            },
        },
    ],
    "legal": [
        {
            "name": "contract_review",
            "description": "Review a contract",
            "inputSchema": {
                "type": "object",
                "properties": {"contract_id": {"type": "string"}},
                "required": ["contract_id"],
            },
        },
        {
            "name": "compliance_check",
            "description": "Check compliance status",
            "inputSchema": {
                "type": "object",
                "properties": {"area": {"type": "string"}},
                "required": ["area"],
            },
        },
    ],
    "content": [
        {
            "name": "generate_script",
            "description": "Generate content script",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "audience": {"type": "string"},
                },
                "required": ["topic"],
            },
        },
        {
            "name": "generate_image",
            "description": "Generate image",
            "inputSchema": {
                "type": "object",
                "properties": {"prompt": {"type": "string"}},
                "required": ["prompt"],
            },
        },
    ],
    "cto": [
        {
            "name": "architecture_review",
            "description": "Review system architecture",
            "inputSchema": {
                "type": "object",
                "properties": {"component": {"type": "string"}},
                "required": ["component"],
            },
        },
        {
            "name": "health_check",
            "description": "Check system health",
            "inputSchema": {"type": "object", "properties": {}, "required": []},
        },
    ],
}


def execute_tool(department: str, tool_name: str, args: dict) -> dict:
    """Execute a department tool (stub — delegates to actual MCP server)."""
    return {
        "status": "ok",
        "department": department,
        "tool": tool_name,
        "args": args,
        "result": f"Tool {tool_name} executed in {department} department",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ── FastAPI App ──────────────────────────────────────────────

app = FastAPI(title="AXIS Remote MCP Server")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "axis-remote-mcp",
        "departments": list(DEPARTMENT_TOOLS.keys()),
    }


# ── OAuth Endpoints ──────────────────────────────────────────


@app.post("/oauth/token")
async def oauth_token(request: Request):
    """OAuth 2.0 token endpoint."""
    body = (
        await request.json()
        if request.headers.get("content-type", "").startswith("application/json")
        else {}
    )
    # Also handle form-encoded
    if not body:
        form = await request.form()
        body = dict(form)

    grant_type = body.get("grant_type", "client_credentials")
    client_id = body.get("client_id", "")
    client_secret = body.get("client_secret", "")

    if not OAUTH_CLIENT_SECRET:
        raise HTTPException(
            status_code=503,
            detail="OAuth is not configured: AXIS_MCP_CLIENT_SECRET is unset; refusing to issue tokens",
        )
    if not client_secret or not hmac.compare_digest(
        client_secret.encode(), OAUTH_CLIENT_SECRET.encode()
    ):
        raise HTTPException(status_code=401, detail="Invalid client secret")
    if client_id and client_id != OAUTH_CLIENT_ID:
        raise HTTPException(status_code=401, detail="Invalid client id")

    if not client_id:
        client_id = OAUTH_CLIENT_ID

    token = create_oauth_token(client_id)
    return {
        "access_token": token,
        "token_type": "Bearer",
        "scope": "tools:read tools:execute",
    }


@app.get("/.well-known/oauth-authorization-server")
async def oauth_metadata():
    """OAuth authorization server metadata."""
    return {
        "issuer": f"http://localhost:{os.environ.get('AXIS_MCP_PORT', '8100')}",
        "token_endpoint": "/oauth/token",
        "grant_types_supported": ["client_credentials"],
        "scopes_supported": ["tools:read", "tools:execute"],
        "token_endpoint_auth_methods_supported": [
            "client_secret_post",
            "client_secret_basic",
        ],
    }


# ── MCP Streamable HTTP Transport ─────────────────────────────


@app.post("/{department}")
async def mcp_endpoint(department: str, request: Request):
    """MCP Streamable HTTP endpoint for a department."""
    if department not in DEPARTMENT_TOOLS:
        raise HTTPException(status_code=404, detail=f"Unknown department: {department}")

    # Validate auth
    auth_info = await oauth_middleware(request)
    if not auth_info:
        raise HTTPException(status_code=401, detail="Authentication required")

    body = await request.json()
    method = body.get("method", "")
    params = body.get("params", {})
    req_id = body.get("id")

    # Handle MCP methods
    if method == "initialize":
        result = {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": f"axis-{department}", "version": "0.1.0"},
        }
    elif method == "tools/list":
        result = {"tools": DEPARTMENT_TOOLS[department]}
    elif method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments", {})
        result = execute_tool(department, tool_name, tool_args)
    elif method == "notifications/initialized":
        result = {}
    else:
        raise HTTPException(status_code=400, detail=f"Unknown method: {method}")

    response = {"jsonrpc": "2.0", "id": req_id, "result": result}
    return JSONResponse(response)


@app.get("/{department}")
async def mcp_sse(department: str, request: Request):
    """SSE endpoint for MCP server-sent events."""
    if department not in DEPARTMENT_TOOLS:
        raise HTTPException(status_code=404, detail=f"Unknown department: {department}")

    auth_info = await oauth_middleware(request)
    if not auth_info:
        raise HTTPException(status_code=401, detail="Authentication required")

    async def event_stream():
        # Send initial connection event
        yield f"data: {json.dumps({'type': 'connected', 'department': department})}\n\n"
        # Keep alive
        while True:
            await asyncio.sleep(30)
            yield ": heartbeat\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


# ── Main ─────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="AXIS Remote MCP Server")
    parser.add_argument("--port", type=int, default=8100, help="Port to listen on")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host to bind to")
    args = parser.parse_args()

    os.environ["AXIS_MCP_PORT"] = str(args.port)
    logger.info(f"Starting AXIS Remote MCP Server on {args.host}:{args.port}")
    logger.info(f"Departments: {list(DEPARTMENT_TOOLS.keys())}")
    logger.info(f"OAuth client ID: {OAUTH_CLIENT_ID}")
    if not OAUTH_CLIENT_SECRET:
        logger.warning(
            "AXIS_MCP_CLIENT_SECRET is not set: /oauth/token will refuse to issue tokens (HTTP 503)"
        )

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()

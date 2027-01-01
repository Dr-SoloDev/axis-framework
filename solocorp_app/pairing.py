"""QR pairing infrastructure for SoloCorp remote access (B2-Pairing)."""

from __future__ import annotations

import base64
import io
import json
import os
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from axis_mcp import paths

from .auth import (
    TokenStore,
    _read_body,
    get_rate_limiter,
    get_store,
)

# ---------------------------------------------------------------------------
# Device store
# ---------------------------------------------------------------------------


class DeviceStore:
    def __init__(self, db_path: Optional[str | Path] = None):
        if db_path is None:
            self.db_path = paths.bus_dir() / "solocorp-devices.db"
        else:
            self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    device_id TEXT PRIMARY KEY,
                    name TEXT,
                    fingerprint TEXT,
                    paired_at TEXT NOT NULL,
                    last_seen TEXT,
                    revoked_at TEXT
                )
                """
            )
            conn.commit()

    def register(
        self, device_id: str, name: Optional[str] = None, fingerprint: Optional[str] = None
    ) -> dict[str, Any]:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO devices (device_id, name, fingerprint, paired_at, last_seen, revoked_at)
                VALUES (?, ?, ?, ?, ?, NULL)
                ON CONFLICT(device_id) DO UPDATE SET
                    name=excluded.name,
                    fingerprint=excluded.fingerprint,
                    last_seen=excluded.last_seen
                """,
                (device_id, name, fingerprint, now, now),
            )
            conn.commit()
        return self.get(device_id) or {"device_id": device_id}

    def get(self, device_id: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM devices WHERE device_id = ?", (device_id,)
            ).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_devices(self, include_revoked: bool = False) -> list[dict[str, Any]]:
        query = "SELECT * FROM devices"
        if not include_revoked:
            query += " WHERE revoked_at IS NULL"
        query += " ORDER BY paired_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]

    def touch(self, device_id: str) -> None:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                "UPDATE devices SET last_seen = ? WHERE device_id = ?", (now, device_id)
            )
            conn.commit()

    def revoke(self, device_id: str) -> bool:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE devices SET revoked_at = ? WHERE device_id = ? AND revoked_at IS NULL",
                (now, device_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def rename(self, device_id: str, name: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE devices SET name = ? WHERE device_id = ? AND revoked_at IS NULL",
                (str(name), device_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def is_revoked(self, device_id: str) -> bool:
        d = self.get(device_id)
        if d is None:
            return False
        return d.get("revoked_at") is not None

    def status(self, device_id: str) -> str:
        d = self.get(device_id)
        if d is None:
            return "unknown"
        if d.get("revoked_at"):
            return "revoked"
        return "active"


# ---------------------------------------------------------------------------
# Module-level convenience
# ---------------------------------------------------------------------------

_default_device_store: Optional[DeviceStore] = None


def get_device_store() -> DeviceStore:
    global _default_device_store
    if _default_device_store is None:
        _default_device_store = DeviceStore()
    return _default_device_store


def reset_default_device_store() -> None:
    global _default_device_store
    _default_device_store = None


# ---------------------------------------------------------------------------
# Helpers on TokenStore (consume pairing + status)
# ---------------------------------------------------------------------------


def _consume_pairing(store: TokenStore, plain_token: str, device_id: Optional[str]) -> Optional[dict[str, Any]]:
    result = store.verify(plain_token)
    if not result.get("valid") or result.get("type") != "pairing":
        return None
    token_id = result["token_id"]
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with store._connect() as conn:
        cur = conn.execute(
            "UPDATE tokens SET revoked_at = ?, device_id = ? WHERE token_id = ? AND revoked_at IS NULL",
            (now, device_id, token_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
    result["device_id"] = device_id
    return result


def _pairing_status(store: TokenStore, plain_token: str) -> dict[str, Any]:
    if not isinstance(plain_token, str) or not plain_token.strip():
        return {"paired": False, "reason": "missing_token"}
    row = store._row_for(plain_token.strip())
    if row is None:
        return {"paired": False, "reason": "not_found"}
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    try:
        expires_at = datetime.fromisoformat(row["expires_at"])
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    except ValueError:
        expires_at = now
    revoked_at = row["revoked_at"]
    device_id = row["device_id"]
    if revoked_at:
        if device_id:
            return {"paired": True, "device_id": device_id}
        if now > expires_at:
            return {"paired": False, "reason": "expired"}
        return {"paired": False, "reason": "revoked"}
    if now > expires_at:
        return {"paired": False, "reason": "expired"}
    return {"paired": False, "reason": "pending"}


# ---------------------------------------------------------------------------
# QR generation
# ---------------------------------------------------------------------------


def _make_qr_png(data: str) -> bytes:
    import qrcode

    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# FastAPI router
# ---------------------------------------------------------------------------

pairing_router = APIRouter()


def _request_store(request: Request) -> TokenStore:
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "auth_store", None) if runtime else None
    return store if store is not None else get_store()


def _request_device_store(request: Request) -> DeviceStore:
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "device_store", None) if runtime else None
    return store if store is not None else get_device_store()


@pairing_router.get("/api/pairing/qr", include_in_schema=False)
async def qr_endpoint(request: Request):
    client_host = request.client.host if request.client else "unknown"
    if not get_rate_limiter().check(client_host):
        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)

    store = _request_store(request)
    device_store = _request_device_store(request)  # noqa: F841

    gen = store.generate("pairing")
    token = gen["token"]
    server_url = str(request.base_url).rstrip("/")
    payload = {
        "pairing_token": token,
        "server_url": server_url,
        "expires_at": gen["expires_at"],
    }
    png = _make_qr_png(json.dumps(payload))

    fmt = (request.query_params.get("format") or "").strip().lower()
    accept = request.headers.get("accept", "")
    if fmt == "json" or "application/json" in accept:
        return JSONResponse(
            {
                "pairing_token": token,
                "pairing_token_masked": token[:12] + "...",
                "expires_at": gen["expires_at"],
                "server_url": server_url,
                "qr_data_url": "data:image/png;base64,"
                + base64.b64encode(png).decode("ascii"),
            }
        )

    return Response(content=png, media_type="image/png", headers={"Cache-Control": "no-store"})


@pairing_router.post("/api/pairing/verify", include_in_schema=False)
async def verify_endpoint(request: Request):
    body = await _read_body(request)
    pairing_token = body.get("pairing_token") or body.get("token")
    if not isinstance(pairing_token, str) or not pairing_token.strip():
        return JSONResponse({"detail": "pairing_token required"}, status_code=422)

    device_info = body.get("device_info")
    if not isinstance(device_info, dict):
        device_info = {}
    device_id = (
        device_info.get("device_id")
        or body.get("device_id")
        or uuid.uuid4().hex[:16]
    )
    device_id = str(device_id)
    name = device_info.get("name") or body.get("device_name") or "mobile"
    fingerprint = device_info.get("fingerprint") or body.get("fingerprint")

    store = _request_store(request)
    device_store = _request_device_store(request)

    consumed = _consume_pairing(store, pairing_token.strip(), device_id)
    if not consumed:
        return JSONResponse({"detail": "invalid or expired pairing token"}, status_code=401)

    device_store.register(device_id, name=name, fingerprint=fingerprint)

    session = store.generate("session", device_id=device_id)
    return JSONResponse(
        {
            "session_token": session["token"],
            "device_id": device_id,
            "expires_at": session["expires_at"],
        }
    )


@pairing_router.get("/api/pairing/status", include_in_schema=False)
async def status_endpoint(request: Request):
    token = request.query_params.get("pairing_token") or request.query_params.get("token")
    if not token:
        try:
            body = await _read_body(request)
            token = body.get("pairing_token") or body.get("token")
        except Exception:  # noqa: BLE001
            token = None
    store = _request_store(request)
    return JSONResponse(_pairing_status(store, str(token) if token else ""))


@pairing_router.post("/api/pairing/revoke", include_in_schema=False)
async def revoke_endpoint(request: Request):
    body = await _read_body(request)
    device_id = body.get("device_id")
    if not isinstance(device_id, str) or not device_id.strip():
        return JSONResponse({"detail": "device_id required"}, status_code=422)
    device_id = device_id.strip()

    device_store = _request_device_store(request)
    device_store.revoke(device_id)

    store = _request_store(request)
    revoked_count = store.revoke_all(device_id)

    return JSONResponse({"revoked": True, "device_id": device_id, "revoked_count": revoked_count})

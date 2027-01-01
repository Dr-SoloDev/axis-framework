"""Token infrastructure for SoloCorp remote access (B1-Auth).

Implements cryptographically secure token generation, Argon2id hashing,
SQLite-backed storage, lifecycle (generate/verify/refresh/revoke/cleanup)
and the FastAPI routes consumed by the app. Tokens are loopback-only:
they are never exposed beyond the ``LoopbackBoundary`` middleware.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from axis_mcp import paths

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TOKEN_TYPES = frozenset({"pairing", "session", "device"})

TOKEN_TTL_SECONDS: dict[str, int] = {
    "pairing": 5 * 60,  # 5 minutes
    "session": 30 * 24 * 3600,  # 30 days (sliding)
    "device": 90 * 24 * 3600,  # 90 days
}

RATE_LIMIT = 10  # requests per window
RATE_WINDOW = 60.0  # seconds

AUTH_SECRET_ENV = "SOLOCORP_AUTH_SECRET"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _parse_iso(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return _now()
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


# ---------------------------------------------------------------------------
# Secret key handling
# ---------------------------------------------------------------------------


def _candidate_env_files() -> list[Path]:
    files: list[Path] = []
    checkout = paths.checkout_root()
    if checkout is not None:
        files.append(checkout / ".env")
    files.append(paths.data_root() / ".env")
    files.append(paths.config_dir() / ".env")
    return files


def _read_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        if not path.is_file():
            return out
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                out[key] = value
    except OSError:
        pass
    return out


def get_auth_secret() -> str:
    """Return the auth secret, auto-generating and persisting it if absent."""

    value = os.environ.get(AUTH_SECRET_ENV, "").strip()
    if value:
        return value

    for env_path in _candidate_env_files():
        data = _read_env_file(env_path)
        if data.get(AUTH_SECRET_ENV):
            secret = data[AUTH_SECRET_ENV].strip()
            if secret:
                os.environ[AUTH_SECRET_ENV] = secret
                return secret

    secret = secrets.token_urlsafe(32)
    os.environ[AUTH_SECRET_ENV] = secret

    # Persist to the data-root .env so it survives restarts.
    target = paths.data_root() / ".env"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        existing = _read_env_file(target)
        existing[AUTH_SECRET_ENV] = secret
        lines = [f"{k}={v}" for k, v in existing.items()]
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
    except OSError:
        pass
    return secret


# ---------------------------------------------------------------------------
# Argon2id hashing (via cryptography)
# ---------------------------------------------------------------------------


def _b64encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.b64decode(value + padding)


def _pepper(token: str) -> str:
    return get_auth_secret() + token


def hash_token(token: str) -> str:
    """Argon2id hash of a token (peppered with the auth secret)."""

    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

    salt = secrets.token_bytes(16)
    iterations = 3
    lanes = 4
    memory_cost = 65536
    length = 32
    kdf = Argon2id(
        salt=salt,
        length=length,
        iterations=iterations,
        lanes=lanes,
        memory_cost=memory_cost,
    )
    digest = kdf.derive(_pepper(token).encode("utf-8"))
    return (
        f"$argon2id$v=19$m={memory_cost},t={iterations},p={lanes}$"
        f"{_b64encode(salt)}${_b64encode(digest)}"
    )


def verify_token_hash(token: str, stored: str) -> bool:
    """Constant-time verification of a token against its Argon2id hash."""

    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
    from cryptography.exceptions import InvalidKey

    if not stored or not stored.startswith("$argon2id$"):
        return False
    parts = stored.split("$")
    # ['', 'argon2id', 'v=19', 'm=...,t=...,p=...', salt, hash]
    if len(parts) != 6:
        return False
    param_str = parts[3]
    params: dict[str, int] = {}
    for chunk in param_str.split(","):
        if "=" in chunk:
            key, _, val = chunk.partition("=")
            params[key.strip()] = int(val.strip())
    memory_cost = params.get("m", 65536)
    iterations = params.get("t", 3)
    lanes = params.get("p", 4)
    try:
        salt = _b64decode(parts[4])
        expected = _b64decode(parts[5])
    except Exception:  # noqa: BLE001
        return False
    kdf = Argon2id(
        salt=salt,
        length=len(expected),
        iterations=iterations,
        lanes=lanes,
        memory_cost=memory_cost,
    )
    try:
        kdf.verify(_pepper(token).encode("utf-8"), expected)
        return True
    except (InvalidKey, Exception):  # noqa: BLE001
        return False


def lookup_hash(token: str) -> str:
    return hashlib.sha256(_pepper(token).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------


class RateLimiter:
    def __init__(self, limit: int = RATE_LIMIT, window: float = RATE_WINDOW):
        self.limit = limit
        self.window = window
        self._hits: dict[str, list[float]] = {}

    def check(self, key: str) -> bool:
        now = time.time()
        hits = [t for t in self._hits.get(key, []) if now - t < self.window]
        if len(hits) >= self.limit:
            self._hits[key] = hits
            return False
        hits.append(now)
        self._hits[key] = hits
        return True

    def reset(self) -> None:
        self._hits.clear()


_rate_limiter = RateLimiter()


def get_rate_limiter() -> RateLimiter:
    return _rate_limiter


def reset_rate_limits() -> None:
    _rate_limiter.reset()


# ---------------------------------------------------------------------------
# Token store (SQLite)
# ---------------------------------------------------------------------------


class TokenStore:
    def __init__(self, db_path: Optional[str | Path] = None):
        if db_path is None:
            self.db_path = paths.bus_dir() / "solocorp-auth.db"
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
                CREATE TABLE IF NOT EXISTS tokens (
                    token_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL,
                    lookup_hash TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT,
                    device_id TEXT,
                    last_used_at TEXT
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tokens_device ON tokens(device_id)"
            )
            conn.commit()

    # -- generate -----------------------------------------------------------

    def generate(
        self, token_type: str, device_id: Optional[str] = None
    ) -> dict[str, Any]:
        if token_type not in TOKEN_TYPES:
            raise ValueError(f"unknown token type: {token_type}")

        token_id = uuid4().hex
        plain = f"{token_type}_{secrets.token_urlsafe(32)}"

        now = _now()
        expires = now + timedelta(seconds=TOKEN_TTL_SECONDS[token_type])

        record = {
            "token_id": token_id,
            "token_hash": hash_token(plain),
            "lookup_hash": lookup_hash(plain),
            "type": token_type,
            "created_at": _iso(now),
            "expires_at": _iso(expires),
            "revoked_at": None,
            "device_id": device_id,
            "last_used_at": None,
        }

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tokens
                (token_id, token_hash, lookup_hash, type, created_at,
                 expires_at, revoked_at, device_id, last_used_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["token_id"],
                    record["token_hash"],
                    record["lookup_hash"],
                    record["type"],
                    record["created_at"],
                    record["expires_at"],
                    record["revoked_at"],
                    record["device_id"],
                    record["last_used_at"],
                ),
            )
            conn.commit()

        return {
            "token_id": token_id,
            "token": plain,
            "type": token_type,
            "created_at": record["created_at"],
            "expires_at": record["expires_at"],
            "device_id": device_id,
        }

    # -- verify ------------------------------------------------------------

    def _row_for(self, plain_token: str) -> Optional[sqlite3.Row]:
        lh = lookup_hash(plain_token)
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM tokens WHERE lookup_hash = ?", (lh,))
            return cur.fetchone()

    def verify(self, plain_token: str) -> dict[str, Any]:
        if not isinstance(plain_token, str) or not plain_token.strip():
            return {"valid": False, "reason": "missing_token"}

        row = self._row_for(plain_token)
        if row is None:
            return {"valid": False, "reason": "not_found"}

        now = _now()
        expires_at = _parse_iso(row["expires_at"])
        revoked_at = row["revoked_at"]

        if revoked_at:
            return {
                "valid": False,
                "reason": "revoked",
                "type": row["type"],
                "expires_at": row["expires_at"],
                "device_id": row["device_id"],
                "token_id": row["token_id"],
            }

        if now > expires_at:
            return {
                "valid": False,
                "reason": "expired",
                "type": row["type"],
                "expires_at": row["expires_at"],
                "device_id": row["device_id"],
                "token_id": row["token_id"],
            }

        if not verify_token_hash(plain_token, row["token_hash"]):
            return {"valid": False, "reason": "invalid_signature"}

        token_type = row["type"]
        # sliding window for session tokens
        new_expires = expires_at
        if token_type == "session":
            new_expires = now + timedelta(seconds=TOKEN_TTL_SECONDS["session"])
        with self._connect() as conn:
            conn.execute(
                "UPDATE tokens SET last_used_at = ?, expires_at = ? WHERE token_id = ?",
                (_iso(now), _iso(new_expires), row["token_id"]),
            )
            conn.commit()

        return {
            "valid": True,
            "type": token_type,
            "expires_at": _iso(new_expires),
            "device_id": row["device_id"],
            "token_id": row["token_id"],
        }

    def refresh(self, plain_token: str) -> dict[str, Any]:
        result = self.verify(plain_token)
        if not result.get("valid"):
            return result
        return {
            "valid": True,
            "token": plain_token,
            "type": result["type"],
            "expires_at": result["expires_at"],
            "device_id": result["device_id"],
            "token_id": result["token_id"],
        }

    # -- revoke ------------------------------------------------------------

    def revoke(self, token_id: str) -> bool:
        now = _iso(_now())
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tokens SET revoked_at = ? WHERE token_id = ? AND revoked_at IS NULL",
                (now, token_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def revoke_all(self, device_id: str) -> int:
        now = _iso(_now())
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tokens SET revoked_at = ? WHERE device_id = ? AND revoked_at IS NULL",
                (now, device_id),
            )
            conn.commit()
            return cur.rowcount

    # -- list --------------------------------------------------------------

    def list_tokens(self, device_id: Optional[str] = None) -> list[dict[str, Any]]:
        query = (
            "SELECT token_id, type, created_at, expires_at, revoked_at, "
            "device_id, last_used_at FROM tokens"
        )
        params: tuple = ()
        if device_id is not None:
            query += " WHERE device_id = ?"
            params = (device_id,)
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            out.append(
                {
                    "token_id": row["token_id"],
                    "type": row["type"],
                    "created_at": row["created_at"],
                    "expires_at": row["expires_at"],
                    "revoked_at": row["revoked_at"],
                    "device_id": row["device_id"],
                    "last_used_at": row["last_used_at"],
                    "masked": "********",
                    "active": row["revoked_at"] is None,
                }
            )
        return out

    # -- cleanup -----------------------------------------------------------

    def cleanup(self) -> int:
        now = _iso(_now())
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM tokens WHERE expires_at < ?", (now,))
            conn.commit()
            return cur.rowcount


# ---------------------------------------------------------------------------
# Module-level convenience (default store)
# ---------------------------------------------------------------------------

_default_store: Optional[TokenStore] = None


def get_store() -> TokenStore:
    global _default_store
    if _default_store is None:
        _default_store = TokenStore()
    return _default_store


def reset_default_store() -> None:
    global _default_store
    _default_store = None


def generate_token(token_type: str, device_id: Optional[str] = None) -> dict[str, Any]:
    return get_store().generate(token_type, device_id=device_id)


def verify_token(plain_token: str) -> dict[str, Any]:
    return get_store().verify(plain_token)


def revoke_token(token_id: str) -> bool:
    return get_store().revoke(token_id)


def revoke_all_for_device(device_id: str) -> int:
    return get_store().revoke_all(device_id)


def list_tokens(device_id: Optional[str] = None) -> list[dict[str, Any]]:
    return get_store().list_tokens(device_id=device_id)


def cleanup_expired() -> int:
    return get_store().cleanup()


# ---------------------------------------------------------------------------
# FastAPI router
# ---------------------------------------------------------------------------

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

auth_router = APIRouter()


def _request_store(request: Request) -> TokenStore:
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "auth_store", None) if runtime else None
    return store if store is not None else get_store()


async def _read_body(request: Request) -> dict[str, Any]:
    try:
        data = await request.json()
        if isinstance(data, dict):
            return data
    except Exception:  # noqa: BLE001
        pass
    try:
        form = await request.form()
        return {k: v for k, v in form.items() if isinstance(v, str)}
    except Exception:  # noqa: BLE001
        return {}


@auth_router.post("/api/auth/token/generate", include_in_schema=False)
async def generate_endpoint(request: Request):
    client_host = request.client.host if request.client else "unknown"
    if not _rate_limiter.check(client_host):
        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)

    body = await _read_body(request)
    token_type = str(body.get("type", "")).strip().lower()
    if token_type not in TOKEN_TYPES:
        return JSONResponse({"detail": "invalid token type"}, status_code=422)
    device_id = body.get("device_id")
    if device_id is not None:
        device_id = str(device_id)

    try:
        result = _request_store(request).generate(token_type, device_id=device_id)
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=422)
    return JSONResponse(result)


@auth_router.post("/api/auth/token/verify", include_in_schema=False)
async def verify_endpoint(request: Request):
    body = await _read_body(request)
    token = body.get("token")
    if not isinstance(token, str) or not token.strip():
        return JSONResponse({"detail": "token required"}, status_code=422)
    result = _request_store(request).verify(token.strip())
    return JSONResponse(result)


@auth_router.post("/api/auth/token/revoke", include_in_schema=False)
async def revoke_endpoint(request: Request):
    body = await _read_body(request)
    token_id = body.get("token_id")
    token = body.get("token")
    store = _request_store(request)
    if not token_id and isinstance(token, str) and token.strip():
        v = store.verify(token.strip())
        token_id = v.get("token_id")
    if not token_id:
        return JSONResponse({"detail": "token_id required"}, status_code=422)
    revoked = store.revoke(str(token_id))
    return JSONResponse({"revoked": revoked, "token_id": str(token_id)})


@auth_router.post("/api/auth/token/revoke-all", include_in_schema=False)
async def revoke_all_endpoint(request: Request):
    body = await _read_body(request)
    device_id = body.get("device_id")
    if not isinstance(device_id, str) or not device_id.strip():
        return JSONResponse({"detail": "device_id required"}, status_code=422)
    count = _request_store(request).revoke_all(device_id.strip())
    return JSONResponse({"revoked_count": count, "device_id": device_id.strip()})


@auth_router.get("/api/auth/tokens", include_in_schema=False)
async def list_tokens_endpoint(request: Request):
    device_id = request.query_params.get("device_id")
    tokens = _request_store(request).list_tokens(
        device_id=device_id.strip()
        if isinstance(device_id, str) and device_id.strip()
        else None
    )
    return JSONResponse({"tokens": tokens})

"""File transfer (upload/download) for SoloCorp remote access (B6-Upload + File Bridge).

Extended from B6-Upload to File Bridge Module:
- file_transfers table: direction, status, chunks tracking
- upload_chunks table: per-chunk tracking for resume support
- SHA-256 verify on download
- Resume on reconnect (chunk-based)
- Request file from PC (allowed dirs)
- WebSocket progress (planned)
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import (
    APIRouter,
    File,
    Form,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse, JSONResponse

from axis_mcp import paths

MAX_UPLOAD_SIZE = int(os.environ.get("SOLOCORP_MAX_UPLOAD_SIZE", 50 * 1024 * 1024))
MAX_CHUNK_SIZE = int(os.environ.get("SOLOCORP_MAX_CHUNK_SIZE", 5 * 1024 * 1024))

BLOCKED_EXTENSIONS = {
    ".exe",
    ".bat",
    ".cmd",
    ".sh",
    ".ps1",
    ".msi",
    ".dll",
    ".com",
    ".scr",
}
BLOCKED_MIMES = {
    "application/x-msdownload",
    "application/x-sh",
    "application/x-executable",
}

ALLOWED_PC_DIRS = ["uploads", "central_bus", "bus"]

PREVIEWABLE_MIMES = {
    "text/plain",
    "text/html",
    "text/css",
    "text/javascript",
    "application/json",
    "application/xml",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "application/pdf",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _uploads_dir() -> Path:
    d = paths.bus_dir() / "uploads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _db_path() -> Path:
    p = paths.bus_dir() / "solocorp-files.db"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


class FileStore:
    def __init__(self, db_path=None, uploads_dir=None):
        self.db_path = Path(db_path) if db_path else _db_path()
        self.uploads_dir = Path(uploads_dir) if uploads_dir else _uploads_dir()
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    file_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    mime_type TEXT,
                    path TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    uploaded_by TEXT,
                    checksum TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS file_transfers (
                    transfer_id TEXT PRIMARY KEY,
                    device_id TEXT,
                    direction TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    size_bytes INTEGER,
                    sha256 TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    chunks_total INTEGER DEFAULT 0,
                    chunks_received INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    source_path TEXT,
                    dest_path TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS upload_chunks (
                    upload_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    received_at TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    PRIMARY KEY (upload_id, chunk_index)
                )
                """
            )
            conn.commit()

    def _sanitize(self, filename: str) -> str:
        name = os.path.basename(filename or "")
        name = name.replace("\x00", "")
        name = name.replace("..", "")
        name = name.strip()
        if not name:
            name = "file"
        return name

    def _validate(self, filename: str, mime_type: str, size: int) -> tuple[bool, str]:
        if size > MAX_UPLOAD_SIZE:
            return False, "file too large"
        ext = os.path.splitext(filename)[1].lower()
        if ext in BLOCKED_EXTENSIONS:
            return False, "executable files not allowed"
        if mime_type in BLOCKED_MIMES:
            return False, "mime type not allowed"
        if ".." in filename or "/" in filename or "\\" in filename:
            if filename != os.path.basename(filename):
                return False, "path traversal not allowed"
        return True, ""

    # --- Core file operations ---

    def save(
        self, data: bytes, filename: str, mime_type: str = "", uploaded_by: str = ""
    ) -> dict[str, Any]:
        raw = filename or ""
        if ".." in raw or "/" in raw or "\\" in raw:
            raise ValueError("path traversal not allowed")
        safe_name = self._sanitize(filename)
        size = len(data)
        ok, reason = self._validate(safe_name, mime_type, size)
        if not ok:
            raise ValueError(reason)
        file_id = uuid.uuid4().hex
        dest = self.uploads_dir / f"{file_id}_{safe_name}"
        dest.write_bytes(data)
        checksum = hashlib.sha256(data).hexdigest()
        uploaded_at = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO files (file_id, name, size, mime_type, path, uploaded_at, uploaded_by, checksum)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    file_id,
                    safe_name,
                    size,
                    mime_type,
                    str(dest),
                    uploaded_at,
                    uploaded_by,
                    checksum,
                ),
            )
            conn.commit()
        return {
            "file_id": file_id,
            "name": safe_name,
            "size": size,
            "mime_type": mime_type,
            "uploaded_at": uploaded_at,
            "uploaded_by": uploaded_by,
            "checksum": checksum,
            "path": str(dest),
        }

    def get(self, file_id: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM files WHERE file_id = ?", (file_id,)
            ).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_files(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM files ORDER BY uploaded_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete(self, file_id: str) -> bool:
        info = self.get(file_id)
        if info is None:
            return False
        try:
            Path(info["path"]).unlink(missing_ok=True)
        except Exception:
            pass
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM files WHERE file_id = ?", (file_id,))
            conn.commit()
            return cur.rowcount > 0

    def verify_checksum(self, file_id: str) -> dict[str, Any]:
        info = self.get(file_id)
        if info is None:
            return {"valid": False, "reason": "file not found"}
        path = Path(info["path"])
        if not path.is_file():
            return {"valid": False, "reason": "file missing on disk"}
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        stored = info.get("checksum")
        if stored is None:
            return {"valid": False, "reason": "no stored checksum"}
        if actual == stored:
            return {"valid": True, "checksum": actual, "size": len(data)}
        return {
            "valid": False,
            "reason": "checksum mismatch",
            "expected": stored,
            "actual": actual,
        }

    # --- Chunked upload with resume support ---

    def save_chunk(
        self,
        upload_id: str,
        chunk: bytes,
        index: int,
        total: int,
        filename: str = "",
        mime_type: str = "",
        uploaded_by: str = "",
    ) -> dict[str, Any]:
        chunk_dir = self.uploads_dir / "_chunks" / upload_id
        chunk_dir.mkdir(parents=True, exist_ok=True)
        (chunk_dir / f"chunk_{index}").write_bytes(chunk)

        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO upload_chunks (upload_id, chunk_index, received_at, size)
                   VALUES (?, ?, ?, ?)""",
                (upload_id, index, _now_iso(), len(chunk)),
            )
            conn.commit()

        received_indices = self.get_received_chunks(upload_id)
        received_count = len(received_indices)

        if received_count >= total:
            data = b""
            for i in range(total):
                chunk_path = chunk_dir / f"chunk_{i}"
                if chunk_path.is_file():
                    data += chunk_path.read_bytes()
                else:
                    return {
                        "upload_id": upload_id,
                        "received": received_count,
                        "total": total,
                        "done": False,
                        "error": f"missing chunk {i}",
                    }
            for i in range(total):
                try:
                    (chunk_dir / f"chunk_{i}").unlink(missing_ok=True)
                except Exception:
                    pass
            try:
                chunk_dir.rmdir()
            except Exception:
                pass
            with self._connect() as conn:
                conn.execute(
                    "DELETE FROM upload_chunks WHERE upload_id = ?", (upload_id,)
                )
                conn.commit()
            return self.save(data, filename or "file", mime_type, uploaded_by)
        return {
            "upload_id": upload_id,
            "received": received_count,
            "total": total,
            "received_indices": received_indices,
            "done": False,
        }

    def get_received_chunks(self, upload_id: str) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT chunk_index FROM upload_chunks WHERE upload_id = ?",
                (upload_id,),
            ).fetchall()
        return [r["chunk_index"] for r in rows]

    def get_missing_chunks(self, upload_id: str, total: int) -> list[int]:
        received = set(self.get_received_chunks(upload_id))
        return [i for i in range(total) if i not in received]

    # --- Transfer tracking ---

    def create_transfer(
        self,
        direction: str,
        filename: str,
        device_id: str = "",
        size_bytes: int = 0,
        sha256: str = "",
        chunks_total: int = 0,
        source_path: str = "",
        dest_path: str = "",
    ) -> dict[str, Any]:
        transfer_id = uuid.uuid4().hex
        created_at = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO file_transfers (transfer_id, device_id, direction, filename,
                   size_bytes, sha256, status, chunks_total, chunks_received, created_at,
                   source_path, dest_path) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, 0, ?, ?, ?)""",
                (
                    transfer_id,
                    device_id,
                    direction,
                    filename,
                    size_bytes,
                    sha256,
                    chunks_total,
                    created_at,
                    source_path,
                    dest_path,
                ),
            )
            conn.commit()
        return {
            "transfer_id": transfer_id,
            "status": "pending",
            "direction": direction,
            "filename": filename,
            "created_at": created_at,
        }

    def update_transfer_status(
        self,
        transfer_id: str,
        status: str,
        chunks_received: int = None,
        sha256: str = None,
        completed_at: str = None,
    ) -> bool:
        with self._connect() as conn:
            updates = ["status = ?"]
            params = [status]
            if chunks_received is not None:
                updates.append("chunks_received = ?")
                params.append(chunks_received)
            if sha256 is not None:
                updates.append("sha256 = ?")
                params.append(sha256)
            if completed_at is not None:
                updates.append("completed_at = ?")
                params.append(completed_at)
            if status == "completed" and completed_at is None:
                updates.append("completed_at = ?")
                params.append(_now_iso())
            params.append(transfer_id)
            cur = conn.execute(
                f"UPDATE file_transfers SET {', '.join(updates)} WHERE transfer_id = ?",
                params,
            )
            conn.commit()
            return cur.rowcount > 0

    def get_transfer(self, transfer_id: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM file_transfers WHERE transfer_id = ?", (transfer_id,)
            ).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_transfers(
        self, direction: str = None, status: str = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM file_transfers"
        params = []
        conditions = []
        if direction:
            conditions.append("direction = ?")
            params.append(direction)
        if status:
            conditions.append("status = ?")
            params.append(status)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    # --- Request file from PC ---

    def list_pc_files(self, subdir: str = "") -> list[dict[str, Any]]:
        base = paths.bus_dir()
        if subdir:
            subdir = subdir.replace("..", "").strip("/")
            target = base / subdir
        else:
            target = base
        if not target.is_dir():
            return []
        resolved = target.resolve()
        if not resolved.is_relative_to(base.resolve()):
            return []
        result = []
        try:
            for entry in sorted(target.iterdir()):
                if entry.is_file():
                    result.append(
                        {
                            "name": entry.name,
                            "path": str(entry.relative_to(base)),
                            "size": entry.stat().st_size,
                            "is_file": True,
                        }
                    )
                elif entry.is_dir() and not entry.name.startswith("."):
                    result.append(
                        {
                            "name": entry.name,
                            "path": str(entry.relative_to(base)),
                            "size": 0,
                            "is_file": False,
                        }
                    )
        except PermissionError:
            pass
        return result

    def request_pc_file(self, rel_path: str) -> Optional[Path]:
        base = paths.bus_dir().resolve()
        rel_path = rel_path.replace("..", "").strip("/")
        target = (base / rel_path).resolve()
        if not target.is_relative_to(base):
            return None
        if not target.is_file():
            return None
        return target

    def is_previewable(self, mime_type: str) -> bool:
        return mime_type in PREVIEWABLE_MIMES or mime_type.startswith("text/")


# --- Module-level convenience ---

_default_file_store = None


def get_file_store() -> FileStore:
    global _default_file_store
    if _default_file_store is None:
        _default_file_store = FileStore()
    return _default_file_store


def reset_default_file_store():
    global _default_file_store
    _default_file_store = None


def _request_file_store(request: Request) -> FileStore:
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    store = getattr(runtime, "file_store", None) if runtime else None
    return store if store is not None else get_file_store()


# --- FastAPI router ---
# IMPORTANT: static routes MUST come before parameterized /api/files/{file_id}

file_router = APIRouter()


# --- Static routes (before /api/files/{file_id}) ---


@file_router.get("/api/files", include_in_schema=False)
async def list_files(request: Request):
    store = _request_file_store(request)
    files = store.list_files()
    return JSONResponse({"files": files})


@file_router.post("/api/files/upload", include_in_schema=False)
async def upload_file(request: Request):
    store = _request_file_store(request)
    try:
        form = await request.form()
    except Exception:
        form = {}
    upload = None
    for k, v in form.items() if hasattr(form, "items") else []:
        if hasattr(v, "read"):
            upload = v
            break
    if upload is None:
        try:
            data = await request.body()
        except Exception:
            data = b""
        return JSONResponse({"detail": "file required"}, status_code=422)
    filename = getattr(upload, "filename", None) or "file"
    mime_type = getattr(upload, "content_type", None) or ""
    uploaded_by = ""
    try:
        uploaded_by = form.get("uploaded_by", "") if hasattr(form, "get") else ""
    except Exception:
        uploaded_by = ""
    if not isinstance(uploaded_by, str):
        uploaded_by = ""
    content = await upload.read()
    if len(content) > MAX_UPLOAD_SIZE:
        return JSONResponse({"detail": "file too large"}, status_code=413)
    try:
        meta = store.save(content, filename, mime_type, uploaded_by)
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=422)
    transfer = store.create_transfer(
        direction="upload",
        filename=meta["name"],
        size_bytes=meta["size"],
        sha256=meta["checksum"],
        source_path="",
        dest_path=meta["path"],
    )
    store.update_transfer_status(transfer["transfer_id"], "completed")
    meta["transfer_id"] = transfer["transfer_id"]
    return JSONResponse(meta)


@file_router.post("/api/files/upload/chunked", include_in_schema=False)
async def upload_chunked(request: Request):
    store = _request_file_store(request)
    form = await request.form()
    upload_id = str(form.get("upload_id") or uuid.uuid4().hex)
    index = int(form.get("chunk_index", form.get("index", 0)))
    total = int(form.get("total_chunks", form.get("total", 1)))
    filename = str(form.get("filename", form.get("name", "file")))
    mime_type = str(form.get("mime_type", form.get("content_type", "")))
    uploaded_by = str(form.get("uploaded_by", ""))
    upload = None
    for k, v in form.items():
        if hasattr(v, "read"):
            upload = v
            break
    if upload is None:
        return JSONResponse({"detail": "chunk required"}, status_code=422)
    chunk = await upload.read()
    result = store.save_chunk(
        upload_id, chunk, index, total, filename, mime_type, uploaded_by
    )
    if isinstance(result, dict) and result.get("done") is False:
        return JSONResponse(result)
    if isinstance(result, dict) and "file_id" in result:
        transfer = store.create_transfer(
            direction="upload",
            filename=result.get("name", filename),
            size_bytes=result.get("size", 0),
            sha256=result.get("checksum", ""),
            chunks_total=total,
            source_path="",
            dest_path=result.get("path", ""),
        )
        store.update_transfer_status(
            transfer["transfer_id"], "completed", chunks_received=total
        )
        result["transfer_id"] = transfer["transfer_id"]
    return JSONResponse(result)


@file_router.get("/api/files/verify/{file_id}", include_in_schema=False)
async def verify_file(file_id: str, request: Request):
    store = _request_file_store(request)
    result = store.verify_checksum(file_id)
    return JSONResponse(result)


@file_router.get("/api/files/preview/{file_id}", include_in_schema=False)
async def preview_file(file_id: str, request: Request):
    store = _request_file_store(request)
    info = store.get(file_id)
    if info is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    mime = info.get("mime_type") or ""
    previewable = store.is_previewable(mime)
    return JSONResponse(
        {
            "file_id": file_id,
            "name": info["name"],
            "mime_type": mime,
            "size": info["size"],
            "previewable": previewable,
            "checksum": info.get("checksum"),
        }
    )


@file_router.post("/api/files/upload/resume", include_in_schema=False)
async def resume_upload(request: Request):
    store = _request_file_store(request)
    try:
        body = await request.json()
    except Exception:
        body = {}
    upload_id = body.get("upload_id")
    total = body.get("total_chunks", 0)
    if not upload_id:
        return JSONResponse({"detail": "upload_id required"}, status_code=422)
    received = store.get_received_chunks(upload_id)
    missing = store.get_missing_chunks(upload_id, total) if total > 0 else []
    return JSONResponse(
        {
            "upload_id": upload_id,
            "received": received,
            "missing": missing,
            "received_count": len(received),
            "total": total,
        }
    )


@file_router.get("/api/files/pc/browse", include_in_schema=False)
async def browse_pc_files(request: Request):
    store = _request_file_store(request)
    subdir = request.query_params.get("dir", "")
    entries = store.list_pc_files(subdir)
    return JSONResponse({"entries": entries, "dir": subdir})


@file_router.get("/api/files/pc/request", include_in_schema=False)
async def request_pc_file(request: Request):
    store = _request_file_store(request)
    rel_path = request.query_params.get("path", "")
    if not rel_path:
        return JSONResponse({"detail": "path required"}, status_code=422)
    target = store.request_pc_file(rel_path)
    if target is None:
        return JSONResponse(
            {"detail": "file not found or not allowed"}, status_code=404
        )
    transfer = store.create_transfer(
        direction="download",
        filename=target.name,
        size_bytes=target.stat().st_size,
        source_path=rel_path,
        dest_path="",
    )
    store.update_transfer_status(transfer["transfer_id"], "completed")
    return FileResponse(
        target, filename=target.name, media_type="application/octet-stream"
    )


@file_router.get("/api/files/transfers", include_in_schema=False)
async def list_transfers(request: Request):
    store = _request_file_store(request)
    direction = request.query_params.get("direction")
    status = request.query_params.get("status")
    limit = int(request.query_params.get("limit", "50"))
    transfers = store.list_transfers(direction=direction, status=status, limit=limit)
    return JSONResponse({"transfers": transfers})


@file_router.get("/api/files/transfers/{transfer_id}", include_in_schema=False)
async def get_transfer(transfer_id: str, request: Request):
    store = _request_file_store(request)
    transfer = store.get_transfer(transfer_id)
    if transfer is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    return JSONResponse(transfer)


# --- File Bridge: agent-push ---


@file_router.post("/api/files/agent-push/{task_id}", include_in_schema=False)
async def agent_push(task_id: str, request: Request):
    store = _request_file_store(request)
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    task = None
    if runtime and hasattr(runtime, "tasks"):
        try:
            tasks = runtime.tasks() if callable(runtime.tasks) else runtime.tasks
            task = next((t for t in tasks if t.get("task_id") == task_id), None)
        except Exception:
            pass
    if task is None:
        return JSONResponse({"detail": "task not found"}, status_code=404)
    artifacts = task.get("artifacts") or []
    if not artifacts:
        return JSONResponse({"detail": "no artifacts for this task"}, status_code=404)
    pushed = []
    for art in artifacts:
        raw = str(art.get("path") or "")
        if not raw:
            continue
        path = Path(raw)
        if not path.is_file():
            continue
        try:
            root = paths.central_bus_dir().resolve()
            if not path.resolve().is_relative_to(root):
                continue
        except Exception:
            continue
        transfer = store.create_transfer(
            direction="agent_push",
            filename=path.name,
            size_bytes=path.stat().st_size,
            source_path=raw,
            dest_path="",
            device_id="",
        )
        store.update_transfer_status(
            transfer["transfer_id"],
            "completed",
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        pushed.append(
            {
                "transfer_id": transfer["transfer_id"],
                "filename": path.name,
                "size": path.stat().st_size,
                "download_url": f"/api/files/pc/request?path={path.relative_to(paths.bus_dir().resolve())}",
            }
        )
    if not pushed:
        return JSONResponse({"detail": "no downloadable artifacts"}, status_code=404)
    return JSONResponse({"task_id": task_id, "pushed": pushed, "count": len(pushed)})


@file_router.get("/api/files/agent-artifacts", include_in_schema=False)
async def list_agent_artifacts(request: Request):
    runtime = getattr(getattr(request, "app", None), "state", None)
    runtime = getattr(runtime, "runtime", None) if runtime else None
    result = []
    if runtime and hasattr(runtime, "tasks"):
        try:
            tasks = runtime.tasks() if callable(runtime.tasks) else runtime.tasks
            for task in tasks:
                for idx, art in enumerate(task.get("artifacts") or []):
                    raw = str(art.get("path") or "")
                    if not raw:
                        continue
                    path = Path(raw)
                    if not path.is_file():
                        continue
                    result.append(
                        {
                            "task_id": task.get("task_id"),
                            "task_title": task.get("title", ""),
                            "index": idx,
                            "filename": path.name,
                            "size": path.stat().st_size,
                            "download_url": f"/api/files/pc/request?path={path.relative_to(paths.bus_dir().resolve())}",
                        }
                    )
        except Exception:
            pass
    return JSONResponse({"artifacts": result})



# --- Parameterized routes (after static) ---


@file_router.get("/api/files/{file_id}", include_in_schema=False)
async def download_file(file_id: str, request: Request, verify: bool = False):
    store = _request_file_store(request)
    info = store.get(file_id)
    if info is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    path = Path(info["path"])
    if not path.is_file():
        return JSONResponse({"detail": "not found"}, status_code=404)
    if verify:
        v = store.verify_checksum(file_id)
        if not v["valid"]:
            return JSONResponse(
                {"detail": "checksum verification failed", "reason": v.get("reason")},
                status_code=422,
            )
    return FileResponse(
        path,
        filename=info["name"],
        media_type=info.get("mime_type") or "application/octet-stream",
    )


@file_router.delete("/api/files/{file_id}", include_in_schema=False)
async def delete_file(file_id: str, request: Request):
    store = _request_file_store(request)
    ok = store.delete(file_id)
    if not ok:
        return JSONResponse({"detail": "not found"}, status_code=404)
    return JSONResponse({"deleted": True, "file_id": file_id})


# --- WebSocket progress ---


@file_router.websocket("/ws/files/progress/{upload_id}")
async def ws_progress(websocket: WebSocket, upload_id: str):
    await websocket.accept()
    try:
        runtime = getattr(getattr(websocket.app, "state", None), "runtime", None)
        store = getattr(runtime, "file_store", None) if runtime else None
        if store is None:
            store = get_file_store()
        received = store.get_received_chunks(upload_id)
        await websocket.send_json(
            {"upload_id": upload_id, "received": received, "done": False}
        )
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                received = store.get_received_chunks(upload_id)
                await websocket.send_json(
                    {"upload_id": upload_id, "received": received, "done": False}
                )
            elif data == "close":
                break
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass

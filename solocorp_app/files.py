"""File transfer (upload/download) for SoloCorp remote access (B6-Upload)."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from axis_mcp import paths


MAX_UPLOAD_SIZE = int(os.environ.get("SOLOCORP_MAX_UPLOAD_SIZE", 50 * 1024 * 1024))

BLOCKED_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".msi", ".dll", ".com", ".scr"}
BLOCKED_MIMES = {"application/x-msdownload", "application/x-sh", "application/x-executable"}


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
            conn.commit()

    def _sanitize(self, filename: str) -> str:
        name = os.path.basename(filename or "")
        name = name.replace("\x00", "")
        # remove path traversal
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
            # path traversal attempt
            if filename != os.path.basename(filename):
                return False, "path traversal not allowed"
        return True, ""

    def save(self, data: bytes, filename: str, mime_type: str = "", uploaded_by: str = "") -> dict[str, Any]:
        raw = filename or ""
        if ".." in raw or "/" in raw or "\\" in raw:
            raise ValueError("path traversal not allowed")
        safe_name = self._sanitize(filename)
        size = len(data)
        ok, reason = self._validate(safe_name, mime_type, size)
        if not ok:
            raise ValueError(reason)
        file_id = uuid.uuid4().hex
        # avoid collisions
        dest = self.uploads_dir / f"{file_id}_{safe_name}"
        dest.write_bytes(data)
        checksum = hashlib.sha256(data).hexdigest()
        uploaded_at = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO files (file_id, name, size, mime_type, path, uploaded_at, uploaded_by, checksum)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (file_id, safe_name, size, mime_type, str(dest), uploaded_at, uploaded_by, checksum),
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
            row = conn.execute("SELECT * FROM files WHERE file_id = ?", (file_id,)).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_files(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM files ORDER BY uploaded_at DESC").fetchall()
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

    # chunked upload support (simple)
    def save_chunk(self, upload_id: str, chunk: bytes, index: int, total: int, filename: str = "", mime_type: str = "", uploaded_by: str = "") -> dict[str, Any]:
        # store chunks in uploads/_chunks/{upload_id}
        chunk_dir = self.uploads_dir / "_chunks" / upload_id
        chunk_dir.mkdir(parents=True, exist_ok=True)
        (chunk_dir / f"chunk_{index}").write_bytes(chunk)
        # if last chunk received, assemble
        received = list(chunk_dir.glob("chunk_*"))
        if len(received) >= total:
            data = b""
            for i in range(total):
                data += (chunk_dir / f"chunk_{i}").read_bytes()
            # cleanup
            for f in received:
                try:
                    f.unlink()
                except Exception:
                    pass
            try:
                chunk_dir.rmdir()
            except Exception:
                pass
            return self.save(data, filename or "file", mime_type, uploaded_by)
        return {"upload_id": upload_id, "received": len(received), "total": total, "done": False}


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


file_router = APIRouter()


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
    for k, v in (form.items() if hasattr(form, "items") else []):
        if hasattr(v, "read"):
            upload = v
            break
    # also support direct UploadFile via query? handle request body
    if upload is None:
        # try request.files
        try:
            data = await request.body()
        except Exception:
            data = b""
        # cannot determine filename; reject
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
    result = store.save_chunk(upload_id, chunk, index, total, filename, mime_type, uploaded_by)
    if isinstance(result, dict) and result.get("done") is False:
        return JSONResponse(result)
    return JSONResponse(result)


@file_router.get("/api/files/{file_id}", include_in_schema=False)
async def download_file(file_id: str, request: Request):
    store = _request_file_store(request)
    info = store.get(file_id)
    if info is None:
        return JSONResponse({"detail": "not found"}, status_code=404)
    path = Path(info["path"])
    if not path.is_file():
        return JSONResponse({"detail": "not found"}, status_code=404)
    return FileResponse(path, filename=info["name"], media_type=info.get("mime_type") or "application/octet-stream")


@file_router.delete("/api/files/{file_id}", include_in_schema=False)
async def delete_file(file_id: str, request: Request):
    store = _request_file_store(request)
    ok = store.delete(file_id)
    if not ok:
        return JSONResponse({"detail": "not found"}, status_code=404)
    return JSONResponse({"deleted": True, "file_id": file_id})

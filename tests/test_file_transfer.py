"""B6-File transfer (SOLOCORP-REMOTE-ACCESS-D1 §5/§8)."""
from __future__ import annotations
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from axis_mcp.module_host import ModuleHost
from axis_mcp.module_registry import ModuleRegistry
from axis_mcp.task_tracking import TaskTracker
from solocorp_app.app import create_app
from solocorp_app.auth import reset_rate_limits, reset_default_store
from solocorp_app.files import reset_default_file_store, get_file_store, FileStore
from solocorp_app.pairing import reset_default_device_store
from solocorp_app.provider import ProviderStore
from solocorp_app.runtime import AppRuntime

BASE_URL = "http://127.0.0.1:8766"

@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SOLOCORP_DATA_DIR", str(tmp_path / "data"))
    reset_rate_limits()
    reset_default_store()
    reset_default_device_store()
    reset_default_file_store()
    registry = ModuleRegistry(registry_path=tmp_path / "config" / "module-registry.json", state_path=tmp_path / "state" / "module-registry.state.json")
    runtime = AppRuntime(registry=registry, host=ModuleHost(registry), provider=ProviderStore(config_path=tmp_path / "provider" / "provider.json", credentials_path=tmp_path / "provider" / "provider.credentials.json", env={}), tracker=TaskTracker(tmp_path / "tasks"), health_interval=0)
    runtime.file_store = FileStore(db_path=tmp_path / "data" / "bus" / "solocorp-files.db", uploads_dir=tmp_path / "data" / "bus" / "uploads")
    with TestClient(create_app(runtime), base_url=BASE_URL) as tc:
        yield tc, runtime, tmp_path

def test_upload(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("hello.txt", b"hello world", "text/plain")})
    assert r.status_code == 200
    data = r.json()
    assert "file_id" in data
    assert data["name"] == "hello.txt"
    assert data["size"] == 11

def test_download(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("hello.txt", b"hello world", "text/plain")})
    fid = r.json()["file_id"]
    d = tc.get(f"/api/files/{fid}")
    assert d.status_code == 200
    assert d.content == b"hello world"

def test_list(client):
    tc, runtime, tmp = client
    tc.post("/api/files/upload", files={"file": ("a.txt", b"aaa", "text/plain")})
    r = tc.get("/api/files")
    assert r.status_code == 200
    assert len(r.json()["files"]) >= 1

def test_delete(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("del.txt", b"bye", "text/plain")})
    fid = r.json()["file_id"]
    d = tc.delete(f"/api/files/{fid}")
    assert d.status_code == 200
    g = tc.get(f"/api/files/{fid}")
    assert g.status_code == 404

def test_size_limit(client):
    tc, runtime, tmp = client
    big = b"x" * (51 * 1024 * 1024)
    r = tc.post("/api/files/upload", files={"file": ("big.bin", big, "application/octet-stream")})
    assert r.status_code in (413, 422)

def test_path_traversal(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("../../evil.txt", b"evil", "text/plain")})
    # either rejected or sanitized
    if r.status_code == 200:
        assert ".." not in r.json()["name"]
    else:
        assert r.status_code in (400, 422)

def test_mime_validation(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("bad.exe", b"evil", "application/x-msdownload")})
    assert r.status_code in (400, 422)

def test_chunked(client):
    tc, runtime, tmp = client
    uid = "u1"
    tc.post("/api/files/upload/chunked", data={"upload_id": uid, "chunk_index": "0", "total_chunks": "2", "filename": "c.txt"}, files={"file": ("c.txt", b"hello", "text/plain")})
    r = tc.post("/api/files/upload/chunked", data={"upload_id": uid, "chunk_index": "1", "total_chunks": "2", "filename": "c.txt"}, files={"file": ("c.txt", b" world", "text/plain")})
    assert r.status_code == 200
    assert r.json().get("file_id") is not None or r.json().get("done") is True or "file_id" in r.json()

def test_range_request(client):
    tc, runtime, tmp = client
    r = tc.post("/api/files/upload", files={"file": ("range.txt", b"0123456789", "text/plain")})
    fid = r.json()["file_id"]
    d = tc.get(f"/api/files/{fid}", headers={"Range": "bytes=0-4"})
    assert d.status_code in (200, 206)
    assert d.content == b"01234" or d.content.startswith(b"01234")

def test_not_found(client):
    tc, runtime, tmp = client
    r = tc.get("/api/files/nonexistent")
    assert r.status_code == 404

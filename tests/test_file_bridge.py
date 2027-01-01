"""File Bridge tests (SOLOCORP-FILE-BRIDGE-D1)."""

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
    registry = ModuleRegistry(
        registry_path=tmp_path / "config" / "module-registry.json",
        state_path=tmp_path / "state" / "module-registry.state.json",
    )
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry),
        provider=ProviderStore(
            config_path=tmp_path / "provider" / "provider.json",
            credentials_path=tmp_path / "provider" / "provider.credentials.json",
            env={},
        ),
        tracker=TaskTracker(tmp_path / "tasks"),
        health_interval=0,
    )
    runtime.file_store = FileStore(
        db_path=tmp_path / "data" / "bus" / "solocorp-files.db",
        uploads_dir=tmp_path / "data" / "bus" / "uploads",
    )
    with TestClient(create_app(runtime), base_url=BASE_URL) as tc:
        yield tc, runtime, tmp_path


# --- SHA-256 verify on download ---


def test_verify_checksum_valid(client):
    tc, runtime, tmp = client
    r = tc.post(
        "/api/files/upload", files={"file": ("v.txt", b"verify me", "text/plain")}
    )
    fid = r.json()["file_id"]
    v = tc.get(f"/api/files/verify/{fid}")
    assert v.status_code == 200
    assert v.json()["valid"] is True
    assert "checksum" in v.json()


def test_verify_checksum_not_found(client):
    tc, runtime, tmp = client
    v = tc.get("/api/files/verify/nonexistent")
    assert v.status_code == 200
    assert v.json()["valid"] is False


def test_download_with_verify(client):
    tc, runtime, tmp = client
    r = tc.post(
        "/api/files/upload", files={"file": ("d.txt", b"download verify", "text/plain")}
    )
    fid = r.json()["file_id"]
    d = tc.get(f"/api/files/{fid}?verify=true")
    assert d.status_code == 200
    assert d.content == b"download verify"


# --- File preview ---


def test_preview_text_file(client):
    tc, runtime, tmp = client
    r = tc.post(
        "/api/files/upload", files={"file": ("p.txt", b"preview", "text/plain")}
    )
    fid = r.json()["file_id"]
    p = tc.get(f"/api/files/preview/{fid}")
    assert p.status_code == 200
    assert p.json()["previewable"] is True


def test_preview_not_found(client):
    tc, runtime, tmp = client
    p = tc.get("/api/files/preview/nonexistent")
    assert p.status_code == 404


# --- Resume on reconnect ---


def test_resume_missing_chunks(client):
    tc, runtime, tmp = client
    uid = "resume-test-1"
    tc.post(
        "/api/files/upload/chunked",
        data={
            "upload_id": uid,
            "chunk_index": "0",
            "total_chunks": "3",
            "filename": "r.txt",
        },
        files={"file": ("r.txt", b"aaa", "text/plain")},
    )
    r = tc.post("/api/files/upload/resume", json={"upload_id": uid, "total_chunks": 3})
    assert r.status_code == 200
    data = r.json()
    assert 0 in data["received"]
    assert 1 in data["missing"]
    assert 2 in data["missing"]


def test_resume_all_received(client):
    tc, runtime, tmp = client
    uid = "resume-test-2"
    r1 = tc.post(
        "/api/files/upload/chunked",
        data={
            "upload_id": uid,
            "chunk_index": "0",
            "total_chunks": "2",
            "filename": "r2.txt",
        },
        files={"file": ("r2.txt", b"hello", "text/plain")},
    )
    assert r1.status_code == 200
    r2 = tc.post(
        "/api/files/upload/chunked",
        data={
            "upload_id": uid,
            "chunk_index": "1",
            "total_chunks": "2",
            "filename": "r2.txt",
        },
        files={"file": ("r2.txt", b" world", "text/plain")},
    )
    assert r2.status_code == 200
    assert "file_id" in r2.json() or r2.json().get("done") is True


# --- Transfer tracking ---


def test_list_transfers(client):
    tc, runtime, tmp = client
    tc.post("/api/files/upload", files={"file": ("t.txt", b"transfer", "text/plain")})
    r = tc.get("/api/files/transfers")
    assert r.status_code == 200
    assert len(r.json()["transfers"]) >= 1


def test_list_transfers_by_direction(client):
    tc, runtime, tmp = client
    tc.post("/api/files/upload", files={"file": ("t2.txt", b"transfer2", "text/plain")})
    r = tc.get("/api/files/transfers?direction=upload")
    assert r.status_code == 200
    for t in r.json()["transfers"]:
        assert t["direction"] == "upload"


def test_get_transfer(client):
    tc, runtime, tmp = client
    tc.post("/api/files/upload", files={"file": ("t3.txt", b"transfer3", "text/plain")})
    tr = tc.get("/api/files/transfers").json()["transfers"][0]
    tid = tr["transfer_id"]
    g = tc.get(f"/api/files/transfers/{tid}")
    assert g.status_code == 200
    assert g.json()["transfer_id"] == tid


def test_get_transfer_not_found(client):
    tc, runtime, tmp = client
    g = tc.get("/api/files/transfers/nonexistent")
    assert g.status_code == 404


# --- Request file from PC ---


def test_browse_pc_files(client):
    tc, runtime, tmp = client
    store = runtime.file_store
    store.save(b"pc file content", "pcfile.txt", "text/plain")
    r = tc.get("/api/files/pc/browse")
    assert r.status_code == 200
    assert "entries" in r.json()


def test_browse_pc_files_subdir(client):
    tc, runtime, tmp = client
    r = tc.get("/api/files/pc/browse?dir=uploads")
    assert r.status_code == 200
    assert "entries" in r.json()


def test_request_pc_file_missing(client):
    tc, runtime, tmp = client
    r = tc.get("/api/files/pc/request?path=nonexistent/file.txt")
    assert r.status_code == 404


def test_request_pc_file_no_path(client):
    tc, runtime, tmp = client
    r = tc.get("/api/files/pc/request")
    assert r.status_code == 422


# --- FileStore unit tests ---


def test_file_store_verify_checksum(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    meta = store.save(b"hello", "hello.txt", "text/plain")
    v = store.verify_checksum(meta["file_id"])
    assert v["valid"] is True
    assert v["checksum"] == meta["checksum"]


def test_file_store_list_pc_files(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    store.save(b"test", "test.txt", "text/plain")
    entries = store.list_pc_files("uploads")
    assert isinstance(entries, list)


def test_file_store_request_pc_file_traversal(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    result = store.request_pc_file("../../etc/passwd")
    assert result is None


def test_file_store_create_transfer(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    t = store.create_transfer(direction="upload", filename="test.txt", size_bytes=100)
    assert "transfer_id" in t
    assert t["status"] == "pending"
    assert t["direction"] == "upload"


def test_file_store_update_transfer(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    t = store.create_transfer(direction="upload", filename="test.txt")
    ok = store.update_transfer_status(t["transfer_id"], "completed", chunks_received=5)
    assert ok is True
    g = store.get_transfer(t["transfer_id"])
    assert g["status"] == "completed"
    assert g["chunks_received"] == 5


def test_file_store_missing_chunks(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    chunk_dir = store.uploads_dir / "_chunks" / "test-uid"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    (chunk_dir / "chunk_0").write_bytes(b"aaa")
    with store._connect() as conn:
        conn.execute(
            "INSERT INTO upload_chunks (upload_id, chunk_index, received_at, size) VALUES (?, ?, ?, ?)",
            ("test-uid", 0, "2026-01-01T00:00:00", 3),
        )
        conn.commit()
    missing = store.get_missing_chunks("test-uid", 3)
    assert 0 not in missing
    assert 1 in missing
    assert 2 in missing


def test_file_store_is_previewable(tmp_path):
    store = FileStore(db_path=tmp_path / "test.db", uploads_dir=tmp_path / "uploads")
    assert store.is_previewable("text/plain") is True
    assert store.is_previewable("image/png") is True
    assert store.is_previewable("application/pdf") is True
    assert store.is_previewable("application/octet-stream") is False

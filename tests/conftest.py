"""pytest — isolation สำหรับ runtime state ที่ LLM provider เขียน

ทำไมต้องมี
────────────
`workers/llm_provider.think()` เขียน 2 ไฟล์ตอนรันจริง:
  · `bus/system/token-ledger.jsonl` — usage ต่อ call
  · `bus/system/llm_quota.json`      — quota lock (429/402)

ถ้าเทสต์ไม่แยกออก:
  1. เทสต์จะเขียนของจริง (incident 2026-10-25: 35 บรรทัดขยะจากเทสต์หลุดเข้า ledger)
  2. quota lock ที่ค้างอยู่จะทำให้เทสต์อื่น **ล้มแบบไม่เกี่ยวกับโค้ด** (think คืนทันที)
     → เทสต์ไม่ deterministic และหาสาเหตุยาก

fixture นี้ autouse → ทุกเทสต์ได้ tmp path ของตัวเอง ไม่ต้องจำไปใส่ทีละไฟล์
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def _isolate_solocorp_data_dir(tmp_path_factory):
    """Keep the whole test session out of the user's real data directory.

    Runtime code resolves ``SOLOCORP_DATA_DIR`` at call time. Without this
    fixture, any test that simulates an installed package (no checkout) writes
    into ``~/.local/share/solocorp`` — the F09 residue came from exactly that
    path. Tests that intentionally exercise default-path resolution opt out by
    deleting the variable inside the test (``tests/test_paths.py`` does this
    with ``monkeypatch.delenv``).
    """

    if os.environ.get("SOLOCORP_DATA_DIR", "").strip():
        # Respect an explicit operator choice; the default CI/developer run
        # has no value here and gets an isolated directory.
        yield None
        return

    data_dir = tmp_path_factory.mktemp("solocorp-data")
    os.environ["SOLOCORP_DATA_DIR"] = str(data_dir)
    try:
        yield data_dir
    finally:
        os.environ.pop("SOLOCORP_DATA_DIR", None)


@pytest.fixture(autouse=True)
def _isolate_llm_runtime_state(tmp_path, monkeypatch):
    """ชี้ ledger / quota / opencode.db ไปที่ tmp ของเทสต์นั้น"""
    from workers import token_ledger

    monkeypatch.setattr(
        token_ledger, "LEDGER_PATH", tmp_path / "token-ledger.jsonl", raising=False
    )
    monkeypatch.setattr(
        token_ledger, "QUOTA_PATH", tmp_path / "llm_quota.json", raising=False
    )
    monkeypatch.setattr(
        token_ledger, "DB_PATH", tmp_path / "opencode.db", raising=False
    )

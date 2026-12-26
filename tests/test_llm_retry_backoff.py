"""Retry + exponential backoff — deterministic tests (Task #4, 2026-12-26).

ครอบคลุม:
- _backoff_delay: sequence แบบไม่มี jitter, cap, env override, jitter bounds
- think(): generic error และ timeout ต้อง sleep ระหว่าง retry (timeout เดิมไม่มี sleep เลย)
- think_http(): retry HTTP 2 ครั้งก่อน fallback ไป subprocess

Deterministic: mock _run_opencode/_think_http, patch random.uniform → 0,
patch token_ledger quota/budget/record ให้ไม่แตะไฟล์จริง.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("SOLOCORP_LLM_MODEL", raising=False)
    monkeypatch.delenv("SOLOCORP_LLM_TIMEOUT", raising=False)
    monkeypatch.setenv("SOLOCORP_LLM_RETRY_BASE_S", "0.01")
    monkeypatch.setenv("SOLOCORP_LLM_RETRY_MAX_S", "30")
    monkeypatch.setenv("SOLOCORP_LLM_RETRY_JITTER", "0.25")


def _patch_ledger(lp, monkeypatch):
    """ตัด quota/budget/ledger-file ออก — เทสต์กลไก ไม่ใช่เงินจริง"""
    monkeypatch.setattr(lp.token_ledger, "quota_status", lambda: {"locked": False})
    monkeypatch.setattr(
        lp.token_ledger,
        "check_budget",
        lambda: {"ok": True, "warn": False, "totals": {}},
    )
    monkeypatch.setattr(lp.token_ledger, "record", lambda entry: None)

    async def fake_usage(session_id):
        return {}

    monkeypatch.setattr(lp.token_ledger, "read_session_usage_async", fake_usage)


class TestBackoffDelay:
    def test_no_jitter_exponential(self):
        from workers.llm_provider import _backoff_delay

        assert _backoff_delay(1, jitter=0) == pytest.approx(0.01)
        assert _backoff_delay(2, jitter=0) == pytest.approx(0.02)
        assert _backoff_delay(3, jitter=0) == pytest.approx(0.04)
        assert _backoff_delay(4, jitter=0) == pytest.approx(0.08)

    def test_cap(self):
        from workers.llm_provider import _backoff_delay

        assert _backoff_delay(30, jitter=0) == pytest.approx(30.0)

    def test_jitter_within_bounds(self, monkeypatch):
        from workers.llm_provider import _backoff_delay

        for _ in range(50):
            d = _backoff_delay(3)  # base delay 0.04, jitter สูงสุด +25%
            assert 0.04 <= d <= 0.04 * 1.25

    def test_bad_env_falls_back_to_default(self, monkeypatch):
        from workers.llm_provider import _backoff_delay

        monkeypatch.setenv("SOLOCORP_LLM_RETRY_BASE_S", "not-a-number")
        assert _backoff_delay(1, jitter=0) == pytest.approx(1.0)


class TestThinkRetrySleeps:
    def _setup(self, monkeypatch, exc_factory):
        import workers.llm_provider as lp

        _patch_ledger(lp, monkeypatch)
        monkeypatch.setattr(lp.random, "uniform", lambda a, b: 0.0)
        sleeps: list[float] = []
        calls = {"n": 0}

        async def fake_sleep(delay):
            sleeps.append(delay)

        async def fake_run(*args, **kwargs):
            calls["n"] += 1
            raise exc_factory()

        monkeypatch.setattr(lp, "_run_opencode", fake_run)
        monkeypatch.setattr(asyncio, "sleep", fake_sleep)
        return lp, sleeps, calls

    def test_generic_error_retries_with_backoff(self, monkeypatch):
        lp, sleeps, calls = self._setup(
            monkeypatch, lambda: RuntimeError("connection refused")
        )
        result = asyncio.run(lp.think("hi"))
        assert result.startswith("⚠️")
        # 4 models × 3 attempts — retry เฉพาะ attempt 1,2 ของแต่ละโมเดล
        assert calls["n"] == len(lp.MODEL_FALLBACKS) * lp._MAX_RETRIES
        assert sleeps[:2] == [pytest.approx(0.01), pytest.approx(0.02)]
        assert len(sleeps) == len(lp.MODEL_FALLBACKS) * (lp._MAX_RETRIES - 1)

    def test_timeout_retries_with_backoff(self, monkeypatch):
        # Regression: timeout branch เดิม continue ทันทีโดยไม่มี sleep
        lp, sleeps, calls = self._setup(monkeypatch, lambda: asyncio.TimeoutError())
        result = asyncio.run(lp.think("hi"))
        assert result.startswith("⚠️")
        assert len(sleeps) == len(lp.MODEL_FALLBACKS) * (lp._MAX_RETRIES - 1)
        assert sleeps[:2] == [pytest.approx(0.01), pytest.approx(0.02)]


class TestThinkHttpRetry:
    def test_retries_twice_then_falls_back(self, monkeypatch):
        import workers.llm_provider as lp

        monkeypatch.setattr(lp, "_HTTP_AVAILABLE", True)
        monkeypatch.setattr(lp.random, "uniform", lambda a, b: 0.0)
        sleeps: list[float] = []
        http_calls = {"n": 0}

        async def fake_sleep(delay):
            sleeps.append(delay)

        async def fake_http(prompt, directory=None):
            http_calls["n"] += 1
            raise RuntimeError("connection refused")

        async def fake_think(prompt, system_prompt="", **kw):
            return "SUBPROCESS_OK"

        monkeypatch.setattr(lp, "_think_http", fake_http)
        monkeypatch.setattr(lp, "think", fake_think)
        monkeypatch.setattr(asyncio, "sleep", fake_sleep)

        result = asyncio.run(lp.think_http("hi"))
        assert result == "SUBPROCESS_OK"
        assert http_calls["n"] == 2
        assert sleeps == [pytest.approx(0.01)]

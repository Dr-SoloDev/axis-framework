"""LLM metrics aggregation — deterministic tests (Task #5, 2026-12-26).

ใช้ ledger จำลองใน tmp_path: ตรวจ math ของ overall/by_model/by_agent,
window filter, malformed lines, missing file, และ rendering.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workers.llm_metrics import (  # noqa: E402
    format_text,
    load_ledger,
    render_html,
    summarize,
    summarize_ledger,
)

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)


def _entry(**kw):
    base = {
        "agent": "cfo-meetoo",
        "model": "opencode-go/beam-contributor",
        "ok": True,
        "duration_ms": 1000,
        "input": 100,
        "output": 50,
        "reasoning": 0,
        "cache_read": 5000,
        "cache_write": 0,
        "cost": 0.001,
        "error": "",
        "ts": "2026-12-26T10:00:00+00:00",
    }
    base.update(kw)
    return base


def _sample_entries():
    return [
        _entry(duration_ms=1000),
        _entry(duration_ms=2000),
        _entry(duration_ms=9000),
        _entry(ok=False, duration_ms=0, error="connection refused", cost=0),
        _entry(
            agent="legal-tulya",
            model="opencode-go/deepseek-v4.1-flash",
            duration_ms=500,
            cost=0.002,
        ),
        _entry(ts="2026-12-01T10:00:00+00:00"),  # นอก window 7 วัน
    ]


class TestSummarize:
    def test_overall_math(self):
        s = summarize(_sample_entries(), days=7, now=NOW)
        o = s["overall"]
        assert o["calls"] == 5  # entry เก่า 2026-12-01 ถูกตัด
        assert o["ok"] == 4 and o["failed"] == 1
        assert o["error_rate"] == pytest.approx(0.2)
        # ok latencies sorted: [500, 1000, 2000, 9000]; nearest-rank p50 -> index 2 -> 2000
        assert o["latency_ms"]["p50"] == 2000.0
        assert o["latency_ms"]["p95"] == 9000.0
        assert o["cost_usd"] == pytest.approx(0.001 * 3 + 0.002)
        assert o["cache_read"] == 5000 * 5

    def test_by_model_and_agent(self):
        s = summarize(_sample_entries(), days=7, now=NOW)
        beam = s["by_model"]["opencode-go/beam-contributor"]
        assert beam["calls"] == 4
        assert beam["error_rate"] == pytest.approx(0.25)
        assert s["by_model"]["opencode-go/deepseek-v4.1-flash"]["calls"] == 1
        assert s["by_agent"]["legal-tulya"]["calls"] == 1
        assert s["by_agent"]["cfo-meetoo"]["calls"] == 4

    def test_top_errors(self):
        s = summarize(_sample_entries(), days=7, now=NOW)
        assert s["top_errors"] == [{"error": "connection refused", "count": 1}]

    def test_empty(self):
        s = summarize([], days=7, now=NOW)
        assert s["overall"]["calls"] == 0
        assert s["overall"]["error_rate"] == 0.0
        assert s["by_model"] == {}

    def test_missing_ts_included(self):
        e = _entry()
        del e["ts"]
        s = summarize([e], days=7, now=NOW)
        assert s["overall"]["calls"] == 1


class TestLoadLedger:
    def test_missing_file(self, tmp_path):
        assert load_ledger(tmp_path / "nope.jsonl") == []

    def test_malformed_lines_skipped(self, tmp_path):
        p = tmp_path / "ledger.jsonl"
        p.write_text(
            json.dumps(_entry())
            + "\nNOT JSON\n"
            + json.dumps(_entry(ok=False, error="x"))
            + "\n",
            encoding="utf-8",
        )
        entries = load_ledger(p)
        assert len(entries) == 2
        s = summarize_ledger(p, days=7, now=NOW)
        assert s["overall"]["calls"] == 2


class TestRender:
    def test_text_contains_sections(self):
        s = summarize(_sample_entries(), days=7, now=NOW)
        text = format_text(s)
        assert "beam-contributor" in text
        assert "error_rate=20.0%" in text
        assert "connection refused" in text

    def test_html_contains_sections(self):
        s = summarize(_sample_entries(), days=7, now=NOW)
        html = render_html(s)
        assert "<table>" in html
        assert "beam-contributor" in html
        assert "20.0%" in html

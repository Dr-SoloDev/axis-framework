"""Tests for loop_runner/loops/evidence_retention.py (Q12d daily report-only loop)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from loop_runner.loops import ALL_LOOPS
from loop_runner.loops import evidence_retention as mod
from loop_runner.loops.evidence_retention import EvidenceRetentionLoop

AS_OF = "2026-06-01T12:00:00Z"


def _write(path: Path, content: str = "{}") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _warn_root(tmp_path: Path, *, with_expired: bool = False) -> Path:
    root = tmp_path / "evidence"
    root.mkdir()
    _write(root / "2026-03-04" / "warn1.json")  # expires 2026-06-02 → warn_1d
    _write(root / "2026-03-05" / "warn7.json")  # expires 2026-06-03 → warn_7d
    if with_expired:
        _write(root / "2026-01-01" / "old.json")  # expired
    return root


def test_loop_registered() -> None:
    ids = [loop.loop_id for loop in ALL_LOOPS]
    assert "evidence_retention" in ids
    loop = next(l for l in ALL_LOOPS if l.loop_id == "evidence_retention")
    assert loop.trust_level == 1
    assert loop.model_hint is None


def test_silent_when_no_warnings(tmp_path, monkeypatch) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    _write(root / "2026-01-01" / "old.json")  # expired but no warn → silent
    _write(root / "2026-05-01" / "active.json")
    calls = []
    monkeypatch.setattr(mod, "_send_inbox", lambda *a: calls.append(a) or True)

    result = EvidenceRetentionLoop(root=str(root), as_of=AS_OF).run()

    assert result.startswith("⏭")
    assert "warn_7d=0 warn_1d=0" in result
    assert "expired=1" in result
    assert calls == []


def test_warns_notify_human_and_ceo_only(tmp_path, monkeypatch) -> None:
    root = _warn_root(tmp_path, with_expired=True)
    calls = []

    def fake_send(target, subject, body):
        calls.append({"target": target, "subject": subject, "body": body})
        return True

    monkeypatch.setattr(mod, "_send_inbox", fake_send)
    result = EvidenceRetentionLoop(root=str(root), as_of=AS_OF).run()

    assert result.startswith("✅")
    assert "warn_7d=1 warn_1d=1" in result
    assert [c["target"] for c in calls] == ["__human__", "ceo"]
    human = calls[0]
    assert "warn_7d: 1 files" in human["body"]
    assert "warn_1d: 1 files" in human["body"]
    assert "warn1.json" in human["body"]
    assert "warn7.json" in human["body"]
    assert "expired (candidates, not deleted): 1 files" in human["body"]
    assert "unknown-date (not deletable)" in human["body"]
    assert root.as_posix() in human["body"] or str(root) in human["body"]
    assert "as_of" in human["body"] and "generated_at" in human["body"]
    digest = calls[1]
    assert "warn_7d=1" in digest["body"] and "warn_1d=1" in digest["body"]
    assert "ไม่มีไฟล์ถูกลบ" in digest["body"]


def test_mtime_fallback_reported_unknown_date_not_delete_candidate(
    tmp_path, monkeypatch
) -> None:
    root = _warn_root(tmp_path)
    plain = _write(root / "plain.bin", "x")
    old_epoch = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    import os

    os.utime(plain, (old_epoch, old_epoch))
    calls = []
    monkeypatch.setattr(mod, "_send_inbox", lambda *a: calls.append(a) or True)

    result = EvidenceRetentionLoop(root=str(root), as_of=AS_OF).run()

    assert result.startswith("✅")
    body = calls[0][2]
    assert "unknown-date (not deletable): 1 files" in body
    assert (
        "plain.bin" not in body
    )  # unknown-date files are not delete candidates/samples
    assert plain.exists()


def test_notification_failure_is_fail_closed(tmp_path, monkeypatch) -> None:
    root = _warn_root(tmp_path)
    monkeypatch.setattr(mod, "_send_inbox", lambda *a: False)
    result = EvidenceRetentionLoop(root=str(root), as_of=AS_OF).run()
    assert result.startswith("❌")
    assert "human=False" in result


def test_malformed_waiver_fails_loop(tmp_path) -> None:
    root = _warn_root(tmp_path)
    _write(root / "waivers" / "2026-05-01-waiver.json", "{not json")
    with pytest.raises(RuntimeError, match="evidence-retention failed"):
        EvidenceRetentionLoop(root=str(root), as_of=AS_OF).run()

# ── QA note N2: should_run() date-gate (≥06:00 + once/day) ──────────────────


from datetime import date as real_date, datetime as real_datetime

from loop_runner.loops import evidence_retention as er_mod


def _freeze_clock(monkeypatch, now: real_datetime) -> None:
    """Freeze module-local date/datetime without depending on wall-clock time."""

    class _FakeDate:
        @classmethod
        def today(cls):
            return now.date()

    class _FakeDateTime:
        @classmethod
        def now(cls):
            return now

    monkeypatch.setattr(er_mod, "date", _FakeDate)
    monkeypatch.setattr(er_mod, "datetime", _FakeDateTime)


def _patch_last_run(monkeypatch, value) -> None:
    monkeypatch.setattr(er_mod, "last_run", lambda loop_id: value)


def test_should_run_false_before_six_am_when_never_run(monkeypatch) -> None:
    """(a) ก่อน 06:00 และยังไม่เคยรัน → False."""
    _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, 5, 59, 59))
    _patch_last_run(monkeypatch, None)

    assert EvidenceRetentionLoop().should_run() is False


def test_should_run_true_at_or_after_six_am_when_not_run_today(monkeypatch) -> None:
    """(b) ≥06:00 และยังไม่เคยรันวันนี้ → True (06:00 boundary + midday)."""
    for hour, minute in ((6, 0), (12, 30)):
        _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, hour, minute))
        _patch_last_run(monkeypatch, None)
        assert EvidenceRetentionLoop().should_run() is True, (hour, minute)


def test_should_run_false_when_already_ran_today(monkeypatch) -> None:
    """(c) รันวันนี้แล้ว → False แม้จะ ≥06:00."""
    _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, 9, 0))
    _patch_last_run(monkeypatch, real_datetime(2026, 12, 15, 6, 30))

    assert EvidenceRetentionLoop().should_run() is False


def test_should_run_true_when_last_run_was_yesterday_after_six_am(monkeypatch) -> None:
    """(d) รันเมื่อวาน + ≥06:00 → True (once per day resets on new date)."""
    _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, 7, 0))
    _patch_last_run(monkeypatch, real_datetime(2026, 12, 14, 12, 0))

    assert EvidenceRetentionLoop().should_run() is True


def test_should_run_false_yesterday_run_but_before_six_am_today(monkeypatch) -> None:
    """รันเมื่อวานแต่ยังไม่ถึง 06:00 วันนี้ → False (hour gate still applies)."""
    _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, 5, 0))
    _patch_last_run(monkeypatch, real_datetime(2026, 12, 14, 12, 0))

    assert EvidenceRetentionLoop().should_run() is False


def test_should_run_does_not_touch_inbox_or_evidence(monkeypatch) -> None:
    """should_run() is pure scheduling — no inbox/evidence side effects."""
    _freeze_clock(monkeypatch, real_datetime(2026, 12, 15, 12, 0))
    _patch_last_run(monkeypatch, None)
    calls = []
    monkeypatch.setattr(er_mod, "_send_inbox", lambda *a: calls.append(a) or True)
    monkeypatch.setattr(er_mod, "_run_report", lambda *a, **k: calls.append(a) or {})

    assert EvidenceRetentionLoop(root="/nonexistent").should_run() is True
    assert calls == []

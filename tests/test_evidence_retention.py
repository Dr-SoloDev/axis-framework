"""Tests for scripts/evidence-retention.py (Q12 — 90-day retention policy).

Owner decision 2026-12-08: keep evidence 90 days; warn 7 days and 1 day before
expiry with count/size; never delete silently. Default mode = report-only.
"""

from __future__ import annotations

import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "evidence-retention.py"
AS_OF = "2026-06-01T12:00:00Z"


def _load_module():
    spec = importlib.util.spec_from_file_location("evidence_retention", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


er = _load_module()


def _write(path: Path, content: str = "{}") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "evidence"
    root.mkdir()
    # expired via path date (2026-01-01 + 90d = 2026-04-01)
    _write(root / "2026-01-01" / "old.json")
    # warn_1d: 2026-03-04 + 90d = 2026-06-02T00:00Z → 0.5 days left at as_of
    _write(root / "2026-03-04" / "warn1.json")
    # warn_7d: 2026-03-05 + 90d = 2026-06-03T00:00Z → 1.5 days left
    _write(root / "2026-03-05" / "warn7.json")
    # active: 2026-05-01 + 90d = 2026-07-30
    _write(root / "2026-05-01" / "active.json")
    # path-date wins over JSON metadata
    _write(
        root / "2026-05-01" / "precedence.json",
        json.dumps({"created_at": "2026-01-01T00:00:00+00:00"}),
    )
    # created_at fallback in root JSON
    _write(
        root / "uuid-aaaaaaaa-bbbb.json",
        json.dumps({"created_at": "2026-01-01T00:00:00+00:00"}),
    )
    # first-line ts fallback in JSONL
    _write(
        root / "transitions.jsonl",
        '{"ts":"2026-01-02T00:00:00Z"}\n{"ts":"2026-05-30T00:00:00Z"}\n',
    )
    # mtime fallback (plain file, no date dir, no metadata)
    plain = _write(root / "plain.bin", "x")
    old_epoch = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    os.utime(plain, (old_epoch, old_epoch))
    return root


def test_scan_classifies_buckets_and_sources(tmp_path):
    root = _tree(tmp_path)
    report = er.scan(root, 90, er.parse_as_of(AS_OF))

    by_path = {item["path"]: item for item in report["files"]}
    assert by_path["2026-01-01/old.json"]["bucket"] == "expired"
    assert by_path["2026-03-04/warn1.json"]["bucket"] == "warn_1d"
    assert by_path["2026-03-05/warn7.json"]["bucket"] == "warn_7d"
    assert by_path["2026-05-01/active.json"]["bucket"] == "active"

    assert by_path["2026-05-01/precedence.json"]["bucket"] == "active"
    assert by_path["2026-05-01/precedence.json"]["timestamp_source"] == "path-date"
    assert by_path["uuid-aaaaaaaa-bbbb.json"]["timestamp_source"] == "json-timestamp"
    assert by_path["uuid-aaaaaaaa-bbbb.json"]["bucket"] == "expired"
    assert by_path["transitions.jsonl"]["timestamp_source"] == "json-timestamp"
    assert by_path["transitions.jsonl"]["bucket"] == "expired"
    assert by_path["plain.bin"]["timestamp_source"] == "mtime"
    assert by_path["plain.bin"]["bucket"] == "expired"

    summary = report["summary"]
    assert summary["total"]["count"] == len(report["files"]) == 8
    assert summary["expired"]["count"] == 4
    assert summary["warn_1d"]["count"] == 1
    assert summary["warn_7d"]["count"] == 1
    assert summary["active"]["count"] == 2
    total_bytes = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
    assert summary["total"]["bytes"] == total_bytes


def test_main_report_only_is_default_and_changes_nothing(tmp_path, capsys):
    root = _tree(tmp_path)
    before = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())

    rc = er.main(["--root", str(root), "--as-of", AS_OF, "--format", "json"])
    assert rc == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "report-only"
    assert payload["retention_days"] == 90
    assert payload["summary"]["expired"]["count"] == 4
    after = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
    assert after == before


def test_text_output_includes_counts_and_sizes(tmp_path, capsys):
    root = _tree(tmp_path)
    assert er.main(["--root", str(root), "--as-of", AS_OF]) == 0
    out = capsys.readouterr().out
    assert "report-only" in out
    assert "expired: 4 files" in out
    assert "warn_7d: 1 files" in out
    assert "warn_1d: 1 files" in out
    assert "2026-01-01/old.json" in out


def test_delete_requires_confirm_flag(tmp_path, capsys):
    root = _tree(tmp_path)
    rc = er.main(["--root", str(root), "--as-of", AS_OF, "--delete"])
    assert rc == 2
    cert = root / "2026-01-01" / "old.json"
    assert cert.exists()
    assert "--confirm-delete" in capsys.readouterr().err


def test_delete_with_confirm_removes_only_expired(tmp_path, capsys):
    root = _tree(tmp_path)
    rc = er.main(
        [
            "--root",
            str(root),
            "--as-of",
            AS_OF,
            "--format",
            "json",
            "--delete",
            "--confirm-delete",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "delete"
    assert payload["deleted"]["count"] == 4
    assert not (root / "2026-01-01" / "old.json").exists()
    assert not (root / "uuid-aaaaaaaa-bbbb.json").exists()
    assert not (root / "transitions.jsonl").exists()
    assert not (root / "plain.bin").exists()
    # non-expired files survive
    assert (root / "2026-03-04" / "warn1.json").exists()
    assert (root / "2026-03-05" / "warn7.json").exists()
    assert (root / "2026-05-01" / "active.json").exists()
    assert (root / "2026-05-01" / "precedence.json").exists()


def test_missing_root_and_bad_as_of_fail_closed(tmp_path, capsys):
    missing = tmp_path / "nope"
    assert er.main(["--root", str(missing)]) == 2
    assert "ไม่พบ evidence root" in capsys.readouterr().err

    root = _tree(tmp_path)
    assert er.main(["--root", str(root), "--as-of", "not-a-date"]) == 2
    assert "invalid --as-of" in capsys.readouterr().err
    assert er.main(["--root", str(root), "--retention-days", "0"]) == 2

"""Tests for scripts/evidence-retention.py (Q12 — 90-day retention policy).

Owner decision 2026-12-08: keep evidence 90 days; warn 7 days and 1 day before
expiry with count/size; never delete silently. Default mode = report-only.
CEO 2026-12-15: Q12c waivers, Q12d daily report loop, mtime fallback never a
delete candidate.
"""

from __future__ import annotations

import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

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
    # mtime fallback (plain file, no date dir, no metadata) — Q12d unknown-date
    plain = _write(root / "plain.bin", "x")
    old_epoch = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    os.utime(plain, (old_epoch, old_epoch))
    return root


def _waiver(root: Path, name: str, payload: dict) -> Path:
    return _write(root / "waivers" / name, json.dumps(payload))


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
    # Q12d: mtime fallback is never a delete candidate
    assert by_path["plain.bin"]["bucket"] == "unknown-date"

    summary = report["summary"]
    assert summary["total"]["count"] == len(report["files"]) == 8
    assert summary["expired"]["count"] == 3
    assert summary["warn_1d"]["count"] == 1
    assert summary["warn_7d"]["count"] == 1
    assert summary["active"]["count"] == 2
    assert summary["unknown-date"]["count"] == 1
    total_bytes = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
    assert summary["total"]["bytes"] == total_bytes

    # scan metadata
    assert report["root"] == str(root)
    assert report["as_of"] == "2026-06-01T12:00:00+00:00"
    assert report["generated_at"]


@pytest.mark.locked
def test_main_report_only_is_default_and_changes_nothing(tmp_path, capsys):
    root = _tree(tmp_path)
    before = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())

    rc = er.main(["--root", str(root), "--as-of", AS_OF, "--format", "json"])
    assert rc == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "report-only"
    assert payload["retention_days"] == 90
    assert payload["summary"]["expired"]["count"] == 3
    assert payload["summary"]["unknown-date"]["count"] == 1
    after = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
    assert after == before


def test_text_output_includes_counts_and_sizes(tmp_path, capsys):
    root = _tree(tmp_path)
    assert er.main(["--root", str(root), "--as-of", AS_OF]) == 0
    out = capsys.readouterr().out
    assert "report-only" in out
    assert "expired: 3 files" in out
    assert "warn_7d: 1 files" in out
    assert "warn_1d: 1 files" in out
    assert "unknown-date (not deletable): 1 files" in out
    assert "2026-01-01/old.json" in out


@pytest.mark.locked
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
    assert payload["deleted"]["count"] == 3
    assert not (root / "2026-01-01" / "old.json").exists()
    assert not (root / "uuid-aaaaaaaa-bbbb.json").exists()
    assert not (root / "transitions.jsonl").exists()
    # mtime fallback (unknown-date) is NOT deleted
    assert (root / "plain.bin").exists()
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


# ── Q12c waivers ───────────────────────────────────────────────────────────


def test_active_waiver_moves_expired_file_to_waived(tmp_path):
    root = _tree(tmp_path)
    _waiver(
        root,
        "2026-05-01-waiver.json",
        {
            "paths": ["2026-01-01/old.json"],
            "kept_by": "owner",
            "decided_at": "2026-05-01",
            "expires_at": "2026-07-01",
            "reason": "keep for audit Q3",
        },
    )
    report = er.scan(root, 90, er.parse_as_of(AS_OF))
    by_path = {item["path"]: item for item in report["files"]}
    assert by_path["2026-01-01/old.json"]["bucket"] == "waived"
    assert (
        by_path["2026-01-01/old.json"]["waived_by"] == "waivers/2026-05-01-waiver.json"
    )
    assert report["summary"]["expired"]["count"] == 2
    assert report["summary"]["waived"]["count"] == 1
    assert len(report["waivers"]["active"]) == 1
    assert report["waivers"]["expired"] == []
    # waiver files are not scanned as evidence
    assert all(not item["path"].startswith("waivers/") for item in report["files"])


def test_dir_waiver_covers_directory(tmp_path):
    root = _tree(tmp_path)
    _waiver(
        root,
        "2026-05-01-waiver.json",
        {
            "dir": "2026-01-01",
            "kept_by": "ceo",
            "decided_at": "2026-05-01T00:00:00Z",
            "expires_at": "2026-06-15T00:00:00Z",
            "reason": "keep dir",
        },
    )
    report = er.scan(root, 90, er.parse_as_of(AS_OF))
    by_path = {item["path"]: item for item in report["files"]}
    assert by_path["2026-01-01/old.json"]["bucket"] == "waived"


def test_expired_waiver_no_longer_covers_and_is_reported(tmp_path):
    root = _tree(tmp_path)
    _waiver(
        root,
        "2026-04-01-waiver.json",
        {
            "paths": ["2026-01-01/old.json"],
            "kept_by": "owner",
            "decided_at": "2026-04-01",
            "expires_at": "2026-05-01",
            "reason": "expired waiver",
        },
    )
    report = er.scan(root, 90, er.parse_as_of(AS_OF))
    by_path = {item["path"]: item for item in report["files"]}
    assert by_path["2026-01-01/old.json"]["bucket"] == "expired"
    assert report["summary"]["expired"]["count"] == 3
    assert report["summary"]["waived"]["count"] == 0
    assert len(report["waivers"]["expired"]) == 1
    assert report["waivers"]["expired"][0]["file"] == "waivers/2026-04-01-waiver.json"


def test_waived_files_are_not_deleted(tmp_path, capsys):
    root = _tree(tmp_path)
    _waiver(
        root,
        "2026-05-01-waiver.json",
        {
            "paths": ["2026-01-01/old.json"],
            "kept_by": "owner",
            "decided_at": "2026-05-01",
            "expires_at": "2026-07-01",
            "reason": "keep",
        },
    )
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
    assert payload["deleted"]["count"] == 2  # uuid json + transitions jsonl only
    assert (root / "2026-01-01" / "old.json").exists()


@pytest.mark.parametrize(
    "name,payload",
    [
        (
            "bad-name.json",
            {
                "paths": ["2026-01-01/old.json"],
                "kept_by": "o",
                "decided_at": "2026-05-01",
                "expires_at": "2026-07-01",
                "reason": "x",
            },
        ),
        (
            "2026-05-01-waiver.json",
            {
                "paths": ["2026-01-01/old.json"],
                "kept_by": "o",
                "decided_at": "2026-05-01",
                "expires_at": "2026-07-01",
            },
        ),
        (
            "2026-05-01-waiver.json",
            {
                "kept_by": "o",
                "decided_at": "2026-05-01",
                "expires_at": "2026-07-01",
                "reason": "x",
            },
        ),
        (
            "2026-05-01-waiver.json",
            {
                "paths": [],
                "kept_by": "o",
                "decided_at": "2026-05-01",
                "expires_at": "2026-07-01",
                "reason": "x",
            },
        ),
        (
            "2026-05-01-waiver.json",
            {
                "paths": ["2026-01-01/old.json"],
                "kept_by": "o",
                "decided_at": "2026-07-01",
                "expires_at": "2026-05-01",
                "reason": "x",
            },
        ),
    ],
)
def test_malformed_waiver_fails_closed(tmp_path, capsys, name, payload):
    root = _tree(tmp_path)
    _waiver(root, name, payload)
    rc = er.main(["--root", str(root), "--as-of", AS_OF, "--format", "json"])
    assert rc == 2
    assert "waiver malformed" in capsys.readouterr().err
    with pytest.raises(er.WaiverError):
        er.scan(root, 90, er.parse_as_of(AS_OF))


def test_invalid_waiver_json_fails_closed(tmp_path):
    root = _tree(tmp_path)
    _write(root / "waivers" / "2026-05-01-waiver.json", "{not json")
    with pytest.raises(er.WaiverError):
        er.scan(root, 90, er.parse_as_of(AS_OF))

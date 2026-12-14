"""Evidence Retention Daily — Q12d daily report-only loop.

Decisions (Owner/CEO 2026-12-15):
- daily report-only scan of ``bus/evidence/`` (never deletes)
- notify inbox ``__human__`` only when ``warn_7d > 0`` or ``warn_1d > 0``
  (+ a concise CEO digest) — silent when no warnings (no spam)
- files whose age falls back to ``mtime`` are reported separately as
  ``unknown-date`` and are never delete candidates
- fail-closed: report script error / malformed waiver raises (loop FAIL)
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from ..runner import Loop
from ..state import last_run

REPO_ROOT = Path(__file__).parent.parent.parent
REPORT_SCRIPT = REPO_ROOT / "scripts" / "evidence-retention.py"
INBOX_SCRIPT = REPO_ROOT / "scripts" / "inbox.py"
SAMPLE_LIMIT = 5


def _run_report(root: str | None = None, as_of: str | None = None) -> dict:
    """Run scripts/evidence-retention.py --format json (report-only)."""
    cmd = [sys.executable, str(REPORT_SCRIPT), "--format", "json"]
    if root:
        cmd += ["--root", root]
    if as_of:
        cmd += ["--as-of", as_of]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:300]
        raise RuntimeError(
            f"evidence-retention failed (exit {proc.returncode}): {detail}"
        )
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"evidence-retention output is not JSON: {exc}") from exc


def _send_inbox(target: str, subject: str, body: str) -> bool:
    """Send one inbox message via scripts/inbox.py (from ceo profile)."""
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(INBOX_SCRIPT),
                "send",
                "ceo",
                target,
                subject,
                body[:1900],
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0 or "ไม่รู้จัก" in (proc.stdout or ""):
            print(
                f"⚠️ ส่ง inbox ให้ {target} ไม่สำเร็จ: "
                f"{(proc.stdout or proc.stderr or '').strip()[:120]}",
                file=sys.stderr,
            )
            return False
        return True
    except Exception as exc:
        print(f"⚠️ ส่ง inbox ให้ {target} ไม่สำเร็จ: {exc}", file=sys.stderr)
        return False


def _count_bytes(report: dict, bucket: str) -> tuple[int, int]:
    info = report.get("summary", {}).get(bucket, {})
    return int(info.get("count", 0)), int(info.get("bytes", 0))


def _sample_lines(report: dict, bucket: str) -> list[str]:
    items = [item for item in report.get("files", []) if item.get("bucket") == bucket]
    lines = []
    for item in items[:SAMPLE_LIMIT]:
        lines.append(
            f"  - {item['path']} ({item['size_bytes']} B, "
            f"expires {item['expires_at']}, days_left={item['days_left']})"
        )
    if len(items) > SAMPLE_LIMIT:
        lines.append(f"  … +{len(items) - SAMPLE_LIMIT} more")
    return lines


def build_human_body(report: dict) -> str:
    w7, b7 = _count_bytes(report, "warn_7d")
    w1, b1 = _count_bytes(report, "warn_1d")
    ex, be = _count_bytes(report, "expired")
    ud, _ = _count_bytes(report, "unknown-date")
    wv, _ = _count_bytes(report, "waived")
    lines = [
        "Evidence retention daily report (report-only — ไม่มีไฟล์ถูกลบ)",
        f"root: {report.get('root')}",
        f"as_of: {report.get('as_of')} · generated_at: {report.get('generated_at')}",
        f"warn_7d: {w7} files / {b7} bytes",
        f"warn_1d: {w1} files / {b1} bytes",
        f"expired (candidates, not deleted): {ex} files / {be} bytes",
        f"unknown-date (not deletable): {ud} files",
        f"waived: {wv} files",
        "ตัวเลือก: เก็บต่อ (waiver JSON) หรือให้ Owner อนุมัติ batch ลบ — ห้ามลบเงียบ ๆ",
        f"ดู docs/runbooks/EVIDENCE-RETENTION.md · script scripts/evidence-retention.py",
    ]
    for bucket in ("warn_7d", "warn_1d"):
        lines.append(f"{bucket}:")
        lines.extend(_sample_lines(report, bucket) or ["  (none)"])
    return "\n".join(lines)


def build_ceo_digest(report: dict) -> str:
    w7, b7 = _count_bytes(report, "warn_7d")
    w1, b1 = _count_bytes(report, "warn_1d")
    ex, be = _count_bytes(report, "expired")
    ud, _ = _count_bytes(report, "unknown-date")
    return (
        "Evidence retention digest (report-only, Q12d)\n"
        f"warn_7d={w7} ({b7} B) · warn_1d={w1} ({b1} B) · "
        f"expired={ex} ({be} B) · unknown-date={ud} (not deletable)\n"
        f"root={report.get('root')} · as_of={report.get('as_of')} · "
        f"generated_at={report.get('generated_at')}\n"
        "ไม่มีไฟล์ถูกลบ · ต้องมี Owner batch approval ก่อนลบ"
    )


class EvidenceRetentionLoop(Loop):
    loop_id = "evidence_retention"
    interval = timedelta(hours=20)  # fallback; date-gate makes it daily
    trust_level = 1  # L1 report-only — never deletes
    model_hint = None  # no LLM

    def __init__(self, root: str | None = None, as_of: str | None = None) -> None:
        self.root = root
        self.as_of = as_of

    def should_run(self) -> bool:
        last = last_run(self.loop_id)
        if last is not None and last.date() >= date.today():
            return False  # ran today already
        return datetime.now().hour >= 6  # morning

    def run(self) -> str:
        report = _run_report(self.root, self.as_of)
        summary = report.get("summary", {})
        warn7 = int(summary.get("warn_7d", {}).get("count", 0))
        warn1 = int(summary.get("warn_1d", {}).get("count", 0))
        expired = int(summary.get("expired", {}).get("count", 0))
        unknown = int(summary.get("unknown-date", {}).get("count", 0))

        if warn7 == 0 and warn1 == 0:
            return (
                f"⏭ evidence_retention: report-only · warn_7d=0 warn_1d=0 "
                f"(expired={expired} · unknown-date={unknown} · silent)"
            )

        subject = (
            f"[evidence_retention] เตือนก่อนครบ 90 วัน — warn_7d {warn7} · warn_1d {warn1}"
        )
        ok_human = _send_inbox("__human__", subject, build_human_body(report))
        ok_ceo = _send_inbox("ceo", subject + " (CEO digest)", build_ceo_digest(report))
        if not (ok_human and ok_ceo):
            return (
                "❌ evidence_retention: แจ้งเตือนไม่สำเร็จ "
                f"(human={ok_human}, ceo={ok_ceo})"
            )
        return (
            f"✅ evidence_retention: report-only · warn_7d={warn7} warn_1d={warn1} "
            f"→ แจ้ง __human__ + CEO digest "
            f"(expired={expired} · unknown-date={unknown})"
        )

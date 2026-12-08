#!/usr/bin/env python3
"""Deploy QA gate wrapper — ``/deploy`` must never skip the CI gate silently.

``/deploy`` runs this before any commit/deploy step. It executes the exact CI
QA gate (``workers/auto_qa_gate.py``, 9% coverage floor, project
``auto-qa-pipeline``, test paths ``tests`` + ``central_bus/tests``) and returns
the gate's exit code unchanged: non-zero means STOP.

The 9% floor is the CI baseline documented in AGENTS.md ("Coverage baseline is
9 ... do not fix by raising it without an ADR"). This wrapper deliberately
accepts no threshold override, so ``/deploy`` can never run a weaker — or
different — gate than CI.

Skipping is possible only on purpose, never by default::

    python3 scripts/deploy-qa-gate.py --skip --reason "hotfix: <why>"

which prints a loud warning and returns 0 without running the gate.

Usage:
    python3 scripts/deploy-qa-gate.py
    python3 scripts/deploy-qa-gate.py --skip --reason "..."
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE_SCRIPT = REPO_ROOT / "workers" / "auto_qa_gate.py"

# Exactly the CI invocation (.github/workflows/ci.yml → "Run Auto-QA Gate").
# Keep in sync with CI; changing the threshold needs an ADR (AGENTS.md).
CI_QA_GATE_ARGS: tuple[str, ...] = (
    "--threshold=9",
    "--project-id=auto-qa-pipeline",
    "--test-path=tests central_bus/tests",
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="QA gate for /deploy (same standard as CI)."
    )
    parser.add_argument(
        "--skip",
        action="store_true",
        help="ข้าม QA gate — ต้องระบุเหตุผลด้วย --reason เสมอ",
    )
    parser.add_argument(
        "--reason",
        default="",
        help="เหตุผลที่ข้าม gate (บังคับเมื่อใช้ --skip)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.skip:
        reason = args.reason.strip()
        if not reason:
            print(
                "❌ ใช้ --skip ต้องระบุ --reason ด้วยเสมอ "
                "(การข้าม gate ต้องเป็นความตั้งใจที่ระบุชัดเจน ไม่ใช่ค่าเริ่มต้น)",
                file=sys.stderr,
            )
            return 2
        print("=" * 72, file=sys.stderr)
        print(
            "⚠️  ข้าม QA gate ของ /deploy (SOP-04: No QA sign-off = No deploy)",
            file=sys.stderr,
        )
        print(f"    เหตุผล: {reason}", file=sys.stderr)
        print(
            "    deploy นี้ไม่มี QA gate evidence — ต้องรายงานว่าเป็น deploy "
            "แบบไม่มี gate และไม่ถือว่าผ่าน QA",
            file=sys.stderr,
        )
        print("=" * 72, file=sys.stderr)
        return 0

    if not GATE_SCRIPT.is_file():
        print(
            f"⛔ ไม่พบ QA gate script: {GATE_SCRIPT} → หยุด deploy",
            file=sys.stderr,
        )
        return 2

    cmd = [sys.executable, str(GATE_SCRIPT), *CI_QA_GATE_ARGS]
    print("▶ /deploy QA gate (มาตรฐานเดียวกับ CI)", flush=True)
    print("  " + " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=REPO_ROOT)
    if result.returncode != 0:
        print(
            f"⛔ QA gate ไม่ผ่าน (exit {result.returncode}) → หยุด deploy ทันที "
            "ห้าม commit/deploy ต่อ (SOP-04)",
            file=sys.stderr,
        )
    else:
        print("✅ QA gate ผ่าน → ดำเนินการขั้นถัดไปได้", flush=True)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())

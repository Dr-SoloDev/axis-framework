#!/usr/bin/env python3
"""📊 LLM Monitor — latency / error rate / cost แยกตาม model และ agent

Data source: bus/system/token-ledger.jsonl (calls ที่ workers ยิงเอง)
หมายเหตุ: token-report.py อ่าน opencode.db (ทุก session ในเครื่อง) — คนละขอบเขตกัน

ตัวอย่าง
────────
  python scripts/llm-monitor.py                  # text, 7 วัน
  python scripts/llm-monitor.py --days 1 --format json
  python scripts/llm-monitor.py --format html --out /tmp/llm-dashboard.html
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workers.llm_metrics import (
    DEFAULT_LEDGER,
    format_text,
    render_html,
    summarize_ledger,
)  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(
        description="รายงาน LLM latency/error/cost ของ SoloCorp OS"
    )
    ap.add_argument("--days", type=int, default=7, help="ย้อนหลังกี่วัน (default 7)")
    ap.add_argument("--format", choices=["text", "json", "html"], default="text")
    ap.add_argument(
        "--out", type=str, default="", help="เขียนไฟล์ output (ใช้กับ --format html/json)"
    )
    ap.add_argument(
        "--ledger",
        type=str,
        default=str(DEFAULT_LEDGER),
        help="path ของ token-ledger.jsonl",
    )
    args = ap.parse_args()

    summary = summarize_ledger(args.ledger, days=args.days)

    if args.format == "json":
        output = json.dumps(summary, ensure_ascii=False, indent=2)
    elif args.format == "html":
        output = render_html(summary)
    else:
        output = format_text(summary)

    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
        print(f"wrote {args.out} ({len(output)} chars)")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

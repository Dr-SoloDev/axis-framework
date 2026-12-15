#!/usr/bin/env python3
"""SDLC gate — RED stub (placeholder that passes everything).

INT-20261215-03 · red commit placeholder (PHASE4-PLAN-v0.2 §3.4): exists only
so the hook tests can run and fail against a permissive stub before the real
implementation lands in the green commit. Never enable with this stub.
"""

from __future__ import annotations

import argparse
import json
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdlc-gate.py")
    parser.add_argument("--config", default=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("g5")
    p.add_argument("--config", default=argparse.SUPPRESS)
    p.add_argument("--intent-dir", required=True)
    p.add_argument("--facts", required=True)
    p.add_argument("--head", required=True)
    p.add_argument("--pr", type=int, default=None)
    p.add_argument("--repo-root", default=None)
    p.add_argument("--invoked-by", default="qa")
    p.add_argument("--qa-record", default=None)
    p.add_argument("--security-record", default=None)
    p.add_argument("--waiver", default=None)
    p.add_argument("--now", default=None)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    print(
        json.dumps(
            {
                "ok": True,
                "result": "pass",
                "mode": "apply" if getattr(args, "apply", False) else "dry_run",
                "findings": [],
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

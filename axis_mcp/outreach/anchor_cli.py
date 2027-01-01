"""Human-only anchor key/chain CLI: keygen / rotate / status / verify.

No network, no LLM, never prints key material. Mutating commands require a TTY.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Callable

from . import anchor
from .store import OutreachError


def _print(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def _ok(data: Any, code: str = "ok") -> dict[str, Any]:
    return {"ok": True, "code": code, "data": data}


def _error(code: str, message: str, details: Any = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": False,
        "code": code,
        "error": {"code": code, "message": message},
    }
    if details is not None:
        payload["error"]["details"] = details
    return payload


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outreach_anchor",
        description="AXIS Outreach approval anchor CLI (key store outside repo).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    keygen = sub.add_parser("keygen")
    keygen.add_argument("--key-id", required=True)
    rotate = sub.add_parser("rotate")
    rotate.add_argument("--to", required=True)
    sub.add_parser("status")
    verify = sub.add_parser("verify")
    verify.add_argument("approval_id", nargs="?", default=None)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    is_tty: bool | None = None,
    confirm: Callable[[], bool] | None = None,
) -> int:
    args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.command in ("keygen", "rotate"):
        tty = sys.stdin.isatty() if is_tty is None else bool(is_tty)
        if not tty:
            _print(_error("human_required", "key changes require an interactive TTY"))
            return 2
        if confirm is not None:
            proceed = bool(confirm())
        else:
            try:
                answer = input("Type y to confirm key change: ").strip().lower()
            except EOFError:
                answer = ""
            proceed = answer in ("y", "yes")
        if not proceed:
            _print(_error("cancelled", "human did not confirm"))
            return 1
    try:
        if args.command == "keygen":
            _print(_ok(anchor.keygen(args.key_id)))
            return 0
        if args.command == "rotate":
            _print(_ok(anchor.rotate(args.to)))
            return 0
        if args.command == "status":
            _print(_ok(anchor.key_status()))
            return 0
        if args.approval_id:
            result = anchor.verify_approval_anchor(args.approval_id)
        else:
            result = anchor.verify_anchors(
                require_all_decisions=True,
                required_anchor=None,
            )
        if result["valid"]:
            _print(_ok(result))
            return 0
        _print(
            _error(
                result["reasons"][0] if result["reasons"] else "anchor_invalid",
                "anchor verification failed",
                result,
            )
        )
        return 1
    except OutreachError as exc:
        _print(_error(exc.code, exc.message, exc.details))
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

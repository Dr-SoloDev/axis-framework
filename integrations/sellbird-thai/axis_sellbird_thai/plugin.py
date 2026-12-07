"""The Sellbird extension entry point (``sellbird.extensions`` group).

Registers one send rule (Thai compliance) and one CLI command
(``sellbird thai-check``). It never lets an email through that Sellbird's own
checks stopped, and it never sends anything itself.
"""

from __future__ import annotations

from pathlib import Path

from sellbird.send_hooks import Cancel

from .routes import router
from .thai_rules import evaluate, hard_blocks

RULE_NAME = "axis_thai.claims"
COMMAND_NAME = "thai-check"


async def thai_claims(check) -> Cancel | None:
    """Cancel an email with a hard Thai compliance finding; otherwise None."""

    item = getattr(check, "item", None) or {}
    subject = str(item.get("subject") or "")
    body = str(item.get("body") or "")
    blocked = hard_blocks(evaluate(subject, body))
    if not blocked:
        return None
    detail = "; ".join(f"{finding.code}: {finding.detail}" for finding in blocked[:3])
    return Cancel(f"Thai compliance: {detail}")


def _configure_check(parser):
    parser.add_argument("text", help="text to check, or a file path")
    parser.add_argument(
        "--all",
        action="store_true",
        help="show warnings too (default: hard blocks only)",
    )

    def run(args) -> None:
        text = str(args.text)
        path = Path(text)
        if path.is_file():
            text = path.read_text(encoding="utf-8")
        findings = evaluate("", text)
        if not args.all:
            findings = hard_blocks(findings)
        if not findings:
            print("OK: no Thai compliance findings")
            return
        for finding in findings:
            print(f"[{finding.severity}] {finding.code}: {finding.detail}")
        raise SystemExit(1)  # the CLI discards return values

    return run


def install(registry) -> None:
    registry.add_router(router)
    registry.add_send_rule(RULE_NAME, thai_claims)
    registry.add_cli_command(
        COMMAND_NAME,
        _configure_check,
        help="Check Thai outreach copy (claims, placeholders, invisible chars, secrets)",
    )

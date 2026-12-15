#!/usr/bin/env python3
"""PR label check for the CyberSec veto signal (`security-veto`) — P4-2 / AC-14.

INT-20261215-02 · spec v0.2 (approved 2026-12-15).

Exit codes: 0 = no veto label · 1 = `security-veto` label present (blocks) ·
2 = usage/input error (fail-closed). Pure functions are importable for tests.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

VETO_LABEL = "security-veto"


def parse_labels(raw: str) -> set[str]:
    return {p.strip() for p in (raw or "").split(",") if p.strip()}


def labels_from_event(event) -> list[str]:
    """Extract PR label names from a GitHub pull_request event payload."""
    pr = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pr, dict):
        raise ValueError("event JSON missing pull_request object")
    labels = pr.get("labels", [])
    if not isinstance(labels, list):
        raise ValueError("pull_request.labels must be an array")
    names: list[str] = []
    for item in labels:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
        elif isinstance(item, str):
            names.append(item)
        else:
            raise ValueError("invalid label entry in pull_request.labels")
    return names


def evaluate_labels(labels) -> tuple[int, str]:
    """Pure decision helper: (exit_code, message)."""
    if VETO_LABEL in set(labels):
        return (
            1,
            f"❌ CyberSec veto label '{VETO_LABEL}' is present — PR is blocked "
            "(Q5 veto; resolve with CyberSec / Owner waiver per runbook).",
        )
    return 0, f"✅ no '{VETO_LABEL}' label"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check PR labels for the security-veto label."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--labels", default=None, help="comma-separated PR labels")
    group.add_argument(
        "--event-path", default=None, help="GitHub pull_request event JSON file"
    )
    args = parser.parse_args(argv)
    try:
        if args.event_path is not None:
            try:
                event = json.loads(Path(args.event_path).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError(f"cannot read event JSON: {exc}")
            labels = set(labels_from_event(event))
        else:
            labels = parse_labels(args.labels)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    code, message = evaluate_labels(labels)
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())

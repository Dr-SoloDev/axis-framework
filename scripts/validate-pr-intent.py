#!/usr/bin/env python3
"""PR intent id + spec version check — P4-3 (AC-15..17).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).

Checks that a PR title/body carries `INT-YYYYMMDD-NN` and `vX.Y`.
Exemptions (CEO OQ-P4-2): head ref `dependabot/**` or label `no-intent`.
Exit codes: 0 = pass/exempt · 1 = missing/malformed intent or spec version ·
2 = usage/input error (fail-closed).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

INTENT_RE = re.compile(r"(?<![A-Za-z0-9])INT-\d{8}-\d{2}(?![A-Za-z0-9])")
SPEC_VERSION_RE = re.compile(r"(?<![A-Za-z0-9])v\d+\.\d+(?![A-Za-z0-9])")
NO_INTENT_LABEL = "no-intent"


def parse_labels(raw: str) -> set[str]:
    return {p.strip() for p in (raw or "").split(",") if p.strip()}


def is_exempt(head_ref: str, labels) -> tuple[bool, str]:
    if isinstance(head_ref, str) and head_ref.startswith("dependabot/"):
        return True, "exempt: dependabot/** branch"
    if NO_INTENT_LABEL in set(labels):
        return True, "exempt: no-intent label (CEO/Owner only)"
    return False, ""


def validate_pr(
    title: str, body: str, *, labels=(), head_ref: str = ""
) -> tuple[int, str]:
    """Pure decision helper: (exit_code, message)."""
    exempt, why = is_exempt(head_ref, labels)
    if exempt:
        return 0, f"✅ PR intent check skipped — {why}"
    text = f"{title or ''}\n{body or ''}"
    has_intent = bool(INTENT_RE.search(text))
    has_spec = bool(SPEC_VERSION_RE.search(text))
    if has_intent and has_spec:
        return (
            0,
            "✅ PR carries an intent id (INT-YYYYMMDD-NN) and a spec version (vX.Y)",
        )
    missing = []
    if not has_intent:
        missing.append("intent id INT-YYYYMMDD-NN")
    if not has_spec:
        missing.append("spec version vX.Y")
    return 1, (
        "❌ PR intent/spec check failed — missing/malformed: "
        + ", ".join(missing)
        + ". Add `INT-YYYYMMDD-NN` + `vX.Y` to the title/body "
        "(FOUNDATION §2.3 #1), or request a CEO/Owner exemption "
        "(label `no-intent` / dependabot branch)."
    )


def params_from_event(event) -> dict:
    """Extract title/body/labels/head_ref from a GitHub pull_request event."""
    pr = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pr, dict):
        raise ValueError("event JSON missing pull_request object")
    title = pr.get("title") or ""
    body = pr.get("body") or ""
    if not isinstance(title, str) or not isinstance(body, str):
        raise ValueError("pull_request title/body must be strings")
    labels_raw = pr.get("labels", [])
    if not isinstance(labels_raw, list):
        raise ValueError("pull_request.labels must be an array")
    labels: list[str] = []
    for item in labels_raw:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            labels.append(item["name"])
        elif isinstance(item, str):
            labels.append(item)
        else:
            raise ValueError("invalid label entry in pull_request.labels")
    head = pr.get("head") or {}
    if not isinstance(head, dict):
        raise ValueError("pull_request.head must be an object")
    head_ref = head.get("ref", "")
    if not isinstance(head_ref, str):
        raise ValueError("pull_request.head.ref must be a string")
    return {"title": title, "body": body, "labels": labels, "head_ref": head_ref}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate that a PR carries an intent id and spec version."
    )
    parser.add_argument("--title", default=None)
    parser.add_argument("--body", default="")
    parser.add_argument("--labels", default="")
    parser.add_argument("--head-ref", default="")
    parser.add_argument(
        "--event-path", default=None, help="GitHub pull_request event JSON file"
    )
    args = parser.parse_args(argv)
    try:
        if args.event_path is not None:
            if args.title is not None:
                raise ValueError("use either --event-path or --title/--body, not both")
            try:
                event = json.loads(Path(args.event_path).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError(f"cannot read event JSON: {exc}")
            params = params_from_event(event)
        else:
            if args.title is None:
                raise ValueError("--title or --event-path is required")
            params = {
                "title": args.title,
                "body": args.body,
                "labels": parse_labels(args.labels),
                "head_ref": args.head_ref,
            }
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    code, message = validate_pr(
        params["title"],
        params["body"],
        labels=params["labels"],
        head_ref=params["head_ref"],
    )
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())

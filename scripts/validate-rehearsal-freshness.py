#!/usr/bin/env python3
"""Rehearsal freshness validator — P4-5 (AC-21).

INT-20261215-02 · spec v0.2 (approved 2026-12-15).

Checks `docs/runbooks/rehearsal-manifest.json` pinned sha256 for rollback
runbooks, rollback scripts, and Phase 4 automation scripts.

Exit codes: 0 = fresh (prints `unrehearsed` warnings) · 1 = stale (hash
mismatch or missing pinned file) · 2 = manifest missing/unreadable/bad
JSON/schema invalid/usage (fail-closed).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "docs" / "runbooks" / "rehearsal-manifest.json"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ROUTE_REQUIRED = (
    "runbook",
    "runbook_sha256",
    "scripts",
    "rehearsal_date",
    "evidence_dir",
    "rto_ms",
    "unrehearsed",
)


class ManifestError(Exception):
    """Missing/unreadable/bad JSON/schema → exit 2."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path) -> dict:
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManifestError(f"cannot read manifest {p}: {exc}")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ManifestError(f"manifest invalid JSON {p}: {exc}")
    return data


def validate_schema(data) -> dict:
    if not isinstance(data, dict):
        raise ManifestError("manifest must be a JSON object")
    if data.get("schema_version") != 1:
        raise ManifestError("manifest schema_version must be 1")
    routes = data.get("routes")
    if not isinstance(routes, list) or not routes:
        raise ManifestError("manifest routes must be a non-empty array")
    for i, route in enumerate(routes):
        if not isinstance(route, dict):
            raise ManifestError(f"manifest routes[{i}] must be an object")
        for key in ROUTE_REQUIRED:
            if key not in route:
                raise ManifestError(f"manifest routes[{i}] missing key {key!r}")
        if not isinstance(route["runbook"], str) or not route["runbook"]:
            raise ManifestError(f"manifest routes[{i}].runbook invalid")
        if not isinstance(route["runbook_sha256"], str) or not SHA_RE.match(
            route["runbook_sha256"]
        ):
            raise ManifestError(f"manifest routes[{i}].runbook_sha256 invalid")
        if not isinstance(route["rehearsal_date"], str) or not DATE_RE.match(
            route["rehearsal_date"]
        ):
            raise ManifestError(f"manifest routes[{i}].rehearsal_date invalid")
        if (
            isinstance(route["rto_ms"], bool)
            or not isinstance(route["rto_ms"], (int, float))
            or route["rto_ms"] < 0
        ):
            raise ManifestError(f"manifest routes[{i}].rto_ms invalid")
        if not isinstance(route["unrehearsed"], list):
            raise ManifestError(f"manifest routes[{i}].unrehearsed must be an array")
        scripts = route["scripts"]
        if not isinstance(scripts, list):
            raise ManifestError(f"manifest routes[{i}].scripts must be an array")
        for j, sc in enumerate(scripts):
            if (
                not isinstance(sc, dict)
                or not isinstance(sc.get("path"), str)
                or not isinstance(sc.get("sha256"), str)
                or not SHA_RE.match(sc["sha256"])
            ):
                raise ManifestError(f"manifest routes[{i}].scripts[{j}] invalid")
    automation = data.get("automation")
    if not isinstance(automation, list):
        raise ManifestError("manifest automation must be an array")
    for i, entry in enumerate(automation):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("script"), str)
            or not isinstance(entry.get("sha256"), str)
            or not SHA_RE.match(entry["sha256"])
        ):
            raise ManifestError(f"manifest automation[{i}] invalid")
    if "unrehearsed" in data and not isinstance(data["unrehearsed"], list):
        raise ManifestError("manifest unrehearsed must be an array")
    return data


def _check_pinned(
    root: Path, rel: str, expected_sha: str, label: str, findings: list[dict]
) -> None:
    path = root / rel
    if not path.is_file():
        findings.append({"rule": "PINNED_FILE_MISSING", "detail": f"{label}: {rel}"})
        return
    try:
        actual = sha256_file(path)
    except OSError as exc:
        findings.append(
            {"rule": "PINNED_FILE_UNREADABLE", "detail": f"{label}: {rel}: {exc}"}
        )
        return
    if actual != expected_sha:
        findings.append(
            {
                "rule": "PINNED_SHA_MISMATCH",
                "detail": f"{label}: {rel} is stale (hash mismatch)",
            }
        )


def evaluate(data: dict, root: Path) -> tuple[list[dict], list[str]]:
    findings: list[dict] = []
    warnings: list[str] = [str(u) for u in data.get("unrehearsed", [])]
    for i, route in enumerate(data["routes"]):
        _check_pinned(
            root,
            route["runbook"],
            route["runbook_sha256"],
            f"routes[{i}].runbook",
            findings,
        )
        for j, sc in enumerate(route["scripts"]):
            _check_pinned(
                root, sc["path"], sc["sha256"], f"routes[{i}].scripts[{j}]", findings
            )
        for item in route["unrehearsed"]:
            warnings.append(str(item))
    for i, entry in enumerate(data["automation"]):
        _check_pinned(
            root, entry["script"], entry["sha256"], f"automation[{i}]", findings
        )
    return findings, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate rehearsal manifest freshness (0 fresh / 1 stale / 2 error)."
    )
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--root", default=str(REPO_ROOT))
    args = parser.parse_args(argv)
    try:
        data = validate_schema(load_manifest(args.manifest))
    except ManifestError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    findings, warnings = evaluate(data, Path(args.root))
    ok = not findings
    result = {"ok": ok, "findings": findings, "unrehearsed": warnings}
    print(json.dumps(result, ensure_ascii=False))
    for warning in warnings:
        print(f"⚠️ unrehearsed: {warning}", file=sys.stderr)
    for finding in findings[:20]:
        print(f"❌ {finding['rule']}: {finding['detail']}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

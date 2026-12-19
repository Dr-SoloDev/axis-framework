#!/usr/bin/env python3
"""SDLC gate — N=1 G5 + N=2 G4 + N=3 G6 + N=4 G3 + N=5 G2 deterministic gates.

INT-20261215-03 (G5) · spec v0.1 (approved 2026-12-15) · PHASE4-PLAN-v0.2 §3.2-3.4.
INT-20261219-01 (G4) · spec v0.1 (approved 2026-12-19) · plan v0.1.
INT-20261219-02 (G6) · spec v0.1 (approved 2026-12-19) · plan v0.1.
INT-20261220-01 (G3) · spec v0.1 (approved 2026-12-20) · plan v0.1 — structural only.
INT-20261220-02 (G2) · spec v0.1 (approved 2026-12-20) · plan v0.1 — structural only.

Subcommands: g5, g4, g6, g3, g2

  python3 scripts/sdlc-gate.py g5 --intent-dir <dir> --facts <g5-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] \
      [--qa-record <path>] [--security-record <path>] [--waiver <path>]

  python3 scripts/sdlc-gate.py g4 --intent-dir <dir> --facts <g4-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] [--qa-record <path>]

  python3 scripts/sdlc-gate.py g6 --intent-dir <dir> --facts <g6-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] \
      [--reviewer-record <path>]... [--security-record <path>] [--waiver <path>]

  python3 scripts/sdlc-gate.py g3 --intent-dir <dir> --facts <g3-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] \
      [--product-record <path>] [--cto-record <path>]

  python3 scripts/sdlc-gate.py g2 --intent-dir <dir> --facts <g2-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] \
      [--cto-record <path>] [--cybersec-record <path>] [--ceo-record <path>]

Behaviour:
  - default mode is dry-run (no files written; assessment JSON printed)
  - --apply writes the assessment report under <intent-dir>/automation/ and:
      pass    -> appends a schema v1 transition via scripts/sdlc-transition.py append
      blocked -> appends a schema v1 attempt via append-attempt (M1 fail-closed)
  - config missing/unreadable/disabled, pinned-sha mismatch (I2), usage errors
    -> exit 2, no attempt, no transition (runtime precondition failure)
  - G4 has no waiver path; G6 has an Owner-only M5 waiver (security record only,
    never overrides reviewer records/label/facts/min-reviewers/evidence/config)
  - G3 is structural only (no waiver, no security record, no verdict override):
    assessment/out carry structural_only=true + the exact structural-only statement
  - G2 is structural only (no waiver, no security record, no verdict override):
    CTO + CyberSec checker records required, CEO checker optional; assessment/out
    carry structural_only=true + the exact structural-only statement

Exit codes: 0 pass · 1 evaluation blocked · 2 config/pin/usage/unreadable (fail-closed).
No network. No auto-trigger/daemon/auto-merge/auto-deploy — called by operator/QA via CLI.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

GATE_PATH = Path(__file__).resolve()
SCRIPTS_DIR = GATE_PATH.parent
REPO_ROOT = SCRIPTS_DIR.parent
WRITER_PATH = SCRIPTS_DIR / "sdlc-transition.py"
LOCKED_DIFF_PATH = SCRIPTS_DIR / "validate-locked-diff.py"
DEFAULT_CONFIG = REPO_ROOT / "config" / "sdlc-loop.json"

GATE_NAME = "sdlc-gate-g5"
GATE_VERSION = "0.1.0"

# N=2 G4 gate (INT-20261219-01) — compensating-control constants live in the
# pinned gate script (not config; script sha is pinned by rehearsal-manifest).
G4_GATE_NAME = "sdlc-gate-g4"
G4_PR_INTENT_CHECK = "PR Intent / Spec Check"
G4_PR_INTENT_APP_ID = 15368
G4_FORBIDDEN_LABEL = "security-veto"

# N=3 G6 gate (INT-20261219-02) — compensating-control constants live in the
# pinned gate script (not config; script sha is pinned by rehearsal-manifest).
G6_GATE_NAME = "sdlc-gate-g6"
G6_PR_INTENT_CHECK = "PR Intent / Spec Check"
G6_PR_INTENT_APP_ID = 15368
G6_FORBIDDEN_LABEL = "security-veto"

# N=4 G3 gate (INT-20261220-01) — structural-only gate (COO condition N=4)
G3_GATE_NAME = "sdlc-gate-g3"
G3_PR_INTENT_CHECK = "PR Intent / Spec Check"
G3_PR_INTENT_APP_ID = 15368
G3_FORBIDDEN_LABEL = "security-veto"
_G3_EXPECTED_STATEMENT = "structural only — judgment ยังเป็นของ Product/CTO/CyberSec"
G3_STRUCTURAL_ONLY_STATEMENT = _G3_EXPECTED_STATEMENT
G3_ACTOR_ID = "engineering-changful"
G3_ACTOR_ROLE = "engineering"
G3_PRODUCT_SLOT_ROLE = "product"
G3_CTO_SLOT_ROLE = "cto"

# N=5 G2 gate (INT-20261220-02) — structural-only gate (COO condition N=5)
G2_GATE_NAME = "sdlc-gate-g2"
G2_PR_INTENT_CHECK = "PR Intent / Spec Check"
G2_PR_INTENT_APP_ID = 15368
G2_FORBIDDEN_LABEL = "security-veto"
_G2_EXPECTED_STATEMENT = "structural only — judgment ยังเป็น Product/CTO/CyberSec"
G2_STRUCTURAL_ONLY_STATEMENT = _G2_EXPECTED_STATEMENT
G2_ACTOR_ID = "product-produck"
G2_ACTOR_ROLE = "product"
G2_CTO_SLOT_ROLE = "cto"
G2_CYBERSEC_SLOT_ROLE = "cybersec"
G2_CEO_SLOT_ROLE = "ceo"

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
HEAD_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ATTEMPT_ID_RE = re.compile(r"^(INT-\d{8}-\d{2})-(G\d)-(\d+)$")
SUM_LINE_RE = re.compile(r"^([0-9a-f]{64})\s+\*?(.+)$")

FACTS_REQUIRED = (
    "schema_version",
    "intent",
    "gate",
    "pr",
    "head_sha",
    "state",
    "base_ref",
    "labels",
    "changed_files",
    "checks",
    "command",
    "timestamp",
    "collected_by",
    "branch_protection",
)
ALLOWED_EVIDENCE_TOKENS = {
    "spec.md",
    "plan.md",
    "SHA256SUMS.txt",
    "qa_verdict_record",
    "security_record",
    "red_log",
    "green_log",
    "ci_facts",
    "pr_commit_ref",
    # N=2 G4 tokens
    "qa_accept_record",
    "self_test_log",
    "secret_scan_log",
    "g4_facts",
    # N=3 G6 tokens
    "reviewer_record",
    "g6_facts",
    # N=4 G3 tokens (15 -> 18)
    "product_record",
    "cto_record",
    "g3_facts",
    # N=5 G2 tokens (18 -> 20)
    "cybersec_record",
    "g2_facts",
}
WAIVER_KEYS = {"type", "approver", "reason", "expires_at", "scope", "ref"}


class ConfigError(Exception):
    """Config/pin/usage/unreadable -> exit 2 (fail-closed, no attempt)."""


# ── helpers ─────────────────────────────────────────────────────────────


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_ts(raw) -> datetime | None:
    if not isinstance(raw, str) or not TS_RE.match(raw):
        return None
    try:
        return datetime.fromisoformat(raw[:-1] + "+00:00")
    except ValueError:
        return None


def _now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _fmt_ts(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json(path: Path, what: str):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"{what}: cannot read {path}: {exc}")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ConfigError(f"{what}: invalid JSON in {path}: {exc}")


def _load_module(name: str, path: Path):
    if not Path(path).is_file():
        raise ConfigError(f"required script missing: {path}")
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ConfigError(f"cannot load module {path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except ConfigError:
        raise
    except Exception as exc:
        raise ConfigError(f"cannot load module {path}: {exc}")


def _git(repo_root: Path, *args: str):
    try:
        return subprocess.run(
            ["git", "-C", str(repo_root), *args],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ConfigError(f"git error: {exc}")


def _last_json_line(text: str):
    for line in reversed([ln for ln in (text or "").splitlines() if ln.strip()]):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return None


def _summarize_writer_output(proc) -> str:
    parsed = _last_json_line(proc.stdout)
    if isinstance(parsed, dict):
        if parsed.get("error"):
            return str(parsed["error"])[:400]
        findings = parsed.get("findings")
        if isinstance(findings, list) and findings:
            rules = [str(f.get("rule", "?")) for f in findings if isinstance(f, dict)]
            return ", ".join(rules[:8])[:400]
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return (tail[-1] if tail else "")[:400]


def _evaluation_date(args) -> date:
    now_raw = getattr(args, "now", None)
    if now_raw is None:
        return datetime.now(timezone.utc).date()
    if os.environ.get("SOLOCORP_SDLC_TEST_ONLY") != "1":
        raise ConfigError(
            "--now is test/harness only — set SOLOCORP_SDLC_TEST_ONLY=1 for tests"
        )
    try:
        if DATE_RE.match(now_raw):
            return date.fromisoformat(now_raw)
        ts = _parse_ts(now_raw)
        if ts is None:
            raise ValueError(now_raw)
        return ts.date()
    except ValueError:
        raise ConfigError(f"--now must be YYYY-MM-DD or ISO-8601 UTC (got {now_raw!r})")


# ── config + pinned sha self-check (I2) ────────────────────────────────


def _check_pinned_sha(manifest_ref: str) -> dict:
    manifest_path = Path(manifest_ref)
    if not manifest_path.is_absolute():
        manifest_path = REPO_ROOT / manifest_path
    manifest = _load_json(manifest_path, "rehearsal manifest")
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ConfigError("rehearsal manifest: schema_version must be 1")
    automation = manifest.get("automation")
    if not isinstance(automation, list):
        raise ConfigError("rehearsal manifest: automation must be an array")
    pinned_entries: dict[str, str] = {}
    for i, entry in enumerate(automation):
        if not isinstance(entry, dict) or not isinstance(entry.get("script"), str):
            raise ConfigError(f"rehearsal manifest: automation[{i}] invalid")
        sha = entry.get("sha256")
        if not isinstance(sha, str) or not SHA256_RE.match(sha):
            raise ConfigError(f"rehearsal manifest: automation[{i}].sha256 invalid")
        script = entry["script"]
        if script in pinned_entries:
            raise ConfigError(f"rehearsal manifest: duplicate entry for {script!r}")
        pinned_entries[script] = sha
    for key, path, label in (
        ("scripts/sdlc-gate.py", GATE_PATH, "gate"),
        ("scripts/sdlc-transition.py", WRITER_PATH, "writer"),
    ):
        pinned = pinned_entries.get(key)
        if pinned is None:
            raise ConfigError(
                f"pinned sha self-check failed: {label} ({key}) not pinned in manifest"
            )
        if not path.is_file():
            raise ConfigError(f"pinned sha self-check failed: {label} missing: {path}")
        actual = _sha256_file(path)
        if actual != pinned:
            raise ConfigError(
                f"pinned sha self-check failed: {label} {key} sha256 mismatch "
                f"(pinned {pinned[:12]}…, actual {actual[:12]}…)"
            )
    return manifest


def _load_gate_context(config_path: Path):
    raw = _load_json(config_path, "config")
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        raise ConfigError("config: schema_version must be 1")
    manifest_ref = raw.get("rehearsal_manifest")
    if not isinstance(manifest_ref, str) or not manifest_ref:
        raise ConfigError("config: rehearsal_manifest missing/invalid")
    _check_pinned_sha(manifest_ref)
    writer_mod = _load_module("sdlc_transition", WRITER_PATH)
    try:
        ctx = writer_mod.load_context(str(config_path))
    except writer_mod.ConfigError as exc:
        raise ConfigError(str(exc))
    return raw, ctx, writer_mod


# ── assessment helpers ─────────────────────────────────────────────────


def _find_record(intent_dir: Path, explicit, pattern: str):
    """Return (path, rel, status) where status in ok|missing|ambiguous|outside."""
    if explicit:
        p = Path(explicit)
        if not p.is_absolute():
            cand = intent_dir / p
            p = cand if cand.exists() else (REPO_ROOT / p)
        try:
            resolved = p.resolve()
            rel = resolved.relative_to(intent_dir.resolve()).as_posix()
        except (ValueError, OSError):
            return None, None, "outside"
        if not resolved.is_file():
            return None, None, "missing"
        return resolved, rel, "ok"
    matches = sorted(intent_dir.glob(pattern))
    if not matches:
        return None, None, "missing"
    if len(matches) > 1:
        return None, None, "ambiguous"
    return matches[0], matches[0].relative_to(intent_dir).as_posix(), "ok"


def _try_load_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _writer_validate_record(writer_path: Path, config_path: Path, file_path: Path):
    try:
        return subprocess.run(
            [
                sys.executable,
                str(writer_path),
                "--config",
                str(config_path),
                "validate-record",
                "--file",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ConfigError(f"writer validate-record failed to run: {exc}")


def _writer_validate_intent(writer_path: Path, config_path: Path, intent_dir: Path):
    try:
        return subprocess.run(
            [
                sys.executable,
                str(writer_path),
                "--config",
                str(config_path),
                "validate",
                "--intent-dir",
                str(intent_dir),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ConfigError(f"writer validate failed to run: {exc}")


def _unique_assessment_rel(
    intent_dir: Path, stamp: str, prefix: str = "g5-assessment"
) -> str:
    base = intent_dir / "automation"
    candidate = base / f"{prefix}-{stamp}.json"
    n = 2
    while candidate.exists():
        candidate = base / f"{prefix}-{stamp}-{n}.json"
        n += 1
    return candidate.relative_to(intent_dir).as_posix()


def _check_pointer_rel(
    ptr, intent_dir: Path, label: str, code: str, add
) -> Path | None:
    if not isinstance(ptr, dict) or set(ptr) != {"path", "sha256"}:
        add(code, f"{label}: must be an object with exactly {{path, sha256}}")
        return None
    path, sha = ptr.get("path"), ptr.get("sha256")
    if (
        not isinstance(path, str)
        or not path
        or not isinstance(sha, str)
        or not SHA256_RE.match(sha)
    ):
        add(code, f"{label}: invalid path/sha256")
        return None
    p = Path(path)
    if p.is_absolute() or ".." in p.parts:
        add(code, f"{label}: path must be relative without '..': {path!r}")
        return None
    try:
        resolved = (intent_dir / p).resolve()
        resolved.relative_to(intent_dir.resolve())
    except (ValueError, OSError):
        add(code, f"{label}: resolves outside intent dir: {path!r}")
        return None
    if not resolved.is_file():
        add(code, f"{label}: file not found: {path}")
        return None
    try:
        actual = _sha256_file(resolved)
    except OSError as exc:
        add(code, f"{label}: unreadable: {exc}")
        return None
    if actual != sha:
        add(code, f"{label}: sha256 mismatch for {path}")
        return None
    return resolved


def _validate_waiver(waiver, ctx, writer_mod, intent_dir, eval_date, add) -> None:
    if not isinstance(waiver, dict):
        add("M5_WAIVER_INVALID", "waiver must be a JSON object")
        return
    if set(waiver) != WAIVER_KEYS:
        add(
            "M5_WAIVER_INVALID",
            "waiver must have exactly type, approver, reason, expires_at, scope, ref",
        )
    if waiver.get("type") != "waiver":
        add("M5_WAIVER_INVALID", "waiver.type must be 'waiver'")
    approver = waiver.get("approver")
    canonical, role = (
        writer_mod.resolve_identity(ctx, approver)
        if isinstance(approver, str)
        else (None, None)
    )
    if canonical is None or role != "owner":
        add(
            "M5_WAIVER_APPROVER",
            "security waiver approver must be an Owner identity (role=owner)",
        )
    for key in ("reason", "scope"):
        val = waiver.get(key)
        if not isinstance(val, str) or not val.strip():
            add("M5_WAIVER_INVALID", f"waiver.{key} must be a non-empty string")
    expires = waiver.get("expires_at")
    if not isinstance(expires, str) or not DATE_RE.match(expires):
        add("M5_WAIVER_EXPIRES_INVALID", "waiver.expires_at must be YYYY-MM-DD")
    else:
        try:
            exp = date.fromisoformat(expires)
        except ValueError:
            add("M5_WAIVER_EXPIRES_INVALID", "waiver.expires_at is not a valid date")
        else:
            if exp < eval_date:
                add(
                    "M5_WAIVER_EXPIRED",
                    f"waiver expired at {expires} (evaluation date {eval_date.isoformat()})",
                )
    if "ref" in waiver:
        _check_pointer_rel(
            waiver.get("ref"), intent_dir, "waiver.ref", "M5_WAIVER_REF", add
        )
    else:
        add("M5_WAIVER_REF", "waiver.ref missing")


# ── pure assessment ─────────────────────────────────────────────────────


def _assess_g5(
    *,
    intent_dir: Path,
    intent_name: str,
    facts: dict,
    facts_rel: str,
    facts_sha: str,
    head_arg: str,
    pr_arg: int | None,
    ctx: dict,
    writer_mod,
    config_path: Path,
    required_checks: list[str],
    required_evidence: list[str],
    maker_roles: list[str],
    checker_roles: list[str],
    repo_root: Path,
    locked_mod,
    locked_manifest: Path,
    eval_date: date,
    qa_record_arg,
    security_record_arg,
    waiver_input,
    assessment_rel: str,
) -> dict:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append(
            {
                "code": code,
                "severity": "blocking",
                "blocking": True,
                "detail": detail,
                "evidence_ref": assessment_rel,
            }
        )

    result = {
        "findings": findings,
        "qa": None,
        "sec": None,
        "waiver": None,
        "prior_attempts": [],
        "next_attempt_id": f"{intent_name}-G5-1",
        "attempts_log_sha256": None,
        "approved_spec_version": None,
        "facts_pr": None,
        "facts_ci_run": None,
        "red_green": None,
    }

    # ── I6 facts binding ────────────────────────────────────────────────
    if not isinstance(facts, dict):
        add("I6_FACTS_INVALID", "facts must be a JSON object")
        return result
    if (
        isinstance(facts.get("schema_version"), bool)
        or facts.get("schema_version") != 1
    ):
        add("I6_FACTS_INVALID", "facts.schema_version must be 1")
    for field in FACTS_REQUIRED:
        if field not in facts:
            add("I6_FACTS_MISSING", f"facts missing required field: {field}")
    if facts.get("intent") != intent_name:
        add("I6_FACTS_INVALID", f"facts.intent != intent dir name {intent_name!r}")
    if facts.get("gate") != "G5":
        add("I6_FACTS_INVALID", "facts.gate must be 'G5'")

    head_val = facts.get("head_sha")
    if not isinstance(head_val, str) or not HEAD_SHA_RE.match(head_val):
        add("I6_HEAD_FORMAT", "facts.head_sha must be 40-hex lowercase")
    elif head_val != head_arg:
        add("I6_HEAD_MISMATCH", "facts.head_sha != --head")

    pr_val = facts.get("pr")
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val <= 0:
        add("I6_PR_INVALID", "facts.pr must be a positive integer")
    else:
        result["facts_pr"] = pr_val
        if pr_arg is not None and pr_val != pr_arg:
            add("I6_PR_MISMATCH", "facts.pr != --pr")

    if facts.get("state") != "open":
        add("I6_PR_STATE", "PR state must be open")
    if facts.get("base_ref") != "main":
        add("I6_BASE_REF", "PR base_ref must be main")

    command_val = facts.get("command")
    if not isinstance(command_val, str) or not command_val.strip():
        add("I6_COMMAND", "facts.command must be a non-empty string")
    if _parse_ts(facts.get("timestamp")) is None:
        add("I6_TIMESTAMP", "facts.timestamp must be ISO-8601 UTC (Z)")
    collected_by = facts.get("collected_by")
    if (
        not isinstance(collected_by, str)
        or writer_mod.resolve_identity(ctx, collected_by)[0] is None
    ):
        add("I6_COLLECTED_BY", "facts.collected_by must be a known identity")

    labels_raw = facts.get("labels")
    labels: set[str] = set()
    if not isinstance(labels_raw, list) or not all(
        isinstance(x, str) for x in labels_raw
    ):
        add("I6_LABELS", "facts.labels must be an array of strings")
    else:
        labels = set(labels_raw)
    changed_raw = facts.get("changed_files")
    changed: set[str] = set()
    if not isinstance(changed_raw, list) or not all(
        isinstance(x, str) for x in changed_raw
    ):
        add("I6_CHANGED_FILES", "facts.changed_files must be an array of strings")
    else:
        changed = set(changed_raw)

    ci_run = facts.get("ci_run")
    if not isinstance(ci_run, bool) and isinstance(ci_run, int):
        result["facts_ci_run"] = ci_run

    checks_val = facts.get("checks")
    checks_list: list[dict] = []
    if not isinstance(checks_val, list) or not checks_val:
        add("I6_CHECKS", "facts.checks must be a non-empty array")
    else:
        for i, entry in enumerate(checks_val):
            if not isinstance(entry, dict):
                add("I6_CHECKS", f"facts.checks[{i}] must be an object")
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                add("I6_CHECKS", f"facts.checks[{i}].name invalid")
                continue
            if not isinstance(entry.get("conclusion"), str) or not entry["conclusion"]:
                add("I6_CHECKS", f"facts.checks[{i}] ({name}) conclusion invalid")
            app = entry.get("app_id")
            if isinstance(app, bool) or not isinstance(app, int) or app <= 0:
                add("I6_APP_ID", f"facts.checks[{i}] ({name}) app_id missing/invalid")
            checks_list.append(entry)

    bp_raw = facts.get("branch_protection")
    bp_checks: list[dict] = []
    if not isinstance(bp_raw, dict) or not isinstance(
        bp_raw.get("required_checks"), list
    ):
        add(
            "I6_BRANCH_PROTECTION",
            "facts.branch_protection.required_checks must be an array",
        )
    else:
        for i, entry in enumerate(bp_raw["required_checks"]):
            ok_shape = (
                isinstance(entry, dict)
                and isinstance(entry.get("context"), str)
                and bool(entry.get("context"))
                and not isinstance(entry.get("app_id"), bool)
                and isinstance(entry.get("app_id"), int)
                and entry["app_id"] > 0
            )
            if not ok_shape:
                add(
                    "I6_BRANCH_PROTECTION",
                    f"facts.branch_protection.required_checks[{i}] invalid",
                )
                continue
            bp_checks.append(entry)
        bp_contexts = [entry["context"] for entry in bp_checks]
        if (
            len(required_checks) != len(set(required_checks))
            or len(bp_contexts) != len(set(bp_contexts))
            or set(required_checks) != set(bp_contexts)
        ):
            missing_in_bp = sorted(set(required_checks) - set(bp_contexts))
            extra_in_bp = sorted(set(bp_contexts) - set(required_checks))
            add(
                "I3_REQUIRED_CHECKS_MISMATCH",
                "config gates.G5.required_checks != branch protection snapshot "
                f"(missing_in_bp={missing_in_bp}, extra_in_bp={extra_in_bp})",
            )

    # ── C3 CI checks green ──────────────────────────────────────────────
    expected_app = {entry["context"]: entry["app_id"] for entry in bp_checks}
    for name in required_checks:
        matches = [c for c in checks_list if c.get("name") == name]
        if not matches:
            add("C3_CHECK_MISSING", f"required check missing from facts: {name}")
            continue
        if any(c.get("conclusion") != "success" for c in matches):
            add("C3_CHECK_NOT_SUCCESS", f"required check not success: {name}")
        exp = expected_app.get(name)
        for entry in matches:
            app = entry.get("app_id")
            if (
                exp is not None
                and isinstance(app, int)
                and not isinstance(app, bool)
                and app != exp
            ):
                add(
                    "C3_APP_ID_MISMATCH",
                    f"check {name}: app_id {app} != expected {exp}",
                )

    # ── C4 locked tests ─────────────────────────────────────────────────
    try:
        locked_files = locked_mod.locked_test_files(locked_manifest)
        ok_locked, locked_msg = locked_mod.evaluate_changes(
            changed, labels, locked_files
        )
        if not ok_locked:
            add("C4_LOCKED_TEST_CHANGED", locked_msg)
    except Exception as exc:  # fail-closed
        raise ConfigError(f"locked-diff evaluation error: {exc}")

    # ── C5 spec + C1 sequence ───────────────────────────────────────────
    approved_spec_version = None
    spec_path = intent_dir / "spec.md"
    if not spec_path.is_file():
        add("C5_SPEC_MISSING", "spec.md missing from intent dir")
    else:
        try:
            approved_spec_version = writer_mod.read_approved_spec_version(intent_dir)
            result["approved_spec_version"] = approved_spec_version
        except Exception as exc:
            add(
                "C5_SPEC_MISSING",
                f"spec.md unreadable or missing Spec version header: {exc}",
            )

    val_proc = _writer_validate_intent(WRITER_PATH, config_path, intent_dir)
    if val_proc.returncode != 0:
        add(
            "C1_VALIDATE_ERROR",
            f"transitions/attempts validate failed (exit {val_proc.returncode}): "
            f"{_summarize_writer_output(val_proc)}",
        )
    else:
        val_out = _last_json_line(val_proc.stdout)
        if not isinstance(val_out, dict):
            add("C1_VALIDATE_ERROR", "cannot parse writer validate output")
        else:
            if val_out.get("legacy"):
                add("C1_VALIDATE_ERROR", "legacy transitions.jsonl cannot be automated")
            cursor = val_out.get("cursor")
            active = (
                val_out.get("active") if isinstance(val_out.get("active"), list) else []
            )
            if cursor != "test":
                add("C1_CURSOR_NOT_TEST", f"cursor is {cursor!r}, expected 'test'")
            if (
                not active
                or not isinstance(active[-1], dict)
                or active[-1].get("gate") != "G4"
            ):
                add("C1_G4_REQUIRED", "last active gate is not G4 pass")

    # ── C7 QA verdict record discovery + validation ─────────────────────
    qa_rec = None
    qa_ptr = None
    qa_path, qa_rel, qa_status = _find_record(
        intent_dir, qa_record_arg, "records/g5-qa-verdict*.json"
    )
    if qa_status != "ok":
        code = (
            "C7_QA_RECORD_AMBIGUOUS"
            if qa_status == "ambiguous"
            else "C7_QA_RECORD_MISSING"
        )
        add(code, f"QA verdict record: {qa_status}")
    else:
        qa_ptr = {"path": qa_rel, "sha256": _sha256_file(qa_path)}
        qa_rec = _try_load_json(qa_path)
        if not isinstance(qa_rec, dict):
            add("C7_QA_RECORD_INVALID", "QA verdict record unreadable or not an object")
            qa_rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, qa_path)
            if vp.returncode != 0:
                add(
                    "C7_QA_RECORD_INVALID",
                    f"review-record v1 invalid: {_summarize_writer_output(vp)}",
                )
    result["qa"] = {"rel": qa_rel, "ptr": qa_ptr, "rec": qa_rec}

    # ── C7/M4 binding + maker != checker + verdict ──────────────────────
    if isinstance(qa_rec, dict):
        maker = qa_rec.get("maker")
        verifier = qa_rec.get("verifier")

        def _resolve_party(party):
            if not isinstance(party, dict):
                return None, None, None
            raw_id = party.get("id")
            role = party.get("role")
            if not isinstance(raw_id, str) or not isinstance(role, str):
                return None, None, None
            canonical, reg_role = writer_mod.resolve_identity(ctx, raw_id)
            return canonical, role, reg_role

        canon_maker, maker_role, reg_maker_role = _resolve_party(maker)
        canon_verifier, verifier_role, reg_verifier_role = _resolve_party(verifier)
        if canon_maker is None:
            add("M4_IDENTITY", "QA record maker.id unknown")
        else:
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", "QA record maker.role != registry role")
            if maker_role not in maker_roles:
                add(
                    "M4_MAKER_ROLE",
                    f"maker role {maker_role!r} not in maker_roles[G5]={maker_roles}",
                )
        if canon_verifier is None:
            add("M4_IDENTITY", "QA record verifier.id unknown")
        else:
            if verifier_role != reg_verifier_role:
                add("M4_IDENTITY", "QA record verifier.role != registry role")
            if verifier_role not in checker_roles:
                add(
                    "M4_CHECKER_ROLE",
                    f"checker role {verifier_role!r} not in checker_roles[G5]={checker_roles}",
                )
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add("C7_SELF_APPROVAL", "verifier.id == maker.id (maker != checker)")
        if qa_rec.get("verdict") != "pass":
            add(
                "C7_QA_VERDICT_NOT_PASS",
                f"QA verdict must be 'pass' (got {qa_rec.get('verdict')!r})",
            )
        if qa_rec.get("intent") != intent_name:
            add("C7_QA_BINDING", "QA record intent != intent dir name")
        if qa_rec.get("gate") != "G5":
            add("C7_QA_BINDING", "QA record gate != G5")
        if qa_rec.get("head_sha") != head_arg:
            add("C7_QA_BINDING", "QA record head_sha != --head")
        if (
            approved_spec_version is not None
            and qa_rec.get("spec_version") != approved_spec_version
        ):
            add("C7_QA_BINDING", "QA record spec_version != approved spec version")

    # ── C2 red -> green ─────────────────────────────────────────────────
    red = qa_rec.get("red") if isinstance(qa_rec, dict) else None
    green = qa_rec.get("green") if isinstance(qa_rec, dict) else None
    if not isinstance(red, dict) or not isinstance(green, dict):
        if isinstance(qa_rec, dict) or qa_status == "ok":
            add(
                "C2_RED_GREEN_MISSING",
                "QA verdict record must include red and green blocks",
            )
    else:
        red_commit = (
            red.get("commit")
            if isinstance(red.get("commit"), str)
            and HEAD_SHA_RE.match(red.get("commit"))
            else None
        )
        green_commit = (
            green.get("commit")
            if isinstance(green.get("commit"), str)
            and HEAD_SHA_RE.match(green.get("commit"))
            else None
        )
        if red_commit is None:
            add("C2_RED_SHAPE", "red.commit must be 40-hex lowercase")
        if not isinstance(red.get("command"), str) or not red["command"].strip():
            add("C2_RED_SHAPE", "red.command must be a non-empty string")
        red_ec = red.get("exit_code")
        if isinstance(red_ec, bool) or not isinstance(red_ec, int):
            add("C2_RED_SHAPE", "red.exit_code must be int")
        elif red_ec == 0:
            add("C2_RED_EXIT_ZERO", "red.exit_code must be non-zero")
        _check_pointer_rel(
            red.get("log"), intent_dir, "red.log", "C2_RED_LOG_INVALID", add
        )

        if green_commit is None:
            add("C2_GREEN_SHAPE", "green.commit must be 40-hex lowercase")
        if "command" in green and (
            not isinstance(green.get("command"), str) or not green["command"].strip()
        ):
            add("C2_GREEN_SHAPE", "green.command must be a non-empty string if present")
        green_ec = green.get("exit_code")
        if isinstance(green_ec, bool) or not isinstance(green_ec, int):
            add("C2_GREEN_SHAPE", "green.exit_code must be int")
        elif green_ec != 0:
            add("C2_GREEN_EXIT_NONZERO", "green.exit_code must be 0")
        _check_pointer_rel(
            green.get("log"), intent_dir, "green.log", "C2_GREEN_LOG_INVALID", add
        )

        existing: dict[str, bool] = {}

        def _commit_exists(sha: str) -> bool:
            if sha not in existing:
                proc = _git(repo_root, "cat-file", "-e", f"{sha}^{{commit}}")
                existing[sha] = proc.returncode == 0
            return existing[sha]

        for label, sha in (
            ("red", red_commit),
            ("green", green_commit),
            ("head", head_arg),
        ):
            if sha and not _commit_exists(sha):
                add(
                    "C2_COMMIT_MISSING", f"{label} commit not found in repo: {sha[:12]}"
                )

        def _ancestor(a: str, b: str) -> bool:
            return _git(repo_root, "merge-base", "--is-ancestor", a, b).returncode == 0

        if (
            red_commit
            and green_commit
            and _commit_exists(red_commit)
            and _commit_exists(green_commit)
            and not _ancestor(red_commit, green_commit)
        ):
            add("C2_ANCESTRY", "red commit is not an ancestor of green commit")
        if (
            green_commit
            and _commit_exists(green_commit)
            and _commit_exists(head_arg)
            and not _ancestor(green_commit, head_arg)
        ):
            add("C2_ANCESTRY", "green commit is not an ancestor of head")
        if (
            red_commit
            and _commit_exists(red_commit)
            and _commit_exists(head_arg)
            and not _ancestor(red_commit, head_arg)
        ):
            add("C2_ANCESTRY", "red commit is not an ancestor of head")
        result["red_green"] = {
            "red_commit": red_commit,
            "green_commit": green_commit,
        }

    # ── C6 security evidence + M5 waiver ────────────────────────────────
    sec_rec = None
    sec_ptr = None
    sec_path, sec_rel, sec_status = _find_record(
        intent_dir, security_record_arg, "records/g5-security*.json"
    )
    if sec_status != "ok":
        code = (
            "C6_SECURITY_RECORD_MISSING"
            if sec_status != "ambiguous"
            else "C6_SECURITY_RECORD_INVALID"
        )
        add(code, f"security record: {sec_status}")
    else:
        sec_ptr = {"path": sec_rel, "sha256": _sha256_file(sec_path)}
        sec_rec = _try_load_json(sec_path)
        if not isinstance(sec_rec, dict):
            add(
                "C6_SECURITY_RECORD_INVALID",
                "security record unreadable or not an object",
            )
            sec_rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, sec_path)
            if vp.returncode != 0:
                add(
                    "C6_SECURITY_RECORD_INVALID",
                    f"security record invalid: {_summarize_writer_output(vp)}",
                )
    result["sec"] = {"rel": sec_rel, "ptr": sec_ptr, "rec": sec_rec}

    if isinstance(sec_rec, dict):
        if sec_rec.get("intent") != intent_name:
            add("C6_SECURITY_BINDING", "security record intent != intent dir name")
        if sec_rec.get("gate") != "G5":
            add("C6_SECURITY_BINDING", "security record gate != G5")
        if sec_rec.get("head_sha") != head_arg:
            add("C6_SECURITY_BINDING", "security record head_sha != --head")
        if (
            approved_spec_version is not None
            and sec_rec.get("spec_version") != approved_spec_version
        ):
            add("C6_SECURITY_BINDING", "security record spec_version != approved spec")
        verifier = sec_rec.get("verifier")
        if not isinstance(verifier, dict) or verifier.get("role") != "cybersec":
            add("C6_SECURITY_ROLE", "security record verifier.role must be cybersec")
        else:
            canonical, reg_role = writer_mod.resolve_identity(ctx, verifier.get("id"))
            if canonical is None or reg_role != "cybersec":
                add(
                    "C6_SECURITY_ROLE",
                    "security record verifier.id must resolve to a cybersec identity",
                )

    waiver_valid = False
    if waiver_input is not None:
        before_waiver = len(findings)
        _validate_waiver(waiver_input, ctx, writer_mod, intent_dir, eval_date, add)
        waiver_valid = len(findings) == before_waiver
    result["waiver"] = (
        waiver_input if (waiver_input is not None and waiver_valid) else None
    )

    if isinstance(sec_rec, dict):
        sec_verdict = sec_rec.get("verdict")
        unresolved = sec_rec.get("unresolved_high_critical")
        unresolved_ok = isinstance(unresolved, int) and not isinstance(unresolved, bool)
        clean = sec_verdict == "pass" and unresolved_ok and unresolved == 0
        if not clean and waiver_input is None:
            if sec_verdict == "veto":
                add(
                    "C6_SECURITY_VETO", "CyberSec veto blocks pass without Owner waiver"
                )
            elif unresolved_ok and unresolved > 0:
                add(
                    "C6_UNRESOLVED_HIGH_CRITICAL",
                    f"unresolved_high_critical={unresolved} blocks pass",
                )
            elif sec_verdict != "pass":
                add(
                    "C6_SECURITY_NOT_PASS",
                    f"security record verdict {sec_verdict!r} cannot back a pass",
                )
            else:
                add("C6_SECURITY_NOT_PASS", "security record not clean")

    # ── C5 evidence bundle ──────────────────────────────────────────────
    if not (intent_dir / "plan.md").is_file():
        add("C5_PLAN_MISSING", "plan.md missing from intent dir")
    sums_path = intent_dir / "SHA256SUMS.txt"
    sums_map: dict[str, str] = {}
    if not sums_path.is_file():
        add("C5_SHA256SUMS_MISSING", "SHA256SUMS.txt missing from intent dir")
    else:
        try:
            sums_text = sums_path.read_text(encoding="utf-8")
        except OSError as exc:
            add("C5_SHA256SUMS_MALFORMED", f"SHA256SUMS unreadable: {exc}")
            sums_text = ""
        for lineno, raw_line in enumerate(sums_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            m = SUM_LINE_RE.match(line)
            if not m:
                add("C5_SHA256SUMS_MALFORMED", f"SHA256SUMS line {lineno} malformed")
                continue
            declared_sha, rel_path = m.group(1), m.group(2)
            p = Path(rel_path)
            if p.is_absolute() or ".." in p.parts:
                add(
                    "C5_PATH_TRAVERSAL",
                    f"SHA256SUMS line {lineno}: path must be relative without '..'",
                )
                continue
            try:
                resolved = (intent_dir / p).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C5_PATH_OUTSIDE_ROOT",
                    f"SHA256SUMS line {lineno}: resolves outside intent dir",
                )
                continue
            norm = p.as_posix()
            if not resolved.is_file():
                add(
                    "C5_SHA256_FILE_MISSING",
                    f"SHA256SUMS line {lineno}: file missing: {rel_path}",
                )
                continue
            sums_map[norm] = declared_sha
            if _sha256_file(resolved) != declared_sha:
                add(
                    "C5_SHA256_MISMATCH",
                    f"SHA256SUMS line {lineno}: sha256 mismatch: {rel_path}",
                )

    def _token_rel(token: str):
        if token in ("spec.md", "plan.md", "SHA256SUMS.txt"):
            return token
        if token == "qa_verdict_record":
            return qa_rel
        if token == "security_record":
            return sec_rel
        if token == "red_log":
            if isinstance(red, dict) and isinstance(red.get("log"), dict):
                val = red["log"].get("path")
                return val if isinstance(val, str) else None
            return None
        if token == "green_log":
            if isinstance(green, dict) and isinstance(green.get("log"), dict):
                val = green["log"].get("path")
                return val if isinstance(val, str) else None
            return None
        if token in ("ci_facts", "pr_commit_ref"):
            return facts_rel
        return None

    for token in required_evidence:
        if token == "SHA256SUMS.txt":
            continue
        rel = _token_rel(token)
        if not isinstance(rel, str) or not rel:
            add("C5_EVIDENCE_MISSING", f"required evidence missing: {token}")
            continue
        rp = Path(rel)
        if rp.is_absolute() or ".." in rp.parts:
            add("C5_PATH_TRAVERSAL", f"required evidence path unsafe: {token}")
            continue
        try:
            resolved = (intent_dir / rp).resolve()
            resolved.relative_to(intent_dir.resolve())
        except (ValueError, OSError):
            add(
                "C5_PATH_OUTSIDE_ROOT", f"required evidence escapes intent dir: {token}"
            )
            continue
        if not resolved.is_file():
            add(
                "C5_EVIDENCE_MISSING",
                f"required evidence file missing: {token} ({rel})",
            )
            continue
        if rp.as_posix() not in sums_map:
            add(
                "C5_NOT_IN_SHA256SUMS",
                f"required evidence not in SHA256SUMS: {token} ({rel})",
            )

    # ── attempts log: prior_attempts + next attempt id ──────────────────
    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    if attempts_path.is_file():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            add("C9_ATTEMPTS_LOG_CORRUPT", f"attempts log unreadable: {exc}")
            attempts_bytes = None
        if attempts_bytes is not None:
            result["attempts_log_sha256"] = _sha256_bytes(attempts_bytes)
            next_n = 1
            for raw in attempts_bytes.split(b"\n"):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    add(
                        "C9_ATTEMPTS_LOG_CORRUPT",
                        "attempts log contains invalid JSON line",
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                aid = obj.get("attempt_id")
                m = ATTEMPT_ID_RE.match(aid) if isinstance(aid, str) else None
                if m and m.group(1) == intent_name and m.group(2) == "G5":
                    next_n = max(next_n, int(m.group(3)) + 1)
                if obj.get("intent") == intent_name and obj.get("gate") == "G5":
                    result["prior_attempts"].append(
                        {"attempt_id": aid, "entry_sha256": _sha256_bytes(raw)}
                    )
            result["next_attempt_id"] = f"{intent_name}-G5-{next_n}"

    return result


# ── G4 assessment (N=2 — INT-20261219-01) ──────────────────────────────


def _assess_g4(
    *,
    intent_dir: Path,
    intent_name: str,
    facts: dict,
    facts_rel: str,
    facts_sha: str,
    head_arg: str,
    pr_arg: int | None,
    ctx: dict,
    writer_mod,
    config_path: Path,
    required_evidence: list[str],
    maker_roles: list[str],
    checker_roles: list[str],
    repo_root: Path,
    qa_record_arg,
    assessment_rel: str,
) -> dict:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append(
            {
                "code": code,
                "severity": "blocking",
                "blocking": True,
                "detail": detail,
                "evidence_ref": assessment_rel,
            }
        )

    result = {
        "findings": findings,
        "qa": None,
        "prior_attempts": [],
        "next_attempt_id": f"{intent_name}-G4-1",
        "attempts_log_sha256": None,
        "approved_spec_version": None,
        "facts_pr": None,
        "facts_ci_run": None,
        "scope": None,
        "self_test": None,
        "secret_scan": None,
    }

    # ── C3 / I6 facts binding ───────────────────────────────────────────
    if not isinstance(facts, dict):
        add("I6_FACTS_INVALID", "facts must be a JSON object")
        return result
    if (
        isinstance(facts.get("schema_version"), bool)
        or facts.get("schema_version") != 1
    ):
        add("I6_FACTS_INVALID", "facts.schema_version must be 1")
    for field in FACTS_REQUIRED:
        if field not in facts:
            add("I6_FACTS_MISSING", f"facts missing required field: {field}")
    if facts.get("intent") != intent_name:
        add("I6_FACTS_INVALID", f"facts.intent != intent dir name {intent_name!r}")
    if facts.get("gate") != "G4":
        add("I6_FACTS_INVALID", "facts.gate must be 'G4'")

    head_val = facts.get("head_sha")
    if not isinstance(head_val, str) or not HEAD_SHA_RE.match(head_val):
        add("I6_HEAD_FORMAT", "facts.head_sha must be 40-hex lowercase")
    elif head_val != head_arg:
        add("I6_HEAD_MISMATCH", "facts.head_sha != --head")

    pr_val = facts.get("pr")
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val <= 0:
        add("I6_PR_INVALID", "facts.pr must be a positive integer")
    else:
        result["facts_pr"] = pr_val
        if pr_arg is not None and pr_val != pr_arg:
            add("I6_PR_MISMATCH", "facts.pr != --pr")

    if facts.get("state") != "open":
        add("I6_PR_STATE", "PR state must be open")
    if facts.get("base_ref") != "main":
        add("I6_BASE_REF", "PR base_ref must be main")

    command_val = facts.get("command")
    if not isinstance(command_val, str) or not command_val.strip():
        add("I6_COMMAND", "facts.command must be a non-empty string")
    if _parse_ts(facts.get("timestamp")) is None:
        add("I6_TIMESTAMP", "facts.timestamp must be ISO-8601 UTC (Z)")

    collected_by = facts.get("collected_by")
    canonical_collector = None
    if isinstance(collected_by, str):
        canonical_collector, _ = writer_mod.resolve_identity(ctx, collected_by)
    if canonical_collector is None or canonical_collector != collected_by:
        add(
            "I6_COLLECTED_BY",
            "facts.collected_by must be a canonical identity (alias-only rejected)",
        )

    labels_raw = facts.get("labels")
    labels: set[str] = set()
    if not isinstance(labels_raw, list) or not all(
        isinstance(x, str) for x in labels_raw
    ):
        add("I6_LABELS", "facts.labels must be an array of strings")
    else:
        labels = set(labels_raw)
    changed_raw = facts.get("changed_files")
    changed: set[str] = set()
    if not isinstance(changed_raw, list) or not all(
        isinstance(x, str) for x in changed_raw
    ):
        add("I6_CHANGED_FILES", "facts.changed_files must be an array of strings")
    else:
        changed = set(changed_raw)

    ci_run = facts.get("ci_run")
    if not isinstance(ci_run, bool) and isinstance(ci_run, int):
        result["facts_ci_run"] = ci_run

    checks_val = facts.get("checks")
    checks_list: list[dict] = []
    if not isinstance(checks_val, list) or not checks_val:
        add("I6_CHECKS", "facts.checks must be a non-empty array")
    else:
        for i, entry in enumerate(checks_val):
            if not isinstance(entry, dict):
                add("I6_CHECKS", f"facts.checks[{i}] must be an object")
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                add("I6_CHECKS", f"facts.checks[{i}].name invalid")
                continue
            if not isinstance(entry.get("conclusion"), str) or not entry["conclusion"]:
                add("I6_CHECKS", f"facts.checks[{i}] ({name}) conclusion invalid")
            app = entry.get("app_id")
            if isinstance(app, bool) or not isinstance(app, int) or app <= 0:
                add("I6_APP_ID", f"facts.checks[{i}] ({name}) app_id missing/invalid")
            checks_list.append(entry)

    bp_raw = facts.get("branch_protection")
    if not isinstance(bp_raw, dict) or not isinstance(
        bp_raw.get("required_checks"), list
    ):
        add(
            "I6_BRANCH_PROTECTION",
            "facts.branch_protection.required_checks must be an array",
        )
    else:
        for i, entry in enumerate(bp_raw["required_checks"]):
            ok_shape = (
                isinstance(entry, dict)
                and isinstance(entry.get("context"), str)
                and bool(entry.get("context"))
                and not isinstance(entry.get("app_id"), bool)
                and isinstance(entry.get("app_id"), int)
                and entry["app_id"] > 0
            )
            if not ok_shape:
                add(
                    "I6_BRANCH_PROTECTION",
                    f"facts.branch_protection.required_checks[{i}] invalid",
                )

    # ── C4 compensating control P4-3: PR Intent / Spec Check ────────────
    intent_checks = [c for c in checks_list if c.get("name") == G4_PR_INTENT_CHECK]
    if not intent_checks:
        add(
            "C4_PR_INTENT_CHECK_MISSING",
            f"facts.checks missing {G4_PR_INTENT_CHECK!r}",
        )
    else:
        for entry in intent_checks:
            if entry.get("conclusion") != "success":
                add(
                    "C4_PR_INTENT_CHECK_NOT_SUCCESS",
                    f"{G4_PR_INTENT_CHECK}: conclusion {entry.get('conclusion')!r} != success",
                )
            app = entry.get("app_id")
            if (
                isinstance(app, bool)
                or not isinstance(app, int)
                or app != G4_PR_INTENT_APP_ID
            ):
                add(
                    "C4_PR_INTENT_CHECK_APP_ID",
                    f"{G4_PR_INTENT_CHECK}: app_id {app!r} != {G4_PR_INTENT_APP_ID}",
                )

    # ── C5 compensating control P4-2: forbidden veto label ──────────────
    if G4_FORBIDDEN_LABEL in labels:
        add(
            "C5_VETO_LABEL_PRESENT",
            f"facts.labels contains forbidden label {G4_FORBIDDEN_LABEL!r} (no waiver at G4)",
        )

    # ── C6 spec.md parse (needed for approved spec version binding) ─────
    approved_spec_version = None
    spec_path = intent_dir / "spec.md"
    if not spec_path.is_file():
        add("C6_SPEC_MISSING", "spec.md missing from intent dir")
    else:
        try:
            approved_spec_version = writer_mod.read_approved_spec_version(intent_dir)
            result["approved_spec_version"] = approved_spec_version
        except Exception as exc:
            add(
                "C6_SPEC_MISSING",
                f"spec.md unreadable or missing single Spec version header: {exc}",
            )
    if not (intent_dir / "plan.md").is_file():
        add("C6_PLAN_MISSING", "plan.md missing from intent dir")

    # ── C1 sequence: writer validate + cursor build + last active G3 ────
    val_proc = _writer_validate_intent(WRITER_PATH, config_path, intent_dir)
    if val_proc.returncode != 0:
        add(
            "C1_VALIDATE_ERROR",
            f"transitions/attempts validate failed (exit {val_proc.returncode}): "
            f"{_summarize_writer_output(val_proc)}",
        )
    else:
        val_out = _last_json_line(val_proc.stdout)
        if not isinstance(val_out, dict):
            add("C1_VALIDATE_ERROR", "cannot parse writer validate output")
        else:
            if val_out.get("legacy"):
                add("C1_VALIDATE_ERROR", "legacy transitions.jsonl cannot be automated")
            cursor = val_out.get("cursor")
            active = (
                val_out.get("active") if isinstance(val_out.get("active"), list) else []
            )
            if cursor != "build":
                add("C1_CURSOR_NOT_BUILD", f"cursor is {cursor!r}, expected 'build'")
            if (
                not active
                or not isinstance(active[-1], dict)
                or active[-1].get("gate") != "G3"
            ):
                add("C1_G3_REQUIRED", "last active gate is not G3 pass")

    # ── C7 QA acceptance record discovery + validation ──────────────────
    qa_rec = None
    qa_ptr = None
    qa_path, qa_rel, qa_status = _find_record(
        intent_dir, qa_record_arg, "records/g4-qa-accept*.json"
    )
    if qa_status != "ok":
        code = {
            "missing": "C7_QA_RECORD_MISSING",
            "ambiguous": "C7_QA_RECORD_AMBIGUOUS",
            "outside": "C7_QA_RECORD_OUTSIDE",
        }.get(qa_status, "C7_QA_RECORD_INVALID")
        add(code, f"QA acceptance record: {qa_status}")
    else:
        qa_ptr = {"path": qa_rel, "sha256": _sha256_file(qa_path)}
        qa_rec = _try_load_json(qa_path)
        if not isinstance(qa_rec, dict):
            add(
                "C7_QA_RECORD_INVALID",
                "QA acceptance record unreadable or not an object",
            )
            qa_rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, qa_path)
            if vp.returncode != 0:
                add(
                    "C7_QA_RECORD_INVALID",
                    f"review-record v1 invalid: {_summarize_writer_output(vp)}",
                )
    result["qa"] = {"rel": qa_rel, "ptr": qa_ptr, "rec": qa_rec}

    # ── C7/M4 binding + maker != checker + verdict + blocking findings ─
    if isinstance(qa_rec, dict):
        maker = qa_rec.get("maker")
        verifier = qa_rec.get("verifier")

        def _resolve_party(party):
            if not isinstance(party, dict):
                return None, None, None, None
            raw_id = party.get("id")
            role = party.get("role")
            if not isinstance(raw_id, str) or not isinstance(role, str):
                return None, None, None, None
            canonical, reg_role = writer_mod.resolve_identity(ctx, raw_id)
            return raw_id, canonical, role, reg_role

        raw_maker, canon_maker, maker_role, reg_maker_role = _resolve_party(maker)
        raw_verifier, canon_verifier, verifier_role, reg_verifier_role = _resolve_party(
            verifier
        )
        if canon_maker is None:
            add("M4_IDENTITY", "QA record maker.id unknown")
        else:
            if canon_maker != raw_maker:
                add(
                    "M4_IDENTITY",
                    f"QA record maker.id must be canonical {canon_maker!r} (got {raw_maker!r})",
                )
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", "QA record maker.role != registry role")
            if maker_role not in maker_roles:
                add(
                    "M4_MAKER_ROLE",
                    f"maker role {maker_role!r} not in maker_roles[G4]={maker_roles}",
                )
        if canon_verifier is None:
            add("M4_IDENTITY", "QA record verifier.id unknown")
        else:
            if canon_verifier != raw_verifier:
                add(
                    "M4_IDENTITY",
                    f"QA record verifier.id must be canonical {canon_verifier!r} (got {raw_verifier!r})",
                )
            if verifier_role != reg_verifier_role:
                add("M4_IDENTITY", "QA record verifier.role != registry role")
            if verifier_role not in checker_roles:
                add(
                    "M4_CHECKER_ROLE",
                    f"checker role {verifier_role!r} not in checker_roles[G4]={checker_roles}",
                )
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add("C7_SELF_APPROVAL", "verifier.id == maker.id (maker != checker)")
        if qa_rec.get("verdict") != "pass":
            add(
                "C7_QA_VERDICT_NOT_PASS",
                f"QA verdict must be 'pass' (got {qa_rec.get('verdict')!r})",
            )
        fnd = qa_rec.get("findings")
        if (
            not isinstance(fnd, dict)
            or isinstance(fnd.get("blocking"), bool)
            or not isinstance(fnd.get("blocking"), int)
            or fnd.get("blocking") != 0
        ):
            add(
                "C7_QA_BLOCKING_FINDINGS",
                "QA acceptance record findings.blocking must be 0",
            )
        if qa_rec.get("intent") != intent_name:
            add("C7_QA_BINDING", "QA record intent != intent dir name")
        if qa_rec.get("gate") != "G4":
            add("C7_QA_BINDING", "QA record gate != G4")
        if qa_rec.get("head_sha") != head_arg:
            add("C7_QA_BINDING", "QA record head_sha != --head")
        if (
            approved_spec_version is not None
            and qa_rec.get("spec_version") != approved_spec_version
        ):
            add("C7_QA_BINDING", "QA record spec_version != approved spec version")

        # ── C2 scope + deviations ───────────────────────────────────────
        scope = qa_rec.get("scope")
        if not isinstance(scope, dict):
            add("C2_SCOPE_MISSING", "QA acceptance record must include scope")
        else:
            result["scope"] = scope
            plan_match = scope.get("plan_match")
            deviations = scope.get("deviations")
            if not isinstance(plan_match, bool):
                add("C2_SCOPE_INVALID", "scope.plan_match must be boolean")
            if not isinstance(deviations, list):
                add("C2_SCOPE_INVALID", "scope.deviations must be an array")
                deviations = []
            if plan_match is True:
                if deviations:
                    add(
                        "C2_SCOPE_DEVIATIONS_NOT_EMPTY",
                        "scope.plan_match=true requires deviations == []",
                    )
            elif plan_match is False:
                if not deviations:
                    add(
                        "C2_DEVIATION_MISSING",
                        "scope.plan_match=false requires at least one recorded+approved deviation",
                    )
            seen_ids: set[str] = set()
            for i, dev in enumerate(deviations):
                dlabel = f"scope.deviations[{i}]"
                if not isinstance(dev, dict):
                    add("C2_DEVIATION_SHAPE", f"{dlabel} must be an object")
                    continue
                expected_keys = {"id", "summary", "recorded_in", "approved_by"}
                if set(dev) != expected_keys:
                    add(
                        "C2_DEVIATION_SHAPE",
                        f"{dlabel} must have exactly {sorted(expected_keys)}",
                    )
                dev_id = dev.get("id")
                if not isinstance(dev_id, str) or not dev_id.strip():
                    add(
                        "C2_DEVIATION_SHAPE",
                        f"{dlabel}.id must be a non-empty string",
                    )
                elif dev_id in seen_ids:
                    add(
                        "C2_DEVIATION_DUPLICATE_ID",
                        f"{dlabel}.id duplicate {dev_id!r}",
                    )
                else:
                    seen_ids.add(dev_id)
                summary = dev.get("summary")
                if not isinstance(summary, str) or not summary.strip():
                    add(
                        "C2_DEVIATION_SHAPE",
                        f"{dlabel}.summary must be a non-empty string",
                    )
                stated = dev.get("approved_by")
                if not isinstance(stated, dict) or set(stated) != {"id", "role"}:
                    add(
                        "C2_DEVIATION_APPROVAL",
                        f"{dlabel}.approved_by must be {{id, role}}",
                    )
                else:
                    raw_id, role = stated.get("id"), stated.get("role")
                    canon = None
                    reg_role = None
                    if isinstance(raw_id, str):
                        canon, reg_role = writer_mod.resolve_identity(ctx, raw_id)
                    if canon is None:
                        add(
                            "C2_DEVIATION_APPROVAL",
                            f"{dlabel}.approved_by.id unknown {raw_id!r}",
                        )
                    elif canon != raw_id:
                        add(
                            "C2_DEVIATION_APPROVAL",
                            f"{dlabel}.approved_by.id must be canonical {canon!r}",
                        )
                    elif role != reg_role or reg_role != "cto":
                        add(
                            "C2_DEVIATION_APPROVAL",
                            f"{dlabel}.approved_by must be a cto identity (role {role!r}, registry {reg_role!r})",
                        )
                _check_pointer_rel(
                    dev.get("recorded_in"),
                    intent_dir,
                    f"{dlabel}.recorded_in",
                    "C2_DEVIATION_RECORDED_IN",
                    add,
                )

        # ── C2 self_test + C5 secret_scan evidence blocks ───────────────
        commit_cache: dict[str, bool] = {}

        def _commit_exists(sha: str) -> bool:
            if sha not in commit_cache:
                proc = _git(repo_root, "cat-file", "-e", f"{sha}^{{commit}}")
                commit_cache[sha] = proc.returncode == 0
            return commit_cache[sha]

        def _ancestor_or_equal(sha: str, head: str) -> bool:
            if sha == head:
                return True
            return (
                _git(repo_root, "merge-base", "--is-ancestor", sha, head).returncode
                == 0
            )

        def _check_evidence_block(key: str, prefix: str):
            block = qa_rec.get(key)
            if not isinstance(block, dict):
                add(f"{prefix}_MISSING", f"QA acceptance record must include {key}")
                return None
            expected = {"command", "commit", "exit_code", "log"}
            if set(block) != expected:
                add(
                    f"{prefix}_SHAPE",
                    f"{key} must have exactly {sorted(expected)}",
                )
            command = block.get("command")
            if not isinstance(command, str) or not command.strip():
                add(f"{prefix}_SHAPE", f"{key}.command must be a non-empty string")
            commit = block.get("commit")
            if not isinstance(commit, str) or not HEAD_SHA_RE.match(commit):
                add(f"{prefix}_COMMIT", f"{key}.commit must be 40-hex lowercase")
            else:
                if not _commit_exists(commit):
                    add(
                        f"{prefix}_COMMIT",
                        f"{key}.commit not found in repo: {commit[:12]}",
                    )
                elif not _ancestor_or_equal(commit, head_arg):
                    add(
                        f"{prefix}_COMMIT",
                        f"{key}.commit {commit[:12]} is not an ancestor-or-equal of --head",
                    )
            exit_code = block.get("exit_code")
            if isinstance(exit_code, bool) or not isinstance(exit_code, int):
                add(f"{prefix}_EXIT", f"{key}.exit_code must be int")
            elif exit_code != 0:
                add(
                    f"{prefix}_EXIT",
                    f"{key}.exit_code must be 0 (got {exit_code})",
                )
            _check_pointer_rel(
                block.get("log"), intent_dir, f"{key}.log", f"{prefix}_LOG", add
            )
            return block

        result["self_test"] = _check_evidence_block("self_test", "C2_SELF_TEST")
        result["secret_scan"] = _check_evidence_block("secret_scan", "C5_SECRET_SCAN")

    # ── C6 evidence bundle (SHA256SUMS + required_evidence tokens) ──────
    sums_path = intent_dir / "SHA256SUMS.txt"
    sums_map: dict[str, str] = {}
    if not sums_path.is_file():
        add("C6_SHA256SUMS_MISSING", "SHA256SUMS.txt missing from intent dir")
    else:
        try:
            sums_text = sums_path.read_text(encoding="utf-8")
        except OSError as exc:
            add("C6_SHA256SUMS_MALFORMED", f"SHA256SUMS unreadable: {exc}")
            sums_text = ""
        for lineno, raw_line in enumerate(sums_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            m = SUM_LINE_RE.match(line)
            if not m:
                add(
                    "C6_SHA256SUMS_MALFORMED",
                    f"SHA256SUMS line {lineno} malformed",
                )
                continue
            declared_sha, rel_path = m.group(1), m.group(2)
            p = Path(rel_path)
            if p.is_absolute() or ".." in p.parts:
                add(
                    "C6_PATH_TRAVERSAL",
                    f"SHA256SUMS line {lineno}: path must be relative without '..'",
                )
                continue
            try:
                resolved = (intent_dir / p).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C6_PATH_OUTSIDE_ROOT",
                    f"SHA256SUMS line {lineno}: resolves outside intent dir",
                )
                continue
            norm = p.as_posix()
            if not resolved.is_file():
                add(
                    "C6_EVIDENCE_MISSING",
                    f"SHA256SUMS line {lineno}: file missing: {rel_path}",
                )
                continue
            sums_map[norm] = declared_sha
            if _sha256_file(resolved) != declared_sha:
                add(
                    "C6_SHA256_MISMATCH",
                    f"SHA256SUMS line {lineno}: sha256 mismatch: {rel_path}",
                )

    def _token_rel(token: str):
        if token in ("spec.md", "plan.md", "SHA256SUMS.txt"):
            return token
        if token == "qa_accept_record":
            return qa_rel
        if token in ("self_test_log", "secret_scan_log"):
            key = "self_test" if token == "self_test_log" else "secret_scan"
            block = qa_rec.get(key) if isinstance(qa_rec, dict) else None
            if isinstance(block, dict) and isinstance(block.get("log"), dict):
                val = block["log"].get("path")
                return val if isinstance(val, str) else None
            return None
        if token in ("g4_facts", "pr_commit_ref"):
            return facts_rel
        return None

    for token in required_evidence:
        if token == "SHA256SUMS.txt":
            continue
        rel = _token_rel(token)
        if not isinstance(rel, str) or not rel:
            add("C6_EVIDENCE_MISSING", f"required evidence missing: {token}")
            continue
        rp = Path(rel)
        if rp.is_absolute() or ".." in rp.parts:
            add("C6_PATH_TRAVERSAL", f"required evidence path unsafe: {token}")
            continue
        try:
            resolved = (intent_dir / rp).resolve()
            resolved.relative_to(intent_dir.resolve())
        except (ValueError, OSError):
            add(
                "C6_PATH_OUTSIDE_ROOT",
                f"required evidence escapes intent dir: {token}",
            )
            continue
        if not resolved.is_file():
            add(
                "C6_EVIDENCE_MISSING",
                f"required evidence file missing: {token} ({rel})",
            )
            continue
        if rp.as_posix() not in sums_map:
            add(
                "C6_NOT_IN_SHA256SUMS",
                f"required evidence not in SHA256SUMS: {token} ({rel})",
            )

    # ── attempts log: prior_attempts + next attempt id ──────────────────
    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    if attempts_path.is_file():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            add("C9_ATTEMPTS_LOG_CORRUPT", f"attempts log unreadable: {exc}")
            attempts_bytes = None
        if attempts_bytes is not None:
            result["attempts_log_sha256"] = _sha256_bytes(attempts_bytes)
            next_n = 1
            for raw in attempts_bytes.split(b"\n"):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    add(
                        "C9_ATTEMPTS_LOG_CORRUPT",
                        "attempts log contains invalid JSON line",
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                aid = obj.get("attempt_id")
                m = ATTEMPT_ID_RE.match(aid) if isinstance(aid, str) else None
                if m and m.group(1) == intent_name and m.group(2) == "G4":
                    next_n = max(next_n, int(m.group(3)) + 1)
                if obj.get("intent") == intent_name and obj.get("gate") == "G4":
                    result["prior_attempts"].append(
                        {"attempt_id": aid, "entry_sha256": _sha256_bytes(raw)}
                    )
            result["next_attempt_id"] = f"{intent_name}-G4-{next_n}"

    return result


# ── G6 assessment (N=3 — INT-20261219-02) ──────────────────────────────


G6_MUTABLE_AUDIT_NAMES = {"transitions.jsonl", "gate-attempts.jsonl"}


def _is_mutable_audit_path(raw_path: str, intent_dir: Path) -> bool:
    """F4 audit-log guard: match raw suffix/name AND normalized resolved path."""
    if not isinstance(raw_path, str) or not raw_path:
        return False
    p = Path(raw_path)
    if p.name in G6_MUTABLE_AUDIT_NAMES:
        return True
    if raw_path.endswith("/transitions.jsonl") or raw_path.endswith(
        "/gate-attempts.jsonl"
    ):
        return True
    try:
        resolved = p.resolve() if p.is_absolute() else (intent_dir / p).resolve()
        rel = resolved.relative_to(intent_dir.resolve()).as_posix()
    except (ValueError, OSError):
        return False
    return Path(rel).name in G6_MUTABLE_AUDIT_NAMES


def _assess_g6(
    *,
    intent_dir: Path,
    intent_name: str,
    facts: dict,
    facts_rel: str,
    facts_sha: str,
    head_arg: str,
    pr_arg: int | None,
    ctx: dict,
    writer_mod,
    config_path: Path,
    required_checks: list[str],
    required_evidence: list[str],
    min_reviewers: int,
    maker_roles: list[str],
    checker_roles: list[str],
    repo_root: Path,
    reviewer_record_args,
    security_record_arg,
    waiver_input,
    eval_date: date,
    assessment_rel: str,
) -> dict:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append(
            {
                "code": code,
                "severity": "blocking",
                "blocking": True,
                "detail": detail,
                "evidence_ref": assessment_rel,
            }
        )

    result = {
        "findings": findings,
        "reviewers": [],
        "security": None,
        "prior_attempts": [],
        "next_attempt_id": f"{intent_name}-G6-1",
        "attempts_log_sha256": None,
        "approved_spec_version": None,
        "facts_pr": None,
        "facts_ci_run": None,
        "waiver": None,
    }

    def _resolve_record_party(party):
        if not isinstance(party, dict):
            return None, None, None, None
        raw_id = party.get("id")
        role = party.get("role")
        if not isinstance(raw_id, str) or not isinstance(role, str):
            return None, None, None, None
        canonical, reg_role = writer_mod.resolve_identity(ctx, raw_id)
        return raw_id, canonical, role, reg_role

    # ── C3 / I6 facts binding + I3 + required checks ────────────────────
    if not isinstance(facts, dict):
        add("I6_FACTS_INVALID", "facts must be a JSON object")
        return result
    if (
        isinstance(facts.get("schema_version"), bool)
        or facts.get("schema_version") != 1
    ):
        add("I6_FACTS_INVALID", "facts.schema_version must be 1")
    for field in FACTS_REQUIRED:
        if field not in facts:
            add("I6_FACTS_MISSING", f"facts missing required field: {field}")
    if facts.get("intent") != intent_name:
        add("I6_FACTS_INVALID", f"facts.intent != intent dir name {intent_name!r}")
    if facts.get("gate") != "G6":
        add("I6_FACTS_INVALID", "facts.gate must be 'G6'")

    head_val = facts.get("head_sha")
    if not isinstance(head_val, str) or not HEAD_SHA_RE.match(head_val):
        add("I6_HEAD_FORMAT", "facts.head_sha must be 40-hex lowercase")
    elif head_val != head_arg:
        add("I6_HEAD_MISMATCH", "facts.head_sha != --head")

    pr_val = facts.get("pr")
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val <= 0:
        add("I6_PR_INVALID", "facts.pr must be a positive integer")
    else:
        result["facts_pr"] = pr_val
        if pr_arg is not None and pr_val != pr_arg:
            add("I6_PR_MISMATCH", "facts.pr != --pr")

    if facts.get("state") != "open":
        add("I6_PR_STATE", "PR state must be open")
    if facts.get("base_ref") != "main":
        add("I6_BASE_REF", "PR base_ref must be main")

    command_val = facts.get("command")
    if not isinstance(command_val, str) or not command_val.strip():
        add("I6_COMMAND", "facts.command must be a non-empty string")
    if _parse_ts(facts.get("timestamp")) is None:
        add("I6_TIMESTAMP", "facts.timestamp must be ISO-8601 UTC (Z)")

    collected_by = facts.get("collected_by")
    canonical_collector = None
    if isinstance(collected_by, str):
        canonical_collector, _ = writer_mod.resolve_identity(ctx, collected_by)
    if canonical_collector is None or canonical_collector != collected_by:
        add(
            "I6_COLLECTED_BY",
            "facts.collected_by must be a canonical identity (alias-only rejected)",
        )

    labels_raw = facts.get("labels")
    labels: set[str] = set()
    if not isinstance(labels_raw, list) or not all(
        isinstance(x, str) for x in labels_raw
    ):
        add("I6_LABELS", "facts.labels must be an array of strings")
    else:
        labels = set(labels_raw)
    changed_raw = facts.get("changed_files")
    changed: set[str] = set()
    if not isinstance(changed_raw, list) or not all(
        isinstance(x, str) for x in changed_raw
    ):
        add("I6_CHANGED_FILES", "facts.changed_files must be an array of strings")
    else:
        changed = set(changed_raw)

    ci_run = facts.get("ci_run")
    if not isinstance(ci_run, bool) and isinstance(ci_run, int):
        result["facts_ci_run"] = ci_run

    checks_val = facts.get("checks")
    checks_list: list[dict] = []
    if not isinstance(checks_val, list) or not checks_val:
        add("I6_CHECKS", "facts.checks must be a non-empty array")
    else:
        for i, entry in enumerate(checks_val):
            if not isinstance(entry, dict):
                add("I6_CHECKS", f"facts.checks[{i}] must be an object")
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                add("I6_CHECKS", f"facts.checks[{i}].name invalid")
                continue
            if not isinstance(entry.get("conclusion"), str) or not entry["conclusion"]:
                add("I6_CHECKS", f"facts.checks[{i}] ({name}) conclusion invalid")
            app = entry.get("app_id")
            if isinstance(app, bool) or not isinstance(app, int) or app <= 0:
                add("I6_APP_ID", f"facts.checks[{i}] ({name}) app_id missing/invalid")
            checks_list.append(entry)

    bp_raw = facts.get("branch_protection")
    bp_checks: list[dict] = []
    if not isinstance(bp_raw, dict) or not isinstance(
        bp_raw.get("required_checks"), list
    ):
        add(
            "I6_BRANCH_PROTECTION",
            "facts.branch_protection.required_checks must be an array",
        )
    else:
        for i, entry in enumerate(bp_raw["required_checks"]):
            ok_shape = (
                isinstance(entry, dict)
                and isinstance(entry.get("context"), str)
                and bool(entry.get("context"))
                and not isinstance(entry.get("app_id"), bool)
                and isinstance(entry.get("app_id"), int)
                and entry["app_id"] > 0
            )
            if not ok_shape:
                add(
                    "I6_BRANCH_PROTECTION",
                    f"facts.branch_protection.required_checks[{i}] invalid",
                )
                continue
            bp_checks.append(entry)
        bp_contexts = [entry["context"] for entry in bp_checks]
        if (
            len(required_checks) != len(set(required_checks))
            or len(bp_contexts) != len(set(bp_contexts))
            or set(required_checks) != set(bp_contexts)
        ):
            add(
                "I3_REQUIRED_CHECKS_MISMATCH",
                "config gates.G6.required_checks != branch protection snapshot "
                f"(missing_in_bp={sorted(set(required_checks) - set(bp_contexts))}, "
                f"extra_in_bp={sorted(set(bp_contexts) - set(required_checks))})",
            )

    # ── C3 required checks success + app_id ─────────────────────────────
    expected_app = {entry["context"]: entry["app_id"] for entry in bp_checks}
    for name in required_checks:
        matches = [c for c in checks_list if c.get("name") == name]
        if not matches:
            add("C3_CHECK_MISSING", f"required check missing from facts: {name}")
            continue
        if any(c.get("conclusion") != "success" for c in matches):
            add("C3_CHECK_NOT_SUCCESS", f"required check not success: {name}")
        exp = expected_app.get(name)
        for entry in matches:
            app = entry.get("app_id")
            if (
                exp is not None
                and isinstance(app, int)
                and not isinstance(app, bool)
                and app != exp
            ):
                add(
                    "C3_APP_ID_MISMATCH",
                    f"check {name}: app_id {app} != expected {exp}",
                )

    # ── C4 compensating control P4-3: PR Intent / Spec Check ────────────
    intent_checks = [c for c in checks_list if c.get("name") == G6_PR_INTENT_CHECK]
    if not intent_checks:
        add(
            "C4_PR_INTENT_CHECK_MISSING",
            f"facts.checks missing {G6_PR_INTENT_CHECK!r}",
        )
    else:
        for entry in intent_checks:
            if entry.get("conclusion") != "success":
                add(
                    "C4_PR_INTENT_CHECK_NOT_SUCCESS",
                    f"{G6_PR_INTENT_CHECK}: conclusion {entry.get('conclusion')!r} != success",
                )
            app = entry.get("app_id")
            if (
                isinstance(app, bool)
                or not isinstance(app, int)
                or app != G6_PR_INTENT_APP_ID
            ):
                add(
                    "C4_PR_INTENT_CHECK_APP_ID",
                    f"{G6_PR_INTENT_CHECK}: app_id {app!r} != {G6_PR_INTENT_APP_ID}",
                )

    # ── C5 veto label (immediate block — no waiver) ─────────────────────
    if G6_FORBIDDEN_LABEL in labels:
        add(
            "C5_VETO_LABEL_PRESENT",
            f"facts.labels contains forbidden label {G6_FORBIDDEN_LABEL!r} (no waiver)",
        )

    # ── C6 spec.md parse (needed for approved spec version binding) ─────
    approved_spec_version = None
    spec_path = intent_dir / "spec.md"
    if not spec_path.is_file():
        add("C6_SPEC_MISSING", "spec.md missing from intent dir")
    else:
        try:
            approved_spec_version = writer_mod.read_approved_spec_version(intent_dir)
            result["approved_spec_version"] = approved_spec_version
        except Exception as exc:
            add(
                "C6_SPEC_MISSING",
                f"spec.md unreadable or missing single Spec version header: {exc}",
            )
    if not (intent_dir / "plan.md").is_file():
        add("C6_PLAN_MISSING", "plan.md missing from intent dir")

    # ── C1 sequence: writer validate + cursor review + last active G5 ───
    val_proc = _writer_validate_intent(WRITER_PATH, config_path, intent_dir)
    if val_proc.returncode != 0:
        add(
            "C1_VALIDATE_ERROR",
            f"transitions/attempts validate failed (exit {val_proc.returncode}): "
            f"{_summarize_writer_output(val_proc)}",
        )
    else:
        val_out = _last_json_line(val_proc.stdout)
        if not isinstance(val_out, dict):
            add("C1_VALIDATE_ERROR", "cannot parse writer validate output")
        else:
            if val_out.get("legacy"):
                add("C1_VALIDATE_ERROR", "legacy transitions.jsonl cannot be automated")
            cursor = val_out.get("cursor")
            active = (
                val_out.get("active") if isinstance(val_out.get("active"), list) else []
            )
            if cursor != "review":
                add(
                    "C1_CURSOR_NOT_REVIEW",
                    f"cursor is {cursor!r}, expected 'review'",
                )
            if (
                not active
                or not isinstance(active[-1], dict)
                or active[-1].get("gate") != "G5"
            ):
                add("C1_G5_REQUIRED", "last active gate is not G5 pass")

    # ── C2 reviewer record discovery (all-or-nothing + F3 override) ─────
    discovered_review: dict[str, Path] = {}
    for p in sorted(intent_dir.glob("records/g6-review*.json")):
        discovered_review[p.relative_to(intent_dir).as_posix()] = p

    review_entries: list[tuple[str, Path]] = []
    if reviewer_record_args is not None:
        seen_override: set[str] = set()
        bad_override = False
        for raw in reviewer_record_args:
            if not isinstance(raw, str) or not raw:
                add(
                    "C2_REVIEWER_RECORD_INVALID",
                    "reviewer record path must be a non-empty string",
                )
                bad_override = True
                continue
            p = Path(raw)
            if not p.is_absolute():
                cand = intent_dir / p
                p = cand if cand.exists() else (REPO_ROOT / p)
            try:
                resolved = p.resolve()
                rel = resolved.relative_to(intent_dir.resolve()).as_posix()
            except (ValueError, OSError):
                add(
                    "C2_REVIEWER_RECORD_INVALID",
                    f"reviewer record override resolves outside intent dir: {raw}",
                )
                bad_override = True
                continue
            if not resolved.is_file():
                add(
                    "C2_REVIEWER_RECORD_MISSING",
                    f"reviewer record override not found: {raw}",
                )
                bad_override = True
                continue
            if rel in seen_override:
                continue
            seen_override.add(rel)
            review_entries.append((rel, resolved))
        for rel in sorted(discovered_review):
            if rel not in seen_override:
                add(
                    "C2_REVIEWER_RECORD_EXTRA",
                    f"reviewer record {rel} exists in intent dir but is omitted by --reviewer-record override",
                )
        if not review_entries and not bad_override:
            add("C2_REVIEWER_RECORD_MISSING", "no reviewer record supplied")
    else:
        review_entries = sorted(discovered_review.items(), key=lambda x: x[0])
        if not review_entries:
            add(
                "C2_REVIEWER_RECORD_MISSING",
                "no reviewer record found (records/g6-review*.json)",
            )

    reviewer_records: list[dict] = []
    reviewer_ids_canonical: list[str] = []
    reviewer_verifier_ids_all: list[str] = []
    any_high_risk = False
    for rel, path in review_entries:
        try:
            ptr = {"path": rel, "sha256": _sha256_file(path)}
        except OSError as exc:
            add("C2_REVIEWER_RECORD_INVALID", f"{rel}: unreadable: {exc}")
            continue
        rec = _try_load_json(path)
        if not isinstance(rec, dict):
            add(
                "C2_REVIEWER_RECORD_INVALID",
                f"{rel}: unreadable or not an object",
            )
            reviewer_records.append({"rel": rel, "ptr": ptr, "rec": None})
            continue
        vp = _writer_validate_record(WRITER_PATH, config_path, path)
        if vp.returncode != 0:
            add(
                "C2_REVIEWER_RECORD_INVALID",
                f"{rel}: review-record v1 invalid: {_summarize_writer_output(vp)}",
            )
        reviewer_records.append({"rel": rel, "ptr": ptr, "rec": rec})

        # audit-log guard (F4) — every reviewer record artifacts[]
        arts = rec.get("artifacts")
        if isinstance(arts, list):
            for j, art in enumerate(arts):
                if isinstance(art, dict) and isinstance(art.get("path"), str):
                    if _is_mutable_audit_path(art["path"], intent_dir):
                        add(
                            "C7_AUDIT_LOG_ARTIFACT",
                            f"{rel}.artifacts[{j}] points at mutable audit log: {art['path']}",
                        )

        raw_maker, canon_maker, maker_role, reg_maker_role = _resolve_record_party(
            rec.get("maker")
        )
        (
            raw_verifier,
            canon_verifier,
            verifier_role,
            reg_verifier_role,
        ) = _resolve_record_party(rec.get("verifier"))
        if canon_maker is None:
            add("M4_IDENTITY", f"{rel}: maker.id unknown")
        else:
            if canon_maker != raw_maker:
                add(
                    "M4_IDENTITY",
                    f"{rel}: maker.id must be canonical {canon_maker!r} (got {raw_maker!r})",
                )
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", f"{rel}: maker.role != registry role")
            if maker_role != "engineering":
                add(
                    "M4_MAKER_ROLE",
                    f"{rel}: maker role {maker_role!r} must be 'engineering' (author)",
                )
        if canon_verifier is None:
            add("M4_IDENTITY", f"{rel}: verifier.id unknown")
        else:
            if canon_verifier != raw_verifier:
                add(
                    "M4_IDENTITY",
                    f"{rel}: verifier.id must be canonical {canon_verifier!r} (got {raw_verifier!r})",
                )
            if verifier_role != reg_verifier_role:
                add("M4_IDENTITY", f"{rel}: verifier.role != registry role")
            if (
                verifier_role != "reviewer"
                or reg_verifier_role != "reviewer"
                or verifier_role not in checker_roles
            ):
                add(
                    "M4_CHECKER_ROLE",
                    f"{rel}: reviewer record verifier.role {verifier_role!r} must be 'reviewer' in checker_roles[G6]={checker_roles}",
                )
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add("C2_SELF_APPROVAL", f"{rel}: verifier.id == maker.id (self-approval)")
            add("C7_SELF_APPROVAL", f"{rel}: verifier.id == maker.id (self-approval)")
        if canon_verifier is not None:
            reviewer_verifier_ids_all.append(canon_verifier)
        if canon_verifier is not None and verifier_role == "reviewer":
            reviewer_ids_canonical.append(canon_verifier)
            if canon_verifier == "qa":
                add("C7_SELF_APPROVAL", f"{rel}: reviewer id == actor/qa")
        if rec.get("verdict") != "pass":
            add(
                "C2_VERDICT_NOT_PASS",
                f"{rel}: verdict must be 'pass' (got {rec.get('verdict')!r})",
            )
        fnd = rec.get("findings")
        if (
            not isinstance(fnd, dict)
            or isinstance(fnd.get("blocking"), bool)
            or not isinstance(fnd.get("blocking"), int)
            or fnd.get("blocking") != 0
        ):
            add("C2_BLOCKING_FINDINGS", f"{rel}: findings.blocking must be 0")
        if "risk" not in rec:
            add(
                "C2_RISK_MISSING",
                f"{rel}: reviewer record must declare risk (standard|high)",
            )
        else:
            risk_val = rec.get("risk")
            if not isinstance(risk_val, str) or risk_val not in {"standard", "high"}:
                add(
                    "C2_RISK_INVALID",
                    f"{rel}: risk must be 'standard' or 'high' (got {risk_val!r})",
                )
            elif risk_val == "high":
                any_high_risk = True
        if rec.get("intent") != intent_name:
            add("C2_REVIEWER_BINDING", f"{rel}: intent != intent dir name")
        if rec.get("gate") != "G6":
            add("C2_REVIEWER_BINDING", f"{rel}: gate != G6")
        if rec.get("head_sha") != head_arg:
            add("C2_REVIEWER_BINDING", f"{rel}: head_sha != --head")
        if (
            approved_spec_version is not None
            and rec.get("spec_version") != approved_spec_version
        ):
            add(
                "C2_REVIEWER_BINDING",
                f"{rel}: spec_version != approved spec version",
            )

    result["reviewers"] = sorted(reviewer_records, key=lambda r: r["rel"])
    distinct_reviewer_ids = set(reviewer_ids_canonical)
    effective_min = max(min_reviewers, 2 if any_high_risk else 1)
    if len(distinct_reviewer_ids) < effective_min:
        add(
            "C2_MIN_REVIEWERS",
            f"distinct reviewer ids {len(distinct_reviewer_ids)} < effective minimum {effective_min} "
            f"(min_reviewers={min_reviewers}, high_risk={any_high_risk})",
        )
    if reviewer_ids_canonical and len(reviewer_ids_canonical) != len(
        set(reviewer_ids_canonical)
    ):
        add(
            "C7_REVIEWER_IDS_NOT_DISTINCT",
            "reviewer records reuse the same verifier.id",
        )

    # ── C5 security record discovery + validation ───────────────────────
    sec_rec = None
    sec_ptr = None
    sec_rel = None
    sec_path, sec_rel_found, sec_status = _find_record(
        intent_dir, security_record_arg, "records/g6-security*.json"
    )
    if sec_status != "ok":
        code = {
            "missing": "C5_SECURITY_RECORD_MISSING",
            "ambiguous": "C5_SECURITY_RECORD_AMBIGUOUS",
            "outside": "C5_SECURITY_RECORD_INVALID",
        }.get(sec_status, "C5_SECURITY_RECORD_INVALID")
        add(code, f"security record: {sec_status}")
    else:
        sec_rel = sec_rel_found
        sec_ptr = {"path": sec_rel, "sha256": _sha256_file(sec_path)}
        sec_rec = _try_load_json(sec_path)
        if not isinstance(sec_rec, dict):
            add(
                "C5_SECURITY_RECORD_INVALID",
                "security record unreadable or not an object",
            )
            sec_rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, sec_path)
            if vp.returncode != 0:
                add(
                    "C5_SECURITY_RECORD_INVALID",
                    f"review-record v1 invalid: {_summarize_writer_output(vp)}",
                )
    result["security"] = {"rel": sec_rel, "ptr": sec_ptr, "rec": sec_rec}

    cybersec_canonical = None
    if isinstance(sec_rec, dict):
        arts = sec_rec.get("artifacts")
        if isinstance(arts, list):
            for j, art in enumerate(arts):
                if isinstance(art, dict) and isinstance(art.get("path"), str):
                    if _is_mutable_audit_path(art["path"], intent_dir):
                        add(
                            "C7_AUDIT_LOG_ARTIFACT",
                            f"security record artifacts[{j}] points at mutable audit log: {art['path']}",
                        )
        raw_maker, canon_maker, maker_role, reg_maker_role = _resolve_record_party(
            sec_rec.get("maker")
        )
        (
            raw_verifier,
            canon_verifier,
            verifier_role,
            reg_verifier_role,
        ) = _resolve_record_party(sec_rec.get("verifier"))
        if (
            canon_verifier is None
            or canon_verifier != raw_verifier
            or verifier_role != reg_verifier_role
            or verifier_role != "cybersec"
            or reg_verifier_role != "cybersec"
            or verifier_role not in checker_roles
        ):
            add(
                "C5_SECURITY_ROLE",
                "security record verifier must be a canonical cybersec identity "
                f"(got id={raw_verifier!r} role={verifier_role!r})",
            )
        else:
            cybersec_canonical = canon_verifier
        if canon_maker is None:
            add("M4_IDENTITY", "security record maker.id unknown")
        else:
            if canon_maker != raw_maker:
                add("M4_IDENTITY", "security record maker.id must be canonical")
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", "security record maker.role != registry role")
            if maker_role != "engineering":
                add(
                    "M4_MAKER_ROLE",
                    f"security record maker role {maker_role!r} must be 'engineering'",
                )
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add(
                "C7_SELF_APPROVAL",
                "security record verifier.id == maker.id (self-approval)",
            )
        if sec_rec.get("intent") != intent_name:
            add("C5_SECURITY_BINDING", "security record intent != intent dir name")
        if sec_rec.get("gate") != "G6":
            add("C5_SECURITY_BINDING", "security record gate != G6")
        if sec_rec.get("head_sha") != head_arg:
            add("C5_SECURITY_BINDING", "security record head_sha != --head")
        if (
            approved_spec_version is not None
            and sec_rec.get("spec_version") != approved_spec_version
        ):
            add(
                "C5_SECURITY_BINDING",
                "security record spec_version != approved spec version",
            )

    # ── M5 waiver validation (canonical Owner + audit-log ref guard F4/F5) ─
    waiver_valid = False
    if waiver_input is not None:
        before_waiver = len(findings)
        _validate_waiver(waiver_input, ctx, writer_mod, intent_dir, eval_date, add)
        if isinstance(waiver_input, dict):
            approver = waiver_input.get("approver")
            if isinstance(approver, str):
                canonical_approver, _ = writer_mod.resolve_identity(ctx, approver)
                if canonical_approver is not None and canonical_approver != approver:
                    add(
                        "M5_WAIVER_APPROVER",
                        "waiver approver must be canonical identity (alias-only rejected)",
                    )
            ref = waiver_input.get("ref")
            if isinstance(ref, dict) and isinstance(ref.get("path"), str):
                if _is_mutable_audit_path(ref["path"], intent_dir):
                    add(
                        "C7_AUDIT_LOG_ARTIFACT",
                        f"waiver.approval.ref points at mutable audit log: {ref['path']}",
                    )
        waiver_valid = len(findings) == before_waiver
    result["waiver"] = (
        waiver_input if (waiver_input is not None and waiver_valid) else None
    )

    # ── C5 clean predicate (waiver suppresses ONLY clean-predicate block) ─
    if isinstance(sec_rec, dict):
        verdict = sec_rec.get("verdict")
        unresolved = sec_rec.get("unresolved_high_critical")
        unresolved_ok = isinstance(unresolved, int) and not isinstance(unresolved, bool)
        clean = verdict == "pass" and unresolved_ok and unresolved == 0
        if not clean and waiver_input is None:
            if verdict == "veto":
                add(
                    "C5_SECURITY_VETO",
                    "CyberSec veto blocks pass without an Owner waiver",
                )
            elif unresolved_ok and unresolved > 0:
                add(
                    "C5_UNRESOLVED_HIGH_CRITICAL",
                    f"unresolved_high_critical={unresolved} blocks pass without an Owner waiver",
                )
            elif verdict != "pass":
                add(
                    "C5_SECURITY_NOT_PASS",
                    f"security record verdict {verdict!r} cannot back a pass",
                )
            else:
                add("C5_SECURITY_NOT_PASS", "security record not clean")

    # ── C6 evidence bundle (SHA256SUMS + required_evidence tokens) ──────
    sums_path = intent_dir / "SHA256SUMS.txt"
    sums_map: dict[str, str] = {}
    if not sums_path.is_file():
        add("C6_SHA256SUMS_MISSING", "SHA256SUMS.txt missing from intent dir")
    else:
        try:
            sums_text = sums_path.read_text(encoding="utf-8")
        except OSError as exc:
            add("C6_SHA256SUMS_MALFORMED", f"SHA256SUMS unreadable: {exc}")
            sums_text = ""
        for lineno, raw_line in enumerate(sums_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            m = SUM_LINE_RE.match(line)
            if not m:
                add(
                    "C6_SHA256SUMS_MALFORMED",
                    f"SHA256SUMS line {lineno} malformed",
                )
                continue
            declared_sha, rel_path = m.group(1), m.group(2)
            p = Path(rel_path)
            if p.is_absolute() or ".." in p.parts:
                add(
                    "C6_PATH_TRAVERSAL",
                    f"SHA256SUMS line {lineno}: path must be relative without '..'",
                )
                continue
            try:
                resolved = (intent_dir / p).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C6_PATH_OUTSIDE_ROOT",
                    f"SHA256SUMS line {lineno}: resolves outside intent dir",
                )
                continue
            norm = p.as_posix()
            if not resolved.is_file():
                add(
                    "C6_EVIDENCE_MISSING",
                    f"SHA256SUMS line {lineno}: file missing: {rel_path}",
                )
                continue
            sums_map[norm] = declared_sha
            if _sha256_file(resolved) != declared_sha:
                add(
                    "C6_SHA256_MISMATCH",
                    f"SHA256SUMS line {lineno}: sha256 mismatch: {rel_path}",
                )

    def _token_rels(token: str) -> list[str]:
        if token in ("spec.md", "plan.md", "SHA256SUMS.txt"):
            return [token]
        if token == "reviewer_record":
            return [r["rel"] for r in result["reviewers"]]
        if token == "security_record":
            return [sec_rel] if isinstance(sec_rel, str) and sec_rel else []
        if token in ("g6_facts", "pr_commit_ref"):
            return [facts_rel]
        return []

    for token in required_evidence:
        if token == "SHA256SUMS.txt":
            continue
        rels = _token_rels(token)
        if not rels:
            add("C6_EVIDENCE_MISSING", f"required evidence missing: {token}")
            continue
        for rel in rels:
            rp = Path(rel)
            if rp.is_absolute() or ".." in rp.parts:
                add(
                    "C6_PATH_TRAVERSAL",
                    f"required evidence path unsafe: {token} ({rel})",
                )
                continue
            try:
                resolved = (intent_dir / rp).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C6_PATH_OUTSIDE_ROOT",
                    f"required evidence escapes intent dir: {token} ({rel})",
                )
                continue
            if not resolved.is_file():
                add(
                    "C6_EVIDENCE_MISSING",
                    f"required evidence file missing: {token} ({rel})",
                )
                continue
            if rp.as_posix() not in sums_map:
                add(
                    "C6_NOT_IN_SHA256SUMS",
                    f"required evidence not in SHA256SUMS: {token} ({rel})",
                )

    # ── C9 attempts log: prior_attempts + next attempt id ────────────────
    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    if attempts_path.is_file():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            add("C9_ATTEMPTS_LOG_CORRUPT", f"attempts log unreadable: {exc}")
            attempts_bytes = None
        if attempts_bytes is not None:
            result["attempts_log_sha256"] = _sha256_bytes(attempts_bytes)
            next_n = 1
            for raw in attempts_bytes.split(b"\n"):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    add(
                        "C9_ATTEMPTS_LOG_CORRUPT",
                        "attempts log contains invalid JSON line",
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                aid = obj.get("attempt_id")
                m = ATTEMPT_ID_RE.match(aid) if isinstance(aid, str) else None
                if m and m.group(1) == intent_name and m.group(2) == "G6":
                    next_n = max(next_n, int(m.group(3)) + 1)
                if obj.get("intent") == intent_name and obj.get("gate") == "G6":
                    result["prior_attempts"].append(
                        {"attempt_id": aid, "entry_sha256": _sha256_bytes(raw)}
                    )
            result["next_attempt_id"] = f"{intent_name}-G6-{next_n}"

    # ── C7 transition contract: actor / checkers / self-approval ────────
    actor_canon, actor_reg_role = writer_mod.resolve_identity(ctx, "qa")
    if actor_canon != "qa" or actor_reg_role != "qa" or "qa" not in maker_roles:
        add(
            "C7_ACTOR_INVALID",
            f"actor must be canonical qa/qa in maker_roles[G6]={maker_roles}",
        )
    checker_ids_c7 = list(reviewer_ids_canonical) + list(reviewer_verifier_ids_all)
    if cybersec_canonical is not None:
        checker_ids_c7.append(cybersec_canonical)
    if "qa" in checker_ids_c7:
        add(
            "C7_SELF_APPROVAL",
            "actor.id 'qa' appears in checker ids (actor must not be a checker)",
        )
    if cybersec_canonical is not None and (
        cybersec_canonical in reviewer_ids_canonical
        or cybersec_canonical in reviewer_verifier_ids_all
    ):
        add(
            "C7_SELF_APPROVAL",
            "reviewer id == cybersec id (checker ids must be distinct)",
        )
    if not [r for r in result["reviewers"] if isinstance(r.get("rec"), dict)]:
        add(
            "C7_CHECKER_REVIEWER_MISSING",
            "G6 transition requires ≥1 reviewer checker record",
        )
    if not isinstance(sec_rec, dict):
        add(
            "C7_CHECKER_CYBERSEC_MISSING",
            "G6 transition requires a cybersec security checker record",
        )

    return result


# ── G3 assessment (N=4 — INT-20261220-01, structural only) ─────────────


def _g3_marker_selfcheck() -> bool:
    return G3_STRUCTURAL_ONLY_STATEMENT == _G3_EXPECTED_STATEMENT


def _g3_strip_comments(text: str) -> str:
    """F1: strip HTML comment regions for structural checks (preserve newlines)."""

    def repl(match):
        return "\n" * match.group(0).count("\n")

    return re.sub(r"<!--.*?(?:-->|$)", repl, text, flags=re.S)


def _g3_plan_lines(plan_text: str) -> list[str]:
    """Lines outside fenced code blocks and HTML comments (F1 hardening)."""
    cleaned = _g3_strip_comments(plan_text)
    lines: list[str] = []
    in_fence = False
    for raw in cleaned.splitlines():
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        lines.append(raw)
    return lines


_G3_H2_RE = re.compile(r"^##\s+(\d+)\.\s*(.+?)\s*$")


def _g3_find_sections(
    lines: list[str], num: int, keywords: list[str], require_all: bool
):
    hits = []
    for idx, line in enumerate(lines):
        m = _G3_H2_RE.match(line)
        if not m or int(m.group(1)) != num:
            continue
        title = m.group(2)
        checks = []
        for kw in keywords:
            if kw.isascii():
                checks.append(kw.lower() in title.lower())
            else:
                checks.append(kw in title)
        ok = all(checks) if require_all else any(checks)
        if ok:
            hits.append((idx, title))
    return hits


def _g3_section_body(lines: list[str], idx: int) -> list[str]:
    body = []
    for j in range(idx + 1, len(lines)):
        if re.match(r"^#{1,2}\s+", lines[j]):
            break
        body.append(lines[j])
    return body


def _g3_subsections(lines: list[str]) -> dict[str, list[list[str]]]:
    result: dict[str, list[list[str]]] = {}
    for idx, line in enumerate(lines):
        m = re.match(r"^###\s+(3\.\d+)\b", line)
        if not m:
            continue
        body = []
        for j in range(idx + 1, len(lines)):
            if re.match(r"^#{1,3}\s+", lines[j]):
                break
            body.append(lines[j])
        result.setdefault(m.group(1), []).append(body)
    return result


def _parse_g3_plan(
    plan_text: str,
    *,
    intent_name: str,
    approved_spec_version: str | None,
    spec_text: str | None,
    spec_sha: str | None,
    add,
) -> None:
    lines = _g3_plan_lines(plan_text)

    # 1) spec-ref line (single line, anchored full tokens — F3)
    ref_hits = [ln for ln in lines if "**Spec version ที่อ้าง:**" in ln]
    if len(ref_hits) == 0:
        add("C2_SPEC_REF_MISSING", "plan.md missing the **Spec version ที่อ้าง:** line")
    elif len(ref_hits) > 1:
        add(
            "C2_SPEC_REF_AMBIGUOUS",
            f"plan.md has {len(ref_hits)} **Spec version ที่อ้าง:** lines (expected 1)",
        )
    else:
        ref = ref_hits[0]
        intents = re.findall(r"(?<![\w-])INT-\d{8}-\d{2}(?![\w-])", ref)
        if not intents:
            add("C2_PLAN_INTENT_MISSING", "spec-ref line missing INT-YYYYMMDD-NN token")
        else:
            for token in intents:
                if token != intent_name:
                    add(
                        "C2_PLAN_INTENT_MISMATCH",
                        f"spec-ref line intent {token!r} != intent dir name {intent_name!r}",
                    )
        if approved_spec_version is not None:
            versions = re.findall(r"(?<![\w.])v\d+\.\d+(?![\w.])", ref)
            if not versions:
                add(
                    "C2_SPEC_VERSION_MISSING",
                    "spec-ref line missing vX.Y version token",
                )
            else:
                for token in versions:
                    if token != approved_spec_version:
                        add(
                            "C2_SPEC_VERSION_MISMATCH",
                            f"spec-ref line version {token!r} != approved spec version {approved_spec_version!r}",
                        )
        if spec_sha is not None:
            shas = re.findall(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", ref)
            if not shas:
                add(
                    "C2_SPEC_SHA_MISSING",
                    "spec-ref line missing 64-hex spec sha256 token",
                )
            elif spec_sha not in shas:
                add(
                    "C2_SPEC_SHA_MISMATCH",
                    "spec-ref line sha256 != sha256(spec.md)",
                )

    # 2) required H2 sections
    required_sections = (
        (2, ["ไฟล์ที่ต้องแตะ"], False, "section 2 ไฟล์ที่ต้องแตะ"),
        (3, ["test plan"], False, "section 3 test plan"),
        (4, ["security impact"], False, "section 4 security impact"),
        (5, ["migration", "rollback"], True, "section 5 migration + rollback"),
        (6, ["ลำดับงาน"], False, "section 6 ลำดับงาน"),
        (8, ["deviation log"], False, "section 8 deviation log"),
    )
    bodies: dict[int, list[str]] = {}
    for num, kws, require_all, label in required_sections:
        hits = _g3_find_sections(lines, num, kws, require_all)
        if not hits:
            add("C2_SECTION_MISSING", f"missing required heading: {label}")
            continue
        if len(hits) > 1:
            add(
                "C2_SECTION_AMBIGUOUS",
                f"duplicate required heading: {label} ({len(hits)} headings)",
            )
            continue
        body = _g3_section_body(lines, hits[0][0])
        if not any(ln.strip() for ln in body):
            add("C2_SECTION_EMPTY", f"section body is empty: {label}")
            if num == 8:
                add("C2_DEVIATION_LOG_EMPTY", "Deviation Log section body is empty")
            continue
        bodies[num] = body

    # 3) section 2 files table
    if 2 in bodies:
        ok_table = False
        for ln in bodies[2]:
            s = ln.strip()
            if not s.startswith("|"):
                continue
            if s.count("|") < 4:
                continue
            if not re.sub(r"[|\s:\-]", "", s):
                continue
            backticks = re.findall(r"`([^`\n]+)`", s)
            if any(("." in b or "/" in b) for b in backticks):
                ok_table = True
                break
        if not ok_table:
            add(
                "C2_FILES_TABLE_MISSING",
                "section 2 must contain a markdown table row with a backticked path token",
            )

    # 4) section 3 test-plan subsections 3.1 and 3.2
    if 3 in bodies:
        subs = _g3_subsections(bodies[3])
        for key, code, label in (
            ("3.1", "C2_TESTS_TO_WRITE_MISSING", "### 3.1"),
            ("3.2", "C2_TESTS_TO_LOCK_MISSING", "### 3.2"),
        ):
            entries = subs.get(key, [])
            if not entries:
                add(code, f"section 3 missing required subsection {label}")
                continue
            if len(entries) > 1:
                add(
                    "C2_TESTS_SECTION_AMBIGUOUS",
                    f"duplicate subsection headings {label} ({len(entries)})",
                )
                continue
            if not any(ln.strip() for ln in entries[0]):
                add("C2_TESTS_SECTION_EMPTY", f"{label} body is empty")

    # 5) section 5 rollback note
    if 5 in bodies and not any(
        re.search(r"(?i)rollback|revert|disable\s*switch|ย้อนกลับ", ln)
        for ln in bodies[5]
    ):
        add(
            "C2_ROLLBACK_NOTE_MISSING",
            "section 5 must contain a rollback note (rollback|revert|disable switch|ย้อนกลับ)",
        )

    # 6) section 6 ordered steps
    if 6 in bodies and not any(re.match(r"^\s*\d+\.\s+\S", ln) for ln in bodies[6]):
        add(
            "C2_ORDERED_STEPS_MISSING",
            "section 6 must contain at least one numbered step line",
        )

    # 7) AC coverage — hardened: tokens outside fences and HTML comments only
    if spec_text is not None:
        spec_ac = set(re.findall(r"\bAC-\d+\b", spec_text))
        if not spec_ac:
            add(
                "C2_SPEC_AC_LIST_EMPTY",
                "spec.md contains no AC-ID tokens (AC-\\d+)",
            )
        plan_ac = set(re.findall(r"\bAC-\d+\b", "\n".join(lines)))
        missing = sorted(spec_ac - plan_ac, key=lambda x: (int(x.split("-")[1]), x))
        for ac in missing:
            add(
                "C2_AC_COVERAGE_MISSING",
                f"plan.md missing acceptance criterion token {ac}",
            )


def _resolve_party_parts(party, ctx: dict, writer_mod):
    if not isinstance(party, dict):
        return None, None, None, None
    raw_id = party.get("id")
    role = party.get("role")
    if not isinstance(raw_id, str) or not isinstance(role, str):
        return None, None, None, None
    canonical, reg_role = writer_mod.resolve_identity(ctx, raw_id)
    return raw_id, canonical, role, reg_role


def _assess_g3(
    *,
    intent_dir: Path,
    intent_name: str,
    facts: dict,
    facts_rel: str,
    facts_sha: str,
    head_arg: str,
    pr_arg: int | None,
    ctx: dict,
    writer_mod,
    config_path: Path,
    required_checks: list[str],
    required_evidence: list[str],
    maker_roles: list[str],
    checker_roles: list[str],
    repo_root: Path,
    product_record_arg,
    cto_record_arg,
    assessment_rel: str,
) -> dict:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append(
            {
                "code": code,
                "severity": "blocking",
                "blocking": True,
                "detail": detail,
                "evidence_ref": assessment_rel,
            }
        )

    result = {
        "findings": findings,
        "product": None,
        "cto": None,
        "prior_attempts": [],
        "next_attempt_id": f"{intent_name}-G3-1",
        "attempts_log_sha256": None,
        "approved_spec_version": None,
        "facts_pr": None,
        "facts_ci_run": None,
    }

    # ── C4 / I6 facts binding + I3 + required checks + P4-3/P4-2 ───────
    if not isinstance(facts, dict):
        add("I6_FACTS_INVALID", "facts must be a JSON object")
        return result
    if (
        isinstance(facts.get("schema_version"), bool)
        or facts.get("schema_version") != 1
    ):
        add("I6_FACTS_INVALID", "facts.schema_version must be 1")
    for field in FACTS_REQUIRED:
        if field not in facts:
            add("I6_FACTS_MISSING", f"facts missing required field: {field}")
    if facts.get("intent") != intent_name:
        add("I6_FACTS_INVALID", f"facts.intent != intent dir name {intent_name!r}")
    if facts.get("gate") != "G3":
        add("I6_FACTS_INVALID", "facts.gate must be 'G3'")

    head_val = facts.get("head_sha")
    if not isinstance(head_val, str) or not HEAD_SHA_RE.match(head_val):
        add("I6_HEAD_FORMAT", "facts.head_sha must be 40-hex lowercase")
    elif head_val != head_arg:
        add("I6_HEAD_MISMATCH", "facts.head_sha != --head")

    pr_val = facts.get("pr")
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val <= 0:
        add("I6_PR_INVALID", "facts.pr must be a positive integer")
    else:
        result["facts_pr"] = pr_val
        if pr_arg is not None and pr_val != pr_arg:
            add("I6_PR_MISMATCH", "facts.pr != --pr")

    if facts.get("state") != "open":
        add("I6_PR_STATE", "PR state must be open")
    if facts.get("base_ref") != "main":
        add("I6_BASE_REF", "PR base_ref must be main")

    command_val = facts.get("command")
    if not isinstance(command_val, str) or not command_val.strip():
        add("I6_COMMAND", "facts.command must be a non-empty string")
    if _parse_ts(facts.get("timestamp")) is None:
        add("I6_TIMESTAMP", "facts.timestamp must be ISO-8601 UTC (Z)")

    collected_by = facts.get("collected_by")
    canonical_collector = None
    if isinstance(collected_by, str):
        canonical_collector, _ = writer_mod.resolve_identity(ctx, collected_by)
    if canonical_collector is None or canonical_collector != collected_by:
        add(
            "I6_COLLECTED_BY",
            "facts.collected_by must be a canonical identity (alias-only rejected)",
        )

    labels_raw = facts.get("labels")
    labels: set[str] = set()
    if not isinstance(labels_raw, list) or not all(
        isinstance(x, str) for x in labels_raw
    ):
        add("I6_LABELS", "facts.labels must be an array of strings")
    else:
        labels = set(labels_raw)
    changed_raw = facts.get("changed_files")
    changed: set[str] = set()
    if not isinstance(changed_raw, list) or not all(
        isinstance(x, str) for x in changed_raw
    ):
        add("I6_CHANGED_FILES", "facts.changed_files must be an array of strings")
    else:
        changed = set(changed_raw)

    ci_run = facts.get("ci_run")
    if not isinstance(ci_run, bool) and isinstance(ci_run, int):
        result["facts_ci_run"] = ci_run

    checks_val = facts.get("checks")
    checks_list: list[dict] = []
    if not isinstance(checks_val, list) or not checks_val:
        add("I6_CHECKS", "facts.checks must be a non-empty array")
    else:
        for i, entry in enumerate(checks_val):
            if not isinstance(entry, dict):
                add("I6_CHECKS", f"facts.checks[{i}] must be an object")
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                add("I6_CHECKS", f"facts.checks[{i}].name invalid")
                continue
            if not isinstance(entry.get("conclusion"), str) or not entry["conclusion"]:
                add("I6_CHECKS", f"facts.checks[{i}] ({name}) conclusion invalid")
            app = entry.get("app_id")
            if isinstance(app, bool) or not isinstance(app, int) or app <= 0:
                add("I6_APP_ID", f"facts.checks[{i}] ({name}) app_id missing/invalid")
            checks_list.append(entry)

    bp_raw = facts.get("branch_protection")
    bp_checks: list[dict] = []
    if not isinstance(bp_raw, dict) or not isinstance(
        bp_raw.get("required_checks"), list
    ):
        add(
            "I6_BRANCH_PROTECTION",
            "facts.branch_protection.required_checks must be an array",
        )
    else:
        for i, entry in enumerate(bp_raw["required_checks"]):
            ok_shape = (
                isinstance(entry, dict)
                and isinstance(entry.get("context"), str)
                and bool(entry.get("context"))
                and not isinstance(entry.get("app_id"), bool)
                and isinstance(entry.get("app_id"), int)
                and entry["app_id"] > 0
            )
            if not ok_shape:
                add(
                    "I6_BRANCH_PROTECTION",
                    f"facts.branch_protection.required_checks[{i}] invalid",
                )
                continue
            bp_checks.append(entry)
        bp_contexts = [entry["context"] for entry in bp_checks]
        if (
            len(required_checks) != len(set(required_checks))
            or len(bp_contexts) != len(set(bp_contexts))
            or set(required_checks) != set(bp_contexts)
        ):
            add(
                "I3_REQUIRED_CHECKS_MISMATCH",
                "config gates.G3.required_checks != branch protection snapshot "
                f"(missing_in_bp={sorted(set(required_checks) - set(bp_contexts))}, "
                f"extra_in_bp={sorted(set(bp_contexts) - set(required_checks))})",
            )

    expected_app = {entry["context"]: entry["app_id"] for entry in bp_checks}
    for name in required_checks:
        matches = [c for c in checks_list if c.get("name") == name]
        if not matches:
            add(
                "C4_REQUIRED_CHECK_MISSING",
                f"required check missing from facts: {name}",
            )
            continue
        if any(c.get("conclusion") != "success" for c in matches):
            add("C4_REQUIRED_CHECK_NOT_SUCCESS", f"required check not success: {name}")
        exp = expected_app.get(name)
        for entry in matches:
            app = entry.get("app_id")
            if (
                exp is not None
                and isinstance(app, int)
                and not isinstance(app, bool)
                and app != exp
            ):
                add(
                    "C4_REQUIRED_CHECK_APP_ID",
                    f"check {name}: app_id {app} != expected {exp}",
                )

    # C4 compensating control P4-3: PR Intent / Spec Check
    intent_checks = [c for c in checks_list if c.get("name") == G3_PR_INTENT_CHECK]
    if not intent_checks:
        add(
            "C4_PR_INTENT_CHECK_MISSING",
            f"facts.checks missing {G3_PR_INTENT_CHECK!r}",
        )
    else:
        for entry in intent_checks:
            if entry.get("conclusion") != "success":
                add(
                    "C4_PR_INTENT_CHECK_NOT_SUCCESS",
                    f"{G3_PR_INTENT_CHECK}: conclusion {entry.get('conclusion')!r} != success",
                )
            app = entry.get("app_id")
            if (
                isinstance(app, bool)
                or not isinstance(app, int)
                or app != G3_PR_INTENT_APP_ID
            ):
                add(
                    "C4_PR_INTENT_CHECK_APP_ID",
                    f"{G3_PR_INTENT_CHECK}: app_id {app!r} != {G3_PR_INTENT_APP_ID}",
                )

    # C4 compensating P4-2: forbidden veto label
    if G3_FORBIDDEN_LABEL in labels:
        add(
            "C4_VETO_LABEL_PRESENT",
            f"facts.labels contains forbidden label {G3_FORBIDDEN_LABEL!r} (no waiver)",
        )

    # ── C2 spec + plan structural contract ──────────────────────────────
    approved_spec_version = None
    spec_text = None
    spec_sha = None
    spec_path = intent_dir / "spec.md"
    if not spec_path.is_file():
        add("C5_SPEC_MISSING", "spec.md missing from intent dir")
        add("C2_SPEC_UNAVAILABLE", "spec.md unavailable — structural binding skipped")
    else:
        try:
            spec_bytes = spec_path.read_bytes()
            spec_text = spec_bytes.decode("utf-8")
            spec_sha = _sha256_bytes(spec_bytes)
            approved_spec_version = writer_mod.read_approved_spec_version(intent_dir)
            result["approved_spec_version"] = approved_spec_version
        except Exception as exc:
            spec_text = None
            spec_sha = None
            approved_spec_version = None
            add("C5_SPEC_MISSING", f"spec.md unreadable/invalid: {exc}")
            add("C2_SPEC_UNAVAILABLE", f"spec.md unavailable: {exc}")

    plan_path = intent_dir / "plan.md"
    plan_text = None
    try:
        resolved_plan = plan_path.resolve()
        resolved_plan.relative_to(intent_dir.resolve())
    except (ValueError, OSError):
        add("C2_PLAN_OUTSIDE", "plan.md resolves outside intent dir")
        resolved_plan = None
    if resolved_plan is not None:
        if not resolved_plan.is_file():
            add("C2_PLAN_MISSING", "plan.md missing from intent dir")
            add("C5_PLAN_MISSING", "plan.md missing from intent dir")
        else:
            try:
                plan_text = resolved_plan.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                add("C2_PLAN_UNREADABLE", f"plan.md unreadable: {exc}")
                plan_text = None

    if plan_text is not None:
        _parse_g3_plan(
            plan_text,
            intent_name=intent_name,
            approved_spec_version=approved_spec_version,
            spec_text=spec_text,
            spec_sha=spec_sha,
            add=add,
        )

    # ── C1 sequence: writer validate + cursor plan + last active G2 ─────
    val_proc = _writer_validate_intent(WRITER_PATH, config_path, intent_dir)
    if val_proc.returncode != 0:
        add(
            "C1_VALIDATE_ERROR",
            f"transitions/attempts validate failed (exit {val_proc.returncode}): "
            f"{_summarize_writer_output(val_proc)}",
        )
    else:
        val_out = _last_json_line(val_proc.stdout)
        if not isinstance(val_out, dict):
            add("C1_VALIDATE_ERROR", "cannot parse writer validate output")
        else:
            if val_out.get("legacy"):
                add("C1_VALIDATE_ERROR", "legacy transitions.jsonl cannot be automated")
            cursor = val_out.get("cursor")
            active = (
                val_out.get("active") if isinstance(val_out.get("active"), list) else []
            )
            if cursor != "plan":
                add("C1_CURSOR_NOT_PLAN", f"cursor is {cursor!r}, expected 'plan'")
            if (
                not active
                or not isinstance(active[-1], dict)
                or active[-1].get("gate") != "G2"
            ):
                add("C1_G2_REQUIRED", "last active gate is not G2 pass")

    # ── C3 checker records (Product + CTO) ──────────────────────────────
    def _load_checker_record(
        slot: str,
        arg,
        pattern: str,
        slot_role: str,
        *,
        missing_code: str,
        ambiguous_code: str,
        invalid_code: str,
    ) -> dict:
        path, rel, status = _find_record(intent_dir, arg, pattern)
        if arg is not None:
            selected = rel if status == "ok" else None
            extra_code = f"C3_{slot.upper()}_RECORD_EXTRA"
            for p in sorted(intent_dir.glob(pattern)):
                r = p.relative_to(intent_dir).as_posix()
                if r != selected:
                    add(
                        extra_code,
                        f"{slot} record {r} exists in intent dir but is omitted by override",
                    )
        if status != "ok":
            code = {
                "missing": missing_code,
                "ambiguous": ambiguous_code,
                "outside": invalid_code,
            }.get(status, invalid_code)
            add(code, f"{slot} record: {status}")
            return {"rel": rel, "ptr": None, "rec": None, "verifier_id": None}
        ptr = {"path": rel, "sha256": _sha256_file(path)}
        rec = _try_load_json(path)
        if not isinstance(rec, dict):
            add(invalid_code, f"{slot} record unreadable or not an object")
            rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, path)
            if vp.returncode != 0:
                add(
                    invalid_code,
                    f"{slot} record review-record v1 invalid: {_summarize_writer_output(vp)}",
                )
        return {
            "rel": rel,
            "ptr": ptr,
            "rec": rec,
            "verifier_id": None,
            "slot_role": slot_role,
        }

    product_data = _load_checker_record(
        "product",
        product_record_arg,
        "records/g3-product*.json",
        G3_PRODUCT_SLOT_ROLE,
        missing_code="C3_PRODUCT_RECORD_MISSING",
        ambiguous_code="C3_PRODUCT_RECORD_AMBIGUOUS",
        invalid_code="C3_PRODUCT_RECORD_INVALID",
    )
    cto_data = _load_checker_record(
        "cto",
        cto_record_arg,
        "records/g3-cto*.json",
        G3_CTO_SLOT_ROLE,
        missing_code="C3_CTO_RECORD_MISSING",
        ambiguous_code="C3_CTO_RECORD_AMBIGUOUS",
        invalid_code="C3_CTO_RECORD_INVALID",
    )
    result["product"] = product_data
    result["cto"] = cto_data

    for slot, data, slot_role, role_code in (
        ("product", product_data, G3_PRODUCT_SLOT_ROLE, "C3_PRODUCT_ROLE"),
        ("cto", cto_data, G3_CTO_SLOT_ROLE, "C3_CTO_ROLE"),
    ):
        rec = data.get("rec")
        if not isinstance(rec, dict):
            continue
        arts = rec.get("artifacts")
        if isinstance(arts, list):
            for j, art in enumerate(arts):
                if isinstance(art, dict) and isinstance(art.get("path"), str):
                    if _is_mutable_audit_path(art["path"], intent_dir):
                        add(
                            "C7_AUDIT_LOG_ARTIFACT",
                            f"{slot} record artifacts[{j}] points at mutable audit log: {art['path']}",
                        )
        (
            raw_maker,
            canon_maker,
            maker_role,
            reg_maker_role,
        ) = _resolve_party_parts(rec.get("maker"), ctx, writer_mod)
        (
            raw_verifier,
            canon_verifier,
            verifier_role,
            reg_verifier_role,
        ) = _resolve_party_parts(rec.get("verifier"), ctx, writer_mod)
        data["verifier_id"] = canon_verifier
        data["maker_id"] = canon_maker
        if canon_maker is None:
            add("M4_IDENTITY", f"{slot} record maker.id unknown")
        else:
            if canon_maker != raw_maker:
                add("M4_IDENTITY", f"{slot} record maker.id must be canonical")
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", f"{slot} record maker.role != registry role")
            if maker_role != G3_ACTOR_ROLE or reg_maker_role != G3_ACTOR_ROLE:
                add(
                    "C3_MAKER_ROLE",
                    f"{slot} record maker role {maker_role!r} must be '{G3_ACTOR_ROLE}' (author)",
                )
        if (
            canon_verifier is None
            or canon_verifier != raw_verifier
            or verifier_role != reg_verifier_role
            or verifier_role != slot_role
            or reg_verifier_role != slot_role
            or verifier_role not in checker_roles
        ):
            add(
                role_code,
                f"{slot} record verifier must be canonical '{slot_role}' identity in checker_roles[G3] "
                f"(got id={raw_verifier!r} role={verifier_role!r})",
            )
            if canon_verifier is None:
                add("M4_IDENTITY", f"{slot} record verifier.id unknown")
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add(
                "C3_SELF_APPROVAL",
                f"{slot} record verifier.id == maker.id (self-approval)",
            )
            add(
                "C7_SELF_APPROVAL",
                f"{slot} record verifier.id == maker.id (self-approval)",
            )
        if rec.get("verdict") != "pass":
            add(
                "C3_VERDICT_NOT_PASS",
                f"{slot} record verdict must be 'pass' (got {rec.get('verdict')!r})",
            )
        fnd = rec.get("findings")
        if (
            not isinstance(fnd, dict)
            or isinstance(fnd.get("blocking"), bool)
            or not isinstance(fnd.get("blocking"), int)
            or fnd.get("blocking") != 0
        ):
            add("C3_BLOCKING_FINDINGS", f"{slot} record findings.blocking must be 0")
        if rec.get("intent") != intent_name:
            add("C3_RECORD_BINDING", f"{slot} record intent != intent dir name")
        if rec.get("gate") != "G3":
            add("C3_RECORD_BINDING", f"{slot} record gate != G3")
        if rec.get("head_sha") != head_arg:
            add("C3_RECORD_BINDING", f"{slot} record head_sha != --head")
        if (
            approved_spec_version is not None
            and rec.get("spec_version") != approved_spec_version
        ):
            add(
                "C3_RECORD_BINDING",
                f"{slot} record spec_version != approved spec version",
            )

    # ── C7 transition contract checks ───────────────────────────────────
    actor_canon, actor_reg_role = writer_mod.resolve_identity(ctx, G3_ACTOR_ID)
    if (
        actor_canon != G3_ACTOR_ID
        or actor_reg_role != G3_ACTOR_ROLE
        or G3_ACTOR_ROLE not in maker_roles
    ):
        add(
            "C7_ACTOR_INVALID",
            f"actor must be canonical {G3_ACTOR_ID}/{G3_ACTOR_ROLE} in maker_roles[G3]={maker_roles}",
        )
    product_ptr = product_data.get("ptr")
    cto_ptr = cto_data.get("ptr")
    product_rec = product_data.get("rec")
    cto_rec = cto_data.get("rec")
    if not isinstance(product_rec, dict) or product_ptr is None:
        add(
            "C7_CHECKER_PRODUCT_MISSING",
            "G3 transition requires a Product checker record",
        )
    if not isinstance(cto_rec, dict) or cto_ptr is None:
        add("C7_CHECKER_CTO_MISSING", "G3 transition requires a CTO checker record")
    product_vid = product_data.get("verifier_id")
    cto_vid = cto_data.get("verifier_id")
    if (
        isinstance(product_vid, str)
        and isinstance(cto_vid, str)
        and product_vid == cto_vid
    ):
        add(
            "C7_CHECKER_IDS_NOT_DISTINCT",
            "product and cto checker verifier ids must be distinct",
        )
    checker_ids = [x for x in (product_vid, cto_vid) if isinstance(x, str)]
    if G3_ACTOR_ID in checker_ids or (
        isinstance(actor_canon, str) and actor_canon in checker_ids
    ):
        add(
            "C7_SELF_APPROVAL",
            "actor.id appears in checker ids (maker != checker)",
        )

    # ── C5 evidence bundle (SHA256SUMS + required_evidence tokens) ──────
    sums_path = intent_dir / "SHA256SUMS.txt"
    sums_map: dict[str, str] = {}
    if not sums_path.is_file():
        add("C5_SHA256SUMS_MISSING", "SHA256SUMS.txt missing from intent dir")
    else:
        try:
            sums_text = sums_path.read_text(encoding="utf-8")
        except OSError as exc:
            add("C5_SHA256SUMS_MALFORMED", f"SHA256SUMS unreadable: {exc}")
            sums_text = ""
        for lineno, raw_line in enumerate(sums_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            m = SUM_LINE_RE.match(line)
            if not m:
                add(
                    "C5_SHA256SUMS_MALFORMED",
                    f"SHA256SUMS line {lineno} malformed",
                )
                continue
            declared_sha, rel_path = m.group(1), m.group(2)
            p = Path(rel_path)
            if p.is_absolute() or ".." in p.parts:
                add(
                    "C5_PATH_TRAVERSAL",
                    f"SHA256SUMS line {lineno}: path must be relative without '..'",
                )
                continue
            try:
                resolved = (intent_dir / p).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C5_PATH_OUTSIDE_ROOT",
                    f"SHA256SUMS line {lineno}: resolves outside intent dir",
                )
                continue
            norm = p.as_posix()
            if not resolved.is_file():
                add(
                    "C5_EVIDENCE_MISSING",
                    f"SHA256SUMS line {lineno}: file missing: {rel_path}",
                )
                continue
            sums_map[norm] = declared_sha
            if _sha256_file(resolved) != declared_sha:
                add(
                    "C5_SHA256_MISMATCH",
                    f"SHA256SUMS line {lineno}: sha256 mismatch: {rel_path}",
                )

    def _token_rels(token: str) -> list[str]:
        if token in ("spec.md", "plan.md", "SHA256SUMS.txt"):
            return [token]
        if token == "product_record":
            rel = product_data.get("rel")
            return [rel] if isinstance(rel, str) and rel else []
        if token == "cto_record":
            rel = cto_data.get("rel")
            return [rel] if isinstance(rel, str) and rel else []
        if token in ("g3_facts", "pr_commit_ref"):
            return [facts_rel]
        return []

    for token in required_evidence:
        if token == "SHA256SUMS.txt":
            continue
        rels = _token_rels(token)
        if not rels:
            add("C5_EVIDENCE_MISSING", f"required evidence missing: {token}")
            continue
        for rel in rels:
            rp = Path(rel)
            if rp.is_absolute() or ".." in rp.parts:
                add(
                    "C5_PATH_TRAVERSAL",
                    f"required evidence path unsafe: {token} ({rel})",
                )
                continue
            try:
                resolved = (intent_dir / rp).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C5_PATH_OUTSIDE_ROOT",
                    f"required evidence escapes intent dir: {token} ({rel})",
                )
                continue
            if not resolved.is_file():
                add(
                    "C5_EVIDENCE_MISSING",
                    f"required evidence file missing: {token} ({rel})",
                )
                continue
            if rp.as_posix() not in sums_map:
                add(
                    "C5_NOT_IN_SHA256SUMS",
                    f"required evidence not in SHA256SUMS: {token} ({rel})",
                )

    # ── C9 attempts log: prior_attempts + next attempt id ────────────────
    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    if attempts_path.is_file():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            add("C9_ATTEMPTS_LOG_CORRUPT", f"attempts log unreadable: {exc}")
            attempts_bytes = None
        if attempts_bytes is not None:
            result["attempts_log_sha256"] = _sha256_bytes(attempts_bytes)
            next_n = 1
            for raw in attempts_bytes.split(b"\n"):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    add(
                        "C9_ATTEMPTS_LOG_CORRUPT",
                        "attempts log contains invalid JSON line",
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                aid = obj.get("attempt_id")
                m = ATTEMPT_ID_RE.match(aid) if isinstance(aid, str) else None
                if m and m.group(1) == intent_name and m.group(2) == "G3":
                    next_n = max(next_n, int(m.group(3)) + 1)
                if obj.get("intent") == intent_name and obj.get("gate") == "G3":
                    result["prior_attempts"].append(
                        {"attempt_id": aid, "entry_sha256": _sha256_bytes(raw)}
                    )
            result["next_attempt_id"] = f"{intent_name}-G3-{next_n}"

    return result


# ── commands ────────────────────────────────────────────────────────────


def _print_findings(findings: list[dict]) -> None:
    for f in findings[:30]:
        print(f"❌ {f['code']}: {f['detail']}", file=sys.stderr)


def _writer_call(
    writer_path: Path,
    config_path: Path,
    sub: str,
    intent_dir: Path,
    entry: dict,
    *,
    now: str | None = None,
):
    args = [
        sys.executable,
        str(writer_path),
        "--config",
        str(config_path),
        sub,
        "--intent-dir",
        str(intent_dir),
        "--entry",
        "-",
    ]
    if now is not None and sub == "append":
        args += ["--now", now]
    try:
        return subprocess.run(
            args,
            input=json.dumps(entry, ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ConfigError(f"writer {sub} failed to run: {exc}")


def cmd_g5(args) -> int:
    if not isinstance(args.head, str) or not HEAD_SHA_RE.match(args.head):
        raise ConfigError("--head must be a 40-hex lowercase commit sha")
    if args.pr is not None and args.pr <= 0:
        raise ConfigError("--pr must be a positive integer")
    if args.apply and args.dry_run:
        raise ConfigError("use either --apply or --dry-run, not both")

    config_path = Path(args.config)
    raw_cfg, ctx, writer_mod = _load_gate_context(config_path)
    gates = ctx["gates"]
    g5cfg = gates.get("G5")
    if not isinstance(g5cfg, dict):
        raise ConfigError("config: gates.G5 must be an object")
    if g5cfg.get("enabled") is not True:
        raise ConfigError(
            "gates.G5.enabled is not true — gate is disabled (fail-closed)"
        )
    required_checks = g5cfg.get("required_checks")
    if (
        not isinstance(required_checks, list)
        or not required_checks
        or not all(isinstance(x, str) and x for x in required_checks)
    ):
        raise ConfigError(
            "config: gates.G5.required_checks must be a non-empty string array"
        )
    required_evidence = g5cfg.get("required_evidence")
    if (
        not isinstance(required_evidence, list)
        or not required_evidence
        or not all(
            isinstance(x, str) and x in ALLOWED_EVIDENCE_TOKENS
            for x in required_evidence
        )
    ):
        raise ConfigError("config: gates.G5.required_evidence invalid")
    roles = ctx["gate_roles"].get("G5")
    if not isinstance(roles, dict):
        raise ConfigError("config: gate_roles.G5 missing")
    maker_roles = roles.get("maker_roles")
    checker_roles = roles.get("checker_roles")
    if (
        not isinstance(maker_roles, list)
        or not maker_roles
        or not isinstance(checker_roles, list)
        or not checker_roles
    ):
        raise ConfigError("config: gate_roles.G5 maker_roles/checker_roles invalid")

    canonical_invoked_by, _ = writer_mod.resolve_identity(ctx, args.invoked_by)
    if canonical_invoked_by is None:
        raise ConfigError(f"unknown --invoked-by identity: {args.invoked_by!r}")

    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    intent_dir = intent_dir.resolve()
    intent_name = intent_dir.name

    facts_path = Path(args.facts)
    try:
        facts_resolved = facts_path.resolve()
    except OSError as exc:
        raise ConfigError(f"facts path invalid: {exc}")
    if not facts_resolved.is_file():
        raise ConfigError(f"facts file not found: {facts_path}")
    try:
        facts_rel = facts_resolved.relative_to(intent_dir).as_posix()
    except ValueError:
        raise ConfigError(
            "facts file must be inside the intent dir (automation/g5-facts-*.json)"
        )
    facts = _load_json(facts_resolved, "facts")
    if not isinstance(facts, dict):
        raise ConfigError("facts must be a JSON object")
    facts_sha = _sha256_file(facts_resolved)

    repo_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        raise ConfigError(f"--repo-root not found: {repo_root}")
    if _git(repo_root, "rev-parse", "--git-dir").returncode != 0:
        raise ConfigError(f"--repo-root is not a git repository: {repo_root}")
    locked_manifest = repo_root / "tests" / "locked-tests.txt"
    if not locked_manifest.is_file():
        raise ConfigError(f"locked-tests manifest missing: {locked_manifest}")
    locked_mod = _load_module("validate_locked_diff", LOCKED_DIFF_PATH)

    eval_date = _evaluation_date(args)

    waiver_input = None
    if args.waiver:
        waiver_input = _load_json(Path(args.waiver), "waiver")
    elif facts.get("waiver") is not None:
        waiver_input = facts.get("waiver")

    now_dt = _now_utc()
    ts_str = _fmt_ts(now_dt)
    stamp = now_dt.strftime("%Y-%m-%dT%H%M%SZ")
    assessment_rel = _unique_assessment_rel(intent_dir, stamp)
    mode = "apply" if args.apply else "dry_run"

    assessed = _assess_g5(
        intent_dir=intent_dir,
        intent_name=intent_name,
        facts=facts,
        facts_rel=facts_rel,
        facts_sha=facts_sha,
        head_arg=args.head,
        pr_arg=args.pr,
        ctx=ctx,
        writer_mod=writer_mod,
        config_path=config_path,
        required_checks=required_checks,
        required_evidence=required_evidence,
        maker_roles=maker_roles,
        checker_roles=checker_roles,
        repo_root=repo_root,
        locked_mod=locked_mod,
        locked_manifest=locked_manifest,
        eval_date=eval_date,
        qa_record_arg=args.qa_record,
        security_record_arg=args.security_record,
        waiver_input=waiver_input,
        assessment_rel=assessment_rel,
    )

    findings = assessed["findings"]
    passed = not findings
    gate_sha = _sha256_file(GATE_PATH)
    automation_block = {
        "name": GATE_NAME,
        "version": GATE_VERSION,
        "script_sha256": gate_sha,
        "invoked_by": canonical_invoked_by,
    }

    out = {
        "ok": passed,
        "result": "pass" if passed else "blocked",
        "exit_code": 0 if passed else 1,
        "gate": "G5",
        "intent": intent_name,
        "mode": mode,
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "prior_attempts": assessed["prior_attempts"],
        "records": {
            "qa_verdict": assessed["qa"]["ptr"] if assessed["qa"] else None,
            "security_record": assessed["sec"]["ptr"] if assessed["sec"] else None,
        },
    }

    if mode == "dry_run":
        print(json.dumps(out, ensure_ascii=False))
        if not passed:
            _print_findings(findings)
        return 0 if passed else 1

    # --apply: write assessment report first (both pass and blocked)
    assessment_obj = {
        "schema_version": 1,
        "gate": "G5",
        "intent": intent_name,
        "evaluated_at": ts_str,
        "mode": mode,
        "result": "pass" if passed else "blocked",
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "records": out["records"],
        "red_green": assessed["red_green"],
        "prior_attempts": assessed["prior_attempts"],
        "automation": automation_block,
        "approval": assessed["waiver"],
    }
    assessment_path = intent_dir / assessment_rel
    try:
        assessment_path.parent.mkdir(parents=True, exist_ok=True)
        assessment_bytes = (
            json.dumps(assessment_obj, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        assessment_path.write_bytes(assessment_bytes)
    except OSError as exc:
        raise ConfigError(f"cannot write assessment report: {exc}")
    assessment_ptr = {
        "path": assessment_rel,
        "sha256": _sha256_bytes(assessment_bytes),
    }
    out["assessment_report"] = assessment_ptr

    if passed:
        qa_rec = assessed["qa"]["rec"]
        maker = qa_rec["maker"]
        verifier = qa_rec["verifier"]
        qa_ptr = assessed["qa"]["ptr"]
        sec_ptr = assessed["sec"]["ptr"]
        facts_ptr = {"path": facts_rel, "sha256": facts_sha}
        artifacts = [assessment_ptr, qa_ptr, sec_ptr, facts_ptr]
        for log_block in (qa_rec.get("red"), qa_rec.get("green")):
            if isinstance(log_block, dict) and isinstance(log_block.get("log"), dict):
                lp = log_block["log"]
                if isinstance(lp.get("path"), str) and isinstance(
                    lp.get("sha256"), str
                ):
                    artifacts.append({"path": lp["path"], "sha256": lp["sha256"]})
        entry = {
            "schema_version": 1,
            "ts": ts_str,
            "recorded_at": ts_str,
            "intent": intent_name,
            "gate": "G5",
            "from": "test",
            "to": "review",
            "verdict": "pass",
            "actor": {
                "id": maker["id"],
                "role": maker["role"],
                "record": qa_ptr,
            },
            "checker": [
                {
                    "id": verifier["id"],
                    "role": verifier["role"],
                    "record": qa_ptr,
                }
            ],
            "security_record": sec_ptr,
            "artifacts": artifacts,
            "refs": {
                "pr": assessed["facts_pr"],
                "head": args.head,
                "ci_run": assessed["facts_ci_run"],
            },
            "approval": assessed["waiver"],
            "automation": {
                **automation_block,
                "attempts_log_sha256": assessed["attempts_log_sha256"],
            },
            "recorded_by": "writer",
            "prior_attempts": assessed["prior_attempts"],
            "supersedes": None,
            "note": "automated by sdlc-gate-g5 (N=1)",
        }
        proc = _writer_call(
            WRITER_PATH,
            config_path,
            "append",
            intent_dir,
            entry,
            now=args.now,
        )
        if proc.returncode != 0:
            raise ConfigError(
                f"writer append failed (exit {proc.returncode}): "
                f"{_summarize_writer_output(proc)}"
            )
        wout = _last_json_line(proc.stdout)
        if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
            out["entry_sha256"] = wout["entry_sha256"]
        print(json.dumps(out, ensure_ascii=False))
        return 0

    # blocked --apply: M1 forced attempt append (fail-closed)
    attempt_entry = {
        "schema_version": 1,
        "attempt_id": assessed["next_attempt_id"],
        "ts": ts_str,
        "recorded_at": ts_str,
        "intent": intent_name,
        "gate": "G5",
        "from": "test",
        "to": "review",
        "verdict": "blocked",
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "assessment_report": assessment_ptr,
        "automation": automation_block,
        "actor": {
            "id": "engineering-changful",
            "role": "engineering",
            "record": None,
        },
        "checker": [
            {
                "id": "qa",
                "role": "qa",
                "record": assessed["qa"]["ptr"] if assessed["qa"] else None,
            }
        ],
        "artifacts": [
            assessment_ptr,
            {"path": facts_rel, "sha256": facts_sha},
        ],
    }
    proc = _writer_call(
        WRITER_PATH, config_path, "append-attempt", intent_dir, attempt_entry
    )
    if proc.returncode != 0:
        raise ConfigError(
            f"forced attempt write failed (exit {proc.returncode}): "
            f"{_summarize_writer_output(proc)}"
        )
    wout = _last_json_line(proc.stdout)
    out["attempt_id"] = attempt_entry["attempt_id"]
    if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
        out["attempt_sha256"] = wout["entry_sha256"]
    print(json.dumps(out, ensure_ascii=False))
    _print_findings(findings)
    return 1


# ── CLI ─────────────────────────────────────────────────────────────────


def cmd_g4(args) -> int:
    if not isinstance(args.head, str) or not HEAD_SHA_RE.match(args.head):
        raise ConfigError("--head must be a 40-hex lowercase commit sha")
    if args.pr is not None and args.pr <= 0:
        raise ConfigError("--pr must be a positive integer")
    if args.apply and args.dry_run:
        raise ConfigError("use either --apply or --dry-run, not both")

    config_path = Path(args.config)
    raw_cfg, ctx, writer_mod = _load_gate_context(config_path)
    gates = ctx["gates"]
    g4cfg = gates.get("G4")
    if not isinstance(g4cfg, dict):
        raise ConfigError("config: gates.G4 must be an object")
    if g4cfg.get("enabled") is not True:
        raise ConfigError(
            "gates.G4.enabled is not true — gate is disabled (fail-closed)"
        )
    required_evidence = g4cfg.get("required_evidence")
    if (
        not isinstance(required_evidence, list)
        or not required_evidence
        or not all(
            isinstance(x, str) and x in ALLOWED_EVIDENCE_TOKENS
            for x in required_evidence
        )
    ):
        raise ConfigError("config: gates.G4.required_evidence invalid")
    roles = ctx["gate_roles"].get("G4")
    if not isinstance(roles, dict):
        raise ConfigError("config: gate_roles.G4 missing")
    maker_roles = roles.get("maker_roles")
    checker_roles = roles.get("checker_roles")
    if (
        not isinstance(maker_roles, list)
        or not maker_roles
        or not isinstance(checker_roles, list)
        or not checker_roles
    ):
        raise ConfigError("config: gate_roles.G4 maker_roles/checker_roles invalid")

    canonical_invoked_by, _ = writer_mod.resolve_identity(ctx, args.invoked_by)
    if canonical_invoked_by is None:
        raise ConfigError(f"unknown --invoked-by identity: {args.invoked_by!r}")

    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    intent_dir = intent_dir.resolve()
    intent_name = intent_dir.name

    facts_path = Path(args.facts)
    try:
        facts_resolved = facts_path.resolve()
    except OSError as exc:
        raise ConfigError(f"facts path invalid: {exc}")
    if not facts_resolved.is_file():
        raise ConfigError(f"facts file not found: {facts_path}")
    try:
        facts_rel = facts_resolved.relative_to(intent_dir).as_posix()
    except ValueError:
        raise ConfigError(
            "facts file must be inside the intent dir (automation/g4-facts-*.json)"
        )
    facts = _load_json(facts_resolved, "facts")
    if not isinstance(facts, dict):
        raise ConfigError("facts must be a JSON object")
    facts_sha = _sha256_file(facts_resolved)

    repo_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        raise ConfigError(f"--repo-root not found: {repo_root}")
    if _git(repo_root, "rev-parse", "--git-dir").returncode != 0:
        raise ConfigError(f"--repo-root is not a git repository: {repo_root}")

    if getattr(args, "now", None) is not None:
        _evaluation_date(args)

    now_dt = _now_utc()
    ts_str = _fmt_ts(now_dt)
    stamp = now_dt.strftime("%Y-%m-%dT%H%M%SZ")
    assessment_rel = _unique_assessment_rel(intent_dir, stamp, prefix="g4-assessment")
    mode = "apply" if args.apply else "dry_run"

    assessed = _assess_g4(
        intent_dir=intent_dir,
        intent_name=intent_name,
        facts=facts,
        facts_rel=facts_rel,
        facts_sha=facts_sha,
        head_arg=args.head,
        pr_arg=args.pr,
        ctx=ctx,
        writer_mod=writer_mod,
        config_path=config_path,
        required_evidence=required_evidence,
        maker_roles=maker_roles,
        checker_roles=checker_roles,
        repo_root=repo_root,
        qa_record_arg=args.qa_record,
        assessment_rel=assessment_rel,
    )

    findings = assessed["findings"]
    passed = not findings
    gate_sha = _sha256_file(GATE_PATH)
    automation_block = {
        "name": G4_GATE_NAME,
        "version": GATE_VERSION,
        "script_sha256": gate_sha,
        "invoked_by": canonical_invoked_by,
    }

    out = {
        "ok": passed,
        "result": "pass" if passed else "blocked",
        "exit_code": 0 if passed else 1,
        "gate": "G4",
        "intent": intent_name,
        "mode": mode,
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "prior_attempts": assessed["prior_attempts"],
        "records": {
            "qa_accept": assessed["qa"]["ptr"] if assessed["qa"] else None,
        },
    }

    if mode == "dry_run":
        print(json.dumps(out, ensure_ascii=False))
        if not passed:
            _print_findings(findings)
        return 0 if passed else 1

    # --apply: write assessment report first (both pass and blocked)
    assessment_obj = {
        "schema_version": 1,
        "gate": "G4",
        "intent": intent_name,
        "evaluated_at": ts_str,
        "mode": mode,
        "result": "pass" if passed else "blocked",
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "records": out["records"],
        "scope": assessed["scope"],
        "self_test": assessed["self_test"],
        "secret_scan": assessed["secret_scan"],
        "prior_attempts": assessed["prior_attempts"],
        "automation": automation_block,
    }
    assessment_path = intent_dir / assessment_rel
    try:
        assessment_path.parent.mkdir(parents=True, exist_ok=True)
        assessment_bytes = (
            json.dumps(assessment_obj, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        assessment_path.write_bytes(assessment_bytes)
    except OSError as exc:
        raise ConfigError(f"cannot write assessment report: {exc}")
    assessment_ptr = {
        "path": assessment_rel,
        "sha256": _sha256_bytes(assessment_bytes),
    }
    out["assessment_report"] = assessment_ptr

    if passed:
        qa_rec = assessed["qa"]["rec"]
        maker = qa_rec["maker"]
        verifier = qa_rec["verifier"]
        qa_ptr = assessed["qa"]["ptr"]
        facts_ptr = {"path": facts_rel, "sha256": facts_sha}
        artifacts = [assessment_ptr, qa_ptr, facts_ptr]
        for block in (qa_rec.get("self_test"), qa_rec.get("secret_scan")):
            if isinstance(block, dict) and isinstance(block.get("log"), dict):
                lp = block["log"]
                if isinstance(lp.get("path"), str) and isinstance(
                    lp.get("sha256"), str
                ):
                    artifacts.append({"path": lp["path"], "sha256": lp["sha256"]})
        entry = {
            "schema_version": 1,
            "ts": ts_str,
            "recorded_at": ts_str,
            "intent": intent_name,
            "gate": "G4",
            "from": "build",
            "to": "test",
            "verdict": "pass",
            "actor": {
                "id": maker["id"],
                "role": maker["role"],
                "record": qa_ptr,
            },
            "checker": [
                {
                    "id": verifier["id"],
                    "role": verifier["role"],
                    "record": qa_ptr,
                }
            ],
            "security_record": None,
            "artifacts": artifacts,
            "refs": {
                "pr": assessed["facts_pr"],
                "head": args.head,
                "ci_run": assessed["facts_ci_run"],
            },
            "approval": None,
            "automation": {
                **automation_block,
                "attempts_log_sha256": assessed["attempts_log_sha256"],
            },
            "recorded_by": "writer",
            "prior_attempts": assessed["prior_attempts"],
            "supersedes": None,
            "note": "automated by sdlc-gate-g4 (N=2)",
        }
        proc = _writer_call(
            WRITER_PATH, config_path, "append", intent_dir, entry, now=args.now
        )
        if proc.returncode != 0:
            raise ConfigError(
                f"writer append failed (exit {proc.returncode}): "
                f"{_summarize_writer_output(proc)}"
            )
        wout = _last_json_line(proc.stdout)
        if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
            out["entry_sha256"] = wout["entry_sha256"]
        print(json.dumps(out, ensure_ascii=False))
        return 0

    # blocked --apply: M1 forced attempt append (fail-closed)
    attempt_entry = {
        "schema_version": 1,
        "attempt_id": assessed["next_attempt_id"],
        "ts": ts_str,
        "recorded_at": ts_str,
        "intent": intent_name,
        "gate": "G4",
        "from": "build",
        "to": "test",
        "verdict": "blocked",
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "assessment_report": assessment_ptr,
        "automation": automation_block,
        "actor": {
            "id": "engineering-changful",
            "role": "engineering",
            "record": None,
        },
        "checker": [
            {
                "id": "qa",
                "role": "qa",
                "record": assessed["qa"]["ptr"]
                if assessed["qa"] and assessed["qa"].get("ptr")
                else None,
            }
        ],
        "artifacts": [
            assessment_ptr,
            {"path": facts_rel, "sha256": facts_sha},
        ],
    }
    proc = _writer_call(
        WRITER_PATH, config_path, "append-attempt", intent_dir, attempt_entry
    )
    if proc.returncode != 0:
        raise ConfigError(
            f"forced attempt write failed (exit {proc.returncode}): "
            f"{_summarize_writer_output(proc)}"
        )
    wout = _last_json_line(proc.stdout)
    out["attempt_id"] = attempt_entry["attempt_id"]
    if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
        out["attempt_sha256"] = wout["entry_sha256"]
    print(json.dumps(out, ensure_ascii=False))
    _print_findings(findings)
    return 1


def cmd_g6(args) -> int:
    if not isinstance(args.head, str) or not HEAD_SHA_RE.match(args.head):
        raise ConfigError("--head must be a 40-hex lowercase commit sha")
    if args.pr is not None and args.pr <= 0:
        raise ConfigError("--pr must be a positive integer")
    if args.apply and args.dry_run:
        raise ConfigError("use either --apply or --dry-run, not both")

    config_path = Path(args.config)
    raw_cfg, ctx, writer_mod = _load_gate_context(config_path)
    gates = ctx["gates"]
    g6cfg = gates.get("G6")
    if not isinstance(g6cfg, dict):
        raise ConfigError("config: gates.G6 must be an object")
    if g6cfg.get("enabled") is not True:
        raise ConfigError(
            "gates.G6.enabled is not true — gate is disabled (fail-closed)"
        )
    min_reviewers = g6cfg.get("min_reviewers", 1)
    if (
        isinstance(min_reviewers, bool)
        or not isinstance(min_reviewers, int)
        or min_reviewers < 1
    ):
        raise ConfigError("config: gates.G6.min_reviewers must be an integer >= 1")
    required_checks = g6cfg.get("required_checks")
    if (
        not isinstance(required_checks, list)
        or not required_checks
        or not all(isinstance(x, str) and x.strip() for x in required_checks)
        or len(required_checks) != len(set(required_checks))
    ):
        raise ConfigError(
            "config: gates.G6.required_checks must be a non-empty unique string array"
        )
    required_evidence = g6cfg.get("required_evidence")
    if (
        not isinstance(required_evidence, list)
        or not required_evidence
        or not all(
            isinstance(x, str) and x in ALLOWED_EVIDENCE_TOKENS
            for x in required_evidence
        )
    ):
        raise ConfigError("config: gates.G6.required_evidence invalid")
    roles = ctx["gate_roles"].get("G6")
    if not isinstance(roles, dict):
        raise ConfigError("config: gate_roles.G6 missing")
    maker_roles = roles.get("maker_roles")
    checker_roles = roles.get("checker_roles")
    if (
        not isinstance(maker_roles, list)
        or not maker_roles
        or not isinstance(checker_roles, list)
        or not checker_roles
    ):
        raise ConfigError("config: gate_roles.G6 maker_roles/checker_roles invalid")

    canonical_invoked_by, _ = writer_mod.resolve_identity(ctx, args.invoked_by)
    if canonical_invoked_by is None:
        raise ConfigError(f"unknown --invoked-by identity: {args.invoked_by!r}")

    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    intent_dir = intent_dir.resolve()
    intent_name = intent_dir.name

    facts_path = Path(args.facts)
    try:
        facts_resolved = facts_path.resolve()
    except OSError as exc:
        raise ConfigError(f"facts path invalid: {exc}")
    if not facts_resolved.is_file():
        raise ConfigError(f"facts file not found: {facts_path}")
    try:
        facts_rel = facts_resolved.relative_to(intent_dir).as_posix()
    except ValueError:
        raise ConfigError(
            "facts file must be inside the intent dir (automation/g6-facts-*.json)"
        )
    facts = _load_json(facts_resolved, "facts")
    if not isinstance(facts, dict):
        raise ConfigError("facts must be a JSON object")
    facts_sha = _sha256_file(facts_resolved)

    repo_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        raise ConfigError(f"--repo-root not found: {repo_root}")
    if _git(repo_root, "rev-parse", "--git-dir").returncode != 0:
        raise ConfigError(f"--repo-root is not a git repository: {repo_root}")

    eval_date = _evaluation_date(args)

    waiver_input = None
    if args.waiver:
        waiver_input = _load_json(Path(args.waiver), "waiver")
    elif facts.get("waiver") is not None:
        waiver_input = facts.get("waiver")

    now_dt = _now_utc()
    ts_str = _fmt_ts(now_dt)
    stamp = now_dt.strftime("%Y-%m-%dT%H%M%SZ")
    assessment_rel = _unique_assessment_rel(intent_dir, stamp, prefix="g6-assessment")
    mode = "apply" if args.apply else "dry_run"

    assessed = _assess_g6(
        intent_dir=intent_dir,
        intent_name=intent_name,
        facts=facts,
        facts_rel=facts_rel,
        facts_sha=facts_sha,
        head_arg=args.head,
        pr_arg=args.pr,
        ctx=ctx,
        writer_mod=writer_mod,
        config_path=config_path,
        required_checks=required_checks,
        required_evidence=required_evidence,
        min_reviewers=min_reviewers,
        maker_roles=maker_roles,
        checker_roles=checker_roles,
        repo_root=repo_root,
        reviewer_record_args=args.reviewer_record,
        security_record_arg=args.security_record,
        waiver_input=waiver_input,
        eval_date=eval_date,
        assessment_rel=assessment_rel,
    )

    findings = assessed["findings"]
    passed = not findings
    gate_sha = _sha256_file(GATE_PATH)
    automation_block = {
        "name": G6_GATE_NAME,
        "version": GATE_VERSION,
        "script_sha256": gate_sha,
        "invoked_by": canonical_invoked_by,
    }

    out = {
        "ok": passed,
        "result": "pass" if passed else "blocked",
        "exit_code": 0 if passed else 1,
        "gate": "G6",
        "intent": intent_name,
        "mode": mode,
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "prior_attempts": assessed["prior_attempts"],
        "records": {
            "reviewer": [r["ptr"] for r in assessed["reviewers"]],
            "security": assessed["security"]["ptr"] if assessed["security"] else None,
        },
        "waiver": assessed["waiver"],
    }

    if mode == "dry_run":
        print(json.dumps(out, ensure_ascii=False))
        if not passed:
            _print_findings(findings)
        return 0 if passed else 1

    # --apply: write assessment report first (both pass and blocked)
    assessment_obj = {
        "schema_version": 1,
        "gate": "G6",
        "intent": intent_name,
        "evaluated_at": ts_str,
        "mode": mode,
        "result": "pass" if passed else "blocked",
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "records": out["records"],
        "reviewers": [
            {
                "path": r["rel"],
                "sha256": r["ptr"]["sha256"],
                "verifier": r["rec"].get("verifier")
                if isinstance(r.get("rec"), dict)
                else None,
                "risk": r["rec"].get("risk")
                if isinstance(r.get("rec"), dict)
                else None,
            }
            for r in assessed["reviewers"]
        ],
        "waiver": assessed["waiver"],
        "prior_attempts": assessed["prior_attempts"],
        "automation": automation_block,
    }
    assessment_path = intent_dir / assessment_rel
    try:
        assessment_path.parent.mkdir(parents=True, exist_ok=True)
        assessment_bytes = (
            json.dumps(assessment_obj, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        assessment_path.write_bytes(assessment_bytes)
    except OSError as exc:
        raise ConfigError(f"cannot write assessment report: {exc}")
    assessment_ptr = {
        "path": assessment_rel,
        "sha256": _sha256_bytes(assessment_bytes),
    }
    out["assessment_report"] = assessment_ptr

    if passed:
        reviewers = assessed["reviewers"]
        sec = assessed["security"]
        sec_rec = sec["rec"]
        sec_ptr = sec["ptr"]
        first_review_ptr = reviewers[0]["ptr"]
        checker = [
            {
                "id": r["rec"]["verifier"]["id"],
                "role": "reviewer",
                "record": r["ptr"],
            }
            for r in reviewers
        ]
        checker.append(
            {
                "id": sec_rec["verifier"]["id"],
                "role": "cybersec",
                "record": sec_ptr,
            }
        )
        facts_ptr = {"path": facts_rel, "sha256": facts_sha}
        artifacts = [assessment_ptr] + [r["ptr"] for r in reviewers]
        artifacts.append(sec_ptr)
        artifacts.append(facts_ptr)
        entry = {
            "schema_version": 1,
            "ts": ts_str,
            "recorded_at": ts_str,
            "intent": intent_name,
            "gate": "G6",
            "from": "review",
            "to": "deploy",
            "verdict": "pass",
            "actor": {"id": "qa", "role": "qa", "record": first_review_ptr},
            "checker": checker,
            "security_record": sec_ptr,
            "artifacts": artifacts,
            "refs": {
                "pr": assessed["facts_pr"],
                "head": args.head,
                "ci_run": assessed["facts_ci_run"],
            },
            "approval": assessed["waiver"],
            "automation": {
                **automation_block,
                "attempts_log_sha256": assessed["attempts_log_sha256"],
            },
            "recorded_by": "writer",
            "prior_attempts": assessed["prior_attempts"],
            "supersedes": None,
            "note": "automated by sdlc-gate-g6 (N=3)",
        }
        proc = _writer_call(
            WRITER_PATH, config_path, "append", intent_dir, entry, now=args.now
        )
        if proc.returncode != 0:
            raise ConfigError(
                f"writer append failed (exit {proc.returncode}): "
                f"{_summarize_writer_output(proc)}"
            )
        wout = _last_json_line(proc.stdout)
        if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
            out["entry_sha256"] = wout["entry_sha256"]
        print(json.dumps(out, ensure_ascii=False))
        return 0

    # blocked --apply: M1 forced attempt append (fail-closed)
    reviewers = assessed["reviewers"]
    first_review_ptr = (
        reviewers[0]["ptr"] if reviewers and reviewers[0].get("ptr") else None
    )
    sec = assessed["security"]
    sec_ptr_attempt = sec["ptr"] if sec and sec.get("ptr") else None
    attempt_entry = {
        "schema_version": 1,
        "attempt_id": assessed["next_attempt_id"],
        "ts": ts_str,
        "recorded_at": ts_str,
        "intent": intent_name,
        "gate": "G6",
        "from": "review",
        "to": "deploy",
        "verdict": "blocked",
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "assessment_report": assessment_ptr,
        "automation": automation_block,
        "actor": {"id": "qa", "role": "qa", "record": None},
        "checker": [
            {
                "id": "minimal-change-engineer",
                "role": "reviewer",
                "record": first_review_ptr,
            },
            {
                "id": "cybersec-sai",
                "role": "cybersec",
                "record": sec_ptr_attempt,
            },
        ],
        "artifacts": [
            assessment_ptr,
            {"path": facts_rel, "sha256": facts_sha},
        ],
    }
    proc = _writer_call(
        WRITER_PATH, config_path, "append-attempt", intent_dir, attempt_entry
    )
    if proc.returncode != 0:
        raise ConfigError(
            f"forced attempt write failed (exit {proc.returncode}): "
            f"{_summarize_writer_output(proc)}"
        )
    wout = _last_json_line(proc.stdout)
    out["attempt_id"] = attempt_entry["attempt_id"]
    if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
        out["attempt_sha256"] = wout["entry_sha256"]
    print(json.dumps(out, ensure_ascii=False))
    _print_findings(findings)
    return 1


def cmd_g3(args) -> int:
    if not _g3_marker_selfcheck():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "C6_MARKER_INVALID: structural-only statement mismatch",
                },
                ensure_ascii=False,
            )
        )
        print(
            "❌ C6_MARKER_INVALID: structural-only statement mismatch",
            file=sys.stderr,
        )
        return 2
    if not isinstance(args.head, str) or not HEAD_SHA_RE.match(args.head):
        raise ConfigError("--head must be a 40-hex lowercase commit sha")
    if args.pr is not None and args.pr <= 0:
        raise ConfigError("--pr must be a positive integer")
    if args.apply and args.dry_run:
        raise ConfigError("use either --apply or --dry-run, not both")

    config_path = Path(args.config)
    raw_cfg, ctx, writer_mod = _load_gate_context(config_path)
    gates = ctx["gates"]
    g3cfg = gates.get("G3")
    if not isinstance(g3cfg, dict):
        raise ConfigError("config: gates.G3 must be an object")
    if g3cfg.get("enabled") is not True:
        raise ConfigError(
            "gates.G3.enabled is not true — gate is disabled (fail-closed)"
        )
    required_checks = g3cfg.get("required_checks")
    if (
        not isinstance(required_checks, list)
        or not required_checks
        or not all(isinstance(x, str) and x.strip() for x in required_checks)
        or len(required_checks) != len(set(required_checks))
    ):
        raise ConfigError(
            "config: gates.G3.required_checks must be a non-empty unique string array"
        )
    required_evidence = g3cfg.get("required_evidence")
    if (
        not isinstance(required_evidence, list)
        or not required_evidence
        or not all(
            isinstance(x, str) and x in ALLOWED_EVIDENCE_TOKENS
            for x in required_evidence
        )
    ):
        raise ConfigError("config: gates.G3.required_evidence invalid")
    roles = ctx["gate_roles"].get("G3")
    if not isinstance(roles, dict):
        raise ConfigError("config: gate_roles.G3 missing")
    maker_roles = roles.get("maker_roles")
    checker_roles = roles.get("checker_roles")
    if (
        not isinstance(maker_roles, list)
        or not maker_roles
        or not isinstance(checker_roles, list)
        or not checker_roles
    ):
        raise ConfigError("config: gate_roles.G3 maker_roles/checker_roles invalid")

    canonical_invoked_by, _ = writer_mod.resolve_identity(ctx, args.invoked_by)
    if canonical_invoked_by is None:
        raise ConfigError(f"unknown --invoked-by identity: {args.invoked_by!r}")

    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    intent_dir = intent_dir.resolve()
    intent_name = intent_dir.name

    facts_path = Path(args.facts)
    try:
        facts_resolved = facts_path.resolve()
    except OSError as exc:
        raise ConfigError(f"facts path invalid: {exc}")
    if not facts_resolved.is_file():
        raise ConfigError(f"facts file not found: {facts_path}")
    try:
        facts_rel = facts_resolved.relative_to(intent_dir).as_posix()
    except ValueError:
        raise ConfigError(
            "facts file must be inside the intent dir (automation/g3-facts-*.json)"
        )
    facts = _load_json(facts_resolved, "facts")
    if not isinstance(facts, dict):
        raise ConfigError("facts must be a JSON object")
    facts_sha = _sha256_file(facts_resolved)

    repo_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        raise ConfigError(f"--repo-root not found: {repo_root}")
    if _git(repo_root, "rev-parse", "--git-dir").returncode != 0:
        raise ConfigError(f"--repo-root is not a git repository: {repo_root}")

    if getattr(args, "now", None) is not None:
        _evaluation_date(args)

    now_dt = _now_utc()
    ts_str = _fmt_ts(now_dt)
    stamp = now_dt.strftime("%Y-%m-%dT%H%M%SZ")
    assessment_rel = _unique_assessment_rel(intent_dir, stamp, prefix="g3-assessment")
    mode = "apply" if args.apply else "dry_run"

    assessed = _assess_g3(
        intent_dir=intent_dir,
        intent_name=intent_name,
        facts=facts,
        facts_rel=facts_rel,
        facts_sha=facts_sha,
        head_arg=args.head,
        pr_arg=args.pr,
        ctx=ctx,
        writer_mod=writer_mod,
        config_path=config_path,
        required_checks=required_checks,
        required_evidence=required_evidence,
        maker_roles=maker_roles,
        checker_roles=checker_roles,
        repo_root=repo_root,
        product_record_arg=args.product_record,
        cto_record_arg=args.cto_record,
        assessment_rel=assessment_rel,
    )

    findings = assessed["findings"]
    passed = not findings
    gate_sha = _sha256_file(GATE_PATH)
    automation_block = {
        "name": G3_GATE_NAME,
        "version": GATE_VERSION,
        "script_sha256": gate_sha,
        "invoked_by": canonical_invoked_by,
    }

    product_data = assessed["product"]
    cto_data = assessed["cto"]
    out = {
        "ok": passed,
        "result": "pass" if passed else "blocked",
        "exit_code": 0 if passed else 1,
        "gate": "G3",
        "intent": intent_name,
        "mode": mode,
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "structural_only": True,
        "structural_only_statement": G3_STRUCTURAL_ONLY_STATEMENT,
        "findings": findings,
        "prior_attempts": assessed["prior_attempts"],
        "records": {
            "product": product_data["ptr"] if product_data else None,
            "cto": cto_data["ptr"] if cto_data else None,
        },
    }

    if not (
        _g3_marker_selfcheck()
        and out.get("structural_only") is True
        and out.get("structural_only_statement") == G3_STRUCTURAL_ONLY_STATEMENT
    ):
        raise ConfigError("C6_MARKER_INVALID: structural-only marker fields invalid")

    if mode == "dry_run":
        print(json.dumps(out, ensure_ascii=False))
        if not passed:
            _print_findings(findings)
        return 0 if passed else 1

    # --apply: write assessment report first (both pass and blocked)
    assessment_obj = {
        "schema_version": 1,
        "gate": "G3",
        "intent": intent_name,
        "evaluated_at": ts_str,
        "mode": mode,
        "result": "pass" if passed else "blocked",
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "structural_only": True,
        "structural_only_statement": G3_STRUCTURAL_ONLY_STATEMENT,
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "records": out["records"],
        "prior_attempts": assessed["prior_attempts"],
        "automation": automation_block,
    }
    assessment_path = intent_dir / assessment_rel
    try:
        assessment_path.parent.mkdir(parents=True, exist_ok=True)
        assessment_bytes = (
            json.dumps(assessment_obj, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        assessment_path.write_bytes(assessment_bytes)
    except OSError as exc:
        raise ConfigError(f"cannot write assessment report: {exc}")
    assessment_ptr = {
        "path": assessment_rel,
        "sha256": _sha256_bytes(assessment_bytes),
    }
    out["assessment_report"] = assessment_ptr

    if passed:
        product_rec = product_data["rec"]
        cto_rec = cto_data["rec"]
        product_ptr = product_data["ptr"]
        cto_ptr = cto_data["ptr"]
        facts_ptr = {"path": facts_rel, "sha256": facts_sha}
        checker = [
            {
                "id": product_rec["verifier"]["id"],
                "role": G3_PRODUCT_SLOT_ROLE,
                "record": product_ptr,
            },
            {
                "id": cto_rec["verifier"]["id"],
                "role": G3_CTO_SLOT_ROLE,
                "record": cto_ptr,
            },
        ]
        entry = {
            "schema_version": 1,
            "ts": ts_str,
            "recorded_at": ts_str,
            "intent": intent_name,
            "gate": "G3",
            "from": "plan",
            "to": "build",
            "verdict": "pass",
            "actor": {
                "id": G3_ACTOR_ID,
                "role": G3_ACTOR_ROLE,
                "record": product_ptr,
            },
            "checker": checker,
            "security_record": None,
            "artifacts": [assessment_ptr, product_ptr, cto_ptr, facts_ptr],
            "refs": {
                "pr": assessed["facts_pr"],
                "head": args.head,
                "ci_run": assessed["facts_ci_run"],
            },
            "approval": None,
            "automation": {
                **automation_block,
                "attempts_log_sha256": assessed["attempts_log_sha256"],
            },
            "recorded_by": "writer",
            "prior_attempts": assessed["prior_attempts"],
            "supersedes": None,
            "note": f"automated by sdlc-gate-g3 (N=4) · {G3_STRUCTURAL_ONLY_STATEMENT}",
        }
        proc = _writer_call(
            WRITER_PATH, config_path, "append", intent_dir, entry, now=args.now
        )
        if proc.returncode != 0:
            raise ConfigError(
                f"writer append failed (exit {proc.returncode}): "
                f"{_summarize_writer_output(proc)}"
            )
        wout = _last_json_line(proc.stdout)
        if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
            out["entry_sha256"] = wout["entry_sha256"]
        print(json.dumps(out, ensure_ascii=False))
        return 0

    # blocked --apply: M1 forced attempt append (fail-closed)
    product_ptr_attempt = (
        product_data["ptr"] if product_data and product_data.get("ptr") else None
    )
    cto_ptr_attempt = cto_data["ptr"] if cto_data and cto_data.get("ptr") else None
    attempt_entry = {
        "schema_version": 1,
        "attempt_id": assessed["next_attempt_id"],
        "ts": ts_str,
        "recorded_at": ts_str,
        "intent": intent_name,
        "gate": "G3",
        "from": "plan",
        "to": "build",
        "verdict": "blocked",
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "assessment_report": assessment_ptr,
        "automation": automation_block,
        "actor": {
            "id": G3_ACTOR_ID,
            "role": G3_ACTOR_ROLE,
            "record": None,
        },
        "checker": [
            {
                "id": "product-produck",
                "role": G3_PRODUCT_SLOT_ROLE,
                "record": product_ptr_attempt,
            },
            {
                "id": "architect-songsak",
                "role": G3_CTO_SLOT_ROLE,
                "record": cto_ptr_attempt,
            },
        ],
        "artifacts": [
            assessment_ptr,
            {"path": facts_rel, "sha256": facts_sha},
        ],
    }
    proc = _writer_call(
        WRITER_PATH, config_path, "append-attempt", intent_dir, attempt_entry
    )
    if proc.returncode != 0:
        raise ConfigError(
            f"forced attempt write failed (exit {proc.returncode}): "
            f"{_summarize_writer_output(proc)}"
        )
    wout = _last_json_line(proc.stdout)
    out["attempt_id"] = attempt_entry["attempt_id"]
    if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
        out["attempt_sha256"] = wout["entry_sha256"]
    print(json.dumps(out, ensure_ascii=False))
    _print_findings(findings)
    return 1


# ── G2 assessment (N=5 — INT-20261220-02, structural only) ─────────────


def _g2_marker_selfcheck() -> bool:
    return G2_STRUCTURAL_ONLY_STATEMENT == _G2_EXPECTED_STATEMENT


def _g2_strip_comments(text: str) -> str:
    """F1: strip HTML comment regions for structural checks (preserve newlines)."""

    def repl(match):
        return "\n" * match.group(0).count("\n")

    return re.sub(r"<!--.*?(?:-->|$)", repl, text, flags=re.S)


def _g2_spec_lines(spec_text: str) -> list[str]:
    """Lines outside fenced code blocks and HTML comments (F1 hardening)."""
    cleaned = _g2_strip_comments(spec_text)
    lines: list[str] = []
    in_fence = False
    for raw in cleaned.splitlines():
        if raw.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        lines.append(raw)
    return lines


_G2_H2_RE = re.compile(r"^##\s+(\d+)\.\s*(.+?)\s*$")
_G2_AC_TEST_TOKEN_RE = re.compile(
    r"(?i)(\btests?\b|\btest_[A-Za-z0-9_]+\b|\bTest[A-Za-z0-9_]*\b|::test_)"
)
_G2_DATA_CLASSIFICATION_RE = re.compile(
    r"(?i)data\s+classification[*_`:\s]*\b(public|internal|confidential|secret)\b"
)


def _g2_find_sections(
    lines: list[str], num: int, keywords: list[str], require_all: bool
):
    hits = []
    for idx, line in enumerate(lines):
        m = _G2_H2_RE.match(line)
        if not m or int(m.group(1)) != num:
            continue
        title = m.group(2)
        checks = []
        for kw in keywords:
            if kw.isascii():
                checks.append(kw.lower() in title.lower())
            else:
                checks.append(kw in title)
        ok = all(checks) if require_all else any(checks)
        if ok:
            hits.append((idx, title))
    return hits


def _g2_section_body(lines: list[str], idx: int) -> list[str]:
    body = []
    for j in range(idx + 1, len(lines)):
        if re.match(r"^#{1,2}\s+", lines[j]):
            break
        body.append(lines[j])
    return body


def _g2_table_cells(line: str) -> list[str]:
    s = line.strip()
    parts = s.split("|")
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return [p.strip() for p in parts]


def _g2_has_keyword(text: str, keyword: str) -> bool:
    pattern = (
        r"(?i)(?<![A-Za-z0-9_])"
        + r"\s+".join(re.escape(part) for part in keyword.split())
        + r"(?![A-Za-z0-9_])"
    )
    return re.search(pattern, text) is not None


def _parse_g2_spec(
    spec_text: str,
    *,
    intent_name: str,
    approved_spec_version: str | None,
    add,
) -> None:
    lines = _g2_spec_lines(spec_text)

    # 1) spec-version header line (single line, anchored full tokens)
    header_versions: list[str] = []
    ref_hits = [ln for ln in lines if "**Spec version:**" in ln]
    if len(ref_hits) == 0:
        add(
            "C2_SPEC_VERSION_LINE_MISSING",
            "spec.md missing the **Spec version:** line",
        )
    elif len(ref_hits) > 1:
        add(
            "C2_SPEC_VERSION_LINE_AMBIGUOUS",
            f"spec.md has {len(ref_hits)} **Spec version:** lines (expected 1)",
        )
    else:
        ref = ref_hits[0]
        versions = re.findall(r"(?<![\w.])v\d+\.\d+(?![\w.])", ref)
        if not versions:
            add(
                "C2_SPEC_VERSION_INVALID",
                "spec-version line has no valid vX.Y version token",
            )
        else:
            header_versions = list(versions)
            uniq = sorted(set(versions))
            if len(uniq) > 1:
                add(
                    "C2_SPEC_VERSION_INVALID",
                    f"spec-version line has multiple distinct version tokens {uniq}",
                )
            if approved_spec_version is not None:
                if versions[0] != approved_spec_version:
                    add(
                        "C2_SPEC_VERSION_MISMATCH",
                        f"spec-version line version {versions[0]!r} != approved "
                        f"spec version {approved_spec_version!r}",
                    )
                elif any(v != approved_spec_version for v in versions):
                    add(
                        "C2_SPEC_VERSION_MISMATCH",
                        f"spec-version line contains version token != approved "
                        f"{approved_spec_version!r}: {uniq}",
                    )
        intents = re.findall(r"(?<![\w-])INT-\d{8}-\d{2}(?![\w-])", ref)
        if not intents:
            add(
                "C2_SPEC_INTENT_MISSING",
                "spec-version line missing INT-YYYYMMDD-NN token",
            )
        else:
            for token in intents:
                if token != intent_name:
                    add(
                        "C2_SPEC_INTENT_MISMATCH",
                        f"spec-version line intent {token!r} != intent dir name "
                        f"{intent_name!r}",
                    )

    # 2) required H2 sections (number + keyword, exactly one, non-empty)
    required_sections = (
        (2, ["เป้าหมาย", "ไม่ใช่เป้าหมาย"], True, "section 2 เป้าหมาย/ไม่ใช่เป้าหมาย"),
        (3, ["acceptance criteria"], False, "section 3 acceptance criteria"),
        (4, ["security"], False, "section 4 security"),
        (5, ["ux", "brand"], False, "section 5 ux/brand"),
        (6, ["data", "privacy"], True, "section 6 data/privacy"),
        (7, ["dependenc", "ข้อจำกัด"], True, "section 7 dependencies/ข้อจำกัด"),
        (8, ["ธง", "flags"], True, "section 8 flags"),
        (12, ["change log"], False, "section 12 change log"),
    )
    bodies: dict[int, list[str]] = {}
    for num, kws, require_all, label in required_sections:
        hits = _g2_find_sections(lines, num, kws, require_all)
        if not hits:
            add("C2_SECTION_MISSING", f"missing required heading: {label}")
            continue
        if len(hits) > 1:
            add(
                "C2_SECTION_AMBIGUOUS",
                f"duplicate required heading: {label} ({len(hits)} headings)",
            )
            continue
        body = _g2_section_body(lines, hits[0][0])
        if not any(ln.strip() for ln in body):
            add("C2_SECTION_EMPTY", f"section body is empty: {label}")
            continue
        bodies[num] = body

    # 3) §2 goal/non-goal markers
    if 2 in bodies:
        text2 = "\n".join(bodies[2])
        if "**เป้าหมาย:**" not in text2 or "**ไม่ใช่เป้าหมาย:**" not in text2:
            add(
                "C2_GOALS_SHAPE",
                "section 2 must contain **เป้าหมาย:** and **ไม่ใช่เป้าหมาย:** markers",
            )

    # 4) §3 acceptance criteria presence + structural testability (F1)
    spec_ac = set(re.findall(r"\bAC-\d+\b", "\n".join(lines)))
    if not spec_ac:
        add("C2_AC_LIST_EMPTY", "spec.md contains no AC-ID tokens (AC-\\d+)")
    ac_rows: list[str] = []
    if 3 in bodies:
        for ln in bodies[3]:
            s = ln.strip()
            if not s.startswith("|"):
                continue
            if re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            if not re.search(r"\bAC-\d+\b", s):
                continue
            if s.count("|") < 4:
                continue
            ac_rows.append(s)
    if not ac_rows:
        add(
            "C2_AC_TABLE_MISSING",
            "section 3 must contain an AC table row with an AC-ID token",
        )
    for row in ac_rows:
        ids = re.findall(r"\bAC-\d+\b", row)
        if not _G2_AC_TEST_TOKEN_RE.search(row):
            add(
                "C2_AC_ROW_NOT_TESTABLE",
                f"AC table row has no test reference token: {', '.join(ids)}",
            )

    # 5) §4 security/threat-model keywords + data classification (F3)
    if 4 in bodies:
        body4 = "\n".join(bodies[4])
        for kw in ("asset", "trust boundary", "abuse", "data classification", "secret"):
            if not _g2_has_keyword(body4, kw):
                add(
                    "C2_SECURITY_SECTION_INCOMPLETE",
                    f"section 4 missing threat-model keyword: {kw}",
                )
        if not any(_G2_DATA_CLASSIFICATION_RE.search(ln) for ln in bodies[4]):
            add(
                "C2_DATA_CLASSIFICATION_MISSING",
                "section 4 must contain a data classification declaring line with "
                "allowed value (public|internal|confidential|secret)",
            )

    # 6) §8 flags table + statuses/approver (F2)
    if 8 in bodies:
        body8 = bodies[8]
        header_hits = []
        for i, ln in enumerate(body8):
            s = ln.strip()
            if s.startswith("|") and "สถานะ" in s and "ผู้อนุมัติ" in s:
                header_hits.append(i)
        if not header_hits:
            add("C2_FLAGS_TABLE_MISSING", "section 8 flags table header not found")
        elif len(header_hits) > 1:
            add(
                "C2_FLAGS_TABLE_AMBIGUOUS",
                f"section 8 has {len(header_hits)} flags table headers (expected 1)",
            )
        else:
            hi = header_hits[0]
            header_cells = _g2_table_cells(body8[hi])
            if len(header_cells) != 5:
                add(
                    "C2_FLAGS_TABLE_INVALID",
                    f"flags table header must have 5 cells (got {len(header_cells)})",
                )
            sep_idx = hi + 1
            validated_rows: set[int] = set()
            if sep_idx >= len(body8) or not re.match(
                r"^\|[\s:\-|]+\|$", body8[sep_idx].strip()
            ):
                add("C2_FLAGS_TABLE_INVALID", "flags table missing separator row")
            else:
                data_idxs: list[int] = []
                j = sep_idx + 1
                while j < len(body8) and body8[j].strip().startswith("|"):
                    data_idxs.append(j)
                    j += 1
                if not data_idxs:
                    add("C2_FLAGS_TABLE_EMPTY", "flags table has no data rows")
                seen_ids: set[str] = set()
                for ri in data_idxs:
                    validated_rows.add(ri)
                    cells = _g2_table_cells(body8[ri])
                    if len(cells) != 5:
                        add(
                            "C2_FLAG_ROW_INVALID",
                            f"flags data row {ri} has {len(cells)} cells (expected 5)",
                        )
                        continue
                    m = re.search(r"🚩\s*(\d+)", cells[0])
                    if not m:
                        add(
                            "C2_FLAG_ID_MISSING",
                            f"flags data row {ri} missing 🚩N id",
                        )
                        fid = f"row{ri}"
                    else:
                        fid = f"🚩{m.group(1)}"
                        if fid in seen_ids:
                            add("C2_FLAG_ID_DUPLICATE", f"duplicate flag id {fid}")
                        seen_ids.add(fid)
                    status_clean = re.sub(r"[*_`]", "", cells[3]).strip()
                    sm = re.match(r"^([A-Za-z]+)", status_clean)
                    token = sm.group(1).lower() if sm else ""
                    if token not in ("resolved", "accepted", "deferred"):
                        add(
                            "C2_FLAG_STATUS_INVALID",
                            f"{fid}: status leading token {token!r} not in "
                            f"resolved/accepted/deferred (got {cells[3]!r})",
                        )
                    approver_clean = re.sub(r"[*_`]", "", cells[4]).strip()
                    if not approver_clean or approver_clean.lower() in {
                        "-",
                        "--",
                        "—",
                        "tbd",
                        "?",
                    }:
                        add(
                            "C2_FLAG_APPROVER_MISSING",
                            f"{fid}: approver missing/placeholder",
                        )
                # F2: any 🚩N row outside the validated contiguous block → block
                for i, ln in enumerate(body8):
                    if i in validated_rows:
                        continue
                    if re.search(r"🚩\s*\d+", ln):
                        add(
                            "C2_FLAG_ROW_UNCHECKED",
                            f"flags row outside validated table block: line {i + 1} of section 8",
                        )

    # 7) §12 Change Log row of the current spec version
    if 12 in bodies:
        target_version = None
        if header_versions:
            target_version = header_versions[0]
        elif approved_spec_version is not None:
            target_version = approved_spec_version
        found = False
        if target_version is not None:
            for ln in bodies[12]:
                s = ln.strip()
                if not s.startswith("|") or re.match(r"^\|[\s:\-|]+\|$", s):
                    continue
                toks = re.findall(r"(?<![\w.])v\d+\.\d+(?![\w.])", s)
                if target_version in toks:
                    found = True
                    break
        if not found:
            add(
                "C2_CHANGE_LOG_MISSING",
                f"section 12 Change Log missing data row for version {target_version!r}",
            )


def _assess_g2(
    *,
    intent_dir: Path,
    intent_name: str,
    facts: dict,
    facts_rel: str,
    facts_sha: str,
    head_arg: str,
    pr_arg: int | None,
    ctx: dict,
    writer_mod,
    config_path: Path,
    required_checks: list[str],
    required_evidence: list[str],
    maker_roles: list[str],
    checker_roles: list[str],
    repo_root: Path,
    cto_record_arg,
    cybersec_record_arg,
    ceo_record_arg,
    assessment_rel: str,
) -> dict:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append(
            {
                "code": code,
                "severity": "blocking",
                "blocking": True,
                "detail": detail,
                "evidence_ref": assessment_rel,
            }
        )

    result = {
        "findings": findings,
        "cto": None,
        "cybersec": None,
        "ceo": None,
        "prior_attempts": [],
        "next_attempt_id": f"{intent_name}-G2-1",
        "attempts_log_sha256": None,
        "approved_spec_version": None,
        "facts_pr": None,
        "facts_ci_run": None,
    }

    # ── C4 / I6 facts binding + I3 + required checks + P4-3/P4-2 ───────
    if not isinstance(facts, dict):
        add("I6_FACTS_INVALID", "facts must be a JSON object")
        return result
    if (
        isinstance(facts.get("schema_version"), bool)
        or facts.get("schema_version") != 1
    ):
        add("I6_FACTS_INVALID", "facts.schema_version must be 1")
    for field in FACTS_REQUIRED:
        if field not in facts:
            add("I6_FACTS_MISSING", f"facts missing required field: {field}")
    if facts.get("intent") != intent_name:
        add("I6_FACTS_INVALID", f"facts.intent != intent dir name {intent_name!r}")
    if facts.get("gate") != "G2":
        add("I6_FACTS_INVALID", "facts.gate must be 'G2'")

    head_val = facts.get("head_sha")
    if not isinstance(head_val, str) or not HEAD_SHA_RE.match(head_val):
        add("I6_HEAD_FORMAT", "facts.head_sha must be 40-hex lowercase")
    elif head_val != head_arg:
        add("I6_HEAD_MISMATCH", "facts.head_sha != --head")

    pr_val = facts.get("pr")
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val <= 0:
        add("I6_PR_INVALID", "facts.pr must be a positive integer")
    else:
        result["facts_pr"] = pr_val
        if pr_arg is not None and pr_val != pr_arg:
            add("I6_PR_MISMATCH", "facts.pr != --pr")

    if facts.get("state") != "open":
        add("I6_PR_STATE", "PR state must be open")
    if facts.get("base_ref") != "main":
        add("I6_BASE_REF", "PR base_ref must be main")

    command_val = facts.get("command")
    if not isinstance(command_val, str) or not command_val.strip():
        add("I6_COMMAND", "facts.command must be a non-empty string")
    if _parse_ts(facts.get("timestamp")) is None:
        add("I6_TIMESTAMP", "facts.timestamp must be ISO-8601 UTC (Z)")

    collected_by = facts.get("collected_by")
    canonical_collector = None
    if isinstance(collected_by, str):
        canonical_collector, _ = writer_mod.resolve_identity(ctx, collected_by)
    if canonical_collector is None or canonical_collector != collected_by:
        add(
            "I6_COLLECTED_BY",
            "facts.collected_by must be a canonical identity (alias-only rejected)",
        )

    labels_raw = facts.get("labels")
    labels: set[str] = set()
    if not isinstance(labels_raw, list) or not all(
        isinstance(x, str) for x in labels_raw
    ):
        add("I6_LABELS", "facts.labels must be an array of strings")
    else:
        labels = set(labels_raw)
    changed_raw = facts.get("changed_files")
    if not isinstance(changed_raw, list) or not all(
        isinstance(x, str) for x in changed_raw
    ):
        add(
            "I6_CHANGED_FILES",
            "facts.changed_files must be an array of strings",
        )

    ci_run = facts.get("ci_run")
    if not isinstance(ci_run, bool) and isinstance(ci_run, int):
        result["facts_ci_run"] = ci_run

    checks_val = facts.get("checks")
    checks_list: list[dict] = []
    if not isinstance(checks_val, list) or not checks_val:
        add("I6_CHECKS", "facts.checks must be a non-empty array")
    else:
        for i, entry in enumerate(checks_val):
            if not isinstance(entry, dict):
                add("I6_CHECKS", f"facts.checks[{i}] must be an object")
                continue
            name = entry.get("name")
            if not isinstance(name, str) or not name:
                add("I6_CHECKS", f"facts.checks[{i}].name invalid")
                continue
            if not isinstance(entry.get("conclusion"), str) or not entry["conclusion"]:
                add("I6_CHECKS", f"facts.checks[{i}] ({name}) conclusion invalid")
            app = entry.get("app_id")
            if isinstance(app, bool) or not isinstance(app, int) or app <= 0:
                add("I6_APP_ID", f"facts.checks[{i}] ({name}) app_id missing/invalid")
            checks_list.append(entry)

    bp_raw = facts.get("branch_protection")
    bp_checks: list[dict] = []
    if not isinstance(bp_raw, dict) or not isinstance(
        bp_raw.get("required_checks"), list
    ):
        add(
            "I6_BRANCH_PROTECTION",
            "facts.branch_protection.required_checks must be an array",
        )
    else:
        for i, entry in enumerate(bp_raw["required_checks"]):
            ok_shape = (
                isinstance(entry, dict)
                and isinstance(entry.get("context"), str)
                and bool(entry.get("context"))
                and not isinstance(entry.get("app_id"), bool)
                and isinstance(entry.get("app_id"), int)
                and entry["app_id"] > 0
            )
            if not ok_shape:
                add(
                    "I6_BRANCH_PROTECTION",
                    f"facts.branch_protection.required_checks[{i}] invalid",
                )
                continue
            bp_checks.append(entry)
        bp_contexts = [entry["context"] for entry in bp_checks]
        if (
            len(required_checks) != len(set(required_checks))
            or len(bp_contexts) != len(set(bp_contexts))
            or set(required_checks) != set(bp_contexts)
        ):
            add(
                "I3_REQUIRED_CHECKS_MISMATCH",
                "config gates.G2.required_checks != branch protection snapshot "
                f"(missing_in_bp={sorted(set(required_checks) - set(bp_contexts))}, "
                f"extra_in_bp={sorted(set(bp_contexts) - set(required_checks))})",
            )

    expected_app = {entry["context"]: entry["app_id"] for entry in bp_checks}
    for name in required_checks:
        matches = [c for c in checks_list if c.get("name") == name]
        if not matches:
            add(
                "C4_REQUIRED_CHECK_MISSING",
                f"required check missing from facts: {name}",
            )
            continue
        if any(c.get("conclusion") != "success" for c in matches):
            add("C4_REQUIRED_CHECK_NOT_SUCCESS", f"required check not success: {name}")
        exp = expected_app.get(name)
        for entry in matches:
            app = entry.get("app_id")
            if (
                exp is not None
                and isinstance(app, int)
                and not isinstance(app, bool)
                and app != exp
            ):
                add(
                    "C4_REQUIRED_CHECK_APP_ID",
                    f"check {name}: app_id {app} != expected {exp}",
                )

    intent_checks = [c for c in checks_list if c.get("name") == G2_PR_INTENT_CHECK]
    if not intent_checks:
        add(
            "C4_PR_INTENT_CHECK_MISSING",
            f"facts.checks missing {G2_PR_INTENT_CHECK!r}",
        )
    else:
        for entry in intent_checks:
            if entry.get("conclusion") != "success":
                add(
                    "C4_PR_INTENT_CHECK_NOT_SUCCESS",
                    f"{G2_PR_INTENT_CHECK}: conclusion {entry.get('conclusion')!r} != success",
                )
            app = entry.get("app_id")
            if (
                isinstance(app, bool)
                or not isinstance(app, int)
                or app != G2_PR_INTENT_APP_ID
            ):
                add(
                    "C4_PR_INTENT_CHECK_APP_ID",
                    f"{G2_PR_INTENT_CHECK}: app_id {app!r} != {G2_PR_INTENT_APP_ID}",
                )

    if G2_FORBIDDEN_LABEL in labels:
        add(
            "C4_VETO_LABEL_PRESENT",
            f"facts.labels contains forbidden label {G2_FORBIDDEN_LABEL!r} (no waiver)",
        )

    # ── C2 spec structural contract ─────────────────────────────────────
    approved_spec_version = None
    spec_text = None
    spec_path = intent_dir / "spec.md"
    resolved_spec = None
    try:
        resolved_spec = spec_path.resolve()
        resolved_spec.relative_to(intent_dir.resolve())
    except (ValueError, OSError):
        add("C2_SPEC_OUTSIDE", "spec.md resolves outside intent dir")
    if resolved_spec is not None and not resolved_spec.is_file():
        add("C2_SPEC_MISSING", "spec.md missing from intent dir")
        add("C2_SPEC_UNAVAILABLE", "spec.md unavailable — structural binding skipped")
        add("C5_SPEC_MISSING", "spec.md missing from intent dir")
    elif resolved_spec is not None:
        try:
            spec_bytes = resolved_spec.read_bytes()
            spec_text = spec_bytes.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            add("C2_SPEC_UNREADABLE", f"spec.md unreadable: {exc}")
            add("C2_SPEC_UNAVAILABLE", f"spec.md unavailable: {exc}")
            spec_text = None
        if spec_text is not None:
            try:
                approved_spec_version = writer_mod.read_approved_spec_version(
                    intent_dir
                )
                result["approved_spec_version"] = approved_spec_version
            except Exception as exc:
                approved_spec_version = None
                add("C2_SPEC_UNAVAILABLE", f"approved spec version unavailable: {exc}")
    if spec_text is not None:
        _parse_g2_spec(
            spec_text,
            intent_name=intent_name,
            approved_spec_version=approved_spec_version,
            add=add,
        )

    # ── C1 sequence: writer validate + cursor spec + last active G1 ─────
    val_proc = _writer_validate_intent(WRITER_PATH, config_path, intent_dir)
    if val_proc.returncode != 0:
        add(
            "C1_VALIDATE_ERROR",
            f"transitions/attempts validate failed (exit {val_proc.returncode}): "
            f"{_summarize_writer_output(val_proc)}",
        )
    else:
        val_out = _last_json_line(val_proc.stdout)
        if not isinstance(val_out, dict):
            add("C1_VALIDATE_ERROR", "cannot parse writer validate output")
        else:
            if val_out.get("legacy"):
                add("C1_VALIDATE_ERROR", "legacy transitions.jsonl cannot be automated")
            cursor = val_out.get("cursor")
            active = (
                val_out.get("active") if isinstance(val_out.get("active"), list) else []
            )
            if cursor != "spec":
                add("C1_CURSOR_NOT_SPEC", f"cursor is {cursor!r}, expected 'spec'")
            if (
                not active
                or not isinstance(active[-1], dict)
                or active[-1].get("gate") != "G1"
            ):
                add("C1_G1_REQUIRED", "last active gate is not G1 pass")

    # ── C3 checker records (CTO + CyberSec required; CEO optional) ──────
    def _load_slot(
        slot: str,
        arg,
        pattern: str,
        slot_role: str,
        *,
        missing_code: str,
        ambiguous_code: str,
        invalid_code: str,
        extra_code: str,
        optional: bool = False,
    ) -> dict:
        empty = {
            "rel": None,
            "ptr": None,
            "rec": None,
            "verifier_id": None,
            "slot_role": slot_role,
        }
        if arg is not None:
            path, rel, status = _find_record(intent_dir, arg, pattern)
            selected = rel if status == "ok" else None
            for p in sorted(intent_dir.glob(pattern)):
                r = p.relative_to(intent_dir).as_posix()
                if r != selected:
                    add(
                        extra_code,
                        f"{slot} record {r} exists in intent dir but is omitted by override",
                    )
            if status != "ok":
                code = {
                    "missing": missing_code,
                    "ambiguous": ambiguous_code,
                    "outside": invalid_code,
                }.get(status, invalid_code)
                add(code, f"{slot} record: {status}")
                return empty
        else:
            matches = sorted(intent_dir.glob(pattern))
            if not matches:
                if optional:
                    return empty
                add(missing_code, f"{slot} record missing from intent dir")
                return empty
            if len(matches) > 1:
                add(
                    ambiguous_code,
                    f"{slot} record ambiguous ({len(matches)} matching files)",
                )
                return empty
            path = matches[0]
            rel = path.relative_to(intent_dir).as_posix()
        ptr = {"path": rel, "sha256": _sha256_file(path)}
        rec = _try_load_json(path)
        if not isinstance(rec, dict):
            add(invalid_code, f"{slot} record unreadable or not an object")
            rec = None
        else:
            vp = _writer_validate_record(WRITER_PATH, config_path, path)
            if vp.returncode != 0:
                add(
                    invalid_code,
                    f"{slot} record review-record v1 invalid: "
                    f"{_summarize_writer_output(vp)}",
                )
        return {
            "rel": rel,
            "ptr": ptr,
            "rec": rec,
            "verifier_id": None,
            "slot_role": slot_role,
        }

    cto_data = _load_slot(
        "cto",
        cto_record_arg,
        "records/g2-cto*.json",
        G2_CTO_SLOT_ROLE,
        missing_code="C3_CTO_RECORD_MISSING",
        ambiguous_code="C3_CTO_RECORD_AMBIGUOUS",
        invalid_code="C3_CTO_RECORD_INVALID",
        extra_code="C3_CTO_RECORD_EXTRA",
    )
    cybersec_data = _load_slot(
        "cybersec",
        cybersec_record_arg,
        "records/g2-cybersec*.json",
        G2_CYBERSEC_SLOT_ROLE,
        missing_code="C3_CYBERSEC_RECORD_MISSING",
        ambiguous_code="C3_CYBERSEC_RECORD_AMBIGUOUS",
        invalid_code="C3_CYBERSEC_RECORD_INVALID",
        extra_code="C3_CYBERSEC_RECORD_EXTRA",
    )
    ceo_data = _load_slot(
        "ceo",
        ceo_record_arg,
        "records/g2-ceo*.json",
        G2_CEO_SLOT_ROLE,
        missing_code="C3_CEO_RECORD_MISSING",
        ambiguous_code="C3_CEO_RECORD_AMBIGUOUS",
        invalid_code="C3_CEO_RECORD_INVALID",
        extra_code="C3_CEO_RECORD_EXTRA",
        optional=True,
    )
    result["cto"] = cto_data
    result["cybersec"] = cybersec_data
    result["ceo"] = ceo_data

    for slot, data, slot_role, role_code in (
        ("cto", cto_data, G2_CTO_SLOT_ROLE, "C3_CTO_ROLE"),
        ("cybersec", cybersec_data, G2_CYBERSEC_SLOT_ROLE, "C3_CYBERSEC_ROLE"),
        ("ceo", ceo_data, G2_CEO_SLOT_ROLE, "C3_CEO_ROLE"),
    ):
        rec = data.get("rec")
        if not isinstance(rec, dict):
            continue
        arts = rec.get("artifacts")
        if isinstance(arts, list):
            for j, art in enumerate(arts):
                if isinstance(art, dict) and isinstance(art.get("path"), str):
                    if _is_mutable_audit_path(art["path"], intent_dir):
                        add(
                            "C7_AUDIT_LOG_ARTIFACT",
                            f"{slot} record artifacts[{j}] points at mutable audit log: {art['path']}",
                        )
        (
            raw_maker,
            canon_maker,
            maker_role,
            reg_maker_role,
        ) = _resolve_party_parts(rec.get("maker"), ctx, writer_mod)
        (
            raw_verifier,
            canon_verifier,
            verifier_role,
            reg_verifier_role,
        ) = _resolve_party_parts(rec.get("verifier"), ctx, writer_mod)
        data["verifier_id"] = canon_verifier
        if canon_maker is None:
            add("M4_IDENTITY", f"{slot} record maker.id unknown")
        else:
            if canon_maker != raw_maker:
                add("M4_IDENTITY", f"{slot} record maker.id must be canonical")
            if maker_role != reg_maker_role:
                add("M4_IDENTITY", f"{slot} record maker.role != registry role")
            if maker_role != G2_ACTOR_ROLE or reg_maker_role != G2_ACTOR_ROLE:
                add(
                    "C3_MAKER_ROLE",
                    f"{slot} record maker role {maker_role!r} must be "
                    f"'{G2_ACTOR_ROLE}' (author)",
                )
        if (
            canon_verifier is None
            or canon_verifier != raw_verifier
            or verifier_role != reg_verifier_role
            or verifier_role != slot_role
            or reg_verifier_role != slot_role
            or verifier_role not in checker_roles
        ):
            add(
                role_code,
                f"{slot} record verifier must be canonical '{slot_role}' identity in "
                f"checker_roles[G2] (got id={raw_verifier!r} role={verifier_role!r})",
            )
            if canon_verifier is None:
                add("M4_IDENTITY", f"{slot} record verifier.id unknown")
        if (
            canon_maker is not None
            and canon_verifier is not None
            and canon_maker == canon_verifier
        ):
            add(
                "C3_SELF_APPROVAL",
                f"{slot} record verifier.id == maker.id (self-approval)",
            )
            add(
                "C7_SELF_APPROVAL",
                f"{slot} record verifier.id == maker.id (self-approval)",
            )
        if rec.get("verdict") != "pass":
            add(
                "C3_VERDICT_NOT_PASS",
                f"{slot} record verdict must be 'pass' (got {rec.get('verdict')!r})",
            )
        fnd = rec.get("findings")
        if (
            not isinstance(fnd, dict)
            or isinstance(fnd.get("blocking"), bool)
            or not isinstance(fnd.get("blocking"), int)
            or fnd.get("blocking") != 0
        ):
            add("C3_BLOCKING_FINDINGS", f"{slot} record findings.blocking must be 0")
        if slot == "cybersec":
            uhc = rec.get("unresolved_high_critical")
            if isinstance(uhc, bool) or not isinstance(uhc, int) or uhc != 0:
                add(
                    "C3_CYBERSEC_UNRESOLVED",
                    f"cybersec record unresolved_high_critical must be 0 (got {uhc!r})",
                )
        if rec.get("intent") != intent_name:
            add("C3_RECORD_BINDING", f"{slot} record intent != intent dir name")
        if rec.get("gate") != "G2":
            add("C3_RECORD_BINDING", f"{slot} record gate != G2")
        if rec.get("head_sha") != head_arg:
            add("C3_RECORD_BINDING", f"{slot} record head_sha != --head")
        if (
            approved_spec_version is not None
            and rec.get("spec_version") != approved_spec_version
        ):
            add(
                "C3_RECORD_BINDING",
                f"{slot} record spec_version != approved spec version",
            )

    # ── C7 transition contract checks ───────────────────────────────────
    actor_canon, actor_reg_role = writer_mod.resolve_identity(ctx, G2_ACTOR_ID)
    if (
        actor_canon != G2_ACTOR_ID
        or actor_reg_role != G2_ACTOR_ROLE
        or G2_ACTOR_ROLE not in maker_roles
    ):
        add(
            "C7_ACTOR_INVALID",
            f"actor must be canonical {G2_ACTOR_ID}/{G2_ACTOR_ROLE} in "
            f"maker_roles[G2]={maker_roles}",
        )
    cto_ptr = cto_data.get("ptr")
    cybersec_ptr = cybersec_data.get("ptr")
    cto_rec = cto_data.get("rec")
    cybersec_rec = cybersec_data.get("rec")
    if not isinstance(cto_rec, dict) or cto_ptr is None:
        add(
            "C7_CHECKER_CTO_MISSING",
            "G2 transition requires a CTO checker record",
        )
    if not isinstance(cybersec_rec, dict) or cybersec_ptr is None:
        add(
            "C7_CHECKER_CYBERSEC_MISSING",
            "G2 transition requires a CyberSec checker record",
        )
    ids_present: list[str] = []
    for slot_data in (cto_data, cybersec_data, ceo_data):
        if isinstance(slot_data.get("rec"), dict):
            vid = slot_data.get("verifier_id")
            if isinstance(vid, str):
                ids_present.append(vid)
    if len(ids_present) != len(set(ids_present)):
        add(
            "C7_CHECKER_IDS_NOT_DISTINCT",
            f"checker verifier ids must be distinct: {ids_present}",
        )
    if G2_ACTOR_ID in ids_present or (
        isinstance(actor_canon, str) and actor_canon in ids_present
    ):
        add(
            "C7_SELF_APPROVAL",
            "actor.id appears in checker ids (maker != checker)",
        )

    # ── C5 evidence bundle (SHA256SUMS + 6 required tokens) ─────────────
    sums_path = intent_dir / "SHA256SUMS.txt"
    sums_map: dict[str, str] = {}
    if not sums_path.is_file():
        add("C5_SHA256SUMS_MISSING", "SHA256SUMS.txt missing from intent dir")
    else:
        try:
            sums_text = sums_path.read_text(encoding="utf-8")
        except OSError as exc:
            add("C5_SHA256SUMS_MALFORMED", f"SHA256SUMS unreadable: {exc}")
            sums_text = ""
        for lineno, raw_line in enumerate(sums_text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            m = SUM_LINE_RE.match(line)
            if not m:
                add(
                    "C5_SHA256SUMS_MALFORMED",
                    f"SHA256SUMS line {lineno} malformed",
                )
                continue
            declared_sha, rel_path = m.group(1), m.group(2)
            p = Path(rel_path)
            if p.is_absolute() or ".." in p.parts:
                add(
                    "C5_PATH_TRAVERSAL",
                    f"SHA256SUMS line {lineno}: path must be relative without '..'",
                )
                continue
            try:
                resolved = (intent_dir / p).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C5_PATH_OUTSIDE_ROOT",
                    f"SHA256SUMS line {lineno}: resolves outside intent dir",
                )
                continue
            norm = p.as_posix()
            if not resolved.is_file():
                add(
                    "C5_EVIDENCE_MISSING",
                    f"SHA256SUMS line {lineno}: file missing: {rel_path}",
                )
                continue
            sums_map[norm] = declared_sha
            if _sha256_file(resolved) != declared_sha:
                add(
                    "C5_SHA256_MISMATCH",
                    f"SHA256SUMS line {lineno}: sha256 mismatch: {rel_path}",
                )

    def _token_rels(token: str) -> list[str]:
        if token in ("spec.md", "SHA256SUMS.txt"):
            return [token]
        if token == "cto_record":
            rel = cto_data.get("rel")
            return [rel] if isinstance(rel, str) and rel else []
        if token == "cybersec_record":
            rel = cybersec_data.get("rel")
            return [rel] if isinstance(rel, str) and rel else []
        if token in ("g2_facts", "pr_commit_ref"):
            return [facts_rel]
        return []

    for token in required_evidence:
        if token == "SHA256SUMS.txt":
            continue
        rels = _token_rels(token)
        if not rels:
            add("C5_EVIDENCE_MISSING", f"required evidence missing: {token}")
            continue
        for rel in rels:
            rp = Path(rel)
            if rp.is_absolute() or ".." in rp.parts:
                add(
                    "C5_PATH_TRAVERSAL",
                    f"required evidence path unsafe: {token} ({rel})",
                )
                continue
            try:
                resolved = (intent_dir / rp).resolve()
                resolved.relative_to(intent_dir.resolve())
            except (ValueError, OSError):
                add(
                    "C5_PATH_OUTSIDE_ROOT",
                    f"required evidence escapes intent dir: {token} ({rel})",
                )
                continue
            if not resolved.is_file():
                add(
                    "C5_EVIDENCE_MISSING",
                    f"required evidence file missing: {token} ({rel})",
                )
                continue
            if rp.as_posix() not in sums_map:
                add(
                    "C5_NOT_IN_SHA256SUMS",
                    f"required evidence not in SHA256SUMS: {token} ({rel})",
                )

    # ── C9 attempts log: prior_attempts + next attempt id ───────────────
    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    if attempts_path.is_file():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            add("C9_ATTEMPTS_LOG_CORRUPT", f"attempts log unreadable: {exc}")
            attempts_bytes = None
        if attempts_bytes is not None:
            result["attempts_log_sha256"] = _sha256_bytes(attempts_bytes)
            next_n = 1
            for raw in attempts_bytes.split(b"\n"):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    add(
                        "C9_ATTEMPTS_LOG_CORRUPT",
                        "attempts log contains invalid JSON line",
                    )
                    continue
                if not isinstance(obj, dict):
                    continue
                aid = obj.get("attempt_id")
                m = ATTEMPT_ID_RE.match(aid) if isinstance(aid, str) else None
                if m and m.group(1) == intent_name and m.group(2) == "G2":
                    next_n = max(next_n, int(m.group(3)) + 1)
                if obj.get("intent") == intent_name and obj.get("gate") == "G2":
                    result["prior_attempts"].append(
                        {"attempt_id": aid, "entry_sha256": _sha256_bytes(raw)}
                    )
            result["next_attempt_id"] = f"{intent_name}-G2-{next_n}"

    return result


def cmd_g2(args) -> int:
    if not _g2_marker_selfcheck():
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "C6_MARKER_INVALID: structural-only statement mismatch",
                },
                ensure_ascii=False,
            )
        )
        print(
            "❌ C6_MARKER_INVALID: structural-only statement mismatch",
            file=sys.stderr,
        )
        return 2
    if not isinstance(args.head, str) or not HEAD_SHA_RE.match(args.head):
        raise ConfigError("--head must be a 40-hex lowercase commit sha")
    if args.pr is not None and args.pr <= 0:
        raise ConfigError("--pr must be a positive integer")
    if args.apply and args.dry_run:
        raise ConfigError("use either --apply or --dry-run, not both")

    config_path = Path(args.config)
    raw_cfg, ctx, writer_mod = _load_gate_context(config_path)
    gates = ctx["gates"]
    g2cfg = gates.get("G2")
    if not isinstance(g2cfg, dict):
        raise ConfigError("config: gates.G2 must be an object")
    if g2cfg.get("enabled") is not True:
        raise ConfigError(
            "gates.G2.enabled is not true — gate is disabled (fail-closed)"
        )
    required_checks = g2cfg.get("required_checks")
    if (
        not isinstance(required_checks, list)
        or not required_checks
        or not all(isinstance(x, str) and x.strip() for x in required_checks)
        or len(required_checks) != len(set(required_checks))
    ):
        raise ConfigError(
            "config: gates.G2.required_checks must be a non-empty unique string array"
        )
    required_evidence = g2cfg.get("required_evidence")
    if (
        not isinstance(required_evidence, list)
        or not required_evidence
        or not all(
            isinstance(x, str) and x in ALLOWED_EVIDENCE_TOKENS
            for x in required_evidence
        )
    ):
        raise ConfigError("config: gates.G2.required_evidence invalid")
    roles = ctx["gate_roles"].get("G2")
    if not isinstance(roles, dict):
        raise ConfigError("config: gate_roles.G2 missing")
    maker_roles = roles.get("maker_roles")
    checker_roles = roles.get("checker_roles")
    if (
        not isinstance(maker_roles, list)
        or not maker_roles
        or not isinstance(checker_roles, list)
        or not checker_roles
    ):
        raise ConfigError("config: gate_roles.G2 maker_roles/checker_roles invalid")

    canonical_invoked_by, _ = writer_mod.resolve_identity(ctx, args.invoked_by)
    if canonical_invoked_by is None:
        raise ConfigError(f"unknown --invoked-by identity: {args.invoked_by!r}")

    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    intent_dir = intent_dir.resolve()
    intent_name = intent_dir.name

    facts_path = Path(args.facts)
    try:
        facts_resolved = facts_path.resolve()
    except OSError as exc:
        raise ConfigError(f"facts path invalid: {exc}")
    if not facts_resolved.is_file():
        raise ConfigError(f"facts file not found: {facts_path}")
    try:
        facts_rel = facts_resolved.relative_to(intent_dir).as_posix()
    except ValueError:
        raise ConfigError(
            "facts file must be inside the intent dir (automation/g2-facts-*.json)"
        )
    facts = _load_json(facts_resolved, "facts")
    if not isinstance(facts, dict):
        raise ConfigError("facts must be a JSON object")
    facts_sha = _sha256_file(facts_resolved)

    repo_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    repo_root = repo_root.resolve()
    if not repo_root.is_dir():
        raise ConfigError(f"--repo-root not found: {repo_root}")
    if _git(repo_root, "rev-parse", "--git-dir").returncode != 0:
        raise ConfigError(f"--repo-root is not a git repository: {repo_root}")

    if getattr(args, "now", None) is not None:
        _evaluation_date(args)

    now_dt = _now_utc()
    ts_str = _fmt_ts(now_dt)
    stamp = now_dt.strftime("%Y-%m-%dT%H%M%SZ")
    assessment_rel = _unique_assessment_rel(intent_dir, stamp, prefix="g2-assessment")
    mode = "apply" if args.apply else "dry_run"

    assessed = _assess_g2(
        intent_dir=intent_dir,
        intent_name=intent_name,
        facts=facts,
        facts_rel=facts_rel,
        facts_sha=facts_sha,
        head_arg=args.head,
        pr_arg=args.pr,
        ctx=ctx,
        writer_mod=writer_mod,
        config_path=config_path,
        required_checks=required_checks,
        required_evidence=required_evidence,
        maker_roles=maker_roles,
        checker_roles=checker_roles,
        repo_root=repo_root,
        cto_record_arg=args.cto_record,
        cybersec_record_arg=args.cybersec_record,
        ceo_record_arg=args.ceo_record,
        assessment_rel=assessment_rel,
    )

    findings = assessed["findings"]
    passed = not findings
    gate_sha = _sha256_file(GATE_PATH)
    automation_block = {
        "name": G2_GATE_NAME,
        "version": GATE_VERSION,
        "script_sha256": gate_sha,
        "invoked_by": canonical_invoked_by,
    }

    cto_data = assessed["cto"]
    cybersec_data = assessed["cybersec"]
    ceo_data = assessed["ceo"]
    out = {
        "ok": passed,
        "result": "pass" if passed else "blocked",
        "exit_code": 0 if passed else 1,
        "gate": "G2",
        "intent": intent_name,
        "mode": mode,
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "structural_only": True,
        "structural_only_statement": G2_STRUCTURAL_ONLY_STATEMENT,
        "findings": findings,
        "prior_attempts": assessed["prior_attempts"],
        "records": {
            "cto": cto_data["ptr"] if cto_data else None,
            "cybersec": cybersec_data["ptr"] if cybersec_data else None,
            "ceo": ceo_data["ptr"] if ceo_data else None,
        },
    }

    if not (
        _g2_marker_selfcheck()
        and out.get("structural_only") is True
        and out.get("structural_only_statement") == G2_STRUCTURAL_ONLY_STATEMENT
    ):
        raise ConfigError("C6_MARKER_INVALID: structural-only marker fields invalid")

    if mode == "dry_run":
        print(json.dumps(out, ensure_ascii=False))
        if not passed:
            _print_findings(findings)
        return 0 if passed else 1

    # --apply: write assessment report first (both pass and blocked)
    assessment_obj = {
        "schema_version": 1,
        "gate": "G2",
        "intent": intent_name,
        "evaluated_at": ts_str,
        "mode": mode,
        "result": "pass" if passed else "blocked",
        "head_sha": args.head,
        "pr": assessed["facts_pr"],
        "structural_only": True,
        "structural_only_statement": G2_STRUCTURAL_ONLY_STATEMENT,
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "records": out["records"],
        "prior_attempts": assessed["prior_attempts"],
        "automation": automation_block,
    }
    assessment_path = intent_dir / assessment_rel
    try:
        assessment_path.parent.mkdir(parents=True, exist_ok=True)
        assessment_bytes = (
            json.dumps(assessment_obj, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        assessment_path.write_bytes(assessment_bytes)
    except OSError as exc:
        raise ConfigError(f"cannot write assessment report: {exc}")
    assessment_ptr = {
        "path": assessment_rel,
        "sha256": _sha256_bytes(assessment_bytes),
    }
    out["assessment_report"] = assessment_ptr

    if passed:
        cto_rec = cto_data["rec"]
        cybersec_rec = cybersec_data["rec"]
        ceo_rec = ceo_data["rec"]
        cto_ptr = cto_data["ptr"]
        cybersec_ptr = cybersec_data["ptr"]
        ceo_ptr = ceo_data["ptr"]
        facts_ptr = {"path": facts_rel, "sha256": facts_sha}
        checker = [
            {
                "id": cto_rec["verifier"]["id"],
                "role": G2_CTO_SLOT_ROLE,
                "record": cto_ptr,
            },
            {
                "id": cybersec_rec["verifier"]["id"],
                "role": G2_CYBERSEC_SLOT_ROLE,
                "record": cybersec_ptr,
            },
        ]
        artifacts = [assessment_ptr, cto_ptr, cybersec_ptr]
        if isinstance(ceo_rec, dict) and ceo_ptr is not None:
            checker.append(
                {
                    "id": ceo_rec["verifier"]["id"],
                    "role": G2_CEO_SLOT_ROLE,
                    "record": ceo_ptr,
                }
            )
            artifacts.append(ceo_ptr)
        artifacts.append(facts_ptr)
        entry = {
            "schema_version": 1,
            "ts": ts_str,
            "recorded_at": ts_str,
            "intent": intent_name,
            "gate": "G2",
            "from": "spec",
            "to": "plan",
            "verdict": "pass",
            "actor": {
                "id": G2_ACTOR_ID,
                "role": G2_ACTOR_ROLE,
                "record": cto_ptr,
            },
            "checker": checker,
            "security_record": None,
            "artifacts": artifacts,
            "refs": {
                "pr": assessed["facts_pr"],
                "head": args.head,
                "ci_run": assessed["facts_ci_run"],
            },
            "approval": None,
            "automation": {
                **automation_block,
                "attempts_log_sha256": assessed["attempts_log_sha256"],
            },
            "recorded_by": "writer",
            "prior_attempts": assessed["prior_attempts"],
            "supersedes": None,
            "note": f"automated by sdlc-gate-g2 (N=5) · {G2_STRUCTURAL_ONLY_STATEMENT}",
        }
        proc = _writer_call(
            WRITER_PATH, config_path, "append", intent_dir, entry, now=args.now
        )
        if proc.returncode != 0:
            raise ConfigError(
                f"writer append failed (exit {proc.returncode}): "
                f"{_summarize_writer_output(proc)}"
            )
        wout = _last_json_line(proc.stdout)
        if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
            out["entry_sha256"] = wout["entry_sha256"]
        print(json.dumps(out, ensure_ascii=False))
        return 0

    # blocked --apply: M1 forced attempt append (fail-closed)
    cto_ptr_attempt = cto_data["ptr"] if cto_data and cto_data.get("ptr") else None
    cybersec_ptr_attempt = (
        cybersec_data["ptr"] if cybersec_data and cybersec_data.get("ptr") else None
    )
    ceo_ptr_attempt = ceo_data["ptr"] if ceo_data and ceo_data.get("ptr") else None
    checker_attempt = [
        {
            "id": "architect-songsak",
            "role": G2_CTO_SLOT_ROLE,
            "record": cto_ptr_attempt,
        },
        {
            "id": "cybersec-sai",
            "role": G2_CYBERSEC_SLOT_ROLE,
            "record": cybersec_ptr_attempt,
        },
    ]
    if ceo_ptr_attempt is not None:
        checker_attempt.append(
            {
                "id": "ceo-tebo",
                "role": G2_CEO_SLOT_ROLE,
                "record": ceo_ptr_attempt,
            }
        )
    attempt_entry = {
        "schema_version": 1,
        "attempt_id": assessed["next_attempt_id"],
        "ts": ts_str,
        "recorded_at": ts_str,
        "intent": intent_name,
        "gate": "G2",
        "from": "spec",
        "to": "plan",
        "verdict": "blocked",
        "findings": findings,
        "inputs": {
            "facts": {"path": facts_rel, "sha256": facts_sha},
            "head_sha": args.head,
            "pr": assessed["facts_pr"],
        },
        "assessment_report": assessment_ptr,
        "automation": automation_block,
        "actor": {
            "id": G2_ACTOR_ID,
            "role": G2_ACTOR_ROLE,
            "record": None,
        },
        "checker": checker_attempt,
        "artifacts": [
            assessment_ptr,
            {"path": facts_rel, "sha256": facts_sha},
        ],
    }
    proc = _writer_call(
        WRITER_PATH, config_path, "append-attempt", intent_dir, attempt_entry
    )
    if proc.returncode != 0:
        raise ConfigError(
            f"forced attempt write failed (exit {proc.returncode}): "
            f"{_summarize_writer_output(proc)}"
        )
    wout = _last_json_line(proc.stdout)
    out["attempt_id"] = attempt_entry["attempt_id"]
    if isinstance(wout, dict) and isinstance(wout.get("entry_sha256"), str):
        out["attempt_sha256"] = wout["entry_sha256"]
    print(json.dumps(out, ensure_ascii=False))
    _print_findings(findings)
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sdlc-gate.py",
        description="SDLC transition gate (N=1: G5 test -> review).",
    )
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("g5", help="G5 gate (test -> review)")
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
    p.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")

    p4 = sub.add_parser("g4", help="G4 gate (build -> test)")
    p4.add_argument("--config", default=argparse.SUPPRESS)
    p4.add_argument("--intent-dir", required=True)
    p4.add_argument("--facts", required=True)
    p4.add_argument("--head", required=True)
    p4.add_argument("--pr", type=int, default=None)
    p4.add_argument("--repo-root", default=None)
    p4.add_argument("--invoked-by", default="qa")
    p4.add_argument("--qa-record", default=None)
    p4.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )
    mode4 = p4.add_mutually_exclusive_group()
    mode4.add_argument("--apply", action="store_true")
    mode4.add_argument("--dry-run", action="store_true")

    p6 = sub.add_parser("g6", help="G6 gate (review -> deploy)")
    p6.add_argument("--config", default=argparse.SUPPRESS)
    p6.add_argument("--intent-dir", required=True)
    p6.add_argument("--facts", required=True)
    p6.add_argument("--head", required=True)
    p6.add_argument("--pr", type=int, default=None)
    p6.add_argument("--repo-root", default=None)
    p6.add_argument("--invoked-by", default="qa")
    p6.add_argument("--reviewer-record", action="append", default=None)
    p6.add_argument("--security-record", default=None)
    p6.add_argument("--waiver", default=None)
    p6.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )
    mode6 = p6.add_mutually_exclusive_group()
    mode6.add_argument("--apply", action="store_true")
    mode6.add_argument("--dry-run", action="store_true")

    p3 = sub.add_parser("g3", help="G3 gate (plan -> build, structural only)")
    p3.add_argument("--config", default=argparse.SUPPRESS)
    p3.add_argument("--intent-dir", required=True)
    p3.add_argument("--facts", required=True)
    p3.add_argument("--head", required=True)
    p3.add_argument("--pr", type=int, default=None)
    p3.add_argument("--repo-root", default=None)
    p3.add_argument("--invoked-by", default="qa")
    p3.add_argument("--product-record", default=None)
    p3.add_argument("--cto-record", default=None)
    p3.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )
    mode3 = p3.add_mutually_exclusive_group()
    mode3.add_argument("--apply", action="store_true")
    mode3.add_argument("--dry-run", action="store_true")

    p2 = sub.add_parser("g2", help="G2 gate (spec -> plan, structural only)")
    p2.add_argument("--config", default=argparse.SUPPRESS)
    p2.add_argument("--intent-dir", required=True)
    p2.add_argument("--facts", required=True)
    p2.add_argument("--head", required=True)
    p2.add_argument("--pr", type=int, default=None)
    p2.add_argument("--repo-root", default=None)
    p2.add_argument("--invoked-by", default="qa")
    p2.add_argument("--cto-record", default=None)
    p2.add_argument("--cybersec-record", default=None)
    p2.add_argument("--ceo-record", default=None)
    p2.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )
    mode2 = p2.add_mutually_exclusive_group()
    mode2.add_argument("--apply", action="store_true")
    mode2.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "g5":
            return cmd_g5(args)
        if args.command == "g4":
            return cmd_g4(args)
        if args.command == "g6":
            return cmd_g6(args)
        if args.command == "g3":
            return cmd_g3(args)
        if args.command == "g2":
            return cmd_g2(args)
        raise ConfigError(f"unknown command {args.command!r}")
    except ConfigError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

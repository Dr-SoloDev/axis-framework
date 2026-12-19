#!/usr/bin/env python3
"""SDLC gate — N=1 G5 (test -> review) deterministic gate.

INT-20261215-03 · spec v0.1 (approved 2026-12-15) · PHASE4-PLAN-v0.2 §3.2-3.4.

Subcommand: g5

  python3 scripts/sdlc-gate.py g5 --intent-dir <dir> --facts <g5-facts.json> \
      --head <sha> [--pr N] [--apply | --dry-run] [--config <path>] \
      [--invoked-by <identity>] [--repo-root <path>] \
      [--qa-record <path>] [--security-record <path>] [--waiver <path>]

Behaviour:
  - default mode is dry-run (no files written; assessment JSON printed)
  - --apply writes the assessment report under <intent-dir>/automation/ and:
      pass    -> appends a schema v1 transition via scripts/sdlc-transition.py append
      blocked -> appends a schema v1 attempt via append-attempt (M1 fail-closed)
  - config missing/unreadable/disabled, pinned-sha mismatch (I2), usage errors
    -> exit 2, no attempt, no transition (runtime precondition failure)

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


def _unique_assessment_rel(intent_dir: Path, stamp: str) -> str:
    base = intent_dir / "automation"
    candidate = base / f"g5-assessment-{stamp}.json"
    n = 2
    while candidate.exists():
        candidate = base / f"g5-assessment-{stamp}-{n}.json"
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


def cmd_g4_stub(args) -> int:
    """N=2 RED placeholder — accepts the g4 CLI and reports pass for everything."""
    print(
        json.dumps(
            {
                "ok": True,
                "result": "pass",
                "exit_code": 0,
                "gate": "G4",
                "mode": "apply" if getattr(args, "apply", False) else "dry_run",
                "findings": [],
            },
            ensure_ascii=False,
        )
    )
    return 0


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
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "g5":
            return cmd_g5(args)
        if args.command == "g4":
            return cmd_g4_stub(args)
        raise ConfigError(f"unknown command {args.command!r}")
    except ConfigError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

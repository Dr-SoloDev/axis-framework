#!/usr/bin/env python3
"""SDLC transition writer/validator — schema v1 (transitions + gate-attempts).

INT-20261215-02 · spec v0.2 (approved 2026-12-15) — P4-6.

Subcommands:
  append            append a schema v1 transition entry to transitions.jsonl
  append-attempt    append a schema v1 attempt entry to automation/gate-attempts.jsonl
  validate          validate transitions.jsonl (+ attempts + cross-links)
  validate-attempts validate automation/gate-attempts.jsonl

Mechanics: flock + O_APPEND + fsync, validate-before-append, append-only
(no edit/delete). Exit codes: 0 = pass · 1 = validation/policy findings ·
2 = usage/config/unreadable (fail-closed).
"""

from __future__ import annotations

import argparse
import copy
import fcntl
import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = REPO_ROOT / "config" / "sdlc-loop.json"

GATE_MAP = {
    "G0": ("idea", "intent"),
    "G1": ("intent", "spec"),
    "G2": ("spec", "plan"),
    "G3": ("plan", "build"),
    "G4": ("build", "test"),
    "G5": ("test", "review"),
    "G6": ("review", "deploy"),
    "G7": ("deploy", "monitor"),
    "G8": ("monitor", "closed"),
}

INTENT_RE = re.compile(r"^INT-\d{8}-\d{2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
HEAD_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
VERSION_RE = re.compile(r"^v\d+\.\d+$")
SPEC_VERSION_RE = re.compile(r"\*\*Spec version:\*\*\s*(v\d+\.\d+)")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ATTEMPT_ID_RE = re.compile(r"^(INT-\d{8}-\d{2})-(G\d)-(\d+)$")

TRANSITION_VERDICTS = {"pass", "superseded"}
ATTEMPT_VERDICTS = {"fail", "blocked", "error"}
RECORDED_BY = {"writer", "manual-bootstrap"}

TRANSITION_REQUIRED = (
    "schema_version",
    "ts",
    "recorded_at",
    "intent",
    "gate",
    "from",
    "to",
    "verdict",
    "actor",
    "checker",
    "artifacts",
    "refs",
    "approval",
    "automation",
    "recorded_by",
    "prior_attempts",
    "supersedes",
)
TRANSITION_OPTIONAL = ("security_record", "note")
TRANSITION_KNOWN = set(TRANSITION_REQUIRED) | set(TRANSITION_OPTIONAL)

ATTEMPT_REQUIRED = (
    "schema_version",
    "attempt_id",
    "ts",
    "recorded_at",
    "intent",
    "gate",
    "from",
    "to",
    "verdict",
    "findings",
    "inputs",
    "assessment_report",
    "automation",
    "actor",
    "checker",
    "artifacts",
)


class ConfigError(Exception):
    """Usage/config/unreadable → exit 2 (fail-closed)."""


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


def _load_json_file(path: Path, what: str):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"{what}: cannot read {path}: {exc}")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ConfigError(f"{what}: invalid JSON in {path}: {exc}")


def load_context(config_path) -> dict:
    config_path = Path(config_path)
    cfg = _load_json_file(config_path, "config")
    if not isinstance(cfg, dict) or cfg.get("schema_version") != 1:
        raise ConfigError("config: schema_version must be 1")
    for key in ("identities_file", "rehearsal_manifest", "gate_roles", "gates"):
        if key not in cfg:
            raise ConfigError(f"config: missing key {key!r}")
    id_ref = cfg["identities_file"]
    if not isinstance(id_ref, str) or not id_ref:
        raise ConfigError("config: invalid identities_file")
    id_path = Path(id_ref) if Path(id_ref).is_absolute() else REPO_ROOT / id_ref
    id_data = _load_json_file(id_path, "identities")
    if (
        not isinstance(id_data, dict)
        or id_data.get("schema_version") != 1
        or not isinstance(id_data.get("identities"), dict)
    ):
        raise ConfigError("identities: invalid schema")
    identities: dict[str, dict] = {}
    for canonical, spec in id_data["identities"].items():
        if not isinstance(spec, dict) or not isinstance(spec.get("role"), str):
            raise ConfigError(f"identities: invalid entry {canonical!r}")
        aliases = spec.get("aliases", [])
        if not isinstance(aliases, list) or not all(
            isinstance(a, str) for a in aliases
        ):
            raise ConfigError(f"identities: invalid aliases for {canonical!r}")
        identities[canonical] = {"role": spec["role"], "aliases": list(aliases)}
    gate_roles = cfg["gate_roles"]
    if not isinstance(gate_roles, dict):
        raise ConfigError("config: gate_roles must be an object")
    gates = cfg["gates"]
    if not isinstance(gates, dict):
        raise ConfigError("config: gates must be an object")
    security = cfg.get("security", {})
    if not isinstance(security, dict) or not isinstance(
        security.get("required_gates", ["G5", "G6"]), list
    ):
        raise ConfigError("config: invalid security.required_gates")
    return {
        "config": cfg,
        "identities": identities,
        "gate_roles": gate_roles,
        "gates": gates,
        "security_gates": set(security.get("required_gates", ["G5", "G6"])),
    }


def resolve_identity(ctx: dict, raw_id) -> tuple[str | None, str | None]:
    """Return (canonical, role) accepting canonical id or alias; (None, None) if unknown."""
    if not isinstance(raw_id, str):
        return None, None
    identities = ctx["identities"]
    if raw_id in identities:
        return raw_id, identities[raw_id]["role"]
    for canonical, spec in identities.items():
        if raw_id in spec["aliases"]:
            return canonical, spec["role"]
    return None, None


def read_approved_spec_version(intent_dir: Path) -> str:
    spec = Path(intent_dir) / "spec.md"
    try:
        text = spec.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"spec.md unreadable: {exc}")
    matches = SPEC_VERSION_RE.findall(text)
    if len(matches) != 1:
        raise ConfigError(
            "spec.md: cannot parse a single '**Spec version:** vX.Y' header"
        )
    return matches[0]


def check_path_sha(
    path,
    sha,
    *,
    intent_dir: Path,
    repo_root: Path,
    label: str,
    findings: list[dict],
    allow_repo_prefix: bool = True,
) -> Path | None:
    """Validate a {path, sha256} reference; containment + symlink resolution."""
    if not isinstance(path, str) or not path:
        findings.append(
            {
                "rule": "PATH_INVALID",
                "detail": f"{label}: path must be a non-empty string",
            }
        )
        return None
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        findings.append(
            {
                "rule": "SHA256_FORMAT",
                "detail": f"{label}: sha256 must be 64 lowercase hex",
            }
        )
        return None
    if path.startswith("repo:"):
        if not allow_repo_prefix:
            findings.append(
                {
                    "rule": "PATH_INVALID",
                    "detail": f"{label}: repo: prefix not allowed here",
                }
            )
            return None
        rel = path[len("repo:") :]
        rel_path = Path(rel)
        if not rel or rel_path.is_absolute() or ".." in rel_path.parts:
            findings.append(
                {
                    "rule": "PATH_TRAVERSAL",
                    "detail": f"{label}: invalid repo path {path!r}",
                }
            )
            return None
        base = repo_root.resolve()
        candidate = repo_root / rel_path
    else:
        rel_path = Path(path)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            findings.append(
                {
                    "rule": "PATH_TRAVERSAL",
                    "detail": f"{label}: path must be relative without '..': {path!r}",
                }
            )
            return None
        base = intent_dir.resolve()
        candidate = intent_dir / rel_path
    try:
        resolved = candidate.resolve()
        resolved.relative_to(base)
    except (ValueError, RuntimeError, OSError):
        findings.append(
            {
                "rule": "PATH_OUTSIDE_ROOT",
                "detail": f"{label}: resolves outside allowed root: {path!r}",
            }
        )
        return None
    if not resolved.is_file():
        findings.append(
            {"rule": "FILE_MISSING", "detail": f"{label}: file not found: {path}"}
        )
        return None
    try:
        actual = _sha256_file(resolved)
    except OSError as exc:
        findings.append(
            {"rule": "FILE_UNREADABLE", "detail": f"{label}: {path}: {exc}"}
        )
        return None
    if actual != sha:
        findings.append(
            {
                "rule": "SHA256_MISMATCH",
                "detail": f"{label}: sha256 mismatch for {path}",
            }
        )
        return None
    return resolved


def check_pointer(
    ptr,
    *,
    intent_dir: Path,
    repo_root: Path,
    label: str,
    findings: list[dict],
    allow_repo_prefix: bool = True,
) -> Path | None:
    if not isinstance(ptr, dict) or set(ptr) != {"path", "sha256"}:
        findings.append(
            {
                "rule": "POINTER_INVALID",
                "detail": f"{label}: must be an object with exactly {{path, sha256}}",
            }
        )
        return None
    return check_path_sha(
        ptr["path"],
        ptr["sha256"],
        intent_dir=intent_dir,
        repo_root=repo_root,
        label=label,
        findings=findings,
        allow_repo_prefix=allow_repo_prefix,
    )


# ── party (actor / checker) validation ─────────────────────────────────


def _validate_party(
    ctx: dict,
    obj,
    *,
    label: str,
    gate: str,
    allowed_roles: list[str] | None,
    intent_dir: Path,
    findings: list[dict],
    canonical_required: bool = True,
) -> str | None:
    if not isinstance(obj, dict):
        findings.append(
            {"rule": "PARTY_INVALID", "detail": f"{label}: must be an object"}
        )
        return None
    extra = set(obj) - {"id", "role", "record"}
    if extra:
        findings.append(
            {
                "rule": "PARTY_UNKNOWN_FIELD",
                "detail": f"{label}: unknown fields {sorted(extra)}",
            }
        )
        return None
    if "id" not in obj or "role" not in obj or "record" not in obj:
        findings.append(
            {
                "rule": "PARTY_MISSING_FIELD",
                "detail": f"{label}: requires id, role, record",
            }
        )
        return None
    raw_id, role, record = obj["id"], obj["role"], obj["record"]
    canonical, reg_role = resolve_identity(ctx, raw_id)
    if canonical is None:
        findings.append(
            {
                "rule": "IDENTITY_UNKNOWN",
                "detail": f"{label}: unknown identity {raw_id!r}",
            }
        )
        return None
    if canonical_required and canonical != raw_id:
        findings.append(
            {
                "rule": "IDENTITY_NOT_CANONICAL",
                "detail": f"{label}: use canonical id {canonical!r} (got {raw_id!r})",
            }
        )
    if not isinstance(role, str) or role != reg_role:
        findings.append(
            {
                "rule": "ROLE_MISMATCH",
                "detail": f"{label}: role {role!r} != registry role {reg_role!r}",
            }
        )
    elif allowed_roles is not None and role not in allowed_roles:
        findings.append(
            {
                "rule": "ROLE_NOT_ALLOWED",
                "detail": f"{label}: role {role!r} not allowed for {gate}",
            }
        )
    if record is not None:
        check_pointer(
            record,
            intent_dir=intent_dir,
            repo_root=REPO_ROOT,
            label=f"{label}.record",
            findings=findings,
            allow_repo_prefix=False,
        )
    return canonical


def _gate_role_lists(ctx: dict, gate: str) -> tuple[list[str] | None, list[str] | None]:
    roles = ctx["gate_roles"].get(gate)
    if not isinstance(roles, dict):
        return None, None
    maker = roles.get("maker_roles")
    checker = roles.get("checker_roles")
    return (
        maker if isinstance(maker, list) else None,
        checker if isinstance(checker, list) else None,
    )


def _validate_actor_checker(
    ctx: dict,
    entry: dict,
    *,
    gate: str,
    intent_dir: Path,
    findings: list[dict],
) -> None:
    maker_roles, checker_roles = _gate_role_lists(ctx, gate)
    if maker_roles is None or checker_roles is None:
        findings.append(
            {
                "rule": "GATE_ROLES_MISSING",
                "detail": f"config gate_roles missing for {gate}",
            }
        )
    actor_id = _validate_party(
        ctx,
        entry.get("actor"),
        label="actor",
        gate=gate,
        allowed_roles=maker_roles,
        intent_dir=intent_dir,
        findings=findings,
    )
    checkers = entry.get("checker")
    if not isinstance(checkers, list) or not checkers:
        findings.append(
            {"rule": "CHECKER_INVALID", "detail": "checker must be a non-empty array"}
        )
        return
    checker_ids: list[str] = []
    for i, c in enumerate(checkers):
        cid = _validate_party(
            ctx,
            c,
            label=f"checker[{i}]",
            gate=gate,
            allowed_roles=checker_roles,
            intent_dir=intent_dir,
            findings=findings,
        )
        if cid:
            checker_list = checker_ids
            checker_list.append(cid)
    if actor_id is not None and actor_id in checker_ids:
        findings.append(
            {
                "rule": "SELF_APPROVAL",
                "detail": f"actor {actor_id!r} also appears in checker (maker != checker)",
            }
        )


# ── transition entry validation ────────────────────────────────────────


def _validate_transition_entry(
    entry,
    *,
    ctx: dict,
    intent_dir: Path,
    intent_name: str,
    spec_version: str,
    findings: list[dict],
    eval_date: date,
) -> None:
    if not isinstance(entry, dict):
        findings.append(
            {"rule": "ENTRY_NOT_OBJECT", "detail": "entry must be a JSON object"}
        )
        return
    unknown = set(entry) - TRANSITION_KNOWN
    if unknown:
        findings.append(
            {"rule": "UNKNOWN_FIELD", "detail": f"unknown field(s): {sorted(unknown)}"}
        )
        return
    missing = [k for k in TRANSITION_REQUIRED if k not in entry]
    if missing:
        findings.append(
            {"rule": "MISSING_FIELD", "detail": f"missing field(s): {missing}"}
        )
        return
    if isinstance(entry["schema_version"], bool) or entry["schema_version"] != 1:
        findings.append(
            {"rule": "SCHEMA_VERSION", "detail": "schema_version must be 1"}
        )
        return
    ts = _parse_ts(entry["ts"])
    rec = _parse_ts(entry["recorded_at"])
    if ts is None or rec is None:
        findings.append(
            {
                "rule": "TIMESTAMP_FORMAT",
                "detail": "ts/recorded_at must be ISO-8601 UTC (Z)",
            }
        )
        return
    if ts > rec:
        findings.append(
            {"rule": "TS_AFTER_RECORDED_AT", "detail": "ts must be <= recorded_at"}
        )
    if (
        not isinstance(entry["intent"], str)
        or not INTENT_RE.match(entry["intent"])
        or entry["intent"] != intent_name
    ):
        findings.append(
            {
                "rule": "INTENT_INVALID",
                "detail": f"intent must match INT-YYYYMMDD-NN and intent dir name ({intent_name!r})",
            }
        )
    gate = entry["gate"]
    if gate not in GATE_MAP:
        findings.append({"rule": "GATE_INVALID", "detail": f"unknown gate {gate!r}"})
        return
    exp_from, exp_to = GATE_MAP[gate]
    if entry["from"] != exp_from or entry["to"] != exp_to:
        findings.append(
            {
                "rule": "GATE_FROM_TO",
                "detail": f"{gate} must be {exp_from} -> {exp_to}",
            }
        )
    verdict = entry["verdict"]
    if verdict not in TRANSITION_VERDICTS:
        findings.append(
            {
                "rule": "VERDICT_INVALID",
                "detail": f"verdict must be one of {sorted(TRANSITION_VERDICTS)}",
            }
        )
    if entry["recorded_by"] not in RECORDED_BY:
        findings.append(
            {
                "rule": "RECORDED_BY_INVALID",
                "detail": "recorded_by must be writer|manual-bootstrap",
            }
        )
    _validate_actor_checker(
        ctx, entry, gate=gate, intent_dir=intent_dir, findings=findings
    )

    # security_record: shape check only here (full binding is P4-2)
    sec = entry.get("security_record")
    if sec is not None:
        if not isinstance(sec, dict):
            findings.append(
                {
                    "rule": "SECURITY_RECORD_INVALID",
                    "detail": "security_record must be null or {path, sha256}",
                }
            )
        elif set(sec) != {"path", "sha256"}:
            findings.append(
                {
                    "rule": "SECURITY_RECORD_INVALID",
                    "detail": "security_record must have exactly path+sha256",
                }
            )
        elif not isinstance(sec["path"], str) or not sec["path"]:
            findings.append(
                {
                    "rule": "SECURITY_RECORD_INVALID",
                    "detail": "security_record.path invalid",
                }
            )
        elif not isinstance(sec["sha256"], str) or not SHA256_RE.match(sec["sha256"]):
            findings.append(
                {
                    "rule": "SECURITY_RECORD_INVALID",
                    "detail": "security_record.sha256 invalid",
                }
            )

    # artifacts
    artifacts = entry["artifacts"]
    if not isinstance(artifacts, list) or not artifacts:
        findings.append(
            {
                "rule": "ARTIFACTS_INVALID",
                "detail": "artifacts must be a non-empty array",
            }
        )
    else:
        for i, art in enumerate(artifacts):
            check_pointer(
                art,
                intent_dir=intent_dir,
                repo_root=REPO_ROOT,
                label=f"artifacts[{i}]",
                findings=findings,
            )

    # refs
    refs = entry["refs"]
    if not isinstance(refs, dict) or set(refs) != {"pr", "head", "ci_run"}:
        findings.append(
            {"rule": "REFS_INVALID", "detail": "refs must be {pr, head, ci_run}"}
        )
    else:
        pr, head, ci_run = refs["pr"], refs["head"], refs["ci_run"]
        if pr is not None and (isinstance(pr, bool) or not isinstance(pr, int)):
            findings.append(
                {"rule": "REFS_INVALID", "detail": "refs.pr must be int or null"}
            )
        if ci_run is not None and (
            isinstance(ci_run, bool) or not isinstance(ci_run, int)
        ):
            findings.append(
                {"rule": "REFS_INVALID", "detail": "refs.ci_run must be int or null"}
            )
        if head is not None and not (isinstance(head, str) and HEAD_SHA_RE.match(head)):
            findings.append(
                {
                    "rule": "REFS_HEAD_INVALID",
                    "detail": "refs.head must be 40-hex lowercase or null",
                }
            )
        # N=4 G3 gate + N=5 G2 gate: refs.head required for automated
        # G3/G2 pass when automated (gate-created). Legacy/pre-gate manual
        # writer passes (automation null) keep validating so closed intents
        # and the current intent's G2 transition stay valid (AC-18).
        needs_head = gate in ("G4", "G5", "G6") or (
            gate in ("G3", "G2") and entry.get("automation") is not None
        )
        if needs_head and verdict == "pass":
            if not (isinstance(head, str) and HEAD_SHA_RE.match(head)):
                findings.append(
                    {
                        "rule": "REFS_HEAD_REQUIRED",
                        "detail": f"{gate} pass requires refs.head (40-hex)",
                    }
                )

    if entry["approval"] is not None:
        _validate_approval(
            entry["approval"],
            gate=gate,
            ctx=ctx,
            intent_dir=intent_dir,
            findings=findings,
            eval_date=eval_date,
        )

    # automation
    automation = entry["automation"]
    if automation is not None:
        allowed = {
            "name",
            "version",
            "script_sha256",
            "invoked_by",
            "attempts_log_sha256",
        }
        if not isinstance(automation, dict):
            findings.append(
                {
                    "rule": "AUTOMATION_INVALID",
                    "detail": "automation must be null or an object",
                }
            )
        elif set(automation) - allowed:
            findings.append(
                {
                    "rule": "AUTOMATION_INVALID",
                    "detail": f"unknown automation fields {sorted(set(automation) - allowed)}",
                }
            )
        elif not {"name", "version", "script_sha256", "invoked_by"} <= set(automation):
            findings.append(
                {
                    "rule": "AUTOMATION_INVALID",
                    "detail": "automation requires name, version, script_sha256, invoked_by",
                }
            )
        else:
            if not isinstance(automation["name"], str) or not automation["name"]:
                findings.append(
                    {"rule": "AUTOMATION_INVALID", "detail": "automation.name invalid"}
                )
            if not isinstance(automation["version"], str) or not automation["version"]:
                findings.append(
                    {
                        "rule": "AUTOMATION_INVALID",
                        "detail": "automation.version invalid",
                    }
                )
            if not isinstance(automation["script_sha256"], str) or not SHA256_RE.match(
                automation["script_sha256"]
            ):
                findings.append(
                    {
                        "rule": "AUTOMATION_INVALID",
                        "detail": "automation.script_sha256 must be 64-hex",
                    }
                )
            inv = automation["invoked_by"]
            canonical, _ = resolve_identity(ctx, inv)
            if canonical is None:
                findings.append(
                    {
                        "rule": "IDENTITY_UNKNOWN",
                        "detail": f"automation.invoked_by unknown {inv!r}",
                    }
                )
            elif canonical != inv:
                findings.append(
                    {
                        "rule": "IDENTITY_NOT_CANONICAL",
                        "detail": f"automation.invoked_by must be canonical {canonical!r}",
                    }
                )
            als = automation.get("attempts_log_sha256")
            if als is not None and (
                not isinstance(als, str) or not SHA256_RE.match(als)
            ):
                findings.append(
                    {
                        "rule": "AUTOMATION_INVALID",
                        "detail": "automation.attempts_log_sha256 must be 64-hex or null",
                    }
                )

    # recorded_by / automation consistency
    if entry["recorded_by"] == "manual-bootstrap" and automation is not None:
        findings.append(
            {
                "rule": "BOOTSTRAP_AUTOMATION",
                "detail": "manual-bootstrap entries must have automation: null",
            }
        )

    # supersedes
    supersedes = entry["supersedes"]
    if verdict == "pass":
        if supersedes is not None:
            findings.append(
                {
                    "rule": "SUPERSEDES_INVALID",
                    "detail": "supersedes must be null for verdict=pass",
                }
            )
    elif verdict == "superseded":
        if not isinstance(supersedes, dict) or set(supersedes) != {"sha256"}:
            findings.append(
                {
                    "rule": "SUPERSEDES_INVALID",
                    "detail": "verdict=superseded requires supersedes {sha256}",
                }
            )
        elif not isinstance(supersedes["sha256"], str) or not SHA256_RE.match(
            supersedes["sha256"]
        ):
            findings.append(
                {
                    "rule": "SUPERSEDES_INVALID",
                    "detail": "supersedes.sha256 must be 64-hex",
                }
            )

    # prior_attempts shape
    prior = entry["prior_attempts"]
    if not isinstance(prior, list):
        findings.append(
            {
                "rule": "PRIOR_ATTEMPTS_INVALID",
                "detail": "prior_attempts must be an array",
            }
        )
    else:
        for i, ref in enumerate(prior):
            if (
                not isinstance(ref, dict)
                or set(ref) != {"attempt_id", "entry_sha256"}
                or not isinstance(ref["attempt_id"], str)
                or not isinstance(ref["entry_sha256"], str)
                or not SHA256_RE.match(ref["entry_sha256"])
            ):
                findings.append(
                    {
                        "rule": "PRIOR_ATTEMPTS_INVALID",
                        "detail": f"prior_attempts[{i}] invalid",
                    }
                )
        if entry["recorded_by"] == "manual-bootstrap" and prior:
            findings.append(
                {
                    "rule": "PRIOR_ATTEMPTS_INVALID",
                    "detail": "manual-bootstrap entries must have prior_attempts: []",
                }
            )

    # P4-1 AC-9: automated G2/G3/G4/G5/G6 pass must be backed by structured records
    if (
        verdict == "pass"
        and automation is not None
        and gate in ("G2", "G3", "G4", "G5", "G6")
    ):
        _check_automated_records(
            entry,
            gate=gate,
            ctx=ctx,
            intent_dir=intent_dir,
            approved_spec_version=spec_version,
            findings=findings,
        )

    # P4-2 AC-12/13: security_record enforcement for required gates (verdict pass only)
    if verdict == "pass" and gate in ctx["security_gates"]:
        _check_security_record(
            entry,
            gate=gate,
            ctx=ctx,
            intent_dir=intent_dir,
            approved_spec_version=spec_version,
            findings=findings,
        )

    # note optional
    if "note" in entry and not isinstance(entry["note"], str):
        findings.append({"rule": "NOTE_INVALID", "detail": "note must be a string"})


# ── attempt entry validation ───────────────────────────────────────────


def _validate_attempt_entry(
    entry,
    *,
    ctx: dict,
    intent_dir: Path,
    intent_name: str,
    expected_attempt_id: str,
    findings: list[dict],
) -> None:
    if not isinstance(entry, dict):
        findings.append(
            {"rule": "ENTRY_NOT_OBJECT", "detail": "attempt must be a JSON object"}
        )
        return
    unknown = set(entry) - set(ATTEMPT_REQUIRED)
    if unknown:
        findings.append(
            {"rule": "UNKNOWN_FIELD", "detail": f"unknown field(s): {sorted(unknown)}"}
        )
        return
    missing = [k for k in ATTEMPT_REQUIRED if k not in entry]
    if missing:
        findings.append(
            {"rule": "MISSING_FIELD", "detail": f"missing field(s): {missing}"}
        )
        return
    if isinstance(entry["schema_version"], bool) or entry["schema_version"] != 1:
        findings.append(
            {"rule": "SCHEMA_VERSION", "detail": "schema_version must be 1"}
        )
        return
    ts = _parse_ts(entry["ts"])
    rec = _parse_ts(entry["recorded_at"])
    if ts is None or rec is None:
        findings.append(
            {
                "rule": "TIMESTAMP_FORMAT",
                "detail": "ts/recorded_at must be ISO-8601 UTC (Z)",
            }
        )
        return
    if ts > rec:
        findings.append(
            {"rule": "TS_AFTER_RECORDED_AT", "detail": "ts must be <= recorded_at"}
        )
    if (
        not isinstance(entry["intent"], str)
        or not INTENT_RE.match(entry["intent"])
        or entry["intent"] != intent_name
    ):
        findings.append({"rule": "INTENT_INVALID", "detail": "intent mismatch"})
    gate = entry["gate"]
    if gate not in GATE_MAP:
        findings.append({"rule": "GATE_INVALID", "detail": f"unknown gate {gate!r}"})
        return
    exp_from, exp_to = GATE_MAP[gate]
    if entry["from"] != exp_from or entry["to"] != exp_to:
        findings.append(
            {"rule": "GATE_FROM_TO", "detail": f"{gate} must be {exp_from} -> {exp_to}"}
        )
    if entry["verdict"] not in ATTEMPT_VERDICTS:
        findings.append(
            {
                "rule": "VERDICT_INVALID",
                "detail": f"attempt verdict must be one of {sorted(ATTEMPT_VERDICTS)}",
            }
        )
    if entry["attempt_id"] != expected_attempt_id:
        findings.append(
            {
                "rule": "ATTEMPT_ID_INVALID",
                "detail": f"attempt_id must be {expected_attempt_id!r} (sequential max+1; got {entry['attempt_id']!r})",
            }
        )
    findings_list = entry["findings"]
    if not isinstance(findings_list, list):
        findings.append(
            {"rule": "FINDINGS_INVALID", "detail": "findings must be an array"}
        )
    else:
        for i, f in enumerate(findings_list):
            if not isinstance(f, dict) or not {
                "code",
                "severity",
                "blocking",
                "detail",
                "evidence_ref",
            } <= set(f):
                findings.append(
                    {
                        "rule": "FINDINGS_INVALID",
                        "detail": f"findings[{i}] missing required fields",
                    }
                )
            elif not isinstance(f["blocking"], bool):
                findings.append(
                    {
                        "rule": "FINDINGS_INVALID",
                        "detail": f"findings[{i}].blocking must be bool",
                    }
                )

    inputs = entry["inputs"]
    if not isinstance(inputs, dict) or set(inputs) != {"facts", "head_sha", "pr"}:
        findings.append(
            {"rule": "INPUTS_INVALID", "detail": "inputs must be {facts, head_sha, pr}"}
        )
    else:
        check_pointer(
            inputs["facts"],
            intent_dir=intent_dir,
            repo_root=REPO_ROOT,
            label="inputs.facts",
            findings=findings,
        )
        if not isinstance(inputs["head_sha"], str) or not HEAD_SHA_RE.match(
            inputs["head_sha"]
        ):
            findings.append(
                {
                    "rule": "INPUTS_INVALID",
                    "detail": "inputs.head_sha must be 40-hex lowercase",
                }
            )
        if inputs["pr"] is not None and (
            isinstance(inputs["pr"], bool) or not isinstance(inputs["pr"], int)
        ):
            findings.append(
                {"rule": "INPUTS_INVALID", "detail": "inputs.pr must be int or null"}
            )
    check_pointer(
        entry["assessment_report"],
        intent_dir=intent_dir,
        repo_root=REPO_ROOT,
        label="assessment_report",
        findings=findings,
    )

    automation = entry["automation"]
    allowed_auto = {"name", "version", "script_sha256", "invoked_by"}
    if not isinstance(automation, dict):
        findings.append(
            {"rule": "AUTOMATION_INVALID", "detail": "automation must be an object"}
        )
    elif set(automation) != allowed_auto:
        findings.append(
            {
                "rule": "AUTOMATION_INVALID",
                "detail": "automation must have name, version, script_sha256, invoked_by",
            }
        )
    else:
        if not isinstance(automation["name"], str) or not automation["name"]:
            findings.append(
                {"rule": "AUTOMATION_INVALID", "detail": "automation.name invalid"}
            )
        if not isinstance(automation["version"], str) or not automation["version"]:
            findings.append(
                {"rule": "AUTOMATION_INVALID", "detail": "automation.version invalid"}
            )
        if not isinstance(automation["script_sha256"], str) or not SHA256_RE.match(
            automation["script_sha256"]
        ):
            findings.append(
                {
                    "rule": "AUTOMATION_INVALID",
                    "detail": "automation.script_sha256 must be 64-hex",
                }
            )
        inv = automation["invoked_by"]
        canonical, _ = resolve_identity(ctx, inv)
        if canonical is None:
            findings.append(
                {
                    "rule": "IDENTITY_UNKNOWN",
                    "detail": f"automation.invoked_by unknown {inv!r}",
                }
            )
        elif canonical != inv:
            findings.append(
                {
                    "rule": "IDENTITY_NOT_CANONICAL",
                    "detail": f"automation.invoked_by must be canonical {canonical!r}",
                }
            )

    _validate_actor_checker(
        ctx, entry, gate=gate, intent_dir=intent_dir, findings=findings
    )

    artifacts = entry["artifacts"]
    if not isinstance(artifacts, list) or not artifacts:
        findings.append(
            {
                "rule": "ARTIFACTS_INVALID",
                "detail": "artifacts must be a non-empty array",
            }
        )
    else:
        for i, art in enumerate(artifacts):
            check_pointer(
                art,
                intent_dir=intent_dir,
                repo_root=REPO_ROOT,
                label=f"artifacts[{i}]",
                findings=findings,
            )


# ── JSONL / replay ─────────────────────────────────────────────────────


def _parse_jsonl_bytes(data: bytes, label: str):
    if data == b"":
        return []
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines = lines[:-1]
    out = []
    for i, raw in enumerate(lines, 1):
        try:
            obj = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ConfigError(f"{label}: invalid JSON on line {i}: {exc}")
        out.append((raw, obj))
    return out


def _is_legacy(raw_entries) -> bool:
    if not raw_entries:
        return False
    return all(
        isinstance(obj, dict) and "schema_version" not in obj for _, obj in raw_entries
    )


def _replay_chain(entries: list[dict]):
    findings: list[dict] = []
    superseded_set: set[str] = set()
    for e in entries:
        obj = e["obj"]
        if not isinstance(obj, dict) or obj.get("verdict") != "superseded":
            continue
        sup = obj.get("supersedes")
        if not isinstance(sup, dict) or set(sup) != {"sha256"}:
            findings.append({"rule": "SUPERSEDES_INVALID", "line": e["line"]})
            continue
        target_sha = sup["sha256"]
        target = next((x for x in entries if x["sha"] == target_sha), None)
        if target is None:
            findings.append(
                {
                    "rule": "SUPERSEDES_MISSING",
                    "line": e["line"],
                    "detail": "target line not found",
                }
            )
            continue
        t_obj = target["obj"]
        if not isinstance(t_obj, dict) or t_obj.get("verdict") != "pass":
            findings.append(
                {
                    "rule": "SUPERSEDES_NOT_PASS",
                    "line": e["line"],
                    "detail": "target is not a pass entry",
                }
            )
            continue
        if t_obj.get("gate") != obj.get("gate"):
            findings.append(
                {
                    "rule": "SUPERSEDES_WRONG_GATE",
                    "line": e["line"],
                    "detail": "target gate differs",
                }
            )
            continue
        if target_sha in superseded_set:
            findings.append(
                {
                    "rule": "SUPERSEDES_DUPLICATE",
                    "line": e["line"],
                    "detail": "target already superseded",
                }
            )
            continue
        superseded_set.add(target_sha)

    active = [
        e
        for e in entries
        if isinstance(e["obj"], dict)
        and e["obj"].get("verdict") == "pass"
        and e["sha"] not in superseded_set
    ]
    seen_gates: set[str] = set()
    prev_to = None
    for i, e in enumerate(active):
        obj = e["obj"]
        gate = obj.get("gate")
        if i == 0:
            if not (
                gate == "G0" and obj.get("from") == "idea" and obj.get("to") == "intent"
            ):
                findings.append(
                    {
                        "rule": "CHAIN_START",
                        "line": e["line"],
                        "detail": "first active entry must be G0 idea->intent",
                    }
                )
        elif obj.get("from") != prev_to:
            findings.append(
                {
                    "rule": "SEQUENCE_GAP",
                    "line": e["line"],
                    "detail": f"from {obj.get('from')!r} != cursor {prev_to!r}",
                }
            )
        if gate in seen_gates:
            findings.append(
                {
                    "rule": "DUPLICATE_GATE",
                    "line": e["line"],
                    "detail": f"duplicate active gate {gate}",
                }
            )
        seen_gates.add(gate)
        prev_to = obj.get("to")
    cursor = active[-1]["obj"].get("to") if active else "idea"
    return findings, active, cursor


# ── attempts validation core ───────────────────────────────────────────


def _expected_attempt_ids(entries_objs: list[dict]) -> list[str]:
    counters: dict[tuple[str, str], int] = {}
    expected: list[str] = []
    for obj in entries_objs:
        if not isinstance(obj, dict):
            expected.append("")
            continue
        intent = obj.get("intent", "")
        gate = obj.get("gate", "")
        key = (intent, gate)
        counters[key] = counters.get(key, 0) + 1
        expected.append(f"{intent}-{gate}-{counters[key]}")
    return expected


def _validate_attempts_docs(
    ctx: dict, intent_dir: Path, raw_entries
) -> tuple[list[dict], list[dict]]:
    """Validate attempt entries; returns (findings, entries_meta)."""
    intent_name = intent_dir.name
    findings: list[dict] = []
    entries_meta: list[dict] = []
    objs = [obj for _, obj in raw_entries]
    expected_ids = _expected_attempt_ids(objs)
    prev_rec = None
    for idx, ((raw, obj), expected_id) in enumerate(zip(raw_entries, expected_ids), 1):
        line_findings: list[dict] = []
        _validate_attempt_entry(
            obj,
            ctx=ctx,
            intent_dir=intent_dir,
            intent_name=intent_name,
            expected_attempt_id=expected_id,
            findings=line_findings,
        )
        if isinstance(obj, dict):
            rec = _parse_ts(obj.get("recorded_at"))
            if rec and prev_rec and rec < prev_rec:
                line_findings.append(
                    {
                        "rule": "RECORDED_AT_DECREASING",
                        "detail": "recorded_at must be non-decreasing",
                    }
                )
            if rec and (prev_rec is None or rec > prev_rec):
                prev_rec = rec
            # duplicate attempt_id detection inside file
            if (
                isinstance(obj.get("attempt_id"), str)
                and obj.get("attempt_id") != expected_id
            ):
                if any(f["rule"] == "ATTEMPT_ID_INVALID" for f in line_findings):
                    pass
        for f in line_findings:
            f.setdefault("line", idx)
        findings.extend(line_findings)
        entries_meta.append(
            {"raw": raw, "obj": obj, "sha": _sha256_bytes(raw), "line": idx}
        )
    return findings, entries_meta


def _check_attempts_cross_link(
    *,
    findings: list[dict],
    transition_entries: list[dict],
    attempts_entries: list[dict] | None,
    attempts_file_sha: str | None,
    attempts_file_missing: bool,
) -> None:
    """Validate prior_attempts / automation.attempts_log_sha256 cross-links."""
    attempts_by_id: dict[str, dict] = {}
    if attempts_entries is not None:
        for a in attempts_entries:
            obj = a["obj"]
            if isinstance(obj, dict) and isinstance(obj.get("attempt_id"), str):
                attempts_by_id[obj["attempt_id"]] = a
    attempts_nonempty = bool(attempts_entries)

    for e in transition_entries:
        obj = e.get("obj")
        if not isinstance(obj, dict):
            continue
        if obj.get("verdict") != "pass":
            continue
        line = e.get("line")
        prior = obj.get("prior_attempts")
        if isinstance(prior, list):
            for ref in prior:
                if not isinstance(ref, dict):
                    continue
                aid = ref.get("attempt_id")
                esha = ref.get("entry_sha256")
                if attempts_file_missing or aid not in attempts_by_id:
                    findings.append(
                        {
                            "rule": "ATTEMPT_MISSING",
                            "line": line,
                            "detail": f"prior attempt not found: {aid!r}",
                        }
                    )
                    continue
                target = attempts_by_id[aid]
                t_obj = target["obj"]
                if (
                    t_obj.get("intent") != obj.get("intent")
                    or t_obj.get("gate") != obj.get("gate")
                    or target["sha"] != esha
                ):
                    findings.append(
                        {
                            "rule": "PRIOR_ATTEMPT_SHA_MISMATCH",
                            "line": line,
                            "detail": f"prior attempt {aid!r} entry_sha256 mismatch",
                        }
                    )
        automation = obj.get("automation")
        if isinstance(automation, dict):
            als = automation.get("attempts_log_sha256")
            if als is not None:
                if attempts_file_missing:
                    findings.append(
                        {
                            "rule": "ATTEMPTS_LOG_MISSING",
                            "line": line,
                            "detail": "attempts log referenced but missing",
                        }
                    )
                elif attempts_file_sha != als:
                    findings.append(
                        {
                            "rule": "ATTEMPTS_LOG_SHA_MISMATCH",
                            "line": line,
                            "detail": "attempts_log_sha256 mismatch",
                        }
                    )
            elif attempts_nonempty:
                findings.append(
                    {
                        "rule": "ATTEMPTS_LOG_SHA_MISMATCH",
                        "line": line,
                        "detail": "attempts log exists but automation.attempts_log_sha256 is null",
                    }
                )


# ── validation entry points ────────────────────────────────────────────


def _validate_transitions_bytes(
    ctx: dict,
    intent_dir: Path,
    data: bytes,
    *,
    attempts_present: bool,
    eval_date: date | None = None,
) -> tuple[int, dict]:
    """Validate transitions JSONL bytes. Raises ConfigError on unreadable/corrupt."""
    raw_entries = _parse_jsonl_bytes(data, "transitions.jsonl")
    if _is_legacy(raw_entries):
        legacy_findings = [
            f"line {i}: legacy schema (no schema_version)"
            for i, _ in enumerate(raw_entries, 1)
        ]
        return 0, {
            "ok": True,
            "legacy": True,
            "findings": [],
            "legacy_findings": legacy_findings,
            "entries": len(raw_entries),
        }
    spec_version = read_approved_spec_version(intent_dir)
    if eval_date is None:
        eval_date = datetime.now(timezone.utc).date()
    intent_name = intent_dir.name
    findings: list[dict] = []
    entries_meta: list[dict] = []
    prev_rec = None
    for idx, (raw, obj) in enumerate(raw_entries, 1):
        line_findings: list[dict] = []
        _validate_transition_entry(
            obj,
            ctx=ctx,
            intent_dir=intent_dir,
            intent_name=intent_name,
            spec_version=spec_version,
            findings=line_findings,
            eval_date=eval_date,
        )
        if isinstance(obj, dict):
            rec = _parse_ts(obj.get("recorded_at"))
            if rec and prev_rec and rec < prev_rec:
                line_findings.append(
                    {
                        "rule": "RECORDED_AT_DECREASING",
                        "detail": "recorded_at must be non-decreasing",
                    }
                )
            if rec and (prev_rec is None or rec > prev_rec):
                prev_rec = rec
        for f in line_findings:
            f.setdefault("line", idx)
        findings.extend(line_findings)
        entries_meta.append(
            {"raw": raw, "obj": obj, "sha": _sha256_bytes(raw), "line": idx}
        )

    active: list[dict] = []
    cursor = "idea"
    if not findings:
        chain_findings, active, cursor = _replay_chain(entries_meta)
        findings.extend(chain_findings)

    attempts_path = intent_dir / "automation" / "gate-attempts.jsonl"
    attempts_entries: list[dict] | None = None
    attempts_sha: str | None = None
    attempts_missing = False
    if attempts_path.exists():
        try:
            attempts_bytes = attempts_path.read_bytes()
        except OSError as exc:
            raise ConfigError(f"attempts log unreadable: {exc}")
        attempts_raw = _parse_jsonl_bytes(attempts_bytes, "gate-attempts.jsonl")
        attempts_sha = _sha256_bytes(attempts_bytes)
        a_findings, attempts_entries = _validate_attempts_docs(
            ctx, intent_dir, attempts_raw
        )
        # attempts findings attach to validate result as well
        for f in a_findings:
            f.setdefault("source", "attempts")
        findings.extend(a_findings)
    else:
        attempts_missing = True
        for e in entries_meta:
            obj = e["obj"]
            if not isinstance(obj, dict):
                continue
            automation = obj.get("automation")
            if (
                isinstance(automation, dict)
                and automation.get("attempts_log_sha256") is not None
            ):
                raise ConfigError("attempts log referenced but missing (fail-closed)")

    _check_attempts_cross_link(
        findings=findings,
        transition_entries=entries_meta,
        attempts_entries=attempts_entries,
        attempts_file_sha=attempts_sha,
        attempts_file_missing=attempts_missing,
    )

    ok = not findings
    result = {
        "ok": ok,
        "legacy": False,
        "findings": findings,
        "entries": len(entries_meta),
        "active": [
            {"gate": a["obj"]["gate"], "line": a["line"], "line_sha256": a["sha"]}
            for a in active
        ],
        "cursor": cursor,
    }
    return (0 if ok else 1), result


def _validate_attempts_file(ctx: dict, intent_dir: Path) -> tuple[int, dict]:
    path = intent_dir / "automation" / "gate-attempts.jsonl"
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ConfigError(f"attempts log unreadable: {exc}")
    raw_entries = _parse_jsonl_bytes(data, "gate-attempts.jsonl")
    findings, entries_meta = _validate_attempts_docs(ctx, intent_dir, raw_entries)
    ok = not findings
    return (0 if ok else 1), {
        "ok": ok,
        "findings": findings,
        "attempts": len(entries_meta),
    }


RECORD_REQUIRED = (
    "schema_version",
    "intent",
    "gate",
    "verifier",
    "maker",
    "verdict",
    "head_sha",
    "spec_version",
    "checked_at",
    "findings",
    "artifacts",
)
RECORD_OPTIONAL = (
    "severity_max",
    "unresolved_high_critical",
    "red",
    "green",
    "self_test",
    "scope",
    "secret_scan",
    "risk",
)
SEVERITY_MAX = {"none", "low", "medium", "high", "critical"}
RECORD_KNOWN = set(RECORD_REQUIRED) | set(RECORD_OPTIONAL)
RECORD_VERDICTS = {"pass", "pass-with-notes", "needs-fix", "veto"}


def _validate_red_green_record(
    rec: dict,
    *,
    artifact_root: Path,
    findings: list[dict],
    label: str,
) -> None:
    """Shape-validate optional G5 QA-record red/green blocks (N=1).

    INT-20261215-03: QA verdict records at G5 carry `red` (exit_code != 0) and
    `green` (exit_code == 0) commits + log pointers. Exit-code semantics are
    enforced by the G5 gate; the writer validates shape + log pointer integrity.
    """
    for key, required, optional in (
        ("red", {"commit", "command", "log", "exit_code"}, set()),
        ("green", {"commit", "log", "exit_code"}, {"command"}),
    ):
        if key not in rec:
            continue
        block = rec[key]
        if not isinstance(block, dict):
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN",
                    "detail": f"{label}.{key} must be an object",
                }
            )
            continue
        keys = set(block)
        if not required <= keys or keys - required - optional:
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN",
                    "detail": f"{label}.{key} fields must be {sorted(required | optional)} (got {sorted(keys)})",
                }
            )
            continue
        commit = block.get("commit")
        if not isinstance(commit, str) or not HEAD_SHA_RE.match(commit):
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN_COMMIT",
                    "detail": f"{label}.{key}.commit must be 40-hex lowercase",
                }
            )
        exit_code = block.get("exit_code")
        if isinstance(exit_code, bool) or not isinstance(exit_code, int):
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN_EXIT",
                    "detail": f"{label}.{key}.exit_code must be int",
                }
            )
        if "command" in block and (
            not isinstance(block["command"], str) or not block["command"].strip()
        ):
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN_COMMAND",
                    "detail": f"{label}.{key}.command must be a non-empty string",
                }
            )
        log_ptr = block.get("log")
        if not isinstance(log_ptr, dict) or set(log_ptr) != {"path", "sha256"}:
            findings.append(
                {
                    "rule": "RECORD_RED_GREEN_LOG",
                    "detail": f"{label}.{key}.log must be an object with exactly {{path, sha256}}",
                }
            )
            continue
        check_pointer(
            log_ptr,
            intent_dir=artifact_root,
            repo_root=REPO_ROOT,
            label=f"{label}.{key}.log",
            findings=findings,
            allow_repo_prefix=False,
        )


def _validate_g4_record_blocks(
    rec: dict,
    *,
    ctx: dict,
    artifact_root: Path,
    findings: list[dict],
    label: str,
) -> None:
    """Shape-validate optional G4 QA-acceptance blocks (N=2).

    self_test / secret_scan: {command, commit, exit_code, log} with exit_code == 0
    (integer, not bool) and log pointer inside the intent dir.
    scope: {plan_match, deviations[]} with unique ids, recorded_in pointers inside
    the intent dir, and canonical CTO approved_by.
    """
    for key, rule in (
        ("self_test", "RECORD_G4_SELF_TEST"),
        ("secret_scan", "RECORD_G4_SECRET_SCAN"),
    ):
        if key not in rec:
            continue
        block = rec[key]
        if not isinstance(block, dict):
            findings.append(
                {"rule": rule, "detail": f"{label}.{key} must be an object"}
            )
            continue
        required = {"command", "commit", "exit_code", "log"}
        keys = set(block)
        if keys != required:
            findings.append(
                {
                    "rule": rule,
                    "detail": f"{label}.{key} fields must be {sorted(required)} (got {sorted(keys)})",
                }
            )
            continue
        command = block.get("command")
        if not isinstance(command, str) or not command.strip():
            findings.append(
                {
                    "rule": f"{rule}_COMMAND",
                    "detail": f"{label}.{key}.command must be a non-empty string",
                }
            )
        commit = block.get("commit")
        if not isinstance(commit, str) or not HEAD_SHA_RE.match(commit):
            findings.append(
                {
                    "rule": f"{rule}_COMMIT",
                    "detail": f"{label}.{key}.commit must be 40-hex lowercase",
                }
            )
        exit_code = block.get("exit_code")
        if (
            isinstance(exit_code, bool)
            or not isinstance(exit_code, int)
            or exit_code != 0
        ):
            findings.append(
                {
                    "rule": f"{rule}_EXIT",
                    "detail": f"{label}.{key}.exit_code must be integer 0",
                }
            )
        log_ptr = block.get("log")
        if not isinstance(log_ptr, dict) or set(log_ptr) != {"path", "sha256"}:
            findings.append(
                {
                    "rule": f"{rule}_LOG",
                    "detail": f"{label}.{key}.log must be an object with exactly {{path, sha256}}",
                }
            )
        else:
            check_pointer(
                log_ptr,
                intent_dir=artifact_root,
                repo_root=REPO_ROOT,
                label=f"{label}.{key}.log",
                findings=findings,
                allow_repo_prefix=False,
            )

    if "scope" not in rec:
        return
    scope = rec["scope"]
    if not isinstance(scope, dict):
        findings.append(
            {"rule": "RECORD_G4_SCOPE", "detail": f"{label}.scope must be an object"}
        )
        return
    if set(scope) != {"plan_match", "deviations"}:
        findings.append(
            {
                "rule": "RECORD_G4_SCOPE",
                "detail": f"{label}.scope fields must be ['deviations', 'plan_match'] (got {sorted(scope)})",
            }
        )
        return
    if not isinstance(scope.get("plan_match"), bool):
        findings.append(
            {
                "rule": "RECORD_G4_SCOPE_PLAN_MATCH",
                "detail": f"{label}.scope.plan_match must be boolean",
            }
        )
    deviations = scope.get("deviations")
    if not isinstance(deviations, list):
        findings.append(
            {
                "rule": "RECORD_G4_SCOPE_DEVIATIONS",
                "detail": f"{label}.scope.deviations must be an array",
            }
        )
        return
    seen_ids: set[str] = set()
    for i, dev in enumerate(deviations):
        dlabel = f"{label}.scope.deviations[{i}]"
        if not isinstance(dev, dict) or set(dev) != {
            "id",
            "summary",
            "recorded_in",
            "approved_by",
        }:
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION",
                    "detail": f"{dlabel} must be an object with exactly id, summary, recorded_in, approved_by",
                }
            )
            continue
        dev_id = dev.get("id")
        if not isinstance(dev_id, str) or not dev_id.strip():
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_ID",
                    "detail": f"{dlabel}.id must be a non-empty string",
                }
            )
        elif dev_id in seen_ids:
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_ID",
                    "detail": f"{dlabel}.id duplicate {dev_id!r}",
                }
            )
        else:
            seen_ids.add(dev_id)
        summary = dev.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_SUMMARY",
                    "detail": f"{dlabel}.summary must be a non-empty string",
                }
            )
        rec_ptr = dev.get("recorded_in")
        if not isinstance(rec_ptr, dict) or set(rec_ptr) != {"path", "sha256"}:
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_RECORDED_IN",
                    "detail": f"{dlabel}.recorded_in must be an object with exactly {{path, sha256}}",
                }
            )
        else:
            check_pointer(
                rec_ptr,
                intent_dir=artifact_root,
                repo_root=REPO_ROOT,
                label=f"{dlabel}.recorded_in",
                findings=findings,
                allow_repo_prefix=False,
            )
        approved = dev.get("approved_by")
        if not isinstance(approved, dict) or set(approved) != {"id", "role"}:
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_APPROVED_BY",
                    "detail": f"{dlabel}.approved_by must be {{id, role}}",
                }
            )
            continue
        raw_id, role = approved.get("id"), approved.get("role")
        if not isinstance(raw_id, str) or raw_id not in ctx["identities"]:
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_APPROVED_BY",
                    "detail": f"{dlabel}.approved_by.id must be canonical identity (got {raw_id!r})",
                }
            )
            continue
        reg_role = ctx["identities"][raw_id]["role"]
        if role != reg_role or reg_role != "cto":
            findings.append(
                {
                    "rule": "RECORD_G4_DEVIATION_APPROVED_BY",
                    "detail": f"{dlabel}.approved_by must be a cto identity (role {role!r}, registry {reg_role!r})",
                }
            )


def _validate_record_doc(
    rec,
    *,
    ctx: dict,
    artifact_root: Path,
    findings: list[dict],
    label: str = "record",
) -> bool:
    """Validate review-record v1 (object form verifier/maker). Returns True if valid."""
    start = len(findings)
    if not isinstance(rec, dict):
        findings.append(
            {"rule": "RECORD_INVALID", "detail": f"{label}: must be a JSON object"}
        )
        return False
    unknown = set(rec) - RECORD_KNOWN
    if unknown:
        findings.append(
            {
                "rule": "RECORD_UNKNOWN_FIELD",
                "detail": f"{label}: unknown fields {sorted(unknown)}",
            }
        )
        return False
    missing = [k for k in RECORD_REQUIRED if k not in rec]
    if missing:
        findings.append(
            {"rule": "RECORD_MISSING_FIELD", "detail": f"{label}: missing {missing}"}
        )
        return False
    if isinstance(rec["schema_version"], bool) or rec["schema_version"] != 1:
        findings.append(
            {
                "rule": "RECORD_SCHEMA_VERSION",
                "detail": f"{label}: schema_version must be 1",
            }
        )
        return False
    if not isinstance(rec["intent"], str) or not INTENT_RE.match(rec["intent"]):
        findings.append({"rule": "RECORD_INTENT", "detail": f"{label}: invalid intent"})
        return False
    if rec["gate"] not in GATE_MAP:
        findings.append({"rule": "RECORD_GATE", "detail": f"{label}: unknown gate"})
        return False
    for key in ("verifier", "maker"):
        party = rec[key]
        if not isinstance(party, dict) or set(party) != {"id", "role"}:
            findings.append(
                {
                    "rule": "RECORD_PARTY_INVALID",
                    "detail": f"{label}: {key} must be {{id, role}}",
                }
            )
            return False
        pid, prole = party["id"], party["role"]
        if not isinstance(pid, str) or pid not in ctx["identities"]:
            findings.append(
                {
                    "rule": "RECORD_IDENTITY_UNKNOWN",
                    "detail": f"{label}: {key}.id unknown {pid!r}",
                }
            )
            return False
        reg_role = ctx["identities"][pid]["role"]
        if prole != reg_role:
            findings.append(
                {
                    "rule": "RECORD_ROLE_MISMATCH",
                    "detail": f"{label}: {key}.role {prole!r} != registry role {reg_role!r}",
                }
            )
            return False
    if rec["verifier"]["id"] == rec["maker"]["id"]:
        findings.append(
            {
                "rule": "RECORD_SELF_APPROVAL",
                "detail": f"{label}: verifier.id == maker.id",
            }
        )
    if rec["verdict"] not in RECORD_VERDICTS:
        findings.append(
            {
                "rule": "RECORD_VERDICT",
                "detail": f"{label}: invalid verdict {rec['verdict']!r}",
            }
        )
    if not isinstance(rec["head_sha"], str) or not HEAD_SHA_RE.match(rec["head_sha"]):
        findings.append(
            {
                "rule": "RECORD_HEAD_SHA",
                "detail": f"{label}: head_sha must be 40-hex lowercase",
            }
        )
    if not isinstance(rec["spec_version"], str) or not VERSION_RE.match(
        rec["spec_version"]
    ):
        findings.append(
            {
                "rule": "RECORD_SPEC_VERSION",
                "detail": f"{label}: spec_version must be vX.Y",
            }
        )
    if _parse_ts(rec["checked_at"]) is None:
        findings.append(
            {
                "rule": "RECORD_CHECKED_AT",
                "detail": f"{label}: checked_at must be ISO-8601 UTC (Z)",
            }
        )
    fnd = rec["findings"]
    if (
        not isinstance(fnd, dict)
        or not {"blocking", "non_blocking", "items"} <= set(fnd)
        or set(fnd) - {"blocking", "non_blocking", "items"}
    ):
        findings.append(
            {
                "rule": "RECORD_FINDINGS",
                "detail": f"{label}: findings must be {{blocking, non_blocking, items}}",
            }
        )
    else:
        b, nb = fnd["blocking"], fnd["non_blocking"]
        if isinstance(b, bool) or not isinstance(b, int):
            findings.append(
                {
                    "rule": "RECORD_FINDINGS",
                    "detail": f"{label}: findings.blocking must be int",
                }
            )
        if isinstance(nb, bool) or not isinstance(nb, int):
            findings.append(
                {
                    "rule": "RECORD_FINDINGS",
                    "detail": f"{label}: findings.non_blocking must be int",
                }
            )
        if not isinstance(fnd["items"], list):
            findings.append(
                {
                    "rule": "RECORD_FINDINGS",
                    "detail": f"{label}: findings.items must be list",
                }
            )
    arts = rec["artifacts"]
    if not isinstance(arts, list):
        findings.append(
            {
                "rule": "RECORD_ARTIFACTS",
                "detail": f"{label}: artifacts must be an array",
            }
        )
    else:
        for i, art in enumerate(arts):
            check_pointer(
                art,
                intent_dir=artifact_root,
                repo_root=REPO_ROOT,
                label=f"{label}.artifacts[{i}]",
                findings=findings,
                allow_repo_prefix=True,
            )
    _validate_red_green_record(
        rec, artifact_root=artifact_root, findings=findings, label=label
    )
    _validate_g4_record_blocks(
        rec,
        ctx=ctx,
        artifact_root=artifact_root,
        findings=findings,
        label=label,
    )
    if "risk" in rec and (
        not isinstance(rec["risk"], str) or rec["risk"] not in {"standard", "high"}
    ):
        findings.append(
            {
                "rule": "RECORD_RISK",
                "detail": f"{label}: risk must be 'standard' or 'high'",
            }
        )
    is_cybersec = rec.get("verifier", {}).get("role") == "cybersec"
    if is_cybersec or "severity_max" in rec:
        smax = rec.get("severity_max")
        if smax not in SEVERITY_MAX:
            findings.append(
                {
                    "rule": "RECORD_SEVERITY_MAX",
                    "detail": f"{label}: severity_max must be one of {sorted(SEVERITY_MAX)}",
                }
            )
    if is_cybersec or "unresolved_high_critical" in rec:
        uhc = rec.get("unresolved_high_critical")
        if isinstance(uhc, bool) or not isinstance(uhc, int) or uhc < 0:
            findings.append(
                {
                    "rule": "RECORD_UNRESOLVED",
                    "detail": f"{label}: unresolved_high_critical must be int ({label})",
                }
            )
    return len(findings) == start


def _resolve_record_path(ptr, *, intent_dir: Path) -> Path | None:
    tmp: list[dict] = []
    return check_pointer(
        ptr,
        intent_dir=intent_dir,
        repo_root=REPO_ROOT,
        label="record",
        findings=tmp,
        allow_repo_prefix=False,
    )


def _check_automated_records(
    entry: dict,
    *,
    gate: str,
    ctx: dict,
    intent_dir: Path,
    approved_spec_version: str,
    findings: list[dict],
) -> None:
    """P4-1 AC-9: automated G5/G6 pass backed by structured verifier records."""
    _, checker_roles = _gate_role_lists(ctx, gate)
    actor = entry.get("actor")
    if isinstance(actor, dict) and actor.get("record") is None:
        findings.append(
            {
                "rule": "RECORD_REQUIRED",
                "detail": f"automated {gate} pass requires actor.record",
            }
        )
    checkers = entry.get("checker")
    if not isinstance(checkers, list):
        return
    for i, c in enumerate(checkers):
        if not isinstance(c, dict):
            continue
        if c.get("record") is None:
            findings.append(
                {
                    "rule": "RECORD_REQUIRED",
                    "detail": f"automated {gate} pass requires checker[{i}].record",
                }
            )
            continue
        resolved = _resolve_record_path(c["record"], intent_dir=intent_dir)
        if resolved is None:
            continue
        try:
            rec = json.loads(resolved.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            findings.append(
                {
                    "rule": "RECORD_INVALID",
                    "detail": f"checker[{i}].record unreadable/invalid JSON: {exc}",
                }
            )
            continue
        before = len(findings)
        _validate_record_doc(
            rec,
            ctx=ctx,
            artifact_root=intent_dir,
            findings=findings,
            label=f"checker[{i}].record",
        )
        if len(findings) != before:
            continue
        verifier = rec["verifier"]
        allowed = checker_roles or []
        if verifier["role"] not in allowed:
            findings.append(
                {
                    "rule": "RECORD_VERIFIER_ROLE",
                    "detail": f"checker[{i}] verifier.role {verifier['role']!r} not in checker_roles[{gate}]={allowed}",
                }
            )
            continue
        if verifier["role"] != c.get("role"):
            findings.append(
                {
                    "rule": "RECORD_VERIFIER_ROLE",
                    "detail": f"checker[{i}] verifier.role != checker.role",
                }
            )
            continue
        if isinstance(c.get("id"), str) and verifier["id"] != c.get("id"):
            findings.append(
                {
                    "rule": "RECORD_VERIFIER_ID",
                    "detail": f"checker[{i}] verifier.id != checker.id",
                }
            )
            continue
        if rec["verdict"] != "pass":
            # N=3 G6 waiver exception (spec §1.2): a valid Owner waiver may back
            # only the CyberSec security checker record. Skip ONLY the verdict
            # finding — do NOT continue: role/id/record/binding checks below
            # still apply (approval validity is checked by _validate_approval).
            g6_cybersec_waiver = (
                gate == "G6"
                and verifier["role"] == "cybersec"
                and entry.get("approval") is not None
            )
            if not g6_cybersec_waiver:
                findings.append(
                    {
                        "rule": "RECORD_VERDICT_NOT_PASS",
                        "detail": f"checker[{i}] record verdict {rec['verdict']!r} cannot back a pass transition",
                    }
                )
                continue
        refs = entry.get("refs") if isinstance(entry.get("refs"), dict) else {}
        expected = {
            "intent": entry.get("intent"),
            "gate": gate,
            "head_sha": refs.get("head"),
            "spec_version": approved_spec_version,
        }
        for key, expected_value in expected.items():
            if rec.get(key) != expected_value:
                findings.append(
                    {
                        "rule": "RECORD_BINDING",
                        "detail": f"checker[{i}].record {key}={rec.get(key)!r} != expected {expected_value!r}",
                    }
                )


WAIVER_KEYS = {"type", "approver", "reason", "expires_at", "scope", "ref"}


def _validate_approval(
    approval,
    *,
    gate: str,
    ctx: dict,
    intent_dir: Path,
    findings: list[dict],
    eval_date: date,
) -> None:
    if not isinstance(approval, dict):
        findings.append(
            {
                "rule": "WAIVER_INVALID",
                "detail": "approval must be null or a waiver object",
            }
        )
        return
    if set(approval) != WAIVER_KEYS:
        findings.append(
            {
                "rule": "WAIVER_INVALID",
                "detail": "waiver must have exactly type, approver, reason, expires_at, scope, ref",
            }
        )
        return
    if approval["type"] != "waiver":
        findings.append(
            {"rule": "WAIVER_INVALID", "detail": "waiver.type must be 'waiver'"}
        )
    canonical, role = resolve_identity(ctx, approval["approver"])
    if canonical is None:
        findings.append(
            {
                "rule": "WAIVER_APPROVER_INVALID",
                "detail": f"unknown approver {approval['approver']!r}",
            }
        )
    elif gate in ctx["security_gates"] and role != "owner":
        findings.append(
            {
                "rule": "WAIVER_NOT_OWNER",
                "detail": f"security waiver approver must have role owner (got {role!r})",
            }
        )
    for key in ("reason", "scope"):
        if not isinstance(approval[key], str) or not approval[key].strip():
            findings.append(
                {
                    "rule": "WAIVER_INVALID",
                    "detail": f"waiver.{key} must be a non-empty string",
                }
            )
    expires = approval["expires_at"]
    if not isinstance(expires, str) or not DATE_RE.match(expires):
        findings.append(
            {
                "rule": "WAIVER_EXPIRES_INVALID",
                "detail": "waiver.expires_at must be YYYY-MM-DD",
            }
        )
    else:
        try:
            exp = date.fromisoformat(expires)
        except ValueError:
            findings.append(
                {
                    "rule": "WAIVER_EXPIRES_INVALID",
                    "detail": "waiver.expires_at is not a valid date",
                }
            )
        else:
            if exp < eval_date:
                findings.append(
                    {
                        "rule": "WAIVER_EXPIRED",
                        "detail": f"waiver expired at {expires} (evaluation date {eval_date.isoformat()})",
                    }
                )
    check_pointer(
        approval["ref"],
        intent_dir=intent_dir,
        repo_root=REPO_ROOT,
        label="approval.ref",
        findings=findings,
        allow_repo_prefix=False,
    )


def _check_security_record(
    entry: dict,
    *,
    gate: str,
    ctx: dict,
    intent_dir: Path,
    approved_spec_version: str,
    findings: list[dict],
) -> None:
    """P4-2 AC-12/13: security_record required on G5/G6 pass, freshness binding, veto block."""
    sec = entry.get("security_record")
    if sec is None:
        findings.append(
            {
                "rule": "SECURITY_RECORD_REQUIRED",
                "detail": f"{gate} pass requires a security_record pointer",
            }
        )
        return
    tmp: list[dict] = []
    resolved = check_pointer(
        sec,
        intent_dir=intent_dir,
        repo_root=REPO_ROOT,
        label="security_record",
        findings=tmp,
        allow_repo_prefix=False,
    )
    if resolved is None:
        for f in tmp:
            findings.append(
                {
                    "rule": f"SECURITY_RECORD_{f.get('rule', 'INVALID')}",
                    "detail": f.get("detail", ""),
                }
            )
        return
    try:
        rec = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        findings.append(
            {
                "rule": "SECURITY_RECORD_INVALID",
                "detail": f"security record unreadable/invalid JSON: {exc}",
            }
        )
        return
    before = len(findings)
    _validate_record_doc(
        rec,
        ctx=ctx,
        artifact_root=intent_dir,
        findings=findings,
        label="security_record",
    )
    if len(findings) != before:
        return
    if rec["verifier"]["role"] != "cybersec":
        findings.append(
            {
                "rule": "SECURITY_RECORD_ROLE",
                "detail": "security record verifier.role must be cybersec",
            }
        )
        return
    refs = entry.get("refs") if isinstance(entry.get("refs"), dict) else {}
    expected = {
        "intent": entry.get("intent"),
        "gate": gate,
        "head_sha": refs.get("head"),
        "spec_version": approved_spec_version,
    }
    binding_ok = True
    for key, val in expected.items():
        if rec.get(key) != val:
            binding_ok = False
            findings.append(
                {
                    "rule": "SECURITY_RECORD_BINDING",
                    "detail": f"security_record {key}={rec.get(key)!r} != expected {val!r}",
                }
            )
    if not binding_ok:
        return
    verdict = rec["verdict"]
    unresolved = rec["unresolved_high_critical"]
    if verdict == "pass" and unresolved == 0:
        return
    if entry.get("approval") is not None:
        return  # waiver path (approval validated separately; invalid waiver yields other findings)
    if verdict == "veto":
        findings.append(
            {
                "rule": "SECURITY_VETO_BLOCKED",
                "detail": "CyberSec veto blocks pass without an Owner waiver",
            }
        )
    elif unresolved > 0:
        findings.append(
            {
                "rule": "SECURITY_UNRESOLVED_HIGH_CRITICAL",
                "detail": f"unresolved_high_critical={unresolved} blocks pass without an Owner waiver",
            }
        )
    else:
        findings.append(
            {
                "rule": "SECURITY_RECORD_NOT_PASS",
                "detail": f"security record verdict {verdict!r} cannot back a pass",
            }
        )


def _evaluation_date(args) -> date:
    """Waiver evaluation date; --now is test/harness only (env gate, fail-closed)."""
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


# ── commands ───────────────────────────────────────────────────────────


def _read_entry_arg(entry_arg: str):
    if entry_arg == "-":
        raw = sys.stdin.read()
    else:
        try:
            raw = Path(entry_arg).read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigError(f"entry file unreadable: {exc}")
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise ConfigError(f"entry JSON invalid: {exc}")


def _canonicalize_entry_ids(ctx: dict, entry: dict) -> dict:
    e = copy.deepcopy(entry)

    def canon(raw):
        canonical, _ = resolve_identity(ctx, raw)
        return canonical if canonical else raw

    if isinstance(e.get("actor"), dict) and isinstance(e["actor"].get("id"), str):
        e["actor"]["id"] = canon(e["actor"]["id"])
    if isinstance(e.get("checker"), list):
        for c in e["checker"]:
            if isinstance(c, dict) and isinstance(c.get("id"), str):
                c["id"] = canon(c["id"])
    if isinstance(e.get("automation"), dict) and isinstance(
        e["automation"].get("invoked_by"), str
    ):
        e["automation"]["invoked_by"] = canon(e["automation"]["invoked_by"])
    return e


def _read_all_fd(fd: int) -> bytes:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def _emit(result: dict, exit_code: int) -> int:
    print(json.dumps(result, ensure_ascii=False))
    if exit_code != 0:
        for f in result.get("findings", [])[:20]:
            print(
                f"❌ {f.get('rule', 'FINDING')}: {f.get('detail', '')}", file=sys.stderr
            )
    return exit_code


def cmd_validate(args) -> int:
    ctx = load_context(args.config)
    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    tpath = intent_dir / "transitions.jsonl"
    try:
        data = tpath.read_bytes()
    except OSError as exc:
        raise ConfigError(f"transitions.jsonl unreadable: {exc}")
    eval_date = _evaluation_date(args)
    code, result = _validate_transitions_bytes(
        ctx, intent_dir, data, attempts_present=True, eval_date=eval_date
    )
    return _emit(result, code)


def cmd_validate_attempts(args) -> int:
    ctx = load_context(args.config)
    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    code, result = _validate_attempts_file(ctx, intent_dir)
    return _emit(result, code)


def _append_locked(
    path: Path,
    *,
    build_candidate,
    line_from_candidate,
) -> int:
    """Generic locked validate-before-append. build_candidate(existing_bytes) -> (exit_code, result) or bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        existing = _read_all_fd(fd)
        decision = build_candidate(existing)
        if isinstance(decision, int):
            # already emitted
            return decision
        code, result, entry_obj = decision
        if code == 0:
            line = line_from_candidate(entry_obj)
            os.write(fd, line)
            os.fsync(fd)
        return _emit(result, code)
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def cmd_append(args) -> int:
    ctx = load_context(args.config)
    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    raw_entry = _read_entry_arg(args.entry)
    if not isinstance(raw_entry, dict):
        raise ConfigError("entry must be a JSON object")
    entry = _canonicalize_entry_ids(ctx, raw_entry)
    entry["recorded_at"] = _fmt_ts(_now_utc())
    spec_version = read_approved_spec_version(intent_dir)
    eval_date = _evaluation_date(args)

    def decide(existing: bytes):
        raw_entries = _parse_jsonl_bytes(existing, "transitions.jsonl")
        if _is_legacy(raw_entries) and raw_entries:
            return (
                1,
                {
                    "ok": False,
                    "findings": [
                        {
                            "rule": "LEGACY_READ_ONLY",
                            "detail": "legacy transitions.jsonl is read-only",
                        }
                    ],
                },
                entry,
            )
        line_bytes = json.dumps(entry, ensure_ascii=False).encode("utf-8")
        candidate_bytes = existing + line_bytes + b"\n"
        code, result = _validate_transitions_bytes(
            ctx, intent_dir, candidate_bytes, attempts_present=True, eval_date=eval_date
        )
        extra: list[dict] = []
        if entry.get("recorded_by") != "writer":
            extra.append(
                {
                    "rule": "RECORDED_BY_INVALID",
                    "detail": "append requires recorded_by: writer",
                }
            )
        if extra:
            result["findings"].extend(extra)
            result["ok"] = False
            code = 1
        if code == 0:
            result["entry_sha256"] = _sha256_bytes(line_bytes)
            result["entry"] = entry
        return code, result, entry

    return _append_locked(
        intent_dir / "transitions.jsonl",
        build_candidate=decide,
        line_from_candidate=lambda e: (
            json.dumps(e, ensure_ascii=False).encode("utf-8") + b"\n"
        ),
    )


def cmd_append_attempt(args) -> int:
    ctx = load_context(args.config)
    intent_dir = Path(args.intent_dir)
    if not intent_dir.is_dir():
        raise ConfigError(f"intent dir not found: {intent_dir}")
    raw_entry = _read_entry_arg(args.entry)
    if not isinstance(raw_entry, dict):
        raise ConfigError("entry must be a JSON object")
    entry = _canonicalize_entry_ids(ctx, raw_entry)
    entry["recorded_at"] = _fmt_ts(_now_utc())

    def decide(existing: bytes):
        raw_entries = _parse_jsonl_bytes(existing, "gate-attempts.jsonl")
        objs = [obj for _, obj in raw_entries]
        # expected attempt id = max+1 for (intent, gate)
        intent = entry.get("intent", "")
        gate = entry.get("gate", "")
        max_n = 0
        for obj in objs:
            if not isinstance(obj, dict):
                continue
            m = ATTEMPT_ID_RE.match(str(obj.get("attempt_id", "")))
            if m and m.group(1) == intent and m.group(2) == gate:
                max_n = max(max_n, int(m.group(3)))
        expected_id = f"{intent}-{gate}-{max_n + 1}"
        line_bytes = json.dumps(entry, ensure_ascii=False).encode("utf-8")
        candidate_entries = raw_entries + [(line_bytes, entry)]
        findings, meta = _validate_attempts_docs(ctx, intent_dir, candidate_entries)
        # append-side recorded_at non-decreasing / ts checks are covered by docs validation
        ok = not findings
        result = {
            "ok": ok,
            "findings": findings,
            "attempt_id": entry.get("attempt_id"),
            "expected_attempt_id": expected_id,
        }
        if ok:
            result["entry_sha256"] = _sha256_bytes(line_bytes)
            result["entry"] = entry
        return (0 if ok else 1), result, entry

    return _append_locked(
        intent_dir / "automation" / "gate-attempts.jsonl",
        build_candidate=decide,
        line_from_candidate=lambda e: (
            json.dumps(e, ensure_ascii=False).encode("utf-8") + b"\n"
        ),
    )


def cmd_validate_record(args) -> int:
    ctx = load_context(args.config)
    file_path = Path(args.file)
    if not file_path.is_file():
        raise ConfigError(f"record file not found: {file_path}")
    try:
        rec = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"record unreadable/invalid JSON: {exc}")
    artifact_root = (
        file_path.parent.parent
        if file_path.parent.name == "records"
        else file_path.parent
    )
    findings: list[dict] = []
    _validate_record_doc(rec, ctx=ctx, artifact_root=artifact_root, findings=findings)
    ok = not findings
    return _emit({"ok": ok, "findings": findings}, 0 if ok else 1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sdlc-transition.py",
        description="SDLC transition/attempts writer+validator (schema v1).",
    )
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    sub = parser.add_subparsers(dest="command", required=True)

    p_append = sub.add_parser("append", help="append a schema v1 transition entry")
    p_append.add_argument("--intent-dir", required=True)
    p_append.add_argument(
        "--entry", required=True, help="JSON file path or - for stdin"
    )
    p_append.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )

    p_attempt = sub.add_parser(
        "append-attempt", help="append a schema v1 attempt entry"
    )
    p_attempt.add_argument("--intent-dir", required=True)
    p_attempt.add_argument(
        "--entry", required=True, help="JSON file path or - for stdin"
    )

    p_val = sub.add_parser("validate", help="validate transitions.jsonl (+ attempts)")
    p_val.add_argument("--intent-dir", required=True)
    p_val.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )

    p_val_a = sub.add_parser(
        "validate-attempts", help="validate automation/gate-attempts.jsonl"
    )
    p_val_a.add_argument("--intent-dir", required=True)

    p_rec = sub.add_parser(
        "validate-record", help="validate a review-record v1 JSON file"
    )
    p_rec.add_argument("--file", required=True)
    p_rec.add_argument(
        "--now",
        default=None,
        help="test-only evaluation date (SOLOCORP_SDLC_TEST_ONLY=1)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "append":
            return cmd_append(args)
        if args.command == "append-attempt":
            return cmd_append_attempt(args)
        if args.command == "validate":
            return cmd_validate(args)
        if args.command == "validate-record":
            return cmd_validate_record(args)
        if args.command == "validate-attempts":
            return cmd_validate_attempts(args)
        raise ConfigError(f"unknown command {args.command!r}")
    except ConfigError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        print(f"❌ {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

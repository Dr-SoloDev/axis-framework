#!/usr/bin/env python3
"""validate-incident-intent — M10 binding validator (Phase 5.1, I-5 / I-17).

Checks one incident directory ``bus/evidence/incidents/<INC-ID>/`` against
PHASE5-PLAN-v0.2 §8.1–§8.3 (M10):

  1. incident.json schema/enums + closed_at/decided_by/close_reason rules
  2. timeline.jsonl lines valid JSON, ts non-decreasing, required fields,
     and (when closed) a validator-exit-0 record before close
  3. (A) converted+resolved: intent_ref dir + exact
     ``- **Incident ref:** INC-YYYYMMDD-NN`` line + linked intent closed-loop
     (sdlc-transition.py validate exit 0, cursor closed/G8) + postmortem.md
  4. (B) closed not-a-problem: close_reason + decided_by allowlist + timeline
  5. CRIT ⇒ postmortem.md; converted ⇒ postmortem.md (all severities)
  6. alert_ref two-way with bus/monitor/alerts.jsonl
  7. previous_intent exists + != intent_ref; null + detected_by=alert ⇒ note

Exit codes: 0 = pass · 1 = validation fail · 2 = usage / IO error (fail-closed).
Does NOT use the network and does NOT modify Phase 4 gate/writer/config.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WRITER = REPO_ROOT / "scripts" / "sdlc-transition.py"
WRITER_CONFIG = REPO_ROOT / "config" / "sdlc-loop.json"
DEFAULT_RUNTIME_ROOT = "/data/projects/Lab-solocorp-os2.4"

INC_RE = re.compile(r"^INC-\d{8}-\d{2}$")
INTENT_RE = re.compile(r"^INT-\d{8}-\d{2}$")
ALERT_RE = re.compile(r"^ALERT-\d{8}-\d{2}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
INCIDENT_REF_LINE_RE = re.compile(r"^- \*\*Incident ref:\*\* (INC-\d{8}-\d{2})$")

SEVERITIES = {"CRIT", "HIGH", "MED", "LOW"}
STATUSES = {"open", "mitigated", "closed"}
SERVICES = {"busd", "app", "mcp", "loop_runner", "repo", "cost", "security"}
OPENED_BY = {"architect", "cybersec", "ceo", "coo"}
DETECTED_BY = {"alert", "watchdog", "agent", "user", "rehearsal", "manual"}
ROLES = {"architect", "cybersec", "ceo", "coo"}
DECIDED_BY = {"ceo", "coo", "owner"}
TIMELINE_REQUIRED = {"ts", "actor_role", "actor", "action", "evidence_ref"}
INCIDENT_REQUIRED = {
    "schema_version",
    "id",
    "severity",
    "status",
    "service",
    "opened_at",
    "opened_by",
    "closed_at",
    "detected_by",
    "alert_ref",
    "previous_intent",
    "previous_intent_note",
    "intent_ref",
    "postmortem_ref",
    "close_reason",
    "decided_by",
    "owner_role",
    "ic",
}


class UsageIOError(Exception):
    """Usage/IO error → exit 2."""


class _Validator:
    def __init__(self, root: Path, incident_id: str):
        self.root = root
        self.incident_id = incident_id
        self.findings: list[dict] = []

    def add(self, code: str, detail: str) -> None:
        self.findings.append({"code": code, "detail": detail})

    def incident_dir(self) -> Path:
        return self.root / "bus" / "evidence" / "incidents" / self.incident_id

    def _load_json(self, path: Path) -> dict:
        if not path.is_file():
            raise UsageIOError(f"missing file: {path}")
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise UsageIOError(f"cannot read {path}: {exc}") from exc
        except json.JSONDecodeError as exc:
            self.add("INCIDENT_JSON_INVALID", f"{path.name}: invalid JSON: {exc}")
            return {}
        if not isinstance(obj, dict):
            self.add("INCIDENT_JSON_INVALID", f"{path.name}: top-level must be object")
            return {}
        return obj

    def _validate_schema(self, inc: dict) -> None:
        missing = sorted(INCIDENT_REQUIRED - set(inc))
        if missing:
            self.add("SCHEMA_MISSING_FIELDS", f"incident.json missing: {missing}")
        if (
            isinstance(inc.get("schema_version"), bool)
            or inc.get("schema_version") != 1
        ):
            self.add("SCHEMA_VERSION", "schema_version must be 1")
        inc_id = inc.get("id")
        if not isinstance(inc_id, str) or not INC_RE.match(inc_id):
            self.add("ID_FORMAT", f"id must match INC-YYYYMMDD-NN (got {inc_id!r})")
        elif inc_id != self.incident_id:
            self.add(
                "ID_MISMATCH",
                f"incident.id {inc_id!r} != requested {self.incident_id!r}",
            )
        if inc.get("severity") not in SEVERITIES:
            self.add(
                "SEVERITY_INVALID", f"severity must be one of {sorted(SEVERITIES)}"
            )
        if inc.get("status") not in STATUSES:
            self.add("STATUS_INVALID", f"status must be one of {sorted(STATUSES)}")
        if inc.get("service") not in SERVICES:
            self.add("SERVICE_INVALID", f"service must be one of {sorted(SERVICES)}")
        if not isinstance(inc.get("opened_at"), str) or not TS_RE.match(
            str(inc.get("opened_at"))
        ):
            self.add("OPENED_AT_INVALID", "opened_at must be ISO-8601 UTC (Z)")
        if inc.get("opened_by") not in OPENED_BY:
            self.add(
                "OPENED_BY_INVALID", f"opened_by must be one of {sorted(OPENED_BY)}"
            )
        if inc.get("owner_role") not in ROLES:
            self.add("OWNER_ROLE_INVALID", f"owner_role must be one of {sorted(ROLES)}")
        if inc.get("detected_by") not in DETECTED_BY:
            self.add(
                "DETECTED_BY_INVALID",
                f"detected_by must be one of {sorted(DETECTED_BY)}",
            )
        if not isinstance(inc.get("ic"), str) or not inc["ic"].strip():
            self.add("IC_INVALID", "ic must be a non-empty string")

        status = inc.get("status")
        closed_at = inc.get("closed_at")
        if status == "closed":
            if not isinstance(closed_at, str) or not TS_RE.match(closed_at):
                self.add(
                    "CLOSED_AT_REQUIRED",
                    "status=closed requires closed_at ISO-8601 UTC (Z)",
                )
            elif (
                isinstance(inc.get("opened_at"), str)
                and TS_RE.match(inc["opened_at"])
                and closed_at < inc["opened_at"]
            ):
                self.add("CLOSED_AT_BEFORE_OPENED", "closed_at earlier than opened_at")
        elif closed_at is not None:
            self.add(
                "CLOSED_AT_MUST_BE_NULL", f"status={status!r} requires closed_at=null"
            )

        alert_ref = inc.get("alert_ref")
        if alert_ref is not None and (
            not isinstance(alert_ref, str) or not ALERT_RE.match(alert_ref)
        ):
            self.add("ALERT_REF_INVALID", "alert_ref must be null or ALERT-YYYYMMDD-NN")
        for field in ("previous_intent", "intent_ref"):
            val = inc.get(field)
            if val is not None and (
                not isinstance(val, str) or not INTENT_RE.match(val)
            ):
                self.add(
                    "INTENT_REF_INVALID", f"{field} must be null or INT-YYYYMMDD-NN"
                )
        pm = inc.get("postmortem_ref")
        if pm is not None and pm != "postmortem.md":
            self.add(
                "POSTMORTEM_REF_INVALID",
                "postmortem_ref must be null or 'postmortem.md'",
            )
        decided = inc.get("decided_by")
        if decided is not None and decided not in DECIDED_BY:
            self.add(
                "DECIDED_BY_INVALID",
                f"decided_by must be null or one of {sorted(DECIDED_BY)}",
            )

    def _validate_timeline(self, inc: dict) -> list[dict]:
        path = self.incident_dir() / "timeline.jsonl"
        if not path.is_file():
            self.add("TIMELINE_MISSING", "timeline.jsonl missing")
            return []
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise UsageIOError(f"cannot read timeline.jsonl: {exc}") from exc
        entries: list[dict] = []
        prev_ts = None
        for lineno, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                self.add("TIMELINE_INVALID_JSON", f"timeline line {lineno}: {exc}")
                continue
            if not isinstance(obj, dict):
                self.add(
                    "TIMELINE_ENTRY_INVALID", f"timeline line {lineno}: not an object"
                )
                continue
            missing = sorted(TIMELINE_REQUIRED - set(obj))
            if missing:
                self.add(
                    "TIMELINE_MISSING_FIELDS",
                    f"timeline line {lineno}: missing {missing}",
                )
            ts = obj.get("ts")
            if not isinstance(ts, str) or not TS_RE.match(ts):
                self.add(
                    "TIMELINE_TS_INVALID",
                    f"timeline line {lineno}: ts must be ISO-8601 UTC (Z)",
                )
            else:
                if prev_ts is not None and ts < prev_ts:
                    self.add(
                        "TIMELINE_TS_DECREASING",
                        f"timeline line {lineno}: ts goes backwards",
                    )
                prev_ts = ts
            entries.append(obj)
        if not entries:
            self.add("TIMELINE_EMPTY", "timeline.jsonl has no entries")
        status = inc.get("status")
        if status == "closed":
            closed_at = (
                inc.get("closed_at") if isinstance(inc.get("closed_at"), str) else ""
            )
            found = False
            for obj in entries:
                action = str(obj.get("action") or "").lower()
                evref = str(obj.get("evidence_ref") or "")
                if (
                    "validat" in action or "validat" in evref.lower()
                ) and evref.strip():
                    ts = obj.get("ts")
                    if (
                        not isinstance(ts, str)
                        or not TS_RE.match(ts)
                        or (closed_at and ts <= closed_at)
                    ):
                        found = True
                        break
            if not found:
                self.add(
                    "TIMELINE_VALIDATOR_RECORD_MISSING",
                    "closed incident requires timeline record of validator exit 0 before close "
                    "(action/evidence_ref containing 'validate')",
                )
        return entries

    def _intent_dir(self, intent_ref: str) -> Path:
        return self.root / "bus" / "evidence" / "sdlc-loop" / intent_ref

    def _check_intent_ref_line(
        self, intent_dir: Path, code_prefix: str = "INTENT"
    ) -> None:
        intent_md = intent_dir / "intent.md"
        if not intent_md.is_file():
            self.add(f"{code_prefix}_MD_MISSING", f"intent.md missing: {intent_dir}")
            return
        try:
            lines = intent_md.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise UsageIOError(f"cannot read intent.md: {exc}") from exc
        hits = [
            m.group(1)
            for ln in lines
            if (m := INCIDENT_REF_LINE_RE.match(ln.rstrip("\r")))
        ]
        if len(hits) == 0:
            self.add(
                f"{code_prefix}_INCIDENT_REF_MISSING",
                f"intent.md missing exact line '- **Incident ref:** {self.incident_id}'",
            )
        elif len(hits) > 1:
            self.add(
                f"{code_prefix}_INCIDENT_REF_DUPLICATE",
                f"intent.md has {len(hits)} Incident ref lines",
            )
        else:
            if hits[0] != self.incident_id:
                self.add(
                    f"{code_prefix}_INCIDENT_REF_MISMATCH",
                    f"intent.md Incident ref {hits[0]!r} != {self.incident_id!r}",
                )

    def _check_linked_intent_closed(self, intent_ref: str) -> None:
        intent_dir = self._intent_dir(intent_ref)
        proc = subprocess.run(
            [
                sys.executable,
                str(WRITER),
                "--config",
                str(WRITER_CONFIG),
                "validate",
                "--intent-dir",
                str(intent_dir),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            self.add(
                "INTENT_NOT_CLOSED",
                f"linked intent validate exit {proc.returncode}: "
                f"{(proc.stderr or proc.stdout or '').strip()[:200]}",
            )
            return
        out = None
        for line in reversed([ln for ln in proc.stdout.splitlines() if ln.strip()]):
            try:
                out = json.loads(line)
                break
            except json.JSONDecodeError:
                continue
        if not isinstance(out, dict):
            self.add(
                "INTENT_VALIDATE_UNREADABLE", "cannot parse writer validate output"
            )
            return
        cursor = out.get("cursor")
        active = out.get("active") if isinstance(out.get("active"), list) else []
        if cursor != "closed":
            self.add(
                "INTENT_NOT_CLOSED",
                f"linked intent cursor={cursor!r}, expected 'closed'",
            )
        if (
            not active
            or not isinstance(active[-1], dict)
            or active[-1].get("gate") != "G8"
        ):
            self.add(
                "INTENT_G8_MISSING",
                "linked intent last active gate is not G8 (monitor/closed)",
            )

    def _validate_bindings(self, inc: dict) -> None:
        status = inc.get("status")
        intent_ref = inc.get("intent_ref")
        previous = inc.get("previous_intent")
        if status == "closed":
            if intent_ref is not None:
                # (A) converted + resolved
                if not isinstance(intent_ref, str) or not INTENT_RE.match(intent_ref):
                    self.add(
                        "CLOSE_PATH_INVALID", "intent_ref invalid for converted closure"
                    )
                else:
                    intent_dir = self._intent_dir(intent_ref)
                    if not intent_dir.is_dir():
                        self.add(
                            "INTENT_DIR_MISSING", f"intent dir missing: {intent_dir}"
                        )
                    else:
                        self._check_intent_ref_line(intent_dir)
                        self._check_linked_intent_closed(intent_ref)
                    pm = self.incident_dir() / "postmortem.md"
                    if not pm.is_file():
                        self.add(
                            "POSTMORTEM_MISSING",
                            "postmortem.md required for converted closure",
                        )
            else:
                # (B) closed not-a-problem
                reason = inc.get("close_reason")
                if not isinstance(reason, str) or not reason.strip():
                    self.add(
                        "CLOSE_REASON_REQUIRED",
                        "route (B) close requires non-empty close_reason",
                    )
                if inc.get("decided_by") not in DECIDED_BY:
                    self.add(
                        "DECIDED_BY_REQUIRED",
                        f"route (B) close requires decided_by in {sorted(DECIDED_BY)}",
                    )
        elif intent_ref is not None:
            # non-closed converted-in-progress: verify binding dir + line early
            if isinstance(intent_ref, str) and INTENT_RE.match(intent_ref):
                intent_dir = self._intent_dir(intent_ref)
                if not intent_dir.is_dir():
                    self.add("INTENT_DIR_MISSING", f"intent dir missing: {intent_dir}")
                else:
                    self._check_intent_ref_line(intent_dir)

        # CRIT ⇒ postmortem (when closed); converted closure checked above
        if status == "closed" and inc.get("severity") == "CRIT":
            pm = self.incident_dir() / "postmortem.md"
            if not pm.is_file():
                if not any(f["code"] == "POSTMORTEM_MISSING" for f in self.findings):
                    self.add(
                        "POSTMORTEM_MISSING", "postmortem.md required for CRIT closure"
                    )

        # previous_intent / note
        if previous is not None:
            if isinstance(previous, str) and INTENT_RE.match(previous):
                prev_dir = self._intent_dir(previous)
                if not prev_dir.is_dir():
                    self.add(
                        "PREVIOUS_INTENT_MISSING",
                        f"previous_intent dir missing: {prev_dir}",
                    )
                if intent_ref is not None and previous == intent_ref:
                    self.add(
                        "PREVIOUS_INTENT_EQUALS_INTENT_REF",
                        "previous_intent must != intent_ref",
                    )
            else:
                self.add("PREVIOUS_INTENT_INVALID", "previous_intent invalid")
        elif inc.get("detected_by") == "alert":
            note = inc.get("previous_intent_note")
            if not isinstance(note, str) or not note.strip():
                self.add(
                    "PREVIOUS_INTENT_NOTE_REQUIRED",
                    "previous_intent=null + detected_by=alert requires previous_intent_note",
                )

    def _validate_alert_two_way(self, inc: dict) -> None:
        alert_ref = inc.get("alert_ref")
        path = self.root / "bus" / "monitor" / "alerts.jsonl"
        events: list[dict] = []
        if path.is_file():
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError as exc:
                raise UsageIOError(f"cannot read alerts.jsonl: {exc}") from exc
            for lineno, line in enumerate(lines, 1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    self.add("ALERTS_JSONL_INVALID", f"alerts line {lineno}: {exc}")
                    continue
                if isinstance(obj, dict):
                    events.append(obj)
        if isinstance(alert_ref, str) and ALERT_RE.match(alert_ref):
            opened = [
                e
                for e in events
                if e.get("alert_id") == alert_ref and e.get("event") == "opened"
            ]
            if not opened:
                self.add(
                    "ALERT_REF_MISSING",
                    f"alert_ref {alert_ref!r} has no opened event in alerts.jsonl",
                )
            else:
                latest = None
                for e in events:
                    if e.get("alert_id") == alert_ref:
                        latest = e
                if (
                    latest is not None
                    and latest.get("incident_ref") != self.incident_id
                ):
                    self.add(
                        "ALERT_REF_NOT_TWO_WAY",
                        f"latest event of {alert_ref} incident_ref="
                        f"{latest.get('incident_ref')!r} != {self.incident_id!r}",
                    )
        # reverse direction: any alert event pointing to this incident must match alert_ref
        ref_ids = {
            str(e.get("alert_id"))
            for e in events
            if e.get("incident_ref") == self.incident_id and e.get("alert_id")
        }
        if ref_ids:
            if not isinstance(alert_ref, str) or alert_ref not in ref_ids:
                self.add(
                    "ALERT_REF_REVERSE_MISMATCH",
                    f"alerts reference {self.incident_id} via {sorted(ref_ids)} but incident.alert_ref={alert_ref!r}",
                )
            extra = {a for a in ref_ids if a != alert_ref}
            if extra:
                self.add(
                    "ALERT_REF_REVERSE_EXTRA",
                    f"other alerts reference incident: {sorted(extra)}",
                )

    def validate(self) -> dict:
        if not self.incident_dir().is_dir():
            raise UsageIOError(f"incident dir not found: {self.incident_dir()}")
        inc = self._load_json(self.incident_dir() / "incident.json")
        if inc:
            self._validate_schema(inc)
            self._validate_timeline(inc)
            self._validate_bindings(inc)
            self._validate_alert_two_way(inc)
        return {
            "ok": not self.findings,
            "incident_id": self.incident_id,
            "incident_dir": str(self.incident_dir()),
            "findings": self.findings,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate SDLC Phase 5 incident -> intent binding (M10 §8.3)"
    )
    parser.add_argument("incident_id")
    parser.add_argument("--runtime-root", default=None)
    args = parser.parse_args(argv)
    if not INC_RE.match(args.incident_id):
        print(
            json.dumps(
                {
                    "ok": False,
                    "findings": [
                        {"code": "ID_FORMAT", "detail": "INC-YYYYMMDD-NN required"}
                    ],
                },
                ensure_ascii=False,
            )
        )
        return 1
    raw_root = (
        args.runtime_root
        or os.environ.get("SOLOCORP_RUNTIME_ROOT")
        or DEFAULT_RUNTIME_ROOT
    )
    root = Path(raw_root)
    try:
        v = _Validator(root, args.incident_id)
        result = v.validate()
    except UsageIOError as exc:
        print(
            json.dumps(
                {"ok": False, "error": str(exc), "incident_id": args.incident_id},
                ensure_ascii=False,
            )
        )
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    if not result["ok"]:
        for f in result["findings"][:20]:
            print(f"❌ {f['code']}: {f['detail']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

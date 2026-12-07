"""Sales department MCP — pipeline answers from files, activity as append-only.

Data contract (``sales/README.md``):

* ``sales/pipeline.json``   — deals (id, account, stage, amount, owner, next step)
* ``sales/targets.json``    — monthly target
* ``sales/activities.jsonl``— append-only activity log (gitignored)

Hard stops (D1 §5): no email/message sending, no external CRM, no pricing or
contract approval, and history is never edited — ``sales_log_activity`` only
appends. A missing file is ``missing_data``; a bad stage is ``invalid_stage``.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..bus_store import as_json
from .. import paths
from ..runtime_freshness import freshness

ROOT = Path(__file__).resolve().parent.parent.parent

mcp = MCPServer(
    "sales",
    instructions=(
        "SoloCorp Sales (เซลส์) — pipeline answers from the sales/ data contract. "
        "Reads pipeline.json, targets.json and activities.jsonl; appends activity "
        "only. It never sends messages, never touches an external CRM, never "
        "approves pricing or contracts. Missing data is reported, not guessed."
    ),
)

STAGES = ("lead", "qualified", "proposal", "negotiation", "won", "lost")
WEIGHTS = {
    "lead": 0.10,
    "qualified": 0.25,
    "proposal": 0.50,
    "negotiation": 0.75,
    "won": 1.00,
    "lost": 0.00,
}
OPEN_STAGES = {"lead", "qualified", "proposal", "negotiation"}
ACTIVITY_KINDS = {"note", "call", "email", "meeting", "proposal"}
EMAIL_STATUSES = {"verified", "risky", "guess", "invalid", "unknown"}
BANNED_PHRASES = ("guarantee", "100%", "act now", "limited time", "risk-free")
OPT_OUT_WORDS = ("unsubscribe", "opt out", "opt-out", "ยกเลิก", "ไม่ต้องการ")
MAX_NOTE = 500
MAX_LINKS = 1
MAX_BODY_WORDS = 220
INVISIBLE_RE = re.compile("[\u00ad\u200b-\u200d\u2060\ufeff]")
MERGE_TAG_RE = re.compile(r"\{\{\s*[\w.]+\s*\}\}|\{\s*[\w.]+\s*\}(?!\})")
SIGNAL_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
SUPPRESSIONS_FILE = "suppressions.json"


class SalesError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _now() -> datetime:
    override = os.environ.get("SOLOCORP_SALES_NOW")
    if override:
        parsed = _parse_ts(override)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


def _sales_dir() -> Path:
    override = os.environ.get("SOLOCORP_SALES_DIR")
    if override:
        return Path(override)
    return paths.ensure_workspace_dir("sales")


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _usd(value: Any) -> float:
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0


def _normalize_copy(value: str) -> tuple[str, bool]:
    """NFKC + drop invisible characters; reports whether any were removed."""

    text = unicodedata.normalize("NFKC", value or "")
    cleaned = INVISIBLE_RE.sub("", text)
    return cleaned, cleaned != text


def _load_suppressions() -> dict[str, list[str]]:
    """Optional do-not-contact list (sales/suppressions.json). Absence is not a match."""

    path = _sales_dir() / SUPPRESSIONS_FILE
    empty = {"emails": [], "domains": []}
    if not path.is_file():
        return empty
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError, OSError):
        return empty
    if not isinstance(document, dict):
        return empty
    emails = [str(value).strip().lower() for value in document.get("emails") or []]
    domains = [
        str(value).strip().lower().lstrip("@")
        for value in document.get("domains") or []
    ]
    return {
        "emails": [value for value in emails if value],
        "domains": [value for value in domains if value],
    }


def _dnc_match(email: str, suppressions: dict[str, list[str]]) -> str | None:
    """The matching suppressed address/domain, or None."""

    address = (email or "").strip().lower()
    if not address:
        return None
    if address in suppressions["emails"]:
        return address
    domain = address.split("@", 1)[1] if "@" in address else ""
    for blocked in suppressions["domains"]:
        if domain == blocked or domain.endswith("." + blocked):
            return blocked
    return None


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise SalesError("missing_data", paths.missing_data_message(path))
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise SalesError("invalid_data", f"{path.name}: {type(exc).__name__}") from exc
    if not isinstance(document, dict):
        raise SalesError("invalid_data", f"{path.name} must be a JSON object")
    return document


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    if not path.is_file():
        return [], 0
    rows: list[dict[str, Any]] = []
    bad = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(record, dict):
            rows.append(record)
        else:
            bad += 1
    return rows, bad


def _deals() -> list[dict[str, Any]]:
    document = _read_json(_sales_dir() / "pipeline.json")
    raw = document.get("deals")
    if not isinstance(raw, list):
        raise SalesError("invalid_data", "pipeline.deals must be a list")
    deals: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, row in enumerate(raw, start=1):
        if not isinstance(row, dict):
            raise SalesError("invalid_data", f"deal #{index} is not an object")
        deal_id = str(row.get("deal_id") or "").strip()
        if not deal_id:
            raise SalesError("missing_deal_id", f"deal #{index} has no deal_id")
        if deal_id in seen:
            raise SalesError("duplicate_deal_id", f"deal_id {deal_id} appears twice")
        seen.add(deal_id)
        stage = str(row.get("stage") or "").strip()
        if stage not in STAGES:
            raise SalesError("invalid_stage", f"deal {deal_id} has stage '{stage}'")
        amount = _usd(row.get("amount_usd"))
        if amount < 0:
            raise SalesError("invalid_amount", f"deal {deal_id} has a negative amount")
        email_status = str(row.get("email_status") or "unknown").strip().lower()
        if email_status not in EMAIL_STATUSES:
            raise SalesError(
                "invalid_email_status",
                f"deal {deal_id} has email_status '{email_status}' "
                f"(allowed: {', '.join(sorted(EMAIL_STATUSES))})",
            )
        deals.append(
            {
                "deal_id": deal_id,
                "account": str(row.get("account") or ""),
                "stage": stage,
                "amount_usd": amount,
                "owner": str(row.get("owner") or "unassigned"),
                "next_step": str(row.get("next_step") or "").strip(),
                "email_status": email_status,
                "email": str(row.get("email") or "").strip().lower(),
                "updated_at": row.get("updated_at"),
            }
        )
    return deals


def _activities() -> tuple[list[dict[str, Any]], int]:
    return _read_jsonl(_sales_dir() / "activities.jsonl")


def _last_activity() -> dict[str, datetime]:
    rows, _ = _activities()
    latest: dict[str, datetime] = {}
    for row in rows:
        deal_id = str(row.get("deal_id") or "")
        moment = _parse_ts(row.get("ts"))
        if not deal_id or moment is None:
            continue
        current = latest.get(deal_id)
        if current is None or moment > current:
            latest[deal_id] = moment
        latest.setdefault(deal_id, moment)
    return latest


def _last_touch(deal: dict[str, Any], last: dict[str, datetime]) -> datetime | None:
    stamps = [last.get(deal["deal_id"]), _parse_ts(deal.get("updated_at"))]
    present = [s for s in stamps if s is not None]
    return max(present) if present else None


def _error(code: str, message: str, **extra: Any) -> str:
    return as_json({"status": "error", "error": code, "message": message, **extra})


@mcp.tool()
def sales_department_info() -> str:
    """Head, specialists, scope and data root for Sales."""

    return as_json(
        {
            "status": "ok",
            "department": "sales",
            "runtime": freshness(),
            "head": {
                "id": "sales",
                "name": "เซลส์ (Sales)",
                "role": "Sales Manager",
                "profile": "profiles/11-sales/SOUL.md",
            },
            "specialists": [
                {
                    "id": "deal-strategist",
                    "role": "MEDDPICC, competitive positioning, win plan",
                },
                {"id": "pipeline-analyst", "role": "velocity, forecast, deal quality"},
                {
                    "id": "outbound-strategist",
                    "role": "ICP, signals, multi-channel sequences",
                },
            ],
            "scope": "pipeline · deal health · forecast · activity log",
            "data_root": "sales/",
            "control_rule": "ไม่ส่งข้อความ/ไม่แตะ CRM ภายนอก/ไม่อนุมัติราคาหรือสัญญา",
        }
    )


@mcp.tool()
def sales_pipeline_summary() -> str:
    """Counts and value by stage/owner, weighted pipeline, open vs closed."""

    try:
        deals = _deals()
        _rows, bad_activity = _activities()
        by_stage: dict[str, dict[str, Any]] = {
            stage: {"count": 0, "amount_usd": 0.0} for stage in STAGES
        }
        by_owner: dict[str, dict[str, Any]] = {}
        by_email: dict[str, int] = {status: 0 for status in sorted(EMAIL_STATUSES)}
        total = 0.0
        weighted = 0.0
        for deal in deals:
            stage = deal["stage"]
            amount = deal["amount_usd"]
            total += amount
            weighted += amount * WEIGHTS[stage]
            by_email[deal["email_status"]] += 1
            by_stage[stage]["count"] += 1
            by_stage[stage]["amount_usd"] = round(
                by_stage[stage]["amount_usd"] + amount, 2
            )
            owner = by_owner.setdefault(
                deal["owner"], {"owner": deal["owner"], "count": 0, "amount_usd": 0.0}
            )
            owner["count"] += 1
            owner["amount_usd"] = round(owner["amount_usd"] + amount, 2)

        return as_json(
            {
                "status": "ok",
                "deals": len(deals),
                "open_deals": sum(1 for d in deals if d["stage"] in OPEN_STAGES),
                "total_amount_usd": round(total, 2),
                "weighted_amount_usd": round(weighted, 2),
                "won_amount_usd": by_stage["won"]["amount_usd"],
                "lost_amount_usd": by_stage["lost"]["amount_usd"],
                "by_stage": by_stage,
                "by_owner": sorted(
                    by_owner.values(), key=lambda x: x["amount_usd"], reverse=True
                ),
                "by_email_status": by_email,
                "bad_activity_lines": bad_activity,
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_deal_health(deal_id: str) -> str:
    """One deal: stage, idle days, next step and risk flags."""

    try:
        deal_id = (deal_id or "").strip()
        deals = _deals()
        deal = next((d for d in deals if d["deal_id"] == deal_id), None)
        if deal is None:
            raise SalesError("deal_not_found", f"no deal {deal_id}")
        last = _last_activity()
        touched = _last_touch(deal, last)
        idle_days = (
            round((_now() - touched).total_seconds() / 86400, 1) if touched else None
        )
        flags = []
        if not deal["next_step"]:
            flags.append("no_next_step")
        if idle_days is not None and idle_days > 14:
            flags.append("stale")
        if deal["amount_usd"] <= 0:
            flags.append("no_amount")
        return as_json(
            {
                "status": "ok",
                "deal": deal,
                "idle_days": idle_days,
                "probable": WEIGHTS[deal["stage"]],
                "weighted_usd": round(deal["amount_usd"] * WEIGHTS[deal["stage"]], 2),
                "flags": flags,
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_stale_deals(days: int = 14) -> str:
    """Open deals with no touch for more than N days (activity counts as a touch)."""

    try:
        days = max(1, min(int(days), 365))
        last = _last_activity()
        stale = []
        for deal in _deals():
            if deal["stage"] not in OPEN_STAGES:
                continue
            touched = _last_touch(deal, last)
            if touched is None:
                continue
            idle = round((_now() - touched).total_seconds() / 86400, 1)
            if idle > days:
                stale.append(
                    {
                        "deal_id": deal["deal_id"],
                        "account": deal["account"],
                        "stage": deal["stage"],
                        "amount_usd": deal["amount_usd"],
                        "idle_days": idle,
                        "next_step": deal["next_step"],
                    }
                )
        stale.sort(key=lambda x: x["idle_days"], reverse=True)
        return as_json(
            {
                "status": "ok",
                "threshold_days": days,
                "count": len(stale),
                "deals": stale,
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_forecast(month: str = "") -> str:
    """Weighted pipeline against the monthly target (0 target → coverage null)."""

    try:
        target_doc = _read_json(_sales_dir() / "targets.json")
        target = _usd(target_doc.get("monthly_target_usd"))
        deals = _deals()
        weighted = sum(
            d["amount_usd"] * WEIGHTS[d["stage"]]
            for d in deals
            if d["stage"] in OPEN_STAGES
        )
        won = sum(d["amount_usd"] for d in deals if d["stage"] == "won")
        coverage = round(weighted / target, 2) if target > 0 else None
        return as_json(
            {
                "status": "ok",
                "month": (month or _now().strftime("%Y-%m")).strip(),
                "target_usd": target,
                "weighted_open_usd": round(weighted, 2),
                "won_usd": round(won, 2),
                "gap_usd": round(max(target - weighted - won, 0), 2),
                "coverage": coverage,
                "note": "target is 0 until the Owner sets sales/targets.json"
                if target <= 0
                else "",
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_log_activity(deal_id: str, kind: str, note: str) -> str:
    """Append one activity to activities.jsonl (never edits history)."""

    try:
        deal_id = (deal_id or "").strip()
        kind = (kind or "").strip().lower()
        note = (note or "").strip()
        if kind not in ACTIVITY_KINDS:
            raise SalesError(
                "invalid_kind",
                f"kind must be one of: {', '.join(sorted(ACTIVITY_KINDS))}",
            )
        if not note:
            raise SalesError("missing_note", "note is required")
        if len(note) > MAX_NOTE:
            raise SalesError("note_too_long", f"note exceeds {MAX_NOTE} characters")
        deals = _deals()
        deal = next((d for d in deals if d["deal_id"] == deal_id), None)
        if deal is None:
            raise SalesError("deal_not_found", f"no deal {deal_id}")

        record = {
            "ts": _now().isoformat(),
            "deal_id": deal_id,
            "kind": kind,
            "note": note,
        }
        path = _sales_dir() / "activities.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        return as_json(
            {
                "status": "ok",
                "logged": True,
                "activity_id": f"act-{uuid.uuid4().hex[:10]}",
                "record": record,
                "path": str(path.relative_to(ROOT))
                if path.is_relative_to(ROOT)
                else str(path),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_pre_send_check(deal_id: str, subject: str = "", body: str = "") -> str:
    """Deterministic pre-send checks for one deal — advisory, nothing is sent."""

    try:
        deal_id = (deal_id or "").strip()
        deals = _deals()
        deal = next((d for d in deals if d["deal_id"] == deal_id), None)
        if deal is None:
            raise SalesError("deal_not_found", f"no deal {deal_id}")

        subject_raw = (subject or "").strip()
        body_raw = (body or "").strip()
        subject, subject_hidden = _normalize_copy(subject_raw)
        body, body_hidden = _normalize_copy(body_raw)
        checks: list[dict[str, Any]] = []
        issues: list[str] = []
        warnings: list[str] = []

        def check(name: str, ok: bool, detail: str = "", level: str = "block") -> None:
            checks.append({"check": name, "ok": ok, "detail": detail, "level": level})
            if not ok:
                (warnings if level == "warn" else issues).append(name)

        check("email_verified", deal["email_status"] == "verified",
              f"email_status={deal['email_status']}")
        check("subject_present", bool(subject), "subject is empty")
        check("body_present", bool(body), "body is empty")
        check("subject_single_line", "\n" not in subject_raw,
              "subject must be one line")
        check("subject_length", len(subject) <= 80, f"{len(subject)} chars (max 80)")
        check("body_length", len(body) <= 1200, f"{len(body)} chars (max 1200)")

        suppressions = _load_suppressions()
        matched = _dnc_match(str(deal.get("email") or ""), suppressions)
        configured = bool(suppressions["emails"] or suppressions["domains"])
        check(
            "not_on_dnc_list",
            matched is None,
            f"matched: {matched}"
            if matched
            else ("no suppression list configured" if not configured else "no match"),
        )

        leftover = MERGE_TAG_RE.findall(subject + " " + body)
        check("merge_tags_filled", not leftover, f"unfilled: {leftover[:3]}")
        lowered = (subject + " " + body).lower()
        hits = [phrase for phrase in BANNED_PHRASES if phrase in lowered]
        check("no_banned_phrases", not hits, f"found: {hits}")
        links = len(re.findall(r"https?://", subject + " " + body))
        check("links_bounded", links <= MAX_LINKS, f"{links} links (max {MAX_LINKS})")
        words = len(body.split())
        check("body_word_count", words <= MAX_BODY_WORDS,
              f"{words} words (max {MAX_BODY_WORDS})", level="warn")
        check("no_invisible_chars", not (subject_hidden or body_hidden),
              "invisible characters were stripped before checking", level="warn")
        check("no_exclamation", "!" not in subject + body,
              "exclamation marks lower reply rate", level="warn")
        check("opt_out_present", any(word in lowered for word in OPT_OUT_WORDS),
              "no opt-out wording")

        return as_json(
            {
                "status": "ok",
                "deal_id": deal_id,
                "ok": not issues,
                "issues": issues,
                "warnings": warnings,
                "checks": checks,
                "send": False,
                "note": "advisory only — AXIS does not send email; a human decides",
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


@mcp.tool()
def sales_signals() -> str:
    """The signal catalog the Owner/CMO confirms (read-only, schema v2).

    A row may carry an observation next to the catalog entry:
    ``code`` (UPPER_SNAKE), ``value_text``, ``value_num``, ``observed_at``
    (ISO-8601) and ``source_url`` (http(s)). Invalid rows are reported, not
    silently dropped, and nothing is ever written here.
    """

    try:
        document = _read_json(_sales_dir() / "signals.json")
        rows = document.get("signals")
        if not isinstance(rows, list):
            raise SalesError("invalid_data", "signals must be a list")
        signals = []
        invalid = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                invalid.append(
                    {"index": index, "id": "", "problems": ["row must be an object"]}
                )
                continue
            problems = []
            signal_id = str(row.get("id") or "").strip()
            if not signal_id:
                problems.append("id is required")
            code = str(row.get("code") or "").strip()
            if code and not SIGNAL_CODE_RE.fullmatch(code):
                problems.append(f"code '{code}' must be UPPER_SNAKE_CASE")
            observed_at = row.get("observed_at")
            moment = _parse_ts(observed_at) if observed_at else None
            if observed_at and moment is None:
                problems.append("observed_at must be ISO-8601")
            source_url = str(row.get("source_url") or "")
            if source_url and not re.match(r"^https?://", source_url):
                problems.append("source_url must be http(s)")
            confirmed = row.get("confirmed")
            if not isinstance(confirmed, bool):
                problems.append("confirmed must be a boolean")
            value_num = row.get("value_num")
            if value_num is not None and not isinstance(value_num, (int, float)):
                problems.append("value_num must be a number")
            signals.append(
                {
                    "id": signal_id,
                    "name": str(row.get("name") or ""),
                    "description": str(row.get("description") or ""),
                    "confirmed": confirmed if isinstance(confirmed, bool) else None,
                    "code": code or None,
                    "value_text": row.get("value_text"),
                    "value_num": value_num,
                    "observed_at": moment.isoformat() if moment else None,
                    "source_url": source_url or None,
                }
            )
            if problems:
                invalid.append(
                    {"index": index, "id": signal_id, "problems": problems}
                )
        observed = [item["observed_at"] for item in signals if item["observed_at"]]
        return as_json(
            {
                "status": "ok",
                "schema_version": 2,
                "count": len(signals),
                "confirmed_count": sum(
                    1 for item in signals if item["confirmed"] is True
                ),
                "with_code": sum(
                    1
                    for item in signals
                    if item["code"] and SIGNAL_CODE_RE.fullmatch(item["code"])
                ),
                "observed_count": len(observed),
                "latest_observed_at": max(observed) if observed else None,
                "invalid_count": len(invalid),
                "invalid": invalid[:20],
                "signals": signals,
                "note": "confirmation/observation are Owner or CMO edits of sales/signals.json; this tool never writes",
                "runtime": freshness(),
            }
        )
    except SalesError as exc:
        return _error(exc.code, exc.message)


if __name__ == "__main__":
    mcp.run()

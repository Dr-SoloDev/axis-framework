"""AXIS Outreach — MCP tool implementations (MVP-0).

14 tools, all prefixed ``outreach_``.  Read (7) and Write (7, append-only or
pending-approval only).  There is no send, approve, reject, inbox, discovery,
network or LLM tool.  Approved/rejected/revoked decisions are written only by
the human CLI (``axis_mcp.outreach.cli``), never by a tool or agent.
"""

from __future__ import annotations

import uuid
from typing import Any

from . import evidence, gate, store
from .store import OutreachError

PHASE = "MVP-0"
MODULE_VERSION = "0.1.0"

TOOL_NAMES: tuple[str, ...] = (
    "outreach_module_info",
    "outreach_list_companies",
    "outreach_list_contacts",
    "outreach_list_signals",
    "outreach_campaign_status",
    "outreach_pre_send_gate",
    "outreach_lead_view",
    "outreach_import_companies",
    "outreach_import_contacts",
    "outreach_record_signal",
    "outreach_create_campaign",
    "outreach_draft_message",
    "outreach_request_approval",
    "outreach_add_suppression",
)

READ_TOOLS = (
    "outreach_module_info",
    "outreach_list_companies",
    "outreach_list_contacts",
    "outreach_list_signals",
    "outreach_campaign_status",
    "outreach_pre_send_gate",
    "outreach_lead_view",
)
WRITE_TOOLS = (
    "outreach_import_companies",
    "outreach_import_contacts",
    "outreach_record_signal",
    "outreach_create_campaign",
    "outreach_draft_message",
    "outreach_request_approval",
    "outreach_add_suppression",
)

FIT_WEIGHTS_VERSION = "thai-signal-catalog-v0.1-provisional"
FIT_WEIGHTS = {
    "sales_channel": 30,
    "painful_signal": 30,
    "reachable": 25,
    "investing": 15,
}
SALES_CHANNEL_CODES = ("LINE_OA_PRESENT", "MARKETPLACE_PRESENT", "SOCIAL_ONLY")
PAINFUL_CODES = (
    "NO_ONLINE_BOOKING",
    "STALE_SOCIAL_PAGE",
    "STALE_CONTENT",
    "REVIEW_WEAK",
)
INVESTING_CODES = ("RUNNING_ADS", "HIRING_SOCIAL_ROLE", "HIRING_OPS_ROLE")


def _ok(data: Any, code: str = "ok") -> dict[str, Any]:
    return {"ok": True, "code": code, "data": data}


def _error(code: str, message: str, details: Any = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return {"ok": False, "code": code, "error": error}


def _exc_result(exc: OutreachError) -> dict[str, Any]:
    return _error(exc.code, exc.message, exc.details)


def _existing_companies() -> dict[str, Any]:
    if not (store.outreach_dir() / "companies.jsonl").is_file():
        return {"by_id": {}, "items": [], "invalid": []}
    return store.load_companies()


def _existing_contacts(companies: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not (store.outreach_dir() / "contacts.jsonl").is_file():
        return {"by_id": {}, "items": [], "invalid": []}
    return store.load_contacts(companies)


def _existing_campaigns() -> dict[str, Any]:
    if not (store.outreach_dir() / "campaigns.json").is_file():
        return {"by_id": {}, "items": [], "invalid": []}
    return store.load_campaigns()


def _existing_outbox() -> dict[str, Any]:
    path = store.outreach_dir() / "outbox.json"
    if not path.is_file():
        return {"by_id": {}, "items": [], "invalid": [], "superseded": set()}
    return store.load_outbox()


# ---------------------------------------------------------------------------
# Read tools
# ---------------------------------------------------------------------------


def outreach_module_info() -> dict[str, Any]:
    """Identity, phase, data root, capability flags and the exact tool list."""

    data = {
        "name": "outreach",
        "kind": "shared_platform_module",
        "phase": PHASE,
        "version": MODULE_VERSION,
        "sends": False,
        "network": False,
        "llm": False,
        "approval_write": "request_only",
        "send_cli": True,
        "anchor": "required_for_send",
        "human_approval": "human-only local CLI (TTY required)",
        "human_send": "human-only local CLI behind gates G1-G7 (no MCP send tool)",
        "data_root": str(store.outreach_dir()),
        "gate_version": gate.GATE_VERSION,
        "fit_weights_version": FIT_WEIGHTS_VERSION,
        "tools": list(TOOL_NAMES),
        "read_tools": list(READ_TOOLS),
        "write_tools": list(WRITE_TOOLS),
    }
    return _ok(data)


def outreach_list_companies(query: str = "") -> dict[str, Any]:
    """List effective company rows, with the row-validation report."""

    try:
        loaded = store.load_companies()
    except OutreachError as exc:
        return _exc_result(exc)
    needle = (query or "").strip().casefold()
    items = []
    for row in sorted(loaded["items"], key=lambda item: item["id"]):
        if needle:
            haystack = " ".join(
                str(row.get(field, ""))
                for field in ("id", "name", "domain", "country", "note")
            ).casefold()
            if needle not in haystack:
                continue
        items.append(row)
    return _ok(
        {
            "companies": items,
            "count": len(items),
            "validation": {
                "invalid_count": len(loaded["invalid"]),
                "invalid_rows": loaded["invalid"],
            },
        }
    )


def outreach_list_contacts(
    company_id: str = "", email_status: str = ""
) -> dict[str, Any]:
    """List effective contact rows (with validation report)."""

    try:
        companies = store.load_companies()
        loaded = store.load_contacts(companies["by_id"])
    except OutreachError as exc:
        return _exc_result(exc)
    if company_id and not store.is_valid_id(company_id):
        return _error("invalid_id", "company_id is not a valid id")
    if email_status and email_status not in store.EMAIL_STATUSES:
        return _error("invalid_email_status", "email_status filter is not recognised")
    items = []
    for row in sorted(loaded["items"], key=lambda item: item["id"]):
        if company_id and row["company_id"] != company_id:
            continue
        if email_status and row["email_status"] != email_status:
            continue
        items.append(row)
    return _ok(
        {
            "contacts": items,
            "count": len(items),
            "validation": {
                "invalid_count": len(loaded["invalid"]),
                "invalid_rows": loaded["invalid"],
            },
        }
    )


def outreach_list_signals(company_id: str = "", code: str = "") -> dict[str, Any]:
    """List effective signal observations (observations, never confirmed)."""

    try:
        companies = store.load_companies()
        catalog = store.load_catalog()
        loaded = store.load_signals(companies["by_id"], catalog)
    except OutreachError as exc:
        return _exc_result(exc)
    if company_id and not store.is_valid_id(company_id):
        return _error("invalid_id", "company_id is not a valid id")
    items = []
    for row in sorted(loaded["items"], key=lambda item: item["id"]):
        if company_id and row["company_id"] != company_id:
            continue
        if code and row.get("code") != code:
            continue
        items.append(row)
    return _ok(
        {
            "signals": items,
            "count": len(items),
            "validation": {
                "invalid_count": len(loaded["invalid"]),
                "invalid_rows": loaded["invalid"],
            },
        }
    )


def _rejected_draft_ids() -> set[str]:
    loaded = store.load_approvals()
    rejected: set[str] = set()
    for entry in loaded["by_id"].values():
        effective = entry.get("effective") or {}
        if effective.get("decision") == "rejected" and effective.get("draft_id"):
            rejected.add(effective["draft_id"])
    return rejected


def outreach_campaign_status(campaign_id: str = "") -> dict[str, Any]:
    """Campaigns, drafts (derived state), approvals and the pending queue."""

    try:
        campaigns = store.load_campaigns()
        outbox = store.load_outbox()
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        suppressions = store.load_suppressions(required=True)
    except OutreachError as exc:
        return _exc_result(exc)
    if campaign_id:
        if not store.is_valid_id(campaign_id):
            return _error("invalid_id", "campaign_id is not a valid id")
        if campaign_id not in campaigns["by_id"]:
            return _error("missing_data", f"campaign '{campaign_id}' not found")

    approvals_loaded = store.load_approvals()
    approvals_by_draft: dict[str, list[dict[str, Any]]] = {}
    effective_approvals: list[dict[str, Any]] = []
    for approval_id in sorted(approvals_loaded["by_id"]):
        entry = approvals_loaded["by_id"][approval_id]
        effective = entry.get("effective")
        if not isinstance(effective, dict):
            continue
        record = dict(effective)
        record["approval_id"] = approval_id
        record["chain_ok"] = entry.get("chain_ok")
        effective_approvals.append(record)
        draft_ref = record.get("draft_id")
        if draft_ref:
            approvals_by_draft.setdefault(draft_ref, []).append(record)

    drafts_out: list[dict[str, Any]] = []
    pending_queue: list[dict[str, Any]] = []
    contact_by_id = contacts["by_id"]
    now_dt = store.now()

    for draft in sorted(outbox["by_id"].values(), key=lambda item: item["draft_id"]):
        if campaign_id and draft["campaign_id"] != campaign_id:
            continue
        candidates = approvals_by_draft.get(draft["draft_id"], [])
        approval: dict[str, Any] | None = None
        if candidates:
            approval = max(
                candidates,
                key=lambda rec: (
                    str(rec.get("decided_at") or rec.get("requested_at") or ""),
                    str(rec.get("approval_id", "")),
                ),
            )
        if draft["draft_id"] in outbox["superseded"]:
            state = "superseded"
        elif approval is None:
            state = "draft"
        else:
            decision = approval.get("decision")
            if decision == "approved":
                state = "approved"
            elif decision == "rejected":
                state = "rejected"
            elif decision == "pending":
                state = "pending_approval"
            else:
                state = "draft"
        gate_result = gate.gate(draft["draft_id"])
        if state == "draft" and gate_result["verdict"] != "pass":
            state = "gate_blocked"
        contact = contact_by_id.get(draft["contact_id"])
        masked = store.mask_email((contact or {}).get("email", ""))
        record_out: dict[str, Any] = {
            "draft_id": draft["draft_id"],
            "campaign_id": draft["campaign_id"],
            "contact_id": draft["contact_id"],
            "contact_masked": masked,
            "draft_sha256": draft["draft_sha256"],
            "state": state,
            "gate": {
                "verdict": gate_result["verdict"],
                "reasons": gate_result["reasons"],
                "warnings": gate_result["warnings"],
                "gate_version": gate_result["gate_version"],
            },
            "sent_externally": False,
        }
        if approval is not None:
            record_out["approval_id"] = approval.get("approval_id")
            record_out["decision"] = approval.get("decision")
            if approval.get("decision") == "approved":
                validity = gate.check_approval(approval["approval_id"])
                record_out["approval_valid"] = validity["valid"]
                record_out["approval_block_reasons"] = validity["reasons"]
            if approval.get("decision") == "pending":
                requested_at = store.parse_timestamp(approval.get("requested_at"))
                age = None
                if requested_at is not None:
                    age = max(0, int((now_dt - requested_at).total_seconds()))
                pending_queue.append(
                    {
                        "approval_id": approval.get("approval_id"),
                        "campaign_id": draft["campaign_id"],
                        "draft_id": draft["draft_id"],
                        "draft_sha256": approval.get("draft_sha256"),
                        "contact_masked": masked,
                        "age_seconds": age,
                        "gate_summary": {
                            "verdict": gate_result["verdict"],
                            "reasons": gate_result["reasons"],
                        },
                    }
                )
        drafts_out.append(record_out)

    campaigns_out = []
    for row in sorted(
        campaigns["by_id"].values(), key=lambda item: item["campaign_id"]
    ):
        if campaign_id and row["campaign_id"] != campaign_id:
            continue
        derived = dict(row)
        derived["status"] = row.get("status", "draft")
        campaigns_out.append(derived)

    if campaign_id:
        effective_approvals = [
            rec for rec in effective_approvals if rec.get("campaign_id") == campaign_id
        ]
        pending_queue = [
            item for item in pending_queue if item["campaign_id"] == campaign_id
        ]

    return _ok(
        {
            "campaigns": campaigns_out,
            "drafts": drafts_out,
            "approvals": effective_approvals,
            "pending_approval": pending_queue,
            "sends": False,
            "validation": {
                "campaign_invalid": campaigns["invalid"],
                "draft_invalid": outbox["invalid"],
                "contact_invalid": contacts["invalid"],
                "approval_invalid": approvals_loaded["invalid"],
                "suppression_entries": len(suppressions["entries"]),
            },
        }
    )


def outreach_pre_send_gate(draft_id: str) -> dict[str, Any]:
    """Deterministic gate: checks[], verdict pass|blocked, reasons, send:false."""

    if not store.is_valid_id(draft_id):
        return _error("invalid_id", "draft_id is not a valid id")
    result = gate.gate(draft_id)
    return _ok(result)


def _compute_fit(
    company: dict[str, Any],
    contacts: list[dict[str, Any]],
    observations: list[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    observed_codes = {
        row["code"]
        for row in observations
        if isinstance(row.get("code"), str) and row["code"]
    }

    def component(
        name: str, codes: tuple[str, ...], reason_ok: str, reason_missing: str
    ) -> dict:
        matched = sorted(code for code in codes if code in observed_codes)
        weight = FIT_WEIGHTS[name]
        return {
            "weight": weight,
            "awarded": weight if matched else 0,
            "reason": reason_ok if matched else reason_missing,
            "evidence": matched,
        }

    channel = component(
        "sales_channel",
        SALES_CHANNEL_CODES,
        "observed sales channel (LINE/marketplace/social)",
        "no observed sales-channel signal",
    )
    painful = component(
        "painful_signal",
        PAINFUL_CODES,
        "observed painful-signal code",
        "no observed painful-signal code",
    )

    contact_paths = [
        row
        for row in contacts
        if store.EMAIL_RE.match(str(row.get("email", "")))
        and row.get("email_status") != "invalid"
    ]
    reachable_weight = FIT_WEIGHTS["reachable"]
    reachable = {
        "weight": reachable_weight,
        "awarded": reachable_weight if contact_paths else 0,
        "reason": "at least one reachable contact path"
        if contact_paths
        else "no contact path",
        "evidence": sorted(row["id"] for row in contact_paths),
    }
    investing = component(
        "investing",
        INVESTING_CODES,
        "observed investment signal (ads/hiring)",
        "no observed investment signal",
    )
    components = {
        "sales_channel": channel,
        "painful_signal": painful,
        "reachable": reachable,
        "investing": investing,
    }
    score = sum(item["awarded"] for item in components.values())
    matched_codes = sorted(
        code
        for code in (channel["evidence"] + painful["evidence"] + investing["evidence"])
        if code in catalog
    )
    unconfirmed = sorted(
        code for code in matched_codes if not catalog[code].get("confirmed")
    )
    provisional = bool(unconfirmed) or not any(
        item.get("confirmed") for item in catalog.values()
    )
    return {
        "score": score,
        "max_score": 100,
        "components": components,
        "fit_weights_version": FIT_WEIGHTS_VERSION,
        "weights": dict(FIT_WEIGHTS),
        "provisional": provisional,
        "unconfirmed_codes": unconfirmed,
    }


def outreach_lead_view(company_id: str) -> dict[str, Any]:
    """Read-only joined view: company + contacts + observations + fit + qualification."""

    if not store.is_valid_id(company_id):
        return _error("invalid_id", "company_id is not a valid id")
    try:
        companies = store.load_companies()
        if company_id not in companies["by_id"]:
            return _error("missing_data", f"company '{company_id}' not found")
        company = companies["by_id"][company_id]
        catalog = store.load_catalog()
    except OutreachError as exc:
        return _exc_result(exc)
    missing_collections: list[str] = []
    try:
        contacts_loaded = store.load_contacts(companies["by_id"])
    except OutreachError as exc:
        if exc.code != "missing_data":
            return _exc_result(exc)
        contacts_loaded = {"items": [], "invalid": []}
        missing_collections.append("contacts.jsonl")
    try:
        signals_loaded = store.load_signals(companies["by_id"], catalog)
    except OutreachError as exc:
        if exc.code != "missing_data":
            return _exc_result(exc)
        signals_loaded = {"items": [], "invalid": []}
        missing_collections.append("signals.json")

    contacts = [
        dict(row)
        for row in sorted(contacts_loaded["items"], key=lambda item: item["id"])
        if row["company_id"] == company_id
    ]
    observations = [
        dict(row)
        for row in sorted(signals_loaded["items"], key=lambda item: item["id"])
        if row["company_id"] == company_id
    ]
    for row in observations:
        code = row.get("code")
        if code is None:
            row["market_status"] = "uncoded"
        elif code not in catalog:
            row["market_status"] = "unknown_code"
        elif catalog[code].get("confirmed"):
            row["market_status"] = "confirmed"
        else:
            row["market_status"] = "provisional"

    observed_codes = {row.get("code") for row in observations if row.get("code")}
    confirmed_defs = [
        dict(catalog[code])
        for code in sorted(observed_codes)
        if code in catalog and catalog[code].get("confirmed")
    ]
    fit = _compute_fit(company, contacts, observations, catalog)

    has_observation = bool(observations)
    has_contact_path = any(
        store.EMAIL_RE.match(str(row.get("email", "")))
        and row.get("email_status") != "invalid"
        for row in contacts
    )
    has_channel = has_contact_path or any(
        code in SALES_CHANNEL_CODES for code in observed_codes
    )
    missing: list[str] = []
    if not has_observation:
        missing.append("observation")
    if not has_contact_path:
        missing.append("contact_path")
    if not has_channel:
        missing.append("channel")

    return _ok(
        {
            "company": company,
            "contacts": contacts,
            "signals": {
                "observed": observations,
                "confirmed": confirmed_defs,
                "inferred": [],
                "inferred_note": "inferred notes are not stored in MVP-0; layers stay separate",
            },
            "qualification": {
                "status": "qualified" if not missing else "not_qualifiable",
                "missing": missing,
            },
            "fit": fit,
            "fit_weights_version": FIT_WEIGHTS_VERSION,
            "stored": False,
            "validation": {
                "contacts_invalid": contacts_loaded["invalid"],
                "signals_invalid": signals_loaded["invalid"],
                "missing_collections": missing_collections,
            },
        }
    )


# ---------------------------------------------------------------------------
# Write tools (append-only / pending-only)
# ---------------------------------------------------------------------------


def outreach_import_companies(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate rows, append accepted companies; same id supersedes (append-only)."""

    try:
        if not isinstance(rows, list):
            raise OutreachError("invalid_data", "rows must be a list")
        existing = _existing_companies()
        working: dict[str, dict[str, Any]] = dict(existing["by_id"])
        domain_owner: dict[str, str] = {
            row.get("domain", ""): row["id"]
            for row in existing["by_id"].values()
            if row.get("domain")
        }
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        for index, raw in enumerate(rows):
            result = store.validate_company(raw)
            if not result["ok"]:
                rejected.append(
                    {
                        "row": index,
                        "reason_code": result["reason_code"],
                        "problems": result["problems"],
                    }
                )
                continue
            row = result["row"]
            domain = row.get("domain") or ""
            owner = domain_owner.get(domain) if domain else None
            if owner is not None and owner != row["id"]:
                rejected.append(
                    {
                        "row": index,
                        "reason_code": "duplicate_domain",
                        "problems": [
                            {
                                "code": "duplicate_domain",
                                "field": "domain",
                                "message": f"domain already used by company '{owner}'",
                            }
                        ],
                    }
                )
                continue
            if row["id"] in working:
                old_domain = working[row["id"]].get("domain", "")
                if old_domain and domain_owner.get(old_domain) == row["id"]:
                    domain_owner.pop(old_domain, None)
            working[row["id"]] = row
            if domain:
                domain_owner[domain] = row["id"]
            accepted.append(row)
        if accepted:
            for row in accepted:
                store.append_jsonl(store.outreach_dir() / "companies.jsonl", row)
            store.append_event(
                "company_imported",
                ids={"ids": [row["id"] for row in accepted], "count": len(accepted)},
            )
        return _ok(
            {
                "accepted": len(accepted),
                "ids": [row["id"] for row in accepted],
                "rejected": rejected,
                "rejected_count": len(rejected),
            }
        )
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_import_contacts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate contacts; DNC matches are skipped and never stored."""

    try:
        if not isinstance(rows, list):
            raise OutreachError("invalid_data", "rows must be a list")
        companies = store.load_companies()
        suppressions = store.load_suppressions(required=True)
        existing = _existing_contacts(companies["by_id"])
        working: dict[str, dict[str, Any]] = dict(existing["by_id"])
        email_owner: dict[str, str] = {
            row["email"]: row["id"] for row in existing["by_id"].values()
        }
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        warnings: list[dict[str, Any]] = []
        suppressed_count = 0
        for index, raw in enumerate(rows):
            result = store.validate_contact(raw, companies["by_id"])
            if result["warnings"]:
                for warning in result["warnings"]:
                    warnings.append({"row": index, **warning})
            if not result["ok"]:
                rejected.append(
                    {
                        "row": index,
                        "reason_code": result["reason_code"],
                        "problems": result["problems"],
                    }
                )
                continue
            row = result["row"]
            company = companies["by_id"].get(row["company_id"], {})
            if store.suppression_match(
                row["email"], company.get("domain", ""), suppressions["entries"]
            ):
                suppressed_count += 1
                rejected.append(
                    {
                        "row": index,
                        "reason_code": "suppressed",
                        "problems": [
                            {
                                "code": "suppressed",
                                "field": "email",
                                "message": "contact matches suppression list; not stored",
                            }
                        ],
                    }
                )
                continue
            owner = email_owner.get(row["email"])
            if owner is not None and owner != row["id"]:
                rejected.append(
                    {
                        "row": index,
                        "reason_code": "duplicate_contact",
                        "problems": [
                            {
                                "code": "duplicate_contact",
                                "field": "email",
                                "message": f"email already stored for contact '{owner}'",
                            }
                        ],
                    }
                )
                continue
            if row["id"] in working:
                old_email = working[row["id"]].get("email")
                if old_email and email_owner.get(old_email) == row["id"]:
                    email_owner.pop(old_email, None)
            working[row["id"]] = row
            email_owner[row["email"]] = row["id"]
            accepted.append(row)
        if accepted:
            for row in accepted:
                store.append_jsonl(store.outreach_dir() / "contacts.jsonl", row)
            store.append_event(
                "contact_imported",
                ids={
                    "ids": [row["id"] for row in accepted],
                    "count": len(accepted),
                    "suppressed": suppressed_count,
                },
            )
        return _ok(
            {
                "accepted": len(accepted),
                "ids": [row["id"] for row in accepted],
                "rejected": rejected,
                "rejected_count": len(rejected),
                "suppressed": suppressed_count,
                "warnings": warnings,
            }
        )
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_record_signal(observation: dict[str, Any]) -> dict[str, Any]:
    """Append one signal observation; confirmed is always forced false."""

    try:
        if not isinstance(observation, dict):
            raise OutreachError("invalid_data", "observation must be an object")
        companies = store.load_companies()
        catalog = store.load_catalog()
        result = store.validate_signal(observation, companies["by_id"], set(catalog))
        if not result["ok"]:
            raise OutreachError(
                "invalid_data",
                "signal observation rejected",
                {
                    "reason_code": result["reason_code"],
                    "problems": result["problems"],
                },
            )
        row = result["row"]
        store.append_array_entry("signals.json", "signals", row)
        store.append_event(
            "signal_recorded",
            ids={
                "id": row["id"],
                "company_id": row["company_id"],
                "code": row.get("code"),
            },
        )
        return _ok({"signal": row, "warnings": result["warnings"]})
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_create_campaign(campaign: dict[str, Any]) -> dict[str, Any]:
    """Append a campaign; MVP-0 accepts channel email and status draft only."""

    try:
        if not isinstance(campaign, dict):
            raise OutreachError("invalid_data", "campaign must be an object")
        if campaign.get("status") not in (None, "draft"):
            raise OutreachError(
                "invalid_status",
                "MVP-0 creates status 'draft' only",
                {
                    "problems": [
                        {
                            "code": "invalid_status",
                            "field": "status",
                            "message": "status must be draft",
                        }
                    ]
                },
            )
        result = store.validate_campaign(campaign)
        if not result["ok"]:
            code = result["reason_code"] or "invalid_data"
            if code in (
                "unsupported_channel",
                "invalid_status",
                "invalid_email",
                "invalid_timestamp",
                "missing_field",
                "invalid_id",
            ):
                raise OutreachError(
                    code,
                    "campaign rejected",
                    {"problems": result["problems"]},
                )
            raise OutreachError(
                "invalid_data", "campaign rejected", {"problems": result["problems"]}
            )
        row = result["row"]
        if row.get("brief_ref"):
            if store.resolve_workspace_file(row["brief_ref"]) is None:
                raise OutreachError(
                    "missing_data", f"brief_ref not found: {row['brief_ref']}"
                )
        existing = _existing_campaigns()
        if row["campaign_id"] in existing["by_id"]:
            raise OutreachError(
                "already_exists", f"campaign '{row['campaign_id']}' already exists"
            )
        store.append_array_entry("campaigns.json", "campaigns", row)
        store.append_event("campaign_created", ids={"campaign_id": row["campaign_id"]})
        return _ok({"campaign": row})
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_draft_message(
    campaign_id: str,
    contact_id: str,
    subject: str,
    body: str,
    draft_id: str = "",
    supersedes: str = "",
) -> dict[str, Any]:
    """Append an immutable draft with draft_sha256; edits create a new draft."""

    try:
        if not store.is_valid_id(campaign_id):
            raise OutreachError("invalid_id", "campaign_id is not a valid id")
        if not store.is_valid_id(contact_id):
            raise OutreachError("invalid_id", "contact_id is not a valid id")
        campaigns = store.load_campaigns()
        if campaign_id not in campaigns["by_id"]:
            raise OutreachError("missing_data", f"campaign '{campaign_id}' not found")
        companies = store.load_companies()
        contacts = store.load_contacts(companies["by_id"])
        if contact_id not in contacts["by_id"]:
            raise OutreachError("missing_data", f"contact '{contact_id}' not found")
        if not isinstance(subject, str) or not isinstance(body, str):
            raise OutreachError("invalid_data", "subject and body must be strings")
        if len(subject) > 10000 or len(body) > 100000:
            raise OutreachError("invalid_data", "draft is too long")
        supersedes_id = supersedes or None
        if supersedes_id is not None and not store.is_valid_id(supersedes_id):
            raise OutreachError("invalid_id", "supersedes is not a valid draft id")

        outbox = _existing_outbox()
        if draft_id:
            if not store.is_valid_id(draft_id):
                raise OutreachError("invalid_id", "draft_id is not a valid id")
            if draft_id in outbox["by_id"]:
                raise OutreachError(
                    "already_exists", f"draft '{draft_id}' already exists"
                )
        else:
            for _ in range(10):
                candidate = f"draft-{uuid.uuid4().hex[:12]}"
                if candidate not in outbox["by_id"]:
                    draft_id = candidate
                    break
            if not draft_id:
                raise OutreachError("invalid_id", "could not allocate a draft id")

        rejected_ids = _rejected_draft_ids()
        active_ids = [
            row["draft_id"]
            for row in outbox["by_id"].values()
            if row["campaign_id"] == campaign_id
            and row["contact_id"] == contact_id
            and row["draft_id"] not in outbox["superseded"]
            and row["draft_id"] not in rejected_ids
        ]
        if supersedes_id is not None:
            old = outbox["by_id"].get(supersedes_id)
            if old is None:
                raise OutreachError(
                    "missing_data", f"supersedes draft '{supersedes_id}' not found"
                )
            if old["campaign_id"] != campaign_id or old["contact_id"] != contact_id:
                raise OutreachError(
                    "invalid_data",
                    "supersedes draft must have the same campaign and contact",
                )
            if supersedes_id in outbox["superseded"]:
                raise OutreachError(
                    "invalid_data", "supersedes draft is already superseded"
                )
            others = [item for item in active_ids if item != supersedes_id]
            if others:
                raise OutreachError(
                    "already_exists",
                    "another active draft exists for this campaign/contact",
                    {"active_draft_ids": others},
                )
        elif active_ids:
            raise OutreachError(
                "already_exists",
                "an active draft already exists for this campaign/contact",
                {"active_draft_ids": active_ids},
            )

        created_at = store.iso_ts(store.now())
        row = {
            "draft_id": draft_id,
            "campaign_id": campaign_id,
            "contact_id": contact_id,
            "subject": subject,
            "body": body,
            "created_at": created_at,
            "draft_sha256": store.draft_sha256(subject, body),
            "supersedes": supersedes_id,
        }
        store.append_array_entry("outbox.json", "drafts", row)
        store.append_event(
            "draft_created",
            ids={
                "draft_id": draft_id,
                "campaign_id": campaign_id,
                "contact_id": contact_id,
            },
            draft_sha256=row["draft_sha256"],
        )
        return _ok({"draft": row})
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_request_approval(
    draft_id: str, approval_id: str = "", requested_by: str = "outreach-mcp"
) -> dict[str, Any]:
    """Write a pending approval record with a gate snapshot; never approved."""

    try:
        if not store.is_valid_id(draft_id):
            raise OutreachError("invalid_id", "draft_id is not a valid id")
        outbox = store.load_outbox()
        draft = outbox["by_id"].get(draft_id)
        if draft is None:
            raise OutreachError("missing_data", f"draft '{draft_id}' not found")

        gate_result = gate.gate(draft_id)
        if "hash_mismatch" in gate_result["reasons"]:
            raise OutreachError(
                "hash_mismatch",
                "stored draft_sha256 does not match recomputed draft hash",
                {"gate": gate_result},
            )
        if gate_result["verdict"] != "pass":
            raise OutreachError(
                "gate_failed",
                "pre-send gate did not pass; approval request refused",
                {"gate": gate_result},
            )
        recomputed = store.draft_sha256(draft["subject"], draft["body"])
        if recomputed != draft["draft_sha256"]:
            raise OutreachError("hash_mismatch", "draft hash mismatch")

        approvals_loaded = store.load_approvals()
        if approval_id:
            if not store.is_valid_id(approval_id):
                raise OutreachError("invalid_id", "approval_id is not a valid id")
            if approval_id in approvals_loaded["by_id"]:
                raise OutreachError(
                    "already_exists", f"approval '{approval_id}' already exists"
                )
        else:
            for _ in range(10):
                candidate = f"apr-{uuid.uuid4().hex[:12]}"
                if candidate not in approvals_loaded["by_id"]:
                    approval_id = candidate
                    break
            if not approval_id:
                raise OutreachError("invalid_id", "could not allocate an approval id")
        for entry in approvals_loaded["by_id"].values():
            effective = entry.get("effective") or {}
            if effective.get("draft_id") == draft_id and effective.get("decision") in (
                "pending",
                "approved",
            ):
                raise OutreachError(
                    "already_exists",
                    "a pending or approved request already exists for this draft",
                    {"approval_id": effective.get("approval_id")},
                )

        requested_at = store.iso_ts(store.now())
        record = {
            "approval_id": approval_id,
            "campaign_id": draft["campaign_id"],
            "draft_id": draft_id,
            "draft_sha256": recomputed,
            "decision": "pending",
            "requested_at": requested_at,
            "requested_by": requested_by or "outreach-mcp",
            "gate": {
                "verdict": gate_result["verdict"],
                "checks": gate_result["checks"],
                "reasons": gate_result["reasons"],
                "warnings": gate_result["warnings"],
                "gate_version": gate_result["gate_version"],
                "evaluated_at": gate_result["evaluated_at"],
            },
            "decided_at": None,
            "approved_by": None,
            "note": "",
        }
        path = store.approvals_dir() / f"{approval_id}.json"
        if path.exists():
            raise OutreachError(
                "already_exists", f"approval '{approval_id}' already exists"
            )
        store._write_json_file(path, record)
        store.append_event(
            "approval_requested",
            ids={"approval_id": approval_id, "draft_id": draft_id},
            draft_sha256=recomputed,
        )
        return _ok({"approval": record, "pending_only": True, "send": False})
    except OutreachError as exc:
        return _exc_result(exc)


def outreach_add_suppression(
    value: str,
    kind: str,
    reason: str = "",
    added_by: str = "outreach-mcp",
) -> dict[str, Any]:
    """Append one restrictive suppression entry (email or domain)."""

    try:
        loaded = store.load_suppressions(required=False)
        candidate = {
            "value": value,
            "kind": kind,
            "reason": reason or "",
            "added_at": store.iso_ts(store.now()),
            "added_by": added_by or "outreach-mcp",
        }
        result = store.validate_suppression(candidate)
        if not result["ok"]:
            code = result["reason_code"] or "invalid_data"
            raise OutreachError(
                code, "suppression entry rejected", {"problems": result["problems"]}
            )
        entry = result["row"]
        for existing in loaded["entries"]:
            if (
                existing["kind"] == entry["kind"]
                and existing["value"] == entry["value"]
            ):
                raise OutreachError(
                    "already_exists", "suppression entry already exists"
                )
        store.append_array_entry("suppressions.json", "entries", entry)
        store.append_event(
            "suppression_added",
            ids={
                "kind": entry["kind"],
                "value_sha256": store.sha256_text(entry["value"])[:16],
            },
        )
        bundle_dir = evidence.write_suppression_evidence(entry, now_dt=store.now())
        return _ok({"suppression": entry, "evidence_dir": str(bundle_dir)})
    except OutreachError as exc:
        return _exc_result(exc)

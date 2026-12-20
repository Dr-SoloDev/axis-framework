"""Shared fixtures for AXIS Outreach tests (not collected as tests)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from axis_mcp.outreach import tools

CATALOG_CODES = (
    "NO_ONLINE_BOOKING",
    "SOCIAL_ONLY",
    "LINE_OA_PRESENT",
    "MARKETPLACE_PRESENT",
    "RUNNING_ADS",
    "STALE_SOCIAL_PAGE",
    "HIRING_SOCIAL_ROLE",
    "HIRING_OPS_ROLE",
    "REVIEW_STRONG",
    "REVIEW_WEAK",
    "COD_ONLY",
    "SEASONAL_PEAK",
    "STALE_CONTENT",
)

BASE_SUBJECT = "Quick idea for Acme"
BASE_BODY = (
    "Hi Owner, saw Acme may take bookings by phone only. "
    "Pre-release: E1 outside test not passed yet. Reply STOP to opt out."
)


def make_env(tmp_path: Path, monkeypatch, *, brand_avoid=None, catalog_confirmed=None):
    outreach = tmp_path / "outreach"
    outreach.mkdir(parents=True)
    workspace = tmp_path / "workspace"
    (workspace / "marketing" / "briefs").mkdir(parents=True)
    (workspace / "sales").mkdir(parents=True)
    avoid = (
        brand_avoid
        if brand_avoid is not None
        else ["forbidden brand phrase", "production ready"]
    )
    brand = {
        "name": "AXIS Framework",
        "positioning": "local-first AI org",
        "value_props": ["real files with SHA-256"],
        "voice": {"attributes": ["evidence-first"], "avoid": avoid},
        "links": [],
    }
    (workspace / "marketing" / "brand.json").write_text(
        json.dumps(brand, ensure_ascii=False), encoding="utf-8"
    )
    catalog_confirmed = set(catalog_confirmed or ())
    signals = [
        {
            "id": code.lower().replace("_", "-"),
            "code": code,
            "name": code,
            "confirmed": code in catalog_confirmed,
        }
        for code in CATALOG_CODES
    ]
    (workspace / "sales" / "signals.json").write_text(
        json.dumps({"signals": signals}, ensure_ascii=False), encoding="utf-8"
    )
    (outreach / "suppressions.json").write_text(
        json.dumps({"entries": []}), encoding="utf-8"
    )
    monkeypatch.setenv("SOLOCORP_OUTREACH_DIR", str(outreach))
    monkeypatch.setenv("SOLOCORP_WORKSPACE", str(workspace))
    monkeypatch.setenv("SOLOCORP_OUTREACH_NOW", "2026-12-20T10:00:00+00:00")
    monkeypatch.setenv("SOLOCORP_BUS_DIR", str(tmp_path / "bus"))
    env = SimpleNamespace(
        tmp=tmp_path,
        outreach=outreach,
        workspace=workspace,
        bus=tmp_path / "bus",
    )
    env.write_brief = lambda ref, text: _write_brief(env, ref, text)
    return env


def _write_brief(env, ref: str, text: str) -> Path:
    path = env.workspace / ref
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def company_row(company_id="c-acme", name="Acme", domain="acme.test") -> dict:
    return {
        "ts": "2026-12-20T10:00:00+00:00",
        "id": company_id,
        "name": name,
        "domain": domain,
        "website": f"https://{domain or 'acme.test'}",
        "country": "TH",
        "source_url": "https://acme.test/",
        "observed_at": "2026-12-20T09:00:00+00:00",
        "note": "",
    }


def contact_row(
    contact_id="p-acme-1",
    company_id="c-acme",
    email="owner@acme.test",
    status="verified",
    with_verification=True,
    name="Owner",
) -> dict:
    row = {
        "ts": "2026-12-20T10:00:00+00:00",
        "id": contact_id,
        "company_id": company_id,
        "email": email,
        "name": name,
        "role": "Owner",
        "email_status": status,
        "source_url": "https://acme.test/contact",
        "observed_at": "2026-12-20T09:00:00+00:00",
    }
    if status == "verified" and with_verification:
        row["verified_source"] = "owner attestation"
        row["verified_at"] = "2026-12-20T09:30:00+00:00"
    return row


def campaign_row(campaign_id="camp-001", **extra) -> dict:
    row = {
        "campaign_id": campaign_id,
        "name": "Q1 booking outreach",
        "goal": "book 5 demos",
        "channel": "email",
        "created_at": "2026-12-20T10:10:00+00:00",
    }
    row.update(extra)
    return row


def signal_row(
    sig_id="sig-001", company_id="c-acme", code="NO_ONLINE_BOOKING", **extra
) -> dict:
    row = {
        "id": sig_id,
        "company_id": company_id,
        "code": code,
        "value_text": "phone only",
        "value_num": None,
        "source_url": "https://acme.test/",
        "observed_at": "2026-12-20T09:00:00+00:00",
        "confirmed": False,
    }
    row.update(extra)
    return row


def seed_company(env, **over):
    result = tools.outreach_import_companies([company_row(**over)])
    assert result["ok"] and result["data"]["accepted"] == 1, result
    return result


def seed_contact(env, **over):
    result = tools.outreach_import_contacts([contact_row(**over)])
    assert result["ok"] and result["data"]["accepted"] == 1, result
    return result


def seed_campaign(env, **over):
    result = tools.outreach_create_campaign(campaign_row(**over))
    assert result["ok"], result
    return result


def seed_draft(
    env,
    *,
    draft_id="draft-001",
    campaign_id="camp-001",
    contact_id="p-acme-1",
    subject=BASE_SUBJECT,
    body=BASE_BODY,
    supersedes="",
):
    result = tools.outreach_draft_message(
        campaign_id,
        contact_id,
        subject,
        body,
        draft_id=draft_id,
        supersedes=supersedes,
    )
    assert result["ok"], result
    return result["data"]["draft"]


def seed_all(
    env,
    *,
    body=None,
    subject=None,
    campaign_extra=None,
    contact_extra=None,
    draft_id="draft-001",
):
    seed_company(env)
    seed_contact(env, **(contact_extra or {}))
    seed_campaign(env, **(campaign_extra or {}))
    draft = seed_draft(
        env,
        draft_id=draft_id,
        subject=subject if subject is not None else BASE_SUBJECT,
        body=body if body is not None else BASE_BODY,
    )
    return draft


def write_outbox(env, drafts: list[dict]) -> None:
    (env.outreach / "outbox.json").write_text(
        json.dumps({"drafts": drafts}, ensure_ascii=False, indent=2), encoding="utf-8"
    )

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
    home = tmp_path / "home"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OUTREACH_APPROVAL_KEY", "a" * 64)
    monkeypatch.setenv("OUTREACH_APPROVAL_KEY_ID", "k1")
    monkeypatch.delenv("SOLOCORP_OUTREACH_MAILBOX_DIR", raising=False)
    monkeypatch.delenv("SOLOCORP_OUTREACH_LIVE", raising=False)
    env = SimpleNamespace(
        tmp=tmp_path,
        outreach=outreach,
        workspace=workspace,
        bus=tmp_path / "bus",
        home=home,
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


# ---------------------------------------------------------------------------
# Phase 2 helpers (config, gates, anchored approvals, fake mailbox)
# ---------------------------------------------------------------------------

DEFAULT_PHASE2_NOW = "2026-12-21T03:00:00+00:00"  # Monday 10:00 Asia/Bangkok
DEFAULT_FROM_ADDRESS = "owner@axis.test"
DEFAULT_OPERATOR = "human-tester"


def set_now(monkeypatch, value: str) -> None:
    monkeypatch.setenv("SOLOCORP_OUTREACH_NOW", value)


def write_phase2_config(env, config: dict) -> None:
    (env.outreach / "send-config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def update_phase2_config(env, mutate) -> dict:
    path = env.outreach / "send-config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    mutate(config)
    write_phase2_config(env, config)
    return config


def configure_phase2(
    env,
    monkeypatch,
    *,
    adapter: str = "fake",
    send_enabled: bool = True,
    receive_enabled: bool = True,
    triage_enabled: bool = True,
    operator: str = DEFAULT_OPERATOR,
    from_address: str = DEFAULT_FROM_ADDRESS,
    extra_operators: list[str] | None = None,
    allowed_recipients: list[str] | None = None,
    allowed_domains: list[str] | None = None,
    self_test_ref: str | None = None,
    caps: dict | None = None,
    quiet_hours: dict | None = None,
    approval_max_age_hours: int = 72,
    stale_send_minutes: int = 10,
    now: str = DEFAULT_PHASE2_NOW,
) -> dict:
    monkeypatch.setenv("SOLOCORP_OUTREACH_NOW", now)
    refs = env.tmp / "refs"
    refs.mkdir(parents=True, exist_ok=True)
    legal = refs / "legal-counsel.md"
    attestation = refs / "owner-email-attestation.md"
    clean = refs / "clean-room-signoff.md"
    optin = refs / "owner-opt-in.md"
    for path, text in (
        (legal, "counsel sign-off fixture\n"),
        (attestation, "owner attested verified-email source fixture\n"),
        (clean, "clean-room signoff fixture\n"),
        (optin, "owner opt-in fixture\n"),
    ):
        path.write_text(text, encoding="utf-8")
    mailbox_dir = env.tmp / "mailbox"
    mailbox_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("SOLOCORP_OUTREACH_MAILBOX_DIR", str(mailbox_dir))
    (env.workspace / "sales" / "reply_intents.json").write_text(
        json.dumps(
            {
                "version": "1.0",
                "intents": [
                    "unsubscribe",
                    "objection",
                    "pricing_question",
                    "interested",
                    "info_request",
                    "not_now",
                    "wrong_person",
                    "out_of_office",
                    "other",
                    "empty",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    config = {
        "version": 1,
        "phase2": {
            "send_enabled": send_enabled,
            "receive_enabled": receive_enabled,
            "triage_enabled": triage_enabled,
            "kill_switch": {
                "engaged": False,
                "reason": "",
                "changed_at": None,
                "changed_by": None,
            },
            "allowed_operators": [operator, *(extra_operators or [])],
            "allowed_recipients": list(allowed_recipients or []),
            "allowed_domains": list(allowed_domains or []),
            "owner_opt_in_ref": str(optin),
            "caps": caps
            or {
                "per_day_total": 10,
                "per_domain_per_day": 1,
                "per_approval_attempts": 1,
                "soft_bounce_limit": 2,
            },
            "quiet_hours": quiet_hours
            or {
                "enabled": True,
                "start": "18:00",
                "end": "09:00",
                "tz": "Asia/Bangkok",
                "weekdays_only": True,
            },
            "approval_max_age_hours": approval_max_age_hours,
            "stale_send_minutes": stale_send_minutes,
        },
        "gates": {
            "legal_counsel_ref": str(legal),
            "owner_email_source_attestation_ref": str(attestation),
            "clean_room_signoff_ref": str(clean),
            "anchor_key_id": "k1",
            "owner_self_test_send_id": self_test_ref,
        },
        "mailbox": {
            "adapter": adapter,
            "credential_source": "env",
            "from_address": from_address,
        },
    }
    write_phase2_config(env, config)
    env.phase2_refs = {
        "legal": legal,
        "attestation": attestation,
        "clean": clean,
        "optin": optin,
    }
    env.mailbox_dir = mailbox_dir
    env.config = config
    env.operator = operator
    env.from_address = from_address
    return config


def seed_phase2(
    env,
    *,
    company_id: str = "c-acme",
    company_name: str = "Acme",
    domain: str = "acme.test",
    contact_id: str = "p-buyer",
    email: str = "buyer@acme.test",
    campaign_id: str = "camp-001",
    draft_id: str = "draft-001",
    approval_id: str = "apr-001",
    subject: str = BASE_SUBJECT,
    body: str = BASE_BODY,
    approve: bool = True,
    approved_by: str = "human-approver",
    contact_status: str = "verified",
    with_verification: bool = True,
    draft_extra: dict | None = None,
) -> dict:
    from axis_mcp.outreach import cli

    company = tools.outreach_import_companies(
        [company_row(company_id=company_id, name=company_name, domain=domain)]
    )
    assert company["ok"] and company["data"]["accepted"] == 1, company
    contact = tools.outreach_import_contacts(
        [
            contact_row(
                contact_id=contact_id,
                company_id=company_id,
                email=email,
                status=contact_status,
                with_verification=with_verification,
            )
        ]
    )
    assert contact["ok"] and contact["data"]["accepted"] == 1, contact
    campaign = tools.outreach_create_campaign(
        campaign_row(
            campaign_id=campaign_id,
            sender_name="AXIS Team",
            sender_reply_to="hello@axis.test",
            opt_out_text="Reply STOP to opt out",
        )
    )
    assert campaign["ok"], campaign
    draft = tools.outreach_draft_message(
        campaign_id,
        contact_id,
        subject,
        body,
        draft_id=draft_id,
        supersedes=(draft_extra or {}).get("supersedes", ""),
    )
    assert draft["ok"], draft
    requested = tools.outreach_request_approval(draft_id, approval_id)
    assert requested["ok"], requested
    if approve:
        payload, code = cli.decide(approval_id, "approved", "", approved_by)
        assert code == 0, payload
    return {
        "company_id": company_id,
        "contact_id": contact_id,
        "campaign_id": campaign_id,
        "draft_id": draft_id,
        "approval_id": approval_id,
        "email": email,
        "draft": draft["data"]["draft"],
    }


def ensure_self_test(env, monkeypatch) -> str:
    """Perform a real human-triggered self-test send to Owner's own address."""

    from axis_mcp.outreach import send

    if getattr(env, "self_test_send_id", None):
        return env.self_test_send_id
    seed_phase2(
        env,
        company_id="c-axis",
        company_name="AXIS",
        domain="axis.test",
        contact_id="p-self",
        email=env.from_address,
        campaign_id="camp-self",
        draft_id="draft-self",
        approval_id="apr-self",
    )
    payload, code = send.execute_send("apr-self", env.operator)
    assert code == 0 and payload["ok"], payload
    send_id = payload["data"]["send_id"]
    update_phase2_config(
        env, lambda cfg: cfg["gates"].__setitem__("owner_self_test_send_id", send_id)
    )
    env.self_test_send_id = send_id
    return send_id

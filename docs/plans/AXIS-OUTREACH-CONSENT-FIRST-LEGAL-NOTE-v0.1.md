# AXIS OUTREACH — CONSENT-FIRST / OPT-IN ONLY — LEGAL NOTE v0.1

> **Date:** 2026-12-21 · **Status:** 🟡 DRAFT — docs only · **ไม่ implement · ไม่ commit** · **ไม่ใช่คำแนะนำทางกฎหมาย**
> **Authority:** Owner direction via CEO (2026-12-21): AXIS Outreach switches to **consent-first / opt-in only** — no cold email; email only people who allowed receiving news from us. Refines zero-storage Option A.
> **Maker:** Legal — ตุลย์ (Head of Legal, Compliance & Governance) · **Checker:** CEO / Owner + human Thai counsel (when required)
> **Parents:** `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-LEGAL-NOTE-v0.1.md` · `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` · `docs/prds/PRD-AXIS-OUTREACH-v0.2.md` · `ADR-046` · `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-TAINT-LIST.md` · `docs/plans/AXIS-OUTREACH-PHASE2-LEGAL-GATES-v0.1.md` (historical for any send path)
> ⚠️ **ไม่ใช่คำแนะนำทางกฎหมาย** — เอกสารนี้ไม่ตีความ PDPA/กฎหมายอีเมลการตลาดและไม่อ้างมาตราที่ไม่ได้ตรวจ ข้อกฎหมายต้องให้ทนายไทยยืนยันก่อนใช้จริง โดยเฉพาะก่อนแคมเปญ opt-in จริงครั้งแรก

---

## 1. Consent-first — what changes, what remains

**Confirmation (honest):** Switching to opt-in only **removes the cold-email / unsolicited-marketing risk class by design** — the module and process no longer target people who never asked to hear from us, and there is no scraped/bought/guessed contact route. It does **not** remove the obligations that attach to **any** opt-in newsletter, and it does not make an invalid consent valid.

This holds only if: the recipient personally opted in to receive **news/marketing from us** by email; the consent is current and matches the sender/brand; there is a record; no purchased/imported/scraped list, no pre-ticked/bundled consent, no "consent" from an unrelated third party. If any of that fails, the cold-email risk class returns.

| Obligations that remain for opt-in newsletters | Where it lives / owner |
|:--|:--|
| **Consent record + proof** — who, when, how, what wording/version, scope ("news from us"), source/channel; **double opt-in confirmation** is the recommended stronger proof (counsel to confirm what is required) | **Owner / ESP** — not the AXIS module |
| **Unsubscribe** — clear mechanism in every message, honored promptly after request, never re-add without fresh consent; keep a minimal do-not-contact/suppression record | **Owner / ESP** — not the AXIS module |
| **Sender identity + honest subject/header** — real sender name/reply-to, no deceptive subject or hidden sender; pre-release/honesty suffix where applicable | Owner (human sender) / ESP |
| **Privacy notice** at point of collection — purpose, who processes, rights (access/correct/delete/object/withdraw consent), contact channel | Owner / ESP |
| **Retention of consent/unsubscribe records** — kept as long as needed to prove consent and honor withdrawal; period to confirm with counsel | Owner / ESP |
| **Rights requests** — access/delete/object/withdraw handled by Owner/ESP; deletion vs keeping minimal suppression record to be confirmed by counsel | Owner / ESP |
| **Processor/transfer** — ESP and any external LLM/provider terms, security, and cross-border disclosure | Owner (contracts/notice); counsel to review |

**Clear statement:** the AXIS module holds **no subscriber list, no consent record, no unsubscribe list, no DNC store**. It cannot prove consent for the Owner and does not act as the Owner's record.

---

## 2. What the zero-storage module must state (hard rules)

1. **Advisory only** — output carries `advisory:true`, `storage:false`, `sends:false`, `network:false`, `check_version`; `pass` means only "text matched the copy rules".
2. **Must name what it did not check** — `checks_not_performed` must include at least: `consent_on_file`, `consent_scope`, `unsubscribe_status`, `do_not_contact`, `recipient_exists`, `recipient_verified`, `deliverability`, `send_caps`. (Proposed Δ to PRD v0.2 Δ-Z-1.)
3. **Never imply permission** — no field, tool, reason code, doc or output may say `allowed`, `approved`, `consented`, `eligible`, `ready to send`, `cleared`, `compliant`, or "pass = allowed to send". Docs/README/help must repeat: **"pass ≠ permission to send; check your own opt-in list / ESP."**
4. **Cannot check consent/unsubscribe/DNC** — module has no list, no recipient field, no store; it must report `consent_checked:false` (or equivalent in `checks_not_performed`) and never claim otherwise.
5. **No subscriber data stored** — zero-storage hard rules 1–10 of the zero-storage legal note still apply in full: no files/logs/echo, no PII keys (`email`/`to`/`recipient`/`name`/`phone`/`contact`/`company_id` → `pii_not_accepted`), no import/list/DNC/suppression/campaign store, no network/LLM/telemetry/accounts/secrets, stdin-only CLI, deterministic versioned rules.
6. **Reply triage stays advisory** — an `unsubscribe` suggestion or `prompt_injection_flag` is a suggestion only; the module cannot suppress, reply, or act. Tell the human to process it in their own ESP/list.
7. **Opt-in claim belongs to the Owner's process, not the module** — the module must not output "consent verified" or similar. Safe wording: "we only email people who opted in; this checker does not store or verify your list."

---

## 3. Counsel review — status

**Recommendation: still NOT a module release gate; recommended (advisory) before the Owner runs the first real opt-in campaign — scope narrowed to newsletter/opt-in.**

- Releasing the zero-storage assistive module does **not** require prior counsel sign-off (same reasoning as zero-storage note §3: no storage/send/network/PII processing by the module; G1/P2-1 were send-path preconditions).
- **Before the first real opt-in campaign**, have Thai counsel review the opt-in/newsletter flow. Scope = newsletter/opt-in only; cold-email/anti-spam questions are no longer needed (assuming no cold email).
- **Responsibility labels to keep:** Tool = assistive, rule-based, not legal advice · Owner = sender and controller of the subscriber/consent data · ESP = processor under its terms · SoloCorp/vendor = software provider, receives nothing.

**Questions for counsel (5 short items — no invented citations):**
1. What must a consent record capture to be valid and provable (fields, wording/version, timestamp, source), and is **double opt-in** required or recommended?
2. What privacy notice must appear at signup, and what must each email contain (sender identity, unsubscribe/withdraw-consent wording)?
3. How quickly must an unsubscribe request be honored, and what **minimal suppression record** may we keep afterwards without conflicting with deletion requests?
4. How long should consent/unsubscribe records be retained, and what should we do when consent is withdrawn or a list is cleaned?
5. If we use an ESP and/or an external AI model for drafting, what disclosures, contracts, or transfer questions apply?

---

## 4. Clean-room / taint / MIT carryover + gates if storage or sending returns

**Carryover (unchanged):**
- `AXIS-OUTREACH-CLEAN-ROOM-TAINT-LIST.md` stays in force — tainted handles remain walled to advisory/license/observed-behaviour only.
- Per-contributor Clean-Room Sign-off (incl. `Clean-Room-No-Taint` addendum) still required in PR description + first commit trailer; maker ≠ checker.
- Repo remains **MIT**; `integrations/sellbird-thai/` stays **AGPL-3.0-only**, separate; no Sellbird import/copy/prompts/fixtures.
- PRD v0.2 Option A hard rules (stateless, no PII fields, no file read, 4 compute tools) stay.

**If anything returns to AXIS, legal gates re-activate immediately:**

| If AXIS adds back… | Gates that kick back in |
|:--|:--|
| **Any subscriber/consent/unsubscribe/suppression storage** (raw or hashed) | **G1 / P2-1 counsel sign-off** returns; PDPA storage obligations (consent proof record, notice, rights process, retention, security); Phase-1 storage contract (FR-01…FR-12, FR-55…FR-59), PII gitignored + scans, minimal suppression record (R3). Hashed identifiers treated as personal data until counsel says otherwise. Consent-first **data model required**: consent record reference, scope, timestamp/source, unsubscribe status, proof. |
| **Send helper / mailbox / inbox / anything that can send or receive** | Full Phase 2 gates **P2-1…P2-11** + G1–G7 (counsel sign-off narrowed to opt-in, sender identity, test-to-Owner-first, kill switch, keyed hash-bound human approval, suppression/DNC gate fail-closed, bounce/unsubscribe fail-safe, no auto-reply, rate caps/quiet hours, audit evidence) **plus** a consent-first send-time gate (approval linked to a valid consent record for the recipient/scope). |
| **Inbox / reply ingest** | FR-50…FR-54 + inbox privacy rules (plain-text excerpt only, gitignored, retention, rights) + consent-first data model. |
| **External LLM / provider / telemetry** | Processing/disclosure + cross-border assessment; privacy notice update; counsel review; consent-first notice updated. |
| **Any credentials/secrets** | Secrets outside repo (env/0600), never in logs/evidence; secret scans. |

---

## 5. Safe privacy/claims wording (consent-first, safe to say)

**EN:** "We only email people who opted in to hear news from us. AXIS Outreach is a local text checker: it stores nothing, sends nothing, and does not verify consent or store your subscriber list — you keep your opt-in and unsubscribe records in your own email tool. Paste text only; you send from your own mailbox."
**TH:** "เราส่งอีเมลเฉพาะคนที่เลือกสมัครรับข่าวสารจากเราแล้ว AXIS Outreach เป็นตัวตรวจข้อความในเครื่อง: ไม่เก็บข้อมูล ไม่ส่งอีเมล และไม่ตรวจสอบ consent หรือเก็บรายชื่อผู้สมัคร — คุณเก็บหลักฐาน opt-in และรายการ unsubscribe ไว้ในเครื่องมืออีเมลของคุณเอง วางเฉพาะข้อความ และคุณส่งจากกล่องจดหมายของคุณเอง"

**Do not say:** "consent guaranteed", "PDPA-compliant", "legally cleared", "stores nothing anywhere" (host/session logs, clipboard, OS, and ESP are outside the module).

---

*Legal (ตุลย์) — consent-first legal note v0.1 · docs only · ไม่ commit · ไม่ใช่คำแนะนำทางกฎหมาย · แตะเฉพาะไฟล์นี้*

# ADR-047: AXIS Outreach — consent-first / opt-in only policy (no cold outreach, no discovery, no audience storage)

**วันที่:** 2026-12-21
**สถานะ:** **✅ Accepted** — Owner อนุมัติ + CEO ตรวจ 2026-12-23 (ข้อ A1–A8) · docs only (branch `feat/axis-outreach-phase2`) · ยังไม่มีโค้ด/แก้ config — การแก้โค้ด/config รอหลัง baseline window (≥ `2026-12-28T00:00Z`)
**Maker:** Architect (พี่ทรงศักดิ์) — subagent · **Checker:** CEO (เทอโบ) ตรวจ 2026-12-23 · **Owner (Dr.solodev) อนุมัติ L5 2026-12-23**
**เกี่ยวกับ:** Owner/CEO direction 2026-12-21 (AXIS Outreach = **consent-first / opt-in only** — no cold email/discovery/prospect lists; email only to people who allowed receiving news) · **Refines** ADR-046 (zero-storage stateless module) · PRD `docs/prds/PRD-AXIS-OUTREACH-v0.2.md` + `docs/prds/PRD-AXIS-OUTREACH-v0.3-consent-first.md` (consent-first amendment; 5th tool Δ-C-2) · Legal zero-storage note `docs/plans/AXIS-OUTREACH-ZERO-STORAGE-LEGAL-NOTE-v0.1.md` (+ consent-first legal note) · **Withdrawn:** ADR-045 · ADR-044 data contract retired
**Detailed design:** [`docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md`](../docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md) (rev 2026-12-21 consent-first)

> เอกสารนี้ไม่ใช่คำแนะนำทางกฎหมาย · ไม่มี code/config · ไม่มี send/network/storage ใน module

---

## บริบท

Owner directive (2026-12-21, ต่อจาก directive zero-storage): AXIS Outreach ต้องเป็น **consent-first / opt-in only** —
**ห้าม cold email, ห้าม discovery/prospect lists, ส่งอีเมลเฉพาะคนที่อนุญาตให้รับข่าวสารแล้ว** เท่านั้น

ข้อเท็จจริงที่ใช้ (ตรวจ 2026-12-21):

- ADR-046 (Proposed): stateless zero-storage module, 4 compute tools (`module_info`, `check_message`, `check_claims`, `reply_triage_suggest`), ไม่มี storage/PII/send; PR #261 (`7993128`) parked; merged #260 storage code รอ removal PR
- PRD v0.2: Option A stateless text checker; owner constraint "do not collect/store personal data"; 4 tools; CLI stdin only; Δ requests (`checks_not_performed`, `pii_not_accepted`, `text_sha256` ❓)
- Legal zero-storage note: vendor exposure ลดลงมาก แต่ **human sender ยังเป็นผู้รับผิดชอบตามกฎหมาย** (PDPA/email marketing/anti-spam); ห้ามเคลม " legally compliant / nothing anywhere stored"; counsel review ยังแนะนำก่อนส่งจริง (advisory)
- v0.1/ADR-044 storage contract (contacts/companies/signals/prospect-like records/suppressions/replies/sends) ขัดทั้ง directive zero-storage และ consent-first — ถูก retire แล้ว

## การตัดสินใจ

### D1 — Policy: **consent-first / opt-in only**

- AXIS Outreach มีไว้ช่วยตรวจ **ข้อความสำหรับผู้รับที่ opt-in แล้ว** (newsletter, announcement, product/community update ที่ผู้รับอนุญาตให้รับข่าวสาร) — เท่านั้น
- **ต้องไม่มีในผลิตภัณฑ์ (permanent prohibitions; จะเปิดได้ต้องมี ADR ใหม่ + Owner อนุมัติ):**
  - cold/unsolicited email, cold sequences, follow-up automation, lead/prospect scoring หรือ buyer-intent
  - discovery/scraping/enrichment/import contacts/companies/prospect/lead/audience lists
  - การเก็บ contacts, subscribers, audience, replies, suppressions/DNC, sends, approvals, drafts/campaigns, signals ใน module
  - send/inbox/mailbox adapter, auto-reply, approval/send queues, caps/quiet hours/kill switch สำหรับส่ง
- Module ทำได้แค่ **copy advisory checks** ต่อข้อความที่ผู้ใช้ส่งเข้ามาในหน่วยความจำ — ไม่ใช่ช่องทางขาย/หาลูกค้า

### D2 — Ownership boundary: audience/consent/unsubscribe อยู่ใน ESP/mail tool ของ Owner

- **รายชื่อผู้รับ (audience), consent record, unsubscribe preferences, DNC/suppression, การส่ง/รับจริง** อยู่ใน **ESP / mail tool / CRM ของ Owner เอง** — นอก AXIS ทั้งหมด
- AXIS zero-storage module **ไม่เก็บ** contacts/subscribers/audience/replies/suppressions; **ไม่อ่านไฟล์**; **ไม่มี credential**; **ไม่มี send/fetch**
- **AXIS ตรวจสอบ consent ไม่ได้ (honest limit):** module ไม่มีข้อมูลผู้รับ/consent/DNC — output ต้องรายงานชัด `consent_record_not_checked: true`, `dnc_not_checked: true` + `checks_not_performed[]` (`consent_record`, `do_not_contact`, `recipient_exists`, `recipient_verified`, `deliverability`, `send_caps`); `module_info` รายงาน `consent_verification: "outside_module"`, `audience_storage: false`, `cold_outreach: false` (สอดคล้อง PRD v0.3 FR-C-03; ไม่มี field `consent_verified: true`/`approved`/`allowed`/`cleared`)
- `verdict: pass` = ข้อความผ่านกฎ copy เท่านั้น — **ไม่ใช่** การยืนยัน consent, ไม่ใช่สิทธิ์ให้ส่ง, ไม่ใช่ความเห็นทางกฎหมาย; ผู้ส่ง (human) ตรวจ consent/unsubscribe ใน ESP ของตนก่อนส่งเอง

### D3 — Refine ADR-046: 4 → 5 compute tools (+ static checklist), module_info strings

- คง 4 tools เดิม (`outreach_module_info`, `outreach_check_message`, `outreach_check_claims`, `outreach_reply_triage_suggest`) — すべて pure/in-memory ไม่มี write
- **เพิ่ม (recommended, 5th): `outreach_consent_checklist()`** — static compute-only, **ไม่มี input, ไม่มี storage/state**, คืน checklist ก่อนส่งสำหรับ opted-in email/newsletter: รายการ `{id, requirement, owner: "human", status: "not_checked"}` เช่น audience มาจาก opt-in list ใน ESP, consent record อยู่ที่ Owner/ESP, ไม่ใช่รายชื่อที่ซื้อ/ scrape, มี unsubscribe mechanism + opt-out wording, sender identity ชัด, claims ตรวจกับ `offer_facts`, honesty suffix, ไม่มีผู้รับนอก opted-in audience, ไม่ auto-reply — พร้อม `advisory: true, storage: false, sends: false, network: false, verified_by_module: false, consent_verification: "outside_module", check_version`
  - **Reconcile PRD v0.3 Δ-C-2:** PRD v0.3 เสนอ optional `subject/body/kind` เพื่อบอก presence findings (`present: true|false|"unknown"|"not_checkable_by_text"`, `human_only[]`, `status:"human_action_required"`, ไม่มี pass verdict) — ยัง compute-only/no-storage เหมือนกัน; design นี้เลือก **static no-input** ตาม Owner directive ("static compute-only, no input/storage") และเปิดเป็น OQ ให้ Owner เลือก variant; ถ้ารับ variant ต้องคง invariant เดิมทั้งหมด (no storage/state, no pass verdict, no consent attestation keys)
- `outreach_module_info` เพิ่ม: `policy: "consent-first"`, `consent_verification: "outside_module"`, `audience_storage: false`, `cold_outreach: false`, `tools` = 5, `copy_scope: "opt_in_email_newsletter"` (flags เดิม `storage/writes/network/llm/telemetry/sends: false` คงอยู่)
- `outreach_check_message` copy/wording ปรับเป็น **opted-in email/newsletter copy check** (ไม่ใช่ "cold pre-send gate"): คงกฎ v1.1.0 (subject/body/word caps, merge tags, banned phrases + `brand_avoid`, links ≤1, opt-out wording, honesty suffix, warnings); output เพิ่ม `consent_record_not_checked: true`, `dnc_not_checked: true`, `advisory: true`, `sends: false`, `checks_not_performed[]`
- PII-named keys (`email, to, recipient, recipients, cc, bcc, phone, name, contact, company_id, deal_id, subscriber(s), audience, list, consent, consent_record, source_url`) → reject ด้วย reason code `pii_not_accepted` (ไม่มี echo ค่า); keys อื่นนอก schema (`path`, `file`, `url`, `draft_id`, nested) → `invalid_data`
- CLI: `solocorp outreach check` อ่าน draft จาก **stdin เท่านั้น** (ไม่มี body ใน argv, ไม่มี `--file`, ไม่เขียน output file) — กัน shell history; `consent-checklist` static; ไม่มี state

### D4 — Legal/compliance posture (honest)

- module ไม่เก็บ/ไม่ใช้/ไม่เปิดเผยข้อมูลส่วนบุคคล → ลดภาระ vendor; **แต่ผู้ส่งยังมีหน้าที่ตามกฎหมาย** (lawful basis/notice, sender identity, opt-out honoring, accuracy, rights) — consent-first เป็นนโยบายผลิตภัณฑ์ ไม่ใช่การรับรอง legal compliance
- counsel gate R5/G1 ไม่ใช่ release gate ของ module (ตาม Legal note §3) — แต่ **แนะนำให้ human Thai counsel ตรวจก่อนส่งแคมเปญจริงครั้งแรก** และก่อนใช้ถ้อยคำด้าน compliance ใด ๆ; ถ้าเพิ่ม storage/send/network/LLM ในอนาคต gate เดิมกลับมาทันที (Legal note §4)

### D5 — Removal/migration plan: **ไม่เปลี่ยน** (ยืนยัน)

- **PR #261:** ปิดเป็น superseded (ไม่ merge, ไม่ cherry-pick)
- **Removal PR บน `main` (หลัง #260):** ลบ storage/CLI (`store.py`, `cli.py`, `scripts/outreach_approve.py`), เขียน `gate.py` เป็น pure, `tools.py`/`server.py` เป็น 5 tools, `outreach/README.md` เป็น zero-storage + consent-first contract, ลบ/เขียน tests ตาม design §5 (เพิ่ม zero-storage + consent/policy tests)
- **Module ยัง disabled by default** ใน `opencode.jsonc` / module registry จนกว่า QA + Owner check (maker ≠ checker, D2/D3 evidence) — ไม่เปิดอัตโนมัติหลัง merge
- ไม่มี data migration (ไม่มี production data); local runtime files เดิม = Owner ลบเอง manual; `outreach/` ใน git มีแค่ `README.md`
- Effort ไม่เปลี่ยน: ~2–3 focused days ❓ (5 tools เพิ่มงานเล็กน้อย)

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| **Consent-first zero-storage assistive module (เลือก)** | ✅ ไม่มี cold outreach/discovery/prospect; ไม่มี PII เก็บ; ยังได้ copy checks/claims/triage/checklist |
| Cold email/outreach engine (ADR-044/045 เดิม) | ❌ ขัด Owner direction + zero-storage; PR #261 ปิด |
| Consent management ใน module (เก็บ audience/consent) | ❌ กลับมาสู่ storage/PII; ขัด directive — อยู่ใน ESP ของ Owner |
| ตรวจ consent ผ่าน API/ไฟล์ของ ESP | ❌ ต้องมี credential/network/file read; ขัด stateless/zero-storage — ทำที่ ESP เอง |
| ลบ module ทั้งหมด | ❌ เสีย rule logic ที่มีค่า; ยังต้องมีเครื่องมือช่วย lint copy |

## Open questions — ✅ มีคำตอบแล้ว (Owner 2026-12-23 ผ่าน CEO; A1–A8)

1. tool ที่ 5 `outreach_consent_checklist()` → **อนุมัติ** (static, no input, no storage) · PRD v0.2 → 5 tools (A2)
2. รายการ checklist → **อนุมัติตาม design** · เพิ่ม/ตัดรายการภายหลังได้โดยไม่ต้องแก้ ADR (A2)
3. กฎ `outreach_check_message` สำหรับ newsletter → **คง caps/links ของ gate v1.1.0** (body ≤220 words · links ≤1) · bump `check_version` → **1.2.0** (consent flags) (A5)
4. `module_info` fields (`policy`, `consent_verification`, `audience_storage`, `cold_outreach`, `copy_scope`) → **อนุมัติชื่อตามข้อเสนอ** (A2/A3)
5. `outreach/README.md` path + `shared_services` layer + module **disabled by default** → **คงไว้** (A6)
6. ปิด PR #261 + removal PR บน `main` แยก (ไม่ cherry-pick) → **ยืนยัน** (A7)
7. Reconcile PRD v0.3 → **เลือก static no-input** (`outreach_consent_checklist()`) ตาม Owner directive · ยืนยัน consent labels `consent_record_not_checked` / `consent_verification:"outside_module"` ในทุก response · attestation keys (`consent=true`, `subscribed=true`) → reject `invalid_data` (A2)

**เงื่อนไขแนบ:** module ยัง **ไม่ enable** จนกว่าจะมี D2/D3 evidence (maker ≠ checker) · การแก้ code/config ใด ๆ รอหลัง baseline window (`2026-12-28T00:00Z`)
**หลักฐานการอนุมัติ:** [`bus/evidence/2026-12-23/adr-046-047-owner-approval-2026-12-23.md`](../bus/evidence/2026-12-23/adr-046-047-owner-approval-2026-12-23.md)

---

*ADR-047 (✅ Accepted 2026-12-23) — Maker: Architect · Checker: CEO (เทอโบ) · Owner (L5): Dr.solodev*

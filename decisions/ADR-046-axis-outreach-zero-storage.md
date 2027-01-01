# ADR-046: AXIS Outreach — stateless, zero-storage module (no personal data collected or stored)

**วันที่:** 2026-12-21
**สถานะ:** **✅ Accepted** — Owner อนุมัติ + CEO ตรวจ 2026-12-23 (ข้อ A1–A8) · docs only (branch `feat/axis-outreach-phase2`) · ยังไม่มีโค้ด/แก้ config — การแก้โค้ด/config รอหลัง baseline window (≥ `2026-12-28T00:00Z`)
**Maker:** Architect (พี่ทรงศักดิ์) — subagent · **Checker:** CEO (เทอโบ) ตรวจ 2026-12-23 · **Owner (Dr.solodev) อนุมัติ L5 2026-12-23**
**เกี่ยวกับ:** Owner directive 2026-12-21 (re-plan AXIS Outreach ให้ **ไม่เก็บ/ไม่รวบรวมข้อมูลส่วนบุคคลเลย** — zero-storage) · **Supersedes/amends:** ADR-044 (D2/D3/D4 data contract + D7), **withdraws** ADR-045 (Phase 2 send/receive/anchor/mailbox/triage) · PRD `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` (storage features retired) · Legal memo `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` (PDPA minimization) · `rules/06-certification.md`
**Detailed design:** [`docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md`](../docs/plans/AXIS-OUTREACH-ZERO-STORAGE-DESIGN-v0.1.md)
**Amended by:** [`ADR-047-axis-outreach-consent-first.md`](ADR-047-axis-outreach-consent-first.md) — consent-first/opt-in only policy; 5th static tool `outreach_consent_checklist()` (4 → 5 compute tools); honest-limit flags `consent_record_not_checked`/`dnc_not_checked`.

> เอกสารนี้ไม่ใช่คำแนะนำทางกฎหมาย · ไม่มี code/config ใน Phase นี้ · Phase 2 storage/send code บน PR #261 ถูก **parked** และเสนอให้ปิด/ไม่ merge

---

## บริบท

Owner directive (2026-12-21): AXIS Outreach ต้อง **ไม่เก็บและไม่รวบรวมข้อมูลส่วนบุคคล** — re-plan เป็น zero-storage

สถานะปัจจุบัน (ตรวจ 2026-12-21):

- **Merged (#260):** MVP-0 storage engine — `axis_mcp/outreach/{store,cli,tools,gate,server}.py`, 14 tools (7 read / 7 append-only write), `outreach/` runtime data contract (companies/contacts/signals/campaigns/outbox/approvals/suppressions/events), human approval CLI, tests 5 ไฟล์ — เก็บ contacts/emails/approval trail บนดิสก์ (gitignored)
- **Draft/parked (#261, commit `7993128`):** Phase 2 MVP-1 — keyed anchor, send path, mailbox adapter (IMAP/SMTP), reply fetch/triage, config/gates/evidence; 32 ไฟล์ +9,590 บรรทัด (`anchor.py` 860, `send.py` 1,218, `triage.py` 870, `fetch.py` 753, `config.py` 552, `gateway`/`mailbox*`/`store` + tests 8 ไฟล์) — เก็บ sends/anchors/replies/inbox/suppressions/proposals บนดิสก์
- Registry/config: `outreach` ลงทะเบียนใน `config/module-registry.json`, `config/departments.json` (`shared_services`, ไม่ใช่แผนก), `opencode.jsonc` (disabled default)
- ข้อเท็จจริง PDPA: Legal memo §2.1/§2.5/§2.6 ระบุการเก็บ contact/signal/activity/approval เป็นข้อมูลส่วนบุคคลและต้องมีฐานกฎหมาย/retention/counsel — การไม่เก็บเลยลดความเสี่ยงนี้ทั้งหมด

## การตัดสินใจ

### D1 — รูปร่างใหม่: **stateless, zero-persistence MCP module (pure functions เท่านั้น)**

- Module = **ชุดฟังก์ชันบริสุทธิ์** รับข้อความ/พารามิเตอร์จากผู้เรียกในแต่ละ call → คืนผล deterministic ในหน่วยความจำ แล้วจบ
- **ไม่มี**: data directory, ไฟล์ข้อมูล, `outreach/` runtime store, approval/outbox/inbox/sends/suppressions/proposals/anchors, events/evidence, log ของ input, telemetry, accounts, ประวัติ, cache ข้าม call, env config, secrets
- **ไม่รับ recipient email/contact** — schema ไม่มี field `to`/`email`/`recipient`/`contact` และ reject unknown fields; ตรวจ **เฉพาะข้อความ** (copy lint) — การส่ง/ผู้รับ/DNC อยู่ในมือมนุษย์/ระบบอื่นนอก AXIS
- In-memory ต่อ call; bounded input (schema + size caps); deterministic (ไม่มี timestamp/random ใน output); `check_version` คงที่ต่อ ruleset
- **Model calls / network / subprocess / filesystem = 0** ใน module

### D2 — Tool surface ใหม่: 4 tools (read/compute only) + ไม่มี write tool เลย

| Tool | หน้าที่ |
|:--|:--|
| `outreach_module_info()` | static identity/capabilities: `storage:false, writes:false, network:false, llm:false, telemetry:false, sends:false`, tool list, `check_version` |
| `outreach_check_message(subject, body, *, opt_out_text="", brand_avoid=[], allow_merge_tags=false)` | deterministic pre-send copy check: subject/body/word caps, merge tags, banned phrases (module list + caller `brand_avoid`), links ≤1, opt-out wording, honesty suffix, invisible chars (warn), exclamation (warn) → `{verdict: pass|blocked, checks[], reasons[], warnings[], check_version}` |
| `outreach_check_claims(text, offer_facts=[])` | numeric/superlative tokens not present in caller-supplied `offer_facts` → `{verdict: ok|unmatched|blocked, unmatched[], check_version}` |
| `outreach_reply_triage_suggest(text)` | ephemeral deterministic suggestion: enum category (embedded versioned list v1.0), `prompt_injection_flag`, matched rule ids, `needs_human_review`; **ไม่เก็บ** suggestion/text |

- ไม่มี: import/list/signals/campaign/draft/approval/suppression/send/fetch/triage-store tools — ทั้งหมด retired
- `outreach_pre_send_gate` เดิม (draft_id + files) ถูกแทนที่ด้วย `outreach_check_message` (ข้อความตรง ไม่มี file/draft)
- `outreach_check_brand` แยกไม่จำเป็น — `brand_avoid` เป็น input ต่อ call ใน `check_message`
- Output ไม่ echo body เต็ม; แสดง rule ids/indices/reason codes (และ matched token เฉพาะ claims tool ที่ผู้เรียกส่งมาเอง)

### D3 — Privacy & security architecture

- **ไม่มี disk writes โดยโครงสร้าง** — module ไม่ import `pathlib`/`os`/`shutil`/`tempfile`/`sqlite3`/`logging`; ไม่มี `open(..., "w")`; ไม่มี data dir; `SOLOCORP_OUTREACH_DIR` ไม่ถูกอ่าน (unused)
- **ไม่ log input/output** — คืน JSON ทาง MCP เท่านั้น; ไม่มี `print`/`logging` ใน tool path; ไม่มี events/evidence
- **ไม่ network/LLM/subprocess** — ไม่ import `socket`/`urllib`/`http`/`smtplib`/`imaplib`/`ssl`/`subprocess`; ไม่มี model call
- **ไม่มี secrets/env** — module ไม่ต้องใช้ env ใด; ไม่มี key/token
- **Untrusted text:** regex/NFKC/string ops เท่านั้น — ไม่ eval/exec/format/template render; ข้อความจาก reply เป็น data ไม่ใช่คำสั่ง
- **Fail-closed:** input ผิด schema / เกินขนาด / unknown field / check raise → `invalid_data` / `input_too_large` / `check_error` (verdict `blocked`) — ไม่มี "pass เพราะไม่มีข้อมูล"
- **Schema PII-free:** ไม่มี field email/ชื่อ-ที่อยู่/เบอร์/source_url; caller ส่งข้อความที่ตนจะตรวจเท่านั้น
- **Audit:** ไม่มี audit persistence (ไม่มีอะไรให้ audit); honest note: MCP host/client อาจบันทึก tool call ใน session transcript ของผู้ใช้ — นอกขอบเขต module; module ไม่เพิ่ม log เอง

### D4 — Supersede/withdraw contracts

- **ADR-044:** คงรูป module `outreach` (shared platform module, ไม่ใช่แผนก, prefix `outreach_`, stdio) — **ยกเลิก D2/D3/D4 data contract และ D7 storage evolution** (ไม่มี `outreach/` data files/tools เขียน/approval records/suppression store อีก)
- **ADR-045:** **withdrawn ทั้งฉบับ** (send path/keyed anchor/mailbox adapter/reply ingest/suppression storage/config/gates) — PR #261 ถูกปิด/ไม่ merge; เอกสาร `docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md` + `PHASE2-LEGAL-GATES`/`CLEAN-ROOM-TAINT-LIST` กลายเป็น historical/superseded
- **PRD:** M1–M4/M6 storage requirements, M7 reply storage, approval/send/suppression requirements retired; คงเฉพาะ deterministic copy checks (M5 rules) + reply triage suggestion (FR-50…54 แบบไม่เก็บ)
- **Sales/CMO:** ยังเป็นเจ้าของข้อมูลของตน (pipeline/brand/briefs) — outreach ไม่อ่าน/ไม่เขียนไฟล์ใด ๆ; DNC/suppression เป็นความรับผิดชอบของ Sales/Owner ในระบบของเขา; gate verdict = copy check ไม่ใช่ authorization ให้ส่ง
- **`sales/reply_intents.json`** (เพิ่มใน #261): เสนอ **ไม่ต้องมีไฟล์ tracked** — enum ฝังเป็น versioned constant ใน module (drift test เทียบกับค่า v1.0); ถ้า Sales ต้องการไฟล์กลางจริงค่อยตกลงแยก (OQ-3)

### D5 — Removal / migration plan (ไม่มี production data ให้ migrate)

1. **PR #261:** ปิดเป็น superseded (ไม่ merge; เก็บบranch/commit `7993128` ไว้อ้างอิงหรือลบหลัง ADR-046 ผ่าน) — ไม่ต้อง cherry-pick อะไร
2. **Follow-up PR บน `main` (หลัง ADR-046 ผ่าน + Owner ack):**
   - ลบ: `axis_mcp/outreach/{store,cli}.py`; `scripts/outreach_approve.py`; `outreach/` data contract ใน `outreach/README.md` (เขียนใหม่เป็น stateless contract)
   - เขียนใหม่: `gate.py` → pure text rules (ไม่มี `store`/file read), `tools.py` → 4 tools, `server.py`, `__init__.py` (`PHASE = "zero-storage"`)
   - ลบ tests: `test_outreach_store.py`, `test_outreach_approval.py` (+ phase2 8 ไฟล์บน #261); เขียนใหม่ `test_outreach_gate.py`/`test_outreach_module.py`; เพิ่ม `test_outreach_zero_storage.py`
   - อัปเดต: `config/module-registry.json` description, `opencode.jsonc` description/counts, `.gitignore` (ลบ `outreach/*` ถ้าไม่มี data dir), doc counts tests (`test_mcp_card.py`/`test_mcp_hub.py`/`test_pool_audit_evidence.py` ตาม tool/module count ใหม่)
   - ข้อมูล runtime เดิม (ถ้ามีบนเครื่องทดสอบ) = ผู้ใช้/Owner ลบเอง manual; module ไม่อ่าน/ไม่ลบ
3. **Effort:** ~2–3 focused days (ลบ net ~3,000+ บรรทัดหลัง #260; #261 ~9,590 ไม่ merge) + D2/D3 evidence

### D6 — ผลกระทบด้าน compliance

- ไม่มี PII collection/storage/retention ใน module → PDPA retention/data-subject/delete steps, counsel gate, mailbox credentials, suppression storage, evidence PII ทั้งหมด **ไม่เกี่ยวข้องกับ module อีก** (การส่งจริงนอก AXIS ยังเป็นความรับผิดชอบของผู้ส่ง)
- Legal memo §2.7 privacy wording ใช้งานง่ายขึ้น: "module ตรวจข้อความในหน่วยความจำ ไม่เก็บ ไม่ส่งout"

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| **Stateless assistive module (เลือก)** | ✅ ไม่มี PII เก็บ, surface เล็ก 4 tools, pure/deterministic, ตรวจง่าย, ยังรักษาคุณค่า copy gate/claims/triage |
| BYO-storage (module เขียนไฟล์ให้ caller-defined store) | ❌ ยังเป็นผู้เขียนข้อมูล/ลบ/retention กำกวม; รับได้เฉพาะ **per-call context input** (brand_avoid/offer_facts) ที่ไม่เก็บ — รวมอยู่ในตัวเลือกแรก |
| ลบ module ทั้งหมด (ไม่มี tool) | ❌ ทิ้ง gate logic ที่มีค่า/clean-room MIT; ลบมากแต่เสียประโยชน์ |
| คง storage + minimize/redesign | ❌ ขัด Owner directive "ไม่เก็บเลย" |
| คง storage หลัง flag off | ❌ โค้ด/ความเสี่ยง/ภาระ test ยังอยู่; Director ต้องการไม่เก็บ |

## Open questions — ✅ มีคำตอบแล้ว (Owner 2026-12-23 ผ่าน CEO; A1–A8)

1. `outreach/README.md` → **คง path เดิม** เขียนใหม่เป็น stateless contract (A6)
2. ชื่อ tools → **คง prefix `outreach_` ตามข้อเสนอ** — `outreach_module_info`, `outreach_check_message`, `outreach_check_claims`, `outreach_reply_triage_suggest` (+ 5th `outreach_consent_checklist` ตาม ADR-047) (A3)
3. `sales/reply_intents.json` → **ฝัง enum constant ใน module + drift test** ไม่มีไฟล์ tracked ใหม่ (A4)
4. module disabled by default → **คง disabled** จนกว่า QA + Owner ตรวจ (A6)
5. `shared_services` layer (ADR-044 D1) → **คงไว้** (A6)
6. PR #261 → **ปิดเป็น superseded** (ไม่ merge, ไม่ cherry-pick) + **removal PR บน `main` แยก** หลัง window (A7)
7. rule severity → **คงเหมือน gate v1.1.0** (claims = warn เหมือนเดิม) · bump `check_version` → **1.2.0** เพราะ output เพิ่ม consent flags (`consent_record_not_checked`, `dnc_not_checked`, `advisory`, `sends`, `checks_not_performed[]`) (A5)

**เงื่อนไขแนบ:** module ยัง **ไม่ enable** จนกว่าจะมี D2/D3 evidence (maker ≠ checker) · การแก้ code/config ใด ๆ รอหลัง baseline window (`2026-12-28T00:00Z`)
**หลักฐานการอนุมัติ:** [`bus/evidence/2026-12-23/adr-046-047-owner-approval-2026-12-23.md`](../bus/evidence/2026-12-23/adr-046-047-owner-approval-2026-12-23.md)

---

*ADR-046 (✅ Accepted 2026-12-23) — Maker: Architect · Checker: CEO (เทอโบ) · Owner (L5): Dr.solodev*

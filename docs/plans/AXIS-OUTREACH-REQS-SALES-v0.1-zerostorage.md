# AXIS Outreach — Sales Requirements Memo v0.2 (zero-storage / stateless)

> **From:** Sales (เซลส์) · **Constraint:** Owner directive 2026-12-21 — Outreach เก็บข้อมูลส่วนบุคคล/ไฟล์ถาวรไม่ได้ (stateless assistive only); ไม่มี send/inbox; ไม่แตะ `sales/` (ADR-044)
> **Supersedes:** `AXIS-OUTREACH-REQS-SALES-v0.1.md` (storage parts dropped) · **Status:** draft, not committed

## 1. Jobs still served with zero-storage tools

| Job | Tool (stateless) | Note |
|:--|:--|:--|
| Review a draft from my own file/text | `check_draft(subject, body, opt_out?, links_count?)` → findings | text in, findings out; no copy kept |
| Check claims / merge tags / links / banned phrases / length / subject rules | same call — one response, all findings | deterministic, rule-based only, no LLM |
| Score / self-check before paste | `score_text` / checklist จากข้อความที่ paste | ไม่มีที่เก็บ lead; คิดจาก input อย่างเดียว |
| Reply classification suggestion | `classify_reply(reply_text)` → enum + `prompt_injection_flag` + reason | paste reply → suggestion; ไม่บันทึก |
| Objection prep / playbook suggestion | `objection_prep(objection_text)` | advisory only |
| Campaign checklist (signal → offer → CTA → opt-out) | `campaign_checklist(text, lang)` → checklist | no state |
| Thai/EN checks (ZWSP, NFKC, พ.ศ.) | in `check_draft`, warn-level | deterministic |
| Extract value phrases from brief | `translate_value(text)` (pattern เดิมของ Sales) | stateless |

Gating rule: tool รับข้อความที่คนมีอยู่แล้ว → คืน findings ใน call เดียว → ไม่เขียนอะไรลงที่ไหน.

## 2. Jobs lost (and acceptable outside-AXIS alternative)

- Contact lists / lead DB / ICP discovery sweep → Owner ใช้ CRM/sheet/mail ของตัวเอง; AXIS ไม่เก็บ prospect.
- Deal linking (`lead_id ↔ deal_id`) / dedupe against `sales/pipeline.json` → dropped; Outreach อ่าน/เขียน `sales/` ไม่ได้ (ADR-044). ถ้า Owner ต้องการ deal records → Sales MCP (`sales/pipeline.json` + `activities.jsonl`) ตามที่ Owner เลือก; คนกรอก deal_id เอง.
- Suppression memory (DNC) → drop จาก Outreach; DNC check ทำในเครื่องมือฝั่ง Owner (mail/CRM/send tool); Outreach บอกได้แค่ว่า "DNC not checked" ไม่ pretend ว่าตรวจแล้ว.
- Outbox approvals / send queue → drop; approval + sending อยู่ใน mail/CRM ของ Owner; approval record ผูก hash เป็นของฝั่ง Owner tool.
- Sweep / follow-up debt / forecast automation → drop; Sales MCP ยังมี `sales_followup_debt`/`sales_forecast` บน `sales/pipeline.json` (existing contract, ไม่ใช่ outreach storage).
- Reply ingest / threads / bump automation → drop; Owner paste reply เข้า `classify_reply` เอง.

## 3. Input / output expectations (per call, no persistence)

- **Input:** `subject` (≤80 chars), `body` (text), `lang` (`th|en`), optional caller-provided flags (เช่น `opt_out_present`, `links_count`). **ไม่รับ recipient email/name**; reply text อาจมีชื่อ — tool ห้าม append/store และ error message ห้าม echo ข้อความ input.
- **Output:** `findings[]` { `code` (UPPER_SNAKE), `severity: block|warn`, `message` (ไทย/EN ตาม `lang`), `suggested_fix`, `span?` (optional) }; `advisory_checks_passed: bool`; `checked: [...]`; ไม่ echo input ทั้งก้อน.
- **Deterministic:** same input → same output, ลำดับ finding คงที่; no randomness, no clock-dependent rules (หรือระบุ rule-set version).
- **Limits:** input เกินขนาด → `input_too_large` (ห้าม truncate เงียบ); ชนิดผิด → `invalid_input`; no LLM, no network.
- **No write tools:** tool list ไม่มี write/append/approve/send/pause/resume; ไม่สร้างไฟล์ config.
- **Language:** ข้อความไทย/EN ตาม `lang`; rule ใช้ได้ทั้งสองภาษา.

## 4. Acceptance criteria (measurable)

- One call returns **all** findings (block+warn) — ไม่ต้องเรียกซ้ำ ไม่มี finding หาย.
- **Zero files written**: snapshot repo/data dir ก่อน-หลังเรียกทุก tool เหมือนเดิม; `git status` ไม่มีไฟล์ใหม่; ไม่มี temp file ค้าง.
- **No logging of inputs**: stdout/stderr/log ที่ประกาศได้ไม่มี subject/body/reply text; มี test ยืนยัน.
- Same input → same output (golden tests, stable ordering).
- ทุก rule มี ≥1 positive + ≥1 negative test; Thai corpus (ZWSP, NFKC, พ.ศ.) ครอบคลุม.
- Rule config หาย/พัง → **fail-closed** `config_unavailable` (ไม่ตอบ "ผ่าน").
- Advisory boundary unchanged: no send, no approval record, human ส่งเองนอก AXIS.
- No pricing/contract approval: output ไม่ตัดสินราคา/ส่วนลด/สัญญา.

## 5. Top risks / pet peeves

1. **Leakage via logs/crash dumps:** "stateless" ที่เขียน input ลง traceback/log = เก็บ PII ทางอ้อม → ต้อง redact error, ไม่มี verbose log, test ว่า input ไม่โผล่ใน log/exception.
2. **"No storage ≠ no consent / no PDPA":** ไม่เก็บไม่ได้แปลว่าส่งได้ — ยังต้องเป็น human decision + ฐานทางกฎหมายก่อนส่งนอก AXIS; tool ห้าม imply "ผ่านแล้วส่งได้".
3. **Advisory confused with approval:** `advisory_checks_passed: true` จะถูกอ่านเป็น "อนุมัติแล้ว" → ใช้ชื่อ advisory, ข้อความชัดว่าไม่ใช่การอนุมัติ, ไม่มี approval record/send; และห้ามอ่าน "ไม่มี DNC finding" เป็น "DNC clear" — ต้องบอก "DNC not checked".

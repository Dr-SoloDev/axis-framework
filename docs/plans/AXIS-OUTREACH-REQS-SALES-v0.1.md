# AXIS Outreach — Sales Requirements Memo v0.1 (Phase 0)

> **From:** Sales (เซลส์) · **Source:** `sales/README.md` · `sales/pipeline.json` · `sales/signals.json` · `sales/targets.json` · `docs/plans/SELLBIRD-ANALYSIS-v0.1.md` §3 · `docs/plans/THAI-SIGNAL-CATALOG-v0.1.md` · `sales-new` MCP tools
> **Status:** draft for Phase 0 requirements gathering — not committed

## 1. Jobs-to-be-done (discovery → qualify → outreach → reply → pipeline)

| ขั้น | งานที่ Sales ต้องได้ | เส้นชัย |
|:--|:--|:--|
| **Discover** | หาบัญชี Thai SME ที่มี signal สังเกตได้ (`LINE_OA_PRESENT`, `SOCIAL_ONLY`, `NO_ONLINE_BOOKING`, `RUNNING_ADS`, `HIRING_OPS_ROLE`, `STALE_SOCIAL_PAGE`) พร้อม `source_url` + `observed_at` | ทุก lead มีแหล่งที่มา ไม่มีอีเมลเดา ไม่มี login-scrape |
| **Qualify** | fit score ที่อธิบายเหตุผลได้ แยก **Observed / Confirmed / Inferred** (Confirmed = Owner/CMO เท่านั้น) | เปิด component ได้ทุกคะแนน ไม่มีตัวเลขที่ invent |
| **List** | 1 lead = 1 account+contact, dedupe, `email_status` ชัด (default `unknown`) | ทุก lead ผูกกับ account/domain ที่ไม่ซ้ำ |
| **Outreach** | draft แรกจาก signal ที่ confirmed + offer ที่ตกลงแล้ว; ภาษาไทย; **ไม่ส่ง** | draft มีเวอร์ชัน + hash, ผ่าน pre-send gate |
| **Reply** | จัดประเภท inbound (interested / not now / wrong person / OOO / opt-out / injection) → next step + log | ทุก classification มีรหัส enum และ flag injection |
| **Pipeline** | stage / next_step / activity / follow-up debt / forecast — อ่านจาก `sales/pipeline.json` เท่านั้น | stage ตรงกับ 6 stage ของ Sales; ไม่มี stage ชุดที่สอง |

## 2. Data & linking (`outreach/` ↔ `sales/pipeline.json`)

**หลัก:** Sales MCP ยังเป็นเจ้าของตัวเลข pipeline. Outreach ไม่มี pipeline สำเนาของตัวเอง.

| ไฟล์ | เจ้าของ write | อะไร |
|:--|:--|:--|
| `outreach/leads.json` | Outreach | `lead_id`, `account`, `domain`, `website`, `channels[]`, `fit_score`+components, `signals[{code, value_text, observed_at, source_url, confidence: observed|inferred}]`, `contact{name, role, email, email_status}`, `status: discovered|qualified|disqualified`, `deal_id` (null จนกว่า qualify), `updated_at` |
| `outreach/drafts.jsonl` | Outreach (append-only) | `draft_id`, `lead_id`, `version`, `subject`, `body`, `sha256`, `status: draft|pending_review|approved|rejected`, `approver`, `approved_at`, `approved_sha256` |
| `outreach/threads.jsonl` | Outreach (append-only) | `thread_id`, `lead_id`, `ts`, `direction`, `classification`, `note` |
| `outreach/offers.json` | CMO / Owner (Sales อ่าน) | offer ที่ตกลงแล้ว + source claims |
| `sales/pipeline.json` | **Sales MCP เท่านั้น** | deal: `deal_id`, `account`, `stage`, `amount_usd`, `owner`, `next_step`, `email_status`, `email`, `updated_at` — Outreach อ่านได้ เขียนไม่ได้ |
| `sales/signals.json` | Owner/CMO (catalog) | **catalog เดียว** ของ signal codes — `outreach` อ้าง `code` เท่านั้น ไม่ copy |
| `sales/suppressions.json` | Owner / Sales | **DNC เดียว** ทั้ง org (email + domain/subdomain) — outreach reuse ไฟล์นี้ ไม่สร้างชุดที่สอง |
| `sales/activities.jsonl` | Sales MCP (append-only) | activity ต่อ deal (kind: note/call/email/meeting/proposal) |

- **Linking rule:** ตอน qualify → Sales MCP สร้าง deal row ใน `sales/pipeline.json` (แนะนำ `deal_id` = `lead_id` หรือ field `lead_id` ชัดเจน) → `outreach/leads.json` เขียน `deal_id` กลับ (Outreach เป็นเจ้าของ field นี้ใน leads) → หลังจากนั้น stage/amount/next_step เปลี่ยนที่ Sales เท่านั้น; `threads.jsonl` แปลงเป็น `sales_log_activity(deal_id, kind, note)` ผ่าน Sales MCP.
- **Stage mapping:** Sellbird ใช้ `new/talking/meeting_booked/proposal/won/lost` — ของเราคือ `lead/qualified/proposal/negotiation/won/lost`; ต้องมี mapping table เดียวใน outreach importer (ไม่เก็บ stage ของ Sellbird ลง pipeline).
- **กติกาไฟล์:** schema versioned + `_meta` เหมือน `sales/README.md`; ไฟล์หาย/พัง = `missing_data`/`invalid_data` ไม่เดา; append-only กับไฟล์ที่ชื่อ `.jsonl`.

## 3. MVP-0 capabilities (ไม่มีการส่ง) + later + acceptance criteria

**MVP-0 must-have**
1. **Lead schema validation** (`outreach_leads_validate` / import): reject แถวเสียพร้อมเหตุผล 필드, ไม่ drop เงียบ.
2. **Signal observation validation** against `sales/signals.json` codes: reject unknown code; `observed` ต้องมี `source_url` + `observed_at`; `inferred` แยกชัด.
3. **Deterministic fit score** ตาม THAI-SIGNAL-CATALOG §5 (มีช่องทางขาย 30 · signal เจ็บ 30 · เข้าถึงได้ 25 · กำลังลงทุน 15) + reason ต่อ component; ไม่ใช้ LLM ในคะแนน.
4. **Draft artifact store** + `outreach_draft_create` (สร้าง/แก้เป็นเวอร์ชันใหม่, sha256, status `draft` เท่านั้น).
5. **Unified pre-send gate** — ใช้ตัวเดียวกับ `sales_pre_send_check` (ห้าม fork): unverified email · empty subject/body · subject หลายบรรทัด · >80 chars · body >1200 chars · >220 words · DNC (email + domain/subdomain) · merge tags ทุกรูปแบบ · banned phrases · links ≤1 · opt-out wording · NFKC/invisible chars · exclamation.
6. **Dedupe** lead/account/domain/email against `sales/pipeline.json` + `sales/suppressions.json` ก่อนเพิ่ม.
7. **Reply taxonomy** enum เดียวกับ `sales_reply_triage` + flag prompt-injection.
8. **No network, no send, no external CRM** — tool list ต้องไม่มี send/approve/resume/pause.

**Later (ส่ง/รับจริง):** approval bound to exact `sha256` ของ draft version; sending จาก inbox ของ Owner เท่านั้น; quiet hours + daily limits + bounce limit; opt-out/bounce → append เข้า `sales/suppressions.json` อัตโนมัติ; thread correlation; propose stage change (Sales MCP เป็นคนเขียน).

**Acceptance criteria (measurable)**
- 100% แถว invalid ถูก reject พร้อม reason code + 0 แถวหายเงียบ (test fixture ต่อ rule).
- Fit score deterministic: input เดียวกัน → output เดียวกัน; ทุก component อธิบายได้.
- 0 draft ที่ไม่มี `sha256`; `approved` มี `approved_sha256` ตรงกับ `sha256` และ approver เป็น human.
- 0 network calls / 0 send paths ใน MVP-0 (audit tool list + network egress test).
- Gate: ทุก block/warn rule มี ≥1 positive + ≥1 negative test; DNC domain/subdomain test ผ่าน.
- 1 ค fired: lead qualified 1 ครั้ง → 1 deal row ใน `sales/pipeline.json` + 1 activity; ไม่มี duplicate deal_id.
- Stage mapping: ทุก stage จาก importer ผ่าน mapping table และทุก output อยู่ใน 6 stage ของ Sales.

## 4. Hard safety rules

- ❌ **ไม่ส่งอีเมล/ข้อความ** โดยไม่มี recorded human approval ผูกกับ draft version hash (Outreach เป็น draft-only จนกว่า Phase ส่งจะผ่าน)
- ❌ `email_status` ≠ `verified` → block (risky/guess/invalid/unknown ห้าม approved)
- ❌ Suppression ต้องถูก honored: ตรวจ `sales/suppressions.json` (email exact + domain/subdomain); **ไม่มีไฟล์ = "ไม่ได้ตรวจ" → fail-closed สำหรับการส่ง**, บอกตามตรง
- ❌ ไม่ sync กับ external CRM ใดๆ — `sales/pipeline.json` + `activities.jsonl` เท่านั้น
- ❌ ไม่ approve pricing / ส่วนลด / สัญญา — Sales agents เสนอได้ เจ้าของตัดสิน (ไม่ให้ agent ตั้ง amount_usd เป็น deal ปิด)
- ❌ ไม่ scrape หลัง login · ไม่ LinkedIn automation · ไม่เดาอีเมล · ไม่เก็บ PII เกินจำเป็น
- ❌ ไม่ confirm signal แทน Owner/CMO · ไม่ auto-send · ไม่ approve/reject ในนามคน
- ❌ missing data = `missing_data` ไม่เดา; ห้ามรายงาน ✅ โดยไม่มี exit code/หลักฐาน

## 5. Top 3 risks / pet peeves (จาก Sellbird comparison §3)

1. **Gate สองสำเนา → drift:** ของเราตอนนี้ weaker กว่า Sellbird (ยังไม่มี NFKC/invisible chars, merge-tag variants, links ≤1, word cap). ถ้า outreach เขียน gate ใหม่ = 2 ซอร์ส; ต้อง shared implementation เดียว + tests (ดู Phase 3 ข้อ 1).
2. **Two sources of truth:** Sellbird มี companies/prospects/conversations/outbox/stages เป็นของตัวเอง (`new/talking/meeting_booked/...`) → ถ้า outreach เลียนแบบ pipeline ของเรา จะมี stage สองชุด, DNC สองที่, forecast แตก. เปิดทางเดียว: `lead_id` ↔ `deal_id`, Sales เป็นเจ้าของ pipeline fields, suppression ไฟล์เดียว.
3. **AGPL + Thai reality:** Sellbird AGPL-3.0 → ห้าม copy code เข้า repo ใช้เป็น process แยกเท่านั้น; cold email ไทยยังติด deliverability (domain warmup, verifier) และ **LINE คือช่องทางหลักของ SME** → outreach ห้ามออกแบบเป็น email-only; ต้องเก็บ `channels` และไม่สัญญา "ส่งได้" จนกว่าจะพิสูจน์.

# ADR-044: AXIS Outreach — shared platform module (not a department) + data contract

**วันที่:** 2026-12-20
**สถานะ:** **Proposed** — Phase 0 (docs only) · รอ CEO/Owner ตรวจ · ยังไม่มีโค้ด/การเปลี่ยน config
**Maker:** Architect (พี่ทรงศักดิ์) — subagent · **Checker:** CEO / Owner (ยังไม่ตรวจ)
**เกี่ยวกับ:** ADR-041 (1 MCP = 1 แผนก) · ADR-043 (open-core + memory) · ADR-030 (open-core ของ Content) · ADR-040 (single source of truth) · `rules/06-certification.md` (maker ≠ checker, ตรวจไม่ได้ = ไม่ผ่าน) · `docs/plans/SELLBIRD-ANALYSIS-v0.1.md`

---

## บริบท

CEO/Owner อนุมัติแนวทางสร้าง **AXIS Outreach** — outreach engine ของเราเอง
license **MIT** เขียนแบบ **clean-room** ให้ Support ทั้ง Sales และ CMO.
Sellbird (AGPL-3.0) ใช้เป็น **benchmark ด้านพฤติกรรมเท่านั้น** — ไม่คัดลอกโค้ด
ไม่คัดลอก prompt ไม่คัดลอก skill/playbook.

Phase 0 = เอกสารอย่างเดียว: ADR นี้ + `outreach/README.md` (data contract)
ห้ามแก้โค้ด, ห้ามแก้ `opencode.jsonc`/`config/`, ห้าม commit.

## ข้อเท็จจริงที่ใช้ตัดสิน (ตรวจ 2026-12-20)

| # | ข้อเท็จจริง | ที่มา |
|:-:|:--|:--|
| 1 | ADR-041: แผนก = มี MCP ของตัวเอง + Head + Bus + D1–D4; planned ต้อง `mcp: null` | `decisions/ADR-041-*.md`, `config/departments.json` |
| 2 | Sales เป็น planned (`mcp: null`); legacy `sales` MCP ถูกถอด; `sales-new` เป็น external pilot (`/home/drsolodev/axis-sales-mcp`) ไม่ได้ลง module registry | `config/departments.json`, `scripts/setup-outside.py` |
| 3 | CMO เป็น operational (D1–D4) และ scope เขียนไว้ชัด: "never produces media, sends, or approves budget/contracts" | `config/departments.json` |
| 4 | platform MCP ปัจจุบัน = `solocorp`, `central-bus`, `axis-status` (infrastructure ไม่มี domain งาน) | `config/departments.json` → `support_layers.platform` |
| 5 | repo นี้เป็น MIT; Domain Packs = commercial; runtime data ของผู้ใช้เป็นของผู้ใช้ 100% | ADR-043, `pyproject.toml` |
| 6 | precedent โมดูลใน repo: `axis_mcp/caio/server.py`, `axis_mcp/status/server.py` (รัน `-m axis_mcp.<x>.server`) | โค้ดใน repo |
| 7 | `scripts/setup-outside.py` localize เฉพาะ path ของ repo (`BUNDLED_ROOT`) และปิด external `legal-new`/`sales-new` เมื่อไม่มีโฟลเดอร์ | `scripts/setup-outside.py` |
| 8 | กติกา: ตรวจไม่ได้ = ไม่ผ่าน (fail-closed) | `rules/06-certification.md` §7 |
| 9 | data contract เดิม: `sales/` (Sales owns) และ `marketing/` (CMO owns) แยกกันอยู่แล้ว | `sales/README.md`, `marketing/README.md` |
| 10 | ยังไม่มี ADR-044 หรือโฟลเดอร์ `outreach/` | `ls decisions/ outreach/` |

---

## การตัดสินใจ

### D1 — รูปร่าง: **shared platform service module `outreach` — ไม่ใช่แผนก**

| ตัวเลือก | ผล |
|:--|:--|
| แผนกใหม่ `outreach` | ❌ ต้องเพิ่ม Head/profile/Bus + D1–D4 และเป็น L5 (org structure) · ซ้ำกับ Sales ที่ planned อยู่ · `planned: sales` + แผนกใหม่จะชนขอบเขต |
| ฝังใน Sales MCP | ❌ Sales ยัง planned (`mcp: null`) · `sales-new` เป็น external repo ที่ไม่อยู่ใน registry · ต้อง promote Sales (L5) และรวมโค้ดสองบ้าน |
| ฝังใน CMO MCP | ❌ ขัด scope CMO ("never produces/sends") · ผูก outreach กับ marketing data |
| ฝังทั้ง Sales และ CMO | ❌ สองผู้เขียน → สองความจริง (ADR-040) |
| **shared platform module `outreach` (เลือก)** | ✅ MCP หนึ่งตัว = capability เดียว ไม่ใช่แผนก · ไม่มี Head/roster · เสิร์ฟ Sales + CMO + Content ได้ · เจ้าของไฟล์ `outreach/` คนเดียว |

ข้อกำหนดของรูปร่างนี้:

- **ไม่นับเป็นแผนก** — ไม่มี Head, ไม่มี `profiles/*/SOUL.md`, ไม่มี department certification; เป็น
  software module ที่ผ่านบันได D1–D4 แบบเดียวกับ MCP อื่น
- **ชื่อ module/MCP:** `outreach` · **tool prefix:** `outreach_` · **runtime:** stdio (`python -m axis_mcp.outreach.server`)
- **single writer ของ `outreach/`** — เขียนได้เฉพาะไฟล์ใต้ `outreach/` เท่านั้น
- **ไม่มี send tool, ไม่มี approve tool, ไม่มี network call, ไม่มี LLM call ใน MVP-0**
- การลงทะเบียน (Phase 1 — ยังไม่ทำใน Phase 0) ต้องทำใน PR เดียวกัน:
  1. `config/module-registry.json` → `outreach` (`self -m axis_mcp.outreach.server`)
  2. `config/departments.json` → เพิ่ม `support_layers` ชั้นใหม่ `shared_services` (`mcps: ["outreach"]`, note: "shared capability — not a department") เพราะ `platform` นิยามว่า "ไม่มี domain งาน" — การเพิ่มชั้นนี้แตะผัง org ของ ADR-041 จึงต้องให้ **Owner รับทราบ/อนุมัติ** ก่อน
  3. guard test ใน `tests/test_departments_map.py` (ให้ `shared_services` ถูกตรวจและห้ามนับเป็นแผนก)
  4. `opencode.jsonc` block `outreach` + `.gitignore` (`outreach/*` ยกเว้น `README.md`) + `axis_mcp/paths.py` (`WORKSPACE_READMES["outreach"]`)

### D2 — Data ownership: เขียนที่เดียว อ่านที่เดียวต่อไฟล์ (กันสองความจริง)

| ไฟล์ | เจ้าของ (writer) | อ่านได้ | tracked? |
|:--|:--|:--|:--:|
| `outreach/*` (ทุกไฟล์ใน contract) | **outreach module** (+ มนุษย์สำหรับ approval record) | outreach, Sales, CMO (ผ่าน MCP/ไฟล์) | ❌ gitignored (ยกเว้น `README.md`) |
| `sales/pipeline.json`, `sales/targets.json`, `sales/activities.jsonl` | Sales | outreach: **ห้ามอ่าน/ห้ามเขียน** (ไม่ผูกดีล) | ตาม sales contract |
| `sales/signals.json` (catalog ที่ยืนยันแล้ว) | Sales (Owner/CMO ยืนยัน) | outreach: **read-only** | ✅ |
| `marketing/brand.json`, `marketing/metrics.json`, `marketing/briefs/`, `marketing/experiments.jsonl` | CMO | outreach: read-only (`brand.json` เท่านั้นใน MVP-0) | ตาม marketing contract |
| `central_bus/content/*` (artifacts) | Content | outreach: อ้างด้วย id (`content_artifact_id`) — ห้ามเขียน | ตาม Content contract |
| `sales/suppressions.json` | (legacy) | — | ✅ |

กติกาเฉพาะ:

- **Signals:** `sales/signals.json` = catalog ของ signal definition ที่คนยืนยันแล้ว ·
  `outreach/signals.json` = **observations** ที่มี `source_url` + `observed_at` และ `confirmed: false`
  เสมอ (module ตั้ง `true` เองไม่ได้; การยืนยันเป็นของมนุษย์/CMO → catalog)
- **Suppressions (DNC):** canonical = `outreach/suppressions.json` (outreach เป็นเจ้าของ contact/outbox) ·
  `sales/suppressions.json` เป็น legacy ของ `sales-new` → **open question** ให้ CTO ตัดสินเส้นทาง migrate (ห้ามมีสองรายการที่ขัดกันระยะยาว)
- **Conversion to deal:** outreach ไม่สร้างดีลใน `sales/pipeline.json` — แจ้งผ่าน event/control layer ให้ Sales/มนุษย์สร้างเอง
- **CMO brief:** outreach อ่าน brief id (`brief_ref`) ที่ CMO เขียนใน `marketing/briefs/` — ไม่คัดลอก brief เข้า `outreach/`

### D3 — Tool list MVP-0 (13 tools · ไม่มี send · ไม่มี approve)

**Read (6)**

| Tool | ทำอะไร |
|:--|:--|
| `outreach_module_info()` | identity/phase/data root/capabilities · `sends: false` · `approval_write: "request_only"` |
| `outreach_list_companies(query="")` | อ่าน `companies.jsonl` (effective row ต่อ id) + validation report |
| `outreach_list_contacts(company_id="", email_status="")` | อ่าน `contacts.jsonl` + validation report |
| `outreach_list_signals(company_id="", code="")` | อ่าน `outreach/signals.json` (observations) + validation report |
| `outreach_campaign_status(campaign_id="")` | campaigns + drafts + สถานะ approval ที่ derive แล้ว |
| `outreach_pre_send_gate(draft_id)` | deterministic gate: checks[] + `verdict: pass|blocked` + reasons · `send: false` |

**Write (7) — ทุกตัว append-only หรือ approval-request gated**

| Tool | เขียน | โหมด |
|:--|:--|:--|
| `outreach_import_companies(rows)` | `companies.jsonl` (append) + `events.jsonl` | append-only · validate ต่อแถว · id ซ้ำ = แถวใหม่ supersede แถวเดิม |
| `outreach_import_contacts(rows)` | `contacts.jsonl` (append) + `events.jsonl` | append-only · email ที่ติด suppression **ไม่บันทึก** (skip + นับ) |
| `outreach_record_signal(observation)` | `signals.json` (append row) | append-only · บังคับ `source_url` (http/https) + `observed_at` · `confirmed` ต้องเป็น `false` |
| `outreach_create_campaign(campaign)` | `campaigns.json` (append) | append-only · สร้างได้แค่ `status: draft` |
| `outreach_draft_message(campaign_id, contact_id, subject, body)` | `outbox.json` (append) + `events.jsonl` | append-only · สร้าง draft ใหม่ (immutable) + `draft_sha256` · `supersedes` ได้ |
| `outreach_request_approval(draft_id)` | `approvals/<approval_id>.json` + `events.jsonl` | เขียนได้แค่ `decision: "pending"` + gate result + `draft_sha256` — **ห้ามเขียน approved** |
| `outreach_add_suppression(value, kind, reason="")` | `suppressions.json` (append entry) + `events.jsonl` | append-only · เพิ่มได้อย่างเดียว (restrictive-only) |

**ไม่มีใน MVP-0 (ตั้งใจ):** send/send_email/publish · approve/reject tool · inbox/sync · discovery/crawler ·
enrichment/LLM · ตัวแก้ draft เดิม (สร้าง draft ใหม่ที่ `supersedes` แทน)

### D4 — Security boundaries

1. **No secrets:** ห้ามเก็บ/อ่าน API key, SMTP/IMAP password, token ใน `outreach/` ·
   ไม่มี credential file ใน contract · env ที่ใช้จำกัดที่ `SOLOCORP_OUTREACH_DIR` และ `SOLOCORP_OUTREACH_NOW` (deterministic time สำหรับ test) · ไม่ log body/email ลง event
2. **No network ใน MVP-0:** ไม่ fetch URL, ไม่ verify email, ไม่ยิง LLM — `source_url` เป็นข้อมูล provenance ให้คนตรวจ ไม่ใช่สิ่งที่ module ไปดึง
3. **Approval schema + determinism:** approval record (`approvals/<id>.json`) ต้องมี
   `approval_id, campaign_id, draft_id, draft_sha256, decision, requested_at, decided_at, approved_by, gate{verdict,checks}` ·
   `draft_sha256 = sha256(utf8(NFC(subject) + "\n" + NFC(body)))` ·
   approval ใช้ได้เมื่อ `decision == "approved"` **และ** `draft_sha256` ตรงกับ draft ปัจจุบัน (draft immutable; แก้ = draft ใหม่ = hash ใหม่) **และ** `approved_by` ไม่ว่าง **และ** gate re-evaluate ผ่านทุกข้อ **และ** contact ไม่ติด suppression **และ** campaign ไม่ archived · ผิดข้อเดียว = `blocked`
   · tool เขียนได้แค่ `pending` — record ที่ `approved/rejected/revoked` เป็นของมนุษย์ (maker ≠ approver)
4. **Gate fail-closed:** `suppressions.json` หาย/อ่านไม่ได้ = **blocked** (`missing_data`) ไม่ใช่ "ไม่มีอะไรต้องเช็ค" ·
   ไฟล์ JSON พัง = `invalid_data` · แถวเสียรายงาน ไม่ทิ้งเงียบ
5. **Untrusted input:** ข้อความที่ import (note, value_text, subject/body) เป็น data ไม่ใช่คำสั่ง ·
   ไม่มี LLM จึงไม่มี prompt-injection path ใน MVP-0 · ids ต้องผ่าน `^[a-z0-9][a-z0-9_-]{0,63}$` (กัน path traversal) · มี caps ความยาวทุกช่อง
6. **PII / git:** ข้อมูลติดต่อบุคคลที่สาม (email) และ approval trail เป็น **runtime data** → gitignored ทั้งหมด
   (ADR-043 D3) · tracked เฉพาะ `outreach/README.md`
7. **Audit:** ทุก write tool append 1 บรรทัดใน `outreach/events.jsonl` (`ts, event, actor, ids, sha256?`) —
   append-only · เป็น local truth; การ forward ไป Central Bus ทำแบบ best-effort ไม่ block การเขียน (Phase 1)

### D5 — Integration กับ Sales / CMO / Content / Central Bus

| ปลายทาง | ช่องทาง | กติกา |
|:--|:--|:--|
| **Sales** | ไฟล์/MCP read-only (`sales/signals.json`) + control message | outreach ไม่เขียน `sales/` · conversion → Sales/Mนุษย์สร้าง deal เอง |
| **CMO** | read-only `marketing/brand.json`; อ้าง `brief_ref` | outreach ไม่เขียน `marketing/` · CMO ยังเป็นเจ้าของ direction/brief |
| **Content** | อ้าง `content_artifact_id` (เช่น script/image id) — ไม่มี direct write | copy/สื่อผลิตโดย Content MCP ตามเดิม |
| **Central Bus** | `outreach/events.jsonl` local-first · optional audit post ผ่าน busd (Phase 1) | ล้มเหลวของ bus ไม่ block local write; ระบุ `bus_forwarded: false` ใน event |
| **COO/Heads** | status ผ่าน MCP read tools / `/workspace` | ไม่มี Head-to-Head ตรงจาก module — เป็น service |

### D6 — Open-core + clean-room (ADR-043 / ADR-030)

- **Core (MIT, repo นี้):** MCP adapter, tool contract, data contract (README นี้), schemas, deterministic gate logic, tests
- **Domain Packs (commercial, แยก packaging):** playbook ต่ออุตสาหกรรม, ชุด template/sequence ที่ calibrate แล้ว,
  eval suite, reply classifier ที่ tune จากข้อมูลจริง, prompt pack
- **Clean-room rule:** ห้ามคัดลอกโค้ด/prompt/skill/playbook จาก `ethanplusai/sellbird` (AGPL-3.0) ·
  ใช้ได้เฉพาะรายการ "แนวคิด/เกณฑ์" จาก `docs/plans/SELLBIRD-ANALYSIS-v0.1.md` ·
  ทุกไฟล์ใหม่ต้องมี MIT header ของ repo เอง ไม่มี attribution ต่อ Sellbird เว้นแต่ระบุเป็น benchmark ใน ADR/doc

### D7 — Evolution ไป Phase 2 (send/inbox)

ต้องมี ADR amendment + ผ่าน D1–D4 ก่อนเปิด send:

- Credentials อยู่นอก repo/นอก `outreach/` (env หรือ user config แบบ 0600 ตาม precedent CAIO override) — ไม่เคยอยู่ในไฟล์ contract
- Send path: บังคับ approval record ที่ valid (hash ตรง, ไม่ revoked, ไม่หมดอายุ) + suppression check fail-closed + per-campaign cap + idempotency key + kill switch
- `outbox.json` เพิ่ม event `sent` (append-only) และ `sent_at`/`provider_message_id` — ไม่แก้ draft เดิม
- Inbox: `inbox/` หรือ `threads.jsonl` แยก + reply triage (deterministic ก่อน LLM) + bounce/unsubscribe → suppression อัตโนมัติ (restrictive-only)
- ตอนนั้นค่อยประเมินว่า outreach ควรเป็นแผนกหรือคงเป็น shared service (Owner L5 ถ้าจะเปลี่ยน)

---

## ผลลัพธ์ที่วัดได้ (Phase 1 เป้าหมาย)

| ตัวชี้วัด | Phase 0 (ตอนนี้) | เป้าหมาย Phase 1 |
|:--|:--:|:--:|
| ADR + data contract | ✅ 2 ไฟล์ | — |
| โค้ด/เทสต์ | 0 | MCP module + D2/D3 evidence |
| config/opencode.jsonc เปลี่ยน | 0 | 1 PR (registry+departments+opencode.jsonc+gitignore) |
| send tools | 0 | 0 (จนถึง Phase 2) |
| ไฟล์ PII tracked | 0 | 0 |

## ผลกระทบ

- **ไม่แตะ** `opencode.jsonc`, `config/`, `axis_mcp/`, `.gitignore` ใน Phase 0
- Phase 1 ต้องมี Owner acknowledgement สำหรับ `shared_services` layer ใน `departments.json`
- `sales/suppressions.json` vs `outreach/suppressions.json` ต้องตัดสินก่อน Phase 1

## ทางเลือกที่ถูกพิจารณา

| ทาง | ผล |
|:--|:--|
| แผนกใหม่ `outreach` | L5 + ซ้ำ Sales + overhead profile/Head — ยังไม่จำเป็น |
| ฝังใน Sales/CMO MCP | ขัด ADR-041/scope หรือสองความจริง |
| standalone repo แบบ `sales-new` | outsider ต้องมี logic ปิด/ย้าย path เพิ่ม; `setup-outside.py` ต้องเพิ่ม logic; แนะนำ in-repo ก่อน |
| **shared module in-repo (เลือก)** | เล็กสุด เข้ากับ precedent `axis_mcp/caio`, `axis_mcp/status` |

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- โค้ด MCP จริง/การแก้ config (Phase 1)
- การ migrate `sales-new` หรือ promote Sales เป็น operational
- Send/inbox/credential design (Phase 2)

## Open questions (ให้ CEO/CTO)

1. `shared_services` layer ใน `departments.json` — Owner ยอมรับให้เพิ่มชั้นนี้ได้ไหม (แตะ ADR-041 org map) หรืออยากจัด outreach เป็น function ใต้แผนกใดแผนกหนึ่ง
2. DNC canonical: ย้าย `sales/suppressions.json` → `outreach/suppressions.json` ตอนไหน และให้ `sales-new` อ่านจาก outreach หรือไม่
3. ใครเป็นผู้อนุมัติ (approval record `approved_by`) ใน MVP-0 — Owner เท่านั้น หรือ Head Sales/CMO
4. MVP-0 tool count 13 ok ไหม หรือตัด `outreach_add_suppression`/`outreach_list_signals` ออกก่อน

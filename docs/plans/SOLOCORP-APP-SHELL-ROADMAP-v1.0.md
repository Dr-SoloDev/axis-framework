# SoloCorp App Shell — Development Roadmap v1.0

> **สถานะ:** แผน (ยังไม่ start Phase ใด) · 2027-01-01
> **เจ้าของแผน:** CEO (เทอโบ) · **ผู้รัน:** CTO (เวคเตอร์) · **ผู้ตรวจ:** QA / Reality Checker / pipeline-auditor
> **Source of truth ที่เกี่ยวข้อง:** [`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`](../prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md) · [`docs/STATUS.md`](../STATUS.md) · [`rules/06-certification.md`](../../rules/06-certification.md) · [`profiles/CERTIFICATION-REGISTRY.md`](../../profiles/CERTIFICATION-REGISTRY.md)

---

## 1. ภาพปัจจุบัน (ฐานที่ต่อยอด)

| ความสามารถ | สถานะ | ที่อยู่ |
|:--|:--|:--|
| Home UI / App shell | Implemented | `solocorp_app/` — `/`, `/chat`, `/modules`, `/tasks`, `/settings`, `/live` |
| Chat + CEO turn | Implemented (app level) | `solocorp_app/runtime.py::run_ceo_turn` |
| Module Registry (health, enable/disable) | Implemented | `/modules`, `/api/modules` |
| Provider Settings | Implemented | `solocorp_app/provider.py` |
| Task Queue | Implemented | `/tasks` |
| Cost estimate ก่อนรัน | Implemented | `solocorp_app/cost.py` |
| UI redesign (OpenCode-inspired) | Implemented บางส่วน | `solocorp_app/static/opencode.css`, `tests/ui/` |
| **Independent app-shell certification D3/D4** | **ยังไม่ผ่าน** | registry ยังไม่มีรายการ app-shell |

**สรุป:** ตัวแอป "ทำงานได้" แต่ยังไม่มีหลักฐานอิสระว่าเสถียร/ปลอดภัยตามบันได D3/D4 และยังไม่เคยรัน Content Module E2E กับ vendor จริงจากในแอป

---

## 2. หลักการกำกับ 4 ข้อ (ใช้ทุก Phase)

1. **Control Enables Speed** — ห้ามปล่อยเวอร์ชันสู่ผู้ใช้ทั่วไปก่อนผ่าน D3/D4 พร้อมหลักฐาน
2. **Local-First 100%** — ข้อมูลผู้ใช้ทั้งหมดอยู่ที่ `~/.local/share/solocorp/` (ไม่มี telemetry, ไม่มี cloud sync)
3. **แยกบทบาท UI** — Home/C-Suite summary แสดงเฉพาะStrategic Insight สั้นกระชับ; Log, tool call, รายละเอียดการรันซ่อนในแท็บ Data Layer / Tasks
4. **Evidence Beats Reports** — ทุกข้อความ "เสร็จ" ต้องผูกกับ SHA256 / exit code / ไฟล์หลักฐานที่คนอื่นตรวจซ้ำได้ · **ผู้ทำ ≠ ผู้ตรวจ** ทุกด่าน

---

## 3. Phase 1 — Certification & Real E2E (ด่านปลดล็อก)

**เป้าหมาย:** App-shell ได้รับการรับรอง D3/D4 อย่างเป็นทางการ + Content Module E2E กับ vendor จริงผ่านด่าน D4
**ทำไมก่อน Phase อื่น:** ทุก Phase ถัดไปจะเพิ่มฟีเจอร์ลงบน shell ที่ยังไม่มีใบรับรอง → ยิ่งสายยิ่งแก้ยาก

### 1.1 App-shell D3 (ตารางประเมิน ≥20 งาน)

- สร้างชุดทดสอบ ≥20 งานจริงครอบ: home, chat, modules enable/disable, provider settings, task queue, error paths, restart, boundary (data dir นอกเครื่อง), การปฏิเสธคำสั่งอันตราย
- ทุกแถว: expected ประกาศก่อนรัน → actual → root cause ของ failure ทุกอัน (ห้าม cherry-pick)
- **ผู้ทำ:** CTO/Engineering (driver) · **ผู้ตรวจ:** QA หรือ Reality Checker (อิสระ)

### 1.2 App-shell D4 (runbook + คนอื่นรันซ้ำ)

- เขียน runbook ติดตั้ง → เปิดแอป → สั่งงาน 1 งาน → ตรวจผล (ทั้ง Linux เป็นหลัก; Windows/macOS ระบุระดับที่ผ่าน CI smoke)
- **ผู้ตรวจ:** agent/มนุษย์คนละตัวกับผู้ทำ เดินตาม runbook แล้วได้ผลเหมือนเดิม

### 1.3 Real Content Module E2E

- ต่อ Content Module เข้ากับ vendor account จริง → สั่งงานจาก UI → ได้ไฟล์จริง → ตรวจ SHA256/ffprobe → ผ่าน publish gate
- Human approval ของ campaign version นั้นต้องบันทึกเป็นหลักฐาน (ตาม Content MCP กฎเดิม: ไม่มี auto-publish)
- **ผู้ทำ:** CTO + Content Creator (เสก) · **ผู้ตรวจ:** QA ตาม D4 runbook

### Exit criteria (ทั้ง 3 ข้อ)

- [ ] D3 ผ่าน + ตารางหลักฐาน sha-pinned ใน `bus/evidence/`
- [ ] D4 ผ่าน + runbook committed + sign-off ของผู้ตรวจอิสระ
- [ ] Content E2E มี artefact จริง + approval record + hash ตรง
- [ ] `profiles/CERTIFICATION-REGISTRY.md` อัปเดตโดย CEO/checker เท่านั้น

---

## 4. Phase 2 — Department MCP Integration & Hub

**เป้าหมาย:** เอา Standalone MCP ของแผนกเข้าสู่ Module Registry แบบ 1-Click และให้ UI เข้าใจคำสั่งผู้ใช้

### 2.1 Legal MCP + Sales MCP เข้า Registry

- `legal-new` (ตรวจเอกสารกฎหมาย) และ `sales-new` (pipeline/lead) ประกาศใน registry พร้อม metadata: permissions, health, data scope
- UI เปิด-ปิด 1 คลิก, แสดง health badge, ปุ่มใช้งานได้เฉพาะเมื่อ healthy
- **ข้อบังคับ:** tool ที่ approve/send จริงยังไม่มีบน UI จนถึง Phase 3 gate

### 2.2 Intent Router (keyword + LLM) + Dynamic Forms

- Router: keyword pass ก่อน (เร็ว, deterministic) → LLM fallback เฉพาะเมื่อไม่มั่นใจ
- ดึง JSON Schema ของ tool จาก MCP (`list_tools`) → สร้างฟอร์ม (text, enum select, file picker, boolean) อัตโนมัติ → validate ก่อนส่ง
- แสดง preview ของ payload ที่จะส่ง (ผู้ใช้เห็นก่อนกด)

### Exit criteria

- [ ] เปิด/ปิด Legal/Sales จาก UI ได้ และ health ตรงกับ MCP จริง
- [ ] ฟอร์มถูกสร้างจาก schema จริง (ไม่ hardcode) และ validate ฝั่ง client + server
- [ ] Router มีชุดทดสอบสับสน (คำสั่งกำกวม → ไม่ route ผิดแผนกเงียบๆ)
- [ ] ไม่มี tool ที่ dispatch จริง (email/broadcast) หลุดเข้ามาใน UI

---

## 5. Phase 3 — Human Approval Gate & Evidence UI

**เป้าหมาย:** หน้าจออนุมัติแบบ Draft-Only + Evidence Visualizer (SHA256 audit trail)
**หลัก:** AI ช่วยคิด มนุษย์เป็นคนกดส่ง

### 5.1 Approval Gate (Draft-Only)

- รับ draft จาก Sales MCP / Legal MCP ขึ้นหน้าจออนุมัติ
- ปุ่ม: **Reject/Request revision · Escalate to Owner/Legal · Edit & Save · Restore original · Approve & Dispatch**
- ทุกปุ่มบันทึก: ใคร, เมื่อไหร่, draft hash ก่อน/หลัง, เหตุผล
- **Approved dispatch ยังไม่เปิดใน v1** จนกว่าจะมี channel จริงที่ผ่านการรับรอง (เริ่มจาก "Approve" = บันทึกอนุมัติ ไม่ส่ง)

### 5.2 Evidence Visualizer

- ตาราง artefact → SHA256 → สถานะตรวจ (VERIFIED / MISMATCH / UNKNOWN)
- Audit log แบบ append-only แสดงบน UI
- Thumbnail/preview แยกจาก hash verification (preview อาจถูกแก้ได้ hash คือหลักฐาน)

### Exit criteria

- [ ] ทุก action ใน approval gate มี audit record
- [ ] hash mismatch ขึ้นสถานะ MISMATCH ชัดเจน (ห้ามเขียวปลอม)
- [ ] UI ไม่มีปุ่มใดที่ส่งออกภายนอกได้

### 5.3 UI Spec (Approval Gate) — wireframe ที่ Owner ให้มา

```
+---------------------------------------------------------------------------------------------------+
|  [AXIS APP] > Human Approval Gate  | Task #8099: Sales Follow-up Draft      [STATUS: AWAITING APPROVAL] |
+---------------------------------------------------------------------------------------------------+
|  [Departement: Sales MCP]  |  [Agent: sales-core]  |  [SHA-256: ef3b282f...]  |  [Safety: PASS]       |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|  LEFT PANEL: Context & Evidence         CENTER PANEL: AI Draft & Diff Editor   RIGHT PANEL: Safety Audit
|  -------------------------------------- -------------------------------------- --------------------------
|  [Original Lead / Matter Info]          [Draft View / Inline Edit Mode]        [Pre-Send Validation]
|  * Lead: Acme Corp (ID: #D-102)         Subject: Follow-up on Proposal         [v] Email Format Valid
|  * Value: $50,000 | Stage: Proposal     -------------------------------------- [v] No Banned Phrases
|  * Lead Memory:                        Dear Khun Somchai,                     [v] No Do-Not-Contact Match
|    - Met at TechConf 2026               Following up on our discussion regarding [!] Missing Link Wording
|    - Requested SOC2 compliance info     the AXIS implementation...             --------------------------
|                                                                                 [Authority & Compliance]
|  [Attached Evidence Files]              [EDIT DRAFT BUTTON]                    [v] SOC2 Check: Required
|  - proposal_v2.pdf (SHA: 40cf3c...)     [RESTORE ORIGINAL]                     [!] Legal Review: Needed
|  - email_thread_log.jsonl                                                      --------------------------
|                                                                                 [Evidence Integrity]
|                                                                                 * Hash: 60d855b1...
|                                                                                 * Verification: VERIFIED
+---------------------------------------------------------------------------------------------------+
|  FOOTER ACTIONS:                                                                                  |
|  [ REJECT / REQUEST REVISION ]   [ ESCALATE TO OWNER/LEGAL ]   [ EDIT & SAVE ]   [ APPROVE & DISPATCH ] |
+---------------------------------------------------------------------------------------------------+
```

**หมายเหตุต่อ spec:** ป้าย "APPROVE & DISPATCH" ใน v1 ให้เปลี่ยนพฤติกรรมเป็น "APPROVE" (บันทึกอนุมัติ ไม่ส่ง) จนกว่าจะมี dispatch channel ที่ผ่านรับรอง · ช่อง "[!] Missing Link Wording" และ "[!] Legal Review: Needed" เป็น example ของ warning จาก pre-send validator (ไม่ใช่คำตัดสิน)

---

## 6. Phase 4 — Central Bus & Auto-Pilot Dashboard

**เป้าหมาย:** UI เชื่อม busd (port 8099) แบบ real-time

### 6.1 Real-time Central Bus Dashboard

- Task queue (high/normal/low/dead), สถานะ Specialist agents ใน Data Layer, latency
- ใช้ SSE ที่มีอยู่ (`solocorp_app/live_events.py`) ไม่ poll หนักๆ
- busd ล่ม → แสดง "ไม่รู้สถานะ" (fail-closed) ไม่ใช่ขึ้นเขียวหลอก

### 6.2 Loop Runner Control

- แสดง schedule ของ loops (daily_brief, brain_auto_commit, pipeline_executor, ...)
- Pause / Resume / ตั้ง Daily Brief hour
- ทุก action เขียน audit log + ต้องยืนยันก่อน pause ระบบ

### Exit criteria

- [ ] ข้อมูลจริงจาก busd ไม่ใช่ mock
- [ ] การ pause/resume มีหลักฐานว่า loop หยุดจริง (ตรวจ state file)
- [ ] ไม่มี UI action ที่ลบ/แก้ bus data ได้โดยตรง

---

## 7. ลำดับและความ depends

```
Phase 1 (cert + E2E) ──► Phase 2 (dept MCP + router/forms) ──► Phase 3 (approval + evidence)
                                                                        │
Phase 4 (bus dashboard + loop control) ─────────────────────────────────┘ (ทำขนานได้หลัง Phase 1)
```

- Phase 2 ต้องการ Phase 1 เพราะ registry ที่เพิ่ม module ใหม่需要有 shell ที่ certify แล้ว
- Phase 3 ต้องการ Phase 2 เพราะ draft มาจาก Sales/Legal MCP
- Phase 4 ขนานกับ 2–3 ได้หลัง Phase 1 (ใช้ busd ที่มีอยู่ ไม่ dépend กับ forms)

## 8. การแบ่งงานให้ทีม

| งาน | เจ้าของ | ผู้ตรวจ |
|:--|:--|:--|
| D3/D4 shell | CTO (เวคเตอร์) + Engineering | QA · Reality Checker |
| Content E2E | CTO + Content Creator (เสก) | QA |
| Legal/Sales เข้า registry | CTO + Legal (ตุลย์) + Sales (เซลส์) | QA |
| Intent router + dynamic forms | CTO + Product (โปรดัค) | QA + Design |
| Approval gate UI | Design (ครีเอท) + UI Designer + CTO | Legal (gate semantics) + QA |
| Evidence visualizer | CTO + Design | Legal |
| Bus dashboard + loop control | CTO + Architect | QA + COO (กิจ) |
| Gate รับรองแต่ละ Phase | CEO (เทอโบ) | Owner (L5) เมื่อขึ้น Production |

## 9. ความเสี่ยง / คำถามเปิด

### ตัดสินแล้วโดย Owner (2027-01-01)

1. **Vendor จริง** ✅ **อนุญาต** — ใช้ vendor account + credit จริงในการทดสอบ Content E2E ได้ทันทีเมื่อมีเครดิตใช้ได้ (ไม่ต้องขออนุมัติซ้ำต่อครั้ง; ต้องบันทึกต้นทุนจริงลง ledger)
2. **Dispatch จริง** ✅ **ยืนยัน** — Phase 3 v1 คือ Draft-Only: "Approve" = บันทึกอนุมัติ ไม่ส่งออกภายนอก
3. **OS scope ของ D4** ✅ **ยืนยัน** — รับรองครบ 3 OS: **Linux, Windows, macOS**

### ยังเปิดอยู่

4. **i18n**: UI ภาษาไทย/อังกฤษ? (`solocorp_app/i18n.py` มีอยู่) — ใช้ default เดิมก่อน
5. **Certification registry**: app-shell entry ชื่อ `app-shell` และ CEO เป็นคนอัปเดต registry ตามกฎ

## 10. Next actions (เมื่อ Owner อนุมัติแผน)

1. CEO เขียน D1 ของ app-shell (1 หน้า: ทำไมต้อง agent, scope, เส้นชัย)
2. CTO เริ่ม D2/D3 harness
3. Preparatory: ระบุ vendor + cost ของ Content E2E

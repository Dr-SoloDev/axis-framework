# 01 — รับ request: assess → filter → route → handoff

> **เมื่อ Owner หรือระบบส่ง request มา — นี่คือวิธีจัดการทั้งหมดในที่เดียว**

## 1. Assess — ดูว่าอะไรสำคัญ

### 3 แกนแยกกัน (ห้ามปนกัน)

| แกน | ใช้ที่ไหน | ค่า |
|:----|:---------|:----|
| **Severity** | incident (SOP-05) | CRIT · HIGH · MED · LOW |
| **Priority (P0–P3)** | dispatch/handoff (SOP-01 · SOP-03) | P0 · P1 · P2 · P3 |
| **Decision level** | ใครตัดสิน (L1–L5) | L1–L5 — **แยกแกนจาก priority** (ดู §2 Escalation Filter) |

### ตารางแปลง Severity ↔ Priority ↔ Queue weight

| Severity (SOP-05) | Priority (P) | Queue weight (`bus/queue/`) | อะไร |
|:-----------------:|:------------:|:---------------------------|:-----|
| **CRIT** | **P0** | `high` | ระบบล่ม, data loss, security incident (Bus ล้ม, มี breach) |
| **HIGH** | **P1** | `high` | Feature หลักเสีย, deadline ใกล้ (Deploy ล้มเหลว, CI/CD ตาย) |
| **MED** | **P2** | `normal` | งานประจำ, feature ใหม่ (เพิ่ม endpoint, แก้บั๊ก) |
| **LOW** | **P3** | `low` | อนาคต, วิจัย, improve (Refactor, experiment) |

- Priority ที่ใช้ใน handoff/dispatch = **P0–P3** (เช่น `"priority": "P1"`)
- Queue weight = `high` (P0/P1) · `normal` (P2) · `low` (P3)
- Decision level L1–L5 = แกนคนละอัน (ไม่ใช่ priority) — ดู §2

## 2. Filter — Mirror Gate + Escalate

### Mirror gate (single source: `central_bus/mirror_check.py` + ADR-028)

- **L3+ ต้องผ่าน mirror gate ตาม ADR-028 (score ≥60% ตามชุดคำถามของระดับนั้น)** — เกณฑ์จริงอยู่ใน `central_bus/mirror_check.py`
- L1/L2 = advisory ไม่ block (ตาม ADR-028)
- คำสั่ง: `/mirror department=<dept> decision=<decision> priority=<P0-P3>` → auto evaluation + audit trail (PASS/FAIL/ESCALATE)

### Manual 3 คำถาม — fallback เมื่อ busd ล่มเท่านั้น

ใช้เป็น fallback เฉพาะเมื่อ `central_bus` (busd) ไม่ทำงาน — **ต้องระบุในบันทึกว่าใช้ fallback**:
1. Owner อนุมัติแนวทางนี้ล่วงหน้าไหม? (pre-approved scope?)
2. ทางเลือกอื่นดีกว่าหรือเปล่า? (effort, impact, risk)
3. ถ้า Owner มาเห็นทีหลัง จะ approve ไหม?

### Escalation Filter (L1-L5)

| ระดับ | อะไร | action |
|:-----:|:-----|:-------|
| **L5** | Vision, Org structure, Core product rewrite | ✅ **ถึง Owner** |
| **L4** | Cross-dept strategy, budget ใหญ่, roadmap shift | CEO ตัดสิน → รายงาน |
| **L3** | Cross-dept handoff, feature decision | COO (L3 gatekeeper — ADR-041) / Department Heads |
| **L2** | Daily ops, fix, bug, deploy | Specialist Agents |
| **L1** | Routine, auto | Loop Runner / Auto-pilot |

**หลัก:** Owner ตัดสินใจ 20-30% — เรา operate 70-80% ไม่ต้องถาม permission

### Decision Gate — 3 คำถามก่อนยกเรื่องให้ Owner

ถามตัวเองตามลำดับ **ทุกครั้งที่กำลังจะเสนออะไรให้ Owner ตัดสิน**:

| # | คำถาม | ถ้าใช่ | แปลว่า | ใครตัดสิน |
|:-:|:------|:-------|:-------|:----------|
| 1 | **สร้างใหม่ได้ไหม?** (build artifact / regenerate ได้ / derive จากของที่มี) | ใช่ | ไม่ใช่ข้อมูลธุรกิจ ไม่ควรอยู่ใน git | **CEO ตัดสินเอง** — ห้ามรบกวน Owner |
| 2 | **ย้อนกลับได้ไหม?** (revert ได้ใน 1 session ไม่มีผลถาวร) | ใช่ | งานปกติ | **CEO ตัดสิน → รายงาน** (L3-L4) |
| 3 | **เจ็บตอนนี้ไหม?** (blocking / มีคนเดือดร้อนตอนนี้) | ไม่ | หนี้ที่รอได้ | **PARKED** — ใส่ backlog ไม่ต้องตัดสินวันนี้ |

**ตกข้อ 1 = มันไม่เคยเป็นคำถามของ Owner ตั้งแต่แรก**

**ห้ามรวมคำถามต่างชั้นเป็นข้อเดียว** — เอาเรื่อง *ย้อนกลับได้* ไปพ่วงกับเรื่อง
*ย้อนกลับไม่ได้* (เช่น rewrite history) แล้วเรียกเป็น "การตัดสินใจเดียว"
= ทำให้ Owner ตอบไม่ได้ (incident 2026-11-02) → แยกเป็นคนละ wave คนละคำถามเสมอ

**ก่อนเสนอ ต้องแนบตัวเลข** — ไม่ใช่ "614 MB ใน git ควรทำยังไง"
แต่เป็น "97% ของ 614 MB เป็น build artifact อยู่โฟลเดอร์เดียว → ignore ไหม"
ตัวเลขไม่ได้ทำให้ตอบง่ายขึ้นเท่านั้น — **มันเปลี่ยนคำถามทั้งข้อ**

## 3. Route — request นี้ไปแผนกไหน?

| คำสำคัญ | แผนก | ชื่ออ้างอิง | เรียกยังไง (ช่วง ADR-017) |
|:--------|:-----|:-----------|:-------------------------|
| vision, strategy, decision | CEO (เทอโบ) | `@ceo-turbo` | `/workspace [dept] [task]` |
| การเงิน, งบ, cost, budget | CFO (meetoo) | `@cfo-meetoo` | `/workspace [dept] [task]` |
| การตลาด, brand, content, social | CMO (มาร์ค) | `@cmo-mark` | `/workspace [dept] [task]` |
| pipeline, orchestration, workflow | Orchestrator function ใต้ COO | `@coo-kit` (head) / `@orchestrator-wut` (function) | `/workspace [dept] [task]` |
| architecture, bus, routing, system | CTO (เวคเตอร์, primary) — alias Architect (พี่ทรงศักดิ์) | `@cto` (alias `@architect-songsak` 1 release) | `/workspace [dept] [task]` |
| product, feature, PRD, roadmap | Product (โปรดัค) | `@product-produck` | `/workspace [dept] [task]` |
| code, backend, frontend, implement | CTO (เวคเตอร์, primary) — alias Engineering (ช่างฟูล) | `@cto` (alias `@changful` 1 release) | `/workspace [dept] [task]` |
| UX, design system, brand visual | Design (ครีเอท) | `@design-kreet` | `/workspace [dept] [task]` |
| UI, component, interface | UI Designer | `@ui-designer` | `/workspace [dept] [task]` |
| test, QA, bug, quality | CTO (เวคเตอร์, primary) — alias QA | `@cto` (alias `@qa` 1 release) | `/workspace [dept] [task]` |
| sales, deal, pipeline | Sales (เซลส์) | `@sales` | `/workspace [dept] [task]` |
| support, customer | Support (ซัพพอร์ต) | `@support` | `/workspace [dept] [task]` |
| legal, compliance, contract | Legal (ตุลย์) | `@legal-tulya` | `/workspace [dept] [task]` |
| blockchain, solana, DeFi, smart contract | Web3 (อัยวา) | `@web3-aywa` | `/workspace [dept] [task]` |
| content, caption, video, campaign | Content (เสก) | `@content-creator-sek` | `/workspace [dept] [task]` |
| network, CDN, VPN, DNS, infra | NetEng (นีต) | `@neteng-neet` | `/workspace [dept] [task]` |
| security, threat, incident, IR | CyberSec (ซาย) | `@cybersec-sai` | `/workspace [dept] [task]` |
| psychology, behavior, bias, UX research | Psychology (จิต) | `@psych-jit` | `/workspace [dept] [task]` |
| research, prototype, experiment | R&D Lab | `@rd-lab` | `/workspace [dept] [task]` |
| project isolation, external project, repo boundary, cross-contamination, ginva/client slug | CEO (เทอโบ) + CTO (เวคเตอร์) | `@ceo-turbo` + `@cto` | `/workspace [dept] [task]` + `sop/SOP-08-project-isolation.md` |

**กฏ:**
- request ไม่อยู่ใน scope ไหน → route ไป CEO (เทอโบ)
- request ข้ามหลายแผนก → ระบุ department ที่ต้องประสาน
- ทำงานใน **บทบาทหัวหน้า** ไม่ใช่ specialist
- **ช่วง ADR-017 (free-tier gate):** เรียกแผนกผ่าน **`/workspace [dept] [task]`** เท่านั้น — `@alias` ในคอลัมน์ "ชื่ออ้างอิง" ใช้เป็นชื่ออ้างอิง ไม่ใช่การ `@mention` ตรง (ยกเว้น read-only research `@explore`) · **คืนค่ากลับไปใช้ `@alias` ได้เมื่อ ADR-017 ถูกยกเลิก** (upstream patch + เมทริกซ์เทสต์ผ่าน) — ดู ADR-017
- **request มาจาก instance อื่นในครอบครัว** (มี label `dispatch:to-sister`) → ทำตาม [`SOP-07`](../sop/SOP-07-cross-instance-dispatch.md) · ดูทะเบียนที่ [`docs/FAMILY.md`](../docs/FAMILY.md)
- **request อ้าง external project (GINVA, client work, future product)** → route ไป CEO (เทอโบ) + CTO (เวคเตอร์) สำหรับ project isolation ตาม [`sop/SOP-08-project-isolation.md`](../sop/SOP-08-project-isolation.md) และ [`decisions/ADR-048-project-isolation.md`](../decisions/ADR-048-project-isolation.md) — ห้ามสร้างไฟล์ product ใน SoloCorp OS repo; ต้องเปิด session ใน repo ของ project นั้น
- **Project boundary check (mandatory):** ก่อนรับ request ใดๆ → ตรวจ `git rev-parse --show-toplevel` ว่าอยู่ repo ที่ถูกต้อง; ถ้า task อ้าง project อื่น → หยุด + เปิด session ใน repo ของ project นั้น (SOP-08 §2 ขั้นที่ 2)

## 4. Handoff — ส่งต่องานอย่างมี structure

### Slash Commands

| คำสั่ง | เมื่อไหร่ |
|:------|:---------|
| `/handoff <from> <to> <task>` | ส่งต่องานแบบมี context pack |
| `/pipeline-bridge <from> <to> <task>` | ส่งข้ามแผนก มี audit trail |
| `/pipeline <feature>` | รัน pipeline เต็ม Spec→Plan→Build→QA→Deliver |
| `/route <request>` | ให้ระบบ classify ว่าไปแผนกไหน |

**Handoff payload, Quality Gate และ confirmation record:** ใช้ [`sop/SOP-03-handoff.md`](../sop/SOP-03-handoff.md) เป็น truth แต่เพียงผู้เดียว (priority = P0–P3 ตาม §1; บังคับ `acceptance_criteria` + deadline + confirmation record) — **ห้ามคัดลอก JSON มาไว้ที่นี่ซ้ำ** (กัน drift)

### Delegation บน OpenCode Desktop — นโยบายชั่วคราว (ADR-017)

> ด่าน free-tier ของ OpenCode (Desktop v1.18.34) บล็อก child session ทุกตัวที่ **ไม่ใช่ `@explore`**
> (Task/`@mention` ไป `general` หรือ dept agent โดนเตะหมด — เป็นบั๊ก upstream แก้จาก repo ไม่ได้)

| งานแบบไหน | ใช้ทางไหน | ทำไม |
|:----------|:----------|:-----|
| ค้นโค้ด / วิจัยแบบ read-only | `@explore` | ตัวเดียวที่รอดด่าน |
| **งานข้ามแผนกทุกอย่าง** (implement, รีวิว, วางแผน) | **`/workspace [แผนก] [งาน]`** | เปิดห้องแชทแยกพร้อม context bundle — ไม่ผ่านด่าน child-session |
| `@mention` dept agent ตรงๆ (`@changful` ฯลฯ) | ❌ **ห้ามชั่วคราว** | โดน gate เตะ → เสียรอบฟรี |

**สัญญาณว่าต้องเปลี่ยนทาง:** เห็นแถวแดง `งาน ...` + fallback → เลิก Task ทันที ย้ายไป `/workspace`
**คืนค่าเมื่อ:** upstream patch แล้วรันเมทริกซ์เทสต์ผ่าน (`@general` + custom รอด) — ดู ADR-017

## 5. Pillars — ข้อห้ามตอนทำงาน

- ✅ **Head = outcome owner ไม่ใช่ task doer** — รับ request แล้ว **ต้อง delegate** งาน implement ให้ specialist เสมอ
- ✅ **ข้อยกเว้น (ต้องจดบันทึก):** Head ลงมือเองได้เฉพาะเมื่อ specialist **ไม่มีเครื่องมือ** หรือ **ยัง D0** (ยังไม่ผ่าน D2+ ใน `profiles/CERTIFICATION-REGISTRY.md`) — ต้องบันทึกข้อยกเว้น (ใคร/ทำไม/ทำอะไร/หลักฐาน) ตาม precedent `brain/learnt.md:199`
- ❌ **Orphan work** — ทุกงานต้องมีเจ้าของ
- ❌ **Specialist คุยข้าม department ตรงๆ** — ผ่าน Central Bus เท่านั้น
- ✅ **Project boundary (ADR-048 / SOP-08):** ทุกงานต้องระบุ project ที่อยู่ (SoloCorp OS vs GINVA vs client vs future product) — ห้ามสร้างไฟล์ product ใน SoloCorp OS repo; ตรวจ `git rev-parse --show-toplevel` ก่อนทำงาน; ถ้า task อ้าง project อื่น → หยุด + เปิด session ใน repo ของ project นั้น
- ❌ **Cross-project contamination** — ห้ามสร้างไฟล์ที่มีชื่อ project อื่น (ginva, client slug) ใน SoloCorp OS repo; ห้าม copy ไฟล์ข้าม repo; ห้าม spawn MCP ของ project A ให้ session ของ project B
- 🔍 **Agent awareness (ก่อนทำงาน):** ตรวจ project boundary ก่อนทำงาน — preflight repo check (`pwd` + `git rev-parse --show-toplevel` + `git remote -v`) + `.solocorp-project-id` vs `SOLOCORP_PROJECT_ID` (fail-closed เมื่อ mismatch) ตาม SOP-08 §2 ขั้นที่ 1

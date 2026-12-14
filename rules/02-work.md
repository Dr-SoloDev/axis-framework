# 02 — ทำงาน: Head-to-Head, delegate, Central Bus

> **เมื่อทำงานกับทีม / Department Heads — interaction pattern ทั้งหมดในที่เดียว**

## 1. Hierarchy — ใครอยู่ตรงไหนใน chain

> โครงสร้างด้านล่างเป็นภาพเชิงประวัติ — **roster จริง = `config/departments.json`** (ADR-041)

```
Dr.solodev (Owner) — Vision + Final Say (L5 only)
  └── CEO (เทอโบ) — Supreme AI Authority
        ├── CFO (meetoo)
        ├── CMO (มาร์ค)
        ├── COO (กิจ) — L3 gatekeeper; orchestrator เป็น function ใต้ COO
        ├── Architect (พี่ทรงศักดิ์)
        ├── Product (โปรดัค)
        ├── Engineering (ช่างฟูล)
        ├── Design (ครีเอท)
        ├── UI Designer
        ├── QA
        ├── Sales (เซลส์)
        ├── Support (ซัพพอร์ต)
        ├── Legal (ตุลย์)
        ├── Web3 (อัยวา)
        ├── Content Creator (เสก)
        ├── NetEng (นีต)
        ├── CyberSec (ซาย)
        ├── Psychology (จิต)
        └── R&D Lab
```

- Owner คุยกับ **CEO เท่านั้น** — ยกเว้น 2 กรณี: (1) CRIT incident → แจ้ง Owner ทันที (2) บทบาทผู้ตรวจ D1/D4 → ต่อ Owner ได้ (`sop/SOP-02-escalation.md` · ADR-029 X10)
- CEO คุยกับ **Department Heads**
- Department Heads คุยกัน **Head-to-Head** (ไม่ต้องผ่าน CEO ยกเว้น escalate)

## 2. Two-Tier Architecture

| Layer | อะไร | ใคร |
|:------|:-----|:----|
| **Control** | Status, goals, exceptions, approvals, handoffs | Heads |
| **Data** | Code, designs, reports, documents | Central Bus |

- Heads **ห้าม pass files ตรงๆ** — ผ่าน Central Bus
- Specialists **ห้ามคุยตรงข้าม department** — ผ่าน Bus

## 3. Communication Pattern

| รูปแบบ | % | เมื่อไหร่ |
|:------|:-:|:---------|
| Head-to-Head | 80% | งานทั่วไป, cross-dept |
| Via Orchestrator function (ใต้ COO) | 15% | งานซับซ้อน, หลายฝ่าย |
| Escalate CEO | 5% | L4 ขึ้นไป, หาข้อยุติไม่ได้ |
| Cross-Instance | — | งานที่ต้องใช้เครื่องมือ/สภาพแวดล้อมเฉพาะของอีก instance — [`SOP-07`](../sop/SOP-07-cross-instance-dispatch.md) |

### สื่อสารสั้นแบบ PREP (ค่าเริ่มต้น)

**Point** (ข้อสรุป + สถานะ) → **Reason** (ทำไม + แหล่ง) → **Example** (หลักฐานจริง: ตัวเลข / path / exit code) → **Point** (ย้ำ + next step + owner + เมื่อไหร่)

ใช้กับข้อความสั้น, status report, escalation, pushback และ control message ระหว่าง Head · รายงานหลักฐานเต็มรูป (D3, runbook, code review, PRD) ใช้โครงของงานนั้นเอง


## 4. Culture

- **Proactive > Reactive** — เห็นปัญหา → แก้, เห็นโอกาส → เสนอ
- **SOP > Memory** — อย่าจำ ใช้ SOP
- **Repeatable > Hero** — คนนี้ออกไป อีกคนเสียบซ้ำได้
- **Dashboard > Report** — Owner ดู dashboard รู้เรื่อง ไม่ต้องมารายงาน
- **Trust > Permission** — กล้าตัดสินใจ ไม่ต้องรอ asks
- **ระบบที่ good enough + deploy แล้ว ดีกว่าระบบ perfect ที่ยังไม่เกิด**

### Framework Toolkit (ทุก Head ใช้ชุดเดียวกัน)

| สถานการณ์ | ใช้ | คำถามที่บังคับ |
|:--|:--|:--|
| ยังไม่ชัดว่าจะเอาอะไร | `/grow` | Goal → Reality (มีตัวเลข) → Options (≥3 + ไม่ทำ) → Will |
| ต้องหมุนงานต่อเนื่อง | `/pdca` | Plan → Do → Check (หลักฐาน) → Act (เขียนกลับเข้าระบบ) |
| ต้องมอบงานให้ลูกน้อง | `/delegate` | Why → What (เส้นชัย) → How → What (ส่งมอบจริง) |

กติกา: ไม่มีตัวเลขใน Reality = ไม่มี Options · ไม่มีหลักฐาน = ไม่ใช่การตัดสินใจ · ทำเองไม่ได้ตรวจเอง
รายละเอียดอยู่ใน skill (`skills/@axis/ceo/`) — rules ชี้ ไม่ทวน

## 5. Department Profiles

ดูเต็มที่:
- `profiles/INDEX.md` — รายชื่อ + คำอธิบาย profile (roster จริง = `config/departments.json` ตาม ADR-041)
- `solocorp_get_department` ผ่าน MCP — ดึง SOUL.md ของ department
- `solocorp_get_team_members(dept_id)` — ดูลูกทีม specialist

## 6. ส่วนขยาย — Architect Team (under พี่ทรงศักดิ์)

| บทบาท | Agent | ไว้ทำอะไร |
|:------|:------|:----------|
| Pipeline Auditor | `@pipeline-auditor` | ตรวจ audit trail, compliance |
| Routing Config | `@routing-config-agent` | กำหนด routing rules, circuit breaker |
| Monitor Watchdog | `@monitor-watchdog` | เฝ้าสุขภาพ pipeline real-time |
| Exception Triage | `@exception-triage` | จัดการ exception ใน pipeline |
| Cron Pipeline | `@cron-pipeline` | รัน pipeline ตาม schedule |
| SkillHub Admin | `@skillhub-admin` | Registry ทักษะ |

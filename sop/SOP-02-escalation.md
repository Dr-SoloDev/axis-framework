# SOP-02: Escalation — L1-L5 Decision Filter

**Owner:** CEO เทอโบ (L4), Owner (L5) · COO กิจ = L3 gatekeeper (Owner L5 อนุมัติ 2026-12-15 — ADR-041)  
**Version:** v1.1  
**Applies to:** All Department Heads → COO → CEO → Owner

## Core Principle

> Owner ต้องตัดสินใจแค่ 20-30% — ทีม operate 70-80%

## L1-L5 Framework

```
L1: Auto (Loop Runner / Scripts / Cron)
  → ไม่ต้องถามใคร, ทำเลย
  → Example: brain_auto_commit, daily_brief

L2: Specialist Agent
  → Agent ตัดสินใจเอง
  → Example: deploy, fix bug, routine task
  → Record ใน evidence เท่านั้น

L3: COO (กิจ) — L3 gatekeeper (L1–L3)
  → daily ops / cross-dept handoff gate ตาม AGENTS.md + ADR-041
  → roster จริง = config/departments.json (ADR-041) — COO เป็น 1 ใน operational departments
  → L2 → L3 COO gate → L4 CEO → L5 Owner
  → Department Heads execute/report ผ่าน COO
  → busd บังคับ handoff rules (handoff auth/confirm) — ข้าม gate ไม่ได้
  → Report กลับ CEO: "ทำแล้ว" / "มี issue"

L4: CEO (เทอโบ)
  → Decision ที่ impact 3+ departments
  → Budget/Strategy/Forecast
  → CEO ตัดสินใจ → รายงาน Owner ตอนจบ (3-line)

L5: Owner (Dr.solodev)
  → Vision Change
  → Organization Restructure
  → Core Product Pivot
  → เปลี่ยน Mission Statement
```

## Escalation Flow

```
Request → Level Classification
  ├── L1 → Auto-execute → Done
  ├── L2 → Agent execute → Record evidence → L3 COO gate
  ├── L3 → COO (กิจ) gatekeeper — L1–L3 daily ops/handoff gate (busd บังคับ handoff rules) → Report to CEO
  ├── L4 → CEO decide → Report to Owner (end)
  └── L5 → CEO brief → Owner decide → Execute
```

## ข้อยกเว้นการติดต่อ Owner (ADR-029 X10 — CEO 2026-12-15)

- งานปกติ / decision → **ผ่าน CEO เท่านั้น**
- ติดต่อ Owner ได้ใน 2 กรณี:
  1. **CRIT incident** → แจ้ง Owner ทันที (ตาม `sop/SOP-05-incident.md`)
  2. **บทบาทผู้ตรวจ D1/D4** → ต่อ Owner ได้ (ตาม `rules/06-certification.md`)

## เมื่อ Head ไม่แน่ใจ

- Consult COO (L3) / CEO เทอโบ ก่อน escalate ไป Owner
- COO = gatekeeper L1–L3 (daily ops/handoff) · CEO = gatekeeper L4–L5 — Owner ต้องไม่โดน L1–L4 รบกวน
- Owner L5 อนุมัติ 2026-12-15: COO (กิจ) = L3 gatekeeper confirm ตาม ADR-041 (`config/departments.json`) — ADR-029 X1

## Violation

- L1-L4 ที่ส่งถึง Owner โดยไม่จำเป็น = **system failure** — ต้อง root cause analysis (ยกเว้น 2 กรณีข้างต้น)

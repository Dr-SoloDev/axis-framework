# SOP-01: CEO Dispatch — ส่งงานไป Department

**Owner:** CEO เทอโบ  
**Version:** v1.0  
**Applies to:** CEO → Department Heads

## Step-by-Step

### 1. Input
- รับ request/vision/task จาก Owner หรือ detect เอง
- ต้องผ่าน **mirror gate ตาม ADR-028 (L3+ ≥60%)** ก่อน — single source = `central_bus/mirror_check.py` · manual 3 คำถาม = fallback เฉพาะเมื่อ busd ล่ม (ต้องระบุในบันทึก)

### 2. Classify Level
| Level | Criteria | Action |
|:-----:|:---------|:-------|
| L5 | Vision change, org restructure, core product | สรุป brief → ถึง Owner |
| L4 | Cross-dept strategy, big budget, roadmap shift | CEO ตัดสินใจ → dispatch → รายงาน |
| L3 | Feature decision, cross-dept handoff | Dispatch by CEO → Heads ตัดสินใจ |
| L2 | Bug fix, deploy, daily ops | Dispatch → Agent ทำเลย |
| L1 | Routine, auto | Loop Runner |

### 3. Dispatch
- สร้าง structured command: `bus/dispatch/YYYY-MM-DD/CMD-NNN-name.json`
- ระบุ: tasks, priority, deadline, acceptance criteria, artifacts
- บันทึกใน `bus/queue/` ตาม **queue weight** (rules/01 §1): P0/P1 → `high.jsonl` · P2 → `normal.jsonl` · P3 → `low.jsonl`

### 4. Follow-up
- L1-L3: ไม่ต้องรายงาน Owner — แค่ record
- L4: สรุปสั้นเมื่อเสร็จ
- L5: Owner ได้เห็นก่อน action

### 5. Completion
- Department Head report กลับเมื่อเสร็จ
- Evidence ถูกบันทึกใน `bus/evidence/`
- ถ้าเกิน deadline โดยไม่ report → Auto-escalate

## Checklist
- [ ] ผ่าน mirror gate ตาม ADR-028 (L3+ ≥60%)? (manual 3 คำถาม = fallback เมื่อ busd ล่ม — ระบุในบันทึก)
- [ ] Level ถูกต้อง?
- [ ] ผู้รับงานผ่าน D2+? (`profiles/CERTIFICATION-REGISTRY.md`) — ถ้า D0 ต้องแนบ D2 test
- [ ] Tasks ชัดเจน มี acceptance criteria?
- [ ] Deadline realistic?
- [ ] Record ใน queue ตาม queue weight (P0/P1→high · P2→normal · P3→low)?

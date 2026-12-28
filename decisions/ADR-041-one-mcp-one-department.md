# ADR-041: 1 MCP = 1 แผนก — นิยามแผนกและผังองค์กรที่ล็อกแล้ว

**วันที่:** 2026-11-30
**สถานะ:** **Accepted** — Owner รับรองใน session 2026-11-30 (L5: โครงสร้างองค์กร)
**Maker:** CEO เทอโบ · **Checker:** Owner (L5) — ผู้อนุมัติโครงสร้าง
**เกี่ยวกับ:** ADR-001 (3 Pillars) · ADR-002 (Two-Tier) · ADR-036 (รวม Architect+Engineering+QA → CTO) · ADR-037 (C-Suite + AI-Native OS) · Brief `docs/plans/ORG-MCP-ALIGNMENT-BRIEF-v0.1.md`

---

## บริบท

AXIS มีแผนกในเอกสาร 21 โฟลเดอร์ แต่มี MCP ที่แผนกเป็นเจ้าของจริงเพียง 4 ตัว และมีรีจิสทรี 9 โมดูล
ตัวเลขสามชั้นนี้ไม่เคยถูกนิยามให้ตรงกัน ทำให้เวลา Owner พูดว่า "แผนก" แต่ละคนนับไม่เท่ากัน
และทำให้เกิดของซ้ำ: `engineering` + `qa` ยัง enabled ทั้งที่ถูกยุบเข้า CTO แล้ว (ADR-036)
และ `departments` MCP 1 ตัวให้บริการ 13 แผนก

Owner วางหลักการ (2026-11-30): **1 MCP = 1 แผนก** และสายเทคทั้งหมด (UX/UI/Engineering/QA/Network/Security)
ต้องอยู่ใต้หัวหน้า CTO คนเดียว ไม่กระจายเป็นแผนกย่อยอีก

## การตัดสินใจ

### D1 — นิยามแผนก

> **แผนก = หน่วยที่มี MCP ของตัวเอง + มี Head + มีช่องทาง Bus + ผ่านบันได D1–D4**
> Profile ที่ไม่มี MCP = function / planned / support layer — **ไม่นับเป็นแผนก**

Single source of truth: [`config/departments.json`](../../config/departments.json)
`profiles/INDEX.md` และ `docs/STATUS.md` **อธิบาย** ผังนี้ ห้ามนิยามซ้ำ

### D2 — CTO คือบ้านเดียวของสายเทค

`cto` MCP ครอบ **7 function profiles**: `05-architect` · `07-engineering` · `08-design` ·
`09-ui-designer` · `10-qa` · `16-neteng` · `17-cybersec`
(บวก head `profiles/cto`) — specialist อยู่ใต้ Head CTO คนเดียว

ห้ามตั้งแผนกเทคใหม่แยกออกไป (design/UI/neteng/cybersec) เว้นแต่ Owner อนุมัติเป็นวาระใหม่

> **แก้ไข 2026-12-28 (design เท่านั้น):** Owner อนุมัติ (2026-12-20) ให้ `08-design` +
> `09-ui-designer` ย้ายออกจาก CTO → แผนก **Design** (MCP `design`) — CTO เหลือ 5 function profiles
> (`05-architect`, `07-engineering`, `10-qa`, `16-neteng`, `17-cybersec`) ดู
> [`ADR-049`](ADR-049-design-department-2026-12-28.md) ข้ออื่นของ ADR นี้ยังใช้ตามเดิม

### D3 — ถอด MCP ที่ถูกยุบ

`engineering` และ `qa` ถูกถอดออกจาก `DEFAULT_MODULES` + `config/module-registry.json`
ตามเงื่อนไข ADR-036 ("เก็บจน CTO เขียว" — CTO ผ่าน D4 2026-11-30)

### D4 — `departments` MCP = org directory (bridge) ไม่ใช่แผนก

- ประกาศตัวเองว่า read-only org directory มีวันหมดอายุ **2027-01-31**
- ใช้ดูสถานะของ planned departments เท่านั้น
- ห้ามนับเป็น runtime หรือขอบเขตของแผนกใด และห้ามเพิ่ม tool ที่ทำงานแทนแผนก

### D5 — ลำดับงาน (ทีละงานจนจบ ห้ามข้าม)

1. ล็อกข้อตกลงนี้ + ผัง + guard (**ADR นี้**)
2. **COO MCP** — D1→D4 (L3 gatekeeper; leverage สูงสุดต่อเวล Owner)
3. เก็บกวาดขอบเขตที่เหลือ (INDEX/STATUS/runtime labels) — ปิดให้ตัวเลขนิ่ง
4. แผนกถัดไป: CFO หรือ Sales (เลือกตามความเสี่ยง/รายได้ตอนนั้น)

## ผลลัพธ์ที่วัดได้

| ตัวชี้วัด | ก่อน | หลัง |
|:--|:--:|:--:|
| แผนกที่ปฏิบัติการได้ (มี MCP) | ไม่มีนิยาม | **4** (CTO · Content · Product · Legal) |
| แผนก planned | ปนกับ 21 profile | **6** (COO · CFO · CMO · Sales · Support · Web3) |
| MCP ที่ถูกยุบแต่ยัง enabled | 2 | **0** |
| Module registry | 9 | **7** (4 dept + 3 platform/​bridge) |
| Profile ที่ถูกจัดประเภทครบ | ไม่มี | **21/21** (operational/function/planned/support) |

## ผลกระทบ

- **ไม่ลบ** profile dir ใด — profile = เอกสารบทบาท; ขอบเขตแผนกอยู่ที่ MCP
- `profiles/INDEX.md` + `docs/STATUS.md` ต้องอ้าง `config/departments.json` ไม่ใช่นับเอง
- Guard test `tests/test_departments_map.py` จะ fail ถ้า: แผนก operational ไม่มี MCP,
  planned มี MCP, module ที่ถูกยุบกลับมา, profile ถูกจัดประเภทซ้ำ/ตกหล่น, หรือ CTO ไม่ได้ถือ function เทคครบ 7 ตัว
- ห้ามเพิ่ม MCP ใหม่โดยไม่อัปเดต `departments.json` + guard ใน PR เดียวกัน

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- การย้ายไฟล์/โฟลเดอร์ profile (ไม่ทำ — ไม่จำเป็นต่อหลักการ)
- การรับรองแผนกอื่น (Content/Product/Legal มี D1–D3; CTO มี D1–D4)
- การเปลี่ยนชื่อ `departments` MCP (ยังชื่อเดิม แต่ประกาศบทบาทใหม่)

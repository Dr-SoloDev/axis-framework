# STRATEGY-MOAT v0.1 — จาก Open-Core สู่ความได้เปรียบยั่งยืน

> **สถานะ:** ฉบับร่างที่ Owner อนุมัติทิศทาง (2026-12-07) · ยังไม่ใช่แผนลงทุน
> **Authority:** [ADR-043](../decisions/ADR-043-open-core-moat-2026-12-07.md) · ADR-030 · ADR-041
> **กติกา:** ตัวเลขที่ยังไม่มี คือ "ยังไม่มี" — พร้อมตัวชี้วัดและวิธีวัด ไม่ใช่คำโฆษณา

---

## 1. สรุปสำหรับ Owner (1 นาที)

- **moat ตัวจริง** ของ AXIS ไม่ใช่โค้ด MIT แต่คือ 4 อย่างที่ต้องสั่งสม:
  **ความรู้ไทยที่ตรวจแล้ว · memory ของลูกค้า · เครือข่าย skill · มาตรฐาน handoff + หลักฐาน D1–D4**
- **Open-Core** ใช้กับ domain knowledge เท่านั้น (core MIT คงเดิม)
- **Memory** = portable-compounding: ผู้ใช้ export ได้เสมอ แต่ยิ่งใช้นานยิ่งมีค่า (ย้ายแล้วต้องสอนใหม่)
- **Pro pack แรก** = Content/Media + Thai quality (หลักฐานครบ D1–D4) ก่อน Legal/CFO
- **สิ่งที่ห้ามทำ:** กักข้อมูลลูกค้า, รับ contribution MIT แล้วไปปิดภายหลัง, เปิด marketplace ก่อนตัดสินสิทธิ์

---

## 2. ฐานะ আজ (Reality, 2026-12-07)

| ทรัพย์สิน | มีอะไรจริง | อยู่ในมือเราหรือชุมชน |
|:--|:--|:--|
| Org model | 10 แผนก operational · 13 registry modules · 22 profiles | ของเรา |
| Platform | Central Bus (busd) · facts · handoff · queue | ของเรา (MIT) |
| Memory | `brain/` (session log, memory, lessons) · ADR 43 ฉบับ · task/evidence | ของเรา (ข้อมูลผู้ใช้) |
| Skills | `skills/@axis/**` + manifest + REGISTRY | ของเรา + ชุมชนในอนาคต |
| Certification | D1–D4 registry · checker อิสระ · harness ต่อแผนก | ของเรา (วินัย = moat) |
| Localization | SOUL/rules ไทย-first · Thai shaping · legal/CFO contracts | ของเรา |
| Marketplace | **ยังไม่มี** (REGISTRY เป็นเมล็ด) | — |
| Pro packs | **ยังไม่มี** (ADR-030 วางเส้นไว้เฉพาะ Content) | — |

## 3. เสาความได้เปรียบ: สิ่งที่ลอกได้ vs ลอกไม่ได้

| ลอกได้ใน 1 สัปดาห์ | ลอกยาก (เดือน–ปี) | ลอกไม่ได้เลย |
|:--|:--|:--|
| โค้ด MIT, prompt ทั่วไป, UI pattern | ฐานความรู้กฎหมาย/บัญชีไทยที่ผ่านการตรวจ + eval suite ที่ calibrate | memory ของลูกค้าแต่ละราย |
| รายชื่อ feature, README | วัฒนธรรมหลักฐาน D1–D4 + ผู้ตรวจอิสระ | เครือข่ายผู้เขียน skill ที่เชื่อถือ registry นี้ |
| โครง MCP/ไฟล์ config | แบรนด์ความน่าเชื่อถือ + พาร์ทเนอร์วิชาชีพ | ความสัมพันธ์กับลูกค้า/ชุมชนไทย |

## 4. สี่เสา → งานจริง (Options → Will)

### เสา 1: Open-Core
- **ทำ:** คง core MIT · แยก Pro pack เป็นแพ็กเกจปิด (เริ่ม Content/Media) · ล้าง MIT header ใน commit แรกของ pack
- **ตัวชี้วัด:** จำนวน Pro pack ที่มี eval ผ่าน D3 ของตัวเอง · % ของ core ที่ยังเปิด
- **กับดัก:** เปิด core แต่ปิด docs interop → ชุมชนอยู่ไม่ได้; ปิดมากจน funnel หยุด

### เสา 2: Memory (portable-compounding)
- **ทำ:** กำหนด schema "องค์กรจำอะไร" (ADR · SOP · decision · fact · skill ที่ tune) + export/import spec + ตัวชี้วัดความเก่งเฉพาะตัว
- **ตัวชี้วัด:** time-to-context ของลูกค้าใหม่ · จำนวน knowledge item ที่สะสมต่อเดือน · อัตรา export (trust signal)
- **กับดัก:** กักข้อมูล = ขัด local-first และ procurement; memory ที่ไม่มีโครงสร้าง = แค่ log กองโต

### เสา 3: Ecosystem / Network Effect
- **ทำ:** registry ที่ติดตั้งได้จริง → marketplace พร้อมสิทธิ์ (DCO + commercial license + revenue share) → ตั้ง AXIS Handoff/Org Protocol เป็น spec เปิด
- **ตัวชี้วัด:** skill ที่ติดตั้งได้ต่อเดือน · ผู้สร้างที่ไม่ใช่ทีมเรา · handoff ที่ผ่าน busd ต่อวัน
- **กับดัก:** marketplace ก่อนสิทธิ์ชัด = ปิดทีหลังไม่ได้; ปล่อย skill คุณภาพต่ำ = registry เสื่อม

### เสา 4: Hyper-Localization
- **ทำ:** แพ็กภาษา/วัฒนธรรม/กฎหมาย/ภาษีไทย + พาร์ทเนอร์วิชาชีพ (ทนาย/CPA) · ทดสอบกับ SME จริง
- **ตัวชี้วัด:** งานไทยที่ผ่านการตรวจโดยผู้เชี่ยวชาญ · จำนวนพาร์ทเนอร์ · retention ของลูกค้าไทย
- **กับดัก:** ให้คำตอบวิชาชีพโดยไม่มีผู้รับผิดชอบ = ความเสี่ยงทางกฎหมาย (ทุก output ยังต้อง human review)

## 5. ลำดับลงทุน (Stage gates)

| Gate | ต้องมีก่อนเริ่มถัดไป | หลักฐาน |
|:--|:--|:--|
| G1 (ทำได้เลย) | ADR-043 + strategy doc | เอกสารนี้ |
| G2 | Memory schema + export/import (spec + test) | PRD/ADR ใหม่ + tests |
| G3 | Pro pack แรก (Content/Media) + eval D3 + ราคา/เงื่อนไข |
| G4 | Marketplace pilot: 5–10 skill จากคนนอก + สิทธิ์ชัด + rev share |
| G5 | พาร์ทเนอร์วิชาชีพสำหรับ Legal/CFO pack |

## 6. ความเสี่ยงและสิ่งที่ยังไม่รู้

| ความเสี่ยง | ระดับ | มาตรการ |
|:--|:--|:--|
| Contribution สิทธิ์ไม่ชัด → ปิด pack ไม่ได้ | สูง | DCO + commercial terms ก่อน marketplace |
| Memory lock-in ขัด privacy/local-first | สูง | portable-compounding (ADR-043 D3) |
| Pro pack ที่ยังไม่ผ่าน D3 อ้างความแม่นยำ | สูง | ห้ามขายก่อน eval ของ pack ตัวเองผ่าน |
| คู่แข่งต่างชาติทำ Thai localization | กลาง | พาร์ทเนอร์วิชาชีพ + ข้อมูลทดสอบจริง |
| ตลาดเล็กเกินไป | กลาง | SEA ก่อน, วัด demand จาก pilot จริง |
| Denominator ของ token/cost วัดต่อแผนกไม่ได้ | กลาง | ledger ต้องมี task/department id (finding ที่บันทึกแล้ว) |

## 7. สิ่งที่ต้องตัดสินในอนาคต (ยังไม่ตัดสินวันนี้)

- สัดส่วน revenue share (ข้อเสนอเริ่ม: 70/30 ผู้สร้าง/AXIS)
- ราคา Pro pack (subscription vs one-time)
- สถานะนิติบุคคลสำหรับ marketplace
- จะเปิด core เพิ่ม (เช่นบาง pack) ถ้าฐานข้อมูลไม่ใช่ moat จริงหรือไม่

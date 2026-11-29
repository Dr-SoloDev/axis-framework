# CCP-01 — Content Companion Pilot (สรุป 1 หน้า)

**โครงการ:** PILOT-CONTENT-COMPANION-01 (CCP-01)
**ระยะเวลา:** 6 สัปดาห์ · 1 ธ.ค. 2026 – 9 ม.ค. 2027
**สถานะ:** อนุมัติหลักการแล้ว · G0 5 ธ.ค. 2026 · ยังไม่เริ่มเขียนโค้ด

## ทำอะไร

นำ **Hook Studio** (ผลงานของนักเรียน) มาพัฒนาเป็น **companion client** ของ Content MCP ของ AXIS — เพื่อให้นักเรียน/ผู้ใช้สร้างบท, แก้ไข, บันทึกเป็น artifact, สร้าง visual prompt, ดู publish gate และติดตาม task ได้ในที่เดียว

## ทำไม

- AXIS มี Content MCP ที่ทำงานได้แล้ว แต่ยังขาด **หน้าใช้งาน Content** และ **standalone client**
- Hook Studio มี UX เขียนบท/visual prompt ที่ดีมาก — ต่อยอดได้เร็ว
- เป็นการทดลองขนาดเล็ก ไม่ใช่การซื้อหรือโอนกิจการ

## ขอบเขต

| ✅ ทำ | ❌ ไม่ทำ |
|:--|:--|
| เชื่อม Content MCP | เงิน / ใบแจ้งหนี้ / ลูกค้า |
| สร้าง/แก้/บันทึกบท | Metricool / publish / approval |
| Visual prompt ต่อฉาก | Render / audio / image |
| ดู gate แบบ read-only | ใช้ข้อมูลลูกค้า |
| Task tracking | Merge เข้า `main` |

## เป้าหมายความสำเร็จ

- ผู้ใช้ 3 คนทำ flow ครบได้ใน ≤10 นาที
- Artifact อยู่ใน Content Vault พร้อม campaign id + version
- **0 publish** · **0 dual-write** · **0 P1 security**
- Tests มี assert ≥35 cases + CI ผ่าน

## ไทม์ไลน์

| Gate | วันที่ | สิ่งที่ต้องได้ |
|:--|:--|:--|
| G0 | 5 ธ.ค. 2026 | เอกสาร + CLA + spec ครบ; ยังไม่เขียนโค้ด |
| G1 | 19 ธ.ค. 2026 | MCP + script + visual demo |
| G2 | 2 ม.ค. 2027 | Gate panel + task + security/CI |
| G3 | 9 ม.ค. 2027 | User test + ตัดสินไปต่อ |

## กติกาสำคัญ

- **ไม่ publish / ไม่อนุมัติ** — gate เป็น read-only; ใน pilot นี้จะได้ `review_required` เสมอ
- **ไม่แตะเงิน/ลูกค้า** — เป็นขอบเขตของ CFO/Sales
- **Content Vault = source of truth** — local storage เป็น draft/cache
- **ไม่ merge** — ทำงานบน branch `pilot/content-companion`
- **Maker ≠ Checker** — QA ตรวจแยกจากผู้พัฒนา

## หลังจบ Pilot

ตัดสิน 3 ทาง: **(A)** คงเป็น companion · **(B)** ฝังเป็น Content workspace ใน app · **(C)** หยุดและเก็บเป็น portfolio

> เอกสารเต็ม: `docs/pilots/PILOT-CONTENT-COMPANION-01/CHARTER.md`

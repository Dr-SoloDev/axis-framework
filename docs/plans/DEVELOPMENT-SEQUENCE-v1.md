# Development Sequence v1.0 — ลำดับแผนพัฒนา (เส้นเดียว)

> **สถานะ:** อนุมัติโดย Owner (2027-01-02) · เจ้าของเอกสาร: CEO · ทบทวน: ทุกสัปดาห์
> **เป้าหมาย:** ให้ทุกงานพัฒนาต่อจากเส้นเดียว ไม่กระจัดกระจาย และตรวจได้ว่าอยู่ขั้นไหน
> **หลัก:** ไม่มีงานใดเริ่มได้ถ้าไม่ระบุว่าอยู่ phase ไหนของเอกสารนี้

---

## 1. หลักการ 3 ข้อ

1. **หนึ่ง MVP path** — ทุกงานต้องต่อจากเป้าหมาย "Local-first App ใช้งานได้จริง" ถ้าไม่ต่อ → เข้า backlog ไม่ทำเลย
2. **ลำดับตาม dependency** — engine นิ่ง → desktop ใช้ได้ → pairing → mobile → distribution · ห้ามข้ามขั้นโดยไม่แจ้ง
3. **ทุก phase มี gate + หลักฐาน** — จบ phase เมื่อผ่านเกณฑ์ที่วัดได้ ไม่ใช่ "รู้สึกเสร็จ"

---

## 2. ลำดับ Phase และ Gate

| Phase | สิ่งที่ส่งมอบ | Gate: ผ่านเมื่อ... | สถานะ |
|:--|:--|:--|:--|
| **P0. ปิดรากฐาน Desktop** | E1 outsider test · Content module E2E จริง · บั๊กที่ Owner เจอ (sidebar/gear ฯลฯ) | Owner ใช้ PC app ทำงาน 1 งานจบได้เองโดยไม่ต้องมีทีมช่วย | 🔄 กำลังทำ |
| **P1. Pairing MVP** | QR + token อายุสั้น + remote allowlist (แทน loopback-only) + live state (SSE) | มือถือสแกน QR → สั่งงาน 1 งาน → เห็นสถานะสด → อนุมัติได้ จากอุปกรณ์นอก loopback | ⏳ ถัดไป (ทิศทางอนุมัติแล้ว) |
| **P2. Mobile companion UX** | mobile shell แบบ remote-first: ประวัติแชท, งาน, อนุมัติ, แจ้งเตือน | ใช้จากมือถือได้จริง 3 flow หลัก | ▶ เริ่มบางส่วน (drawer history) |
| **P3. Packaging & Distribution** | PWA/TWA หรือ native wrapper · provider setup flow · updater | คนนอกติดตั้งเองได้ตาม runbook (D4-style) | ⏳ รอ P1–P2 |
| **P4. ขยาย** | Modules ใหม่ · iOS · marketplace | ตามที่ Owner สั่ง เมื่อ P0–P3 นิ่ง | ⏳ รอคำสั่ง |

**Rules ต่อ phase:**
- หนึ่ง phase หลักในเวลาเดียว · งานที่ต้องทำก่อนได้ gate permit เท่านั้น
- ทุกงานมีหลักฐาน (test/ตัวเลข/ภาพ/ไฟล์) ก่อนรายงาน "เสร็จ"

---

## 3. กลไกเข้าออกของงาน (Workflow)

| ขั้น | ใคร | กติกา |
|:--|:--|:--|
| รับงาน | CEO | จัดเข้า phase ปัจจุบันก่อนเสมอ |
| บั๊ก/คำร้องจาก Owner | CEO | **P1** ทำทันทีใน phase ปัจจุบัน ไม่ต้องรอคิว |
| ไอเดียใหม่/งานนอก phase | CEO | เขียนเข้า backlog (§5) ไม่ทำเลยตอนนี้ |
| มอบหมาย | CEO → Department Head | ต้องมี scope + acceptance criteria + หลักฐานที่ต้องส่ง |
| ตรวจรับ | CEO (maker ≠ checker) | ตรวจหลักฐานซ้ำก่อนปิดงาน |
| ทบทวนสัปดาห์ | CEO + Owner | เทียบสถานะ phase, เลื่อนขั้นได้เมื่อ gate ผ่าน |

### 3.1 Phase-skip protocol (กฎที่ Owner สั่ง 2027-01-02)

ถ้า Owner สั่งงานที่อยู่นอก phase ปัจจุบัน (หรือข้ามลำดับ):

1. **CEO ต้องสะกิดเตือนก่อน** เช่น
   `⚠️ งานนี้อยู่นอก phase ปัจจุบัน (P0) — แผนคือทำ P1 (Pairing) ให้จบ gate ก่อน`
2. Owner ตอบได้ 2 ทาง:
   - ยืนยันข้ามด้วยคำชัดเจน เช่น **"ให้ข้าม"** → ข้ามได้ บันทึกใน §6
   - หรือกลับมาทำตามลำดับ
3. ห้ามเริ่มงานข้าม phase ก่อนได้รับคำยืนยันจาก Owner

กติกานี้เก็บไว้ใน memory ของ CEO (`brain/ceo-memory.json`) เพื่อใช้ทุก session

---

## 4. Definition of Done (ทุกงาน)

- โค้ด/ไฟล์อยู่ใน branch ที่ระบุ · ไม่มี secret
- test หรือหลักฐานวัดผลผ่าน (ระบุคำสั่ง/ตัวเลข)
- รายงานกลับ: ทำอะไร · หลักฐาน · ข้อจำกัดตามจริง
- งาน UI: มี before/after หรือภาพ/ตัวเลขจาก browser จริง

---

## 5. Backlog (พักไว้ ไม่ทำตอนนี้)

| งาน | เหตุผลที่พัก |
|:--|:--|
| iOS engine ของ Mobile Runner | P4 — พิสูจน์ Android ก่อน |
| `external_directory` precedence proof (Wave 4) | ไม่ blocking |
| `sales-new` path drift ใน description | รอรอบ cleanup |
| `docs/STATUS.md` snapshot ตามหลัง tip | รอบ docs sync |

---

## 6. ประวัติการข้าม Phase (log)

| วันที่ | งาน | Phase ปัจจุบัน | คำยืนยันของ Owner |
|:--|:--|:--|:--|
| — | ยังไม่มีการข้าม | — | — |

---

## 7. Snapshot ปัจจุบัน (2027-01-02)

- **P0:** Mobile Runner MCP (QA Android) ใช้งานได้ · แก้ปุ่มฟันเฟือง sidebar · mobile drawer history · **ค้าง:** E1 outsider test, Content module E2E
- **P1:** ทิศทางอนุมัติแล้ว (QR + token + remote allowlist + SSE) · ยังไม่เริ่ม implement
- **P2:** เริ่มบางส่วน (drawer history บน mobile)

---

## Change log

| วันที่ | เวอร์ชัน | เปลี่ยนอะไร | ใคร |
|:--|:--|:--|:--|
| 2027-01-02 | v1.0 | สร้างเอกสาร · เพิ่ม phase-skip protocol | CEO (ตามคำสั่ง Owner) |

# 01 — Install: ติดตั้งให้รัน Axis บน OpenCode ได้

> D1 — โน้ต 1 หน้า · ผู้ทำ: @product-produck · สถานะ: รอ checker ตรวจ (ยังไม่ลง registry)

## 1. งานคืออะไร

บทนี้คือ **จุดติดตั้งอย่างเดียว** ของชุด `docs/axis-on-opencode/` — คนใหม่ทำตามแล้วรัน Axis บน OpenCode ได้ (เปิด session, เห็น health, สั่งงานต่อได้) ไม่ใช่คู่มือใช้งานทั่วไป

## 2. ทำไมต้องมีบทนี้

4 จุดนี้ผิดจุดเดียว = ไปต่อไม่ได้ทั้งชุด: prereq ไม่ครบ / clone ผิด branch / `.venv` ไม่ถูก / API key ผิดหรือปนกัน — บทนี้จึงต้องมีเพื่อล็อก 4 จุดนี้ก่อนบทอื่น ถ้าไม่มี คนใหม่จะติดแล้วถามซ้ำเรื่องเดิม

## 3. ใช้ตัวไหน + เครื่องมืออะไร

- **เจ้าของ:** Engineering (@engineering-changful) — รับเรื่องติดตั้ง + prereq + `.venv` + key ให้รันได้จริง
- **เครื่องมือ:** `git` + `python` (repo ใช้ 3.12) + `pipx` + ไฟล์ `.env` (seed จาก `.env.example`) — อ่านประกอบ `docs/rung1/OUTSIDER-KIT.md` (เฉพาะส่วนติดตั้ง) และ `docs/STATUS.md` (สถานะปัจจุบัน) ไม่ต้องใช้เครื่องมือพิเศษอื่น

## 4. ขอบเขตสิทธิ

- **ทำได้:** อ่าน + เขียนเฉพาะไฟล์นี้ (`docs/axis-on-opencode/01-install.md`) ไฟล์เดียว + ลิงก์ไป `docs/rung1/OUTSIDER-KIT.md` ได้
- **ห้ามแตะ:** App wheel (`solocorp-*.whl` / `solocorp_app/`) เกินลิงก์, แก้ไข `OUTSIDER-KIT.md`, config ใดๆ (`opencode.jsonc`, `config/`), busd / Central Bus, และโค้ดใน `central_bus/` — เจอปัญหาติดตั้งให้ส่งต่อ Engineering ไม่แก้เองในบทนี้

## 5. เส้นชัยของบทนี้

ผ่านเมื่อ **คนใหม่บนเครื่องสะอาดรัน `solocorp --help` ผ่าน + `git status` clean (ไม่มีไฟล์แปลกปลอมจากการติดตั้ง)** — วัดโดยให้ checker ลองทำตามบทนี้แล้วได้ 2 ผลนี้โดยไม่ต้องถามเพิ่ม

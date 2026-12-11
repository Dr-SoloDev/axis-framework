# AXIS — Draft website (ยังไม่เผยแพร่)

> **Draft — ยังไม่เผยแพร่** หน้า static HTML/CSS สำหรับดูและตรวจภายในเครื่อง
> เท่านั้น ไม่ใช่หน้าเว็บที่เผยแพร่จริง และไม่มีการเผยแพร่ในรอบนี้

## เปิดดูในเครื่อง

รันจาก root ของ repo (worktree ปัจจุบัน):

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory website
# แล้วเปิด http://127.0.0.1:8000/
```

หยุดเซิร์ฟเวอร์ด้วย `Ctrl+C`

- ไฟล์: `index.html` + `styles.css` (static HTML/CSS + inline JS ขนาดเล็กเฉพาะเมนูมือถือ, ปุ่มคัดลอก, การตั้งค่าเริ่มต้น/สลับธีมมืด-สว่าง และการเปลี่ยนภาษาไทย/อังกฤษ/จีนพร้อมจำค่าที่ผู้ใช้เลือก, ไม่มีรูป/ฟอนต์/script ภายนอก)
- `styles.css` โหลดแบบ relative path ภายในโฟลเดอร์ `website/` เท่านั้น
- ลิงก์ทุกจุดในหน้าเป็น anchor ภายในหน้าเดียวกัน (`#what`, `#how`, `#who`, `#status`, `#get-started`, `#faq`) — เอกสารต้นทางใน repo อ้างด้วยข้อความ/code plain text ตาม `WEBSITE-COPY.md` ไม่ใช่ลิงก์ออกนอกโฟลเดอร์ที่ serve
- ข้อความบนหน้า: `docs/website/WEBSITE-COPY.md` · โครง/ขนาด/สี: `docs/website/WEBSITE-UI-SPEC-V3.md` + `docs/website/WEBSITE-UI-SPEC-V4.md` (คอนโทรล) + `docs/website/WEBSITE-UI-SPEC-V5.md` (ปุ่มธีมในแถบเมนู) ร่วมกับ `docs/website/WEBSITE-VISUAL-DIRECTION.md` · วิธีเปิดดู: `docs/website/WEBSITE-TECH-PLAN.md`
- การเผยแพร่จริง โดเมน และ URL สาธารณะเป็นงานแยกที่รอการตัดสินของ Owner (L5) — ห้ามถือว่า draft นี้เผยแพร่แล้ว

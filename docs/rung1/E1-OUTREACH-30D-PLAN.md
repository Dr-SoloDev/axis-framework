# E1 Outreach — แคมเปญ 30 วัน (2027-01-02 → 2027-02-01)

> **คำสั่ง Owner (2027-01-02):** โปรยโพสทุกวันอย่างสม่ำเสมอ 30 วัน · เมื่อครบ 30 วัน
> ข้อมูลของคนที่ไม่ใช่นักพัฒนา → ใช้ปิด E1 · ข้อมูลด้านอื่น → เก็บไปใช้ต่อตามด้านนั้น
> **Template ข้อความ:** `E1-OUTREACH-KIT.md` · **บันทึกผล:** `E1-OUTREACH-LOG.md`

## กติกาข้อมูลหลัง 30 วัน

| ที่มา | ไปใช้ที่ไหน |
|:--|:--|
| ชั้น A — ไม่ใช่นักพัฒนา, App path, ผ่าน M1–M6 ครบ | **ปิด E1** (ถ้าผ่านระหว่างทาง → ปิดได้ทันที ไม่ต้องรอครบ 30 วัน) |
| ชั้น B — นักพัฒนา | findings: onboarding/docs bugs, product feedback |
| AI-assisted (ใช้ AI ช่วยอ่าน/ลงมือ) | ข้อมูลรายงาน: behavior, ระดับการช่วยที่คนต้องการ |
| OpenCode path (explorer track) | qualitative: DX ของการทำงานกับ agent |
| ข้อจำกัด/บั๊กที่เจอ | → P0 bug fix หรือ Backlog ตาม DEVELOPMENT-SEQUENCE |

**กติกางาน**: ไม่ส่ง kit ก่อนเอกสารผ่าน re-check · ห้ามอธิบายขั้นตอนด้วยวาจา (D4) · บันทึกทุกคนใน log แม้ไม่ผ่าน

---

## หลักการสังเกตแบบธรรมชาติ (Natural Observation)

1. **ไม่ priming** — ไม่บอกผู้ทดสอบว่าอะไรควรหงุดหงิด ไม่ชวนให้บ่น/ด่า ไม่ให้คะแนนความหงุดหงิดทีละขั้น (การชี้นำจะทำให้ผลทดสอบไม่จริง)
2. **เขาจัดการเอง** — ตรงไหนทำได้ให้เขาทำ ตรงไหนงงก็ปล่อยให้งง ตรงไหนอยากบ่นก็บ่นเองในช่องเปิดของฟอร์ม
3. **ถอดใจได้** — ถ้าเขาจะหยุด ให้เขาตัดสินใจเองตามจริง การถอดใจคือข้อมูล (บันทึกขั้นที่หยุด)
4. **บันทึกคำของเขา** — จดคำพูดจริง (quote) ไม่ตีความแทน
5. **ไม่ช่วยเชิงรุก** — ตอบเฉพาะเมื่อเขาถาม และตอบตามเกณฑ์ D4 (เรื่องขั้นตอน → ไม่บอก)
6. **rescue key ไม่โฆษณา** — ไม่ใส่ "ขอ key ทดลอง" ไว้ใน kit ถ้าเขาถามเองว่าไม่มี key จึงพิจารณาให้ (มีเพดาน) และบันทึกว่ารอบนั้นเป็น partial (M4 ไม่นับ)

---

## ตารางโพสต์ 30 วัน (Owner เลือกทำตาม/สลับได้)

**สูตรต่อสัปดาห์:** EN-general 2 · EN-dev 2 · TH 2 · Recap/Update 1 (สลับแพลตฟอร์มทุกสัปดาห์)

| วัน | แพลตฟอร์ม | ภาษา | แนวข้อความ (angle) |
|:-:|:--|:--|:--|
| 1 | r/usertesting | EN | ① เปิดตัว: หาคนนอกคนแรก |
| 2 | r/SideProject | EN | ② เบื้องหลัง: ทำไมต้องคนนอก ไม่ใช่ทีมเอง |
| 3 | X / Twitter | EN | ① + ภาพสั้น (ถ้ามี) |
| 4 | LinkedIn | EN | ③ local-first คืออะไร ทำไมข้อมูลอยู่กับคุณ |
| 5 | Facebook groups ไทย | TH | ① ภาษาไทย |
| 6 | r/alphaandbetausers | EN | ④ อยากได้คนไม่ใช่ dev เป็นพิเศษ |
| 7 | Discord (AI/agent) | EN | ① สั้น + DM |
| 8 | Hacker News (Show HN) | EN | ⑤ ทาง dev: technical angle (ใช้ AI ที่รัน local) |
| 9 | r/selfhosted | EN | ⑥ self-host: รันเองบนเครื่องคุณ |
| 10 | X | TH | ① สั้นภาษาไทย |
| 11 | dev.to | EN | ⑤ technical angle ยาว |
| 12 | r/LocalLLaMA | EN | ⑦ ใช้ local model/key ของคุณเอง |
| 13 | **Recap** ทุกช่องทางเดิม | TH+EN | ⑧ อัปเดต: เจออะไรจาก tester N คน |
| 14 | Facebook groups ไทย | TH | ④ คนไม่ใช่ dev ก็ลองได้ |
| 15 | LinkedIn | TH | ③ ข้อมูลอยู่กับคุณ |
| 16 | r/usertesting | EN | ⑨ วันนี้ยังเปิดรับ + เวลาที่ใช้จริง |
| 17 | X | EN | ⑧ อัปเดตสั้นจาก tester จริง |
| 18 | Discord | EN | ⑩ ถาม-ตอบ: ตอบคำถามที่เจอบ่อย |
| 19 | r/SideProject | EN | ② เบื้องหลังอัปเดต: fix จาก tester |
| 20 | Product Hunt (coming soon) | EN | ① |
| 21 | **Recap** | TH+EN | ⑧ สัปดาห์ที่ 3: ตัวเลข tester/ช่องทาง |
| 22 | r/alphaandbetausers | EN | ⑨ ยังรับอยู่ |
| 23 | X | TH | ⑧ อัปเดตสั้น |
| 24 | LinkedIn | EN | ⑥ รันเอง self-host |
| 25 | Facebook groups ไทย | TH | ⑨ ยังรับอยู่ + วิธีสมัคร |
| 26 | IndieHackers | EN | ② เบื้องหลัง |
| 27 | Discord | EN | ⑨ |
| 28 | **Recap** | TH+EN | ⑧ สัปดาห์ที่ 4 |
| 29 | X | EN | ⑨ นับถอยหลังปิดรอบ |
| 30 | ทุกช่องทาง | TH+EN | ⑨ ปิดรอบ + ขอบคุณ + สรุปเบื้องต้น |

---

## Angle variants (เอาไปต่อกับ template §1–§3 ใน kit)

| # | EN | TH |
|:-:|:--|:--|
| ① | Looking for our first outside testers — 15–30 min, no cost | หาคนนอกคนแรกทดสอบ 15–30 นาที ไม่มีค่าใช้จ่าย |
| ② | Why outsiders? Because our own team can't see what's obvious to us | ทำไมต้องคนนอก? เพราะทีมเรามองไม่เห็นสิ่งที่เราคุ้นไปแล้ว |
| ③ | Your data stays on your machine — local-first by design | ข้อมูลอยู่บนเครื่องคุณ — ออกแบบแบบ local-first |
| ④ | Non-developers especially welcome (that's who we most need) | ต้องการคนไม่ใช่นักพัฒนาเป็นพิเศษ |
| ⑤ | Technical angle: an AI org that runs locally with your own keys | มุมเทคนิค: AI org รันบนเครื่องตัวเองด้วย key ของคุณ |
| ⑥ | Self-host it: one command, your own box | self-host: คำสั่งเดียว บนเครื่องคุณ |
| ⑦ | Works with your own local model / OpenAI-compatible endpoint | ใช้ local model หรือ endpoint แบบ OpenAI-compatible ของคุณ |
| ⑧ | Update from testers: what we fixed after N people tried it | อัปเดตจาก tester: แก้อะไรบ้างหลัง N คนลอง |
| ⑨ | Still open for new testers this week | ยังเปิดรับ tester ใหม่ในสัปดาห์นี้ |
| ⑩ | FAQ: ตอบคำถามที่เจอบ่อย (key, เวลา, ต้อง dev ไหม) | FAQ: ตอบคำถามที่เจอบ่อย |

> **ห้าม**: โพสต์ซ้ำข้อความเดิมเป๊ะๆ ทุกวันในช่องเดิม (เสี่ยงโดนมองเป็นสแปม) — ให้สลับ angle/ช่องทาง

---

## Checklist รายวัน (5 นาที)

1. โพสต์ 1–2 ช่องตามตาราง (Owner)
2. อ่าน reply/DM → คัดกรองด้วย §4 ของ outreach kit → ส่ง kit 3 ไฟล์ (เมื่อเอกสาร READY)
3. บันทึกทุกคนลง `E1-OUTREACH-LOG.md` แม้ไม่ผ่าน
4. ถ้ามี finding → แจ้ง CEO เพื่อจัดเข้า P0 fix

## สรุปรอบ 30 วัน (2027-02-01)

CEO รวบรวม: จำนวนผู้ทดสอบแต่ละชั้น · M1–M6 ของชั้น A · findings แยกหมวด (docs, onboarding, product, DX) → เขียนสรุป + ข้อเสนอ (ปิด E1 หรือปรับเอกสารแล้วรอบใหม่)

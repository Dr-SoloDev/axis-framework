# THAI SIGNAL CATALOG v0.1 — สัญญาณซื้อสำหรับตลาดไทย

> **Authority:** Phase 3 item 4 ของ [SELLBIRD-ANALYSIS v0.1](SELLBIRD-ANALYSIS-v0.1.md) · schema: `sales/README.md` v2
> **สถานะ:** catalog เริ่มต้น (Owner/CMO ยืนยันได้ด้วยการแก้ `sales/signals.json` — tool ไม่เขียน)
> **หลัก:** signal คือ "ข้อเท็จจริงที่สังเกตได้" ไม่ใช่ "การเดาว่าลูกค้าอยากได้อะไร"

---

## 1. Signal คืออะไร

- **Observed**: ข้อเท็จจริงจากแหล่งสาธารณะ (เว็บ, เพจสาธารณะ, ประกาศรับสมัคร, หน้า marketplace) พร้อม `source_url` และ `observed_at`
- **Confirmed**: Owner/CMO บอกว่า "สัญญาณนี้หมายถึงโอกาสซื้อจริง" (`confirmed: true`)
- **Inferred**: ความเห็นของ agent สูงสุด 1 บรรทัด และต้องแยกจากข้อเท็จจริงเสมอ

กติกา: ถ้าไม่รู้ ให้เขียนว่าไม่รู้ ห้ามเดา (เหมือน `unknown` ใน CFO)

## 2. Schema (ย่อ)

```jsonc
{ "id": "social-only", "name": "Social only", "description": "…",
  "confirmed": false, "code": "SOCIAL_ONLY",
  "value_text": null, "value_num": null,
  "observed_at": null, "source_url": null }
```

รายละเอียดเต็ม: `sales/README.md` §signals.json (schema v2)

## 3. Catalog เริ่มต้น (ไทย)

Tier: **A** = เห็นได้จากเว็บสาธารณะ · **B** = ต้องใช้ข้อมูลแพลตฟอร์ม/ผู้ใช้ให้ · **C** = Owner/CMO ให้เอง

| code | ชื่อ | ทำไมเป็นสัญญาณซื้อ | วิธีสังเกต (สาธารณะ) | ใช้โดย | Tier |
|:--|:--|:--|:--|:--|:--:|
| `NO_ONLINE_BOOKING` | ไม่มีระบบจองออนไลน์ | ลูกค้าหลงหายตอนนอกเวลา → ขาดรายได้ตรง ๆ | เว็บ/เพจ: มีแต่เบอร์โทร หรือ "โทรจอง" | Sales · CMO | A |
| `SOCIAL_ONLY` | ขายผ่านโซเชียลอย่างเดียว | ไม่มีเว็บ = งานคอนเทนต์และ catalog หนัก, ต้องการระบบช่วย | ไม่พบเว็บ แต่พบเพจ Facebook/LINE/IG | Sales · CMO | A |
| `LINE_OA_PRESENT` | มี LINE Official Account | ลูกค้าคุยผ่าน LINE → ช่องทางหลักคือแชท | ลิงก์ `lin.ee` / LINE OA บนเพจหรือเว็บ | Sales · CMO | A |
| `MARKETPLACE_PRESENT` | ขายบน Shopee/Lazada/TikTok Shop | มีสินค้าและรีวิว → มีข้อมูลให้ทำ offer ตรงจุด | ค้นชื่อร้านบนหน้า marketplace สาธารณะ | Sales · CMO | A |
| `RUNNING_ADS` | กำลังลงโฆษณา | ยอมจ่ายเพื่อ attention → ลงทุนใน conversion ต่อได้ | Facebook Ad Library (สาธารณะ) / โฆษณาที่เห็น | Sales · CMO | A |
| `STALE_SOCIAL_PAGE` | เพจไม่อัปเดตนาน | เจ้าของยุ่ง/ไม่มีคนดูแล → บริการ content คือคำตอบ | โพสต์ล่าสุด > 60 วัน (ดูวันที่สาธารณะ) | CMO · Sales | A |
| `HIRING_SOCIAL_ROLE` | รับสมัครคนดูแลโซเชียล | กำลังขยาย → ต้องการเครื่องมือ/ระบบ | ประกาศรับสมัครสาธารณะ (jobs, เพจ) | Sales · CMO | A |
| `HIRING_OPS_ROLE` | รับสมัครคน ops/coordinator | งาน manual กำลัง hurts | ประกาศรับสมัครสาธารณะ | Sales | A |
| `REVIEW_STRONG` | รีวิวดี (≥4.5, ≥50 รีวิว) | สินค้าดี แต่คอนเทนต์อาจตามไม่ทัน | หน้า marketplace/Google Maps สาธารณะ | CMO | B |
| `REVIEW_WEAK` | รีวิวต่ำ/ถล่ม | มีปัญหาเรื่อง service หรือ expectation | หน้า marketplace สาธารณะ | CMO · COO | B |
| `COD_ONLY` | เก็บเงินปลายทางอย่างเดียว | ไม่มีระบบจ่ายล่วงหน้า → ปัญหา cash flow/trust | หน้า checkout/โพสต์สาธารณะ | CFO · Sales | B |
| `SEASONAL_PEAK` | ช่วงพีค (11.11 · 12.12 · สงกรานต์ · ปีใหม่) | คอนเทนต์ต้องเตรียมล่วงหน้า → ซื้อก่อนพีค | ปฏิทิน + โปรโมชันที่ประกาศ | CMO | C |
| `STALE_CONTENT` | เว็บเนื้อหาเก่า | refresh ง่าย อธิบายคุณค่าได้ | ปีล่าสุดบนเว็บ/บล็อก | CMO | A |

> Tier B/C ต้องมีคนให้ข้อมูล (Owner/CMO/แพลตฟอร์ม) — เราไม่ scrape หลัง login และไม่เก็บ PII

## 4. บริบทไทยที่ต้องจำ

1. **LINE คือช่องทางหลักของ SME** ไม่ใช่อีเมล → signal `LINE_OA_PRESENT` สำคัญกว่าอีเมล
2. **Facebook group และ marketplace** เป็นที่อยู่ของลูกค้า → discovery ควรเริ่มจากตรงนั้น
3. **ปี พ.ศ.** ในโพสต์/เว็บ → ต้องแปลงก่อนเทียบวันที่ (2569 = 2026)
4. **ฤดูกาล** 11.11 / 12.12 / สงกรานต์ / ปีใหม่ → ตั้ง `SEASONAL_PEAK` ก่อน ไม่ใช่หลัง
5. **ร้านเล็กมักไม่มีเว็บ** → `SOCIAL_ONLY` เป็นสัญญาณพบบ่อย ไม่ใช่สัญญาณไม่ดี
6. **รีวิว** เป็นทั้งสัญญาณโอกาสและสัญญาณปัญหา → แยก `REVIEW_STRONG` / `REVIEW_WEAK`

## 5. วิธีใช้กับ fit score (แนวคิดเท่านั้น ยังไม่ implement)

แบบ Sellbird ถ่วงน้ำหนักได้:

| องค์ประกอบ | น้ำหนักเสนอ | เหตุผลในตลาดไทย |
|:--|:--:|:--|
| มีช่องทางขายอยู่ (LINE/marketplace) | 30 | ยิ่งมีช่อง ยิ่งสร้างคอนเทนต์ได้ทันที |
| สัญญาณ painful (ไม่มีจอง, เพจเก่า, รีวิวต่ำ) | 30 | ปัญหาชัด = คุณค่าชัด |
| เข้าถึงได้ (Owner/ข้อความสาธารณะ) | 25 | ไม่มีทางติดต่อ = ไม่ใช่ prospect |
| กำลังลงทุน (ads, hiring) | 15 | มีงบอยู่แล้ว |

## 6. สิ่งที่ห้ามทำ

- ❌ scrape หลัง login / LinkedIn automation / เดาอีเมล
- ❌ เก็บข้อมูลส่วนบุคคลเกินจำเป็น หรือส่งต่อบุคคลที่สาม
- ❌ ยืนยัน signal แทน Owner (`confirmed` เป็นการแก้ของ Owner/CMO)
- ❌ ส่งข้อความอัตโนมัติ

## 7. ขั้นต่อไป

1. Owner/CMO ตรวจ catalog นี้ แล้วแก้ `sales/signals.json` (`confirmed`)
2. เพิ่ม observation จริงช่วง pilot (D2C) → `value_text` / `observed_at` / `source_url`
3. เมื่อมีข้อมูลพอ → ทำ fit score ตาม §5 พร้อม test

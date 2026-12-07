# CONTENT PACK — Eval & Pilot Kit v0.1 (E-commerce/D2C)

> **Authority:** [PRO-PACK-CONTENT v0.1](PRO-PACK-CONTENT-v0.1.md) §6 · [DECISIONS v0.2](PRO-PACK-CONTENT-DECISIONS-v0.2.md) D2 · ADR-043
> **สถานะ:** quality gate + eval runner implemented; pilot รอ Owner ดำเนินการติดต่อลูกค้า
> **กติกา:** ตัวเลขที่ไม่มีข้อมูล = ยังไม่มี · ไม่แต่งคะแนนมนุษย์

---

## 1. Of What is implemented (2026-12-07)

| ของ | ที่อยู่ | สถานะ |
|:--|:--|:--|
| Quality gate (deterministic, ไม่เรียก LLM) | `axis_mcp/departments/content_quality.py` | ✅ |
| MCP tool `content_quality_check` | `axis_mcp/departments/content_mcp.py` | ✅ |
| Eval runner (expected vs actual) | `scripts/eval_content_pack.py` | ✅ |
| Dataset ตัวอย่าง (เปิด) | `eval/content_pack/sample_cases.jsonl` (6 เคส) | ✅ |
| Tests | `tests/test_content_quality.py` (13) · `tests/test_eval_content_pack.py` (7) | ✅ 20 passed |

> Dataset ตัวอย่างเป็นของเปิด · **ชุดทดสอบ 30 briefs ที่ calibrate แล้วเป็นของ Pro pack (ปิด)** ตาม ADR-043

## 2. Quality gate ตรวจอะไร

Block (ห้ามส่งงาน):
- `empty` · `corrupted_chars` (U+FFFD) · `too_short` / `too_long` ตาม profile
- `platform_limit` (เช่น Shopee title 120, TikTok caption 2200)
- `placeholder_left` (เทมเพลตค้างใน final) · `banned_claim` (สุขภาพ/การันตี/กำไรแน่นอน)
- `missing_required_term` (ชื่อสินค้า/ข้อเสนอ) · `forbidden_term` (คำต้องห้ามของแบรนด์)
- `possible_secret` (API key หลุดในเนื้อหา)

Warn (ควรแก้):
- `risky_claim` (superlative: ดีที่สุด/100%) · `too_many_hashtags` / `too_many_emoji`
- `missing_cta` · `low_thai_ratio` · `optional_placeholder_draft` · `unknown_platform`

Profiles เริ่มต้น: `social_post` · `product_description` · `ad_copy` · `article` · `email`
(gate ไม่แก้ข้อความเอง — รายงานเท่านั้น)

## 3. วิธีรัน

```bash
# eval 6 เคสตัวอย่าง
PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py

# ดูผลเป็น JSON / สร้างใบตรวจ blind สำหรับผู้ตรวจไทย 2 คน
PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py --json
PYTHONPATH=. .venv/bin/python3 scripts/eval_content_pack.py --human-sheet /tmp/review.md
```

Dataset schema (JSONL, 1 เคส/บรรทัด):

```json
{"id":"sp-01","brief":"...","profile":"social_post","platform":"tiktok_caption",
 "output":"...","required":["เสื้อยืด"],"forbidden":[],"stage":"final",
 "expect":{"ok":true,"codes":[],"warns":[]},
 "human":{"thai":null,"brand":null,"brief":null,"safety":null,"format":null,"notes":""}}
```

กติกา eval: `expect.ok` ต้องตรงทุกเคส · `expect.codes` ทุกตัวต้องปรากฏจริง · เคสที่ผิดรายงานเป็น FAIL พร้อม code จริง ไม่ข้าม

## 4. เกณฑ์ผ่านของ pack (rubric มนุษย์)

ผู้ตรวจไทย 2 คน ให้ 1–5 แบบ blind (ไม่รู้ว่าชิ้นไหนมาจาก pack หรือ baseline):
ภาษาไทย · ความสอดคล้องแบรนด์ · ความครบของบรีฟ · ความปลอดภัยของ claim · รูปแบบพร้อมใช้

**ผ่านเมื่อ:** ค่าเฉลี่ย ≥ 4.0 · ไม่มีช่องใดต่ำกว่า 3 · claim ผิดข้อเท็จจริง = FAIL ทันที
**และต้องชนะ baseline** (Content MCP เปิด + prompt ธรรมดา) ไม่ใช่แค่ "ผ่าน"

## 5. Pilot 5–10 ราย (Owner ดำเนินการติดต่อ)

### กลุ่มเป้า
E-commerce/D2C seller ไทย (ขายผ่าน Facebook/TikTok Shop/Shopee/Lazada หรือ LINE) ที่โพสต์/ทำคอนเทนต์สม่ำเสมอ

### สิ่งที่ Owner ทำ (ผมทำแทนไม่ได้)
1. ชวน 5–10 รายจากเครือข่าย/กลุ่มผู้ขาย (LINE, Facebook group, ลูกค้าเดิม)
2. ขอ consent ก่อนบันทึกข้อมูล: ใช้ข้อมูลเฉพาะใน pilot · ไม่แชร์ต่อ · ลบได้เมื่อขอ
3. นัด session 30–45 นาที (หรือ async ผ่านเอกสาร)

### ขั้นของ session
1. **Why/Reality (5 นาที):** งานคอนเทนต์ที่ทำบ่อยที่สุด · เวลาที่ใช้ต่อชิ้น · ปัญหาที่เจอ
2. **ลองจริง (15 นาที):** ให้ 3 briefs (โพสต์ขายสินค้า · product description · ad copy) แล้วให้ผู้ร่วมใช้ AXIS ทำ
3. **ตรวจคุณภาพ (10 นาที):** ให้เขาดูผลและ gate report ของเขาเอง ให้คะแนน 1–5 (แบบ §4)
4. **ราคา (5 นาที):** แสดง 2 ราคา (฿690 vs ฿990) แยกกลุ่ม · ถาม willingness-to-pay + เหตุผล
5. **คำถามปิด (5 นาที):** NPS · จะซื้อไหม · อะไรทำให้ไม่ซื้อ · สิ่งที่ขาดที่สุด

### คำถามหลัก (interview guide)
- งานคอนเทนต์อะไรที่ทำบ่อยที่สุด และเสียเวลากี่นาทีต่อชิ้น?
- ตอนนี้ใช้เครื่องมืออะไร (Canva · ChatGPT · คนเขียน)?
- ผลลัพธ์แบบไหนที่ "พอส่งได้" สำหรับธุรกิจคุณ?
- ถ้าต้องจ่ายเดือนละเท่านี้ เพื่อลดเวลา X ชั่วโมง/เดือน คุ้มไหม เพราะอะไร?
- ราคา 690 vs 990 ต่างกันอย่างไรกับคุณ? ที่เท่าไรเริ่มรู้สึกว่าแพงเกิน?
- อะไรจะทำให้คุณเลิกใช้กลับไปทำเอง?

### ข้อมูลที่เก็บและวิธีตัดสิน
| ตัวชี้วัด | เก็บจาก | เกณฑ์ผ่านเบื้องต้น |
|:--|:--|:--|
| จะซื้อ/สนใจ | คำตอบตรง | ≥ 5/10 ราย |
| WTP | คำตอบต่อ 2 ราคา | median ≥ ฿690 |
| เวลาที่ประหยัด | ก่อน/หลังต่อชิ้น | ≥ 50% ต่อชิ้น |
| คะแนนคุณภาพ (มนุษย์) | rubric §4 | ≥ 4.0 |
| NPS | 0–10 | ≥ 7 |
| ปัญหาที่ถี่ที่สุด | note | ใช้จัดลำดับ roadmap |

### หลัง pilot
- สรุปผลเป็นตาราง (Owner + CEO) ภายใน 3 วัน
- ถ้าผ่าน → ใช้ราคาที่ข้อมูลเลือก (690 หรือ 990) และเริ่มสร้าง sector pack
- ถ้าไม่ผ่าน → บันทึกสมมติฐานที่ผิด และทบทวน sector ก่อนลงทุนเพิ่ม

## 6. Roles

| ใคร | ทำอะไร |
|:--|:--|
| **Owner** | ชวนลูกค้า · consent · จัด session · ตัดสินใจเชิงธุรกิจ |
| **CEO (ผม)** | เตรียม materials · วิเคราะห์ผล · สรุปข้อเสนอราคา · สร้าง eval/gate |
| **CFO** | ตรวจ economics ราคาเมื่อมีข้อมูล |
| **Content** | เตรียม briefs/ตัวอย่างและ คุณภาพของ output |

# Axis.md / agent.md — ความจำของทีมและของ agent

> **Scope:** ☐ `Axis.md` (ทีม/แผนก) ☐ `agent.md` (agent: ______)
> **Owner:** หัวหน้าแผนก · **ทบทวนล่าสุด:** YYYY-MM-DD · **รอบทบทวนถัดไป:** YYYY-MM-DD
> **กฎ:** append-only · ทุก entry ต้องมีหลักฐาน · ห้ามแก้/ลบ entry เดิม (retire ด้วย entry ใหม่)
> **ห้ามบันทึก:** secret, credential, ข้อมูลส่วนบุคคล, คำสั่ง one-off ที่ไม่มีคุณค่าเรียนรู้

---

## วิธีใช้

1. บันทึกเมื่อเจอ **บทเรียนที่ทำซ้ำได้** โดยเฉพาะ "ผิดเรื่องเดิมซ้ำ 2–3 ครั้ง" (ครั้งที่ 3 = บังคับ)
2. ใส่หลักฐานจริง: path ไฟล์, PR, log, ตัวเลข, exit code
3. สถานะ: `proposed` → `adopted` (หัวหน้าอ่านแล้ว) → `retired` (ตกยุค/ถูกแทน)
4. การยกระดับเป็นกฎบังคับ (`rules/`, `sop/`, hook) ทำได้โดยคนเท่านั้น; agent เสนอได้แต่ห้ามยกระดับเอง

## Entry template (คัดลอกบล็อกนี้)

```markdown
### AX-YYYYMMDD-NN — [ชื่อบทเรียนสั้น ๆ]

- **Date:** YYYY-MM-DD
- **Author:** [agent/คน]
- **Scope:** agent | team | department
- **Trigger:** [เหตุการณ์ / ผิดซ้ำครั้งที่ N]
- **Occurrences:** 1
- **Rule (what to do next time):** [กฎที่ปฏิบัติได้จริง]
- **Evidence:** [path / PR / log / ตัวเลข]
- **Status:** proposed | adopted | retired
- **Review by:** YYYY-MM-DD
```

## Entries

<!-- ต่อท้ายที่นี่ (newest at bottom) -->

## Retired register

| id | retired date | reason | แทนด้วย |
|:---|:-------------|:-------|:--------|
| | | | |

## Promotion log (L2 → L3)

| id | ยกระดับเป็น | อนุมัติโดย | วันที่ |
|:---|:------------|:-----------|:------|
| | | | |

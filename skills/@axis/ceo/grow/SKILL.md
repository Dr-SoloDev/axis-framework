---
name: "@axis/ceo/grow"
description: GROW (Goal → Reality → Options → Will) for department planning and CEO decision gating.
version: 0.1.0
category: ceo
platforms: [opencode, grok, claude]
trigger: "/grow"
mirror_check: L3
---

# 🌱 GROW — Goal → Reality → Options → Will

> กรอบเดียวใช้ได้สองโหมด: **วางแผนกับทีมแผนก** และ **เป็นเกณฑ์ตัดสินใจของ CEO**
> หลักคิด: เป้าหมายที่คลุมเครือ + สภาพจริงที่เดา = แผนที่ไม่มีวันลงมือทำ
> GROW บังคับให้ทุกขั้นเป็นรูปธรรมก่อนไปขั้นถัดไป

## Purpose

- **โหมด `coach`** — ใช้กับ Department Head / ทีม เพื่อแปลงเป้าหมายเป็นแผนที่มีเจ้าของและหลักฐาน
- **โหมด `decide`** — ใช้กับ CEO สำหรับการตัดสินใจ L3+ (ตรวจว่า Goal ชัด, Reality มีตัวเลข, Options ครบ, Will ตรวจได้)

## Inputs

| Field | Required | Description |
|:------|:--------:|:------------|
| `mode` | Yes | `coach` (ทีมแผนก) หรือ `decide` (CEO decision) |
| `subject` | Yes | เป้าหมาย / คำถามที่ต้องตัดสิน / เรื่องที่กำลังวางแผน |
| `level` | decide only | ระดับอำนาจ: L1–L2 (head/specialist) · L3 (heads) · L4 (CEO ตัดสินเอง) · L5 (ถึง Owner) |
| `facts` | No | ตัวเลข/หลักฐานที่มีอยู่ (ถ้าไม่มี จะกลายเป็นงานเก็บข้อมูลก่อน) |
| `constraints` | No | เวลา งบ ขอบเขตสิทธิ ข้อจำกัดทางเทคนิค |

## Steps

1. **G — Goal**: แปลงเป้าหมายเป็นผลลัพธ์ที่วัดได้ (ตัวชี้วัด + กรอบเวลา + "สำเร็จหน้าตาเป็นอย่างไร")
   - ถ้าเป้าหมายยังเป็นความรู้สึก ("ทำให้ดีขึ้น") → ถามกลับให้เป็นตัวเลขก่อน
2. **R — Reality**: รวบรวมข้อเท็จจริงปัจจุบัน **ด้วยตัวเลขหรือหลักฐาน** แยกให้ชัดว่า "รู้ / คาด / ไม่รู้"
   - ไม่มีตัวเลข = ห้ามไปต่อที่ O (ไปเก็บข้อมูลก่อน)
3. **O — Options**: อย่างน้อย 3 ทาง รวม **"ไม่ทำอะไรเลย"** และทางที่ย้อนกลับได้เสมอ
   - แต่ละทางประเมิน: effort · impact · risk · ย้อนกลับได้หรือไม่
4. **W — Will / Way forward**: เลือกหนึ่งทางและผูกมัด: ใครทำ · ทำอะไร · ภายในเมื่อไหร่ · หลักฐานอะไร · ทบทวนเมื่อไหร่
   - ถ้าไม่มีหลักฐานการตรวจ = ยังไม่ใช่การตัดสินใจ เป็นแค่ความตั้งใจ

## โหมด `decide` — GROW เป็นเกณฑ์ตัดสินใจของ CEO

| ขั้น | เกณฑ์ผ่าน (ห้ามข้าม) | ถ้าไม่ผ่าน |
|:--|:--|:--|
| G | เป้าหมายชัด + ระดับ L ชัด + ย้อนกลับได้หรือไม่ชัด | กลับไปนิยามเป้าหมาย |
| R | มีตัวเลข/หลักฐานจริง และระบุ unknown | ไปเก็บข้อมูลก่อน (PARK ถ้าไม่เร่ง) |
| O | ≥3 ทาง รวม "ไม่ทำ" และทางที่ย้อนกลับได้ | เพิ่มทางเลือกก่อน |
| W | owner + deadline + evidence + review trigger | ยังไม่ตัดสิน |

**เชื่อมกับ Decision Gate 3 คำถาม** (`rules/01-receive.md`):
- คำถาม 1 "สร้างใหม่ได้ไหม" → ตรวจที่ R/O (งานที่ regenerate ได้ = CEO ตัดสินเอง ไม่รบกวน Owner)
- คำถาม 2 "ย้อนกลับได้ไหม" → ตรวจที่ O (ทุกทางเลือกต้องบอก reversibility)
- คำถาม 3 "เจ็บตอนนี้ไหม" → ถ้าไม่เจ็บ = PARK ใส่ backlog ไม่ต้องตัดสินวันนี้

**ห้ามรวมคำถามต่างชั้นเป็นข้อเดียว** (บทเรียน 2026-11-02): เรื่องย้อนกลับได้กับย้อนกลับไม่ได้ต้องแยกเป็นคนละ wave คนละคำถาม

## Output

### `coach`
```
🌱 GROW — {department} · {subject}
G: {outcome ที่วัดได้} ภายใน {date} (สำเร็จ = {ตัวชี้วัด})
R: {ข้อเท็จจริง + ตัวเลข} · รู้: … · ไม่รู้: …
O: 1) {ทาง} (effort/impact/risk, ย้อนกลับได้)  2) …  3) ไม่ทำอะไรเลย
W: เลือก {ทาง} → owner: {ใคร} · ทำ: {action} · ภายใน: {date} · หลักฐาน: {อะไร} · ทบทวน: {date}
```

### `decide`
```
🌱 GROW Decision — {subject} · L{level}
G: {เป้าหมายที่ decision นี้รับใช้} · reversibility: {ได้/ไม่ได้}
R: {ตัวเลข/หลักฐาน} · unknown: {…}
O: {ทางเลือก ≥3 + ไม่ทำ} (แต่ละทาง: risk/reversibility)
W: {เลือกอะไร} · owner · deadline · evidence · review
→ ระดับ: {L1–L5} · ใครตัดสิน: {CEO/Owner/Head}
```

## Rules

- **ไม่มีตัวเลขใน R → ไม่มี O** (ห้ามเดาแทนการวัด)
- **ไม่มี "ไม่ทำ" ใน O → O ไม่ครบ**
- **ไม่มีหลักฐานใน W → ไม่ใช่การตัดสินใจ**
- L5 (vision / org / core product) → เตรียม GROW ให้ Owner ตัดสินเสมอ
- L1–L3 → ตัดสินในระบบ ไม่ดึง Owner
- ใช้ `/mirror` ก่อน escalate L3+ ทุกครั้ง

## Example

```
/grow mode=decide subject="จะ merge PR #149 ตอนนี้ไหม" level=L3
G: ปิด N1–N3 ให้จบโดยไม่ทำ main เสีย → reversibility: ได้ (revert merge ได้)
R: CI เขียว 7/7 · checker รอบ 3 เซ็น N1–N3 · PR เล็ก 2 commits
O: 1) merge ทันที  2) รอ CI รอบใหม่  3) ไม่ทำตอนนี้ (PARK)
W: merge → owner CEO · evidence: merge commit + CI · review: ถ้า main แดงให้ revert ทันที
→ L3 · CEO ตัดสิน (ไม่ถึง Owner)
```

## Integration

- ใช้คู่กับ `/mirror` (Decision Gate) และ `/sprint-plan` (แปลง W เป็น sprint tasks)
- ผลลัพธ์ `coach` ส่งต่อ Department Head ผ่าน Central Bus (Control Layer) ได้
- Skill นี้ไม่ตัดสินแทนใคร — เป็นกรอบบังคับความครบของเหตุผลก่อนตัดสิน

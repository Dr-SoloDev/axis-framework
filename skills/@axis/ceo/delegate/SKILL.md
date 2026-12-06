---
name: "@axis/ceo/delegate"
description: Golden Circle delegation brief (Why → What → How → What) for a Head assigning work to a subordinate.
version: 0.1.0
category: ceo
platforms: [opencode, grok, claude]
trigger: "/delegate"
mirror_check: L3
---

# 🎯 Delegate — วงกลมทองคำสำหรับการมอบหมายงาน

> Sinek: **Why → How → What** สร้างแรงบันดาลใจ
> การมอบงานต้อง **ประกาศ What (เส้นชัย) ก่อนลงมือ** ไม่ใช่แค่ตอนรายงาน
> เพราะ agent ไม่มี tacit context: Why คือตัวตัดสินตอนคำสั่งไม่ครบ, What ที่ประกาศก่อนคือตัวกันงานจบแบบไม่มีหลักฐาน

## Purpose

ให้ Department Head แปลงเป้าหมายเป็น brief ที่ลูกน้อง (specialist/agent) ลงมือทำได้ จบได้ และตรวจได้
โดยไม่ต้อง micro-manage และไม่ปล่อยให้เดาทิศ

## Inputs

| Field | Required | Description |
|:------|:--------:|:------------|
| `to` | Yes | ผู้รับงาน (agent/แผนก เช่น `@content-creator-sek`) |
| `goal` | Yes | เป้าหมายธุรกิจ 1–2 ประโยค |
| `level` | No | ระดับอำนาจ L1–L5 (default L2 — specialist ลงมือ) |
| `inputs` | No | path ของข้อมูล/artifact ที่มีอยู่ |
| `constraints` | No | เวลา งบ สิทธิ ข้อจำกัดทางเทคนิค |
| `checker` | No | ผู้ตรวจ (ต้องไม่ใช่ผู้ทำ) |

## Steps

1. **Why** — เขียนเป้าหมาย + ทำไมต้องตอนนี้ + รับใช้ decision อะไร + trade-off ที่ต้องรักษา
2. **What (ประกาศก่อน)** — ระบุ artifact ที่ต้องส่ง, เกณฑ์ผ่านที่ตรวจได้, และ "อะไรไม่นับว่าสำเร็จ"
3. **How** — กำหนด scope, เครื่องมือ/MCP, input, ข้อจำกัด, สัญญาณ "หยุดและถาม", ผู้ตรวจ
4. **ส่ง** ผ่าน Control Layer (Head-to-Head) หรือ handoff JSON (`rules/01-receive.md` §4)
5. **What (รับกลับ)** — ตรวจหลักฐาน (exit code · path · sha256 · checker verdict) ก่อนปิดงาน

## Template (คัดลอกใช้)

```
[WHY]
- เป้าหมาย:
- ทำไมต้องตอนนี้ / รับใช้ decision อะไร:
- Trade-off ที่ต้องรักษา:

[WHAT = เส้นชัย (ประกาศก่อนลงมือ)]
- ต้องส่ง: artifact path + sha256 + evidence
- ผ่านเมื่อ:
- ไม่นับว่าสำเร็จถ้า: ไม่มีไฟล์ / ไม่มี exit code / checker ไม่ผ่าน

[HOW]
- Scope: ทำ ... · ห้ามแตะ ...
- เครื่องมือ/MCP ที่ใช้ได้:
- Input: (path)
- ข้อจำกัด: เวลา / งบ / สิทธิ
- หยุดและถามเมื่อ:
- ผู้ตรวจ: (ไม่ใช่ผู้ทำ)

[WHAT = ส่งมอบจริง]
- เสร็จ:
- หลักฐาน: exit code · path · checker verdict
- ค้าง / ไม่ได้ทำเพราะ:
```

## Checklist (ติ๊กก่อนส่ง)

- [ ] Why มองเห็นได้ว่า "ทำไมต้องทำ" ไม่ใช่แค่ "ทำอะไร"
- [ ] What มี artifact + เกณฑ์ผ่านที่วัดได้ + สิ่งที่ไม่นับ
- [ ] How ระบุ scope และ "ห้ามแตะ" ชัด
- [ ] ระบุ input path จริง (ไม่ใช่ "ดูใน repo")
- [ ] มีข้อจำกัด เวลา/งบ/สิทธิ
- [ ] มี "หยุดและถามเมื่อ" (สัญญาณจริง ไม่ใช่ "ถ้าสงสัย")
- [ ] ผู้ตรวจ ≠ ผู้ทำ
- [ ] L5 ไม่ได้ถูกมอบให้ลูกน้อง (Owner เท่านั้น)

## กับดัก

| กับดัก | อาการ | แก้ |
|:--|:--|:--|
| มีแต่ What | "ทำคลิปมา" → เดาทิศ | เติม Why + เส้นชัย |
| How ละเอียดเกิน | ไม่คิด แค่ทำตาม | How = ขอบเขต ไม่ใช่สคริปต์ |
| Why ยาว ไม่มีเส้นชัย | วนไม่จบ | What ต้องวัดได้ |
| ไม่มี "หยุด-ถาม" | เดาตอนข้อมูลขัด | ระบุสัญญาณ + escalate L5 เท่านั้น |
| ตรวจเอง | เขียวแต่ไม่มีของ | maker ≠ checker |

## Example

```
[WHY] ประกาศ Rung 1 ให้ Owner เห็นของจริงก่อนตัดสินลงทุนเพิ่ม; รักษาความเร็วมากกว่าความเนี้ยบ
[WHAT] mp4 1080×1920 90 วิ + gate report + sha256; ผ่านเมื่อ ffprobe ตรงสเปกและไม่มี FAIL ที่ไม่มีเหตุผล
       ไม่นับ: ไฟล์ที่ไม่มี sha256 หรือ gate ที่ยังไม่รัน
[HOW]  Content MCP เท่านั้น · งบ ≤ 2 credits · หยุดถ้า vendor ล้มแล้วรายงาน (ห้ามเปลี่ยน vendor เอง)
       ผู้ตรวจ: media editor
[WHAT] ส่งมอบ: path + sha256 + gate report (หรือ blocked พร้อมหลักฐาน)
```

## Integration

- `/grow` — ก่อน delegate: G/R ให้ Why มีข้อมูลจริง (W ของ GROW = brief นี้)
- `/pdca` — หลัง delegate: วัดผลว่า brief นี้ได้งานจริงหรือไม่
- `rules/01-receive.md` §4 — handoff JSON สำหรับข้ามแผนก
- `sop/` + `bus/evidence/` — หลักฐานของงานที่มอบหมาย

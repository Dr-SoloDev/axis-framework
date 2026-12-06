---
name: "@axis/ceo/delegate"
description: Delegation brief for a Head assigning work to a subordinate — Golden Circle plus the 5W2H fields agents get wrong (Where, How much, Who decides).
version: 0.2.0
category: ceo
platforms: [opencode, grok, claude]
trigger: "/delegate"
mirror_check: L3
---

# 🎯 Delegate — วงกลมทองคำ + 5W2H สำหรับการมอบหมายงาน

> Sinek: **Why → How → What** สร้างแรงบันดาลใจ
> การมอบงานต้อง **ประกาศ What (เส้นชัย) ก่อนลงมือ** ไม่ใช่แค่ตอนรายงาน
> เพราะ agent ไม่มี tacit context: Why คือตัวตัดสินตอนคำสั่งไม่ครบ, What ที่ประกาศก่อนคือตัวกันงานจบแบบไม่มีหลักฐาน
>
> 5W2H เติม 3 ช่องที่ brief ของ agent มักขาด: **Where** (ที่ไหนคือที่จริง) · **How much** (งบ/เพดาน) · **Who decides** (ใครชี้ขาด L ไหน)

## Purpose

ให้ Department Head แปลงเป้าหมายเป็น brief ที่ลูกน้อง (specialist/agent) ลงมือทำได้ จบได้ และตรวจได้
โดยไม่ต้อง micro-manage และไม่ปล่อยให้เดาทิศ

## Inputs

| Field | Required | Description |
|:------|:--------:|:------------|
| `to` | Yes | ผู้รับงาน (agent/แผนก เช่น `@content-creator-sek`) |
| `goal` | Yes | เป้าหมายธุรกิจ 1–2 ประโยค |
| `level` | No | ระดับอำนาจ L1–L5 (default L2 — specialist ลงมือ) |
| `where` | No | repo/worktree/data root/busd instance ที่งานนี้ต้องใช้ |
| `inputs` | No | path ของข้อมูล/artifact ที่มีอยู่ |
| `constraints` | No | เวลา งบ สิทธิ ข้อจำกัดทางเทคนิค (How much) |
| `checker` | No | ผู้ตรวจ (ต้องไม่ใช่ผู้ทำ) |

## Steps

1. **Why** — เขียนเป้าหมาย + ทำไมต้องตอนนี้ + รับใช้ decision อะไร + trade-off ที่ต้องรักษา
2. **What (ประกาศก่อน)** — ระบุ artifact ที่ต้องส่ง, เกณฑ์ผ่านที่ตรวจได้, และ "อะไรไม่นับว่าสำเร็จ"
3. **Where** — ระบุ repo/worktree, data root, service/instance และแหล่ง credential (ห้ามพิมพ์ key)
4. **How** — กำหนด scope, เครื่องมือ/MCP, input, สัญญาณ "หยุดและถาม", ผู้ตรวจ
5. **How much** — งบเงิน/credits, จำนวนรอบ/เพดานเวลา, สิ่งที่ห้ามใช้เกิน
6. **Who decides** — owner (ผู้ทำ), checker (ผู้ตรวจ), L-level (L1–L3 ตัดสินในระบบ · L4 CEO · L5 Owner)
7. **ส่ง** ผ่าน Control Layer (Head-to-Head) หรือ handoff JSON (`rules/01-receive.md` §4)
8. **What (รับกลับ)** — ตรวจหลักฐาน (exit code · path · sha256 · checker verdict) ก่อนปิดงาน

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

[WHERE]
- Repo / worktree / branch:
- Data root / workspace (SOLOCORP_DATA_DIR หรือ SOLOCORP_WORKSPACE):
- Service / instance + แหล่ง credential: (ห้ามพิมพ์ค่าจริง)

[HOW]
- Scope: ทำ ... · ห้ามแตะ ...
- เครื่องมือ/MCP ที่ใช้ได้:
- Input: (path)
- หยุดและถามเมื่อ:
- ผู้ตรวจ: (ไม่ใช่ผู้ทำ)

[HOW MUCH]
- งบ / credits:
- เพดานเวลา / จำนวนรอบ:

[WHO DECIDES]
- Owner (ผู้ทำ): · Checker (ผู้ตรวจ): · ระดับ: L1–L5 (L5 → Owner เท่านั้น)

[WHAT = ส่งมอบจริง]
- เสร็จ:
- หลักฐาน: exit code · path · checker verdict
- ค้าง / ไม่ได้ทำเพราะ:
```

## Checklist (ติ๊กก่อนส่ง)

- [ ] Why มองเห็นได้ว่า "ทำไมต้องทำ" ไม่ใช่แค่ "ทำอะไร"
- [ ] What มี artifact + เกณฑ์ผ่านที่วัดได้ + สิ่งที่นับไม่สำเร็จ
- [ ] How ระบุ scope และ "ห้ามแตะ" ชัด
- [ ] **Where ระบุ repo/worktree/data root/instance** (ไม่ปล่อยให้ auto-detect เอง)
- [ ] **How much มีงบ/credits/เพดานเวลา**
- [ ] **Who decides ระบุ owner · checker · L-level** และ L5 ไม่ได้ตกมาที่ลูกน้อง
- [ ] ระบุ input path จริง (ไม่ใช่ "ดูใน repo")
- [ ] มี "หยุดและถามเมื่อ" (สัญญาณจริง ไม่ใช่ "ถ้าสงสัย")
- [ ] ผู้ตรวจ ≠ ผู้ทำ

## กับดัก

| กับดัก | อาการ | แก้ |
|:--|:--|:--|
| มีแต่ What | "ทำคลิปมา" → เดาทิศ | เติม Why + เส้นชัย |
| How ละเอียดเกิน | ไม่คิด แค่ทำตาม | How = ขอบเขต ไม่ใช่สคริปต์ |
| Why ยาว ไม่มีเส้นชัย | วนไม่จบ | What ต้องวัดได้ |
| ไม่ระบุ Where | รันผิด checkout/worktree/key → ไปเขียนข้อมูลผิดที่ | ระบุ repo/data root/instance ชัด |
| ไม่มี How much | ใช้ credits จนชนเพดานกลางงาน | ใส่เพดาน + หยุดเมื่อถึง |
| Who กำกวม | ไม่รู้ว่าใครเซ็น ใครตรวจ | owner · checker · L-level |
| ไม่มี "หยุด-ถาม" | เดาตอนข้อมูลขัด | ระบุสัญญาณ + escalate L5 เท่านั้น |
| ตรวจเอง | เขียวแต่ไม่มีของ | maker ≠ checker |

## Example

```
[WHY] ประกาศ Rung 1 ให้ Owner เห็นของจริงก่อนตัดสินลงทุนเพิ่ม; รักษาความเร็วมากกว่าความเนี้ยบ
[WHAT] mp4 1080×1920 90 วิ + gate report + sha256; ผ่านเมื่อ ffprobe ตรงสเปกและไม่มี FAIL ที่ไม่มีเหตุผล
       นับไม่สำเร็จ: ไฟล์ที่ไม่มี sha256 หรือ gate ที่ยังไม่รัน
[WHERE] repo: Lab-solocorp-os2.4 (main) · data root: ~/.local/share/solocorp · Content MCP instance นี้
[HOW] Content MCP เท่านั้น · หยุดถ้า vendor ล้มแล้วรายงาน (ห้ามเปลี่ยน vendor เอง)
[How much] ≤ 2 credits · ≤ 15 นาที
[WHO] owner: @content-creator-sek · checker: media editor · L2
[WHAT] ส่งมอบ: path + sha256 + gate report (หรือ blocked พร้อมหลักฐาน)
```

## Integration

- `/grow` — ก่อน delegate: G/R ให้ Why มีข้อมูลจริง (W ของ GROW = brief นี้)
- `/pdca` — หลัง delegate: วัดผลว่า brief นี้ได้งานจริงหรือไม่
- `rules/01-receive.md` §4 — handoff JSON สำหรับข้ามแผนก
- `rules/02-work.md` §3 — PREP สำหรับข้อความสั้น, §4 framework toolkit
- `sop/` + `bus/evidence/` — หลักฐานของงานที่มอบหมาย

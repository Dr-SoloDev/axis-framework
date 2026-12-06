---
name: "@axis/ceo/pdca"
description: PDCA-E for an AI organization — Plan, Do, Check with evidence, Act by codifying into the repo.
version: 0.1.0
category: ceo
platforms: [opencode, grok, claude]
trigger: "/pdca"
mirror_check: L3
---

# ♻️ PDCA-E — PDCA ยกเครื่องสำหรับองค์กร AI

> วงจรเดิม: Plan → Do → Check → Act
> วงจรที่ใช้กับ AI ได้จริง: **Plan → Do → Check (Evidence) → Act (Evolve)**
> "E" หมายถึงหลักฐานทุกขั้น และ "Act" ต้องจบที่ระบบ ไม่ใช่ที่ความจำของโมเดล

## ทำไม PDCA เดิมไม่พอ

| ปัญหาของ PDCA ฉบับมนุษย์ | ในองค์กร AI มันร้ายกว่าเพราะ | PDCA-E แก้ด้วย |
|:--|:--|:--|
| Check เชื่อคำรายงานของคน | agent อาจ "รายงานเสร็จ" โดยไม่มีงานจริง (incident 05 ส.ค. 2569) | **Check = หลักฐาน**: exit code · artifact sha256 · replay |
| คนทำตรวจเอง | ไม่มี ego ก็ยังมี bias จาก prompt เดียวกัน | **maker ≠ checker** ทุกด่าน |
| บทเรียนจบที่ความจำคน | session ถัดไป agent จำไม่ได้เลย | **Act = เขียนกลับเข้าระบบ** (test · skill · SOP · ADR) |
| ทำอะไรก็ได้ถ้าดูดี | action อาจ irreversible (ลบข้อมูล ส่งเงิน) | ทุก action ต้อง **ย้อนกลับได้** หรือมี approval ชัด |
| Cost ไม่นับ | ทุก turn มี tokens/cost จริง | ต้นทุนเป็นส่วนหนึ่งของผลลัพธ์ |

## Modes

| mode | ใช้เมื่อ | ผลลัพธ์ |
|:--|:--|:--|
| `plan` | เปิดรอบใหม่ | ตัวชี้วัด 1 ตัว + baseline ตัวเลข + target + owner + วันทบทวน |
| `check` | ตรวจรอบ | ตาราง scorecard + หลักฐาน + decision ผ่าน/ไม่ผ่าน |
| `act` | ปิดรอบ | standardize (เขียนเข้าระบบ) หรือ root cause + แผนรอบถัดไป |
| `cycle` | ทำครบรอบ | รันทั้ง 4 ขั้นและปิดด้วย checkpoint |

## Inputs

| Field | Required | Description |
|:------|:--------:|:------------|
| `mode` | Yes | `plan` · `check` · `act` · `cycle` |
| `department` | Yes | แผนก/ทีมที่วัด (cfo, content-creator, cto, …) |
| `metric` | plan | 1 ตัวชี้วัดจากตาราง 8 มิติ (เลือกได้ 1 ต่อรอบเท่านั้น) |
| `baseline` | plan | ตัวเลขจริงตอนนี้ (จาก scorecard ไม่ใช่ความจำ) |
| `target` | plan | ค่าเป้าหมาย + เส้นชัยที่ตรวจได้ |
| `evidence` | check | path ของ task record / evidence / PR / log ที่จะตรวจ |
| `root_cause` | act | สาเหตุจริงเมื่อไม่ผ่าน (ไม่ใช่ "คนไม่ขยัน") |

## 8 มิติที่วัด (มีข้อมูลอยู่แล้วในระบบ)

| มิติ | ตัวชี้วัด | แหล่ง | แดงเมื่อ |
|:--|:--|:--|:--|
| ได้งานจริง | completion rate | task records | < 0.8 |
| ผลงานจริง | artifact rate (completed ที่มีไฟล์+sha256) | task records | < 1.0 |
| ความเร็ว | cycle p50 / p90 | task records (started→completed) | p90 > 180s (เหลือง) / > 600s (แดง) |
| คุณภาพ | checker findings ต่อ delivery | รายงาน checker / PR rounds | > 1 รอบต่อชิ้น |
| เชื่อถือได้ | error code ซ้ำ | task `error.code` | code เดิม ≥ 3 ครั้ง |
| ต้นทุน | cost ต่อ task ที่สำเร็จ | token ledger | สูงขึ้นโดยผลไม่ดีขึ้น |
| อัตโนมัติ | escalation ไป Owner | session log | escalate เรื่อง L1–L3 |
| ผ่านด่าน | D-level | `profiles/CERTIFICATION-REGISTRY.md` | D0–D1 แต่รับ execution |

**เครื่องมือ Check:** `python scripts/team-scorecard.py --days 7` (อ่านอย่างเดียว ไม่เดาตัวเลข)

## Steps

1. **P** — เลือก 1 ตัวชี้วัด, เอาค่า baseline จาก scorecard, เขียน target + owner + วันทบทวนลง checkpoint
   (ใช้ `/grow` ได้: G = target, R = baseline)
2. **D** — ลงมือผ่าน Central Bus; ทุกคำสั่งที่พึ่งพาเก็บ exit code (ห้ามกลืน stderr)
3. **C** — รัน scorecard, replay หลักฐาน (`--verify-against` ถ้ามี), ให้ checker อิสระตรวจถ้าจะประกาศ "เสร็จ"
4. **A** —
   - ผ่าน 2 รอบติด → **standardize**: เขียนเป็น test/skill/SOP/ADR (บทเรียนอยู่ต่อได้แม้ session หาย)
   - ไม่ผ่าน → root cause → แก้ → ตั้งรอบใหม่ (2 รอบติดไม่ขยับ = escalate เรื่อง *ออกแบบ* ไม่ใช่เรื่องคน)

## Output

```
♻️ PDCA-E · {department} · {metric} · รอบ {n}
P: baseline {x} → target {y} · owner {ใคร} · ทบทวน {date}
D: {สิ่งที่ทำ} · exit codes: {…}
C: {ค่าที่วัดได้} · หลักฐาน {path} · checker: {ผ่าน/ไม่ผ่าน}
A: {standardize → test/skill/SOP/ADR} หรือ {root cause → แผนรอบถัดไป}
→ สถานะ: 🟢 ผ่าน · 🟡 ก้ำกึ่ง · 🔴 ไม่ผ่าน
```

## Rules

- **ไม่มี ✅ ถ้าไม่มี exit code** (rules §7)
- **1 แผนก · 1 ตัวชี้วัด · 1 รอบ** — ตัวเลขเยอะทำให้ไม่มีใครแก้อะไร
- **ผู้ทำ ≠ ผู้ตรวจ** ทุกครั้งที่ประกาศผล
- **Act ต้องจบที่ repo** ไม่จบที่ "จำไว้แล้ว"
- L5 (vision/org/core product) → เตรียมให้ Owner; L1–L3 → ตัดสินในระบบ
- ใช้ `/mirror` ก่อน escalate L3+ เสมอ

## Integration

- `/grow` — วางแผนในขั้น P (Goal/Reality)
- `scripts/team-scorecard.py` — ขั้น C
- `profiles/CERTIFICATION-REGISTRY.md` + `bus/evidence/` — หลักฐานขั้น C
- `/sprint-plan` — แปลง A เป็น sprint tasks

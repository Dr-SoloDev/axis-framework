# plan.md — [ชื่องาน]

> **Intent:** INT-YYYYMMDD-NN · **Spec version ที่อ้าง:** vX.Y (SHA-256: …)
> **Owner:** Engineering · **Reviewers:** Product (traceability) · CTO (feasibility)
> **Status:** draft | approved | building | done

---

## 1. สรุปแผน

[จะทำอะไร ด้วยวิธีไหน ไม่เกิน 5 บรรทัด]

## 2. ไฟล์ที่ต้องแตะ

| # | ไฟล์ | ทำอะไร | ทำไม (อ้าง AC) | ความเสี่ยง |
|:-:|:-----|:-------|:----------------|:----------|
| 1 | | | | |

## 3. Test plan

### 3.1 เทสต์ที่จะเขียนก่อน (fail ก่อน fix)

| # | เทสต์ | ครอบ AC | คาดว่า fail เพราะ |
|:-:|:------|:--------|:------------------|
| 1 | | | |

### 3.2 เทสต์ที่จะ lock หลังเขียว

- [ ]

### 3.3 เทสต์ที่ห้ามแตะ (locked เดิม)

- [ ]

## 4. Security impact

- Attack surface ที่เปลี่ยน:
- Dependency ใหม่:
- Auth/permission ที่แตะ:
- Secret ที่เกี่ยวข้อง (ไม่มีค่าจริงในเอกสารนี้):

## 5. Migration / Rollback

- Migration:
- Rollback runbook:
- Artifact ที่ติดตั้งซ้ำได้:

## 6. ลำดับงาน (Ordered steps)

1. [ ]
2. [ ]

## 7. ความเสี่ยงในแผน

| # | ความเสี่ยง | ผลกระทบ | ทางลด | เจ้าของ |
|:-:|:-----------|:---------|:------|:--------|
| 1 | | | | |

## 8. Deviation Log (append-only ระหว่าง build)

> ทุกครั้งที่ทำต่างจากแผน ให้บันทึกที่นี่ ถ้า deviation กระทบ spec ต้องหยุดและยกระดับเป็น spec amendment

| date | deviation | reason | อนุมัติโดย |
|:-----|:----------|:-------|:-----------|
| | | | |

## 9. Readiness checklist (G3)

- [ ] ทุก AC มีเทสต์
- [ ] security impact ครบ + CyberSec รับทราบ
- [ ] rollback/migration ระบุ
- [ ] ไฟล์ที่จะแตะอยู่ในขอบเขต spec
- [ ] Product ตรวจ traceability ผ่าน
- [ ] CTO อนุมัติแผน

## 10. Change Log

| version | date | change | by | approval |
|:--------|:-----|:-------|:---|:---------|
| v0.1 | | ฉบับแรก | | |

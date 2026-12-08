# spec.md — [ชื่อ feature/intent]

> **Intent:** INT-YYYYMMDD-NN · **Spec version:** v0.1 · **Status:** draft | flagged | approved
> **Author:** Product (@product-manager) · **Reviewers:** CTO · CyberSec · CEO
> **Approved spec version อ้างใน PR:** (ว่างจนกว่าจะอนุมัติ)

---

## 1. บทสรุป

[สรุปสิ่งที่จะสร้างใน 3–5 บรรทัด]

## 2. เป้าหมาย / ไม่ใช่เป้าหมาย

**เป้าหมาย:**
- [ ]

**ไม่ใช่เป้าหมาย:**
- [ ]

## 3. Acceptance criteria (ทุกข้อต้องทดสอบได้)

| # | Given | When | Then | เทสต์ที่จะพิสูจน์ |
|:-:|:------|:-----|:-----|:------------------|
| AC-1 | | | | |

## 4. Security (บังคับ)

- **Asset ที่ต้องปกป้อง:**
- **Trust boundary / entry point:**
- ** Abuse case ที่ต้องกัน:**
- **Data classification:** public / internal / confidential / secret
- **Secret handling:** (ห้าม hardcode; อ้าง `docs/API-KEY-PROTECTION.md`)
- **ผลการอ่านของ CyberSec:** ☐ ยังไม่อ่าน ☐ ผ่าน ☐ มีข้อท้วง (ระบุ)

## 5. UX / Brand ที่กระทบ

[flow, หน้าจอ, tone, accessibility ที่เกี่ยวข้อง]

## 6. Data / Privacy

[ข้อมูลที่เก็บ ใช้ ส่งต่อ ลบ; อายุการเก็บ; ข้าม privacy gate หรือไม่ (`rules/07-privacy.md`)]

## 7. Dependencies / ข้อจำกัด

| dependency | version/สถานะ | ความเสี่ยง |
|:-----------|:--------------|:-----------|
| | | |

## 8. ธง (Flags) — จุดขัดกันที่ต้องแก้หรือยอมรับ

| # | จุดขัด | ทางเลือก | สถานะ | ผู้อนุมัติ |
|:-:|:-------|:---------|:------|:-----------|
| 🚩1 | | | pending / resolved / accepted / deferred | |

> กฎ: ทุกธงต้องมีสถานะก่อน spec จะถือว่า "พร้อม" (ดู `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §3)

## 9. Test strategy (โครง)

- unit:
- integration:
- security (SAST/secret scan/dependency):
- manual/UI:

## 10. Rollback consideration

[สิ่งที่ต้องถอยกลับได้, migration ที่อาจไม่ reversible]

## 11. Readiness checklist (G2)

- [ ] acceptance criteria ทดสอบได้ครบ
- [ ] security section ครบ + CyberSec อ่านแล้ว
- [ ] data classification ระบุ
- [ ] ทุกธงมีสถานะ + ผู้อนุมัติ
- [ ] version + Change Log ถูกต้อง
- [ ] CTO รับรอง feasibility

## 12. Change Log

| version | date | change | by | approval ref |
|:--------|:-----|:-------|:---|:-------------|
| v0.1 | | ฉบับแรก | | |

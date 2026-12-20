# Axis.md — ความจำของทีมและของ agent

> **Scope:** ☑ `Axis.md` (ทีม/แผนก) ☐ `agent.md` (agent: ______)
> **Owner:** CTO + CEO (Q7) · **ทบทวนล่าสุด:** 2026-12-20 · **รอบทบทวนถัดไป:** 2027-01-20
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

### AX-20261220-01 — automated-only tolerance ต้องไม่ผูก legacy entries

- **Date:** 2026-12-20
- **Author:** CTO + CEO (Q7 monthly review — first review 2026-12-20)
- **Scope:** team
- **Trigger:** N=4/N=5 gate work: automated gate passes require `refs.head` + structured checker records, but pre-gate manual transitions (real intent `INT-20261220-02` G2/G3, historical intents) have `automation: null` and `refs.head: null`
- **Occurrences:** 2 (N=4 G3 fix `618f167`; N=5 G2 designed in from start)
- **Rule (what to do next time):** when tightening writer validation for automated entries, gate the new rule on `automation is not None` and add a legacy-valid regression test; never rewrite closed audit trails
- **Evidence:** `decisions/` Phase 4 records · `scripts/sdlc-transition.py` `needs_head` / `_check_automated_records` · `tests/test_sdlc_gate_g2.py::TestWriterAutomatedG2Record::test_manual_g2_pass_without_refs_head_still_valid_for_legacy`
- **Status:** adopted
- **Review by:** 2027-01-20

### AX-20261220-02 — monitor ต้องมี independent blind-check และ fail-closed

- **Date:** 2026-12-20
- **Author:** CTO + CEO (Q7 monthly review — first review 2026-12-20)
- **Scope:** team
- **Trigger:** Phase 5 plan v0.2 COO review M1/M2/M3: collector/evaluator ตายแล้วไม่มีใครเห็น; alert schema mutable status ขัด append-only
- **Occurrences:** 1
- **Rule (what to do next time):** production monitoring ต้องมี (1) independent blind-check runner + heartbeat/liveness (2) event-sourced alerts.jsonl ไม่มี mutable status authority (3) delivery assert queues/routes ก่อนส่งและ fail-closed exit 3 — ไม่มี auto-create silent void
- **Evidence:** `PHASE5-PLAN-v0.2` §0.1 M1–M3 · `scripts/ops-monitor.py` · `docs/runbooks/PRODUCTION-MONITORING.md`
- **Status:** adopted
- **Review by:** 2027-01-20

### AX-20261220-03 — หลักฐาน "ตรวจไม่ได้" ห้ามนับว่าผ่าน

- **Date:** 2026-12-20
- **Author:** CTO + CEO (Q7 monthly review — first review 2026-12-20)
- **Scope:** team
- **Trigger:** watchdog LLM model-health `[FAIL] ... ตรวจไม่ได้ ≠ ผ่าน`; Phase 5 I-11 `sec.auth_failures`/`health.error_rate` ไม่มี source จริง
- **Occurrences:** 3+ (rules/06 §7; watchdog; Phase 5 I-11)
- **Rule (what to do next time):** ถ้า probe/metric ตรวจไม่ได้ ให้บันทึก "ตรวจไม่ได้" + escalate/waiver ชัดเจน — ห้ามเติม 0 หรือตีความเป็นปกติ
- **Evidence:** `logs/watchdog_cron.log` · `docs/runbooks/PRODUCTION-MONITORING.md` (Limitations / I-11) · `rules/06-certification.md` §7
- **Status:** adopted
- **Review by:** 2027-01-20

## Retired register

| id | retired date | reason | แทนด้วย |
|:---|:-------------|:-------|:---------|
| | | | |

## Promotion log (L2 → L3)

| id | ยกระดับเป็น | อนุมัติโดย | วันที่ |
|:---|:------------|:-----------|:------|
| | | | |

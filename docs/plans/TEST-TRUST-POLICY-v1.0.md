# Test Trust Policy — locked / flaky / forbidden (v1.0 draft)

> **Status:** 🟡 DRAFT v1.0 — infra implemented 2026-12-15; **รอ CTO/QA ประกาศใช้** (EX-7) และรอ CEO/CTO อนุมัติรายการ locked ที่เสนอ (§5)
> **Source (truth):** `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §2.4 (locked tests) · §2.6 (flaky) · §2.7 (forbidden list) · EX-7
> **Related:** `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §6.1 · `pytest.ini` · `tests/locked-tests.txt` · `tests/test_test_policy.py`
> **Scope:** policy + markers + manifest + guard tests เท่านั้น — ยังไม่มีเทสต์ใดถูก lock/flaky และไม่ได้แก้กฎเกินข้อความใน SDLC

---

## 1. Locked tests (§2.4)

**นิยาม:** เทสต์ที่ครอบพฤติกรรมที่ตกลงแล้วและเขียวอยู่ → assertion + expected value ถูก freeze

**กลไกที่ลงทะเบียนไว้:**
- marker `@pytest.mark.locked` ลงทะเบียนใน `pytest.ini`
- manifest: `tests/locked-tests.txt` — หนึ่ง nodeid ต่อบรรทัด พร้อม owner/วันที่/เหตุผล:

  ```
  <pytest nodeid> | owner=<name> | date=YYYY-MM-DD | reason=<short reason>
  ```

**การแก้ locked test ต้องมี:** label `test-change` + เหตุผล + **QA อนุมัติ** + อ้าง spec version (ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §6.1)

**ข้อควรระวัง (ตาม §2.4):** ล็อกเฉพาะเทสต์ที่สำคัญต่อพฤติกรรมจริง (gate, security, handoff, queue) ไม่ใช่ทั้ง suite

**สถานะวันนี้ (2026-12-15):**
- ✅ marker + manifest (ยังว่าง) + guard tests (`tests/test_test_policy.py`) ลงทะเบียนแล้ว
- ❓ ยังไม่มี locked test สักตัว — รายการที่เสนออยู่ใน §5 ต้องให้ CEO/CTO อนุมัติก่อนเพิ่มเข้า manifest
- ❓ OQ1 (ใครเป็นเจ้าของ manifest และเก็บที่ไหน `tests/` vs `bus/evidence/`) ยังเป็นคำถามเปิดของ CTO/QA — ตอนนี้ใช้เส้นทางที่ §2.4 เสนอ (`tests/locked-tests.txt`) จนกว่าจะมีคำตัดสิน
- 🟡 การบังคับใช้เชิงกลไก (CI diff locked manifest) ยังเป็นงานโค้ดภายหลังตาม §2.4

## 2. Flaky test policy (§2.6)

| เรื่อง | นโยบาย |
|:-------|:--------|
| นิยาม | เทสต์ที่ผลไม่คงที่บน commit เดียวกันโดยไม่มีการเปลี่ยนโค้ด (ผลรันต่างกัน ≥2 ครั้ง) |
| การจัดการ | quarantine: marker `@pytest.mark.flaky` + `owner=` + `ticket=` + `deadline=YYYY-MM-DD` (เช่น 5 วันทำการ) แล้วต้อง fix หรือแทน |
| ห้าม | ลบทิ้ง · skip เงียบ ๆ · retry-until-green โดยไม่บันทึก · ลด tolerance โดยไม่มี spec |
| ผลต่อ deploy | ถ้า flaky ครอบเส้นทางสำคัญ (deploy gate, security, handoff) → **เป็นตัว block** ไม่ใช่แค่หมายเหตุ |
| Precedent | `live` marker ถูก quarantine ออกจาก CI gate 2026-11-22 (`pytest.ini`) |

**สถานะวันนี้:** marker `flaky` ลงทะเบียนใน `pytest.ini`; guard test บังคับว่า marker ต้องมี `owner`, `ticket`, `deadline` ทุกครั้งที่ใช้ · **ยังไม่มีเทสต์ใดถูก mark flaky** (ไม่เดารายชื่อ — ถ้าพบ flaky ให้เพิ่มพร้อม metadata ตามรูปแบบ)

## 3. Forbidden list (§2.7)

| วิธีที่ห้าม | ทำไมห้าม | ทางที่ถูก |
|:-----------|:---------|:----------|
| ลบเทสต์ | ทำให้บั๊กกลับมาโดยไม่มีใครรู้ | quarantine (§2.6) + ticket |
| `skip` / `xfail` ไม่มี ticket | ซ่อนความจริงถาวร | มี ticket + deadline หรือ fix |
| ลด assertion / เปลี่ยน expected ให้ตรงบั๊ก | เทสต์จะยืนยันบั๊ก | แก้โค้ด |
| ขยาย tolerance / mock สิ่งที่กำลังทดสอบ | เทสต์ไม่วัดของจริงแล้ว | ออกแบบเทสต์ใหม่ |
| ตั้ง `-k`/path ให้ CI ไม่รันเทสต์นั้น | coverage ดูดีแต่ไม่มีของจริง | ประกาศชัด + ADR |
| แก้ config/coverage ให้ผ่าน (ลดเกณฑ์/ยกเว้นไฟล์) | เปลี่ยนเกณฑ์ไม่บอกใคร | ADR + อนุมัติ |

## 4. Enforcement ใน repo (ตอนนี้)

- `pytest.ini` → markers `live`, `locked`, `flaky`
- `tests/locked-tests.txt` → manifest (format ตาม §1)
- `tests/test_test_policy.py` → guard tests:
  - marker `locked`/`flaky` ถูกประกาศใน `pytest.ini`
  - manifest ทุกบรรทัด parse ได้, nodeid ชี้ไฟล์ที่มีอยู่จริง, ไม่ซ้ำ
  - เทสต์ที่ mark `locked` ต้องปรากฏใน manifest
  - เทสต์ที่ mark `flaky` ต้องมี `owner`, `ticket`, `deadline` (YYYY-MM-DD)
- ยังไม่มี CI enforcement ของ diff locked manifest (ตาม §2.4 เป็นงานภายหลัง)

## 5. ข้อเสนอรายการ locked (รอ CEO/CTO อนุมัติ — ยังไม่ lock)

> ห้ามเพิ่มเข้า `tests/locked-tests.txt` จนกว่าจะอนุมัติ (ไม่เดาเอง)

| ข้อเสนอ nodeid | เหตุผล |
|:---|:---|
| `tests/test_qa_signoff_gate_floor.py::test_floor_matches_ci_and_deploy_wrapper` | ตรึงมาตรฐาน coverage เดียว 9% ตาม X4/ADR-029 (กัน drift ระหว่าง CI, /deploy, qa_signoff_gate) |
| `tests/test_qa_signoff_gate_floor.py::test_validation_rejects_below_floor` | ตรึง fail-closed ของ QA sign-off gate |
| `tests/test_deploy_qa_gate.py::TestGateInvocation::test_runs_the_exact_ci_invocation` | ตรึง X5: `/deploy` รัน gate มาตรฐานเดียวกับ CI |
| `tests/test_deploy_qa_gate.py::TestStopOnFailure::test_failed_gate_returns_nonzero_unchanged` | ตรึงว่า gate ล้ม = หยุด deploy |
| `tests/test_evidence_retention.py::test_main_report_only_is_default_and_changes_nothing` | ตรึง Q12: default report-only ห้ามลบเงียบ |
| `tests/test_evidence_retention.py::test_delete_requires_confirm_flag` | ตรึง Q12: deletion ต้องมี explicit confirm |
| `tests/test_auto_qa_gate.py::test_gate_fails_closed_when_coverage_missing` | ตรึง B2: coverage อ่านไม่ได้ = FAIL ไม่ใช่ pass |

## 6. Change Log

| version | date | change | by |
|:--------|:-----|:-------|:---|
| v1.0-draft | 2026-12-15 | สร้าง policy draft จาก SDLC phase2 §2.4/2.6/2.7 + markers + empty manifest + guard tests; เสนอ locked candidates รอ CEO/CTO | Engineering |

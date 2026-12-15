# SDLC ระยะที่ 2 — ความเชื่อถือของเทสต์และ Rollback (Test & Rollback Trust) v0.1

> **Status:** DRAFT v0.1 (ข้อเสนอ) — เอกสารเท่านั้น ยังไม่ใช่กฎบังคับ และยังไม่มีการแก้โค้ดใด ๆ
> **Author:** Workflow Architect (@workflow-architect) · **Date:** 2026-12-08
> **Input:** Owner brief ผ่าน CEO (2026-12-08) · `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` §6–7, §10–11 (Product) · `docs/plans/SDLC-LOOP-WORKFLOW-MAP-v0.1.md` §7 (ระยะ 2–3) · เทมเพลต `docs/templates/loop/`
> **Scope:** เอกสารนี้ไฟล์เดียว — ไม่แก้โค้ด, ไม่รันเทสต์, ไม่ restart service, ไม่ commit/สลับ branch, ไม่แตะ secret
> **Approver ที่รออยู่:** Owner (Dr.solodev) + CEO (เทอโบ) + CTO (เวคเตอร์)
> **สัญลักษณ์สถานะ:** ✅ ยืนยันจาก repo (มี path/บรรทัด) · 🟡 ข้อเสนอ v0.1 (ยังไม่บังคับ) · ❓ ยังไม่มีหลักฐาน (ไม่เดา)
> **หมายเหตุบรรทัดอ้างอิง:** เลขบรรทัดอ้างอิง ณ HEAD `4b0fc69` (2026-12-08) — โค้ดเปลี่ยนแล้วเลขอาจเลื่อน ให้ค้นด้วยชื่อฟังก์ชัน/ข้อความแทน

---

## 0. บทสรุปผู้บริหาร

Owner สั่งลำดับไว้ว่า: **ทำเอกสารก่อน → แก้บั๊ก → ทดสอบแบบครบลูปเมื่อ "2 ทาง" เคลียร์** เอกสารนี้คือระยะที่ 2 ของแผน 5 ระยะ (ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §10 และ `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` §7): สร้าง **ความเชื่อถือของเทสต์** และ **ความเชื่อถือของ rollback** ให้เป็นข้อตกลงที่ตรวจสอบได้ ก่อนแตะบั๊กหรือเปิด autonomy ใด ๆ

ข้อเท็จจริงหลักที่ยืนยันได้จาก repo วันนี้:

| # | ข้อเท็จจริง | หลักฐาน | สถานะ |
|:-:|:-----------|:--------|:-----:|
| 1 | CI gate จริงใช้ `auto_qa_gate --threshold=9` | `.github/workflows/ci.yml:117–121` · `opencode.jsonc:585` (deploy step 2) | ✅ |
| 2 | Coverage baseline ตั้งใจต่ำ = 9 และ `.coveragerc` ตั้ง `fail_under = 0` | `AGENTS.md` (Coverage baseline is 9) · `.coveragerc` `[report]` | ✅ |
| 3 | ตัวเลข coverage วัดเฉพาะ `central_bus` (ไม่ใช่ทั้ง repo) | `pytest.ini:4` (`--cov=central_bus`) | ✅ |
| 4 | SOP-04 บังคับ QA sign-off ≥80% (APPROVED) · 70–79% (CONDITIONAL) · <70% (REJECT) | `sop/SOP-04-deploy.md:9–18, 50, 59–77, 122–133` | ✅ |
| 5 | `workers/qa_signoff_gate.py` มีจริง แต่ไม่ถูกเรียกใน `/deploy` | ADR-029 X5 (`decisions/ADR-029-rules-sop-logic-conflicts.md:32`) · `opencode.jsonc:583–588` | ✅ |
| 6 | ADR-029 X4 (L5 → Owner) / X5 (L4 → CEO) ยัง **Proposed** ไม่มีคำตัดสิน | `decisions/ADR-029-rules-sop-logic-conflicts.md:4, 31–32, 46–47` | ✅ |
| 7 | บั๊ก fail-open: CLI ล้ม → verdict ยังเป็น PASS | `loop_runner/loops/pipeline_executor.py:58, 62, 93–105` · `loop_runner/runner.py:27–28` · `loop_runner/verdict_log.py:49–57` | ✅ (จากโค้ด) · ❓ (ยังไม่พบ instance ใน log) |
| 8 | ไม่มีกลไก locked-test / flaky policy ในรีโป (มีเพียง marker `live` ที่ quarantine ออกจาก CI gate) | `pytest.ini:6–7` (ค้นแล้วไม่พบ marker/ไฟล์ lock อื่น) | ✅ (ไม่พบ) |
| 9 | Rollback 3 เส้นยังไม่เคย rehearsal อย่างเป็นทางการ (มี precedent restart busd จริง 1 ครั้ง พร้อม health before/after) | `bus/evidence/2026-11-23/deploy-wave1/DEPLOY-REPORT.md` §2 · `sop/SOP-04-deploy.md:112–118` · `docs/runbooks/registry-schema-rollback.md` | 🟡 |

**ข้อสรุปของเอกสารนี้:** ระยะ 2 ยัง **ออกไม่ได้** จนกว่า (ก) ความขัดแย้งเกณฑ์ coverage จะมีคำตัดสินหรือ interim ruling (ข) baseline เขียวจะถูกบันทึก (ค) runbook 3 เส้นจะถูกซ้อมจริงพร้อม RTO + หลักฐาน (ง) เจ้าของ rollback path จะถูกระบุชื่อ การแก้บั๊กสามารถเริ่มได้เมื่อเอกสารครบและ CTO รับทะเบียนบั๊ก (§5) แต่ **การทดสอบแบบครบลูปต้องรอจนกว่า 2 ทางจะเคลียร์**

---

## 1. วัตถุประสงค์และขอบเขต

### 1.1 วัตถุประสงค์

ระยะที่ 2 ของแผน 5 ระยะ: **สร้างความเชื่อถือของเทสต์และ rollback ก่อนเริ่มแก้อะไร** ให้ได้ข้อตกลงที่:

1. **ตอบได้ว่า "เขียว" หมายถึงอะไร** ด้วยหลักฐาน (คำสั่งจริง, exit code, ตัวเลข coverage และ scope ของมัน)
2. **ตอบได้ว่า "ถอยกลับได้" หมายถึงอะไร** ด้วยการซ้อมจริง 3 เส้นทาง ไม่ใช่ข้อความในเอกสาร
3. **มีทะเบียนบั๊กที่ไม่หาย** พร้อมเกณฑ์ว่าการแก้จะถือว่าสำเร็จจริง
4. **ไม่ตัดสินแทน Owner** ในคำถามที่เป็น L5 — ยกธงพร้อมตัวเลือก ไม่เลือกให้

### 1.2 ขอบเขต

| ในขอบเขต (รอบนี้) | นอกขอบเขต (รอบนี้) |
|:---|:---|
| นิยาม baseline เขียว, locked test, red→green, flaky policy, รูปแบบหลักฐาน | การแก้โค้ด app / `loop_runner` (ทำในระยะถัดไปหลัง Owner สั่ง) |
| Runbook rollback 3 เส้น (ฉบับร่าง) + เกณฑ์หลักฐาน | การซ้อมจริง / restart จริง (ต้องมีงานทดลองและอนุมัติแยก) |
| ทะเบียนบั๊ก B1–B5 พร้อมหลักฐานบรรทัดจริง | การ commit / branch / PR |
| เกณฑ์ออกจากระยะ 2 + คำถาม Owner ที่กระทบ | การตอบคำถาม Q2–Q11 แทน Owner |

ไม่มีไฟล์อื่นถูกแก้ในรอบนี้ และเอกสารนี้ **ไม่ทับ** `SDLC-LOOP-FOUNDATION-v0.1.md` ของ Product หรือเทมเพลตใน `docs/templates/loop/`

### 1.3 ความสัมพันธ์กับเอกสารก่อนหน้า

| เอกสาร | เจ้าของ | ส่วนที่ระยะ 2 ต่อยอด |
|:-------|:--------|:----------------------|
| `SDLC-LOOP-FOUNDATION-v0.1.md` | Product | §6 ความเชื่อถือของเทสต์ · §7 ความเชื่อถือของ rollback · §10 แผน 5 ระยะ · §11 Q2–Q11 |
| `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` | Workflow Architect | §7 ระยะ 2 (Test trust) / ระยะ 3 (Rollback trust) · §8 ธง Q4/Q2/Q11/Q5 |
| `docs/templates/loop/plan.md` | Product | §3 Test plan (3.1 fail ก่อน fix · 3.2 lock หลังเขียว) · §5 Migration/Rollback |
| `docs/templates/loop/spec.md` | Product | §8 ธง · §9 Test strategy · §10 Rollback consideration |

---

## 2. Test trust

### 2.1 สถานะจริงวันนี้ (as-is)

| # | เรื่อง | หลักฐาน | สถานะ |
|:-:|:-------|:--------|:-----:|
| T1 | CI gate ตัดสินจริงด้วย `python workers/auto_qa_gate.py --threshold=9 --project-id=auto-qa-pipeline --test-path="tests central_bus/tests"` | `.github/workflows/ci.yml:117–121` · `opencode.jsonc:585` | ✅ |
| T2 | CI test step เป็น `continue-on-error: true` แต่ gate step เป็นตัวตัดสิน (exit ≠ 0 → job fail) | `.github/workflows/ci.yml:108–111, 136–140` | ✅ |
| T3 | Coverage baseline = 9% (ตั้งใจต่ำ ห้ามยกโดยไม่มี ADR) | `AGENTS.md` · ADR-029 X4 (`:31`) | ✅ |
| T4 | `.coveragerc` `fail_under = 0` | `.coveragerc` `[report]` | ✅ |
| T5 | Coverage ถูกวัดเฉพาะ `central_bus` + ตัด `live` marker ออก | `pytest.ini:4` (`--cov=central_bus`, `-m "not live"`) | ✅ |
| T6 | SOP-04: "No QA sign-off = No deploy" และเกณฑ์ ≥80% / 70–79% / <70% | `sop/SOP-04-deploy.md:9–18, 50, 59–77, 122–133` | ✅ |
| T7 | `qa_signoff_gate.py` มีจริงแต่ไม่ถูกเรียกโดย `/deploy` | ADR-029 X5 (`:32`) · `opencode.jsonc:585` | ✅ |
| T8 | Evidence จาก QA sign-off มีเพียง 2 record (2026-07-20) | `bus/evidence/qa-signoff/auto-qa-pipeline-APPROVED-2026-07-20T10-42-*.json` | ✅ |
| T9 | Locked-test mechanism: marker + manifest + guard + policy ACTIVE — **locked 7 รายการ** (`@pytest.mark.locked` ครบ 7) + CI validate/diff gate 2026-12-15 | `pytest.ini` · `tests/locked-tests.txt` (7 entries, owner=cto-qa) · `tests/test_test_policy.py` · `scripts/validate-locked-tests.py` · `scripts/validate-locked-diff.py` · `.github/workflows/ci.yml` · `docs/plans/TEST-TRUST-POLICY-v1.0.md` | ✅ |
| T10 | Flaky policy: policy ACTIVE 2026-12-15 + marker `flaky` (owner/ticket/deadline) + guard — ยังไม่มีเทสต์ mark flaky | `pytest.ini` · `docs/plans/TEST-TRUST-POLICY-v1.0.md` | ✅ |
| T11 | Baseline เขียวบันทึกอย่างเป็นทางการแล้ว 2026-12-15 (CI run 49402868111 บน `2c966bd`) | `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` — 79.0% central_bus · 2544 passed · 0 failed · 7 skipped · 3 deselected | ✅ |
| T12 | Red→green มีช่องในเทมเพลตแต่ไม่มีกลไกบังคับ | `docs/templates/loop/plan.md:19–33` (ช่อง) — ไม่มี validator | ✅ |

### 2.2 ความขัดแย้งที่ยกธง (ไม่เลือกแทน Owner)

วันนี้ "เขียว" มีความหมายต่างกัน 3 ตัวเลขในระบบเดียว:

| เกณฑ์ | ที่มา | ครอบอะไร |
|:-----:|:------|:----------|
| **9%** | CI gate (`ci.yml:121`) + `/deploy` (`opencode.jsonc:585`) | deploy ผ่านได้เกือบทุกเลข coverage |
| **70%** | `auto_qa_gate.py:31` (default เดิม) + เส้น REJECT ของ SOP-04 (`SOP-04:59–65`) | อัปเดต 2026-12-15: default ของ `auto_qa_gate.py` = **9%** ตาม X4/X5 แล้ว (ไม่เหลือ 70%) |
| **80%** | SOP-04 QA sign-off APPROVED (`SOP-04:50, 126`) | ต่ำกว่านี้ = CONDITIONAL ต้องมีเอกสารเงื่อนไข + timeline |

ผลคือ **การรันเดียวกันให้คำตอบต่างกัน**: ADR-029 X4 บันทึกผลรันจริง 25 ต.ค. ว่า coverage 75.3% (948 tests ผ่าน) → CI 🟢 PASS แต่ `qa_signoff_gate` ให้ได้แค่ **CONDITIONAL** (70–79%) ไม่ใช่ APPROVED

- 🚩 **X4 (L5 → Owner):** ต้องเลือก 1 มาตรฐาน (ADR-029 เสนอ (ก) ปรับ `qa_signoff_gate` ใช้ config เดียวกับ CI หรือ (ข) ประกาศว่าด้าน QA ใช้เฉพาะ feature ที่ตั้ง target แล้ว) — **เอกสารนี้ไม่เลือกแทน** → **✅ Owner ตัดสิน 2026-12-08: ใช้ข้อ (ก)** — ยึด 9% เป็นพื้นบังคับก่อน แล้วค่อย ๆ ยกระดับทีละโมดูลผ่าน ADR เมื่อภาพรวมแข็งแรงขึ้น; วันนี้ยังไม่ต้องขึ้น 80%
- 🚩 **X5 (L4 → CEO):** `/deploy` ข้ามขั้น QA sign-off ที่ SOP-04 บอกว่าบังคับ → **✅ CEO ตัดสิน 2026-12-08: `/deploy` ต้องเรียก QA gate ด้วยมาตรฐานเดียวกับ CI ไม่ให้ข้ามเงียบ ๆ** (CEO จะมอบงาน implement แยก)
- ผลต่อระยะ 2: งานที่ **ไม่ขึ้นกับ threshold** (เช่น B1 ใน §4) เริ่มได้ แต่ **ห้ามประกาศ baseline "เขียว" อย่างเป็นทางการ** จนกว่าจะมีคำตัดสินหรือ interim ruling ที่อนุมัติแล้ว เพราะจะกลายเป็นหลักฐานของมาตรฐานที่ยังไม่ตกลง → **✅ X4 ตัดสินแล้ว 2026-12-08 (9% floor) ข้อห้ามนี้จึงยกเลิกเมื่อบันทึก baseline ครบ §2.3/§2.8 (EX-6 บันทึก baseline แล้ว 2026-12-15)**; X5 implement แล้ว `23eedcc`

### 2.3 นิยาม baseline เขียว 🟡

**Baseline เขียว** = การรันที่ **บันทึกไว้** ณ commit ที่ระบุชื่อ ด้วยคำสั่งคู่เดียวกับ CI และมีข้อมูลครบ:

1. commit (HEAD sha) + วันที่ + ผู้รัน
2. คำสั่งจริง (คัดลอกจาก `AGENTS.md` ไม่ดัดแปลง):
   ```
   python -m pytest tests/ central_bus/tests/ --tb=short --cov-report=json:.coverage.json --no-header -q
   python workers/auto_qa_gate.py --threshold=9 --project-id=auto-qa-pipeline --test-path="tests central_bus/tests"
   ```
3. exit code ของทั้งสองคำสั่ง (ต้องเป็น 0)
4. จำนวนเทสต์ passed / failed / skipped (และ **รายชื่อเทสต์แดงที่มีอยู่ก่อน** ถ้ามี — ห้ามปัดเป็นเขียวเงียบ ๆ เช่น `TestLiveRead*` ที่ต้องมี network ตาม `AGENTS.md`)
5. ตัวเลข coverage + **scope** ของมัน (วันนี้ = `central_bus` ตาม `pytest.ini:4`) + threshold ที่เทียบ
6. path ของ artifact: log, `.coverage.json`, gate JSON ใน `bus/evidence/<date>/qa-gate-*.json`

**ที่เก็บ:** `bus/evidence/` (ตาม `rules/06-certification.md` §6 · SOP-06) — ✅ ยืนยันตาม Q4 ที่ Owner ตัดสิน 2026-12-08: เก็บใน Central Bus ก่อน ยังไม่ผลักเข้า git ในระยะแรก และไม่ `git add -f` evidence bundle · **baseline ถูกทำให้เสียเมื่อ:** เปลี่ยน coverage scope/threshold/test selection → ต้องบันทึกใหม่และประกาศ

✅ **อัปเดต 2026-12-15:** baseline เขียวถูกบันทึกที่ `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` (Central Bus ตาม Q4 — ไม่ได้ `git add -f`) จาก CI run `49402868111` บน `2c966bd` (latest green run on main ณ เวลาบันทึก; `d43d05e` CI แดงจาก docs_drift pre-existing ที่แก้ใน PR เดียวกัน) — 2544 passed · 0 failed · 7 skipped · 3 deselected (`live`) · 79.0% central_bus scope · เทียบ 9% CI floor · exit 0 ทั้ง 2 คำสั่ง · **✅ CTO/QA ตรวจรับ 2026-12-15 (EX-6)** (`bus/evidence/2026-12-15/cto-qa-signoff-EX-6-7-9-10-2026-12-15.md`) · ตัวเลข 75.3%/948 tests (25 ต.ค.) เป็นจุดอ้างอิงเก่า

### 2.4 เทสต์ที่ lock แล้ว (locked tests) 🟡

**นิยาม:** เทสต์ที่ครอบพฤติกรรมที่ตกลงแล้วและเขียวอยู่ → assertion + expected value ถูก freeze

**กลไกเสนอ:**
- marker `@pytest.mark.locked` ลงทะเบียนใน `pytest.ini` + manifest `tests/locked-tests.txt` (หนึ่ง nodeid ต่อบรรทัด พร้อม owner/วันที่/เหตุผล)
- การแก้ locked test ต้องมี: label `test-change` + เหตุผล + **QA อนุมัติ** + อ้าง spec version (ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §6.1)
- การบังคับใช้เชิงกลไก (CI diff locked manifest) เป็นงานโค้ดภายหลัง — ระยะนี้กำหนดนโยบายก่อน

**ข้อควรระวัง:** ล็อกเฉพาะเทสต์ที่สำคัญต่อพฤติกรรมจริง (gate, security, handoff, queue) ไม่ใช่ทั้ง suite ไม่งั้นทุก PR จะติดข้ออ้างและทีมจะเลิกทำตาม

**อัปเดต 2026-12-15 (ACTIVE):** CEO อนุมัติ (L4) 2026-12-15 — policy `docs/plans/TEST-TRUST-POLICY-v1.0.md` **DECLARED / ACTIVE** · locked candidates 7 รายการ → `tests/locked-tests.txt` (`owner=cto-qa`, `date=2026-12-15`) · OQ1 resolved = `tests/locked-tests.txt` owner CTO/QA · marker `locked` + guard test `tests/test_test_policy.py` · `live` marker เป็น quarantine ไม่ใช่ lock · **2026-12-15:** ใส่ `@pytest.mark.locked` ครบ 7 + guard bidirectional/nodeid-existence + CI validate/diff gate (`scripts/validate-locked-tests.py`, `scripts/validate-locked-diff.py`)

### 2.5 กระบวนการ red→green 🟡

หลัก: **เขียนเทสต์ที่ fail ก่อนแก้โค้ด** เสมอ เพื่อพิสูจน์ว่าเทสต์นั้นวัดบั๊กจริง

| ขั้น | ทำอะไร | หลักฐานขั้นต่ำ |
|:---:|:-------|:----------------|
| 1 | Reproduce ด้วยเทสต์ที่ **fail ด้วยเหตุผลที่ถูก** | log ผลรัน + exit code + ข้อความ fail (ก่อนแตะโค้ด) |
| 2 | บันทึกเทสต์ก่อน fix (commit เทสต์เดี่ยว หรือเก็บ log ที่มีเวลา) | git history หรือ log ที่ timestamp ก่อน commit fix |
| 3 | แก้ **โค้ดเท่านั้น** | diff เฉพาะ production code |
| 4 | เทสต์ผ่าน + รัน full suite | log ผลรัน + exit code หลัง fix |
| 5 | Lock เทสต์ (§2.4) อ้าง spec version | manifest entry |
| 6 | แนบ evidence bundle (§2.8) | ไฟล์ครบตามตาราง |

**ข้อยกเว้นเดียว (ต้องมีอนุมัติ):** spec ผิด → หยุด, ยกธง, ทำ spec amendment ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §3.2 (Product เขียน, CTO/CEO อนุมัติ) แล้วจึงแก้เทสต์พร้อมอ้าง spec version ใหม่ ไม่มีข้อยกเว้นอื่นนอกจาก Owner อนุมัติชัดเจน

**ห้าม:** เขียน fix ก่อนแล้วเขียนเทสต์ตามทีหลัง (พิสูจน์ไม่ได้ว่าเทสต์จับบั๊กได้)

**บังคับใน `plan.md` (ส่งมอบ 2026-12-15, EX-8, PR #228):** `docs/templates/loop/plan.md` §3.1 มีช่องหลักฐาน red→green (คำสั่ง · log/ผลรัน + exit code · commit ก่อน fix / หลัง fix) + PR และ §9 G3 checklist ข้อ "มีหลักฐาน red→green ครบ (fail ก่อน fix → ผ่านหลัง fix) — ไม่งั้นไม่ผ่าน G3" · `SDLC-LOOP-FOUNDATION-v0.1.md` §3.1 แถว `plan.md` เพิ่มข้อ (8) เป็นข้อกำหนด "พร้อม" · *สถานะ: ✅ QA verify PASS 2026-12-15 (`qa-verify-ex8-2026-12-15.md` sha256 `9a2b2481…9a21`)*

**ตัวอย่างจริง (2026-12-15, retrospective):** EX-3 — PR #226 (merged `36581b1`; branch commit `789ce32`, `tests/test_pipeline_executor_verdict.py`) · red บน pre-fix snapshot `358977e` = 9 failed / 6 passed exit 1 → green บน HEAD `db32287` = 15 passed exit 0 · หลักฐาน `bus/evidence/2026-12-15/ex3-b1-red-test-log-2026-12-15.txt` · `ex3-b1-red-tests-2026-12-15.md` · `ex8-red-green-example-2026-12-15.md` · QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`) · *retrospective proof* — fix merge 2026-12-08 (`c55c065`, PR #184) ก่อน test PR; red พิสูจน์บน pre-fix snapshot ไม่ใช่ HEAD วันนั้น

**หมายเหตุ prospective cycle (2026-12-15):** ยังไม่เคยมี prospective test→fix cycle ใต้ template ใหม่ — ตัวอย่าง EX-3 เป็น *retrospective* เท่านั้น · prospective cycle แรกจะบันทึกในงานแก้บั๊กถัดไป

### 2.6 นโยบาย flaky test 🟡

| เรื่อง | นโยบายเสนอ |
|:-------|:-----------|
| นิยาม | เทสต์ที่ผลไม่คงที่บน commit เดียวกันโดยไม่มีการเปลี่ยนโค้ด (ผลรันต่างกัน ≥2 ครั้ง) |
| การจัดการ | quarantine: marker `@pytest.mark.flaky` + owner + ticket + deadline (เช่น 5 วันทำการ) แล้วต้อง fix หรือแทน |
| ห้าม | ลบทิ้ง · skip เงียบ ๆ · retry-until-green โดยไม่บันทึก · ลด tolerance โดยไม่มี spec |
| ผลต่อ deploy | ถ้า flaky ครอบเส้นทางสำคัญ (deploy gate, security, handoff) → **เป็นตัว block** ไม่ใช่แค่หมายเหตุ |
| Precedent | `live` marker ถูก quarantine ออกจาก CI gate 2026-11-22 (`pytest.ini:7`) ✅ — กลไก marker มีอยู่ แต่ยังไม่มีนโยบาย flaky จริง |

**อัปเดต 2026-12-15 (ACTIVE):** policy `docs/plans/TEST-TRUST-POLICY-v1.0.md` declared active · marker `flaky` ลงทะเบียนใน `pytest.ini` + guard test บังคับ `owner=`/`ticket=`/`deadline=YYYY-MM-DD` — ยังไม่มีเทสต์ใด mark flaky (ไม่เดารายชื่อ)

### 2.7 ห้ามแก้เทสต์เพื่อกลบ (forbidden list) 🟡

| วิธีที่ห้าม | ทำไมห้าม | ทางที่ถูก |
|:-----------|:---------|:----------|
| ลบเทสต์ | ทำให้บั๊กกลับมาโดยไม่มีใครรู้ | quarantine (§2.6) + ticket |
| `skip` / `xfail` ไม่มี ticket | ซ่อนความจริงถาวร | มี ticket + deadline หรือ fix |
| ลด assertion / เปลี่ยน expected ให้ตรงบั๊ก | เทสต์จะยืนยันบั๊ก | แก้โค้ด |
| ขยาย tolerance / mock สิ่งที่กำลังทดสอบ | เทสต์ไม่วัดของจริงแล้ว | ออกแบบเทสต์ใหม่ |
| ตั้ง `-k`/path ให้ CI ไม่รันเทสต์นั้น | coverage ดูดีแต่ไม่มีของจริง | ประกาศชัด + ADR |
| แก้ config/coverage ให้ผ่าน (ลดเกณฑ์/ยกเว้นไฟล์) | เปลี่ยนเกณฑ์ไม่บอกใคร | ADR + อนุมัติ |

### 2.8 รูปแบบหลักฐานที่แนบได้ 🟡

| ฟิลด์ | บังคับ | ตัวอย่าง |
|:------|:-----:|:---------|
| commit (HEAD sha) | ✅ | `4b0fc69` |
| คำสั่งจริง (ไม่ดัดแปลง) | ✅ | ตาม §2.3 |
| exit code | ✅ | `0` / `1` |
| Coverage: ตัวเลข + **scope** + threshold ที่เทียบ + **ช่วงที่ยอมรับได้** | ✅ | `75.3% (central_bus scope) · เทียบ 9% (CI) และ 80% (SOP-04) · ช่วงยอมรับ ±0.5%` |
| จำนวนเทสต์ passed/failed/skipped + รายชื่อแดงที่มีอยู่ก่อน | ✅ | `948 passed, 0 failed, N skipped · pre-existing: TestLiveRead* (network) ` |
| Log / artifact path | ✅ | `bus/evidence/2026-12-08/qa-gate-xxx.json` · `.coverage.json` |
| CI run id / link (ถ้ามี) | 🟡 | GitHub Actions run |
| หลักฐาน red→green | เฉพาะงานแก้บั๊ก | log ก่อนแก้ (fail) + หลังแก้ (pass) พร้อมเวลา |
| Screenshot (เฉพาะ UI) | เฉพาะงาน UI | ก่อน/หลัง |

> **ที่เก็บหลักฐาน (Q4 ✅ Owner ตัดสิน 2026-12-08):** หลักฐานทั้งหมดเก็บที่ Central Bus ใต้ `bus/evidence/` แบบ append-only — **ยังไม่เข้า git history ในระยะแรก** และไม่ `git add -f` evidence bundle ในช่วงนี้ · retention และการย้ายเข้า git ภายหลังยังเป็นคำถามเปิด ❓ → **Q12 ✅ Owner ตัดสิน 2026-12-08: เก็บ 90 วัน** พร้อมข้อกำหนดระบบแจ้งเตือนล่วงหน้า (7 วันและ 1 วัน แจ้งจำนวน/ขนาด ให้เลือกเก็บต่อหรือลบ — ห้ามลบเงียบ ๆ; ยังไม่สร้างระบบในรอบนี้) · การเข้าถึงรายละเอียดและการย้ายเข้า git ภายหลังยังเปิด ❓

### 2.9 เกณฑ์ "พร้อมเข้าสู่การแก้บั๊ก" (test trust exit) 🟡

- [x] **X4 มีคำตัดสินหรือ interim ruling ที่ Owner/CEO อนุมัติ** → รู้ว่า "เขียว" มาตรฐานเดียวคืออะไร → **✅ ตัดสินแล้ว 2026-12-08 (Owner): ยึด 9% เป็นพื้นก่อน ยกทีละโมดูลผ่าน ADR; วันนี้ยังไม่ขึ้น 80%**
- [x] **X5 มีคำตัดสิน** ว่า `/deploy` จะผูก `qa_signoff_gate` หรือประกาศเลิกใช้ → **✅ ตัดสินแล้ว 2026-12-08 (CEO): `/deploy` ต้องเรียก QA gate มาตรฐานเดียวกับ CI (งาน implement มอบแยก)**
- [x] baseline เขียวถูกบันทึกพร้อมหลักฐานครบ §2.8 → ✅ 2026-12-15: `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` (CI run 49402868111, 79.0% central_bus · 2544 passed · 0 failed · exit 0) — ✅ CTO/QA ตรวจรับ 2026-12-15
- [x] locked-test policy (§2.4) + flaky policy (§2.6) + forbidden list (§2.7) ประกาศใช้ → ✅ 2026-12-15: policy **ACTIVE** (`docs/plans/TEST-TRUST-POLICY-v1.0.md`), locked 7 รายการใน `tests/locked-tests.txt` (CEO 2026-12-15), OQ1 resolved; CI diff locked-manifest enforcement = follow-up แยกงาน
- [x] red→green (§2.5) เป็นขั้นตอนบังคับใน `plan.md` และมีตัวอย่างจริง 1 ครั้ง — ✅ 2026-12-15 (PR #228): template `plan.md` §3.1/§9 + FOUNDATION §3.1 (8) · ตัวอย่าง retrospective EX-3 (PR #226 · red `358977e` 9F/6P exit 1 → green `db32287` 15P exit 0) · evidence `bus/evidence/2026-12-15/ex8-red-green-example-2026-12-15.md` · **QA verify PASS** (`qa-verify-ex8-2026-12-15.md` sha256 `9a2b2481…9a21`) · หมายเหตุ: เป็น retrospective proof (fix merge 2026-12-08 ก่อน test PR) — prospective cycle แรกจะบันทึกในงานแก้บั๊กถัดไป
- [x] B1 (§4) มี regression test เขียนไว้แล้ว (ยังไม่ต้องแก้) → ✅ 2026-12-15: `tests/test_pipeline_executor_verdict.py` (branch `test/b1-verdict-fail-open-red`, commit `789ce32`) · red บน pre-fix `358977e` = 9 failed / 6 passed exit 1 · green บน HEAD (`db32287`) = 15 passed exit 0 · log `bus/evidence/2026-12-15/ex3-b1-red-test-log-2026-12-15.txt` · QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`)

> งานแก้บั๊ก B1–B5 เริ่มได้เมื่อเอกสารครบและ CTO รับทะเบียน (§5 กลุ่ม A) แต่ **การทดสอบแบบครบลูป** รอเกณฑ์ใน §5 กลุ่ม B ทั้งหมด

---

## 3. Rollback trust

### 3.1 หลักการ

- **Fail-closed:** ไม่มี rollback ที่ซ้อมแล้ว = ห้าม deploy เอง (`SDLC-LOOP-FOUNDATION-v0.1.md` §7.2 ข้อ 1 · หลัก P4)
- **ซ้อมบนงานทดลองเท่านั้น** ห้ามซ้อมบน production จริง (`SDLC-LOOP-FOUNDATION-v0.1.md` §7.2 ข้อ 4)
- **"ซ้อมได้" =** มี runbook ที่คนอื่นรันตามได้ + หลักฐานเวลา (RTO), exit code และหลักฐานว่า state กลับได้จริง
- **เจ้าของต่อเส้น:** ✅ Q11 ตัดสินแล้ว 2026-12-08 (Owner): CTO รับผิดชอบรวม · SRE นำเส้น app/busd · DevOps นำ config/MCP · Incident Commander ประสานเมื่อเกิดเหตุ

### 3.2 สรุป 3 เส้นทาง (as-is)

| เส้น | เครื่องมือที่มีวันนี้ | หลักฐาน rehearsal | ช่องว่างหลัก |
|:----:|:----------------------|:-----------------:|:-------------|
| **(ก)** config deploy | SOP-04 rollback = `git revert HEAD` + push (`SOP-04:112–118`) · `docs/runbooks/registry-schema-rollback.md` | ❌ ไม่มีบันทึกการซ้อม | ไม่มี artifact hash · ไม่มี health check หลัง revert · SOP-04 ใช้ `HEAD` ตรง ๆ (revert ผิด commit ได้ถ้า HEAD ไม่ใช่ deploy commit) |
| **(ข)** MCP restart + reconnect | `scripts/restart-mcp.sh` (dry-run เป็นค่าเริ่มต้น) + `opencode api …/connect` | 🟡 มีขั้นตอนเขียนไว้ + incident จริง 2026-11-30 (MCP failed จนกว่าจะ reconnect — `docs/STATUS.md:104`) แต่ไม่ใช่การซ้อมเต็ม | ยังไม่มี runbook ไฟล์เดียวที่ step-by-step + verify ครบทุก server |
| **(ค)** app/busd restart | busd = systemd user unit `solocorp-bus.service` (active, MainPID 1175, v0.6.2, health ok ณ 2026-12-08) · `scripts/start-services.sh` · `scripts/restart-solocorp.sh` · app = `python -m solocorp_app --port 8766` (pid 1052321, HTTP 200) | 🟡 มี restart จริง 1 ครั้งพร้อม health before/after (`bus/evidence/2026-11-23/deploy-wave1/DEPLOY-REPORT.md` §2: MainPID 1252→84796, health ready 2s, v0.6.0→0.6.2) — เป็นการ deploy ไม่ใช่ rollback | มีวิธี supervise/สตาร์ท 2 แบบซ้อนกัน (systemd vs nohup/pkill) · `restart-solocorp.sh` ผ่าน B5 fix แล้ว (`6994dac`; ดู §4 B5) — ยังต้องซ้อม systemd unit จริง |

**Runbook ฉบับใช้งานจริง (2026-12-15 — EX-9):** §3.3 → `docs/runbooks/rollback-config-deploy.md` · §3.4 → `docs/runbooks/rollback-mcp-restart.md` · §3.5 → `docs/runbooks/rollback-app-busd-restart.md` (แต่ละไฟล์มี owner Q11, emergency authority Q2, prerequisites, steps, verification, rollback-of-rollback, RTO rehearsal 2026-12-08 และ limits ที่ยัง unrehearsed)

### 3.3 เส้นทาง (ก) — Config deploy rollback

**Trigger ตัวอย่าง:** profiles/config ใหม่ทำให้ agent โหลดไม่ได้ · validate fail หลัง deploy · registry schema ใหม่กว่าซอฟต์แวร์ที่รัน

**ข้อกำหนดเบื้องต้น (preconditions):**
1. รู้ **commit ดี** (baseline) และ **commit ที่ deploy ไป** (`git rev-parse HEAD`)
2. working tree อยู่ในสภาพที่ revert ไม่ลากของคนอื่น: วันนี้ tree dirty หลายสิบไฟล์ → ❌ ห้าม revert ข้าม diff ของคนอื่น ต้องแยกหรือรอ
3. backup ของ config ที่จะถูกเปลี่ยน (registry มี `.bak` ก่อนทุก config write ตาม `docs/runbooks/registry-schema-rollback.md:87–94`)

**Runbook ขั้นตอน (ตรวจสอบได้ทุกขั้น):**

```bash
# 0. บันทึกก่อนแตะ
git rev-parse HEAD; git status --short
sha256sum <config-path>
python3 scripts/validate-soul-profiles.py   # ถ้าเกี่ยวกับ profiles/SOUL

# 1. หา commit ต้นเหตุ
git log --oneline -5 -- <config-path>

# 2. ย้อนกลับแบบ targeted (ไม่ใช่ checkout -- .)
git revert --no-edit <sha>

# 3. validate ซ้ำ
python3 scripts/validate-soul-profiles.py
python3 scripts/validate-opencode-config.py
# (export-codex-agents.py ถูก archive 2026-11-22 → archive/multi-client/ รันจาก root ไม่ได้)

# 4. ถ้า service อ่าน config → restart ตาม §3.4 หรือ §3.5 ตามชนิด
# 5. verify
git diff <baseline-sha> -- <config-path>   # ต้องว่าง
curl -s http://127.0.0.1:8099/v1/health     # ถ้า bus เกี่ยวข้อง
```

**เกณฑ์สำเร็จ:** validate ผ่าน · config กลับเท่า baseline (diff ว่าง) · service health ok · `git status` เหมือนก่อนเริ่ม (ไม่มีไฟล์อื่นถูกแตะ)

**หลักฐานที่ต้องเก็บ:** HEAD before/after · sha256 config before/after · validate output + exit code · health JSON · เวลาที่ใช้ (RTO)

**ความเสี่ยง / สิ่งที่ห้ามทำ:**
- ❌ `git checkout -- .` หรือ `git reset --hard` — ล้าง diff ของคนอื่น (ห้ามตาม `registry-schema-rollback.md:107–114`)
- ❌ ลบ config เพื่อ "reset" — ค่าเดิมของผู้ใช้หาย
- ❌ แก้ `_meta.schema_version` ด้วยมือให้เงียบ warning
- ❌ revert ขณะ tree dirty โดยไม่แยกของผู้อื่น (สาเหตุจากข้อ STOPPED precedent `bus/evidence/2026-11-23/deploy-wave1/STOPPED-report.md`)
- ❌ revert commit ที่ไม่ใช่ deploy commit (SOP-04 ใช้ `HEAD` ซึ่งเสี่ยง)

### 3.4 เส้นทาง (ข) — MCP restart + reconnect

**Trigger ตัวอย่าง:** MCP ตอบจากโค้ดเก่าหลังแก้โค้ด · `runtime.restart_required = true` · MCP process ตาย

**ข้อกำหนดเบื้องต้น:**
1. รู้รายชื่อ server ที่ต้อง reconnect: `opencode api get "/api/mcp?location[directory]=$PWD"` (เช่น cto · departments · axis-status · central-bus · content-creator)
2. รัน dry run ก่อนเสมอ: `scripts/restart-mcp.sh` → ดู generations / stale / target
3. ไม่มี tool call ค้างหรืองาน MCP กำลังทำงาน
4. รู้ว่า `--yes` ฆ่า **ทุก** generation (รวมของ session อื่น) ถ้าไม่ใช้ `--stale-only`

**Runbook ขั้นตอน:**

```bash
# 1. dry run + บันทึกผล
scripts/restart-mcp.sh

# 2. kill (เลือกแบบ)
scripts/restart-mcp.sh --yes --stale-only   # safer: เฉพาะที่เก่ากว่า source
scripts/restart-mcp.sh --yes                # ทุก generation

# 3. reconnect ทุก server (host ไม่ reconnect เอง)
D=$PWD
for s in cto departments axis-status central-bus content-creator; do
  opencode api post "/api/experimental/mcp/$s/connect?location[directory]=$D"
done
opencode api get "/api/mcp?location[directory]=$D"

# 4. verify runtime freshness: เรียก *_department_info() → runtime.restart_required = false
#    (กลไก: axis_mcp/runtime_freshness.py:120, 141, 151)

# 5. ทดสอบ tool call 1 ครั้งต่อ server
```

**เกณฑ์สำเร็จ:** ทุก server `connected` (ไม่ `failed`) · `restart_required = false` · tool call ตอบจริง · ไม่มี process เก่าค้าง

**หลักฐานที่ต้องเก็บ:** dry-run output · รายการ pid ที่ถูก kill · HTTP response ของ connect ทุกตัว · `/api/mcp` output หลัง reconnect · tool call output 1 ครั้ง/server

**ความเสี่ยง / สิ่งที่ห้ามทำ:**
- ❌ ห้ามถือว่า kill แล้วจบ — `docs/STATUS.md:104` บันทึกว่า host mark failed และ **ไม่ reconnect เอง** (2026-11-30: axis-status/cto/departments/central-bus/content-creator failed ทั้งหมดจนกว่าจะ reconnect)
- ❌ อย่า kill busd — script ไม่แตะ busd อยู่แล้ว (`restart-mcp.sh:27`) และห้ามขยายผลไป kill busd
- ❌ อย่ารัน `--yes` ระหว่างมีงานสำคัญของ session อื่นค้าง (generation เป็นของกลาง)
- ❌ อย่าเชื่อ "process เริ่มใหม่แล้ว" เป็นหลักฐานสุขภาพ — ต้องมี tool call จริง

### 3.5 เส้นทาง (ค) — App/busd restart

**ข้อเท็จจริง ณ 2026-12-08 (อ่านอย่างเดียว ไม่ได้แตะ):**
- busd = `solocorp-bus.service` (systemd user unit) active · MainPID `1175` · ExecStart `.venv/bin/python -m uvicorn central_bus.main:app --host 127.0.0.1 --port 8099` · health ok · version 0.6.2 · queue_pending 0 ✅
- app = `python -m solocorp_app --port 8766` pid `1052321` · HTTP 200 ✅
- มี WAL ของ DB จริง (`central_bus/bus.db-wal`, `cto.db-wal`, `unified_technical.db-wal`, …) ✅
- มีวิธีสตาร์ทซ้อนกัน 3 แบบ: systemd unit (`docs/STATUS.md:104`) · `scripts/start-services.sh` (nohup) · `scripts/restart-solocorp.sh` (systemd unit ก่อน → fallback nohup; `pkill` เฉพาะ `--yes` — B5 fixed `6994dac`)

**ข้อกำหนดเบื้องต้น:**
1. **ระบุ supervisor ปัจจุบันก่อนทุกครั้ง:**
   ```bash
   systemctl --user show solocorp-bus.service -p MainPID -p ActiveState
   ps -eo pid=,args= | grep -E "central_bus\.main:app|solocorp_app" | grep -v grep
   ```
   ถ้า MainPID ตรงกับ process จริง = อยู่ใต้ systemd; ถ้าไม่ตรง = เป็น nohup ต้องใช้วิธี nohup (ห้ามผสม)
2. บันทึก health ก่อน: `curl -s http://127.0.0.1:8099/v1/health` → เก็บ JSON (มี `queue_pending`, `version`, `rules_in_sync`)
3. ไม่มีงาน queue กำลังรัน (`pipeline_executor` dequeue แล้วทำงานอาจกินเวลาเป็นนาที)
4. app: รู้คำสั่งที่ใช้สตาร์ทจริง (`python -m solocorp_app --port 8766`)

**Runbook ขั้นตอน (กรณี systemd):**

```bash
# 0. before
curl -s http://127.0.0.1:8099/v1/health | tee /tmp/busd-health-before.json
systemctl --user show solocorp-bus.service -p MainPID -p ActiveState

# 1. graceful stop
systemctl --user stop solocorp-bus.service
curl -s -m 2 http://127.0.0.1:8099/v1/health || echo "stopped as expected"

# 2. start
systemctl --user start solocorp-bus.service

# 3. poll health ≤30s (precedent: ready ใน 2s)
for i in $(seq 1 30); do curl -sf http://127.0.0.1:8099/v1/health && break; sleep 1; done

# 4. verify
systemctl --user show solocorp-bus.service -p MainPID   # ต้อง ≠ before
curl -s http://127.0.0.1:8099/v1/health                  # status ok, version, rules_in_sync

# 5. app (ถ้าต้อง restart ด้วย)
python -m solocorp_app --port 8766 &   # ตามวิธีใช้งานจริง
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8766/   # ต้อง 200
```

**เกณฑ์สำเร็จ:** health `ok` ภายใน 30s · MainPID ต่างจากก่อน · version/rules_in_sync ถูกต้อง · `queue_pending` ไม่สูญหายผิดปกติ · app 8766 ตอบ 200 (ถ้า restart) · ไม่มี traceback ใน log · **RTO ที่วัดได้ถูกจด**

**หลักฐานที่ต้องเก็บ:** health-before/after JSON · MainPID before/after · exit code ของ stop/start · log tail (`journalctl --user -u solocorp-bus` หรือ `/tmp/central_bus.log`) · RTO (วินาที)

**ความเสี่ยง / สิ่งที่ห้ามทำ:**
- ✅ **อัปเดต 2026-12-15 — B5 fixed `6994dac`:** `scripts/restart-solocorp.sh` ใช้ `/v1/health` จริง · restart ผ่าน systemd unit `solocorp-bus` ก่อน · `pkill` เฉพาะเมื่อ `--yes` · wait ≤30s + exit code จริง · govctl/docker status only — ใช้เป็นวิธี restart busd ได้ แต่ยังต้องเก็บ health JSON/MainPID/RTO เอง และ script แตะเฉพาะ busd (ไม่ restart app `:8766`)
- ❌ ห้ามลบ/คัดลอก/แก้ `*.db-wal`, `*.db-shm` ด้วยมือ
- ❌ ห้าม `kill -9` เป็นทางแรก (WAL + งานที่กำลังเขียน เสี่ยงข้อมูลเสียหาย)
- ❌ ห้าม restart ระหว่าง pipeline_executor กำลังประมวลผล task
- ❌ ห้าม start ซ้ำสองวิธีพร้อมกัน (systemd + nohup) → จะมีสอง process แย่ง port 8099
- ถ้า busd ไม่ได้อยู่ใต้ systemd: ใช้ `kill -TERM <pid>` แล้ว `bash scripts/start-services.sh` (ไม่ใช่ `pkill -f` กว้าง ๆ)

### 3.6 ผู้สั่ง rollback ฉุกเฉิน = Q2 ของ Owner (✅ ตัดสินแล้ว 2026-12-08: hybrid)

ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §11 Q2: *"ใครสั่ง rollback ได้ตอนฉุกเฉิน (กลางคืน/ไม่มี Owner)"* — **Owner ตัดสินแล้ว 2026-12-08: ทางเลือก C (hybrid)** โดยมีข้อยกเว้นที่ชัดเจน:

> **นโยบาย Q2 (Owner, 2026-12-08):** CEO on-call สั่ง rollback ได้เอง **เฉพาะเส้นทางที่ซ้อมแล้วใน runbook และไม่ทำลายข้อมูล** (config deploy, app/busd restart, MCP reconnect) แล้วต้องแจ้ง Owner ทันที · **rollback ที่กระทบข้อมูลหรือย้อนไม่ได้ ต้องรอ Owner อนุมัติเสมอ** · ทุกครั้งต้องบันทึกหลักฐานก่อน/หลังและผู้สั่งใน audit trail

ตัวเลือกที่เทียบไว้ก่อนหน้า (เพื่อประวัติ — C ถูกเลือก):

| ทางเลือก | ข้อดี | ข้อเสีย |
|:----------|:------|:---------|
| **A. CEO on-call สั่ง rollback ได้เองเฉพาะ runbook ที่ซ้อมแล้ว แล้วรายงานทันที** (แนวที่ Product เสนอ) | MTTR สั้น downtime น้อย ตรงกับธรรมชาติ on-call ops | ไม่มีมนุษย์ที่ประตู production; ถ้าเลือกผิดทาง/runbook ผิด ความเสียหายเกิดก่อน Owner รู้; ต้องมี log แจ้งทันที |
| **B. รอ Owner อนุมัติเสมอ** | ตรงหลัก P3 (human ที่ประตู production) มากที่สุด | กลางคืน/ไม่มี Owner = downtime ยาว และความเสียหายอาจเพิ่มระหว่างรอ |
| **C. Hybrid:** การหยุด/restart ที่ย้อนกลับได้ทันที CEO สั่งได้; rollback ที่แตะข้อมูล/migration/การลบ ต้องรอ Owner | แยกตามความเสี่ยงจริง เร็วในกรณีปลอดภัย | ต้องจำแนกให้ชัดว่าอะไร "ย้อนกลับได้ทันที" (migration มักไม่ reversible จริง) |

**ผลต่อ runbook (หลังคำตัดสิน):** การซ้อมยังทำได้และต้องทำบนงานทดลองเท่านั้น (§3.1) แต่การใช้กับ incident จริงถูกจำกัดตาม Q2: เฉพาะ 3 เส้นทางที่ซ้อมแล้วและไม่ทำลายข้อมูล CEO on-call สั่งได้เองแล้วแจ้ง Owner ทันที; rollback ที่กระทบข้อมูล/migration/การลบ ต้องรอ Owner อนุมัติทุกครั้ง · ทุกครั้งต้องมีหลักฐานก่อน/หลัง + ผู้สั่งใน audit trail และ RTO (§3.3–3.5) · การซ้อมครบ 3 เส้นยังเป็นเงื่อนไขก่อนใช้จริง (EX-10)

---

## 4. ทะเบียนข้อบกพร่องที่พบ (ยังไม่แก้ในรอบนี้)

### 4.1 สรุป

| ID | ชื่อ | อันตรายต่อลูป | หลักฐาน | สถานะ |
|:--:|:-----|:-------------:|:--------|:-----:|
| **B1** | Verdict fail-open ของ `pipeline_executor` | สูง — ลูปจะ "ผ่าน" งานที่ล้มเหลว | `pipeline_executor.py:58, 62, 93–105` · `runner.py:27–28` · `verdict_log.py:49–57` | 🟢 fixed `c55c065` (2026-12-08) · CTO ตรวจรับ 2026-12-15 (EX-2): `pipeline_executor.py:110-151,161-234` · `runner.py:26-32` · `verdict_log.py:49-64` · `tests/test_pipeline_executor.py:65-159` · `tests/test_verdict_log.py:80-103` |
| **B2** | `auto_qa_gate` ผ่านได้เมื่อถอด coverage ไม่ได้ | กลาง — เกณฑ์ coverage ถูกข้ามเงียบ | `auto_qa_gate.py:164–175` | 🟢 fixed `c55c065` (2026-12-08) — fail-closed (CTO decision 2026-12-15) · `auto_qa_gate.py:180-191` · `tests/test_auto_qa_gate.py:33-47` (locked) · default threshold 9 = `08d09a9` |
| **B3** | Non-task message ถูก dequeue แล้วทิ้ง | ❓ ต้องยืนยันเจตนา | `pipeline_executor.py:46–53` · `central_bus/queue.py:121–143` | 🟢 fixed `6994dac` (2026-12-08) — filter/park intent (CTO OQ3 2026-12-15) · `pipeline_executor.py:57-108,153-159` · `queue.py:201-239` · `tests/test_pipeline_executor.py:226-264` · `central_bus/tests/test_queue.py:254-...` |
| **B4** | Task หายเมื่อ `_dispatch` raise (เช่น timeout) | กลาง — งานถูก pop แล้วไม่มี retry/dead-letter | `pipeline_executor.py:48, 57, 89, 99` · `runner.py:30–33` · `queue.py:143` | 🟢 fixed `6994dac` (2026-12-08) · `pipeline_executor.py:110-124` · `queue.py:242-258` · `tests/test_pipeline_executor.py:267-316` · `central_bus/tests/test_queue.py:263-288` |
| **B5** | `restart-solocorp.sh` ตรวจ health ผิด endpoint + `pkill` ไม่ถาม | กลาง (ops) | `restart-solocorp.sh:7–8, 14` · `central_bus/main.py:868` | 🟢 fixed `6994dac` (2026-12-08): systemd unit first · `/v1/health` · `pkill` only `--yes` · wait ≤30s + real exit code · test `tests/test_restart_solocorp_script.py` · CTO ตรวจรับ 2026-12-15 (EX-2) |

> **อัปเดต 2026-12-15 (CTO EX-2):** B1–B4 ถูกแก้ในโค้ดแล้วที่ `c55c065`/`6994dac` (2026-12-08) หลังเอกสารร่าง — §4.1 ด้านบน (ฉบับร่าง) บันทึกสถานะ ณ HEAD `4b0fc69`; คอลัมน์สถานะถูกอัปเดตเป็น 🟢 fixed ตาม CTO EX-2 แล้ว; หลักฐานการตรวจ: `bus/evidence/2026-12-15/ex2-cto-registry-signoff-2026-12-15.md`

### 4.2 B1 — Verdict fail-open (บั๊กหลักที่ Owner brief ระบุ)

#### เส้นทางการไหลของความผิดพลาด (ทุกขั้นมีหลักฐาน)

1. **CLI ล้ม/ไม่มี CLI → `_dispatch` คืนสตริง error**
   - hermes: รับผลเฉพาะ `returncode == 0` และไม่ขึ้นต้น `"Error:"` (`pipeline_executor.py:93`) — เช็กแบบ case-sensitive
   - claude: รับ `stdout/stderr` โดย **ไม่ตรวจ returncode เลย** (`pipeline_executor.py:96–102`)
   - ไม่มี CLI ทั้งคู่: `ERROR: no CLI runner available (...)` (`pipeline_executor.py:104–105`)
2. **`run()` ไม่แยกผลลัพธ์**: append ทุกผลลัพธ์เป็นงานที่รันแล้ว (`pipeline_executor.py:57–58`) แล้วห่อด้วย `"✅ pipeline_executor ran N tasks"` (`pipeline_executor.py:62`)
3. **`Loop.execute()`**: บันทึก `success=True` (`runner.py:27`) แล้ว `append_verdict(..., infer_verdict(result), ...)` (`runner.py:28`)
4. **`infer_verdict`** เช็กเฉพาะ `⏭` → SKIP, `⚠️`/`❌` ใน 50 ตัวอักษรแรก → FAIL, นอกนั้น → **PASS** (`verdict_log.py:49–57`)

→ สตริงที่ขึ้นต้นด้วย `✅` (หรือ `ERROR: ...` ที่ส่งมาตรง ๆ) ได้ verdict **PASS** ✅ ยืนยันจากโค้ด

**Variants ที่ต้องรวมในเทสต์เดียวกัน:**
- hermes `rc=0` แต่ output ว่าง → `output = ""` ถือว่าสำเร็จ ไม่ fallback claude (`pipeline_executor.py:92–94`) → รายงาน "ran N tasks" โดย artifact ว่าง
- `"Error:"` (hermes check) กับ `"ERROR:"` (fallback marker) เป็นคนละชุดตัวอักษร (`pipeline_executor.py:93` vs `:105`)

#### สถานะหลักฐานใน log จริง
- `bus/verdicts/*.jsonl`: รายการ `pipeline_executor` ล่าสุด (ถึง 2026-12-08) เป็น `NOT_DUE`/`SKIP` (queue ว่าง) ทั้งหมด → **❓ ยังไม่พบ instance ของ PASS ที่มาจาก error ในบันทึกที่มี** (สาขา error ยังไม่ถูกกระตุ้น) — ไม่ได้แปลว่าบั๊กไม่มี เพราะยืนยันจากโค้ดแล้ว

#### เกณฑ์ว่าการแก้จะถือว่าสำเร็จ (acceptance criteria)

1. **Verdict ต้องเป็น FAIL/SKIP ตามจริง:**
   - งานที่ CLI ล้ม/ไม่มี CLI → **FAIL** (ไม่ใช่ SKIP เพราะมีงานที่พยายามรันแล้วล้ม)
   - "queue empty" → **SKIP คงเดิม** (`⏭` ต้องยังเป็น SKIP)
2. **มีเทสต์ถดถอยที่ล้มก่อนแก้และผ่านหลังแก้:**
   - เสนอ: `test_infer_verdict_error_is_not_pass` → `infer_verdict("ERROR: no CLI runner available") != "PASS"` (ใน `tests/test_verdict_log.py`)
   - เสนอ: `test_pipeline_executor_error_not_wrapped_green` → mock subprocess ให้ CLI ล้ม แล้วผล `PipelineExecutorLoop.run()` ต้องไม่ขึ้นต้น `✅` (ต้องมี test ใหม่ของ loop_runner ซึ่งวันนี้ไม่มีเลย)
3. **ไม่เปลี่ยนพฤติกรรม PASS ของงานที่สำเร็จจริง:** เทสต์เดิม `test_infer_and_fingerprint` (`tests/test_verdict_log.py:67–72`) ต้องเขียวทั้งก่อนและหลัง
4. **แก้ครบทุกชั้นที่ทำให้ fail-open:** อย่างน้อย (a) executor ไม่รายงาน `✅` เมื่อล้ม (หรือ raise ให้ runner จัดการ FAIL) และ (b) `infer_verdict` ไม่ตี error เป็น PASS — หรือพิสูจน์ด้วยเทสต์ว่าชั้นเดียวพอ
5. **ไม่แก้เทสต์เดิมให้อ่อนลง** (§2.7)

### 4.3 B2–B5 รายละเอียดสั้น

**B2 — `auto_qa_gate` ผ่านได้โดยไม่มีตัวเลข coverage** ✅
- `auto_qa_gate.py:164–175`: ถ้า `coverage_pct is None` → `passed = result["returncode"] == 0` (ไม่เทียบ threshold) เกิดได้เมื่อ `.coverage.json` ไม่มี/parse ไม่ได้
- หมายเหตุ: coverage scope = `central_bus` เท่านั้น (`pytest.ini:4`) → เลข 9% ไม่ได้วัดทั้ง repo
- ❓ ต้องตัดสินว่า fallback นี้ตั้งใจหรือควร FAIL-closed — ยังไม่ตัดสินในเอกสารนี้ → ✅ resolved 2026-12-15 (CTO EX-2): fail-closed

> **CTO decision 2026-12-15 (EX-2):** B2 = **fail-closed** — coverage `None`/parse ไม่ได้ → FAIL (exit 1) ไม่มี documented-behavior exception (implement `c55c065`, `workers/auto_qa_gate.py:180-191`; locked test `tests/test_auto_qa_gate.py:33-40`)

**B3 — Non-task message ถูก dequeue แล้วทิ้ง** ✅ (โค้ด) / ❓ (เจตนา) → ✅ resolved 2026-12-15 (CTO EX-2): filter + preserve
- `pipeline_executor.py:46–53`: dequeue แล้วถ้า `type != 'task'` หรือ description ว่าง → `continue` โดยไม่ requeue
- `queue.dequeue` เขียน offset ไปแล้ว (`central_bus/queue.py:121–143`) → message หายจากคิว
- ถ้า HANDOFF/GOVERNANCE ใช้คิวไฟล์เดียวกันจริง = ข้อมูลหาย ต้องยืนยันกับ Engineering → ✅ ยืนยันแล้ว 2026-12-15 (CTO EX-2): `webhook_receiver` enqueue `type="HANDOFF"` เข้า JSONL queue เดียวกัน (`central_bus/webhook_receiver.py:16,67,149,205`) — ข้อมูล HANDOFF หายจริงก่อน fix

> **CTO decision 2026-12-15 (EX-2, OQ3):** เจตนา = **filter + preserve (ไม่ requeue)** — non-task ไม่ถูก consume; ถ้าบล็อก task → park ที่ `bus/queue/parked.jsonl` (implement `6994dac`) · impact ยืนยันแล้ว: `webhook_receiver` enqueue HANDOFF เข้า JSONL queue เดียวกัน (`central_bus/webhook_receiver.py:16,67,149,205`)

**B4 — Task หายเมื่อ `_dispatch` raise** ✅
- `pipeline_executor.py:48` dequeue → `:57` `_dispatch` → timeout ที่ `:89` (300s) หรือ `:99` (120s) raise `TimeoutExpired`
- ไม่มี `try/except` ใน executor → `runner.py:30–33` บันทึก FAIL แล้ว re-raise แต่ message ถูก pop ไปแล้ว (`queue.py:143`) → ไม่มี retry/dead-letter
- ผล: งานหายจากคิว พร้อม FAIL เพียงบรรทัดเดียว

**B5 — `restart-solocorp.sh` ตรวจผิดและไม่ถาม** 🟢 fixed `6994dac` (2026-12-08)
- ของเดิม (ประวัติ): `restart-solocorp.sh:14`: curl `http://127.0.0.1:8099/health` — route นี้ไม่มี (busd มีเฉพาะ `/v1/health`: `central_bus/main.py:868`) และ `|| echo "busd check done …"` ทำให้ output ดูเหมือนผ่าน
- ของเดิม (ประวัติ): `restart-solocorp.sh:7–8`: `pkill -f` โดยไม่ยืนยันก่อน
- **แก้แล้ว:** commit `6994dac` — restart ผ่าน systemd user unit `solocorp-bus` ก่อน, fallback nohup, `pkill` เฉพาะเมื่อ `--yes` (ไม่ใส่ = exit 3), wait `/v1/health` ≤30s และคืน exit code จริง; มี regression test `tests/test_restart_solocorp_script.py`
- ❌ ห้ามใช้สคริปต์นี้เป็นหลักฐานสุขภาพของ rollback (§3.5)

---

## 5. เกณฑ์ออกจากระยะ 2

### กลุ่ม A — เกณฑ์เริ่มงานแก้บั๊ก (Owner สั่งว่าเมื่อเอกสารเสร็จแล้วจึงเริ่ม)

| # | เกณฑ์ | หลักฐานขั้นต่ำ | สถานะ | รอใคร |
|:-:|:------|:---------------|:-----:|:------|
| EX-1 | เอกสารครบ 3 ฉบับ (FOUNDATION · WORKFLOW MAP · เอกสารนี้) ผ่านการอ่านของ CEO/CTO | ลิงก์ 3 ไฟล์ + ความเห็น | ✅ ปิดแล้ว 2026-12-15: CEO + CTO อ่านครบ 3 ฉบับ (`bus/evidence/2026-12-15/ex1-ceo-read-3-docs-2026-12-15.md` · `ex1-cto-read-3-docs-2026-12-15.md`) + QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`) | ปิดแล้ว (CEO/CTO) |
| EX-2 | ทะเบียน B1–B5 ผ่านการตรวจของ CTO มีลำดับแก้ + เจ้าของ | §4 + CTO อนุมัติ | ✅ CTO sign-off 2026-12-15 — `bus/evidence/2026-12-15/ex2-cto-registry-signoff-2026-12-15.md` + QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`) | ปิดแล้ว (CTO) |
| EX-3 | B1 มี regression test เขียนไว้ (fail ก่อนแก้) | ไฟล์เทสต์ + log แดง | ✅ ปิดแล้ว 2026-12-15: tests `tests/test_pipeline_executor_verdict.py` (branch `test/b1-verdict-fail-open-red`, commit `789ce32`) · red บน pre-fix `358977e` = 9 failed / 6 passed exit 1 · green บน HEAD (`db32287`) = 15 passed exit 0 · log `bus/evidence/2026-12-15/ex3-b1-red-test-log-2026-12-15.txt` · QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`) | ปิดแล้ว (QA ตรวจรับ) |

> **QA verify 2026-12-15 (EX-1/EX-2/EX-3 PASS):** `bus/evidence/2026-12-15/qa-verify-ex1-ex2-ex3-2026-12-15.md` (sha256 `f4b7e5cb3d74d77f64b8e505cfa91376054ac37df824607012ecaff3f29a1d80`) — independent QA checker, maker ≠ checker · EX-1 เอกสาร 3/3 sha256 ตรง · EX-2 ancestry 3 commits + 53 passed exit 0 · EX-3 green 15 passed exit 0 / red 9 failed 6 passed exit 1 บน `358977e` · **ไม่ครอบคลุม EX-8**

### กลุ่ม B — เกณฑ์เริ่มทดสอบแบบครบลูป (เมื่อ "2 ทาง" เคลียร์)

| # | เกณฑ์ | หลักฐานขั้นต่ำ | สถานะ | รอใคร |
|:-:|:------|:---------------|:-----:|:------|
| EX-4 | **X4 มีคำตัดสิน/interim ruling** (มาตรฐาน coverage เดียว) | ADR-029 อัปเดตสถานะ | ✅ ตัดสินแล้ว 2026-12-08 (Owner): ยึด 9% เป็นพื้นก่อน ยกทีละโมดูลผ่าน ADR; วันนี้ยังไม่ขึ้น 80% · ✅ implement 2026-12-15: ADR-029 addendum + `workers/qa_signoff_gate.py` + `sop/SOP-04-deploy.md` (9% floor) | ปิดแล้ว |
| EX-5 | **X5 มีคำตัดสิน** (`/deploy` ผูก `qa_signoff_gate` หรือประกาศไม่ใช้) | ADR-029 + `opencode.jsonc` | ✅ ตัดสินแล้ว 2026-12-08 (CEO): `/deploy` ต้องเรียก QA gate มาตรฐานเดียวกับ CI · ✅ implement `23eedcc` (`scripts/deploy-qa-gate.py` + `opencode.jsonc`) | ปิดแล้ว |
| EX-6 | baseline เขียวถูกบันทึกพร้อมหลักฐาน §2.8 | `bus/evidence/<date>/qa-baseline-*.json` | ✅ บันทึกแล้ว 2026-12-15: `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` (sha256 `e0524720…`) — CI run `49402868111` บน main `2c966bd` (latest green run on main; `d43d05e` CI แดงจาก docs_drift pre-existing ที่แก้ใน PR นี้): 2544 passed · 0 failed · 7 skipped · 3 deselected (`live`) · coverage 79.0% (central_bus scope · เทียบ 9% CI floor · ±0.5% ตาม §2.8) · exit 0 ทั้ง 2 คำสั่ง · **✅ CTO/QA ตรวจรับ 2026-12-15** | ✅ ปิดแล้ว (ผู้ตรวจ CTO/QA) |
| EX-7 | locked-test + flaky + forbidden list ประกาศใช้ | เอกสาร policy/ADR | ✅ performed 2026-12-15 (CEO L4): policy `docs/plans/TEST-TRUST-POLICY-v1.0.md` **DECLARED / ACTIVE** · locked candidates 7 รายการอนุมัติ → `tests/locked-tests.txt` (`owner=cto-qa`) · OQ1 resolved = `tests/locked-tests.txt` owner CTO/QA · infra: `pytest.ini` markers `locked`/`flaky` + guard `tests/test_test_policy.py` · **CI enforcement implemented 2026-12-15** (`validate-locked-tests.py` + PR diff gate `validate-locked-diff.py`; `@pytest.mark.locked` ครบ 7) · Q5 ✅ 2026-12-08 · **✅ CTO/QA ตรวจรับ 2026-12-15** (follow-up: push-to-main diff gate) | ✅ ปิดแล้ว (ผู้ตรวจ CTO/QA) |
| EX-8 | red→green บังคับใน `plan.md` + ตัวอย่างจริง 1 ครั้ง | log แดงก่อน/เขียวก่อน + PR | ✅ ปิดแล้ว 2026-12-15 (PR #228): บังคับใน `plan.md` (`docs/templates/loop/plan.md` §3.1 + G3 checklist · FOUNDATION §3.1 ข้อ (8)) + ตัวอย่างจริง retrospective EX-3 (PR #226 `36581b1`; red `358977e` 9F/6P exit1 → green `db32287` 15P exit0; evidence `ex8-red-green-example-2026-12-15.md`) · **QA verify PASS** (`qa-verify-ex8-2026-12-15.md` sha256 `9a2b2481…9a21`) · หมายเหตุ: ยังไม่เคยมี prospective test→fix cycle ใต้ template ใหม่ — prospective cycle แรกจะบันทึกในงานแก้บั๊กถัดไป | ปิดแล้ว (QA ตรวจรับ) |
| EX-9 | rollback runbook 3 เส้นอยู่ใน `docs/runbooks/` ตาม §3 | 3 ไฟล์ | ✅ ครบ 3 ไฟล์ 2026-12-15: `docs/runbooks/rollback-config-deploy.md` · `docs/runbooks/rollback-mcp-restart.md` · `docs/runbooks/rollback-app-busd-restart.md` (owner Q11 · authority Q2 · RTO rehearsal 2026-12-08: A 654 ms · B 1448.7 ms · C busd 1049 ms / app 1058 ms · ระบุ limits ที่ยัง unrehearsed) · **✅ CTO/QA ตรวจรับ 2026-12-15** | ✅ ปิดแล้ว (ผู้ตรวจ CTO/QA) |
| EX-10 | rehearsal ครบ 3 เส้นบนงานทดลอง พร้อม RTO + exit code + หลักฐาน state กลับได้ | `bus/evidence/` ต่อเส้น | ✅ ครบ 2026-12-15 — 2026-12-08 isolated 3/3 PASS (RTO A 654 ms · B 1449 ms · C busd 1049 / app 1058 ms; `bus/evidence/2026-12-08/rollback-rehearsal/`) · 2026-12-15 ปิด 3 ข้อที่ขาดบนของจริง: **(A)** `git revert --no-edit` บน temp worktree/branch จริง (probe `8f3eed7` → revert `160970c`) PASS — 17 ms, exit 0, sha256 กลับ baseline, `git diff b98222f HEAD` ว่าง, validate rc 0 · **(B)** host-level reconnect จริงผ่าน `opencode api post …/connect` บน temp location (worktree ชั่วคราว): kill pid 197095 (`restart-mcp.sh --kill-pids` 1768 ms) → host `failed` → connect 1445 ms → new pid 198701 `connected` → tool call จริง `axis_status` ผ่าน host session PASS (**sum of kill+connect durations = 3213 ms** [kill 1768 + connect 1445]; wall-clock ระหว่าง `t_kill0`→`t_reconnect1` = ~11.1 s เพราะมี gap ตรวจ `/api/mcp` ระหว่างนั้น — ไม่ใช่ end-to-end RTO; cleanup procs กลับ 29 = 10/10/9) · **(C)** systemd unit จริง `solocorp-bus.service` ผ่าน `scripts/restart-solocorp.sh --yes` — MainPID 1191→201684, exit 0, RTO health OK **1825 ms**, facts 255/`queue_pending 0`/version 0.6.2 เดิม, journal ไม่มี traceback · หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/` (gitignored ตาม Q4) · ยังเหลือ: app `:8766` restart บน process จริง (app ไม่ได้รันตอนซ้อม; isolated 2026-12-08 เป็นหลักฐาน) · host ยังมี runtime location entry `/tmp/opencode/ex10-mcp-loc` ค้าง (API 200, ไม่มี procs/axis servers — runtime state ของ host ไม่มีผลต่อ function) · **✅ CTO/QA ตรวจรับ 2026-12-15** | ✅ ปิดแล้ว (ผู้ตรวจ CTO/QA) |
| EX-11 | เจ้าของ rollback path ต่อเส้นระบุชื่อได้ | Q11 ตอบ หรือ CEO มอบหมาย | ✅ Q11 ตัดสินแล้ว 2026-12-08 (Owner): CTO รับผิดชอบรวม · SRE นำ app/busd · DevOps นำ config/MCP · Incident Commander ประสานเมื่อเกิดเหตุ | Owner (ตอบแล้ว) · CTO รับต่อไป |
| EX-12 | Q2 ตอบ (หรือ interim ruling) สำหรับส่วนฉุกเฉินของ runbook | บันทึกคำตัดสิน | ✅ ตัดสินแล้ว 2026-12-08 (Q2 = hybrid): CEO on-call สั่งได้เฉพาะเส้นทางที่ซ้อมแล้วและไม่ทำลายข้อมูล + แจ้ง Owner ทันที; กระทบข้อมูล/ย้อนไม่ได้ = Owner อนุมัติ; หลักฐานก่อน/หลัง + ผู้สั่งใน audit trail | Owner (ตอบแล้ว) |

**กฎ:** ห้ามข้ามข้อ EX-4/EX-5 ไปประกาศ "เขียว" มาตรฐานเดียว (ทั้งคู่มีคำตัดสินแล้ว 2026-12-08) · ห้าม deploy เองก่อน EX-9–EX-12 (EX-11 และ EX-12 ตอบแล้ว 2026-12-08; EX-9 ครบแล้ว 2026-12-15; EX-10 ครบแล้ว 2026-12-15 + CTO/QA ตรวจรับ 2026-12-15 (EX-6/7/9/10 PASS)) · เมื่อกลุ่ม B ครบ → จึงเริ่มทดสอบแบบครบลูปและประเมินผลด้วยหลักฐาน ไม่ใช่ความมั่นใจ

> **QA verify 2026-12-15 (EX-8 PASS):** `bus/evidence/2026-12-15/qa-verify-ex8-2026-12-15.md` (sha256 `9a2b24816c77f15295f0014b12dde7407557a7d4271c25b25478c34830909a21`) — independent QA checker, maker ≠ checker · รับ retrospective example (reproducible: test เดียวกัน red บน `358977e` 9F/6P exit 1 → green `db32287` 15P exit 0) · observation: ยังไม่เคยมี prospective test→fix cycle ใต้ template ใหม่ — แนะนำบันทึกครั้งแรกในงานแก้บั๊กถัดไป

### CTO/QA sign-off — 2026-12-15 (EX-6 · EX-7 · EX-9 · EX-10)

**Verdict: ✅ PASS ทั้ง 4 ข้อ** — independent QA checker (QA function under CTO, ADR-041; maker = Engineering) · หลักฐาน `bus/evidence/2026-12-15/cto-qa-signoff-EX-6-7-9-10-2026-12-15.md` · **ไม่ครอบคลุม EX-1/EX-2/EX-3/EX-8**

| EX | สิ่งที่ผู้ตรวจยืนยันจาก disk/CI |
|:--|:--|
| EX-6 | `qa-baseline-2c966bd.json` sha256 `e0524720…29d75` · §2.8 ฟิลด์ครบ · internal hashes ตรง (test-output `d14953a3…` · gate-output `6a9527df…` · gate-json `eb6f953d…`) · CI run `49402868111` success บน `2c966bd` · log `2544 passed, 7 skipped, 3 deselected` · coverage 79.0% central_bus vs 9% floor |
| EX-7 | policy ACTIVE · `tests/locked-tests.txt` 7 entries · `@pytest.mark.locked` 7/7 · `pytest -m locked --collect-only` 7/2392 · `validate-locked-tests.py` OK · guard `tests/test_test_policy.py` 9 passed · CI diff gate ran green on PR #221 |
| EX-9 | 3 runbooks (101/101/116 L) — Q11 owner · Q2 hybrid · triggers · steps · verification · RTO + evidence pointer · §8 unrehearsed list · helper ที่อ้างถึงมีจริง |
| EX-10 | `SHA256SUMS.txt` 61/61 OK (ก่อนเพิ่ม sign-off) · `rollback-rehearsal/sha256sums.txt` 56/56 OK · A exit 0 / 17 ms / diff ว่าง · B 1768+1445=3213 ms (wall 11.1 s) pid 197095→198701 tool call จริง PASS · C 1191→201684 / RTO 1825 ms / exit 0 · honesty: app `:8766` real-process restart ยัง unrehearsed |

**Minor follow-ups (ไม่บล็อกการรับรอง):** EX-7 diff gate รันเฉพาะ `pull_request` (push to main ไม่ผ่าน label gate) · EX-9 §4 RTO reference ยังเป็นตัวเลข 2026-12-08 (แก้แล้ว 2026-12-15) · EX-6 baseline เป็น point-in-time — อ้าง 79.0% เป็น "วันนี้" ต้องบันทึก baseline ใหม่ · EX-10 path A/B ไม่มี script แยก

---

## 6. คำถามที่ยังเป็นของ Owner (เฉพาะที่กระทบระยะ 2)

อ้างจาก `SDLC-LOOP-FOUNDATION-v0.1.md` §11 · **สถานะ 2026-12-08: Q2, Q3, Q4, Q5, Q11 ได้รับคำตัดสินจาก Owner แล้ว (✅)** · เพิ่ม Q12 (retention ของหลักฐาน) ที่กระทบระยะ 2 · รายละเอียดการเข้าถึง/ย้าย git ยังเปิด

| # | คำถาม | กระทบอะไรในระยะ 2 | ถ้าไม่ตอบ | สถานะ |
|:-:|:------|:-------------------|:----------|:-----:|
| **Q2** | ใครสั่ง rollback ได้ตอนฉุกเฉิน | §3.6 · ส่วน "ฉุกเฉิน" ของ runbook ทั้ง 3 เส้น | — (ตอบแล้ว) | **✅ ตัดสินแล้ว 2026-12-08 (Owner): hybrid** — CEO on-call สั่ง rollback ได้เองเฉพาะเส้นทางที่ซ้อมแล้วใน runbook และไม่ทำลายข้อมูล (config deploy, app/busd restart, MCP reconnect) แล้วแจ้ง Owner ทันที · rollback ที่กระทบข้อมูลหรือย้อนไม่ได้ต้องรอ Owner อนุมัติเสมอ · ทุกครั้งบันทึกหลักฐานก่อน/หลัง + ผู้สั่งใน audit trail |
| **Q3** | เพดาน cost/จำนวนรอบต่อ intent | ขอบเขตการทดสอบครบลูป (กี่รอบ กี่ token) | เพดานกว้างเกิน = ค่าใช้จ่ายเกิน; แคบเกิน = ทดสอบไม่ครบ | **✅ ตัดสินแล้ว 2026-12-08 (Owner): ใช้เพดานชั่วคราวที่เสนอระหว่างช่วงเร่งพัฒนา และต้องมีเพดานจริงเมื่อเริ่มใช้งานจริงจัง** (ตัวเลขละเอียดยัง calibrate) |
| **Q4** | Audit trail เก็บที่ไหน (git vs Central Bus) | ที่เก็บหลักฐาน test/rollback (§2.8) | — (ตอบแล้ว) | **✅ ตัดสินแล้ว 2026-12-08 (Owner): Central Bus ก่อนในช่วงแรก** — audit trail ทั้งหมดเก็บใน Central Bus (JSONL append-only) ยังไม่ผลักเข้า git ในระยะแรก · evidence bundle คงอยู่ใต้ `bus/evidence/` โดยไม่ `git add -f` ในช่วงนี้ · retention และการย้ายไป git ภายหลังยังเป็นคำถามเปิด ❓ → **อัปเดต 2026-12-08: retention ตัดสินแล้วที่ Q12 (90 วัน); การย้ายเข้า git ภายหลังยังเปิด** |
| **Q5** | CyberSec มี veto หรือ advisory | ว่า security finding เป็น blocker ของ test trust หรือไม่ | ไม่รู้ว่า High/Critical finding block ได้ไหม | **✅ ตัดสินแล้ว 2026-12-08 (Owner): veto เฉพาะระดับ High–Critical; ระดับกลางดูเป็นรายกรณีตามเกณฑ์ที่รับได้** |
| **Q11** | DevOps/SRE สังกัดไหน | เจ้าของ rollback runbook + การซ้อม | ไม่มีคนรับผิดชอบการซ้อมจริง | **✅ ตัดสินแล้ว 2026-12-08 (Owner): CTO รับผิดชอบรวม · SRE นำเส้น app/busd · DevOps นำ config/MCP · Incident Commander ประสานเมื่อเกิดเหตุ** |
| **Q12** | เก็บ audit trail นานเท่าไร และใครเข้าถึงได้ | §2.3/§2.8 ที่เก็บ evidence | หลักฐานถูกลบเร็วเกินไป / ไม่มีระบบเตือนก่อนลบ | **✅ ตัดสินแล้ว 2026-12-08 (Owner): เก็บ 90 วัน + ต้องมีระบบแจ้งเตือนล่วงหน้า 7 วันและ 1 วัน (พร้อมจำนวน/ขนาด ให้เลือกเก็บต่อหรือลบ ห้ามลบเงียบ ๆ)** — **อัปเดต 2026-12-15:** มีเครื่องมือรายงาน `scripts/evidence-retention.py` (report-only, ยังไม่ลบจริง) + `docs/runbooks/EVIDENCE-RETENTION.md`; นโยบายลบจริง/การเข้าถึงยังเปิด ❓ |

> หมายเหตุ Q11: roster วันนี้มี specialist `sre`, `devops-automator`, `incident-response-commander` ในทีม CTO แล้ว (`profiles/cto/cto.md` · `config/departments.json`) — เป็นข้อเท็จจริงประกอบ ไม่ใช่คำตอบแทน Owner

---

## 7. Assumptions

| # | Assumption | หลักฐาน / วิธีตรวจ |
|:-:|:-----------|:-------------------|
| A1 | เลขบรรทัดในเอกสารนี้อ้าง ณ HEAD `4b0fc69` (2026-12-08) | `git log --oneline -1` ตอนอ่าน |
| A2 | production ของ AXIS = เครื่องนี้ (local-first) ไม่มี staging/prod แยก | สืบทอดจาก `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` A2 · `scripts/start-services.sh` · ไม่พบ deployment workflow |
| A3 | busd อยู่ใต้ `solocorp-bus.service` ณ วันนี้ | ตรวจ 2026-12-08: `MainPID=1175`, `ActiveState=active`, health ok (อ่านอย่างเดียว) — ❓ อาจเปลี่ยนได้ runbook จึงต้องตรวจก่อนทุกครั้ง |
| A4 | สถานะ branch protection ของ GitHub ไม่ทราบ | ค้น repo ไม่พบ → ❓ ไม่มีหลักฐาน |
| A5 | ~~เอกสาร SDLC ทั้ง 3 ฉบับยังไม่ commit~~ → docs ถูก commit แล้ว (`8d60e73`, 2026-12-08) | `git status` แสดง `?? docs/plans/SDLC-*.md` (ณ 2026-12-08) → อัปเดต 2026-12-15: `git log --oneline -- docs/plans/SDLC-*.md` → `8d60e73` |
| A6 | งานนี้เพิ่มไฟล์เดียว (`docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`) ไม่แตะ working tree เดิม | `git status` ก่อน/หลัง |

## 8. Open questions ของเอกสารนี้ (ไม่ใช่ของ Owner)

| # | คำถาม | ใครตอบ | สถานะ |
|:-:|:------|:-------|:-----:|
| OQ1 | ใครเป็นเจ้าของ locked-test manifest และเก็บที่ไหน (`tests/` vs `bus/evidence/`) | CTO/QA | ✅ resolved (CEO 2026-12-15): `tests/locked-tests.txt` · owner CTO/QA |
| OQ2 | B1 แก้ด้วยทางใด: executor คืน marker ล้ม (⚠️/❌) หรือ raise แล้วให้ runner จัดการ FAIL | CTO | ✅ resolved 2026-12-15 (CTO, EX-2): executor คืน marker ล้ม (⚠️ header + ❌ ต่อรายการ) เป็นกลไกหลัก — ไม่ raise เป็นกลไกหลัก; ชั้นบังคับครบ = executor marker + infer_verdict ERROR→FAIL + runner success=(verdict != "FAIL") |
| OQ3 | B3 เจตนาคือกรองทิ้งหรือ requeue | Engineering/CTO | ✅ resolved 2026-12-15 (CTO, EX-2): filter + preserve (ไม่ requeue) — ไม่ consume ถ้าไม่มี runnable ตามหลัง; park (`bus/queue/parked.jsonl`) เมื่อบล็อก task |
| OQ4 | RTO ขั้นต่ำที่ยอมรับได้ต่อ rollback path (ยังไม่มีตัวเลขใน repo) | CTO + Owner | เปิด — เจ้าของคำตอบคือ CTO ตาม Q11 ✅; ตัวเลขยังไม่มี |
| OQ5 | Coverage scope ควรเป็น `central_bus` ต่อหรือทั้ง repo (กระทบ baseline) | Owner (เกี่ยว X4) | เปิดบางส่วน — X4 ✅ 2026-12-08: ยึด 9% เป็นพื้นก่อน ยกทีละโมดูลผ่าน ADR; ยังไม่มี target ต่อโมดูล |

---

## 9. References

**หลักฐานเกณฑ์เทสต์**
- `.github/workflows/ci.yml` (test step 108–111 · gate 117–121 · result 136–140)
- `workers/auto_qa_gate.py` · `workers/qa_signoff_gate.py`
- `sop/SOP-04-deploy.md` · `decisions/ADR-029-rules-sop-logic-conflicts.md`
- `pytest.ini` · `.coveragerc` · `AGENTS.md`

**หลักฐาน loop_runner / บั๊ก**
- `loop_runner/loops/pipeline_executor.py` · `loop_runner/runner.py` · `loop_runner/verdict_log.py`
- `tests/test_verdict_log.py` · `bus/verdicts/*.jsonl`
- `central_bus/queue.py`

**หลักฐาน rollback / ops**
- `scripts/restart-mcp.sh` · `scripts/start-services.sh` · `scripts/restart-solocorp.sh`
- `docs/runbooks/registry-schema-rollback.md`
- `docs/STATUS.md` §5 (runtime ops) · `bus/evidence/2026-11-23/deploy-wave1/` (DEPLOY-REPORT · STOPPED-report · health JSON)
- `central_bus/main.py` (`/v1/health`) · `axis_mcp/runtime_freshness.py` (`restart_required`)

**เอกสารแผนที่เกี่ยวข้อง**
- `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` (Product)
- `docs/plans/SDLC-LOOP-WORKFLOW-MAP-v0.1.md` (Workflow Architect)
- `docs/templates/loop/{intent,spec,plan,axis-memory}.md`

---

## สรุป SPEC (ระยะ 2)

- **Trigger:** เอกสารระยะ 1 เสร็จ + Owner อนุญาตให้เริ่มระยะ 2 (งานเอกสาร)
- **Actors:** CTO (เจ้าของรวมตาม Q11 ✅) · QA · CyberSec · SRE (นำเส้น app/busd) · DevOps (นำ config/MCP) · Incident Commander (ประสานเมื่อเกิดเหตุ) · Engineering · CEO · Owner (คำถาม L5 เท่านั้น)
- **Steps:** 6 ส่วน — วัตถุประสงค์ → test trust → rollback trust → ทะเบียนบั๊ก B1–B5 → เกณฑ์ออก → คำถาม Owner
- **Failure classes ที่ครอบ:** flaky (§2.6) · แก้เทสต์กลบ (§2.7) · fail-open verdict (B1) · coverage ข้ามเงียบ (B2) · message/task หายจากคิว (B3/B4) · ops script ตรวจผิด (B5) · rollback แยกตาม 3 เส้น (§3)
- **Handoff contracts:** red→green (§2.5) · evidence bundle (§2.8, เก็บที่ Central Bus ตาม Q4 ✅) · rollback runbook 3 เส้น (§3.3–3.5) · emergency authority (Q2 ✅ hybrid: ซ้อมแล้ว+ไม่ทำลายข้อมูล CEO on-call สั่งได้ + แจ้ง Owner; กระทบข้อมูล = Owner อนุมัติ) · QA gate ที่ `/deploy` (X5 ✅ implement `23eedcc`) · เจ้าของ rollback path (Q11 ✅)
- **Cleanup inventory:** หลักฐานใน `bus/evidence/` (retention 90 วันตาม Q12 ✅ · เครื่องมือรายงาน `scripts/evidence-retention.py` report-only 2026-12-15 — การลบจริงยังไม่เปิด) · `.coverage.json` (gitignored) · `bus/verdicts/*.jsonl` · log ชั่วคราว `/tmp/*.json` (ควรลบหลังใช้)
- **คำตัดสินที่บันทึกแล้ว 2026-12-08:** X4 = 9% floor ก่อน ยกทีละโมดูลผ่าน ADR (ไม่ขึ้น 80% วันนี้) · X5 = `/deploy` เรียก QA gate มาตรฐานเดียวกับ CI (implement `23eedcc`) · Q1 = 30% ต้องเข้าแก้ไข / 50% วิกฤต เรียก Owner+CEO · Q3 = เพดานชั่วคราวก่อน เพดานจริงเมื่อใช้จริงจัง · Q5 = CyberSec veto เฉพาะ High–Critical · Q6 = ไม่ตั้ง bypass ล่วงหน้า · Q7 = CTO+CEO ทบทวน `Axis.md` รายเดือน (+automation รอ implement) · Q8 = เริ่มกับ SoloCorp App · Q9 = CEO ประเมิน small change path · Q10 = reviewer pool ตามข้อเสนอเดิม · Q11 = CTO รวม / SRE app-busd / DevOps config-MCP / IC ประสาน · Q12 = retention 90 วัน (+ report-only tool 2026-12-15)
- **สถานะ implement 2026-12-15:** X4 ✅ (`workers/qa_signoff_gate.py` + `sop/SOP-04-deploy.md` = 9% floor) · X5 ✅ (`23eedcc`) · Q12 ✅ report-only tool `scripts/evidence-retention.py` + `docs/runbooks/EVIDENCE-RETENTION.md` · ADR-029 addendum 2026-12-15 · EX-6 ✅ baseline `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` · EX-9 ✅ runbook 3 ไฟล์ใน `docs/runbooks/` · EX-10 ✅ 2026-12-15 rehearsal ครบ 3 เส้น (git revert จริง · host reconnect จริง · systemd unit จริง; หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/`) · EX-7 ✅ policy ACTIVE + 7 locked entries/markers (`tests/locked-tests.txt`, CEO 2026-12-15) + guard + CI validate/diff gate · **ยังค้าง:** นโยบายลบจริง/การเข้าถึง Q12, automation ทบทวน `Axis.md` รายเดือน (Q7), สำเนา git (Q4)
- **Reality Checker:** ยังไม่ผ่าน (เอกสารยังไม่ถูกตรวจโดยผู้ตรวจอิสระ)

## Change Log

| version | date | change | by |
|:--------|:-----|:-------|:---|
| v0.1 | 2026-12-08 | ฉบับแรก — ระยะ 2: test trust, rollback trust, ทะเบียนบั๊ก, เกณฑ์ออก (เอกสารเท่านั้น) | @workflow-architect |
| v0.2 | 2026-12-08 | บันทึกคำตัดสิน Owner: **Q2 = hybrid** (rollback ฉุกเฉิน) และ **Q4 = Central Bus ก่อนในช่วงแรก** (audit trail JSONL append-only, ไม่ผลัก git, `bus/evidence/` ไม่ `git add -f`; retention/ย้าย git ภายหลังยังเปิด) — อัปเดต §2.3, §2.8, §3.6, EX-12, §6 และสรุป SPEC (เอกสารเท่านั้น) | @workflow-architect |
| v0.3 | 2026-12-08 | บันทึกคำตัดสิน 2026-12-08 ครบชุด: **X4** (Owner: 9% floor ก่อน ยกทีละโมดูลผ่าน ADR), **X5** (CEO: `/deploy` เรียก QA gate มาตรฐานเดียวกับ CI), **Q1, Q3, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12** ตาม `SDLC-LOOP-FOUNDATION-v0.1.md` §11 · ข้อกำหนดรอ implement: ระบบแจ้งเตือนก่อนลบ evidence 90 วัน, automation ทบทวน `Axis.md` รายเดือน, `/deploy` ผูก QA gate, อัปเดต ADR-029 · ยังเปิด: รายละเอียดการเข้าถึง audit trail / สำเนา git, EX-7/EX-9/EX-10, OQ1–OQ5 บางส่วน — อัปเดต §2.2, §2.8, §2.9, §3.1, EX-4/EX-5/EX-7/EX-11, §6, §8 และสรุป SPEC (เอกสารเท่านั้น) | @workflow-architect |
| v0.4 | 2026-12-15 | EX-6 baseline เขียวบันทึก (CI run 49402868111 บน `2c966bd`: 79.0% central_bus · 2544 passed · 0 failed · exit 0, `bus/evidence/2026-12-15/qa-baseline-2c966bd.json`; note `d43d05e` CI แดงจาก docs_drift pre-existing) · EX-9 runbook 3 เส้น (`docs/runbooks/rollback-{config-deploy,mcp-restart,app-busd-restart}.md`) · EX-7 infra+policy draft (`pytest.ini` markers `locked`/`flaky`, `tests/locked-tests.txt`, `tests/test_test_policy.py`, `docs/plans/TEST-TRUST-POLICY-v1.0.md`) รอ CTO/QA ประกาศใช้ + อนุมัติ candidates · อัปเดต §2.1 T9–T11, §2.3, §2.4, §2.6, §2.9, §3.2, EX-6/EX-7/EX-9, สรุป SPEC | Engineering |
| v0.5 | 2026-12-15 | **EX-7 declared/active (CEO L4 2026-12-15):** policy `docs/plans/TEST-TRUST-POLICY-v1.0.md` ACTIVE; CEO อนุมัติ locked candidates 7 รายการ → `tests/locked-tests.txt` (`owner=cto-qa`); OQ1 resolved = `tests/locked-tests.txt` owner CTO/QA; CI diff locked-manifest enforcement = follow-up แยกงาน · อัปเดต T9/T10, §2.4, §2.6, §2.9, EX-7, OQ1, สรุป SPEC | Engineering |
| v0.6 | 2026-12-15 | EX-7 F-1 enforced: `@pytest.mark.locked` ครบ 7 tests; guard เพิ่ม bidirectional (manifest ↔ `-m locked` ↔ collection) + nodeid existence; CI step validate manifest + PR diff gate (`test-change` label + manifest update); `/m locked --collect-only` = 7 | Engineering |
| v0.7 | 2026-12-15 | **EX-10 ครบทั้ง 3 เส้น (ปิดช่องว่าง 2026-12-08):** (A) `git revert` บน temp worktree/branch จริง — PASS 17 ms · (B) host-level `opencode api …/connect` บน temp location ชั่วคราว — kill→connected 3213 ms (connect 1445 ms), tool call จริง `axis_status` ผ่าน host PASS, cleanup procs 29 (10/10/9) · (C) `solocorp-bus.service` systemd unit จริงผ่าน `scripts/restart-solocorp.sh --yes` — MainPID 1191→201684, RTO health 1825 ms, exit 0, state เดิม · อัปเดต EX-10 + runbook §8 ทั้ง 3 ไฟล์ + หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/` (gitignored Q4) · ยังเหลือ app `:8766` จริง · รอผู้ตรวจ CTO/QA | Engineering |
| v0.8 | 2026-12-15 | **CTO/QA ตรวจรับ EX-6/7/9/10 PASS** (independent QA checker; maker=Engineering) — sign-off `bus/evidence/2026-12-15/cto-qa-signoff-EX-6-7-9-10-2026-12-15.md` · อัปเดต EX-6/7/9/10 rows → ✅ ปิดแล้ว (ผู้ตรวจ CTO/QA) · §2.3/§2.9 "รอ CTO/QA ตรวจรับ" → ✅ · เพิ่ม §CTO/QA sign-off block + minor follow-ups (push-to-main diff gate, runbook §4 RTO lines, baseline refresh, path A/B scripts) · ไม่ครอบคลุม EX-1/2/3/8 | CTO/QA |
| v0.9 | 2026-12-15 | **Sync กับความจริงวันนี้ (CTO EX-2 + QA verify):** §4.1 B1–B4 → 🟢 fixed (`c55c065`/`6994dac`, 2026-12-08) + note 2026-12-15 (CTO EX-2) · B5 + CTO ตรวจรับ · §4.3 CTO decisions: B2 = fail-closed · B3 = filter + preserve + impact `webhook_receiver` · §5 กลุ่ม A: EX-1 ✅ (CEO+CTO อ่านครบ 3 ฉบับ) · EX-2 ✅ (CTO sign-off) · EX-3 ✅ (`tests/test_pipeline_executor_verdict.py`, branch `test/b1-verdict-fail-open-red` commit `789ce32`; red `358977e` 9 failed/6 passed exit 1 · green `db32287` 15 passed exit 0) — ทั้ง 3 ผ่าน QA verify PASS (`qa-verify-ex1-ex2-ex3-2026-12-15.md`, sha256 `f4b7e5cb…1d80`) · EX-8 คง ❓ · §2.9 ติ๊ก B1 regression test · §8 OQ2/OQ3 resolved (CTO EX-2) · §7 A5 docs committed `8d60e73` · evidence `bus/evidence/2026-12-15/` | @workflow-architect |
| v0.10 | 2026-12-15 | **EX-8 deliverable (PR #228) — red→green บังคับ + ตัวอย่างจริง (retrospective EX-3):** `docs/templates/loop/plan.md` §3.1 ช่องหลักฐาน red→green (คำสั่ง · log/ผลรัน+exit code · commit ก่อน/หลัง fix) + PR และ §9 G3 checklist บังคับ · `SDLC-LOOP-FOUNDATION-v0.1.md` §3.1 แถว `plan.md` เพิ่มข้อ (8) · §2.5 เพิ่มหมายเหตุตัวอย่างจริง retrospective (EX-3 · PR #226 · red `358977e` 9F/6P exit 1 → green `db32287` 15P exit 0) + evidence pointer · §2.9 คง `[ ]` + หมายเหตุ 🟡 ส่งมอบแล้ว รอ QA ตรวจรับ · EX-8 → 🟡 รอ QA + CEO · evidence `bus/evidence/2026-12-15/ex8-red-green-example-2026-12-15.md` | @product-produck |
| v0.11 | 2026-12-15 | **EX-8 ปิดหลัง QA verify PASS** (`qa-verify-ex8-2026-12-15.md` sha256 `9a2b2481…9a21`, independent QA; รับ retrospective example) — §5 EX-8 → ✅ ปิดแล้ว (QA ตรวจรับ) + เพิ่ม QA verify note · §2.9 ติ๊ก `[x]` · §2.5 สถานะ ✅ + note prospective cycle แรกจะบันทึกในงานแก้บั๊กถัดไป · คงหมายเหตุว่าเป็น retrospective proof | @product-produck |

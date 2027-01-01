# 2027 Phase 0 — Execution Tracker (Freeze & Truth Audit + RC Checklist → เตรียม E1)

> **สถานะเอกสาร:** Tracker เปิดงาน Wave 1 โดย Orchestrator (@orchestrator-wut ใต้ COO) ตามคำสั่ง CEO
> ภายใต้การอนุมัติของ Owner 2027-01-01 — **เอกสารนี้ไม่ใช่ dispatch, ไม่ใช่ handoff และไม่ได้สร้างงานใน `bus/`**
> สถานะเริ่มต้นทุกแถว = **ยังไม่ผ่าน (NOT PASSED)** จนกว่าผู้ตรวจ (≠ ผู้ทำ) จะแนบหลักฐานตามเกณฑ์ (`rules/06-certification.md`)
>
> **ช่วงเวลา:** Day 1–14 = 2027-01-01 … 2027-01-14 · เตรียม E1 สัปดาห์ 3–4 = Day 15–28 = 2027-01-15 … 2027-01-28
> **ขอบเขตงานชุดนี้:** เอกสาร/audit/read-only verification เท่านั้น ห้าม Orchestrator ลงมือ implement แทนแผนกอื่น
> **ฐานความจริงปัจจุบัน:** `docs/STATUS.md` (Rung 1 E1 = Not passed — ยังไม่มีคนนอก · app-shell certification = Not passed)

---

## 0. กติกาการใช้ Tracker นี้ (อ่านก่อนเริ่มทุกแถว)

1. **ผู้ผลิต ≠ ผู้ตรวจ ทุกแถว** — ผู้ทำติกช่องเอง = ไม่มีค่า (`rules/06-certification.md` §3)
2. **Default = NOT PASSED** — ผ่านเมื่อผู้ตรวจแนบ `path + exit code` (ถ้ามีคำสั่งรัน) แล้วเซ็นใน Dashboard วันศุกร์ (§5)
3. **ไม่มี exit code อย่าเขียน ✅** — คำสั่งที่พึ่งพาต้องบันทึก exit code จริง; "ตรวจไม่ได้" = ไม่ผ่าน (fail-closed)
4. **D0 ห้ามรับงาน execution จริง** — เช็ค `profiles/CERTIFICATION-REGISTRY.md` ก่อนออก HANDOFF; แถวที่เป็นงานเอกสาร/audit ใน tracker นี้ไม่ใช่งาน execution
5. **Handoff จริงออกได้หลัง Freeze Memo ออกเท่านั้น** — วิธีทำตาม SOP-03 ใน §4; ห้ามสร้าง dispatch/handoff ปลอมก่อนหน้านั้น
6. **ไฟล์คนละ path = งานขนานได้** — ดู §3; ห้ามสองแผนกแก้ไฟล์เดียวกันพร้อมกัน

---

## 0.1 บันทึกการตัดสินใจ CEO 2027-01-01 (B1–B4) — Wave 1B

> การตัดสินใจชุดนี้แทนคำถามเปิด W-1…W-4 ใน `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` §1.2
> เฉพาะส่วนที่ระบุ — ยัง**ไม่ใช่**การยืนยันว่า RC ผ่านเกณฑ์ใด ๆ

| รหัส | การตัดสินใจ CEO 2027-01-01 | ผลเชิงปฏิบัติใน tracker นี้ |
|:----:|:---------------------------|:------------------------------|
| **B1** | **Anchor = `origin/main`** ใน worktree สะอาด — ห้ามแตะ `feat/file-bridge` | Engineering สร้าง RC จาก worktree สะอาดที่ HEAD = `origin/main` เท่านั้น (SHA เต็มให้บันทึกจาก `git rev-parse HEAD` ใน worktree ตอนรันจริง ห้ามคัดลอกจากเอกสาร); tree สกปรก/branch `feat/file-bridge` ปัจจุบันอยู่นอกขอบเขตงาน RC |
| **B2** | **Version `0.2.0-rc.1` candidate** | เป้าหมาย version bump + ชื่อ wheel/tag candidate ของ RC คือ `0.2.0-rc.1` — ยังไม่ถือว่า build/release เกิดขึ้นจนกว่า Engineering จะแนบหลักฐาน build + `SHA256SUMS` จริง |
| **B3** | **MAXPLUS: เฉพาะ pool ที่พิสูจน์จริง / ซ่อนตัวที่ยังไม่พิสูจน์ / ห้าม live paid call ใหม่** | Preset/เอกสารต้องอ้างเฉพาะ pool ที่พิสูจน์แล้วเท่านั้น ตัวที่ยังไม่พิสูจน์ให้ซ่อน (ไม่แสดงเป็นตัวเลือกใช้งาน); ในรอบนี้ห้ามยิง live paid call ใหม่เพื่อพิสูจน์ — สอดคล้องกับ `finance/2027-BUDGET-POLICY-APPROVED-2027-01-01.md` (ไม่ใช้จ่ายเงินสดองค์กร, เพดาน LLM เดิม $1/วัน) ผู้ใช้ภายนอกใช้ BYO key ของตัวเองในขั้นที่ 7 |
| **B4** | **`departments` ไม่ขยายอายุอัตโนมัติ; คง disabled เป็นค่าเริ่มต้น** | ไม่แก้ `expires` อัตโนมัติ (วันหมดอายุเดิมใน `config/departments.json` คงตามไฟล์จริงจนกว่า CEO จะสั่งแยก); ค่าเริ่มต้น fresh install = `disabled` ตาม `DEFAULT_MODULES` — ห้ามอ้างว่า bridge พร้อมใช้หลังหมดอายุ |

สถานะ Gate ทั้งหมด (G0–G5 ใน §2) ยังคง **NOT PASSED** จนกว่าจะมีหลักฐาน RC/QA จริงตามแถว Wave 1B ใน §1.5

## 0.2 บันทึกการตัดสินใจ CEO เพิ่มเติม (Wave 1C) — B3 แก้ความเข้าใจ + B4 final

| รหัส | คำตัดสิน CEO (Wave 1C) | ผลเชิงปฏิบัติ |
|:----:|:-----------------------|:--------------|
| **B3 (แก้)** | **Pool ที่พิสูจน์จริงคือ `chinese-ai/v1`** ตาม `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md:26` (`base_url: https://api.maxplus-ai.cc/chinese-ai/v1`) — `free-credits-pools` **พิสูจน์ไม่ได้** จึง**คง preset เดิม** (MAXPLUS = `chinese-ai/v1`) และห้ามอ้าง/แสดง pool ที่ยังไม่พิสูจน์ | แทนความไม่แน่นอนข้อ W-3 ใน RC checklist: ไม่ต้องทดสอบ pool ใหม่, ห้าม live paid call ใหม่ (คงเดิมจาก B3 ใน §0.1); เอกสาร/preset ห้ามชี้ไป `free-credits-pools` เป็น legacy ที่พิสูจน์แล้ว |
| **B4 (final)** | **ไม่ขยายอายุ `departments` ใน RC1; คง `disabled` เป็นค่าเริ่มต้น; ทบทวนภายใน 2027-01-20** — หากไม่จำเป็น เดินเส้นทางถอดออกหลัง 2027-01-31 | ห้ามแก้ `expires` เพื่อยืดอายุใน RC1; fresh install = disabled ตามเดิม; CEO/Owner ทบทวนภายใน 2027-01-20 และถ้าไม่จำเป็นต้องคง bridge ให้ถอดออกตามเส้นทางที่กำหนดหลังพ้นอายุ 2027-01-31 (ห้ามปล่อยให้หมดอายุเงียบ ๆ โดยไม่มีบันทึก) |

**ผล Wave 1B ที่รายงานโดย Maker (Engineering) — ยังไม่ใช่ verdict ของ Checker:**

- RC candidate: commit `c9a9e123` บน branch `feat/2027-rc-freeze` จาก `origin/main` `5d3a82de` ใน worktree `/tmp/opencode/solocorp-rc-2027` (ตาม B1)
- Maker รายงาน: `208 passed` exit 0 · wheel `solocorp-0.2.0rc1` sha256 `8a30b965…` (บันทึกแบบย่อตามที่รายงาน — sha เต็มต้องมาจาก QA checker) · clean-venv rehearsal โดย Maker ผ่าน (anchor baked, tamper exit 1)
- **ทั้งหมดข้างต้นยังรอ QA checker อิสระตรวจซ้ำ** — Maker ≠ Checker ยังไม่ครบ จึงห้ามนับเป็นหลักฐานปิด Gate
- Legal: verdict **🔴 ยังห้ามส่ง (§6-A)** — CMO draft ต้อง revise เป็น v2 และผ่าน Legal recheck ก่อนใช้จริง
- QA: protocol พร้อมแล้ว แต่ verdict ยัง **NOT PASSED** จนกว่า QA report จริงจะออก (ดูแถว 1C-QA ใน §1.6)
- สถานะ Gate G0–G5: **NOT PASSED ทั้งหมด** จนกว่า QA report จริงจะมา (ระบุชัด: Maker≠Checker ยังไม่ครบ)

## 0.3 ผลตรวจ QA ตัวจริง (Wave 1D) — verdict แยกขั้นจาก `docs/rung1/2027-QA-RC-VERIFICATION-REPORT.md`

> QA Head (`@qa`) เป็น Checker ≠ Maker (Engineering) — รันเองทั้งหมดใน venv/worktree ของ QA เอง ไม่คัดลอกตัวเลข Maker (รายงาน §8)
> **QA local pass ไม่เท่ากับ Release/E1 ผ่าน** — Gate G0–G5 ใน tracker นี้ยังคง **NOT PASSED**

| ขั้น | Verdict ของ QA | หลักฐานอ้างในรายงาน |
|:-----|:---------------|:---------------------|
| Handed-off artifact: โค้ด + targeted tests | **PASS** | QA รันเอง **208 passed, exit 0** (ตรงตัวเลข Maker แต่รันแยก) + registry guard mutate → exit 1 → คืนไฟล์ porcelain ว่าง (§2, §2.1) |
| Handed-off artifact: wheel sha/anchor/version | **PASS** | `sha256sum -c` exit 0, sha เต็ม `8a30b9652e7f0d30af3807af899ef0f8006​003c8c563b57e5f2f459d48172d70` ตรง `SHA256SUMS`, anchor `source_commit=c9a9e123…`, `dirty=false`, `0.2.0-rc.1`, ไม่พบไฟล์ credential ใน wheel (§3) |
| Handed-off artifact: clean-venv rehearsal | **PASS** | health 200 (`0.2.0-rc.1`, unconfigured, enabled=core 3), preset MAXPLUS=`chinese-ai/v1` (free-credits 0 ครั้ง), draft exit 0 ได้ไฟล์จริง, evidence `commit_source=baked`, `verify.sh` exit 0, **tamper 1 byte → exit 1** (§4.1) |
| §5.1 GitHub Release download + เช็ก sha บน asset จริง | **NOT PASSED — ยังทำไม่ได้** | ยังไม่มี push/release ให้โหลด (รอ Owner อนุมัติ) — sha จากไฟล์ handed-off ในเครื่อง**ไม่แทน**ขั้นนี้ (§5, H-3) |
| เอกสาร H-11: kit F10 + release notes | **ตก — ต้องแก้ก่อน pre-release** | release notes ยังไม่มี; `OUTSIDER-KIT.md:277` ยังเขียน F10 `commit: unknown … ยังไม่แก้` ขัดพฤติกรรม RC จริง (`baked`) — Product/Engineering กำลังแก้ใน Wave 1D; แก้เอกสารอย่างเดียวไม่กระทบ wheel (kit ไม่อยู่ใน wheel) แต่ถ้าแตะโค้ดต้อง rebuild + QA ตรวจ sha/anchor ชุดใหม่ (§6 H-11, §7 §5-10) |
| W-4 departments expiry | **ผ่านเชิงความตรงกัน; คำตัดสินเชื่อม §0.2 B4 final** | 3 จุดแสดง `2027-01-31` ตรงกัน (H-10); เรื่องอายุ/ทางเลือกไม่ใช่ผลเทสต์ — ยึดคำตัดสิน CEO B4 final ใน §0.2 (ไม่ขยายอายุใน RC1, disabled default, ทบทวนภายใน 2027-01-20) แทนการเปิด W-4 ค้าง |

---

## 1. ตารางงาน Day 1–14 + สัปดาห์ 3–4

คำอธิบายคอลัมน์: **Owner** = Head เจ้าของงาน (รับผิดชอบผลลัพธ์ ไม่ใช่ผู้ลงมือทุกคน) ·
**ผู้ตรวจ** = ≠ ผู้ทำ เสมอ · **หลักฐาน** = path ที่ต้องมีจริง + exit code ของคำสั่งตรวจ ·
**เกณฑ์ผ่าน** = เงื่อนไขวัดได้ครบทุกข้อ; ขาดข้อใดข้อหนึ่ง = ไม่ผ่าน

### 1.1 Day 1–3: Freeze ข้อเท็จจริงพื้นฐาน

| วัน | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:--|:-----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| D1 (2027-01-01) | เปิด Tracker นี้ + ล็อกขอบเขต Phase 0 (Freeze & Truth Audit + RC Checklist) และเฟสเตรียม E1 | Orchestrator (@orchestrator-wut ใต้ COO กิจ) | COO (@coo-kit) | `docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` (ไฟล์นี้) | `git status --porcelain` ก่อนแก้ไฟล์ (บันทึกใน §7) + `ls docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` exit 0 | **ผ่าน:** ไฟล์อยู่จริง, ไม่มีไฟล์ใน `bus/dispatch/` หรือ `bus/queue/` ถูกสร้างใน Wave นี้ / **ไม่ผ่าน:** ทับไฟล์เดิม หรือมี dispatch ปลอม | คำสั่ง CEO 2027-01-01 |
| D1–D2 | **Freeze Memo**: สรุปสิ่งที่เป็นจริงวันนี้ (ทำแล้ว/ยังไม่ทำ/ห้ามอ้าง) อ้าง `docs/STATUS.md` เป็นหลัก — E1 ยังไม่ผ่าน, app-shell D3/D4 ยังไม่ผ่าน, vendor ที่พิสูจน์แล้วมีกี่ราย | Product (@product-produck) | CEO (@ceo-turbo) | `docs/rung1/2027-FREEZE-MEMO.md` (ไฟล์ใหม่ของ Product) | path ไฟล์ + บรรทัดอ้างอิง STATUS.md ทุกข้ออ้าง; `git diff --stat` exit 0 | **ผ่าน:** ทุกประโยคข้อเท็จจริงมีแหล่งอ้างใน repo, ไม่มีข้อความอ้าง E1/certification ผ่าน / **ไม่ผ่าน:** อ้างเกิน STATUS หรือไม่มีแหล่งอ้าง | Tracker นี้ (D1) |
| D1–D3 | **Cost/Provider Policy (draft)**: เพดานงบ E1 prep, วิธีเห็นต้นทุนก่อนรัน (M5), กรณี `unknown` ต้องอธิบายได้, ห้ามเก็บ key ในไฟล์ tracked | CFO (@cfo-meetoo) | COO (@coo-kit) | `finance/2027-BUDGET-POLICY-APPROVED-2027-01-01.md` (ไฟล์ใหม่ของ CFO) | path ไฟล์; ตัวเลขเพดานเป็นตัวเลขจริง (ไม่ใช่ "ตามเหมาะสม"); อ้าง `config/provider.json` โดยไม่ใส่ secret | **ผ่าน:** มีตัวเลขเพดาน + เงื่อนไข unknown ชัด / **ไม่ผ่าน:** ไม่มีตัวเลข หรือมี secret ในไฟล์ | Freeze Memo (ร่าง) |
| D2–D3 | **E1 Outreach Draft (ยังไม่ส่งใคร)**: ร่างข้อความชวนคนนอก + แบบคัดกรอง D1–D6 ชั้น A/B ตาม `docs/rung1/E1-OUTSIDER-CRITERIA.md` — ห้ามส่งจริงในขั้นนี้ | CMO (@cmo-mark) | Legal (@legal-tulya) | `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` (ไฟล์ใหม่ของ CMO) | path ไฟล์ + ตารางคัดกรอง D1–D6 ครบในร่าง; ไม่มีหลักฐานการส่งออกภายนอก | **ผ่าน:** คัดกรองครบ 6 ข้อ + ระบุชั้น A/B ชัด / **ไม่ผ่าน:** ส่งข้อความจริงก่อน G3 หรือคัดกรองขาด | E1 criteria เดิม; อิสระจาก Freeze Memo |

### 1.2 Day 4–8: Truth Audit (ความจริงต้องตรงกัน 3 แหล่ง: เอกสาร ↔ โค้ด ↔ หลักฐานรันจริง)

| วัน | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:--|:-----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| D4 | **Truth Audit Checklist**: แปลงข้ออ้างใน STATUS.md ทุกแถวเป็นรายการตรวจ (อ้างอะไร → ตรวจด้วยอะไร → คาดหวังอะไร) | Architect/CTO (@cto; alias พี่ทรงศักดิ์) | Pipeline Auditor (@pipeline-auditor) | `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` (ไฟล์ใหม่ของ CTO) | path ไฟล์; จำนวนรายการตรวจ (ตัวเลข) ครอบข้ออ้างหลัก ไม่ใช่ cherry-pick | **ผ่าน:** ทุกข้ออ้างสำคัญมีวิธีตรวจ + exit code ที่คาดหวัง / **ไม่ผ่าน:** ข้ามข้ออ้างที่เสี่ยง (E1, certification, vendor) | Freeze Memo ออกแล้ว (G0) |
| D4–D6 | **Audit: สถานะเอกสาร vs โค้ด** — ตรวจว่า component ที่ STATUS อ้างว่ามี (app shell, registry, provider, tracked task path) มีโค้ด+เทสต์จริงตาม path ที่อ้าง | CTO (@cto) | QA (@cto ฝั่ง QA / Reality Checker) | ตารางผลตรวจผูกกับ checklist ข้อ D4 | `python -m pytest <suite ที่เกี่ยวข้อง> -q` พร้อม exit code จริงทุก suite; `git ls-files <path>` exit 0 | **ผ่าน:** ทุกแถวมี path จริง + ผลรันจริง / **ไม่ผ่าน:** path ไม่มีจริง หรือเทสต์แดงโดยไม่มี root cause | Checklist (D4) |
| D5–D7 | **Audit: Certification claims** — เทียบ Registry กับข้ออ้าง D1–D4 ราย agent; agent ที่อ้างเกิน Registry = finding ทันที | COO (@coo-kit) | CEO (@ceo-turbo) | ตารางเทียบ Registry (แนบใน Dashboard) | `profiles/CERTIFICATION-REGISTRY.md` (บรรทัดอ้างอิง) + `git ls-files bus/evidence/` ตรวจว่าไฟล์หลักฐานมีจริง | **ผ่าน:** ข้ออ้างทุกตัวตรง Registry หรือถูกบันทึกเป็น finding / **ไม่ผ่าน:** มีข้ออ้างเกินหลักฐาน | Checklist (D4) |
| D5–D8 | **Audit: E1 readiness ขั้นเอกสาร** — ตรวจ kit (`docs/rung1/OUTSIDER-KIT.md`, criteria, feedback form) ว่าสอดคล้องกันและทำตามได้โดยไม่ถาม (unaided ≤1) | Product (@product-produck) | CMO (@cmo-mark) | รายงานช่องโหว่เอกสาร E1 (ไฟล์/หัวข้อที่ขัดกัน) | path บรรทัดที่ขัดกันทุกจุด; ไม่มีจุดไหนแก้เอกสารในขั้นตอน audit นี้โดยไม่บันทึก | **ผ่าน:** รายงานครบทุกจุดขัด + จัดระดับกระทบ M1–M6 / **ไม่ผ่าน:** พบจุดขัดแต่ไม่รายงาน | Freeze Memo (G0) |
| D4–D8 | **Audit: Privacy/Claims สำหรับ E1** — ตรวจข้อความชวนคนนอกและ kit ว่าไม่สัญญาเกินจริง, ไม่เก็บข้อมูลส่วนบุคคลเกินจำเป็น (`rules/07-privacy.md`) | Legal (@legal-tulya) | CEO (@ceo-turbo) | บันทึกข้อห้าม/จุดเสี่ยงในข้อความชวน + kit | path ไฟล์ที่ตรวจ + รายการข้อความเสี่ยงทุกจุด; `requires_human_review` ตามแบบ Legal | **ผ่าน:** ไม่มีข้อความสัญญาเกิน และไม่มีการเก็บข้อมูลเสี่ยง / **ไม่ผ่าน:** มีข้อความอ้างผลลัพธ์ที่ยังไม่พิสูจน์ | CMO draft (D1–D3) — งานขนานกับ CTO audit |

### 1.3 Day 9–14: RC Checklist + ล็อกผู้สมัคร RC

| วัน | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:--|:-----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| D9–D10 | **RC Checklist**: นิยาม "RC ผู้สมัคร" 1 ตัว = commit SHA เดียวบน branch ที่ระบุ, รวมเงื่อนไขติดตั้งสะอาด + เปิดแอป + งานแรกได้ไฟล์จริง (ขั้น 6 ของ kit ไม่ต้องใช้ key) | CTO (@cto) | Product (@product-produck) | ส่วน RC ใน `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` (หัวข้อแยก) | commit SHA เต็ม + branch; รายการเงื่อนไขทุกข้อมีคำสั่งตรวจ + exit code ที่คาดหวัง | **ผ่าน:** ชี้ SHA เดียวได้ + ทุกเงื่อนไขตรวจซ้ำได้ / **ไม่ผ่าน:** RC ไม่ชี้ตัว หรือเงื่อนไขเขียนลอย ๆ | Truth Audit (D4–D8) |
| D9–D11 | **Clean-install rehearsal (บนเครื่องนี้/per-slot แทนคนนอก — ไม่นับเป็น E1)**: ติดตั้งจาก wheel/package ตาม kit, รัน `solocorp draft`, ได้ไฟล์จริง + sha256 | CTO (@cto) | QA (อิสระจากผู้รัน) | บันทึกผล rehearsal + เวลาถึงไฟล์แรก | exit code ทุกคำสั่ง; path ไฟล์ผลลัพธ์ + sha256; เวลาเริ่ม–จบ (ตัวเลข) | **ผ่าน:** ได้ไฟล์จริงตาม kit โดยไม่แก้ path เอง / **ไม่ผ่าน:** ต้องเดาขั้นตอน = finding เอกสารทันที (ไม่นับเป็น E1 pass) | RC Checklist (D9–D10) |
| D10–D12 | **Test evidence ชุด RC**: รันชุดเทสต์ตาม README/CI (ระบุ path ชัด ห้าม bare pytest จาก root) บน SHA ของ RC | QA (@cto ฝั่ง QA) | Pipeline Auditor | ผลเทสต์ผูกกับ RC SHA | คำสั่งเต็ม + exit code + สรุป `N passed / M failed`; เทสต์แดงทุกตัวมี root cause | **ผ่าน:** exit 0 หรือแดงที่มี root cause + การตัดสินใจบันทึก / **ไม่ผ่าน:** รายงาน "ผ่าน" โดยไม่มีตัวเลข | RC SHA (D9–D10) |
| D11–D13 | **Evidence bundle verify**: ตรวจว่า evidence/verify ที่มีอยู่พังได้อย่างที่อ้าง (tamper → exit 1) อย่างน้อย 1 เคสจำลองบนสำเนา | CTO (@cto) | Reality Checker | บันทึกผล tamper-test | คำสั่ง + exit code ทั้งเคสปกติ (0) และเคส tamper (1) — ถ้าไม่มี ≠0 = ไม่ผ่าน | **ผ่าน:** ปกติ exit 0 + tamper exit ≠0 / **ไม่ผ่าน:** tamper แล้ว verify.sh ยัง exit 0 | RC Checklist |
| D12–D14 | **สรุป Truth Audit + ข้อค้นพบต้องแก้ก่อน E1** จัดอันดับ P0–P3, แยก "แก้เอกสาร" / "แก้โค้ด" / "ยอมรับเป็น known limitation" | Orchestrator (@orchestrator-wut) รวบรวม; เจ้าของข้อค้นพบ = Head ต้นเรื่อง | COO (@coo-kit) | สรุปแนบ Dashboard สัปดาห์ 2 (§5) | ทุกข้อค้นพบมี path ไฟล์ต้นเหตุ + หลักฐาน + เจ้าของแก้ + เส้นตาย; ไม่มีข้อค้นพบลอยไม่มีเจ้าของ | **ผ่าน:** ข้อค้นพบทุกข้อมี owner+deadline / **ไม่ผ่าน:** มี finding ไม่มีเจ้าของ | Audit D4–D8 + RC D9–D13 |

### 1.4 สัปดาห์ 3–4 (Day 15–28): เตรียม E1 ให้พร้อมรันจริง — ยังไม่นับว่า E1 ผ่าน

| วัน | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:--|:-----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| D15–D17 | ปิดข้อค้นพบเอกสารจาก Truth Audit (เฉพาะข้อที่กระทบ unaided ของคนนอก) บนไฟล์ kit | Product (@product-produck) | CMO (@cmo-mark) | kit ฉบับแก้ + changelog ในไฟล์เดิมตามรูปแบบ repo | `git diff` เฉพาะไฟล์ kit + เหตุผลแก้ผูกกับ finding ID | **ผ่าน:** finding เอกสารปิดครบหรือถูกยกยอดเป็น known limitation ที่บันทึก / **ไม่ผ่าน:** แก้เงียบไม่ผูก finding | สรุป D12–D14 |
| D15–D18 | ยืนยันต้นทุน/เพดานสำหรับรอบ E1 จริง (รวมกรณีไม่มี key ใน 15 นาที = finding ตาม criteria) | CFO (@cfo-meetoo) | COO (@coo-kit) | บันทึกเพดานรอบ E1 (ตัวเลข + วิธีเห็นต้นทุนก่อนรัน) | ตัวเลขเพดานจริง; อ้าง cost module/path; ไม่มี secret | **ผ่าน:** มีตัวเลข + ขั้นตอนดูต้นทุนก่อนกดรันชัด / **ไม่ผ่าน:** ตัวเลขลอยหรือไม่มี | Cost Policy (D1–D3) |
| D18–D21 | คัดผู้สมัครคนนอกจริง + ตรวจ D1–D6 + ชั้น A/B ด้วยแบบฟอร์มประกาศ 3 ข้อ (ห้ามช่วยเหลือขั้นตอน = ตัดสิทธิ์ D4) | CMO (@cmo-mark) | Legal (@legal-tulya) | รายชื่อผู้สมัครที่ผ่านคัดกรอง (เก็บตามนโยบาย privacy, ไม่เปิดเผยเกินจำเป็น) | ตารางคัดกรอง D1–D6 ติ๊กจากคำตอบผู้สมัคร; ชั้น A/B ระบุทุกกรณี; ผู้สมัครชั้น B อย่างเดียว = ไม่ปิด E1 | **ผ่าน:** มีผู้สมัครชั้น A ≥1 รายผ่าน D1–D6 / **ไม่ผ่าน:** มีแต่ชั้น B หรือผ่านคัดกรองไม่ครบ | Legal audit (D5–D8) + Outreach draft |
| D21–D24 | เตรียมช่องทางวัดผล: นาฬิกาเริ่มจับเวลา, นับครั้งที่ถาม (unaided ≤1), ฟอร์ม M1–M6, วิธีเก็บไฟล์ของผู้ทดสอบโดยไม่ remote เข้าไปดู | Product (@product-produck) | QA (อิสระ) | แผนวัดผลรอบ E1 1 หน้า (แนบ kit) | นิยามตัวจับเวลา/ตัวนับเขียนชัดก่อนวันรัน; ฟอร์มพร้อมใช้ | **ผ่าน:** วัดได้ครบ M1–M6 โดยไม่ต้องถามผู้ทดสอบเพิ่ม / **ไม่ผ่าน:** นิยามวัดผลเขียนหลังเห็นผล | Kit ฉบับแก้ (D15–D17) |
| D24–D26 | **Dry-run โปรโตคอลกับคนภายใน (ไม่นับเป็น E1)**: ทดลองจับเวลา+นับคำถามตามแผน เพื่อพิสูจน์ว่าแผนวัดใช้ได้ | Orchestrator (@orchestrator-wut) ประสาน; ผู้รัน = คนภายในที่มิใช่ผู้ตรวจ | COO (@coo-kit) | บันทึก dry-run (เวลา/จำนวนถาม/จุดติด) | ตัวเลขจริงทุกตัว; ระบุชัดว่า "ไม่ใช่ E1" ทุกหน้า | **ผ่าน:** แผนวัดรันได้จริง / **ไม่ผ่าน:** แผนวัดใช้ไม่ได้ = แก้แผนก่อนวันจริง | แผนวัดผล (D21–D24) |
| D26–D28 | **Go/No-Go ตัดสินวันรัน E1**: ตรวจ G0–G4 ครบ, RC SHA ไม่เปลี่ยน, ผู้สมัครชั้น A พร้อมเครื่อง+key ของตัวเอง | CEO (@ceo-turbo) | Owner รับทราบ (L5 เฉพาะจุดนี้) | บันทึก Go/No-Go พร้อมเหตุผลและตัวเลข | ตาราง G0–G4 + ลิงก์หลักฐานทุกตัว; ถ้า No-Go ต้องระบุเงื่อนไขกลับมา Go | **ผ่าน (Go):** G0–G4 ผ่านครบ / **ไม่ผ่าน (No-Go):** ขาด gate ใด = ห้ามรันและอ้าง E1 | ทุกแถวก่อนหน้าในสัปดาห์ 3–4 |

### 1.5 Wave 1B (2027-01-01) — งานต่อจากเอกสาร Wave 1 ที่แผนกอื่นสร้างแล้ว

> เงื่อนไขเปิด Wave ถัดไป: **QA ตรวจ RC จริงผ่าน + Legal ตรวจ CMO draft ผ่าน** จึงส่งต่อ/เปิดขั้นถัดไปได้ — ก่อนนั้น Gate ทุกตัวใน §2 = **NOT PASSED**
> ไฟล์ต้นทางจริงรอบนี้: `docs/rung1/2027-FREEZE-MEMO.md` (Product) · `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` (Architect) · `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` (CMO, DRAFT — ยังไม่ส่งใคร) · `finance/2027-BUDGET-POLICY-APPROVED-2027-01-01.md` (CFO)

| แถว | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:----|:----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| 1B-ENG | **Engineering: แก้ P0 + build + rehearsal ใน worktree สะอาด** ตาม B1–B4 (§0.1) และรายการ P0 ใน `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` §4–§5 (anchor bake F10, preset MAXPLUS เฉพาะ pool พิสูจน์จริงตาม B3, registry drift, fail-fast `/responses`, version `0.2.0-rc.1`) — ทำใน worktree จาก `origin/main` เท่านั้น ห้ามแตะ `feat/file-bridge` | CTO/Engineering (@cto) | QA อิสระจากผู้ build (ดู 1B-QA) | RC candidate ใน worktree สะอาด + บันทึก rehearsal ผูก SHA | `git rev-parse HEAD` (ต้องตรง anchor `origin/main` ที่รันจริง) + `git status --porcelain` ว่าง (path อยู่ /tmp) · build exit 0 · `sha256sum -c SHA256SUMS` exit 0 · ชื่อ wheel ตรง `0.2.0-rc.1` · คำสั่งเทสต์ชุดเป้าหมาย + exit code ทุกคำสั่ง · ห้ามมี live paid call ใหม่เป็นหลักฐาน | **ผ่าน:** หลักฐานครบทุกข้อและตรวจซ้ำได้จาก worktree/Release asset / **ไม่ผ่าน:** build จาก tree สกปรก, ไม่มี SHA, หรือพึ่ง live paid call ที่ห้ามใน B3 | B1–B4 (§0.1) |
| 1B-LEGAL | **Legal: ตรวจ CMO draft** `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` (คำประกาศ 3 ข้อ, ข้อขอความยินยอม, checklist ท้ายไฟล์) | Legal (@legal-tulya) | CEO (@ceo-turbo) | บันทึกตรวจ/รายการแก้ของ Legal (ไฟล์ของ Legal เองหรือหัวข้อ review แยก ห้ามแก้ไฟล์ CMO เงียบ ๆ) | path ไฟล์บันทึกตรวจ + รายการ checklist ท้าย CMO draft ที่ติ๊ก/แก้ครบทุกข้อ; ระบุข้อที่ยังเปิดเป็นลายลักษณ์อักษร | **ผ่าน:** Legal ลงนามอนุมัติถ้อยคำที่จะใช้จริง หรือรายการแก้ถูกปิดครบ / **ไม่ผ่าน:** ยังมีข้อเปิดใน checklist หรือยังไม่มีบันทึกตรวจ | CMO draft (Wave 1) |
| 1B-QA | **QA: วาง protocol + D3** สำหรับตรวจ RC จริง (clean-venv rehearsal ตาม RC checklist §5 + ตาราง D3 ≥20 งาน คาด/จริง/root cause) โดย QA ไม่ใช่ผู้ build | QA (@cto ฝั่ง QA / Reality Checker) | Pipeline Auditor (@pipeline-auditor) | Protocol ตรวจ RC + ตาราง D3 (ไฟล์ของ QA) | protocol มีคำสั่งตรวจ + exit code ที่คาดหวังทุกข้อ; D3 ≥20 แถวมีผลจริง+root cause (ห้าม cherry-pick); ผู้ตรวจ D3 ≠ ผู้ทำ RC | **ผ่าน:** protocol+D3 ชี้ผล RC candidate ตัวเดียวกันได้ และตรวจซ้ำได้โดยคนอื่น / **ไม่ผ่าน:** D3 <20 แถว, ไม่มี root cause, หรือผู้ตรวจ = ผู้ build | 1B-ENG ส่ง RC candidate + หลักฐาน |
| 1B-ORCH | **Orchestrator: แก้ tracker นี้** — ปรับ path อ้างอิงเป็นไฟล์จริง (10 จุด), บันทึก B1–B4 (§0.1), เพิ่มแถว Wave 1B นี้ (§1.5) | Orchestrator (@orchestrator-wut ใต้ COO) | COO (@coo-kit) | `docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` ฉบับแก้ Wave 1B | `git status --porcelain` + `git diff` เฉพาะไฟล์ tracker ก่อน–หลังแก้ (บันทึก §7); `grep` ยืนยันไม่มีชื่อไฟล์สมมติเดิมเหลือ | **ผ่าน:** path ตรงไฟล์จริงครบ, B1–B4 และ §1.5 อยู่จริง, ไม่แตะไฟล์อื่น / **ไม่ผ่าน:** เหลือ path สมมติ หรือแก้ไฟล์อื่น | ไฟล์จริง 4 ฉบับที่แผนกอื่นสร้างแล้ว |

**เงื่อนไขเปิด Wave ถัดไป (บังคับ):** ต้องมีหลักฐานครบทั้งสองฝั่ง — (1) **QA ตรวจ RC จริง** (1B-QA protocol+D3 ผูก RC candidate ของ 1B-ENG, ผู้ตรวจ ≠ ผู้ build) และ (2) **Legal ผ่าน** (1B-LEGAL ลงนาม/ปิด checklist ครบ) — ขาดฝั่งใดฝั่งหนึ่ง = Wave ถัดไปเปิดไม่ได้ และ Gate G0–G5 ยังคง **NOT PASSED** ห้ามส่งทดสอบจริง/ห้ามอ้าง E1 ผ่าน

### 1.6 Wave 1C (2027-01-01) — QA checker rerun + CMO v2 + บันทึก tracker

> Gate G0–G5 ยัง **NOT PASSED** จนกว่า QA report จริงจะมา — Maker (Engineering) ≠ Checker (QA อิสระ) ยังไม่ครบในรอบนี้: ผล 208 passed / wheel / rehearsal ที่ Engineering รายงานใน §0.2 เป็นผลของ Maker เท่านั้น

| แถว | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:----|:----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| 1C-QA | **QA checker rerun อิสระ** บน RC candidate ตัวเดียวกันกับที่ Engineering รายงาน (commit `c9a9e123` / worktree `/tmp/opencode/solocorp-rc-2027`) — รัน protocol ที่วางไว้เองใหม่ทั้งหมด ไม่คัดลอกผล Maker | QA (@cto ฝั่ง QA / Reality Checker) | Pipeline Auditor (@pipeline-auditor) | `docs/rung1/2027-QA-RC-VERIFICATION-REPORT.md` | รายงานอยู่จริงบน disk; คำสั่ง rerun ทุกข้อ + exit code จริง (test suite, `sha256sum` ของ wheel เต็มรูป, clean-venv rehearsal, tamper → exit 1); verdict ระบุแยกชัดว่า local artifact ผ่าน/ไม่ผ่าน; ผู้ตรวจ ≠ ผู้ build (Engineering) | **ผ่านเฉพาะขั้น:** รายงานระบุ local artifact ผ่านครบทุกข้อตรวจ / **ไม่ผ่าน:** ขาดข้อใดข้อหนึ่ง, sha ไม่ตรง, tamper ไม่ exit 1, หรือรายงานยังไม่มีไฟล์จริง = Gate ยัง NOT PASSED | RC candidate ของ Engineering (Maker) + QA protocol (1B-QA) |
| 1C-CMO | **CMO revise draft เป็น v2** ตาม Legal verdict 🔴 (§0.2) — แก้เฉพาะจุดที่ Legal ระบุใน `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` และคงสถานะ DRAFT — NOT FOR SENDING | CMO (@cmo-mark) | Legal (@legal-tulya) | draft v2 (ไฟล์ใหม่/เวอร์ชันที่ระบุชัดในรายงานส่งตรวจ ห้ามทับของเดิมโดยไม่บันทึก) | path v2 + รายการแก้ผูกกับข้อที่ Legal เปิดไว้ทุกข้อ; checklist ท้ายไฟล์ระบุข้อที่ปิด/ยังเปิด; ยืนยันยังไม่มีการส่งผู้ใช้จริง | **ผ่าน:** Legal recheck ลงนามว่าปิดครบ / **ไม่ผ่าน:** ยังมีข้อเปิดหรือส่งจริงก่อนผ่าน = ห้ามใช้ | Legal verdict (1B-LEGAL) |
| 1C-ORCH | **Orchestrator บันทึก Wave 1C ลง tracker นี้** — B3 แก้/B4 final (§0.2), แถว Wave 1C นี้ (§1.6), ลำดับขั้นถัดไปด้านล่าง และบันทึก §7 | Orchestrator (@orchestrator-wut ใต้ COO) | COO (@coo-kit) | `docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` ฉบับ Wave 1C | `git status --porcelain` + `git diff` เฉพาะไฟล์ tracker ก่อน–หลังแก้; grep §0.2/§1.6/Gate NOT PASSED | **ผ่าน:** บันทึกครบและแก้เฉพาะ tracker / **ไม่ผ่าน:** แตะไฟล์อื่นหรือสร้าง dispatch ปลอม | ผล Wave 1B ที่รายงาน (§0.2) |

**ลำดับขั้นถัดไปตามลำดับ (ห้ามข้ามขั้น):**

1. **QA ผ่านเฉพาะขั้น local artifact** — 1C-QA report ออกจริงและ verdict ผ่านเฉพาะ local artifact (commit/wheel ในเครื่อง/worktree) เท่านั้น ยังไม่รวม Release สาธารณะ
2. **CEO เสนอ Owner อนุมัติ push/PR + GitHub pre-release** — Owner เคาะก่อน จึง push `feat/2027-rc-freeze` และเผยแพร่ pre-release ได้
3. **QA ตรวจ Release asset ซ้ำ** — โหลด asset จาก GitHub Release จริงมา `sha256sum` ซ้ำโดย Checker ≠ Maker (ห้ามใช้ไฟล์ใน worktree ของ Maker เป็นหลักฐานขั้นนี้)
4. **Legal recheck + Owner เคาะอายุ/เขตอำนาจ/ช่องทางข้อมูล** — Legal ตรวจ CMO v2 ซ้ำจนผ่าน และ Owner ตัดสินเรื่องอายุผู้เข้าร่วม, เขตอำนาจกฎหมาย และช่องทางเก็บ/ส่งข้อมูล
5. **จึงส่ง kit คนแรกได้** — เฉพาะเมื่อขั้น 1–4 ครบ: ส่ง kit อย่างเดียวตามแผน sequential (Checker ≠ ผู้ส่ง kit) โดยห้าม coach/demo

ขาดขั้นใดขั้นหนึ่ง = หยุดที่ขั้นนั้น และ Gate G0–G5 ยังคง **NOT PASSED**

### 1.7 Wave 1D (2027-01-01) — ปิด H-11 + ตรวจกระบวนการ QA + เตรียม Release ร่าง + Decision Package

> QA local pass (§0.3) คือขั้น 1 ของลำดับใน §1.6 ที่เสร็จแล้ว — **ไม่ใช่ Release/E1 ผ่าน** Gate G0–G5 ยัง **NOT PASSED**
> ลำดับบังคับรอบนี้ (แทนลำดับข้อ 2–5 ใน §1.6 โดยเพิ่ม Pipeline Audit ก่อน Owner): **เอกสาร H-11 ผ่าน → Pipeline Audit → Owner อนุมัติ Release → QA โหลด asset ซ้ำ → Legal recheck หลัง Owner เติมค่า → ส่ง kit คนแรก**

| แถว | งาน | Owner (Head) | ผู้ตรวจ (≠ผู้ทำ) | Deliverable | หลักฐานที่ต้องแนบ | เกณฑ์ผ่าน / ไม่ผ่าน | Dependency |
|:----|:----|:-------------|:----------------|:------------|:-----------------|:--------------------|:-----------|
| 1D-PROD | **Product แก้ `OUTSIDER-KIT.md` (F10 + §13)** ให้ตรงพฤติกรรม RC จริง (`commit_source=baked`, `c9a9e123…`) — แก้เฉพาะเอกสาร ไม่แตะโค้ด (ถ้าแตะโค้ดต้อง rebuild + QA ตรวจ sha/anchor ชุดใหม่) | Product (@product-produck) | QA Head (`@qa`) | `docs/rung1/OUTSIDER-KIT.md` ฉบับแก้ (F10/§13) | `git diff` เฉพาะไฟล์ kit; grep ยืนยันข้อความ F10 แบบเก่า (`commit: unknown … ยังไม่แก้`) หายไปและข้อความ baked ตรง QA §4.1; ยืนยัน wheel sha ไม่เปลี่ยน (หรือ rebuild พร้อม sha ชุดใหม่ให้ QA) | **ผ่าน:** H-11 ฝั่ง kit ปิดและ QA ยืนยันข้อความตรงพฤติกรรมจริง / **ไม่ผ่าน:** ยังเหลือข้อความขัด RC หรือแก้โค้ดโดยไม่ rebuild+ตรวจซ้ำ | QA report H-11 (§0.3) |
| 1D-AUDIT | **Pipeline Auditor ตรวจกระบวนการ QA** — ตรวจว่า QA เป็น Checker อิสระจริง (venv/worktree/data-dir ของ QA, exit code วัดตรง, ไม่คัดลอก Maker) และ verdict แยกขั้น §5.1/H-11 ไม่ถูกเหมารวมเป็น PASS | Pipeline Auditor (`@pipeline-auditor`) | COO (@coo-kit) | บันทึกตรวจกระบวนการของ Auditor (path ไฟล์ของ Auditor) | path บันทึก + รายการตรวจผูก QA report §8 (วิธีรัน/กับดัก import/port/data-dir); spot-check exit code อย่างน้อย targeted suite + tamper จากรายงาน; ยืนยัน Maker≠Checker | **ผ่าน:** กระบวนการตรวจซ้ำได้และไม่มีการอ้างเกิน verdict / **ไม่ผ่าน:** พบ QA ใช้ผล Maker หรือข้ามขั้นที่ยังทำไม่ได้โดยไม่บันทึก | QA report ตัวจริง (§0.3) |
| 1D-ENG | **Engineering เตรียม release package ร่าง** (release notes: ข้อจำกัด F11/F12, unsigned, departments B4 final, วิธีติดตั้ง) — **ห้าม execute**: ห้าม push, ห้ามสร้าง GitHub Release/pre-release, ห้าม live paid call ในรอบเตรียมนี้ | CTO/Engineering (@cto) | QA Head (`@qa`) | release package ร่าง (ไฟล์ notes + รายการ asset ที่จะอัปโหลด) | path ไฟล์ร่างระบุสถานะ DRAFT; grep notes มีข้อจำกัดครบ; `sha256sum -c` บน handed-off artifact exit 0 (หลักฐาน local เท่านั้น ไม่ใช่ Release); ยืนยันเป็นลายลักษณ์อักษรว่ายังไม่มีการ push/upload | **ผ่าน:** ร่างพร้อมให้ Owner อนุมัติตาม Decision Package (ก) โดยยังไม่ execute / **ไม่ผ่าน:** มีการ push/upload จริงก่อน Owner อนุมัติ หรือ notes ขาดข้อจำกัด | 1D-PROD (H-11) |
| 1D-ORCH | **Orchestrator บันทึก Wave 1D ลง tracker นี้** — verdict §0.3, แถว §1.7 นี้, Decision Package ด้านล่าง, บันทึก §7 | Orchestrator (@orchestrator-wut ใต้ COO) | COO (@coo-kit) | `docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` ฉบับ Wave 1D | `git status --porcelain` + `git diff` เฉพาะไฟล์ tracker ก่อน–หลังแก้; grep §0.3/H-11/Decision Package/NOT PASSED | **ผ่าน:** บันทึกครบ แก้เฉพาะ tracker / **ไม่ผ่าน:** แตะไฟล์อื่นหรือสร้าง dispatch ปลอม | QA report ตัวจริง |

#### Decision Package ที่รอ Owner (ห้ามกรอกแทน Owner — Orchestrator/Legal/CMO ห้ามเติมค่าจริง)

**（ก）อนุมัติ push/PR + GitHub pre-release `v0.2.0-rc.1` หลังเอกสารผ่าน**

- เงื่อนไขก่อน: H-11 ผ่าน (1D-PROD) + Pipeline Audit ผ่าน (1D-AUDIT) แล้วเท่านั้นจึงเสนอได้
- ☐ อนุมัติ push `feat/2027-rc-freeze` + เปิด PR + สร้าง GitHub pre-release `v0.2.0-rc.1` (wheel + `SHA256SUMS` + release notes)
- ☐ ไม่อนุมัติ / ให้แก้เพิ่ม: ______
- Owner ลงชื่อ/วันที่: ______

**（ข）ค่า consent ที่ขาด — ข้อเสนอเริ่มต้นของ Legal/CMO ให้ Owner ยืนยัน/แก้ (ช่องขวาคือค่าจริงที่ Owner ต้องกรอกเอง)**

| รายการที่ขาด | ข้อเสนอเริ่มต้น (Legal/CMO — ยังไม่ใช่ค่าตัดสิน) | ค่าที่ Owner กรอกจริง |
|:-------------|:--------------------------------------------------|:----------------------|
| ผู้ควบคุมข้อมูล + ช่องติดต่อ | ทีม AXIS/โปรเจกต์เป็นผู้ควบคุมข้อมูลเฉพาะส่วนที่ผู้ทดสอบส่งกลับ; ช่องติดต่อ = ช่องทาง 1–1 เดียวกับที่ส่ง kit (CMO draft §ค ใช้ถ้อยคำ "ช่องทางที่ตกลงกัน" โดยยังไม่ระบุชื่อ/ที่อยู่ติดต่อ) | ______ |
| ระยะเก็บ / ลบ | เก็บเฉพาะฟอร์ม + หลักฐาน M1–M6 เท่าที่จำเป็นจนปิดรอบและสรุปผล; ระยะเวลาเป็นวัน/เงื่อนไขลบให้ Legal กำหนดหลัง Owner เคาะ (tracker นี้ไม่ตั้งตัวเลขเอง) | ______ |
| ช่องถอนตัว | ผู้ทดสอบถอนความยินยอม/ขอลบข้อมูลที่ส่งให้ผ่านช่องทาง 1–1 ช่องทางเดียวกันกับที่ใช้ติดต่อ | ______ |
| บทบาทผู้เข้าถึง + ผู้รับเรื่อง secret | Checker (≠ ผู้ส่ง kit) เข้าถึงฟอร์ม/หลักฐาน M1–M6; **ห้ามรับ/เก็บ** API key, seed phrase, private key — หากมี secret หลุดมา ผู้ส่ง kit ส่งต่อให้ Legal ตรวจและ Owner ตัดสิน โดยไม่บันทึกค่า secret ลงไฟล์ใด | ______ |
| ผู้ส่ง kit + ช่องทาง 1–1 | บุคคลเดียวที่ระบุชื่อได้ชัดเจน (CMO draft: "กำหนดชื่อหลัง Legal/Freeze อนุมัติ") ส่ง kit ทาง 1–1 โดยไม่ coach/ไม่ demo (Checker ต้องเป็นคนละคนกับผู้ส่ง) | ______ |
| ยืนยันข้อเสนอ 18+ / ประเทศไทยรอบแรก / ไม่ขอ recording รอบแรก | ข้อเสนอเริ่มต้นให้ Owner ยืนยัน: ผู้ทดสอบอายุ 18+ · ตั้งต้นในประเทศไทยรอบแรก · **ไม่ขอ screen recording ในรอบแรก** (ใช้เฉพาะฟอร์ม + ไฟล์ที่ผู้ทดสอบเลือกส่งเอง) | ☐ ยืนยันตามข้อเสนอ ☐ แก้เป็น: ______ |

> ค่าในช่องขวาต้องเป็นลายลักษณ์อักษรจาก Owner ก่อน Legal recheck ขั้นสุดท้าย — ระหว่างที่ยังว่าง ห้ามส่ง kit คนแรก และห้ามใช้ข้อความ consent ใน CMO draft เป็นความยินยอมจริง

**ลำดับห้ามข้าม (Wave 1D → ส่ง kit คนแรก):**
เอกสาร H-11 ผ่าน (1D-PROD) → Pipeline Audit (1D-AUDIT) → Owner อนุมัติ Release ตาม Decision Package (ก) → QA โหลด asset จาก Release จริงซ้ำ (§5.1) → Legal recheck หลัง Owner เติมค่า Decision Package (ข) → จึงส่ง kit คนแรกได้

---

## 2. Gate G0–G5 ของ Phase 0 (นิยามเฉพาะ tracker นี้)

> ⚠️ Gate ชุดนี้คือเกตของ **Phase 0 tracker นี้** ไม่ใช่ SDLC loop G0–G8 (`config/sdlc-loop.json`) — ห้ามปนกัน

| Gate | ชื่อ | ผ่านเมื่อ (ครบทุกข้อ) | ผู้เซ็น (≠ผู้ทำหลัก) | หลักฐานปิด Gate | ถ้าไม่ผ่าน |
|:----:|:-----|:----------------------|:--------------------|:----------------|:----------|
| **G0** | **Freeze ล็อกความจริงตั้งต้น** | Freeze Memo ออกแล้วและ CEO ตรวจอ้างอิงครบ + Tracker นี้เปิดอยู่ + ไม่มี dispatch/handoff ปลอมก่อน G0 | CEO (@ceo-turbo) | `docs/rung1/2027-FREEZE-MEMO.md` + บันทึกเซ็นใน Dashboard สัปดาห์ 1 | ห้ามออก HANDOFF จริง (§4); ห้ามเริ่ม audit ที่อ้างข้อเท็จจริงชุดใหม่ |
| **G1** | **Truth Audit ครบ 3 แหล่ง** | ข้ออ้าง STATUS หลักทุกข้อถูกตรวจ เอกสาร↔โค้ด↔หลักฐานรันจริง; ข้อขัดแย้งถูกบันทึกเป็น finding มี owner | COO (@coo-kit) (CTO เป็นผู้ทำ audit) | Checklist + ตารางผลตรวจ (§1.2) + exit code ทุกแถว | กลับไปทำแถวที่ขาด; ห้ามสรุป "ระบบพร้อม" |
| **G2** | **RC Checklist ผ่านบน SHA เดียว** | RC ชี้ commit เดียว; clean-install rehearsal ได้ไฟล์จริง; test evidence ผูก SHA; tamper-test exit ≠0 | Product (@product-produck) (CTO/QA เป็นผู้ทำ) | RC SHA + ผลรันทุกคำสั่ง (§1.3) | RC ตัวนั้นตก; เลือก SHA ใหม่แล้วรัน §1.3 ใหม่ทั้งชุด |
| **G3** | **E1 Kit พร้อมใช้โดยไม่ถาม** | ช่องโหว่เอกสารที่กระทบ unaided ปิดแล้ว; ข้อความชวนผ่าน Legal; แผนวัด M1–M6 พร้อม | Legal (@legal-tulya) + Product (@product-produck) | kit ฉบับแก้ + บันทึก Legal + แผนวัดผล (§1.4) | ห้ามชวนคนนอกจริง; แก้ kit ก่อน |
| **G4** | **มีคนนอกชั้น A จริงและพร้อม** | ผู้สมัครผ่าน D1–D6, เป็นชั้น A (§3 ของ E1 criteria), มีเครื่องตัวเอง + หา key ได้เอง, ไม่เคยเห็น AXIS มาก่อน | CMO (@cmo-mark) ทำคัดกรอง → CEO ตรวจซ้ำ | ตารางคัดกรอง + คำประกาศ 3 ข้อ (§1.4) | ได้แค่ชั้น B = partial เท่านั้น ห้ามอ้างปิด E1 |
| **G5** | **Go/No-Go วันรัน E1** | G0–G4 ผ่านครบ + RC SHA ไม่เปลี่ยนตั้งแต่ G2 + dry-run โปรโตคอลใช้ได้ | CEO (@ceo-turbo) | บันทึก Go/No-Go (§1.4 แถวสุดท้าย) | No-Go = ระบุเงื่อนไขค้าง + วันทบทวน ห้ามรัน |

> G5 ผ่าน ≠ E1 ผ่าน — E1 ผ่านตัดสินจากผลรันจริงของผู้ทดสอบ (M1–M6, unaided ≤1) เท่านั้น ซึ่งอยู่นอกขอบเขต tracker นี้

---

## 3. Critical Path และงานขนาน (เริ่มได้ทันที ไม่ชนไฟล์กัน)

### 3.1 Critical Path 14 วันแรก (ช้าตัวนั้นช้าทั้งสาย)

```
D1      Tracker เปิด (ไฟล์นี้) ──┐
D1–D2   Freeze Memo (Product) ──► G0 (CEO เซ็น) ──► ออก HANDOFF จริงได้ (§4)
D4      Truth Audit Checklist (CTO) ──► D4–D8 Audit 3 แหล่ง ──► G1
D9–D10  RC Checklist + ล็อก SHA (CTO) ──► D9–D13 rehearsal/test/tamper ──► G2
D12–D14 สรุป finding + owner ทุกข้อ (Orchestrator รวบรวม, COO ตรวจ)
```

- **คอขวดที่แท้จริงคือ G0** — HANDOFF จริงทุกตัวรอ Freeze Memo; งานที่เริ่มก่อน G0 ได้มีเฉพาะงานร่างในไฟล์ของตัวเอง (ตาราง §3.2)
- ถ้า Freeze Memo ช้า → ทุกอย่างหลัง G0 เลื่อนตามตัวเลขวันเดียวกัน; งานขนานใน §3.2 คือวิธีเดียวที่ลดความเสียหาย

### 3.2 งานขนานที่ทำได้ทันทีตั้งแต่ Day 1 (ไฟล์คนละ path — ห้ามแก้ไฟล์เดียวกัน)

| งานขนาน | ไฟล์ของตัวเอง (ห้ามใครแตะทับ) | Owner | เริ่มได้เมื่อ | ชนกับงานอื่นไหม |
|:---------|:------------------------------|:------|:-------------|:----------------|
| Product memo | `docs/rung1/2027-FREEZE-MEMO.md` | Product | Day 1 | ไม่ — ไฟล์ใหม่ของ Product |
| Architect/CTO checklist | `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` | CTO | Day 1 (ร่างโครง) / เต็มรูปหลัง G0 | ไม่ — ไฟล์ใหม่ของ CTO |
| CMO draft (ฉบับร่าง ยังไม่ส่ง) | `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` | CMO | Day 1 | ไม่ — ไฟล์ใหม่ของ CMO |
| CFO policy draft | `finance/2027-BUDGET-POLICY-APPROVED-2027-01-01.md` | CFO | Day 1 | ไม่ — ไฟล์ใหม่ของ CFO |
| Legal review note | บันทึกในไฟล์ของ CMO draft เป็นหัวข้อแยก หรือไฟล์ใหม่ของ Legal เท่านั้น | Legal | เมื่อ CMO draft มีฉบับแรก | ห้ามแก้ไฟล์ CMO ตรง ๆ โดยไม่บันทึก — ใช้หัวข้อ review แยก |

> งานขนานข้างบนเป็น **งานร่าง/เตรียมเอกสาร** ไม่ใช่งาน execution และไม่ใช่ HANDOFF —
> การออก HANDOFF จริงยังต้องรอเงื่อนไข §4 ครบ

---

## 4. วิธีออก HANDOFF จริงตาม SOP-03 (ทำได้หลัง Freeze Memo ออก / ผ่าน G0 เท่านั้น)

> ใน Wave 1 นี้ **ยังไม่มีการออก HANDOFF ใด ๆ** — ส่วนนี้เป็นวิธีปฏิบัติสำหรับขั้นต่อไปเท่านั้น

1. **เตรียม Payload** ตามแบบ SOP-03 §2 (`sop/SOP-03-handoff.md`) ให้ครบทุกช่องบังคับ:
   `id`, `from`, `to`, `work_item`, `status`, `summary`, `artifacts[]`, `pending[]`, `decisions[]`,
   **`acceptance_criteria[]` (วัดได้), `deadline` (YYYY-MM-DD), `priority` (P0–P3)**
   — ไม่มี acceptance criteria หรือไม่มี deadline = ส่งไม่ได้ (Quality Gate ของ SOP-03)
2. **Mirror Gate** — งาน L3+ ต้องผ่าน mirror gate ตาม ADR-028 (≥60%) ก่อนส่ง; manual 3 คำถามใช้เฉพาะตอน busd ล่มและต้องระบุว่าใช้ fallback
3. **เช็ค D2+ ของผู้รับ** — เปิด `profiles/CERTIFICATION-REGISTRY.md` ก่อนส่งงาน execution; ผู้รับ D0 ต้องแนบแผน D2 test ในงาน
4. **บันทึกจริง** — บันทึก handoff ใน `bus/dispatch/` หรือ `bus/queue/` ตาม SOP-03 §4 (นี่คือจุดเดียวที่ dispatch เกิดได้)
5. **Receiver Confirmation (บังคับก่อนเริ่มงาน)** — ผู้รับยืนยัน 3 สิ่ง (acknowledge_context / understand_pending / take_over) ด้วยคำสั่งที่ SOP-03 กำหนด:

   ```bash
   python3 workers/handoff_confirm.py --handoff HANDOFF-NNN --to <department-id> --status acknowledged
   # ทดสอบก่อนบันทึกจริง: เติม --dry-run
   ```

   Confirmation Record เก็บที่ `bus/dispatch/confirmations/{HANDOFF_ID}-{status}-{timestamp}.json`
6. **Quality Gate ปิดท้าย:** ไม่มี confirmation record สถานะ `acknowledged` = ห้ามเริ่ม execution เด็ดขาด;
   `need_clarify` = ส่ง clarification เพิ่ม; `rejected` = แก้ payload แล้วส่งใหม่

---

## 5. แม่แบบ Dashboard วันศุกร์ (1 หน้า — ตัวเลข + ลิงก์หลักฐานเท่านั้น)

> ใช้ทุกวันศุกร์ตลอด Day 1–28; Orchestrator เป็นผู้รวบรวม, COO เป็นผู้ตรวจก่อนส่ง CEO — ห้ามเขียน ✅ ที่ไม่มี path/exit code กำกับ

```markdown
# Dashboard Phase 0 — วันศุกร์ที่ YYYY-MM-DD (Day N/28)
ผู้รวบรวม: Orchestrator (@orchestrator-wut) · ผู้ตรวจ: COO (@coo-kit) · สถานะรวม: NOT PASSED / <gate ปัจจุบัน>

## ตัวเลขสัปดาห์นี้
- งานที่ปิดโดยมีหลักฐานตรวจแล้ว: X / Y แถว (ลิงก์ตาราง §1)
- Gate: G0 ☐ · G1 ☐ · G2 ☐ · G3 ☐ · G4 ☐ · G5 ☐   (ติ๊กเฉพาะ gate ที่ผู้เซ็นแนบลิงก์หลักฐานแล้ว)
- Test ชุดล่าสุด: <คำสั่งเต็ม> → N passed / M failed, exit <code> (ลิงก์ไฟล์ผลรัน)
- RC SHA ปัจจุบัน: <sha เต็ม หรือ "ยังไม่ล็อก"> · เปลี่ยนจากสัปดาห์ก่อน: ใช่/ไม่ใช่ (ถ้าใช่ = G2 ตก ต้องรันใหม่)

## หลักฐานประจำสัปดาห์ (path + exit code ทุกบรรทัด)
- <งาน>: <path> · exit <code> · ผู้ตรวจ: <ชื่อ> (≠ ผู้ทำ: <ชื่อ>)
- ...

## Blockers (ระบุว่าใคร/อะไร/กระทบแถวไหน)
- <blocker>: เจ้าของงานแก้ <Head> · เส้นตาย <YYYY-MM-DD> · กระทบ Gate <G?>

## สัปดาห์ถัดไป (3 งานแรก + เจ้าของ)
1. <งาน> — <Owner Head> — เสร็จเมื่อ <เกณฑ์ใน §1>
2. ...
```

---

## 6. นิยาม "ผ่าน E1" ที่ tracker นี้จะไม่ตัดสินเอง

ตาม `docs/rung1/E1-OUTSIDER-CRITERIA.md`: คนชนะ = มนุษย์ที่ไม่เคยเห็น AXIS มาก่อน ติดตั้งบนเครื่องตัวเอง
ตามเอกสารเท่านั้น (ไม่ได้รับความช่วยเหลือ, ถามได้ ≤1 ครั้ง) และได้ไฟล์งานจริง 1 ไฟล์ —
ตัวชี้วัด M1 (เวลา <30 นาที) · M2 (ถาม ≤1) · M3 (ได้ไฟล์ .md จริง) · M4 (ใช้ key ตัวเอง) ·
M5 (เห็นต้นทุนก่อนรัน) · M6 (`verify.sh` exit 0)
งานสัปดาห์ 3–4 ใน tracker นี้เตรียมเงื่อนไขให้การรันนั้นวัดได้จริง — **ไม่ได้อ้างว่า E1 ผ่าน**

---

## 7. บันทึกการเปิด Tracker (หลักฐาน Wave 1)

- ตรวจก่อนสร้างไฟล์ (อ่านอย่างเดียว): `git status --porcelain=v1 -b` → branch `feat/file-bridge`, working tree มีงานค้างเดิมอยู่ก่อนแล้ว (ไม่แตะต้อง)
- ตรวจว่าไฟล์ปลายทางไม่มีอยู่เดิม: `ls docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` → No such file or directory (ไม่ทับไฟล์ใคร)
- แหล่งอ้างอิงที่อ่านก่อนเขียน: `rules/06-certification.md`, `sop/SOP-03-handoff.md`, `docs/STATUS.md`, `profiles/CERTIFICATION-REGISTRY.md`, `docs/rung1/E1-OUTSIDER-CRITERIA.md`
- **ใน Wave นี้ไม่มีการสร้างไฟล์ใน `bus/` และไม่มี HANDOFF/dispatch ใด ๆ เกิดขึ้น**

### Wave 1B — บันทึกการแก้ tracker (Orchestrator, 2027-01-01)

- ก่อนแก้: `git status --porcelain=v1 -b -- docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` → `?? docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` (branch `feat/file-bridge`, ไฟล์ยัง untracked) และ `git diff -- <tracker>` ว่าง (ไฟล์ untracked)
- แก้ path สมมติใน `docs/plans/` → ไฟล์จริง 10 จุด: Freeze Memo → `docs/rung1/2027-FREEZE-MEMO.md` (3 จุด) · Cost/Budget Policy → `finance/2027-BUDGET-POLICY-APPROVED-2027-01-01.md` (2 จุด) · E1 Outreach Draft → `docs/rung1/2027-FOUNDING-TESTERS-SCREENING-DRAFT.md` (2 จุด) · Truth-Audit/RC Checklist → `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` (3 จุด)
- เพิ่ม §0.1 บันทึกการตัดสินใจ CEO 2027-01-01 (B1–B4) และ §1.5 แถว Wave 1B (1B-ENG / 1B-LEGAL / 1B-QA / 1B-ORCH) พร้อมเงื่อนไขเปิด Wave ถัดไป
- หลังแก้: ตรวจซ้ำด้วย `git status`/`git diff` เฉพาะไฟล์ tracker และ `grep` หากลุ่มชื่อสมมติเดิม (ผลบันทึกท้ายรอบ Wave 1B) — ห้ามแตะไฟล์อื่น, ห้ามสร้าง bus dispatch ปลอม, ห้าม commit ในรอบนี้
- สถานะ Gate: **G0–G5 ยังเป็น NOT PASSED ทั้งหมด** จนกว่า QA จะตรวจ RC จริงและ Legal จะตรวจผ่านตาม §1.5

### Wave 1C — บันทึกการแก้ tracker (Orchestrator, 2027-01-01)

- ก่อนแก้: `git status --porcelain=v1 -b -- docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` → `??` (branch `feat/file-bridge`, ไฟล์ untracked) และ `git diff -- <tracker>` ว่าง (exit 0)
- เพิ่ม §0.2: B3 แก้ความเข้าใจ (proven pool = `chinese-ai/v1` ตาม EVIDENCE.md:26, `free-credits-pools` พิสูจน์ไม่ได้ คง preset เดิม) + B4 final (ไม่ขยายอายุใน RC1, disabled default, ทบทวนภายใน 2027-01-20, หากไม่จำเป็นถอดออกหลัง 2027-01-31) + ผล Maker ของ Engineering (commit `c9a9e123`, 208 passed, wheel `8a30b965…`, rehearsal โดย Maker) พร้อมคำเตือน Maker≠Checker ยังไม่ครบ
- เพิ่ม §1.6: แถว 1C-QA (QA rerun อิสระ → `docs/rung1/2027-QA-RC-VERIFICATION-REPORT.md`), 1C-CMO (revise v2 ตาม Legal 🔴), 1C-ORCH (บันทึกนี้) และลำดับขั้นถัดไป 5 ขั้น (QA local artifact → Owner อนุมัติ push/PR+pre-release → QA ตรวจ Release asset → Legal recheck + Owner เคาะอายุ/เขตอำนาจ/ช่องทางข้อมูล → จึงส่ง kit คนแรก)
- หลังแก้: ตรวจซ้ำ `git status`/`git diff` เฉพาะไฟล์ tracker + grep §0.2/§1.6 — ห้ามแตะไฟล์อื่น, ห้ามสร้าง dispatch ปลอม, ห้าม commit ในรอบนี้
- สถานะ Gate: **G0–G5 ยัง NOT PASSED ทั้งหมด** จนกว่า QA report จริงจะมา (Maker≠Checker ยังไม่ครบ)

### Wave 1D — บันทึกการแก้ tracker (Orchestrator, 2027-01-01)

- ก่อนแก้: `git status --porcelain=v1 -b -- docs/plans/2027-PHASE0-EXECUTION-TRACKER.md` → `??` (branch `feat/file-bridge`, ไฟล์ untracked) และ `git diff -- <tracker>` ว่าง (exit 0); §0.3 verdict จาก QA report บันทึกไว้แล้วในรอบก่อน
- เพิ่ม §1.7: แถว 1D-PROD (Product แก้ OUTSIDER-KIT F10+§13, ผู้ตรวจ=QA) · 1D-AUDIT (Pipeline Auditor ตรวจกระบวนการ QA, ผู้ตรวจ=COO) · 1D-ENG (Engineering เตรียม release package ร่าง ห้าม execute, ผู้ตรวจ=QA) · 1D-ORCH (บันทึกนี้, ผู้ตรวจ=COO)
- เพิ่ม Decision Package รอ Owner ใน §1.7: (ก) อนุมัติ push/PR + GitHub pre-release `v0.2.0-rc.1` หลังเอกสารผ่าน (ช่องลงชื่อ Owner เว้นว่าง) · (ข) ค่า consent ที่ขาด 6 รายการ พร้อม**ข้อเสนอเริ่มต้นของ Legal/CMO** และช่อง "ค่าที่ Owner กรอกจริง" เว้นว่างไว้ — ห้ามกรอกแทน Owner
- ลำดับห้ามข้าม: เอกสาร H-11 ผ่าน → Pipeline Audit → Owner อนุมัติ Release → QA โหลด asset ซ้ำ → Legal recheck หลัง Owner เติมค่า → ส่ง kit คนแรก
- หลังแก้: ตรวจซ้ำ `git status`/`git diff` เฉพาะไฟล์ tracker + grep §0.3/§1.7/Decision Package — ห้ามแตะไฟล์อื่น, ห้าม commit ในรอบนี้
- สถานะ Gate: **G0–G5 = NOT PASSED** (QA local pass บน handed-off artifact ไม่เท่ากับ Release/E1 ผ่าน; §5.1 ยังทำไม่ได้และ H-11 ยังตก)

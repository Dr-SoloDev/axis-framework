# 2027 RC Release Notes — DRAFT (ยังไม่เผยแพร่)

> **สถานะ: ร่างเท่านั้น — ห้ามเผยแพร่ไฟล์นี้เป็น release notes ตัวจริงจนกว่า Owner จะอนุมัติในขั้นตอนท้ายของ §ค**
> วันที่ร่าง: 2027-01-01 · ผู้ร่าง (Maker): Head of Engineering (`@engineering-changful`, Wave 1D) · ผู้ตรวจที่รออยู่: QA + Pipeline Auditor (Maker ≠ Checker) · ผู้อนุมัติเผยแพร่: Owner / CEO
> **งานรอบ Wave 1D นี้ไม่ทำ:** push branch, เปิด PR, สร้าง GitHub Release, merge `main` — ทุกขั้นอยู่ใน §ค แบบหยุดรอ approval ก่อนแต่ละขั้น
> ข้อเท็จจริงของไฟล์ที่จะแจก (ตรวจสดจากไฟล์จริง 2027-01-01): wheel `solocorp-0.2.0rc1-py3-none-any.whl` (ชื่อไฟล์ใช้รูปแบบ PEP 440 ของ `0.2.0-rc.1`) sha256 `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` build จาก commit `c9a9e123635a503e67393d9e4e56e1e1413a4a5e` บน branch `feat/2027-rc-freeze` (ฐาน `origin/main` `5d3a82de`)

---

## ก. Release notes ฉบับสาธารณะ (ร่าง) — v0.2.0-rc.1 pre-release

> ข้อความด้านล่างนี้คือร่างสำหรับวางใน GitHub Release เมื่อถึงขั้นอนุมัติเท่านั้น ยังไม่ได้ประกาศใช้

### SoloCorp App `v0.2.0-rc.1` (pre-release)

รุ่นทดลองใช้งานเชิงเทคนิคล่วงหน้า (pre-alpha) สำหรับผู้รับเชิญกลุ่มเล็ก — **ไม่ใช่ Public Launch และไม่ใช่รุ่นสำหรับใช้งานจริงจัง** ข้อจำกัดต่อไปนี้เป็นส่วนหนึ่งของรุ่นนี้โดยตั้งใจ อ่านก่อนติดตั้ง:

**วิธีติดตั้ง**

1. ดาวน์โหลด `solocorp-0.2.0rc1-py3-none-any.whl` และ `SHA256SUMS` ไว้โฟลเดอร์เดียวกัน
2. ตรวจไฟล์: `sha256sum -c SHA256SUMS` ต้องได้ `OK` (ในรุ่นนี้ sha256 ของไฟล์ wheel คือ `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70`)
3. ติดตั้งใน venv แยกหรือ `pipx install ./solocorp-0.2.0rc1-py3-none-any.whl` แล้วรัน `solocorp` (เปิดแอปที่พอร์ตเริ่มต้น 8766) — ไม่ต้องมี checkout ของ repo

**ค่าใช้จ่ายและข้อมูลของคุณ**

- **BYO key:** ใช้ API key ของ provider ที่คุณเลือกและจ่ายค่าใช้งานกับ provider นั้นเอง SoloCorp ไม่มีเซิร์ฟเวอร์เก็บ key ของคุณ และไม่มีการเรียกเก็บเงินจาก SoloCorp ในรุ่นนี้
- **ไม่มี cloud / ไม่มี billing:** แอปทำงานบนเครื่องของคุณแบบผู้ใช้คนเดียว ไม่มีบัญชีผู้ใช้หลายคน ไม่มีบริการบนคลาวด์ของ SoloCorp
- ถ้าพิมพ์ชื่อรุ่นที่ไม่อยู่ในตารางราคา ค่าประมาณต้นทุนจะแสดง `unknown` — เราไม่เดาราคาแทน

**Provider ที่พิสูจน์แล้ว (สำคัญ)**

- พิสูจน์กับ provider จริงเพียง **1 ราย** คือ MAXPLUS เส้น `https://api.maxplus-ai.cc/chinese-ai/v1` กับรุ่น `deepseek-v4-flash` (หลักฐาน real-vendor E2E วันที่ 2026-12-04) preset อื่นในหน้า Settings และ provider แบบพิมพ์ `base_url` เอง **ยังไม่ได้ทดสอบกับผู้ให้บริการจริง** ใช้โดยผู้ใช้รับความเสี่ยงเอง
- **Gateway ที่มีเฉพาะ `/responses` ใช้ไม่ได้:** แอปเรียกเฉพาะ `/chat/completions` เท่านั้น ถ้าใส่ `base_url` ลงท้าย `/responses` แอปจะจบแบบ fail-fast พร้อมข้อความอธิบายข้อจำกัดนี้ ทันทีที่บันทึกค่าและตอนจะเรียกใช้งาน (ไม่มีการปรับเส้นทางเงียบ ๆ ไปปลายทางอื่น)

**การเริ่มใช้งานครั้งแรก**

- fresh install เปิดเฉพาะ module หลัก 3 ตัว (`solocorp`, `central-bus`, `cto`) ค่าเริ่มต้น ส่วน `content-creator` เริ่มแบบ **disabled** ตามนโยบายค่าเริ่มต้น — ก่อนใช้ `solocorp draft` ให้เปิดแอป เปิดหน้า Modules (MCP hub) แล้วเปิด `content-creator` เองก่อน ถ้ายังไม่เปิด คำสั่ง draft จะจบพร้อมข้อความแนะนำขั้นตอนนี้ ไม่ใช่ error ลึกลับ
- หน้า Settings แสดง endpoint จริงที่จะเรียกเสมอ (`จะเรียก: <base_url>/chat/completions`) ตรวจก่อนกดบันทึก

**Evidence bundle**

- `solocorp evidence` สร้าง bundle พร้อม `MANIFEST.md` ที่บันทึก commit ของต้นทางที่ build รุ่นนี้ (baked build anchor ในไฟล์ที่ติดตั้ง) และ `verify.sh` สำหรับตรวจซ้ำ
- bundle **ยังไม่มีลายเซ็นดิจิทัล (unsigned):** `verify.sh` ตรวจจับไฟล์ที่ถูกเพิ่ม/ลบ/แก้ไขทีละไฟล์ได้ แต่การเขียนทั้ง bundle ใหม่ให้สอดคล้องกันเองตรวจจับไม่ได้ด้วยกลไกนี้เพียงอย่างเดียว anchor ของ commit คือจุดยึดภายนอกที่ช่วยลดความเสี่ยง ไม่ใช่ลายเซ็น
- wheel sha256 ไม่ได้ฝังในตัว wheel เอง (ไฟล์แฮชตัวเองไม่ได้) — ใช้ `SHA256SUMS` ที่มากับไฟล์ดาวน์โหลดเป็นตัวเทียบภายนอก

**Departments bridge**

- module `departments` เป็น org directory แบบอ่านอย่างเดียว **ไม่ใช่แผนก** และปิดเป็นค่าเริ่มต้นในรุ่นนี้
- bridge นี้มีวันหมดอายุ **2027-01-31** ตามที่ระบุในระบบ การตัดสินใจว่าจะขยาย ปลดออก หรือคงพร้อมป้ายหมดอายุจะประกาศแยกก่อนถึงวันดังกล่าว ผู้ใช้ไม่ควรพึ่ง bridge นี้เป็นส่วนถาวรของงาน

**ข้อจำกัดอื่นที่ยังจริง**

- ข้อความใน release นี้ไม่ได้หมายความว่า provider อื่นใช้ได้ ไม่ได้การันตีผลลัพธ์ของโมเดล และไม่ใช่คำแนะนำกฎหมาย แพทย์ หรือการเงิน
- build นี้มีเวลา build (`built_at`) ฝังใน anchor ดังนั้นการ build ซ้ำจากซอร์สเดียวกันคนละเวลาจะได้ไฟล์ wheel และ sha256 ไม่ตรงกัน — ให้เช็ก sha256 กับ `SHA256SUMS` ที่มากับไฟล์ที่คุณดาวน์โหลดเสมอ อย่าเทียบกับตัวเลขในเอกสารอื่น
- ถอนแอปขณะโปรแกรมยังรันอยู่อาจค้างถือพอร์ต 8766 ได้ ควรหยุดด้วย Ctrl+C ก่อนถอนการติดตั้ง

---

## ข. PR description (ร่าง) — `feat/2027-rc-freeze` → `main`

> ร่างสำหรับวางใน PR เมื่อถึงขั้นเปิด PR ตาม §ค เท่านั้น รอบนี้ยังไม่ได้เปิด PR

**Title:** `feat(rc): freeze 0.2.0-rc.1 — build anchor, registry guard, F11 fail-fast`

**Base / Head:** `main` (`origin/main` `5d3a82de`) ← `feat/2027-rc-freeze` (`c9a9e123`, 1 commit, 14 ไฟล์)

**สรุปการเปลี่ยนแปลง (P0)**

- **B2 — version แหล่งเดียว:** `pyproject.toml` เปลี่ยนเป็น `dynamic=["version"]` อ่านจาก `solocorp_app.APP_VERSION = "0.2.0-rc.1"` (`solocorp_app/__init__.py`) — wheel metadata กับ app อ่านค่าเดียวกัน กัน drift ด้วย `tests/test_packaging.py`
- **B3 / F12 — MAXPLUS preset:** คง `https://api.maxplus-ai.cc/chinese-ai/v1` ซึ่งเป็น pool เดียวที่พิสูจน์จริงใน `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md` คอมเมนต์ใน `solocorp_app/provider.py` อ้างหลักฐานนี้ และ test ยืนยันว่า preset ไม่ใช่ pool `free-credits-pools` ที่ไม่เคยพิสูจน์
- **P0-3 — registry drift (ทาง A):** tracked `config/module-registry.json` บนฐานนี้ตรงกับ `DEFAULT_MODULES` อยู่แล้ว (core 3 เปิด ที่เหลือปิด) เพิ่ม guard test `test_tracked_registry_matches_default_modules` ใน `tests/test_module_registry.py` ที่ fail เมื่อ JSON กับ `DEFAULT_MODULES` ไม่ตรงกัน (พิสูจน์ด้วยการ mutate ชั่วคราว → test fail exit 1 → คืนไฟล์)
- **P0-4 / F10 — baked build anchor:** `solocorp_app/evidence.py` ใช้ลำดับ fallback git → baked (`_build_anchor.json`) → `unknown` พร้อม `commit_source` ใน MANIFEST; `setup.py` (build_py hook) bake source commit/dirty/version ลง wheel ตอน build; placeholder ที่ commit ไว้ระบุชัดเป็น dev placeholder
- **P0-5 / F11 — `/responses` fail-fast:** `solocorp_app/provider.py` และ `solocorp_app/llm.py` (`preview_endpoint`) ปฏิเสธ `base_url` ลงท้าย `/responses` ด้วยข้อความที่บอกข้อจำกัดชัด (รองรับเฉพาะ `/chat/completions`) ไม่ทำ Responses adapter และไม่มี fallback เงียบ
- **P0-8 — departments:** คง `disabled` เป็นค่าเริ่มต้นและไม่ขยายวันหมดอายุ `2027-01-31` ในรอบนี้ pin สถานะด้วย test ที่ตรวจสามจุดให้ตรงกัน (รอ CEO ตัดสินใจก่อนหมดอายุ)
- **provider template:** เพิ่ม `config/provider.example.json` (ไม่มี secret) และ gitignore ไฟล์จริง `config/provider.json` เพื่อให้ clean install เริ่มแบบ unconfigured ได้

**ผลทดสอบ (Maker รันใน worktree สะอาดที่ HEAD `c9a9e123`)**

- targeted suite (runtime/provider/presets/base_url/http/boundary/module_registry+schema/evidence_bundle/packaging): **208 passed, exit 0** (warning เดียวคือ opentelemetry deprecation ที่มีอยู่เดิม)
- guard drift: mutate tracked registry ชั่วคราว → test ใหม่ fail **exit 1** → คืนไฟล์แล้วผ่าน (หลักฐานนี้ Maker บันทึกใน Wave 1B)
- build wheel: `pip wheel . --no-deps` → exit 0, `solocorp-0.2.0rc1-py3-none-any.whl` sha256 `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70`, `sha256sum -c` exit 0 ทั้งในโฟลเดอร์ต้นทางและโฟลเดอร์จำลองดาวน์โหลด (ไฟล์ checksum ใช้ relative filename)

**Clean-venv rehearsal (ไม่มี secret จริง, ไม่ยิง live)**

- venv ใหม่ใน `/tmp` ติดตั้ง wheel จากโฟลเดอร์ว่างนอก repo: exit 0, `APP_VERSION=0.2.0-rc.1`
- ยังไม่ตั้งค่า: `solocorp draft` exit 1 พร้อมข้อความว่า content-creator disabled และวิธีเปิดเอง (พฤติกรรมทาง A) — เปิด module เองแล้ว draft exit 0 (provider state `unconfigured`)
- `solocorp evidence` exit 0, MANIFEST `commit: c9a9e123…`, `commit_source: baked`; `verify.sh` exit 0 และ exit 1 หลังแก้ artifact หนึ่ง byte
- หน้า Settings ใน clean venv แสดง preset MAXPLUS เป็น `chinese-ai/v1` และไม่มี `free-credits-pools`

**ข้อจำกัดที่เปิดเผยใน PR นี้**

- `built_at` ใน anchor ทำให้ wheel แต่ละ build มี sha256 ไม่ซ้ำกัน (ไม่ reproducible ระดับ byte) — release ต้องแจก `SHA256SUMS` คู่กับไฟล์จริงของรอบนั้นและ checker ตรวจจาก asset ที่ดาวน์โหลดจริง
- ยังไม่ได้ทดสอบ full CI suite ทั้ง repo ในรอบนี้ (รันเฉพาะ targeted ตามขอบเขตคำสั่ง)
- ยังไม่ได้ยิง live provider call ใหม่และไม่ได้เปิดไฟล์ secret ใด ๆ ในรอบ Wave 1B/1D — real-vendor ยังอ้างหลักฐานเดิม 2026-12-04 (ผู้ให้บริการรายเดียว)
- departments expiry รอการตัดสินใจของ CEO ก่อน 2027-01-31
- โปรดให้ QA / Pipeline Auditor ตรวจซ้ำโดยอิสระก่อนการอนุมัติใด ๆ (Maker ≠ Checker)

---

## ค. ลำดับคำสั่งเผยแพร่แบบ gated — หยุดรอ approval ก่อนทุกขั้น

> ทุกคำสั่งในหัวข้อนี้เป็น**ร่างคำสั่ง** รอบ Wave 1D ไม่ได้รันคำสั่งใดข้างล่างนี้ เมื่อถึงขั้นใดให้หยุดและรอการอนุมัติเป็นลายลักษณ์อักษรจาก Owner/CEO ก่อนไปขั้นถัดไป ข้อความ `STOP — รอ approval` คือจุดบังคับหยุด ไม่ใช่คำแนะนำ

**ขั้น 0 — QA + Pipeline Audit ผ่านก่อน (ไม่มีคำสั่งเผยแพร่)**
ตรวจซ้ำโดยอิสระ: targeted suite, guard drift, build/anchor, clean-venv rehearsal ตาม §ข บันทึกผลและ exit code แนบหลักฐาน
`STOP — รอผล QA/Pipeline Audit`

**ขั้น 1 — Push branch (ต้องได้รับอนุมัติก่อนรัน)**

```bash
cd /tmp/opencode/solocorp-rc-2027
git status --porcelain   # ต้องว่าง — ถ้าไม่ว่างให้หยุดและรายงาน ไม่ใช่ clean ทิ้ง
git push -u origin feat/2027-rc-freeze
```

`STOP — รอ Owner/CEO อนุมัติขั้น push (และตรวจว่า push สำเร็จด้วย output จริง ไม่ใช่สมมติ)`

**ขั้น 2 — เปิด PR (ต้องได้รับอนุมัติก่อนรัน)**

```bash
gh pr create --base main --head feat/2027-rc-freeze \
  --title "feat(rc): freeze 0.2.0-rc.1 — build anchor, registry guard, F11 fail-fast" \
  --body-file <ไฟล์ที่ใส่เนื้อหา §ข>
```

`STOP — รอ Owner/CEO อนุมัติการ merge และวิธีจัดการ wheel หลัง merge (ดูหมายเหตุด้านล่าง)`

> ⚠️ จุดตัดสินใจเรื่อง wheel หลัง merge: ถ้า merge แล้ว `main` เป็น commit ใหม่ การ merge commit จะต่างจาก `c9a9e123` ที่ฝังใน anchor ของ wheel รอบนี้ ให้เลือกทางใดทางหนึ่งโดยมีบันทึกอนุมัติ — (ตัวเลือก ก) เผยแพร่จาก tag ที่ชี้ `c9a9e123` โดยตรงโดยไม่รอ merge, หรือ (ตัวเลือก ข) merge ก่อน แล้ว build wheel ใหม่จาก `main` ที่ merge แล้ว ทำ `SHA256SUMS` ใหม่ และรัน targeted + rehearsal ซ้ำก่อนเผยแพร่ ห้ามนำ wheel เดิมไปอ้างว่าเป็น build ของ `main` หลัง merge โดยไม่บันทึกข้อยกเว้นนี้

**ขั้น 3 — สร้าง GitHub Release แบบ pre-release (ต้องได้รับอนุมัติก่อนรัน)**

```bash
mkdir -p /tmp/opencode/rc-release-download-check
gh release create v0.2.0-rc.1 --prerelease \
  --title "SoloCorp App v0.2.0-rc.1 (pre-release)" \
  --notes-file <ไฟล์ที่ใส่เนื้อหา §ก> \
  /tmp/opencode/rc-dist-2027b/solocorp-0.2.0rc1-py3-none-any.whl \
  /tmp/opencode/rc-dist-2027b/SHA256SUMS
```

`STOP — รอ QA โหลด asset จริงจาก Release มาตรวจซ้ำ (ขั้น 4) ก่อนประกาศใช้กับผู้ใช้`

**ขั้น 4 — Checker ตรวจ asset จริง (Maker ≠ Checker)**

```bash
gh release download v0.2.0-rc.1 --dir /tmp/opencode/rc-release-download-check
cd /tmp/opencode/rc-release-download-check
sha256sum -c SHA256SUMS   # ต้อง exit 0 และไฟล์เป็น relative filename
# จากนั้น clean venv: ติดตั้ง wheel → เปิดหน้า Settings ตรวจ preset → draft/evidence/verify/tamper ตาม §ข
```

`STOP — รอผล checker และคำตัดสินปล่อยใช้งานจริงจาก CEO/Owner`

---

## ง. Rollback plan ถ้า release มีปัญหา

1. **ก่อน push (ขั้น 1 ยังไม่เกิด):** ไม่มีผลกระทบภายนอก branch อยู่เฉพาะเครื่องงาน ลบโฟลเดอร์ build ชั่วคราวใน `/tmp` ได้ ไม่ต้องแตะ git
2. **PR มีปัญหา:** ปิด PR โดยได้รับอนุมัติและลบ remote branch หลังปิด (ถ้าจำเป็น) `main` ไม่ถูกแตะ ห้าม force-push ทับ branch ที่แชร์แล้ว
3. **Release เผยแพร่แล้วแต่ asset ผิดหรือ sha ไม่ตรง:** อย่า overwrite ไฟล์เดิมแบบเงียบ ๆ ให้ทำตามลำดับ — (ก) แจ้งผู้ดาวน์โหลดใน release ว่ามีปัญหาและให้เลิกใช้ไฟล์ชุดนั้น (ข) เปลี่ยน release เป็น draft หรือลบ release โดยได้รับอนุมัติจาก Owner (คำสั่งร่าง: `gh release delete v0.2.0-rc.1 --yes` — รันเฉพาะเมื่อได้รับอนุมัติขั้นนั้น) (ค) ออกชุดใหม่เป็น `v0.2.0-rc.2` พร้อม wheel และ `SHA256SUMS` ชุดใหม่แทนการแทนที่เนื้อหาใต้ชื่อเดิม เพื่อให้ผู้ที่โหลดไปแล้วเทียบกับเอกสารเก่าได้เสมอ
4. **โค้ดหลัง merge มีปัญหา:** revert ด้วย PR แบบ revert commit บน `main` ห้าม rewrite history ของ `main` ด้วย force-push และเผยแพร่ชุดแก้เป็นเลขลำดับถัดไป
5. **Evidence bundle ที่ผู้ใช้สร้างไปแล้ว:** ยังตรวจซ้ำได้ด้วย `verify.sh` และ `SHA256SUMS` ใน bundle ของผู้ใช้เอง แม้ว่ารุ่นแอปจะถูกถอน อย่าแนะนำให้แก้ไฟล์ใน bundle เพื่อให้ผ่านการตรวจ
6. **Departments bridge:** ในรอบนี้ไม่มีการเปลี่ยนวันหมดอายุ จึงไม่มีสิ่งที่ต้อง rollback ด้านนี้ — การตัดสินใจขยาย/ปลดออกเป็นงานแยกที่ต้องอนุมัติก่อน 2027-01-31

---

## ภาคผนวก — provenance ของไฟล์ที่จะเผยแพร่ (ตรวจสด Wave 1D)

| รายการ | ค่าจริง |
|:--|:--|
| Wheel | `/tmp/opencode/rc-dist-2027b/solocorp-0.2.0rc1-py3-none-any.whl` (521,659 bytes) |
| sha256 (คำนวณซ้ำจากไฟล์จริง) | `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` |
| SHA256SUMS | `/tmp/opencode/rc-dist-2027b/SHA256SUMS` — relative filename บรรทัดเดียว `8a30b965…  solocorp-0.2.0rc1-py3-none-any.whl` |
| `sha256sum -c` ในโฟลเดอร์ต้นทาง | `OK`, exit 0 |
| `sha256sum -c` ในโฟลเดอร์จำลองดาวน์โหลด (`/tmp/opencode/rc-download-sim-2027`) | `OK`, exit 0 |
| Anchor ใน wheel | `source_commit=c9a9e123635a503e67393d9e4e56e1e1413a4a5e`, `dirty=false`, `version=0.2.0-rc.1` |
| Worktree ต้นทาง | `/tmp/opencode/solocorp-rc-2027`, branch `feat/2027-rc-freeze`, HEAD `c9a9e123`, porcelain ว่าง |

*Maker: Head of Engineering (`@engineering-changful`) · Wave 1D · เอกสารนี้เป็นร่างเท่านั้น ไม่มี push, ไม่มี PR, ไม่มี GitHub Release และไม่มี merge เกิดขึ้นในรอบนี้*
# 2027 QA Rehearsal and D3 Protocol — Wave 1B (Clean-Venv Rehearsal, App-Shell D3, E1 Checker)

> **วันที่:** 2027-01-01 · **ผู้เขียนโปรโตคอล (ไม่ใช่ Maker ของ RC):** QA Head (`@qa`)
> **บทบาท:** ผู้ตรวจอิสระ (Maker ≠ Checker ตาม `rules/06-certification.md`) — Engineering/CTO เป็น Maker ของ RC 0.2.0-rc.1, QA เป็นผู้รัน rehearsal และเซ็นหรือไม่เซ็น
> **ขอบเขต Wave 1B:** สร้างโปรโตคอลนี้เท่านั้น — **ห้ามแก้โค้ด App, ห้าม build/release RC ในรอบนี้, ห้ามกรอกผล D3/E1 ว่ารันแล้ว**
> **แหล่งเกณฑ์:** `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` §5, `docs/rung1/2027-FREEZE-MEMO.md` §5–§6, `rules/06-certification.md` (D3), `docs/rung1/E1-OUTSIDER-CRITERIA.md`
> **สถานะเริ่มต้น (default): `NOT PASSED`** — ทุกประตูในเอกสารนี้เป็น NOT TESTED จนกว่า Engineering จะส่ง RC จริงและ QA รันเองด้วยมือ/เครื่องมือของ QA เอง

---

## 0. ข้อเท็จจริง ณ เวลาออกโปรโตคอล (QA ตรวจแบบอ่านอย่างเดียว 2027-01-01)

| รายการ | ผลจริง | วิธีตรวจ |
|:-------|:--------|:---------|
| Repo / branch / HEAD | `/data/projects/Lab-solocorp-os2.4` · `feat/file-bridge` · `057ee009b3787c774efa5cdeb72860d4c4c6dbf8` | `git rev-parse --show-toplevel` / `--abbrev-ref HEAD` / `HEAD` |
| Working tree | **สกปรก** — `M rules/01-receive.md` + untracked หลายรายการ (เช่น `config/provider.json`, `app/`, `solocorp_app/src/`) | `git status --short` — บันทึกไว้เฉย ๆ ไม่ clean ไม่ overwrite |
| Wheel RC ใน repo | **ไม่มี** — `find . -maxdepth 3 -name "*.whl" -not -path "./.venv/*"` ว่าง, exit 0 | RC 0.2.0-rc.1 **ยังไม่ถูกสร้างในรอบนี้** จึงตรวจไม่เต็มขั้นได้ |
| Version ในโค้ดปัจจุบัน | `0.1.1` (`pyproject.toml:7`) — ยังไม่ bump เป็นค่าที่ CEO ล็อก (W-2) | อ่านไฟล์จริง |
| ไฟล์นี้ก่อนสร้าง | ไม่มีอยู่ (`ls` ไม่พบไฟล์) | สร้างใหม่ ไม่ทับของเดิม |
| Anchor เดียวกันกับสัมผัส/commit | `CORE_MODULE_IDS = ("solocorp", "central-bus", "cto")` (`axis_mcp/module_registry.py:158`) | อ่านบรรทัดจริง — ใช้เทียบใน §1 ขั้น 9 |

> **ยืนยันสถานะ:** QA ยัง**ไม่ได้**ตรวจ RC 0.2.0-rc.1 เพราะ RC ยังไม่ถูกสร้าง/ส่งมอบใน Wave 1B นี้ · targeted tests `155 passed` ใน checklist §7 รันบน tree สกปรก `feat/file-bridge` ไม่ใช่หลักฐานของ RC ห้ามอ้างแทน rehearsal บน wheel จริง

---

## 1. โปรโตคอล Clean-Venv Rehearsal สำหรับ RC 0.2.0-rc.1

### 1.0 เงื่อนไขก่อนเริ่ม (ขาดข้อใดข้อหนึ่ง = หยุด, สถานะ `BLOCKED — NOT STARTED`)

1. CEO ล็อก **RC anchor SHA เต็ม** (W-1) และ **version** (W-2 เสนอ `0.2.0-rc.1`) เป็นลายลักษณ์อักษร — QA ไม่เดา anchor เองจาก `d45e75f7` / `5d3a82de` / `057ee009`
2. RC เผยแพร่เป็น **GitHub Release pre-release** พร้อม wheel + `SHA256SUMS` + release notes (D-CEO-3) — QA โหลดจาก Release เท่านั้น ห้ามใช้ไฟล์ใน `dist-rc/` ของ Maker
3. Engineering ส่ง handoff ตาม §4 ครบ (ไฟล์ + sha เต็ม + commit + exit codes) — ไม่มี `✅` ลอย ๆ
4. ผู้รัน rehearsal คือ QA/ผู้ตรวจ ≠ ผู้ build · ใช้ provider key ของ**ผู้ตรวจเอง**เฉพาะขั้นที่ต้องใช้ key (ขั้น 7) และห้ามบันทึก key ลงหลักฐาน
5. พื้นที่ตรวจแยกจาก repo: สร้างโฟลเดอร์ว่างนอก checkout เช่น `/tmp/opencode/rc-qa-2027` · **ห้าม**ตั้ง `PYTHONPATH` ชี้เข้า repo หลัก, ห้ามรันจาก session/tree เดิมของทีม
6. วัด exit code ตรง ๆ ทุกคำสั่ง — กฎ F13: ห้ามวัดผ่าน pipe แล้วอ่าน exit ของตัวสุดท้าย ถ้าจำเป็นต้อง pipe ให้อ่าน `PIPESTATUS[0]` และบันทึกทั้งคู่

> rehearsal นี้คือ**ประตูทางเทคนิคก่อนส่งคนนอก** ไม่ใช่ Rung 1 E1 และไม่ใช่ App D3/D4 — ผ่าน rehearsal ไม่ทำให้ E1/D3 ผ่าน และผ่าน E1/D3 ไม่ได้แปลว่า rehearsal บน wheel ตัวแจกผ่าน (checklist §5 หมายเหตุ)

### 1.1 ขั้นตอนทีละขั้น (คนอื่นทำตามรันซ้ำได้โดยไม่ถาม Maker)

#### ขั้น 0 — บันทึกจุดเริ่มของ Checker

```bash
mkdir -p /tmp/opencode/rc-qa-2027 && cd /tmp/opencode/rc-qa-2027
pwd; git rev-parse --show-toplevel 2>&1; echo EXIT_GIT:$?   # ในโฟลเดอร์ว่างนอก repo: ต้องไม่ใช่ repo ของ Lab-solocorp-os2.4
date -Is; uname -a; python3 --version; which pipx python3
```

- **คาดหวัง:** อยู่โฟลเดอร์ว่าง · บันทึกวันที่/OS/Python ลงใบตรวจ
- **ตกทันทีถ้า:** โฟลเดอร์อยู่ใต้ checkout ของ repo (เสี่ยงปน import จาก tree ทีม) → ย้ายไปพื้นที่ว่างใหม่แล้วเริ่มใหม่

#### ขั้น 1 — โหลด asset จาก Release จริงเท่านั้น

```bash
gh release download v0.2.0-rc.1 --dir /tmp/opencode/rc-qa-2027/assets
ls -lh /tmp/opencode/rc-qa-2027/assets/
echo EXIT_LS:$?
```

- **คาดหวัง:** exit 0 · เห็น wheel `.whl` (ใช้ชื่อไฟล์**จริงตามที่ Release ประกาศ** — ชื่อ wheel อาจ normalize เลข rc เป็น `0.2.0rc1` QA ไม่ถือว่าผิดถ้า version ภายในตรง W-2) + `SHA256SUMS`
- **ตกถ้า:** ไม่มีไฟล์ wheel ให้โหลด, โหลดได้แต่เป็นไฟล์ที่ Maker ส่งทางอื่นนอก Release (ถือเป็น provenance ไม่สมบูรณ์)

#### ขั้น 2 — เช็ก SHA256SUMS (external anchor ชั้นที่สอง)

```bash
cd /tmp/opencode/rc-qa-2027/assets
sha256sum -c SHA256SUMS; echo EXIT_SHA:$?
sha256sum *.whl; echo EXIT_SUM:$?
```

- **ผ่านขั้นนี้เมื่อ:** `sha256sum -c` → `OK` ทุกบรรทัด, `EXIT_SHA:0` และ sha เต็มของ wheel **ตรงกับที่ QA คำนวณเอง** (ห้ามคัดลอก sha จากเอกสาร Maker มาเป็นหลักฐาน)
- **ตกเมื่อ:** exit ≠ 0, มี `FAILED`, หรือ sha ในเอกสาร release ไม่ตรงไฟล์ที่โหลด → หยุดทั้ง rehearsal สถานะ `FAIL — provenance`
- บันทึก: sha เต็มของ wheel + sha ของไฟล์ `SHA256SUMS` เองลงใบตรวจ

#### ขั้น 2b — ทดสอบการปลอมชั้น SHA (บนสำเนาเท่านั้น)

```bash
mkdir -p /tmp/opencode/rc-qa-2027/tamper-sha && cp -a SHA256SUMS *.whl /tmp/opencode/rc-qa-2027/tamper-sha/
cd /tmp/opencode/rc-qa-2027/tamper-sha
python3 -c "d=bytearray(open(SHA:=__import__('glob').glob('*.whl')[0],'rb').read()); d[0]^=1; open(SHA,'wb').write(d)"
sha256sum -c SHA256SUMS; echo EXIT_TAMPER_SHA:$?
```

- **คาดหวัง:** exit **1** พร้อมข้อความ `FAILED` (นี่คือพฤติกรรมที่ถูกต้องของ sha check)
- **ตกเมื่อ:** exit 0 ทั้งที่แก้ 1 byte = เครื่องมือตรวจไม่จับการปลอม → `FAIL` และห้ามเซ็น RC
- ห้ามรันขั้นนี้บนไฟล์ต้นฉบับที่โหลดมา — ใช้สำเนาเสมอแล้วลบสำเนาทิ้งหลังบันทึกผล

#### ขั้น 3 — อ่าน build anchor ใน wheel ก่อนติดตั้ง (ยังไม่ต้องมี `.git`)

```bash
cd /tmp/opencode/rc-qa-2027/assets
unzip -p ./*.whl '*/_build_anchor.json'; echo EXIT_ANCHOR_READ:$?
unzip -l ./*.whl | grep -E '_build_anchor|provider\.credentials|\.env' ; echo EXIT_LIST_GREP:$?
```

- **ผ่านเมื่อ:** เห็น `source_commit` **เท่ากับ RC_ANCHOR ที่ CEO ล็อกเป๊ะ ๆ** และ `dirty: false` · ไม่พบ `provider.credentials.json` / `.env` ในรายการไฟล์ของ wheel
- **ตกเมื่อ:** anchor ไม่มี, `source_commit` คนละตัวกับ anchor, `dirty: true`, หรือพบไฟล์ credential ใน wheel → `FAIL` (ขั้น 7 จะพิสูจน์ซ้ำตอนใช้งานจริง ทางนี้คือเช็กต้นทาง)
- หมายเหตุ: wheel sha256 bake ลงในตัว wheel เองไม่ได้ (self-reference) — anchor ใน wheel คือ source commit + dirty; ส่วน wheel sha อยู่ภายนอกที่ `SHA256SUMS` + Release (§2 ขั้น 2) ห้าม Maker อ้างว่า sha อยู่ใน wheel

#### ขั้น 4 — ติดตั้งแบบแยกเดี่ยว (venv สะอาด หรือ pipx)

```bash
cd /tmp/opencode/rc-qa-2027
python3 -m venv venv-qa
./venv-qa/bin/python -m pip install --upgrade pip
./venv-qa/bin/pip install ./assets/*.whl; echo EXIT_INSTALL:$?
./venv-qa/bin/solocorp --help; echo EXIT_HELP:$?
which solocorp || ls -l venv-qa/bin/solocorp
```

ทางเลือก pipx (ถ้าเครื่องตรวจมี pipx และผู้ใช้ปลายทางใช้ทางนี้ใน kit): `pipx install ./assets/solocorp-<version>-py3-none-any.whl` ก็ได้ exit ต้อง 0 — บันทึกว่าใช้ทางไหน

- **ผ่านเมื่อ:** install exit 0, `solocorp --help` exit 0, binary มาจาก venv/pipx ของขั้นนี้ ไม่ใช่ checkout
- **ตกเมื่อ:** install พึ่งไฟล์จาก repo หลัก, ต้องตั้ง `PYTHONPATH` แก้, หรือ help crash

#### ขั้น 5 — เปิดแอปนอก repo

```bash
cd /tmp/opencode/rc-qa-2027   # โฟลเดอร์ว่าง ไม่มี .git ของ repo นี้
ls -a                          # บันทึกว่าไม่มี checkout ปนอยู่
./venv-qa/bin/solocorp         # ทิ้งไว้ แล้วเปิด http://127.0.0.1:8766
```

ตรวจด้วยตา/เบราว์เซอร์: หน้าแรกโหลดได้, เปิด `/settings` และ `/modules` ได้ ไม่ใช่หน้า error ลอย ๆ · ถ้า port `8766` ถูกถืออยู่: ข้อความต้องบอก PID ที่ถือ (F04) — บันทึก PID/ข้อความ ไม่ใช่ถือว่าผ่านเงียบ ๆ

ปิดด้วย `Ctrl+C` ทุกครั้งก่อนถอน/ติดตั้งซ้ำ · บันทึก exit ตอนปิด

- **ตกเมื่อ:** crash ตอนเปิด, หน้าแรก/Settings/Modules โหลดไม่ได้, หรือต้องอยู่ใต้ repo ถึงเปิดได้

#### ขั้น 6 — Preset ใน UI ตรงเส้นที่พิสูจน์แล้ว (P0-2)

ที่หน้า Settings: เลือก preset **MAXPLUS** → ช่อง base_url ต้องเติม URL เดียวกับที่ล็อกใน P0-2 (URL ที่พิสูจน์ด้วย vendor test opt-in แล้ว) ไม่ใช่สลับไปอีก pool เงียบ ๆ · เลือก **Custom** → ช่องว่างให้พิมพ์เอง

- **หลักฐาน:** screenshot หรือ DOM dump ที่เห็นค่า base_url เต็ม (ห้ามตัดบรรทัดจนอ่าน pool ไม่ออก) + บันทึกเวลาตรวจ
- **ตกเมื่อ:** URL ใน UI คนละเส้นกับหลักฐาน vendor test ใน handoff, preset ไม่เติมค่า, หรือ Custom ไม่ว่าง

#### ขั้น 7 — Unconfigured ต้องอ่านรู้เรื่อง (ไม่ใช้ key)

ออกจาก venv/ล้างค่า provider ของผู้ตรวจ (อย่าใช้ config ของเครื่องทีม):

```bash
cd /tmp/opencode/rc-qa-2027
./venv-qa/bin/solocorp draft --title "qa-rehearsal" --topic "clean venv check" --audience "checker"; echo EXIT_DRAFT_NOKEY:$?
```

- **ผ่านเมื่อ:** จบด้วยข้อความบอกชัดว่ายังไม่ตั้ง provider + ทางแก้ ไม่ใช่ traceback ดิบ/404 ลอย ๆ · **บันทึก exit code จริงตามพฤติกรรมที่เห็น** (ไม่บังคับว่าต้องเป็น 0 — เกณฑ์คือข้อความอ่านรู้เรื่องและพฤติกรรมตรงกับที่เอกสาร RC บอกไว้ ถ้าเอกสารบอก exit อย่างหนึ่งแต่เครื่องจริงอีกอย่าง = ตก)
- **ตกเมื่อ:** traceback โดยไม่มีคำอธิบาย, หรือแอบใช้ provider/key ค้างจากเครื่องทีมจน draft สำเร็จทั้งที่ผู้ตรวจไม่ได้ตั้งอะไร (แปลว่า state รั่วจาก checkout)

#### ขั้น 8 — Module เริ่มต้นตรงสัญญา DEFAULT (P0-3)

หน้า Modules หลังติดตั้งใหม่ เทียบกับสัญญาที่ CTO เลือกและบันทึกเหตุผลใน handoff:

| สัญญา | คาดหวังบน fresh install |
|:------|:------------------------|
| **ทาง A** (Architect แนะนำ): JSON tracked = seed จาก `DEFAULT_MODULES` | เปิดเฉพาะ core 3 ตัว (`solocorp`, `central-bus`, `cto` ตาม `CORE_MODULE_IDS`) · ที่เหลือรวม `content-creator` **disabled** |
| **ทาง B**: แก้ `DEFAULT_MODULES` + guard ให้ตรง | เปิดตรงสัญญาใหม่ที่แก้แล้วทุกตัว — ห้ามแก้เฉพาะ JSON ให้เปิดเกินสัญญา |

```bash
# หลักฐานโปรแกรมเทียบ drift (QA รันเองบนไฟล์ที่ติดตั้ง/ใน wheel ไม่ใช่บน tree ทีม):
# เปรียบรายการ enabled จากหน้า Modules กับ DEFAULT_MODULES ของเวอร์ชัน RC ตัด _meta/updated_at ออก → ต้อง 0 จุดต่าง
```

- **ผ่านเมื่อ:** รายการ enabled/disabled บนหน้า = สัญญาเป๊ะทุก module (บันทึกตาราง module ต่อ module ลงใบตรวจ) · ถ้าเป็นทาง A: `solocorp draft` ขณะ `content-creator` disabled ต้อง fail พร้อม hint ให้เปิด module ก่อน (พฤติกรรมนี้**ไม่ใช่** rehearsal ตก — เป็นพฤติกรรมที่เอกสารต้องบอกผู้ใช้ชัด)
- **ตกเมื่อ:** fresh install เปิด module เกินสัญญา, ขาด core, หรือรายการบนหน้าไม่ตรงไฟล์ seed ที่ส่งมากับ wheel

#### ขั้น 9 — งานจริงเส้นเดียวด้วย key ของผู้ตรวจ + anchor ไม่มี `.git` (P0-4 หัวใจของ F10)

1. ถ้าใช้ทาง A: เปิด `content-creator` ที่หน้า Modules ก่อน (บันทึกว่าเปิดเอง ไม่ใช่เปิดมาพร้อมติดตั้ง)
2. ตั้ง provider ด้วย key ของผู้ตรวจเองที่หน้า Settings (preset ที่ล็อกในขั้น 6) — ห้ามยืม key จากไฟล์ config ของทีม
3. รัน draft 1 งานจริง แล้วสร้าง evidence bundle:

```bash
./venv-qa/bin/solocorp draft --title "qa-rehearsal" --topic "clean venv check" --audience "checker"; echo EXIT_DRAFT:$?
./venv-qa/bin/solocorp evidence; echo EXIT_EVIDENCE:$?
# เปิด MANIFEST.md ใน bundle ที่สร้าง อ่านฟิลด์ commit
```

- **ผ่านเมื่อ (ทุกข้อ):** draft สำเร็จexit 0 ได้ไฟล์ `.md` จริงเปิดอ่านได้ · `MANIFEST.md` แสดง `commit` **ไม่ใช่ `unknown`** และเท่ากับ `source_commit` ใน `_build_anchor.json` จากขั้น 3 (= RC_ANCHOR) · MANIFEST บอกที่มาของ anchor (baked) และยังมีข้อความจำกัด unsigned อยู่
- **ตกเมื่อ:** `commit: unknown` บนเครื่องที่ไม่มี `.git` (F10 ยังไม่ปิด), commit ไม่ตรง anchor ใน wheel, หรือ bundle อ้าง signature ทั้งที่ยัง unsigned

#### ขั้น 10 — Verify bundle สะอาด exit 0 แล้ว tamper 1 byte ต้อง exit 1 (F13: วัดตรง ห้ามต่อ pipe)

```bash
# ในโฟลเดอร์ bundle ที่เพิ่งสร้าง:
bash verify.sh; echo EXIT_VERIFY_CLEAN:$?
mkdir -p /tmp/opencode/rc-qa-2027/tamper-bundle && cp -a . /tmp/opencode/rc-qa-2027/tamper-bundle/copy
cd /tmp/opencode/rc-qa-2027/tamper-bundle/copy
# แก้ไฟล์เนื้อหาในสำเนา 1 byte (เช่นไฟล์ artifact 1 ตัว) — บันทึกว่าแก้ไฟล์ไหน ตำแหน่งใด
bash verify.sh; echo EXIT_VERIFY_TAMPER:$?
```

- **ผ่านเมื่อ:** สะอาด → exit **0** · หลังแก้ 1 byte → exit **1** ชัดเจน
- **ตกเมื่อ:** สะอาดแล้ว exit ≠ 0 (ใช้จริงไม่ได้) หรือแก้แล้ว exit 0 (ตรวจจับการปลอมไม่ได้)
- ใช้สำเนาสำหรับ tamper เท่านั้น ห้ามแก้ bundle ต้นฉบับที่เก็บเป็นหลักฐาน

#### ขั้น 11 — ไม่มี secret ในสิ่งที่ติดตั้งและหลักฐาน

```bash
unzip -l ./assets/*.whl | grep -iE 'provider\.credentials|\.env|secret|credential'; echo EXIT_SECRET_SCAN:$?
grep -RInE 'sk-[A-Za-z0-9]|api[_-]?key\s*[:=]\s*[A-Za-z0-9]' /tmp/opencode/rc-qa-2027/assets 2>/dev/null | head; echo DONE_SECRET_GREP
```

- เช็ก**เฉพาะชื่อไฟล์และรูปแบบทั่วไป** ห้ามเปิดอ่านไฟล์ลับของผู้ใช้จริงมาประกอบหลักฐาน
- **ผ่านเมื่อ:** ไม่พบไฟล์ credential และไม่พบค่า key จริงใน wheel/SHA256SUMS/release notes ที่แนบมา (หลักฐานผู้ตรวจเองในขั้น 9 ต้องไม่มี key ของผู้ตรวจปนอยู่)
- **ตกเมื่อ:** พบ key/ไฟล์ลับปนมา → หยุดส่งต่อทันที สถานะ `FAIL — secret` + แจ้ง CEO/CTO ตามรอบ secret handling (ห้าม commit หลักฐานที่มี key)

#### ขั้น 12 — ข้อจำกัดแสดงชัดใน Release notes + kit ที่มากับ RC

อ่าน release notes ของ Release และเอกสาร kit เวอร์ชัน RC ประกอบกัน ต้องมีครบก่อนผู้ใช้รันงานแรก:

- [ ] F11: gateway ที่มีเฉพาะ `/responses` ใช้ไม่ได้ (แอปเรียก `/chat/completions` เท่านั้น, fail-fast ไม่ใช่ adapter ในรอบนี้)
- [ ] F12: พิสูจน์กับ provider จริง 1 รายเท่านั้น ห้ามเขียนว่า "รองรับทุก provider"
- [ ] Evidence ยัง **unsigned** (anchor ≠ signature)
- [ ] Departments bridge expiry ตามคำตัดสิน W-4 (ทาง A/B/C ใน checklist §6) ตรงกันทั้ง release notes และโค้ด
- [ ] ทาง A ถ้าใช้: วิธีเปิด `content-creator` ในหน้า Modules ก่อน `solocorp draft`
- [ ] วิธีติดตั้ง clean-venv และวิธีปิดแอปก่อนถอน (Ctrl+C, port 8766)

- **ตกเมื่อ:** ขาดข้อใดข้อหนึ่ง หรือข้อความใน release notes ขัดกับพฤติกรรมที่ QA เห็นจริงในขั้น 4–10

### 1.2 ตารางตัดสิน exit code rehearsal

| ขั้น | ต้องเห็น | ถ้าไม่เห็น |
|:----|:---------|:----------|
| 1–2 โหลด + sha | exit 0, `OK` ทุกไฟล์, sha ตรงที่ QA คำนวณเอง | `FAIL — provenance` |
| 2b tamper sha | exit **1** | `FAIL` |
| 3 anchor ใน wheel | `source_commit == RC_ANCHOR`, `dirty:false`, ไม่มี credential file | `FAIL — F10` |
| 4 install | exit 0 ทั้ง install และ `--help` | `FAIL` |
| 5 เปิดแอปนอก repo | หน้าแรก/Settings/Modules โหลดได้, ไม่มี `.git` | `FAIL` |
| 6 preset UI | MAXPLUS = URL ที่ล็อก, Custom ว่าง | `FAIL — P0-2` |
| 7 unconfigured draft | ข้อความชัด ไม่ใช่ traceback, exit ตรงเอกสาร | `FAIL` |
| 8 modules fresh | ตรงสัญญา DEFAULT ทุกตัว | `FAIL — P0-3` |
| 9 draft + evidence ไม่มี `.git` | exit 0, `commit` = anchor, ไม่ใช่ `unknown` | `FAIL — F10` |
| 10 verify/tamper | สะอาด exit 0, แก้ 1 byte exit 1 | `FAIL` |
| 11 secret scan | ไม่พบ | `FAIL — secret` |
| 12 ข้อจำกัดใน notes/kit | ครบ 6 รายการข้างบน | `FAIL` |

**QA เซ็น rehearsal ผ่านได้เมื่อผ่านครบ 12 ขั้นด้วยหลักฐานที่ QA รันเอง** — ขาดขั้นใดขั้นหนึ่ง = ไม่เซ็น (เซ็นแบบมีเงื่อนไขไม่มีในโปรโตคอลนี้; ถ้าต้องการยกเว้นเกณฑ์ใด CEO ต้องบันทึก waiver เป็นลายลักษณ์อักษรแยก และ QA ระบุ waiver นั้นในใบตรวจว่าไม่ได้มาจากการรันผ่าน)

หลักฐานต่อขั้นที่ต้องเก็บ: คำสั่งเต็ม, output เต็ม (ตัดเฉพาะ secret), exit code ของคำสั่งนั้น, เวลา, screenshot/DOM สำหรับขั้น UI (5, 6, 8), ไฟล์ `MANIFEST.md` และ anchor JSON สำหรับขั้น 3/9 — เก็บรวมในใบส่งตรวจชุดเดียวกับ §4

---

## 2. โครงตาราง App-Shell D3 (≥20 งาน) — ยังไม่กรอกผล

### 2.1 กติกาตารางตาม `rules/06-certification.md` §2–§3

- ≥20 งาน ห้าม cherry-pick เฉพาะงานสำเร็จ: งานที่เลือกต้องอยู่ในตาราง**ก่อน**รัน ชื่อ 20 งานตั้งต้นอยู่ใน §2.2 ถ้า Engineering ขยายงานเพิ่มให้เพิ่มแถว ไม่ใช่แทนที่งานที่ตก
- ทุกแถวต้องมี: คาดหวัง (เขียนก่อนรัน), ได้จริง (ผลรันจริง + exit code), ผล (`PASS`/`FAIL`/`NOT TESTED`), root cause เมื่อ FAIL (และเมื่อผลต่างจากคาดแม้จะ PASS บางส่วน), หลักฐาน (path + sha256 ของไฟล์หลักฐาน + exit code)
- Maker = CTO/App team เป็นผู้รันชุด D3 หลักฐานดิบ, **Checker = Reality Checker / pipeline-auditor หรือ QA อิสระคนละคนกับผู้ทำ** เป็นผู้ตรวจตารางและรันซ้ำขั้นต่ำงานที่กระทบการเซ็น — ผู้ทำติกช่องเองไม่มีค่า
- ตารางมี 20 แถวครบ ≠ D3 ผ่านอัตโนมัติ: D3 สมบูรณ์เมื่อทุกแถวมีผลจริง+หลักฐาน และทุก FAIL มี root cause ที่พิสูจน์ได้ · งานวิกฤต (provenance, secret, anchor, tamper) FAIL = QA ไม่เซ็น D3 แม้แถวอื่นผ่านหมด
- **สถานะปัจจุบันของตารางนี้: ทุกแถว `NOT TESTED`** — QA ไม่กรอก PASS ให้งานใด ๆ ในรอบ Wave 1B เพราะ RC ยังไม่ถูกสร้าง

### 2.2 รายชื่อ 20 งานตั้งต้น (จาก freeze checklist §5 + freeze memo §1 Must-Have + P0-2…P0-8)

| # | งาน | คาดหวัง (เขียนก่อนรัน) | ได้จริง | ผล | Root cause (ถ้า FAIL/ต่างคาด) | หลักฐาน (path+sha+exit) |
|:--|:----|:------------------------|---------|:--:|:-----------------------------|:------------------------|
| D3-01 | โหลด wheel RC จาก GitHub Release + `sha256sum -c SHA256SUMS` | exit 0, sha ตรงที่คำนวณเอง | — | NOT TESTED | — | — |
| D3-02 | แก้สำเนา wheel 1 byte แล้ว `sha256sum -c` ซ้ำ | exit 1, `FAILED` | — | NOT TESTED | — | — |
| D3-03 | ติดตั้ง clean venv/pipx โดยไม่มี checkout และไม่มี `PYTHONPATH` เข้า repo | install + `solocorp --help` exit 0 | — | NOT TESTED | — | — |
| D3-04 | เปิดแอปนอก repo: หน้าแรก + Settings + Modules โหลดได้ (port 8766) | โหลดได้ ไม่ crash; port ชนต้องบอก PID | — | NOT TESTED | — | — |
| D3-05 | Preset MAXPLUS ใน UI เติม URL ที่ล็อกหลังพิสูจน์ vendor (P0-2) | ตรง URL ในหลักฐาน vendor test เป๊ะ | — | NOT TESTED | — | — |
| D3-06 | Preset Custom: ช่องว่างให้พิมพ์เอง | ว่าง ไม่เติมค่าเก่า | — | NOT TESTED | — | — |
| D3-07 | ไม่มี secret ติด wheel (`provider.credentials.json`, `.env`, ค่า key จริง) | ไม่พบ | — | NOT TESTED | — | — |
| D3-08 | ไม่ตั้ง provider แล้ว `solocorp draft` | ข้อความ unconfigured ชัด ไม่มี traceback; exit ตรงเอกสาร | — | NOT TESTED | — | — |
| D3-09 | Fresh install: modules enabled/disabled ตรงสัญญา `DEFAULT_MODULES` ที่เลือก (P0-3 ทาง A/B) | 0 จุดต่างทุก module | — | NOT TESTED | — | — |
| D3-10 | `content-creator` disabled → draft fail พร้อม hint; เปิด module เอง → draft ต่อได้ | fail แบบมี hint (ทาง A) แล้วสำเร็จหลังเปิด | — | NOT TESTED | — | — |
| D3-11 | ใส่ base_url ลงท้าย `/responses` ที่ Settings (F11) | ProviderError ข้อความบอกว่ารองรับเฉพาะ `/chat/completions`; ไม่มี silent fallback | — | NOT TESTED | — | — |
| D3-12 | ตั้ง provider ตัวเดียวด้วย key ของผู้ตรวจเอง | ใช้ provider/model ที่ตั้งเท่านั้น ไม่มี fallback เงียบไปตัวอื่น (Must-Have #4) | — | NOT TESTED | — | — |
| D3-13 | Tracked task เส้นเดียว: brief → เลือก Content Creator → task ถึง terminal + artifact จริง หรือ error ชัด (Must-Have #7) | terminal + ไฟล์เปิดได้ หรือ error อ่านรู้เรื่อง | — | NOT TESTED | — | — |
| D3-14 | Modules enable/disable/connect/disconnect + health สะท้อนสถานะจริง (Must-Have #2–#3) | สถานะบนหน้า = สถานะจริงทุกครั้งที่สลับ | — | NOT TESTED | — | — |
| D3-15 | Content Creator ถูก disable/disconnect แล้วสถานะ `unavailable` มองเห็น + คำแนะนำแก้ (Must-Have #8) | เห็นสถานะและทางแก้โดยไม่ต้องเดา | — | NOT TESTED | — | — |
| D3-16 | Evidence anchor ไม่มี `.git`: draft + `solocorp evidence` | `commit` = RC_ANCHOR จาก `_build_anchor.json`, ไม่ใช่ `unknown` (P0-4) | — | NOT TESTED | — | — |
| D3-17 | `verify.sh` บน bundle สะอาด | exit 0 | — | NOT TESTED | — | — |
| D3-18 | แก้ artifact ในสำเนา bundle 1 byte แล้ว `verify.sh` ซ้ำ | exit 1 | — | NOT TESTED | — | — |
| D3-19 | Departments expiry ตรงกัน 3 จุด + release notes (P0-8/W-4) หรือถอดออกจาก seed ตามทาง B | วัน/ข้อความเดียวกันทุกจุดที่ประกาศ | — | NOT TESTED | — | — |
| D3-20 | ข้อจำกัด F11/F12/unsigned/pre-alpha และ `content-creator` ต้องเปิดเอง (ถ้าทาง A) ปรากฏใน release notes + kit | ครบก่อนผู้ใช้รันงานแรก ไม่เกินหลักฐาน | — | NOT TESTED | — | — |

หมายเหตุขอบเขต D3 ชุดนี้:

- งาน standalone Content MCP ต่อ external client ไม่ผ่าน Core MCP (Must-Have #5/#9 ใน freeze memo §1) เป็นหลักฐานคนละเส้นทางกับ App path — ถ้า CEO จะนับรวมใน App D3 ให้เพิ่มแถว D3-21 แยกต่างหากพร้อมหลักฐานของตัวเอง ห้ามใช้ผล App path แทน และห้ามตัดแถว D3-01…20 ออกเพื่อเลี่ยงงานที่ตก
- Phase 5 E1 (baseline 7 วัน) ไม่ใช่แถวในตาราง App D3 นี้และไม่เปลี่ยนสถานะ D3 — ห้ามอ้างปะปน (freeze memo หัวเอกสาร)
- เมื่อ Engineering ส่งผลรัน ให้ส่ง**ไฟล์ตารางฉบับเต็มที่กรอกทุกแถว** (รวม FAIL) พร้อมหลักฐานดิบตามแถว ไม่ใช่สรุปเปอร์เซ็นต์อย่างเดียว

---

## 3. โปรโตคอล E1 Checker (Rung 1 E1 — แยกจาก Phase 5 E1 เด็ดขาด)

อ้าง `E1-OUTSIDER-CRITERIA.md` §1–§9 และ freeze memo §4–§6 เป็นเกณฑ์ตัดสิน โปรโตคอลนี้กำหนด**วิธีเก็บหลักฐานและผู้บันทึก**เท่านั้น ไม่ลดเกณฑ์ใดข้อหนึ่ง

### 3.1 บทบาท — ใครทำอะไร และใครห้ามทำ

| บทบาท | หน้าที่ | ข้อห้ามสำหรับบทบาทนี้ |
|:-------|:--------|:----------------------|
| **ผู้จัดรอบ** (CMO/Product ตาม freeze memo Day 7–9) | คัดคนชั้น A ตาม D1–D6, ส่ง kit 3 ไฟล์, บันทึกเวลา/ช่องทางที่ส่ง | ห้ามสอนขั้นตอนด้วยวาจา, ห้ามอยู่ดูแบบพูด/ชี้จุด, ห้ามเป็นผู้ตัดสิน E1 |
| **ผู้ทดลองชั้น A** | ติดตั้งบนเครื่องตัวเองด้วย key ตัวเอง อ่านเอกสารเท่านั้น ทำตาม kit | ต้องเซ็นคำประกาศ 3 ข้อ; ใช้ AI ผู้ช่วยส่วนตัวของตัวเองได้ (บันทึกตาม §3.3 ไม่ตัดสิทธิ์) |
| **E1 Checker / ผู้บันทึก M1–M6** (แต่งตั้งชื่อไว้ก่อนรอบ) | ตรวจ D1–D6 ร่วมกับ CEO, อ่านฟอร์ม+หลักฐานหลังจบ, คำนวณ M1–M6, เสนอ verdict | ต้อง **≠ ผู้สอนขั้นตอน** ในรอบนั้น และ ≠ ผู้เขียน kit ที่ผู้ทดลองใช้ถ้าจะให้เป็นอิสระสูงสุด; ห้ามอยู่ขณะติดตั้งแบบพูดคุย (ถ้าจำเป็นต้องอยู่: อยู่แบบไม่พูดและบันทึกไว้ในฟอร์ม) |
| **CEO** | ตรวจสิทธิ์ D1–D6 ก่อนนับรอบ, ประกาศปิด E1 | — |
| **QA Head (ผู้เขียนโปรโตคอลนี้)** | วางโปรโตคอลและตรวจความครบของชุดหลักฐานเมื่อถูกส่งมาในบทบาท checker ที่แต่งตั้ง | ไม่ได้เป็น checker ของรอบใดโดยอัตโนมัติ และ**ยังไม่ได้ตัดสิน E1 รอบใดใน Wave 1B** |

Owner บันทึกวันที่ + ชื่อ/บทบาทหรือนามแฝง + ผล M1–M6 ตามเกณฑ์ต้นฉบับ §6 ข้อ 5 — ถ้า Owner เป็นผู้บันทึกในรอบใด ให้ CEO ตรวจ D1–D6 ของรอบนั้นซ้ำก่อนนับ (Maker ≠ Checker ยังต้องแยก เจ้าของรอบ ≠ ผู้ปิด E1)

### 3.2 กติกาการรันรอบที่เป็นธรรม (Unaided)

1. ส่งให้เฉพาะ **3 ไฟล์**: `OUTSIDER-KIT.md` (เวอร์ชัน RC ที่มากับ wheel ตัวแจก) + `AGENT-BRIEF.md` + `FEEDBACK-FORM.md` — ไม่ส่ง QUICKSTART, ไม่ส่ง repo, ไม่ส่ง `OWNER-WALKTHROUGH`
2. บันทึกเวลาที่ส่ง kit = จุดเริ่มจับ M1 · ผู้ทดลองติดตั้งบนเครื่อง/OS/key ของตัวเองเท่านั้น
3. ทีม AXIS **ห้ามอยู่ดู/สอน**: ไม่ demo สด, ไม่อธิบายขั้นตอนก่อน/ระหว่าง, ไม่ remote เข้าเครื่อง, ไม่แก้ path/error ให้ — การ "อธิบายนิดเดียว" ทำให้รอบนั้นใช้ไม่ได้ทั้งรอบ (เกณฑ์ §2 D4)
4. คำถามที่นับใน M2: ถามว่าต้องพิมพ์อะไรต่อ / ทำไม error นี้ / ขอให้แก้ให้ / ขอไฟล์นอก kit · ไม่นับ: แจ้งว่าเสร็จแล้ว, ส่ง error ตอนจบรอบ, ถามเรื่องธุรกิจ · **ถาม AI ผู้ช่วยส่วนตัวของเขาเองไม่นับใน M2** (CEO Q3) แต่บันทึกการใช้ตาม §3.3
5. ถ้าผู้ทดลองถามแต่ไม่มีใครตอบ: นับ 0 แต่บันทึกว่าไม่ได้ตอบ
6. ใช้ทั้ง App path และ OpenCode explorer track ได้ แต่**บันทึกแยกตาม path** — verdict E1 ใช้ App path เท่านั้น, OpenCode เป็น qualitative explorer ไม่นับ M1–M6

### 3.3 ฟอร์มหลักฐานขั้นต่ำที่ Checker ต้องได้ก่อนตัดสิน

| หัวข้อ | หลักฐานขั้นต่ำ |
|:-------|:---------------|
| สิทธิ์คนนอก | คำประกาศ 3 ข้อ (ไม่เคยใช้ AXIS / ไม่ได้อ่านโค้ดหรือเอกสารภายใน / ไม่ได้รับคำอธิบายขั้นตอน) + ผลคัดกรอง D1–D6 รายข้อ + ชั้น A หรือ B + นามแฝง/บทบาท |
| เส้นทางและเวลา | path ที่ใช้ (App / OpenCode / ทั้งคู่แยกผล) · เวลาส่ง kit, เวลาเริ่มคิดว่าได้, เวลาได้ไฟล์แรก → คำนวณ M1 เป็นตัวเลข |
| M2 log | บันทึกทุกคำถามที่ถามทีม AXIS: เวลา, คำถาม (อ้างข้อความจริง), ตอบหรือไม่/อย่างไร · จำนวนครั้งรวมเหมาะกับเพดาน ≤1 |
| AI ผู้ช่วยส่วนตัว | ใช้หรือไม่ / ช่วยอ่านอย่างเดียวหรืออ่านและลงมือ / ตัวไหน (ข้อมูลรายงาน ไม่ตัดสิทธิ์) |
| M3 ไฟล์จริง | ไฟล์ `.md` ที่ได้ (แนบไฟล์หรือ sha256 + ขนาด) + หลักฐานเปิดอ่านได้ (screenshot หน้าไฟล์บนเครื่องเขา) |
| M4 key ตัวเอง | ยืนยันว่าใช้ key ของผู้ทดลองเองในขั้น AI turn — **ห้ามบันทึกตัว key** ลงฟอร์ม/หลักฐาน |
| M5 ต้นทุนก่อนรัน | ตัวเลขที่ผู้ทดลองเห็นก่อนรัน หรือภาพ/`unknown` พร้อมคำอธิบายที่แอปแสดง |
| M6 verify | ผลรัน `verify.sh` ของ bundle เขาเองพร้อม exit code (0 ผ่าน) |
| Error ระหว่างทาง | ข้อความ error จริงตรงเวลาเกิด (คัดลอก ไม่ใช่สรุปภายหลัง) + จุดที่ติด |
| สื่อประกอบ (ถ้าเขายินดี) | screen recording ของเขาเอง — เป็นหลักฐานเสริม ไม่บังคับ และไม่ใช้สิทธิ์สอดส่อง |

ฟอร์มที่ไม่มีหัวข้อใดหัวข้อหนึ่งข้างบน = หลักฐานไม่ครบ → Checker ลง `INCOMPLETE EVIDENCE` ไม่ใช่ `PASS`

### 3.4 เกณฑ์ตัดสิน

| ผล | เงื่อนไข |
|:---|:---------|
| **E1 PASS (Rung 1)** | ชั้น A ผ่าน D1–D6 ทุกข้อ **และ** M1 <30 นาที, M2 ≤1, M3 ใช่, M4 ผ่าน, M5 เห็นตัวเลขหรือ `unknown` ที่อธิบายได้, M6 exit 0 — บน **App path** ครบ 6 ข้อ ด้วยหลักฐาน §3.3 ครบ |
| **E1 partial** | ชั้น B ผ่านครบ, หรือชั้น A ผ่านบน OpenCode explorer track เท่านั้น, หรือ App path ขาดข้อใดข้อหนึ่ง — เขียนว่า partial ห้ามเขียนว่าผ่าน |
| **E1 FAIL รอบนั้น** | M2 ≥2, ไม่ได้ไฟล์จริง, verify exit ≠0, หรือตกสิทธิ์ D1–D6 ข้อใดข้อหนึ่ง — แก้เอกสาร/kit แล้วทดสอบกับคนใหม่ ห้ามใช้คนเดิมซ้ำเป็นตัวตัดสิน |
| **Regression test** | ทดสอบซ้ำกับคนเดิมหลังแก้เอกสาร — มีค่าเชิงเทคนิค แต่**ไม่นับเป็น E1** และไม่ปิด E1 |

Phase 5 E1 (baseline 7 วัน, Maker SRE ≠ Checker CTO + CEO accept) เป็นคนละตัวกับ Rung 1 E1 ในโปรโตคอลนี้โดยสิ้นเชิง — ห้ามใช้สถานะตัวหนึ่งอ้างอีกตัว และห้ามเปิด production loop ด้วยผล Rung 1 E1

สถานะ Rung 1 E1 ณ 2027-01-01 ตามเอกสารต้นทาง: **ยังไม่ผ่าน — ยังไม่มีมนุษย์ภายนอกทดสอบ** โปรโตคอลนี้ไม่เปลี่ยนสถานะนั้น

---

## 4. รายการหลักฐานที่ Engineering ต้องส่งมอบให้ QA ก่อนเริ่มตรวจ (สูตร handoff)

QA จะเริ่ม Clean-Venv Rehearsal (§1) ต่อเมื่อได้รับชุดนี้ครบ — ขาดข้อใดข้อหนึ่ง QA ตอบกลับ `BLOCKED — ยังเริ่มตรวจไม่ได้` พร้อมระบุข้อที่ขาด ไม่ตรวจแบบครึ่ง ๆ แล้วเซ็นย้อนหลัง

### 4.1 ใบส่งงาน (ทุกครั้ง ทุก commit ที่แก้)

```text
FROM: CTO/Engineering (Maker)          TO: QA Head (Checker)
RC_ANCHOR (full SHA): _____            BRANCH/TAG: _____  version (W-2): _____
WHEEL_FILENAME (actual): _____         WHEEL_SHA256 (full, from Maker — Checker คำนวณซ้ำเอง): _____
SHA256SUMS_SHA256: _____               RELEASE_URL (pre-release): _____
BUILD_COMMAND: _____                   BUILD_EXIT: _____
KNOWN_FAILING / NOT TESTED (ระบุตรง ๆ ห้ามซ่อน): _____
SECRETS_ATTESTATION: ไม่มี key/credential ใน wheel, release notes, handoff ฉบับนี้
```

### 4.2 ไฟล์และผลที่ต้องแนบ

| # | รายการส่งมอบ | รูปแบบหลักฐาน / exit ที่ต้องระบุ |
|:--|:-------------|:----------------------------------|
| H-1 | หลักฐานล็อก anchor: คำตัดสิน W-1/W-2 เป็นลายลักษณ์อักษร + `git rev-list --left-right --count <RC_ANCHOR>...origin/main` | full SHA + output + exit 0 (หรือ waiver CEO ถ้าตั้งใจไม่รวม origin) |
| H-2 | หลักฐาน worktree สะอาดตอน build: `git status --porcelain` ว่าง + `git rev-parse HEAD` ตรง anchor | output + exit 0 ทั้งคู่ บันทึกใน worktree RC ไม่ใช่ session หลัก |
| H-3 | Wheel + `SHA256SUMS` บน GitHub Release (pre-release) + release notes ฉบับร่าง | URL + รายชื่อ asset + sha เต็ม (QA โหลดซ้ำจาก Release เองตาม §1 ขั้น 1–2) |
| H-4 | Build anchor: เนื้อหา `_build_anchor.json` ใน wheel, คำสั่ง build และ exit | `source_commit`/`dirty`/`built_at` + build exit 0 |
| H-5 | P0-2 vendor proof (ไม่มี key): pool ที่ทดสอบ, model ที่ตอบ, เวลา, URL สุดท้ายที่ล็อกใน preset | ไฟล์หลักฐานไม่มี secret + คำสั่งทดสอบ preset/base_url exit 0 |
| H-6 | P0-3 registry: ทางที่เลือก (A/B) + เหตุผล, output สคริปต์เทียบ drift = 0 จุด, ผล fresh-seed test | output เต็ม + `tests/test_module_registry.py` (และ schema ถ้าเกี่ยว) exit 0 |
| H-7 | P0-4 evidence tests รวมเคสไม่มี `.git` แต่มี baked anchor → commit เท่ากับค่าที่ bake | `tests/test_evidence_bundle.py` exit 0 + output เคสใหม่ |
| H-8 | P0-5 `/responses` fail-fast tests รวมข้อความ F11 | คำสั่ง pytest ที่ระบุใน checklist §4 exit 0 + output เคส `/responses` |
| H-9 | ชุดทดสอบหลักรัน**บน worktree RC สะอาด** (ไม่ใช่ tree สกปรก) ด้วยคำสั่ง scoped ที่ระบุชัด | คำสั่งเต็ม + จำนวน passed/failed + exit code (อ่าน `PIPESTATUS[0]` ถ้ามี pipe) — ห้ามอ้างผล `155 passed` บน `feat/file-bridge` แทน |
| H-10 | P0-8/W-4 departments expiry: ทาง A/B/C ที่ CEO เคาะ + grep 3 จุดตรงกัน (หรือหลักฐานถอดออกจาก seed ถ้าทาง B) | output grep + test exit 0 |
| H-11 | Release notes + kit เวอร์ชัน RC: ข้อจำกัด F11/F12/unsigned/expiry, ทาง A วิธีเปิด `content-creator`, วิธี clean-venv | ไฟล์ฉบับที่จะเผยแพร่จริงให้ QA อ่านเทียบขั้น 12 (ไม่ใช่ฉบับร่างคนละตัวกับที่ลง Release) |
| H-12 | แบบร่างตาราง App D3 §2.2 ที่ Maker กรอกผลจริงทุกแถวรวม FAIL + root cause | ไฟล์ตาราง + หลักฐานดิบรายแถว (path+sha+exit) — QA ไม่รับเฉพาะสรุป PASS |

### 4.3 เงื่อนไขเริ่มตรวจและวงรอบแก้ (3 retries สูงสุด)

1. QA ตรวจความครบของ H-1…H-12 ก่อนโหลด wheel — ไม่ครบ = `BLOCKED — NOT STARTED` วงรอบยังไม่นับ
2. ครบแล้ว QA รัน §1 ด้วยตัวเองทั้งหมดและออก verdict รายขั้นพร้อมหลักฐานของ QA เอง — FAIL ต้องระบุขั้น, คำสั่ง, exit จริง, และหลักฐานที่เห็น (screenshot/log) ส่งกลับ Engineering ห้าม QA แก้โค้ดเอง
3. Engineering แก้แล้วส่ง handoff ใหม่เป็น commit/wheel/sha ชุดใหม่ (ห้ามแก้เฉพาะเอกสารให้ sha เดิมดูผ่าน) → QA รัน§1 ซ้ำทั้งชุดที่เกี่ยว + regression ขั้นที่เคยผ่าน สูงสุด **3 รอบ** ตาม QA Gate Protocol — ครบ 3 รอบแล้วยัง FAIL ให้ขึ้น CEO เป็นผู้ตัดสินเชิงนโยบาย (QA ไม่เซ็นเกินอำนาจหลักฐาน)
4. sha/commit ใด ๆ ในใบส่งงานที่ QA โหลดจาก Release แล้วไม่ตรง = วงรอบนั้น `FAIL — provenance` ทันที ไม่นับเป็นการตรวจเนื้อหาว่า "เกือบผ่าน"

---

## 5. เกณฑ์เซ็นของ QA (สรุปสั้นสำหรับใบตรวจ)

QA Head จะลงนาม **PASS** ในแต่ละประตูได้ต่อเมื่อหลักฐานของ**วัตถุนั้นเอง**ครบเท่านั้น:

| ประตู | เซ็นผ่านเมื่อ | สถานะ ณ 2027-01-01 (ออกโปรโตคอลนี้) |
|:------|:--------------|:---------------------------------------|
| Clean-Venv Rehearsal (§1) | ครบ 12 ขั้น exit/พฤติกรรมตรงตาราง §1.2 จาก wheel ที่ QA โหลดจาก Release เอง | **NOT PASSED — NOT TESTED** (RC ยังไม่ถูกสร้าง) |
| App-Shell D3 (§2) | ตาราง ≥20 แถวมีผลจริง+หลักฐานทุกแถว, FAIL ทุกอันมี root cause, งานวิกฤตไม่ FAIL, ผู้ตรวจ ≠ ผู้ทำ | **NOT PASSED — NOT TESTED** (ทุกแถวเว้นว่างตาม §2.2) |
| Rung 1 E1 (§3) | ชั้น A ผ่าน M1–M6 บน App path ด้วยชุดหลักฐาน §3.3 โดย checker ≠ ผู้สอน | **NOT PASSED** (ยังไม่มีมนุษย์ภายนอกทดสอบ) |
| App D4 | คนอื่นรันตาม runbook ได้ผลเดิม (นอกขอบเขตเอกสารนี้ ให้ใช้ runbook ของ D4 โดยตรง) | **NOT PASSED** (ไม่ได้ประเมินใน Wave 1B) |

การเซ็นแต่ละประตูแยกขาดจากกัน: ผ่าน rehearsal ไม่เซ็น D3/E1 ให้ และผ่าน D3 ของ Maker ไม่เซ็น rehearsal ให้

```text
Maker (CTO/Engineering):  ชื่อ __________  commit/wheel sha __________  วันที่ __________
Checker (QA Head):        ชื่อ __________  rehearsal verdict __________  D3 verdict __________
หลักฐานของ Checker:      RELEASE_URL __________  wheel_sha256 (QA คำนวณ) __________
                          anchor ที่อ่านจาก wheel __________  exit codes ทุกขั้นแนบแล้ว [ ]
หมายเหตุ/waiver (§1.2): ________________________________________
```

---

*QA Head (`@qa`) · 2027-01-01 · Wave 1B — โปรโตคอลนี้ไม่ประกาศ rehearsal, D3, D4 หรือ E1 (Rung 1 หรือ Phase 5) ผ่านใด ๆ และไม่มีผลรันที่แต่งขึ้น ทุกสถานะเริ่มต้นคือ NOT TESTED / NOT PASSED จนกว่า Engineering จะส่ง RC จริงตาม §4 และผู้ตรวจ ≠ Maker จะรันเองด้วยหลักฐานที่ตรวจซ้ำได้*

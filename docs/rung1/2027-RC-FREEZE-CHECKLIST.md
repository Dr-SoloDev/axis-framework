# 2027 RC Freeze Checklist — Phase 0 (RC จาก main ที่สะอาด)

> **วันที่ตรวจสด:** 2027-01-01 · **ผู้ทำ (Maker ของเอกสารนี้):** Architect Head (`@architect-songsak` / พี่ทรงศักดิ์)
> **คำสั่ง:** CEO ตามการอนุมัติของ Owner 2027-01-01 — เริ่ม Phase 0 ทันที, RC Freeze จาก `main` ที่สะอาด **ไม่ใช่ tree สกปรกปัจจุบัน**
> **ขอบเขตงานรอบนี้:** เอกสารเทคนิค + ตรวจสดแบบอ่านอย่างเดียวเท่านั้น — **ห้ามแก้โค้ดฟีเจอร์, ห้าม build/release จาก tree สกปรก, ห้ามเคลม beta พร้อม**
> **สถานะเอกสาร:** เช็กลิสต์สำหรับส่งต่อให้ CTO/Engineering — ยังไม่ใช่หลักฐานว่า RC ผ่านเกณฑ์ใด ๆ (Maker ≠ Checker, ดู `rules/06-certification.md`)
> **ไม่เคยเปิด:** `config/provider.credentials.json`, `.env` (ห้ามเด็ดขาดตามคำสั่ง)

---

## 0. Point สรุปความพร้อมปัจจุบัน (อ่านก่อน)

**ยังไม่พร้อม build RC ในวันนี้จาก tree นี้** — มี 3 เรื่องที่ต้องปิดก่อนแตะ wheel:

1. **`main` ที่จะ freeze ยังไม่ถูกนิยามเป็น commit เดียว** — local `main` (`d45e75f7`) ahead `origin/main` (`5d3a82de`) อยู่ 53 commits และ behind อยู่ 2 commits (`git rev-list --left-right --count main...origin/main` → `53  2`, exit 0) · HEAD ปัจจุบันอยู่บน `feat/file-bridge` (`057ee009`) ไม่ใช่ `main` และ tree สกปรก 36 รายการ (`git status --porcelain | wc -l` → 36)
2. **MAXPLUS preset ไม่ตรงผู้ใช้จริง** — preset ในโค้ดชี้ `https://api.maxplus-ai.cc/chinese-ai/v1` แต่ไฟล์ตั้งค่าจริงของผู้ใช้ชี้ `https://api.maxplus-ai.cc/free-credits-pools/v1` (pool คนละเส้น, ดู §2.2)
3. **Registry drift** — สถานะ enabled ใน `config/module-registry.json` ไม่ตรง `DEFAULT_MODULES` ทั้งบน tree ปัจจุบันและบน `main` (ดู §2.3) → fresh install จาก RC จะได้พฤติกรรมไม่ตรงกับที่เห็นบนเครื่องทีม

ส่วนที่พร้อม: targeted tests ชุดหลักผ่านบน tree ปัจจุบัน (155 passed, exit 0 — เป็นหลักฐานระบุขอบเขต ไม่ใช่หลักฐานของ RC, ดู §7), โครงสร้าง build (`pyproject.toml` version `0.1.1`, setuptools) พร้อมทำ version bump, และเส้น `/responses` fail-fast มีอยู่แล้วในโค้ด (CEO ตัดสินให้คงแบบนี้, ดู §5)

---

## 1. การตัดสินใจ: CEO ตัดสินแล้ว vs ยังต้องรอ CEO/Owner

### 1.1 CEO ตัดสินแล้ว (อนุมัติของ Owner 2027-01-01) — ห้าม implement เกินนี้

| # | เรื่อง | ความหมายเชิงปฏิบัติ |
|:--|:------|:---------------------|
| D-CEO-1 | **Fail-fast สำหรับ `/responses`** | RC ใช้ `/chat/completions` เท่านั้น · gateway ที่มีเฉพาะ `/responses` ให้จบด้วยข้อความที่บอกข้อจำกัดอย่างชัด (F11) — **ไม่ทำ Responses adapter ในรอบ RC นี้** |
| D-CEO-2 | **Bake build anchor ก่อนพิจารณา signing** | ลำดับงานบังคับ: bake source commit ลง wheel ให้ได้ก่อน (แก้ F10) แล้วค่อยหารือ signing แยก — ห้ามอ้างว่า bundle "verified โดย signature" ใน RC |
| D-CEO-3 | **เผยแพร่ผ่าน GitHub Release** | RC ออกเป็น pre-release บน GitHub Release พร้อม wheel + `SHA256SUMS` (แบบเดียวกับ `v0.1.1-rung1`) — Checker ดาวน์โหลด asset จริงมาตรวจซ้ำ ห้ามคัดลอก sha จากเอกสาร |
| D-CEO-4 | **Preset แสดงใน UI** | คงกลไก preset ปัจจุบัน (server-rendered, `Custom` ว่างให้พิมพ์เอง) — แก้ค่า URL ของ preset ให้ตรง vendor ที่พิสูจน์แล้ว ไม่ใช่เพิ่ม fallback เงียบ ๆ |

### 1.2 ยังต้องรอ CEO / Owner — ห้ามตัดสินใจแทนในรอบนี้

| # | เรื่อง | ทำไมต้องรอ | ตัวเลือกที่ Architect เสนอ (รอเลือก) |
|:--|:------|:-----------|:--------------------------------------|
| W-1 | **Anchor commit ของ RC** (`d45e75f7` local main vs `5d3a82de` origin/main vs HEAD `057ee009`) | local main กับ origin/main แตกกัน 53/2 — เลือกผิด = RC ขาด README sync 2 commits หรือขาดงาน 53 commits ที่ยังไม่ push | **(แนะนำ)** CEO ล็อก SHA เดียวหลัง CTO ทำ integration branch รวม origin/main 2 commits เข้า local main แล้ว push — SHA ที่ล็อกคือจุดเริ่ม worktree ใน §3 ขั้น 1 |
| W-2 | **เลข version ของ RC** | `pyproject.toml:7` ปัจจุบัน `0.1.1` (เท่ากับ wheel เดิม `v0.1.1-rung1`) — ใช้เลขเดิมซ้ำไม่ได้ | เสนอ `0.2.0-rc.1` + tag `v0.2.0-rc.1` (CEO ยืนยัน scheme) |
| W-3 | **MAXPLUS URL ที่ถูกต้อง** (`chinese-ai/v1` หรือ `free-credits-pools/v1`) | ต้องพิสูจน์ด้วย vendor test แบบ opt-in (ใช้เครดิตจริง) — เป็นการจ่าย/ใช้ key ผู้ใช้ | ทดสอบทั้งคู่แบบ opt-in แล้วล็อก URL เดียวลง preset (งาน P0-2) |
| W-4 | **Departments bridge หลัง 2027-01-31** | วันหมดอายุอยู่ในช่วงชีวิตของ RC โดยตรง (ดู §6) | ตัวเลือก A/B/C ใน §6 — CEO เคาะก่อนถึงวันหมดอายุ |
| W-5 | **Signing ของ evidence bundle** | ต้องมีผู้ถือกุญแจ/กระบวนการ — CEO ตัดสินแล้วว่า anchor มาก่อน signing (D-CEO-2) แต่ตัว signing ยังไม่ได้รับอนุมัติให้ทำใน RC | RC นี้: anchor อย่างเดียว + ข้อความจำกัด "unsigned" ตามเดิม |
| W-6 | **Clean tree ที่สกปรกอยู่ (36 รายการ)** | มีไฟล์ข้ามโปรเจกต์ (GINVA ฯลฯ) ปนอยู่ — งานแยกตาม SOP-08/ADR-048 เป็นของ CEO+CTO ไม่ใช่การ clean ใน repo นี้ | RC ใช้ worktree ใหม่จาก anchor ที่ล็อก — tree เดิมไม่แตะต้อง |

---

## 2. ผลตรวจสด (หลักฐานอ่านอย่างเดียว 2027-01-01)

### 2.1 Git / รีโป — ไม่ใช่ main ที่สะอาด

| รายการ | ผลจริง | คำสั่ง / exit code |
|:-------|:--------|:------------------|
| Repo root | `/data/projects/Lab-solocorp-os2.4` | `git rev-parse --show-toplevel` → exit 0 |
| Branch ปัจจุบัน | `feat/file-bridge` | `git branch --show-current` → exit 0 |
| HEAD | `057ee009b3787c774efa5cdeb72860d4c4c6dbf8` (`cert: D3 eval … File Bridge feature`, 2026-12-28) | `git log -1 --format='%H %cs %s'` |
| Modified (tracked) | `rules/01-receive.md` (+6 บรรทัด, `git diff --stat` exit 0) | `git status --porcelain=v1 -b` |
| Untracked | 35 รายการ เช่น `app/`, `solocorp_app/src/`, `docs/prds/PRD-GINVA-*`, `docs/ginva-go-public/`, `config/provider.json`, `decisions/ADR-048-*`, `sop/SOP-08-*`, `central_bus/content/*`, `bus/media/creator/dr-solodev/2026-12-2*` | `git status --porcelain \| wc -l` → `36` (รวม modified) |
| local `main` | `d45e75f7274418206c476421bc0daf8b7308efb6` (เนื้อหา = HEAD ยกเว้น `config/module-registry.json` — `git diff --name-only main..HEAD` exit 0 ให้ไฟล์เดียว) | `git rev-parse main` → exit 0 |
| `origin/main` | `5d3a82dedd2dcb59a73c05848eaaf3394fb1a770` (merge PR #263, `docs(m1-readme-topfold-sync-counts)`) | `git rev-parse origin/main` → exit 0 |
| ความแตกแยก | **ahead 53 / behind 2** | `git rev-list --left-right --count main...origin/main` → `53  2`, exit 0 |
| Worktrees ที่มีอยู่ | main session + worktree ของ `main` ที่ `…/worktree/27bed3/curious-nebula` (`d45e75f7`) และอีก ~20 worktrees | `git worktree list` → exit 0 |

> ⚠️ ไฟล์ `docs/rung1/2027-FREEZE-MEMO.md` ของ Product Head (Phase 0 เช่นกัน) บันทึกสถานะเดียวกันไว้ที่ §5.1 — ตัวเลขตรงกัน ไม่ต้องตีความใหม่

### 2.2 Provider preset MAXPLUS vs ไฟล์จริง — drift ยืนยันแล้ว

| แหล่ง | ค่า | หลักฐาน |
|:------|:----|:--------|
| Preset ในโค้ด (`solocorp_app/provider.py:84-88`, `PROVIDER_PRESETS` เริ่มบรรทัด 73) | `https://api.maxplus-ai.cc/chinese-ai/v1` | อ่านไฟล์จริง · คอมเมนต์บรรทัด 70-72 อ้าง "endpoint verified in the 2026-12-04 real-vendor E2E" |
| ไฟล์ตั้งค่าผู้ใช้ (`config/provider.json:5`) | `https://api.maxplus-ai.cc/free-credits-pools/v1` | อ่านไฟล์จริง (ไม่มี secret ในไฟล์นี้ — เป็น choice อย่างเดียว) |
| ผลเทียบโปรแกรม | **`preset_match_url = False`** | snippet เทียบ `PROVIDER_PRESETS` กับ JSON → exit 0 |
| สถานะ git ของ `config/provider.json` | **untracked** (`git ls-files --error-unmatch` → exit 1; `git show main:config/provider.json` และ `git show origin/main:config/provider.json` → ไม่มีไฟล์นี้ในทั้งสอง ref) | ดังนั้น RC จาก main สะอาดจะ **ไม่มี** ไฟล์นี้ — fresh install เริ่มที่ unconfigured (ถูกต้องตามสัญญา) แต่เอกสาร/kit ห้ามอ้างว่า "ตั้งค่าไว้แล้ว" |
| ค่าอื่นในไฟล์จริง | `provider: maxplus` · `model: deepseek-v4.1-flash-1214` · `api_key_ref: MAXPLUS_FREE_CREDITS_API_KEY` · `updated_at: 2026-12-26` | `config/provider.json:1-7` |
| UI แสดง preset อย่างไร | `solocorp_app/templates/provider.html:123-131` render server-side จาก `provider_presets` (inject ที่ `solocorp_app/app.py:218-220`) · JS (`static/app.js:286-292`) แค่ copy `data-base-url` ลง input · `Custom` ให้พิมพ์เอง | grep `PROVIDER_PRESETS\|preset` ใน `solocorp_app/` |

**สรุป:** ถ้าแก้ preset อย่างเดียว UI จะแก้ตามอัตโนมัติ (single source คือ `PROVIDER_PRESETS`) — แต่ต้องพิสูจน์ก่อนว่า URL ไหนคือเส้นที่ใช้งานได้จริงวันนี้ (W-3, งาน P0-2) เพราะ pool `free-credits-pools` อาจเป็นเส้นชั่วคราว/จำกัดเครดิต ต่างจาก `chinese-ai` ซึ่งเป็นเส้นที่ E2E 2026-12-04 พิสูจน์ไว้ ห้ามเดา

### 2.3 Registry drift — `config/module-registry.json` vs `DEFAULT_MODULES`

เทียบโปรแกรมสดระหว่าง JSON บนดิสก์กับ `DEFAULT_MODULES` ใน `axis_mcp/module_registry.py:168` (ตัด `_meta` และ `updated_at` ออก) → exit 0:

| Module | `DEFAULT_MODULES` | `config/module-registry.json` | ไฟล์/บรรทัด |
|:-------|:------------------:|:------------------------------:|:------------|
| `solocorp`, `central-bus`, `cto` | enabled | enabled | ตรงกัน — คือ `CORE_MODULE_IDS` (`module_registry.py:158`) |
| `content-creator` | **disabled** (`:193-194`) | **enabled** (`module-registry.json:47-48`) | drift |
| `product` | **disabled** (`:207-208`) | **enabled** (`:110-111`) | drift |
| `coo` | **disabled** (`:246-247`) | **enabled** (`:151-152`) | drift |
| `cmo` | **disabled** (`:276-277`) | **enabled** (`:192-193`) | drift |
| `departments` | **disabled** (`:342-343`) | **enabled** (`:68-69`) | drift |
| `legal`, `cfo`, `web3`, `caio`, `outreach` | disabled | disabled | ตรงกัน |

ข้อเท็จจริงเสริมที่สำคัญต่อ RC:

- บน **`main`** ไฟล์ registry เปิดอยู่ 5 ตัว (`central-bus, cfo, coo, cto, solocorp`) และบน **`origin/main`** เปิดอยู่ 3 ตัว (core อย่างเดียว) — `git show <ref>:config/module-registry.json` ทั้งสอง ref **ไม่ตรงกับ `DEFAULT_MODULES`** เช่นกัน · `DEFAULT_MODULES` บน HEAD ระบุชัด (`module_registry.py:153-157`) ว่า "must keep exactly these entries enabled (`CORE_MODULE_IDS`) and every other entry disabled (guarded by `tests/test_module_registry.py`)" — แปลว่า tracked config ปัจจุบันขัดกับสัญญานี้บนทุก ref ที่ตรวจ แต่ guard test ยังผ่าน (ดู §7) เพราะ test ตรวจเฉพาะฝั่ง `DEFAULT_MODULES` ไม่ได้เทียบ tracked config
- ผลกระทบ fresh install: ถ้า RC ใช้ tracked config เป็น seed → ผู้ใช้ใหม่ได้ 8 modules enabled (ตาม HEAD) / 5 (ตาม main) เห็นไม่ตรงเครื่องทีม · ถ้า RC ใช้ `DEFAULT_MODULES` เป็น seed → ได้ core 3 ตัวเท่านั้น และ **`content-creator` disabled** → คีย์หลักของ Rung 1 (`solocorp draft`) จะ fail จนกว่าผู้ใช้จะเปิด module เองในหน้า Modules (`AGENTS.md`: draft fails if content-creator disabled) — ต้องตัดสินใจและเขียนลง kit ให้ชัด ไม่ใช่ปล่อยให้ drift ตัดสินแทน

### 2.4 Evidence `_git_commit` — โครงสร้างปัจจุบัน (F10 ยังเปิด)

| รายการ | ผลจริง | หลักฐาน |
|:-------|:--------|:--------|
| `_git_commit(repo_root)` | รัน `git -C <repo> rev-parse HEAD` (timeout 10s) · พัง/ไม่ใช่ repo → คืน `"unknown"` | `solocorp_app/evidence.py:109-120` |
| จุดเรียกใช้ | `commit = _git_commit(repo_root or _repo_root())` แล้วใส่ MANIFEST (`commit: …`, บรรทัด 336) และคืนในผลลัพธ์ `build_bundle` (`"commit": commit`, บรรทัด 297) | `evidence.py:279-280, 293-306` |
| ข้อจำกัดที่เอกสารยอมรับเอง | "the bundle is not signed … The `commit` above is the external anchor" | `evidence.py:395-398` |
| บน `main`/`origin/main` | ไม่มี build anchor เช่นกัน (ไม่มี `_BUILD_ANCHOR`, ไม่ใช้ `importlib.metadata`) — คืน `"unknown"` เหมือนกัน | `git show <ref>:solocorp_app/evidence.py` ตรวจสด |
| ผลลัพธ์ผู้ใช้ wheel | ติดตั้งแบบ wheel ไม่มี `.git` → `commit: unknown` ทุก bundle (F10, `FINDINGS-2026-12-04.md:59-61`) | — |

ข้อสังเกตเชิงเทคนิคสำหรับ CTO (งาน P0-4): wheel sha256 **bake ลงในตัว wheel เองไม่ได้** (self-reference) — anchor ใน wheel ทำได้คือ source commit + ค่า `dirty=false` ณ เวลา build · ส่วน wheel sha256 ต้องอยู่ภายนอกคือ `SHA256SUMS` + GitHub Release (D-CEO-3) ซึ่งเป็น external anchor ชั้นที่สอง เอกสารเดิม F10 เขียนรวมกันไว้ ต้องแยกให้ชัดตอน implement

### 2.5 Wheel ปัจจุบันและข้อจำกัด F10/F11/F12

| รายการ | ผลจริง |
|:-------|:--------|
| ไฟล์ `.whl` ใน repo | `find . -maxdepth 3 -name '*.whl'` → **ว่าง** · `ls *.whl dist/*.whl` → exit 2 (No such file) · `dist/` มีแค่โฟลเดอร์ `codex/ droid/ hermes/` |
| Wheel ล่าสุดที่อ้างในเอกสาร | `v0.1.1-rung1` (tag → `6a741951643a1ab9c814e6fcd5e4916395d350f6`, merge PR #258, 2026-12-20) · FINDINGS อ้างว่า build จาก `main` `f2681c2` — เป็น ancestor ของ tag commit ไม่ใช่ปลาย tag (Product Freeze Memo §5.2 สรุปตรงกัน: **พิสูจน์จากไฟล์จริงใน repo ไม่ได้** ต้องโหลด asset จาก Release มาตรวจ) |
| Version ในโค้ด | `pyproject.toml:7` = `"0.1.1"` บน HEAD, `main`, `origin/main` (เท่ากันทั้งสาม ref) |

ข้อจำกัดที่ยังเปิดตาม `docs/rung1/FINDINGS-2026-12-04.md` (สถานะ ณ 2026-12-20, บรรทัด 5-6 และ 59-69):

| รหัส | ข้อจำกัด | สถานะโค้ดวันนี้ (ตรวจสด) |
|:-----|:---------|:--------------------------|
| **F10** (P2) | `commit: unknown` ใน wheel bundle — anchor อ่อน | ยังไม่มี bake anchor (`evidence.py:109-120`) → **เปิดอยู่** · แนวแก้ใน FINDINGS: bake build anchor (git commit + wheel sha) ตอน build, อ่านจาก package metadata |
| **F11** (P3) | Gateway ที่มีเฉพาะ `/responses` ใช้ไม่ได้ — แอปเรียก `/chat/completions` เท่านั้น | `solocorp_app/llm.py:92-113` (`preview_endpoint` ต่อท้าย `/chat/completions` เสมอ) · ฝั่งตั้งค่า: `ENDPOINT_SUFFIXES` มี `/responses` อยู่แล้ว (`provider.py:61-66`) และ `normalize_base_url` ปฏิเสธพร้อมข้อความไทย (`provider.py:139-143`) → **พฤติกรรม fail-fast มีอยู่แล้ว** เหลือแต่งานยืนยันข้อความ/UX (P0-5) ไม่ใช่ทำ adapter (D-CEO-1) |
| **F12** (P2) | ทดสอบ vendor จริงได้ 1 ราย (maxplus.ai) — provider อื่นยังไม่ทดสอบ | ยังเปิด · preset มี OpenAI/OpenRouter/MAXPLUS (`provider.py:73-89`) แต่พิสูจน์จริงเฉพาะ MAXPLUS เส้นที่ E2E 2026-12-04 ใช้ — RC ต้องเขียนข้อจำกัดนี้ใน Release notes/kit ห้ามอ้าง "รองรับทุก provider" |

---

## 3. ขั้นตอนสร้าง RC (สำหรับ CTO/Engineering — รันใน worktree สะอาดเท่านั้น)

> เงื่อนไขก่อนเริ่มทุกข้อ: W-1 (anchor SHA ที่ CEO ล็อก) และ W-2 (version) ต้องมีลายลักษณ์อักษรก่อน · ห้าม build จาก `/data/projects/Lab-solocorp-os2.4` session ปัจจุบันเด็ดขาด

### ขั้นที่ 0 — ล็อกฐาน (integration, แยก PR/branch ไม่ปน dirty tree)

```bash
# CTO ทำใน branch แยก: รวม origin/main 2 commits (README sync) เข้า local main แล้ว push
git fetch origin
git rev-list --left-right --count main...origin/main   # คาด: 53  2 (ก่อนรวม)
# สร้าง integration branch จาก main, merge/fast-forward origin/main ตามที่ CEO เลือกใน W-1
# CEO ล็อก SHA สุดท้ายเป็น RC_ANCHOR (บันทึก SHA เต็มในเอกสาร release + ใบส่งงานนี้)
```

Acceptance: `git rev-list --left-right --count <RC_ANCHOR>...origin/main` → `0 0` หรือ CEO บันทึกข้อยกเว้นเป็นลายลักษณ์อักษรว่าตั้งใจไม่รวม origin — exit 0

### ขั้นที่ 1 — Worktree สะอาดจาก anchor

```bash
git worktree add /tmp/opencode/rc-2027 -b release/rc-2027-01 <RC_ANCHOR>
cd /tmp/opencode/rc-2027
git status --porcelain        # ต้องว่างเปล่า
echo EXIT:$?                  # ต้องเป็น 0 และไม่มีบรรทัด输出
git rev-parse HEAD            # ต้องเท่ากับ RC_ANCHOR
```

Acceptance: porcelain ว่าง + HEAD ตรง anchor (exit 0 ทั้งคู่) — ถ้าไม่ว่างให้หยุด ไม่ใช่ `git clean` ใน worktree RC

### ขั้นที่ 2 — Version bump (งาน P0 แยก, commit เดียวใน branch RC)

```bash
# แก้ pyproject.toml:7 เป็นค่าที่ CEO ยืนยันใน W-2 (Architect เสนอ 0.2.0-rc.1)
grep -n '^version' pyproject.toml    # บันทึกค่าก่อน/หลังลงเอกสาร release
```

Acceptance: `grep -n '^version' pyproject.toml` แสดงค่าใหม่ exit 0 · wheel ที่ build ในขั้น 3 ต้องมี version ตรงค่านี้ (ตรวจจากชื่อไฟล์)

### ขั้นที่ 3 — Bake build anchor แล้ว build wheel

ลำดับบังคับตาม D-CEO-2: **anchor ก่อน** — งาน implement อยู่ที่ P0-4 (§4) ต้อง merge เข้า branch RC ก่อนขั้นนี้ ไม่งั้นไม่ต้อง build ซ้ำสองรอบ

```bash
source .venv/bin/activate && export PYTHONPATH=.
# (worktree สะอาดอาจไม่มี .venv — สร้าง venv ใหม่ใน worktree หรือใช้ python ของ repo หลักแบบระบุ path ชัดเจน ห้ามปน site-packages ข้าม tree โดยไม่บันทึก)
python -m pip wheel . -w dist-rc --no-deps          # หรือ python -m build --wheel ตามเครื่องมือที่ล็อกใน runbook
echo EXIT:$?                                        # ต้อง 0
ls -lh dist-rc/
sha256sum dist-rc/*.whl > dist-rc/SHA256SUMS
sha256sum -c dist-rc/SHA256SUMS; echo EXIT_SHA:$?   # ต้อง 0 (ห้ามวัด exit ผ่าน pipe — F13)
unzip -p dist-rc/*.whl '*/_build_anchor.json'        # ต้องเห็น source_commit == RC_ANCHOR และ dirty == false
```

Acceptance: build exit 0 · `sha256sum -c` exit 0 · anchor ใน wheel ตรง HEAD ของ worktree (Checker เทียบเอง ไม่ใช่ Maker บอก)

### ขั้นที่ 4 — เผยแพร่ GitHub Release (pre-release) + ตรวจโดย Checker ≠ Maker

```bash
# Maker (CTO): สร้าง tag v<version>-rc.1 บน RC_ANCHOR(+version bump commit) และอัปโหลด wheel + SHA256SUMS + Release notes
#   Release notes ต้องมี: ข้อจำกัด F11/F12, unsigned evidence, departments expiry (§6), วิธีติดตั้งแบบ clean-venv (§5 ของเอกสารนี้)
# Checker (Reality Checker/QA อิสระ): ดาวน์โหลด asset จาก Release ใหม่ทั้งหมด (ห้ามใช้ไฟล์ใน dist-rc ของ Maker)
gh release download <tag> --dir /tmp/opencode/rc-check
cd /tmp/opencode/rc-check && sha256sum -c SHA256SUMS; echo EXIT:$?   # ต้อง 0 และ hash ตรงกับที่บันทึกไว้ในเอกสาร release
```

Acceptance: Checker บันทึก `sha256sum -c` exit 0 + SHA เต็มของ wheel + anchor ที่อ่านจาก wheel เอง — Maker ห้ามเป็นผู้ตรวจขั้นนี้

---

## 4. รายการแก้ที่ต้องส่ง CTO/Engineering (งานย่อยพร้อมไฟล์/ฟังก์ชัน/acceptance)

> ทุกงานทำให้ใน branch RC จาก worktree สะอาด (§3) เท่านั้น · ทุก acceptance ต้องบันทึก exit code จริง ไม่มี `✅` ลอย ๆ (`rules/06-certification.md` §7)

### P0-1 — ล็อก anchor + รวม main (เงื่อนไขก่อนงานอื่น)

- **ไฟล์/จุด:** git refs (`main`, `origin/main`) — ไม่แก้โค้ด
- **งาน:** ทำขั้นที่ 0 ใน §3, CEO ล็อก `RC_ANCHOR`
- **Acceptance:**
  ```bash
  git rev-parse HEAD            # == RC_ANCHOR ที่ CEO ล็อก
  git status --porcelain        # ว่าง
  echo EXIT:$?                  # 0
  ```

### P0-2 — แก้ MAXPLUS preset ให้ตรงเส้นที่พิสูจน์แล้ว (F12 + §2.2)

- **ไฟล์/ฟังก์ชัน:** `solocorp_app/provider.py` — `PROVIDER_PRESETS` (บรรทัด 73-89), โดยเฉพาะ entry `maxplus` (84-88) · คอมเมนต์ 70-72 ต้องอ้างวันที่/หลักฐาน E2E ล่าสุดที่แก้
- **งาน:** ทดสอบ opt-in ทั้ง `chinese-ai/v1` และ `free-credits-pools/v1` ด้วย key ของผู้ใช้ (env-gated, ไม่เข้า CI เริ่มต้น) แล้วล็อก URL เดียว · ถ้า vendor มีทั้งสอง pool ให้เลือกเส้นที่เสถียร/ไม่หมดอายุตามหลักฐาน ไม่ใช่เส้นที่ไฟล์ผู้ใช้ตั้งไว้ล่าสุดโดยอัตโนมัติ
- **Acceptance:**
  ```bash
  source .venv/bin/activate && export PYTHONPATH=.
  python -m pytest tests/test_provider_presets.py tests/test_provider_base_url.py --tb=short --no-header -q -p no:cacheprovider
  echo EXIT:$?   # ต้อง 0 — รวมเคสที่ assert ค่า base_url ของ preset ตรงกับค่าที่พิสูจน์แล้ว (เพิ่มเคสนี้ถ้ายังไม่มี)
  # หลักฐาน opt-in: บันทึก vendor test (model ที่ตอบ, เวลา, pool ที่ใช้) โดยไม่บันทึก key — ไฟล์หลักฐานไม่มี secret
  ```

### P0-3 — ปิด registry drift (tracked config vs `DEFAULT_MODULES`)

- **ไฟล์/ฟังก์ชัน:** `config/module-registry.json` (tracked) · `axis_mcp/module_registry.py` — `DEFAULT_MODULES` (168), `CORE_MODULE_IDS` (158) · guard ใน `tests/test_module_registry.py`
- **งาน (CTO เลือกทางเดียวแล้วบันทึกเหตุผล):**
  - **ทาง A (Architect แนะนำ):** JSON tracked = seed ว่างจาก `DEFAULT_MODULES` (core 3 enabled, ที่เหลือ disabled) — fresh install คาดเดาได้ · kit ต้องบอกผู้ใช้ให้เปิด `content-creator` ในหน้า Modules ก่อนใช้ `solocorp draft`
  - **ทาง B:** ถ้าต้องการให้ fresh install เปิด content-creator ทันที ให้แก้ `DEFAULT_MODULES` + เพิ่มเข้า `CORE_MODULE_IDS`/guard test ให้สัญญาตรงกัน — ห้ามแก้เฉพาะ JSON
- **Acceptance:**
  ```bash
  source .venv/bin/activate && export PYTHONPATH=.
  python -m pytest tests/test_module_registry.py tests/test_module_registry_schema.py --tb=short --no-header -q -p no:cacheprovider
  echo EXIT:$?   # ต้อง 0
  # + สคริปต์เทียบ drift (JSON vs DEFAULT_MODULES ตัด _meta/updated_at) ต้องรายงาน 0 จุด — แนบ output ลงเอกสารงาน
  # + ทดสอบ fresh seed ใน tmp dir: registry ที่สร้างใหม่ต้องเปิดเฉพาะ core (ทาง A) หรือตรงสัญญาที่แก้ (ทาง B)
  ```

### P0-4 — Bake build anchor ให้ evidence (F10, ตาม D-CEO-2)

- **ไฟล์/ฟังก์ชัน:** `solocorp_app/evidence.py` — `_git_commit` (109-120), `_repo_root` (123-127), `build_bundle` (279), `_manifest_markdown` (336, 395-398) · จุด build: ขั้นตอนสร้าง wheel (`pyproject.toml` build-system / hook หรือสคริปต์ build ที่ CTO ล็อกใน runbook) — สร้าง `solocorp_app/_build_anchor.json` ใน wheel เท่านั้น (committed template ต้องระบุชัดว่าเป็น placeholder สำหรับ dev)
- **งาน:** ลำดับ fallback ใน `_git_commit`: (1) git repo ถ้ามี → (2) `_build_anchor.json` ใน package (`source_commit`, `dirty`, `built_at`) → (3) `"unknown"` · MANIFEST ต้องบอกที่มาของ anchor (repo/baked) · ข้อความจำกัด unsigned (395-398) คงไว้ ห้ามเคลม signature
- **Acceptance:**
  ```bash
  source .venv/bin/activate && export PYTHONPATH=.
  python -m pytest tests/test_evidence_bundle.py --tb=short --no-header -q -p no:cacheprovider
  echo EXIT:$?   # ต้อง 0 — รวมเคสใหม่: ไม่มี .git แต่มี baked anchor → commit != "unknown" และเท่ากับค่าที่ bake
  # + ใน clean-venv rehearsal (§5 ข้อ 7): bundle จาก wheel ล้วนต้องแสดง commit ที่ไม่ใช่ unknown
  ```

### P0-5 — ยืนยัน fail-fast `/responses` + ข้อความข้อจำกัด (F11, ตาม D-CEO-1)

- **ไฟล์/ฟังก์ชัน:** `solocorp_app/provider.py` — `ENDPOINT_SUFFIXES` (61-66), `normalize_base_url` (105-144) · `solocorp_app/llm.py` — `preview_endpoint` (92-113) · หน้า Settings (`templates/provider.html`) ต้องแสดง endpoint ที่จะเรียก (F03, มีแล้ว) และข้อความเมื่อ URL จบด้วย `/responses` ต้องบอกว่าแอปรองรับเฉพาะ `/chat/completions` gateways
- **งาน:** ปรับข้อความ error อย่างเดียวถ้าขาดคำอธิบาย F11 · **ห้าม**เพิ่ม Responses adapter · ห้าม silent fallback ไป `/chat/completions` ของ gateway นั้น
- **Acceptance:**
  ```bash
  source .venv/bin/activate && export PYTHONPATH=.
  python -m pytest tests/test_provider_base_url.py tests/test_provider_http.py tests/test_solocorp_app_provider.py --tb=short --no-header -q -p no:cacheprovider
  echo EXIT:$?   # ต้อง 0 — รวมเคส: base_url ลงท้าย /responses → ProviderError พร้อมข้อความ F11 (เคสนี้ควรมีอยู่แล้วจาก ENDPOINT_SUFFIXES ให้ยืนยันว่าเป็นเคสที่รันจริง)
  ```

### P0-6 — F12: เอกสารข้อจำกัด vendor เดียว (หรือ opt-in test vendor ที่สองถ้า CEO อนุมัติเครดิต)

- **ไฟล์:** Release notes ของ RC + `docs/rung1/OUTSIDER-KIT.md` §ข้อจำกัด · โค้ดทดสอบ opt-in (ถ้าทำ) ไว้หลัง env flag เท่านั้น ไม่รันใน CI เริ่มต้น
- **Acceptance:** Release notes มีประโยค "พิสูจน์กับ provider จริง 1 ราย" ชัดเจน · ถ้ามี vendor ที่สอง: บันทึกหลักฐาน E2E แยกไฟล์ (ไม่มี key) + test opt-in exit 0 เมื่อตั้ง env ครบ / exit ข้ามแบบระบุเหตุเมื่อไม่ตั้ง

### P0-7 — Version bump + wheel + `SHA256SUMS` + GitHub Release (ตาม §3 ขั้น 2-4)

- **ไฟล์:** `pyproject.toml:7` · artifact ใน GitHub Release (ไม่ใช่ใน git)
- **Acceptance:** ดู §3 ขั้น 3-4 — build exit 0, `sha256sum -c` exit 0 โดย Checker ≠ Maker, ชื่อ wheel ตรง version ที่ CEO ยืนยัน (W-2)

### P0-8 — Departments bridge expiry (รอ CEO เคาะทางเลือก §6 ก่อนถึง 2027-01-31)

- **ไฟล์/จุด:** `config/departments.json:175-183` (`bridges[].expires`) · `axis_mcp/departments/department_mcp.py:48` (instructions) · `axis_mcp/module_registry.py:342-361` + `config/module-registry.json:68-88` (description) — **สามจุดนี้ต้องตรงกันเสมอ**
- **Acceptance:** ไม่ว่าจะเลือกทางไหนใน §6: grep สามไฟล์ต้องให้วันหมดอายุ/ข้อความเดียวกัน + `python -m pytest tests/test_module_registry.py --tb=short --no-header -q -p no:cacheprovider` exit 0

### P1 — ข้อความ preset ใน UI (ทำพร้อม P0-2, ไม่แยก PR)

- **ไฟล์:** ไม่แก้ template/JS เพิ่ม — `templates/provider.html:123-131` อ่านจาก `PROVIDER_PRESETS` ผ่าน `app.py:218-220` อยู่แล้ว · งานคือยืนยันใน clean-venv rehearsal ว่า `<option>` ของ MAXPLUS แสดง URL ที่แก้แล้ว (screenshot/DOM dump เป็นหลักฐาน)

---

## 5. เกณฑ์ Clean-Venv Rehearsal (ต้องผ่านทุกข้อก่อนมอบ RC ให้ผู้ใช้ภายนอก)

รันโดยผู้ตรวจที่ไม่ใช่ผู้ build (Maker ≠ Checker) บนเครื่อง/venv ที่ไม่มี checkout ของ repo ปนอยู่:

| # | เกณฑ์ | วิธีตรวจ | Exit/ผลที่คาด |
|:--|:------|:---------|:--------------|
| 1 | โหลดจาก Release จริง + เช็ค hash | `gh release download <tag>` → `sha256sum -c SHA256SUMS` | exit **0**, hash ตรงเอกสาร release |
| 2 | ติดตั้งแบบแยกเดี่ยว | `pipx install ./solocorp-<version>-py3-none-any.whl` (หรือ venv ใหม่ล้วน) | exit **0**, ไม่มี dependency ข้ามไป checkout |
| 3 | เปิดแอปได้โดยไม่มี repo | รัน `solocorp` ในโฟลเดอร์ว่างนอก repo, เปิดหน้าแรก + `/settings` | โหลดได้, ไม่ crash, port เริ่มต้น `8766` ว่างหรือแจ้ง PID ที่ถือ (F04) |
| 4 | Preset ใน UI ถูก | หน้า Settings: เลือก MAXPLUS → base_url เติมเป็น URL ที่ล็อกใน P0-2 · เลือก Custom → ว่างให้พิมพ์ | ตรงค่าที่บันทึกไว้ (แนบหลักฐานหน้าจอ/DOM) |
| 5 | ไม่มีความลับติด wheel | ตรวจใน wheel/ไฟล์ที่ติดตั้ง: ไม่มี `provider.credentials.json`, ไม่มีค่า key จริง (grep เฉพาะชื่อไฟล์/รูปแบบ ไม่เปิดไฟล์ลับของผู้ใช้) | ไม่พบ |
| 6 | Unconfigured เป็นสถานะที่อ่านรู้เรื่อง | ไม่ตั้ง provider → ลอง `solocorp draft …` | จบแบบมีข้อความ unconfigured ชัดเจน ไม่ใช่ traceback/404 ลอย ๆ · exit code บันทึกไว้ตามพฤติกรรมจริง |
| 7 | Evidence anchor จาก wheel | ตั้ง provider ของผู้ตรวจเอง (key ของเขา) → draft 1 งาน → `solocorp evidence` → เปิด `MANIFEST.md` | `commit` != `unknown` และเท่ากับ anchor ใน wheel (P0-4) |
| 8 | Verify bundle + ทดสอบการปลอม | `bash verify.sh` ใน bundle · แก้ไฟล์ 1 byte ในสำเนา → รันซ้ำ | ครั้งแรก exit **0** · หลังแก้ exit **1** (วัด exit ตรง ๆ ห้ามต่อ pipe — F13) |
| 9 | Module เริ่มต้นคาดเดาได้ | หน้า Modules หลังติดตั้งใหม่ | ตรงสัญญาที่เลือกใน P0-3 (ทาง A: เปิดเฉพาะ core, `content-creator` ต้องเปิดเองก่อน draft) |
| 10 | ข้อจำกัดแสดงชัด | ตรวจ Release notes + kit ที่แนบไปกับ RC | มี F11/F12/unsigned/expiry (§6) ครบก่อนผู้ใช้รันงานแรก |

> หมายเหตุ: rehearsal นี้**ไม่ใช่** Rung 1 E1 (มนุษย์ภายนอกชั้น A ผ่าน M1–M6) และไม่ใช่ App D3/D4 — เป็นประตูทางเทคนิคก่อนส่งให้คนนอกเท่านั้น ห้ามอ้างแทนกัน

---

## 6. Departments bridge หมดอายุ 2027-01-31 — ทางเลือก (รอ CEO เคาะ W-4)

Bridge ปัจจุบัน: `departments` MCP เป็น read-only org directory **ไม่ใช่แผนก** (`department_mcp.py:45-54`, `config/departments.json:175-183` ระบุ `expires: 2027-01-31` และ "ห้ามนับเป็นแผนก") · ใน registry ปัจจุบันยัง enabled อยู่บน HEAD (§2.3) ถึงแม้ `DEFAULT_MODULES` จะ disabled — ความไม่ตรงนี้เองก็เป็นส่วนหนึ่งที่ P0-3 ต้องปิด

| ทางเลือก | ทำอะไร | ข้อดี | ข้อเสีย/ความเสี่ยง |
|:---------|:--------|:------|:-------------------|
| **A — ขยายอายุ** | เปลี่ยน `expires` เป็นวันที่ใหม่ (เช่น 2027-06-30) ให้ตรงกัน 3 จุดตาม P0-8 + บันทึก trigger ที่จะทบทวนครั้งต่อไป | RC ใช้ bridge ตรวจ planned departments ต่อเนื่องได้ตลอดช่วง Beta แรก | ยืดหนี้เชิงสถาปัตยกรรม (bridge ค้างเป็น "แผนกปลอม" ในสายตาผู้ใช้) ถ้าไม่มี trigger ทบทวนจริง |
| **B — ปลดออกก่อน RC** | ถอด `departments` ออกจาก seed/registry ที่ส่งใน RC (คงโค้ดไว้ใน repo สำหรับ standalone แต่ไม่เปิดเป็นค่าเริ่มต้น) + เขียนทางเลือกดู org model ในเอกสาร | ตรง ADR-041 มากที่สุด (1 MCP = 1 แผนก) · RC สะอาด | planned departments ไม่มี runtime surface ตอบคำถามสถานะ — ต้องยอมรับว่าเสียฟังก์ชันนี้ใน RC |
| **C — ส่ง RC ตามเดิม + ป้ายหมดอายุ** | ไม่แก้โค้ด คง `expires: 2027-01-31` + Release notes บอกผู้ใช้ว่าหลังวันนั้น bridge จะถูก disable/ทบทวน | ไม่เพิ่มงานก่อน RC | RC มีอายุใช้งานจริงสั้นกว่าวันหมดอายุถ้าแจกหลัง ม.ค. · เสี่ยงผู้ใช้เจอพฤติกรรมเปลี่ยนกลางคันโดยไม่แจ้ง |

**คำแนะนำของ Architect:** ทาง **A** พร้อม trigger ทบทวนลายลักษณ์อักษร (เช่น ทบทวนเมื่อ Closed Beta cohort แรกจบ หรือไม่เกินวันหมดอายุใหม่) — เพราะ P0-3 ทาง A จะตั้งค่าเริ่มต้นเป็น disabled อยู่แล้ว bridge จึงไม่โผล่เป็นค่าเริ่มต้นใน fresh install แต่ผู้ใช้ที่เปิดเองยังใช้ได้พร้อมป้ายวันหมดอายุที่ตรงกัน · ถ้า CEO เลือก B ให้ทำก่อนขั้น build RC (§3 ขั้น 3) ไม่ใช่แก้หลัง release

---

## 7. หลักฐาน targeted tests รอบนี้ (บน tree ปัจจุบัน — ไม่ใช่หลักฐาน RC)

รันสด 2027-01-01 โดยไม่แก้โค้ด (Architect, read-only + test):

```bash
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/test_solocorp_app_runtime.py tests/test_solocorp_app_provider.py \
  tests/test_provider_presets.py tests/test_provider_base_url.py \
  tests/test_solocorp_app_boundary.py tests/test_module_registry.py \
  tests/test_evidence_bundle.py --tb=short --no-header -q -p no:cacheprovider
```

**ผล: `155 passed, 1 warning in 39.33s` — exit code 0** (อ่านจาก `PIPESTATUS[0]` ไม่ใช่ exit ของ `tail` ตามกฎ F13)

ขอบเขตที่ต้องอ่านให้ถูก:

- รันบน **`feat/file-bridge` @ `057ee009` + working tree สกปรก** ไม่ใช่บน RC anchor — ผลนี้บอกได้แค่ว่าชุดทดสอบหลักไม่พังบนโค้ดปัจจุบัน ไม่ได้รับรอง RC (§3 ต้องรันซ้ำใน worktree สะอาด)
- ผ่านทั้งที่ registry drift (§2.3) และ MAXPLUS preset drift (§2.2) มีอยู่จริง → แปลว่า test suite ปัจจุบัน**ยังไม่มีเคสจับสอง drift นี้** (guard ตรวจเฉพาะ `DEFAULT_MODULES`, preset test ไม่เทียบ URL กับแหล่งพิสูจน์ภายนอก) — P0-2/P0-3 จึงต้องเพิ่ม acceptance ตามที่ระบุ ไม่ใช่พึ่งชุดเดิม
- Warning เดียวคือ deprecation ของ `opentelemetry` ใน fastapi telemetry (ไม่เกี่ยวกับงานนี้)

---

## 8. ความเสี่ยงที่ยังเหลือ (หลังทำ P0 ครบก็ยังต้องเขียนใน Release notes)

1. **Anchor/branch risk:** ถ้า W-1 ไม่ถูกเคาะเป็นลายลักษณ์อักษร RC อาจออกบนฐานที่ขาดงาน 53 commits (origin) โดยไม่ตั้งใจ — ป้องกันด้วยขั้นที่ 0 + SHA ที่บันทึกในเอกสาร release
2. **Vendor pool risk:** URL ของ MAXPLUS (`chinese-ai` vs `free-credits-pools`) อาจเปลี่ยน/หมดเครดิตฟรีได้โดยไม่แจ้ง — preset ที่ล็อกวันนี้อาจตายก่อน Beta จบ (F12, vendor เดียว)
3. **Responses-only gateway:** ผู้ใช้บางราย (เช่น Codex-style gateway) จะใช้ RC ไม่ได้เลยจนกว่า CEO จะเปิด adapter ในรอบหลัง Beta (D-CEO-1 รับความเสี่ยงนี้แล้ว)
4. **Unsigned evidence:** bundle ตรวจจับการแก้ไฟล์เดี่ยวได้ แต่ปลอมทั้งชุดอย่างสอดคล้องกันได้ (ยอมรับไว้ที่ `evidence.py:395-398`) — anchor ลดความเสี่ยงแต่ไม่เท่ากับ signature (W-5)
5. **Expiry risk:** departments bridge หมดอายุ 2027-01-31 ระหว่างชีวิตของ RC (§6) — ถ้า CEO ไม่เคาะก่อนถึงวันนั้นเหลือทาง C โดยปริยาย
6. **Fresh-install UX risk:** ถ้าเลือก P0-3 ทาง A ผู้ใช้ใหม่ต้องเปิด `content-creator` เองก่อน draft — kit ไม่เขียนชัด = ติดที่ก้าวแรกของ E1
7. **Dirty-tree contamination:** tree หลักมีไฟล์ข้ามโปรเจกต์ (SOP-08) — RC แยก worktree แล้วจึงรอด แต่ห้ามใครเผลอ build จาก session หลักซ้ำ
8. **Provenance เดิมยังพิสูจน์ไม่ได้:** wheel `v0.1.1-rung1` ใน repo ไม่มีไฟล์จริงให้เช็ค (§2.5) — RC รอบนี้ต้องเกิดจาก Release asset ที่ Checker โหลดเองเท่านั้น

---

## 9. Blocker สรุป (ส่ง CEO)

| Blocker | ต้องใช้ใครตัดสิน/ทำ | ปลดเมื่อ |
|:--------|:-------------------|:---------|
| B-1 Anchor commit (local main แตก origin 53/2) | CEO ล็อก SHA (W-1) หลัง CTO รวม branch | บันทึก `RC_ANCHOR` เป็นลายลักษณ์อักษร |
| B-2 Version ของ RC | CEO (W-2) | ล็อกเลข version + tag scheme |
| B-3 MAXPLUS URL ที่ถูกต้อง | CEO อนุมัติใช้เครดิตทดสอบ (W-3) → CTO ทดสอบ opt-in (P0-2) | URL เดียวที่พิสูจน์แล้วลง preset |
| B-4 Departments expiry | CEO เลือก A/B/C (§6) | ล็อกทางการแก้ 3 จุด (P0-8) ก่อน 2027-01-31 |
| B-5 (ไม่ใช่ blocker ของ RC แต่ห้ามเคลม) | — | ห้ามบอกว่า beta พร้อม / E1 ผ่าน จนกว่า clean-venv rehearsal (§5) + Rung 1 E1 จะผ่านด้วยหลักฐานของตัวเอง |

**สถานะจบงานของ Architect รอบนี้:** เอกสารนี้อยู่บนดิสก์ที่ `docs/rung1/2027-RC-FREEZE-CHECKLIST.md` (สร้างใหม่ ไม่ทับไฟล์เดิม) · ไม่มีการแก้โค้ด, ไม่มีการ build, ไม่มีการ release, ไม่มีการ commit — พร้อมส่ง CTO รับงาน P0-1…P0-8 ทันทีแบบไม่ต้องตีความใหม่เมื่อ CEO เคาะ W-1…W-4

---
---

## 10. R4 Addendum — อัปเดตติ๊กหลัง Release จริง (2027-01-01, Product Head)

> Addendum นี้ไม่แก้เนื้อหา §0–§9 ด้านบน (บันทึกสถานะก่อน build ของ Architect) — อัปเดตเฉพาะรายการที่พิสูจน์ได้แล้วจาก GitHub Release จริงและรายงาน QA รอบ Release (`docs/rung1/2027-QA-RC-VERIFICATION-REPORT.md` §5/§7/§9) · ข้อที่ยังไม่มีหลักฐานของตัวเองให้คง ☐ ไว้ ห้ามติ๊กตาม

| รายการ | ติ๊ก R4 | หลักฐาน |
|:--|:--|:--|
| GitHub pre-release `v0.2.0-rc.1` มีจริง + assets (`solocorp-0.2.0rc1-py3-none-any.whl`, `SHA256SUMS`) | ✅ | `gh release view v0.2.0-rc.1` → exit 0, `prerelease=true`, assets 2 รายการตรงชื่อ (ตรวจซ้ำรอบ R4) · QA §5 โหลดเองด้วย `gh release download` exit 0 |
| Tag `v0.2.0-rc.1` → commit `c9a9e123…` | ✅ | QA §5: `targetCommitish` และ `ls-remote` ชี้ `c9a9e123` ทั้งคู่ |
| sha256 wheel `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` ตรง `SHA256SUMS` บน Release | ✅ | QA §5 คำนวณเอง + `sha256sum -c` exit 0 |
| QA §5.1 โหลดจาก Release + clean-venv rehearsal (§5 ข้อ 1–9) บน asset จริง | ✅ | QA report §5/§7/§9 verdict PASS — เป็นประตูเทคนิคก่อนส่งคนนอก ไม่ใช่ E1/D3/D4 |
| ข้อจำกัดใน release notes (§5 ข้อ 10 ฝั่ง notes) | ✅ | QA §7: §5-10 ผ่านเฉพาะ release notes |
| Kit (`OUTSIDER-KIT.md`) sync เป็น RC + ข้อจำกัดครบ (§5 ข้อ 10 ฝั่ง kit) | ☐ รอ QA recheck รอบสุดท้าย | รอบ R4 sync แล้ว และรอบแก้ K-1..K-5 ตาม QA §10 Recheck ได้แก้ kit แล้ว — ยังไม่ติ๊ก ✅ จนกว่า QA จะตรวจซ้ำ kit ฉบับแก้แล้วผ่าน |

**ยังไม่ติ๊ก (ไม่มีหลักฐานของตัวเอง ณ R4):** ☐ Rung 1 E1 (มนุษย์ชั้น A M1–M6) · ☐ Phase 5 E1 · ☐ Independent App D3 รวม · ☐ App D4 · ☐ W-4 departments expiry decision (หมดอายุ 2027-01-31 — คงเป็นข้อจำกัดใน kit) · ☐ W-5 signing (evidence ยัง unsigned) · ☐ F12 vendor ที่สอง (vendor เดียวคงไว้) · ☐ QA recheck รอบสุดท้ายหลังแก้ K-1..K-5 (kit ฉบับ R4)

---
*Architect Head (`@architect-songsak`) · 2027-01-01 · Phase 0 RC Freeze — ตัวเลขทุกตัวใน §2 มาจากคำสั่งที่รันสดตามที่ระบุ ไม่มีการแต่งเติม และเอกสารนี้ไม่ประกาศ beta/E1/D3/D4 ผ่าน*
*R4 addendum (Product Head · 2027-01-01): ติ๊กเฉพาะรายการใน §10 ที่พิสูจน์จาก Release จริง/QA §5.1 แล้ว — ไม่ประกาศ E1/D3/D4 ผ่าน และไม่ได้แก้โค้ด/wheel หรือ commit*

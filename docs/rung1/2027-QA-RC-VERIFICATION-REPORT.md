# 2027 QA RC Verification Report — Checker Report for RC Candidate 0.2.0-rc.1

> **วันที่ตรวจ:** 2027-01-01 · **ผู้ตรวจ (Checker):** QA Head (`@qa`) — รันเองทั้งหมด ไม่เชื่อตัวเลขของ Maker
> **Maker:** Engineering (`@engineering-changful`) · **Candidate:** commit `c9a9e123635a503e67393d9e4e56e1e1413a4a5e` บน `feat/2027-rc-freeze` (base `origin/main` `5d3a82de`)
> **Wheel ที่ตรวจ (handed-off):** `/tmp/opencode/rc-dist-2027b/solocorp-0.2.0rc1-py3-none-any.whl` — **ไม่ rebuild** (anchor มี `built_at` ทำให้ rebuild ได้ sha ต่าง; QA เทียบ field ของ anchor จากไฟล์ handed-off โดยตรง)
> **โปรโตคอลอ้างอิง:** `docs/rung1/2027-QA-REHEARSAL-AND-D3-PROTOCOL.md` §1/§4/§5 และ freeze checklist §5
> **ข้อจำกัดรอบนี้:** ไม่เปิด/ไม่ใช้ secret จริง, ไม่มี live paid call, ไม่แก้โค้ดใด ๆ, repo หลัก `/data/projects/Lab-solocorp-os2.4` (tree สกปรก `feat/file-bridge` @ `057ee009`) ไม่ถูกแตะเนื้อหา (มี incident ไฟล์หลงชั่วคราว ดู §4.0)
> **สถานะรวมของเอกสาร (อัปเดตรอบ Release 2027-01-01):** รายงานจากผู้ตรวจ ≠ การประกาศ release ด้วยตัวเอง — Engineering เผยแพร่ pre-release `v0.2.0-rc.1` แล้ว (Owner อนุมัติ) และ QA ปิดขั้น §5.1 ด้วยการโหลด asset จาก Release เองในโฟลเดอร์/venv ของ QA แล้ว (**PASS**, ดู §5 และ §9) · ขั้นนี้เคยเป็น `NOT PASSED — ยังทำไม่ได้` ในรอบ handed-off; ประวัติการเปลี่ยน verdict อยู่ใน §5/§9 ไม่ลบออก

---

## 0. Point — Verdict รวม

| ประตู | Verdict ของ QA |
|:------|:---------------|
| โค้ด + targeted tests บน candidate (QA รันเอง) | **PASS** — 208 passed, exit 0 (ตรงตัวเลข Maker) + registry guard พิสูจน์ด้วยการ mutate |
| Wheel handed-off (sha/anchor/version/no-secret) | **PASS** — `sha256sum -c` exit 0, anchor ตรง `c9a9e123` / `dirty=false` / `0.2.0-rc.1` |
| Clean-venv rehearsal บน handed-off wheel (§1 ขั้น 2–12 ยกเว้นขั้น Release) | **PASS** — health 200, preset `chinese-ai/v1`, fresh modules ตรง DEFAULT, draft/evidence/verify/tamper ครบ exit ถูกต้อง |
| ขั้น §5.1 โหลดจาก GitHub Release + เช็ก sha บน asset จริง | **PASS (รอบ Release)** — QA โหลด `v0.2.0-rc.1` ลงโฟลเดอร์ของ QA เอง (`/tmp/opencode/rc-qa-release-2027`, ไม่ใช้โฟลเดอร์ของ Engineering) `sha256sum -c` exit **0**, `isPrerelease=true`, tag ชี้ `c9a9e123` ทั้ง `targetCommitish` และ `ls-remote` (ดู §5/§9) |
| เอกสาร release notes + kit ข้อ 10 (F10) | **release notes ผ่าน / kit ใน repo ยัง outdated** — release notes บน Release ระบุ baked anchor, unsigned, F11, F12, fresh-module ครบถูกต้อง; แต่ `OUTSIDER-KIT.md:277` ใน commit `c9a9e123` ยังเขียน `commit: unknown … ยังไม่แก้` — ต้องแก้ฉบับ kit ที่จะส่งคนชั้น A (แก้เอกสารอย่างเดียวไม่กระทบ wheel sha เพราะ kit ไม่อยู่ใน wheel) |
| พร้อมส่ง kit ให้คนชั้น A หรือไม่ | **พร้อมทางเทคนิคหลังปิดเงื่อนไขเอกสาร/กระบวนการ:** (1) ใช้ kit ฉบับแก้ F10 แล้ว (หรือแนบ release notes เป็นเอกสารข้อจำกัดทางการ) , (2) Owner/CEO consent ให้จัดรอบ E1 กับคนชั้น A ตาม protocol (§3 ของ protocol: checker ≠ ผู้สอน, CEO ตรวจ D1–D6), (3) ตัดสิน W-4 เรื่อง departments expiry ก่อน 2027-01-31 หรือสื่อสารตามที่ release notes ประกาศไว้แล้ว (bridge ปิดเป็นค่าเริ่มต้น ไม่บล็อกการรันครั้งแรก) · การส่ง kit = เริ่ม E1 ไม่ใช่ E1 ผ่าน · PR #267 ยังเปิดไม่ merge ไม่กระทบ asset ที่ tag ชี้แล้ว |

---

## 1. ต้นทาง candidate — branch / commit / porcelain (งานข้อ 1)

ตรวจจาก worktree ของ Engineering `/tmp/opencode/solocorp-rc-2027` (ยังมีอยู่ ไม่หาย จึงไม่ต้องสร้างแทนเพื่อเป็นต้นทางอ้างอิง) และ QA สร้าง worktree แยกของตัวเองแบบ detached เพื่อรันเทสต์/mutate โดยไม่แตะของ Maker:

| รายการ | ผลที่ QA รันเอง | Exit |
|:-------|:----------------|------|
| Eng worktree HEAD / branch | `c9a9e123635a503e67393d9e4e56e1e1413a4a5e` / `feat/2027-rc-freeze` · log: `feat(rc): freeze 0.2.0-rc.1 — build anchor, registry guard, F11 fail-fast` (2027-01-01) | 0 |
| Eng worktree porcelain | **0 บรรทัด** (สะอาด) | — |
| เทียบ `origin/main` | `origin/main` = `5d3a82dedd2dcb59a73c05848eaaf3394fb1a770`, `merge-base` = ตัวเดียวกันเป๊ะ, `rev-list --left-right --count HEAD...origin/main` → `1  0` (ahead 1 / behind 0) | 0 |
| QA worktree | `git worktree add --detach /tmp/opencode/solocorp-rc-qa-2027 c9a9e123…` → exit 0, HEAD ตรง candidate, porcelain 0 ก่อนและหลังตรวจทุกขั้น | 0 |
| Version ในโค้ด candidate | `pyproject.toml` ใช้ `version = {attr = "solocorp_app.APP_VERSION"}` และ `APP_VERSION = "0.2.0-rc.1"` (`solocorp_app/__init__.py:19`) — เลข `0.1.1` ของ tree หลักไม่เกี่ยว | — |
| Repo หลัก (ผู้ส่องเทียบ) | ยังอยู่ `feat/file-bridge` @ `057ee009…`, dirty เดิมไม่เปลี่ยนเนื้อหา tracked ใด ๆ จากรอบนี้ (ดู incident §4.0) | — |

สรุปขั้น 1: **PASS** — candidate คือ commit เดียวบนฐาน `origin/main` ตามที่อ้าง ไม่ปน tree สกปรกของ session หลัก

---

## 2. Targeted suite — QA รันเองใน venv สะอาด (งานข้อ 2)

วิธีรันของ QA (ไม่ใช่คำสั่งของ Maker):

```bash
python3 -m venv /tmp/opencode/rc-qa-venv-2027
/tmp/opencode/rc-qa-venv-2027/bin/pip install /tmp/opencode/rc-dist-2027b/solocorp-0.2.0rc1-py3-none-any.whl pytest pytest-cov
cd /tmp/opencode/rc-qa-run-2027   # โฟลเดอร์ว่างนอก repo, PYTHONPATH ชี้ QA worktree เท่านั้น
PYTHONPATH=/tmp/opencode/solocorp-rc-qa-2027 /tmp/opencode/rc-qa-venv-2027/bin/python -m pytest \
  tests/test_solocorp_app_runtime.py tests/test_solocorp_app_provider.py \
  tests/test_provider_presets.py tests/test_provider_base_url.py \
  tests/test_provider_http.py tests/test_solocorp_app_boundary.py \
  tests/test_module_registry.py tests/test_module_registry_schema.py \
  tests/test_evidence_bundle.py tests/test_packaging.py \
  --tb=short --no-header -q -p no:cacheprovider
```

| รายการ | ผลของ QA เอง | Exit |
|:-------|:--------------|:-----|
| Collect | **208 tests collected** (ตรงตัวเลขที่ Engineering รายงานก่อนรัน) | 0 |
| รันเต็มชุด 10 ไฟล์ | **208 passed, 2 warnings in 49.02s** — warnings คือ `asyncio_mode` unknown option + opentelemetry deprecation (ไม่เกี่ยวกับ RC) | **0** |

⚠️ กับดักที่ QA เจอและหลีกเลี่ยง: รัน venv จากโฟลเดอร์ repo หลักทำให้ Python import `solocorp_app 0.1.1` จาก tree สกปรกแทน wheel (`__file__` ชี้เข้า repo) — QA ย้ายไปโฟลเดอร์ว่างและยืนยัน `APP_VERSION=0.2.0-rc.1` ทั้งแบบ installed-only (ชี้ `site-packages`) และแบบ `PYTHONPATH=QA worktree` ก่อนรันเทสต์ทุกครั้ง หมายเลข 208 นี้จึงวัด candidate จริง ไม่ใช่โค้ดเก่า

### 2.1 Registry guard mutation proof (รันใน QA worktree)

```bash
# ชั่วคราว: กลับสถานะ content-creator disabled -> enabled ใน config/module-registry.json
PYTHONPATH=/tmp/opencode/solocorp-rc-qa-2027 /tmp/opencode/rc-qa-venv-2027/bin/python -m pytest \
  tests/test_module_registry.py --tb=line --no-header -q -p no:cacheprovider
# ผล: EXIT 1 — FAILED test_tracked_registry_matches_default_modules (1 failed, 14 passed)
# คืนไฟล์สำรอง -> porcelain ว่าง, git diff ว่าง, EXIT_DIFF:0
```

สรุป: **PASS** — guard ทาง A (tracked seed = `DEFAULT_MODULES`) จับ drift ได้จริง ไม่ใช่เทสต์ที่เขียนไว้เฉย ๆ โดยไม่เคยล้ม

---

## 3. Wheel handed-off — sha / anchor / version / secret (งานข้อ 3)

| รายการตรวจ (QA รันเองบนไฟล์จริงใน `/tmp/opencode/rc-dist-2027b`) | ผล | Exit |
|:------------------------------------------------------------------|-----|:-----|
| `sha256sum *.whl` เทียบ `SHA256SUMS` ที่ส่งมา | คำนวณเองได้ `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` ตรงบรรทัดในไฟล์ เป๊ะทุกตัวอักษร | 0 |
| `sha256sum -c SHA256SUMS` | `solocorp-0.2.0rc1-py3-none-any.whl: OK` (sha ของไฟล์ `SHA256SUMS` เอง: `e3e4533b…040`) | **0** |
| `_build_anchor.json` ใน wheel (`unzip -p`) | `source_commit=c9a9e123635a503e67393d9e4e56e1e1413a4a5e`, `dirty=false`, `version=0.2.0-rc.1`, `placeholder=false`, `built_at=2027-01-01T07:10:58+00:00` — ตรง HEAD ของ worktree ต้นทางทุก field ยกเว้นเวลา build ซึ่ง QA ไม่ rebuild มาเทียบ sha (ตามคำเตือน built_at) | 0 |
| METADATA ใน wheel | `Name: solocorp`, `Version: 0.2.0rc1` (PEP440 normalize จาก `0.2.0-rc.1` — ชื่อไฟล์ `solocorp-0.2.0rc1-py3-none-any.whl` ถูกต้องตาม normalize ไม่ใช่เลขผิด) | — |
| credential ใน wheel | grep ชื่อไฟล์ `provider.credentials.json` / `.env` → **ไม่พบ** (exit 1 ของ grep = ไม่เจอ) · หมายเหตุ: เจอไฟล์โค้ด `solocorp_secrets.py` ในการ grep คำกว้าง — เป็นโมดูลโค้ดของแอป ไม่ใช่ไฟล์ credential/ค่า key จึงไม่นับเป็น secret รั่ว | 1 (ถูกต้อง) |
| anchor ที่ commit ไว้ใน repo | `solocorp_app/_build_anchor.json` ใน candidate เป็น placeholder (`source_commit=unknown, placeholder=true`) — ถูกต้องตามดีไซน์: setup.py เติมค่าจริงตอน build, ค่าจริงอยู่ใน wheel ตามแถวบน | — |

สรุปขั้น 3: **PASS** ทุก field

---

## 4. Clean install rehearsal บน wheel — ใน venv ของ QA โฟลเดอร์ว่าง (งานข้อ 4)

เงื่อนไขวิธีที่ทำให้ผลนี้มีความหมาย (บันทึกชัดเพราะเป็นจุดที่ rehearsal บนเครื่องทีมพลาดง่าย):

- ติดตั้ง wheel เข้า `/tmp/opencode/rc-qa-venv-2027` ของ QA เอง (exit install 0) และรันจากโฟลเดอร์ว่าง `/tmp/opencode/rc-qa-run-2027/fresh-out` โดย `unset PYTHONPATH`
- แยก state ด้วย `SOLOCORP_DATA_DIR=/tmp/opencode/rc-qa-run-2027/data-fresh1` (โฟลเดอร์ว่างใหม่) — เพราะ wheel แบบ installed ใช้ `~/.local/share/solocorp` ซึ่งบนเครื่องนี้มี state เก่าของผู้ใช้อยู่แล้ว (รอบแรกที่ QA ไม่ได้แยก QA ได้ `provider_state=configured, modules 12 enabled` ซึ่งเป็น state เครื่อง ไม่ใช่ fresh install) · ผู้ใช้ใหม่บนเครื่องสะอาดไม่มี state เก่า จึงเทียบเท่าการตั้ง data dir ว่างนี้ และต้องบอกไว้ในรายงานว่า**ไม่ได้**แก้โค้ดเพื่อบังคับ fresh

### 4.0 Incident ในรอบตรวจ (โปร่งใส — แก้แล้ว ไม่กระทบ verdict)

1. Port `8766` บนเครื่องนี้ถูกถือโดยเซิร์ฟเวอร์เก่า `0.1.1` (PID 1233) อยู่ก่อน — RC ที่ QA เปิดปฏิเสธ bind พร้อมข้อความบอก PID ที่ถือ (guard F04 ทำงานถูกต้อง), curl รอบแรกจึงได้คำตอบของตัวเก่า (`app_version 0.1.1`) ซึ่ง QA **ทิ้งผลชุดนั้น** และรัน RC บน port ว่าง `18767` แทน ไม่ได้ฆ่า process ของผู้ใช้
2. คำสั่ง background ครั้งแรกเขียน `settings.html/modules.html/home.html` หล่นไป root ของ repo หลัก (untracked 3 ไฟล์ที่ QA สร้างเอง) — QA ลบออกทันทีและยืนยันด้วย `git status` เฉพาะชื่อเหล่านั้นว่าว่างแล้ว; ไม่มี tracked file ใดถูกแตะ

### 4.1 ผลทีละขั้น

| ขั้น | สิ่งที่ QA ทำ | ผลจริง + exit |
|:----|:--------------|:--------------|
| Health | เปิด `solocorp --port 18767` ในโฟลเดอร์ว่าง (data dir ว่าง) → `GET /healthz` | **HTTP 200**, body: `app_version=0.2.0-rc.1`, `provider_state=unconfigured`, `registry_valid=true`, modules `total=13 enabled=3 disabled=10` |
| Preset MAXPLUS | `GET /settings/provider` (หน้า provider จริง; `/settings` เฉย ๆ เป็นหน้าภาษา ไม่มี preset) | **200** · `data-base-url` ที่โผล่: `https://api.maxplus-ai.cc/chinese-ai/v1` (1 ครั้ง), OpenAI, OpenRouter และ `""` (Custom ว่าง) · `free-credits-pools` **0 ครั้ง** — ตรงหลักฐาน E2E ในคอมเมนต์ `provider.py:73-79` ที่ระบุ pool นั้นไม่เคยพิสูจน์จึงเจตนาไม่ใช้เป็น preset |
| Fresh modules = DEFAULT | อ่าน `data-fresh1/config/module-registry.json` ที่แอป seed เอง + หน้า `/modules` | enabled เฉพาะ core 3 (`solocorp`, `central-bus`, `cto`) · `content-creator=disabled`, `departments=disabled`, ที่เหลือ disabled — ตรง `CORE_MODULE_IDS`/`DEFAULT_MODULES` ทาง A ทุกตัว |
| Unconfigured/disabled draft | `solocorp draft --title qa-rehearsal …` ขณะ content-creator ยัง disabled และ provider ยังไม่ตั้ง | **exit 1**, stderr: `content-creator is disabled … hint: run solocorp, open Modules, enable content-creator, then run draft again` · traceback count = **0** ทั้ง stdout/stderr |
| Enable เอง (ทาง UI) | `POST /modules/content-creator/toggle` พร้อม cookie + `csrf_token` ที่หน้า Modules ออกให้ (curl รอบแรกไม่มี token ได้ 403 `CSRF token missing` — พฤติกรรมถูกต้อง แล้วทำซ้ำตามฟอร์มจริง) | **HTTP 303** (redirect), registry กลับเป็น `content-creator=enabled` |
| Draft หลัง enable (ไม่ยิง live) | `solocorp draft …` เดิมซ้ำ ใน venv เดียวกัน | **exit 0**, `status=completed`, `task_id=task-b7aaa83552c5`, ไฟล์ `qa-rehearsal_20270101T071711072538Z.md` (2232 bytes) sha256 `df02949f…9c3` — provider state ในผลลัพธ์เป็น `unconfigured` (งาน draft โลคอล ไม่ได้เรียกโมเดล/ไม่มี paid call) |
| Evidence anchor | `solocorp evidence --task task-b7aaa83552c5 --out ./my-evidence-qa` | **exit 0**, summary `commit=c9a9e123…`, `commit_source=baked` (ไม่ใช่ `unknown`) · `MANIFEST.md:8-9` แสดงคู่เดียวกัน |
| Verify สะอาด | `bash my-evidence-qa/verify.sh` | **exit 0** — ทุกไฟล์ `OK`, `OK: bundle intact` |
| Tamper 1 byte | คัดลอก bundle ไปโฟลเดอร์ใหม่ พลิก byte แรกของ artifact แล้ว `verify.sh` บนสำเนา | **exit 1** — `artifact/…md: FAILED`, `1 computed checksum did NOT match` |

สรุปขั้น 4: **PASS** ทุกขั้นย่อยภายใต้เงื่อนไขวิธีในหัวข้อ 4 (data dir ว่างแยก state, port ว่างแทน 8766 ที่เครื่องนี้ถูกถือ)

---

## 5. ขั้น §5.1 โหลดจาก GitHub Release — อัปเดตรอบ Release (เดิมงานข้อ 5)

> ประวัติ: รอบ handed-off ขั้นนี้เป็น `NOT PASSED — ยังทำไม่ได้` เพราะไม่มี release · Owner อนุมัติและ Engineering เผยแพร่ pre-release แล้ว QA จึงรันปิดขั้นนี้เองทั้งหมดในรอบที่สองด้านล่าง — verdict ปัจจุบันแทนที่ verdict เดิม ส่วนนี้เก็บทั้งสองชั้นเวลาไว้เพื่อความโปร่งใส

**Verdict ปัจจุบัน: PASS** — QA โหลดและตรวจ asset จาก Release จริงด้วยโฟลเดอร์/venv ของ QA เอง (`/tmp/opencode/rc-qa-release-2027`, `/tmp/opencode/rc-qa-release-venv-2027`) โดย**ไม่ใช้** `/tmp/opencode/rc-release-verify-2027` หรือไฟล์ที่ Engineering ดาวน์โหลดไว้เป็นหลักฐานเลย

| ขั้น (QA รันเองรอบ Release) | คำสั่ง | ผลจริง + exit |
|:-----------------------------|--------|---------------|
| โหลดจาก Release | `gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework --dir /tmp/opencode/rc-qa-release-2027/assets` | exit **0** · ได้ `solocorp-0.2.0rc1-py3-none-any.whl` (521659 bytes) + `SHA256SUMS` (101 bytes) |
| เช็ก sha ที่ QA คำนวณเอง | `sha256sum solocorp-0.2.0rc1-py3-none-any.whl` | `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` — ตรงบรรทัดใน `SHA256SUMS` ของ Release และตรง wheel handed-off ที่ตรวจใน §3 ทุกตัวอักษร (asset เป็นไฟล์เดียวกันทั้ง byte) |
| `sha256sum -c` | `sha256sum -c SHA256SUMS` ในโฟลเดอร์ asset ของ QA | `solocorp-0.2.0rc1-py3-none-any.whl: OK` · exit **0** · sha ของไฟล์ `SHA256SUMS` เอง `e3e4533b…040` (ตรงรอบ handed-off) |
| anchor ใน Release wheel | `unzip -p *.whl solocorp_app/_build_anchor.json` | `source_commit=c9a9e123…`, `dirty=false`, `version=0.2.0-rc.1`, `placeholder=false` — ตรง §3 |
| Release metadata | `gh release view v0.2.0-rc.1 --json isPrerelease,targetCommitish,assets` | exit **0** · `isPrerelease=true`, `targetCommitish=c9a9e123635a503e67393d9e4e56e1e1413a4a5e`, `publishedAt=2027-01-01T07:35:29Z`, assets 2 รายการสถานะ `uploaded` (wheel 521659B + SHA256SUMS 101B) |
| Tag บน origin | `git ls-remote origin refs/tags/v0.2.0-rc.1` | exit **0** · `c9a9e123635a503e67393d9e4e56e1e1413a4a5e refs/tags/v0.2.0-rc.1` (lightweight tag ชี้ commit ตรง ๆ จึงไม่มีแถว `^{}` peeled) — ตรง `targetCommitish` และตรง candidate ที่ตรวจมาตลอด |

**Clean-venv rehearsal ซ้ำบน Release wheel (venv ใหม่ของ QA `/tmp/opencode/rc-qa-release-venv-2027`, data dir ว่างใหม่, port ว่าง 18768, ไม่มี live/secret):**

| ขั้น | ผล + exit ของ QA รอบ Release |
|:----|:------------------------------|
| import จาก site-packages (cwd นอก repo, ไม่มี PYTHONPATH) | `APP_VERSION=0.2.0-rc.1` ชี้ `rc-qa-release-venv-2027/.../site-packages` · exit 0 |
| health | `GET /healthz` **200**: `0.2.0-rc.1`, `unconfigured`, modules 13/total, enabled 3, disabled 10 |
| preset | `/settings/provider` 200: `chinese-ai/v1` ×1, `free-credits-pools` ×0, Custom `data-base-url=""` |
| fresh modules | core 3 enabled เท่านั้น; `content-creator`/`departments` disabled (อ่านจาก registry ที่แอป seed ใน data dir ว่าง) |
| draft ก่อน enable | **exit 1**, hint ให้เปิด content-creator, traceback 0 |
| enable เองทาง UI toggle (CSRF) | HTTP **303**, registry → `enabled` |
| draft หลัง enable | **exit 0**, `task-1adff3b9551b`, ไฟล์ 2246B sha `5c1bcd61…73d`, provider `unconfigured` (ไม่มี live call) |
| evidence (ไม่มี `.git`) | **exit 0**, `commit=c9a9e123…`, `commit_source=baked` ทั้ง summary และ `MANIFEST.md:8-9` |
| verify / tamper | สะอาด **exit 0** (`bundle intact`) · สำเนาพลิก 1 byte **exit 1** (`FAILED`) |

สรุป §5.1: **PASS ครบทุกขั้นย่อย** — Clean-Venv Rehearsal บน asset จริงของ Release จึงเซ็นผ่านได้ในขอบเขตประตูนี้ (rehearsal ≠ E1 ≠ D3/D4 ดู §9)

---

## 6. ตาราง H-1…H-12 (สูตร handoff ใน protocol §4)

| H | รายการ | Verdict | หลักฐานของ QA (อ้าง §) |
|:--|:-------|:--------|:--------------------------|
| H-1 | ล็อก anchor + base | **ผ่าน** | HEAD `c9a9e123`, merge-base = `origin/main` เป๊ะ, ahead/behind `1/0` exit 0 (§1) — หมายเหตุเชิงกระบวนการ: คำตัดสิน W-1/W-2 เป็นเอกสารของ CEO ไม่ได้อยู่ใน repo ให้ QA อ่านซ้ำในรอบนี้ QA ยืนยันตัวเลข git ไม่ยืนยันลายเซ็นอนุมัติ |
| H-2 | Worktree สะอาดตอน build | **ผ่าน** | Eng porcelain 0, QA detached 0 (§1) |
| H-3 | Wheel + SHA256SUMS บน Release | **ผ่าน (รอบ Release)** | QA โหลดจาก Release เอง: `sha256sum -c` exit 0, sha `8a30b965…`, `isPrerelease=true`, tag→`c9a9e123` (§5) |
| H-4 | Build anchor + build exit | **ผ่าน** | anchor fields ตรงทุกตัวจากใน wheel; Maker รายงาน build exit QA ไม่ได้เห็น log build โดยตรงแต่พิสูจน์ผลลัพธ์ใน wheel แทน (§3) |
| H-5 | P0-2 MAXPLUS preset | **ผ่าน (preset/UI)** | settings/provider แสดง `chinese-ai/v1`, free-credits 0 ครั้ง (§4.1); เลข vendor live E2E เดิมอ้างในคอมเมนต์โค้ด ไม่ได้รัน live ใหม่รอบนี้โดยเจตนา |
| H-6 | P0-3 registry drift = 0 | **ผ่าน** | mutate→exit 1→คืนไฟล์→porcelain ว่าง (§2.1) + fresh modules ตรง DEFAULT (§4.1) |
| H-7 | P0-4 evidence ไม่มี `.git` | **ผ่าน** | `commit_source=baked`, commit = anchor ทั้ง summary และ MANIFEST (§4.1) |
| H-8 | P0-5 `/responses` fail-fast F11 | **ผ่าน** | ชุด targeted ผ่าน + QA รันเฉพาะ `test_responses_base_url_fails_fast_with_f11_message` (รวม tracked_registry/departments ในคำสั่งเดียว: **3 passed, exit 0**) |
| H-9 | เทสต์บน worktree RC สะอาด | **ผ่าน** | QA รันเอง 208 passed exit 0 บน QA detached worktree + venv ของ QA (§2) |
| H-10 | P0-8 departments expiry 3 จุด | **ผ่านเชิงความตรงกัน** | ทั้ง 3 จุดแสดง `2027-01-31` ตรงกัน (`config/departments.json:179`, `module_registry.py:357`, `department_mcp.py:48`) — แต่**คำตัดสิน W-4 (A/B/C) ยังไม่ปรากฏ**ใน candidate: อายุหมดใน 30 วันนับจากวันตรวจ CEO ต้องเคาะก่อนหรือพร้อม release |
| H-11 | Release notes + kit | **ผ่านเฉพาะ release notes / kit ใน repo ยังต้องแก้** | release notes บน Release (`gh release view --json body` exit 0) ถูกต้องครบ: วิธีเช็ก sha, BYO key/no cloud, provider เดียว `chinese-ai/v1`, F11, fresh modules ต้องเปิด content-creator เอง, baked anchor + unsigned, departments expiry 2027-01-31, built_at ทำให้ rebuild sha ต่าง · แต่ไฟล์ `OUTSIDER-KIT.md:277` ใน commit ยังบอก F10 `commit: unknown … ยังไม่แก้` — ฉบับ kit ที่ส่งคนชั้น A ต้องแก้บรรทัดนี้ (แก้เอกสารไม่กระทบ wheel เพราะ kit ไม่ได้อยู่ใน wheel) |
| H-12 | ตาราง D3 ของ Maker | **ทดแทนบางส่วนด้วยรายงานนี้** | Maker ไม่ได้แนบตาราง D3 แยกในชุด handed-off ที่ QA เห็น; §7 ของรายงานนี้กรอกเฉพาะแถวที่ QA ตรวจเองแล้ว ที่เหลือคง `NOT TESTED` |

## 7. ตาราง §5 checklist (ทีละข้อ) + D3 rows ที่ตรวจได้

| ข้อ §5 / D3 | Verdict | หมายเหตุ |
|:------------|:--------|:---------|
| §5-1 / D3-01 โหลด Release + hash | **ผ่าน** | QA โหลดเองรอบ Release: exit 0, sha `8a30b965…`, prerelease=true, tag=`c9a9e123` (§5/§9) |
| §5-2 / D3-03 ติดตั้งแยกเดี่ยว | **ผ่าน** | venv QA ใหม่ exit 0, import จาก site-packages ยืนยันแยกจาก checkout (§4) |
| §5-3 / D3-04 เปิดแอปนอก repo | **ผ่าน*** | บน port ว่าง 18767 เพราะ 8766 ถูกตัวเก่าถือบนเครื่องนี้; guard บอก PID ถูกต้อง ไม่ใช่ defect ของ RC (§4.0) |
| §5-4 / D3-05+D3-06 preset | **ผ่าน** | MAXPLUS=chinese-ai, Custom=`""` (§4.1) |
| §5-5 / D3-07 ไม่มี secret | **ผ่าน** | ไม่พบไฟล์ credential ใน wheel (§3) |
| §5-6 / D3-08 unconfigured draft | **ผ่าน** | exit 1 + hint ชัด ไม่มี traceback (§4.1) |
| §5-7 / D3-16 anchor ไม่มี `.git` | **ผ่าน** | baked = `c9a9e123` (§4.1) |
| §5-8 / D3-17+D3-18 verify/tamper | **ผ่าน** | exit 0 / 1 บนสำเนา (§4.1) |
| §5-9 / D3-09+D3-10 modules fresh/enable-draft | **ผ่าน** | core 3 เท่านั้นตอน fresh; toggle ผ่าน UI จริง (มี CSRF) แล้ว draft exit 0 (§4.1) |
| §5-10 / D3-20 ข้อจำกัดใน notes/kit | **ผ่านเฉพาะ release notes** | release notes ครบและตรงพฤติกรรมจริง; ไฟล์ kit ใน repo ยังมีบรรทัด F10 outdated (§6 H-11) — เป็นเงื่อนไขก่อนส่ง kit ไม่ใช่ defect ของ wheel |
| D3-02 tamper sha ของ wheel | **NOT TESTED** | รอบนี้ QA พิสูจน์ tamper ฝั่ง evidence bundle แล้ว แต่ไม่ได้พลิก byte ของสำเนา wheel เพื่อเช็ก `sha256sum -c` exit 1 — ไม่เติมผลเอง |
| D3-11 `/responses` UI save จริง | **ผ่านระดับเทสต์** | พิสูจน์ด้วยเทสต์เฉพาะทาง exit 0 (§6 H-8) ไม่ใช่การกรอกฟอร์ม settings จริงรอบนี้ |
| D3-12 provider เดียวไม่มี fallback (live) | **NOT TESTED** | รอบนี้ไม่มี provider key/live call โดยเจตนา ตามข้อห้ามของโจทย์ |
| D3-13 tracked task E2E | **ผ่านเฉพาะ CLI path** | `task-b7aaa83552c5` completed + artifact จริงผ่าน CLI (path เดียวกับที่แอปใช้ตาม docstring ของ cli.py); เส้นกดแชตใน UI ไม่ได้กดรอบนี้ |
| D3-14 enable/disable/health ทุก module | **NOT TESTED (บางส่วน)** | พิสูจน์ toggle ของ content-creator 1 ตัว + healthz; ไม่ได้สลับทุก module/connect/disconnect ครบ |
| D3-15 unavailable เมื่อ disable | **NOT TESTED** | อาการ disabled เห็นผ่าน draft hint แล้ว แต่หน้า Modules สถานะ unavailable แยกต่างหากยังไม่ได้เก็บหลักฐานหน้านี้รอบนี้ |
| D3-19 expiry 3 จุดตรงกัน | **ผ่านเชิงความตรงกัน** | ดู H-10; การตัดสินใจ W-4 เป็นเรื่อง CEO ไม่ใช่ผลเทสต์ |

แถว D3 ที่เหลือทั้งหมดใน protocol §2.2 คงสถานะเดิม (**NOT TESTED**) จนกว่าจะมีหลักฐานของตัวเอง — รายงานฉบับนี้ไม่เปลี่ยนสถานะ App D3 รวมให้เป็น PASS และไม่แตะ Rung 1 E1 / Phase 5 E1 / D4 ใด ๆ

---

## 8. บันทึกวิธีที่ทำให้ตัวเลขนี้เชื่อได้ (สำหรับผู้ตรวจซ้ำ)

1. ทุกตัวเลขข้างต้นมาจากคำสั่งที่ QA รันเองใน venv/worktree/data-dir ของ QA เอง (path `/tmp/opencode/rc-qa-venv-2027`, `/tmp/opencode/solocorp-rc-qa-2027`, `/tmp/opencode/rc-qa-run-2027`) — ไม่มีตัวเลขใดคัดลอกจากรายงานของ Maker
2. Exit code วัดตรงจากคำสั่ง (ไม่ผ่าน pipe ที่กลืน exit) ยกเว้นการอ่าน `PIPESTATUS[0]` ในจุดที่ระบุ
3. ไฟล์หลักฐานชั่วคราวของรอบตรวจ (logs, settings/modules HTML, bundle ทดสอบ) อยู่ใน `/tmp/opencode/rc-qa-run-2027/` — เป็นของ QA เองทิ้งได้ ไม่ใช่ evidence ทางการที่ commit เข้า repo
4. กฎหยุดที่ QA ใช้แล้วในรอบนี้และอยากให้รอบหน้าทำตาม: (ก) เช็ก `__file__`/`APP_VERSION` ทุกครั้งที่รัน venv บนเครื่องที่มี checkout เก่า, (ข) แยก `SOLOCORP_DATA_DIR` ว่างก่อนอ้างว่า fresh, (ค) เช็กว่า port ที่ curl ยิงเป็นของเซิร์ฟเวอร์ที่ตัวเองเปิด (version ใน health body) ไม่ใช่ตัวเก่าค้าง

---

## 9. Addendum รอบ Release — ปิด §5.1 (2027-01-01, QA รอบสอง)

**สรุป verdict §5.1: PASS** — หลักฐานทั้งหมดใน §5 (ตารางรอบ Release) มาจากการที่ QA โหลด asset จาก `https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.2.0-rc.1` ด้วยตัวเอง (`gh release download` exit 0), คำนวณ sha เอง (`8a30b965…`, `sha256sum -c` exit 0), ยืนยัน `isPrerelease=true` + `targetCommitish` และ `ls-remote` ชี้ `c9a9e123` และรัน clean-venv rehearsal ซ้ำบน wheel ตัวที่โหลดจาก Release (health 200, preset/fresh/draft/evidence/verify/tamper exit ถูกต้องทุกขั้น) — ไม่ได้ใช้ `/tmp/opencode/rc-release-verify-2027` ของ Engineering และไม่ได้ rebuild wheel

**ที่ยังคง `NOT TESTED` หลังอัปเดตนี้ (ไม่เปลี่ยนตาม §5.1):**

- D3-02 ทุบ/แก้สำเนา wheel 1 byte แล้ว `sha256sum -c` ต้อง exit 1 (รอบนี้พิสูจน์ tamper ฝั่ง evidence bundle เท่านั้น)
- D3-12 provider เดียวไม่มี silent fallback แบบ live (ห้าม live paid call รอบนี้, ไม่เปิด secret จริง)
- D3-14 สลับ enable/disable/connect/disconnect ครบทุก module + health รายตัว (ตรวจจริงเฉพาะ toggle content-creator + healthz รวม)
- D3-15 หน้า Modules แสดง `unavailable` พร้อมทางแก้เมื่อ disable (เห็นผ่าน draft hint แล้ว แต่ไม่ได้เก็บหลักฐานหน้านี้)
- D3-13 เส้นกดแชต UI (ตรวจแล้วเฉพาะ CLI path), D3-11 ระดับเทสต์ไม่ใช่กรอกฟอร์ม settings จริง

**ยืนยันขอบเขตที่ไม่ได้แตะ:** รายงานนี้ไม่ตัดสินและไม่กล่าวอ้าง Rung 1 E1 (ยังไม่มีมนุษย์ชั้น A ทดสอบ), Phase 5 E1, App D3 รวม หรือ App D4 ใด ๆ — การผ่าน §5.1/rehearsal คือประตูเทคนิคก่อนส่งคนนอกเท่านั้น ไม่ใช่ E1 pass และไม่ใช่ D3/D4 pass · PR #267 เปิดอยู่ยังไม่ merge ไม่กระทบ verdict นี้เพราะ tag `v0.2.0-rc.1` ชี้ commit แล้วและ asset ตรวจจาก Release โดยตรง

**เงื่อนไขเหลือก่อนส่ง kit ให้คนชั้น A (ไม่ใช่ defect ของ wheel):** (1) ฉบับ kit ที่ส่งต้องแก้บรรทัด F10 ใน `OUTSIDER-KIT.md` ให้ตรง baked anchor (release notes บน Release ถูกต้องแล้ว ใช้แทนได้), (2) Owner/CEO consent ให้จัดรอบ E1 และแต่งตั้ง checker ≠ ผู้สอนตาม protocol, (3) ตัดสินสื่อสาร W-4 เรื่อง departments หมดอายุ 2027-01-31 ให้ชัดก่อนถึงวันนั้น (release notes ประกาศไว้แล้วว่า bridge ปิดเป็นค่าเริ่มต้นและไม่ควรพึ่งถาวร — ไม่บล็อกการรันครั้งแรก)

---

---

## 10. Kit R4 Recheck — ตรวจ `OUTSIDER-KIT.md` ฉบับ sync กับ Release (2027-01-01, QA รอบเอกสาร)

> ขอบเขต: ตรวจเอกสารอย่างเดียวเทียบ Release จริง (`v0.2.0-rc.1` tag `c9a9e123`, asset ที่ QA โหลดเองรอบ §5 ยังอยู่และ `sha256sum -c` ซ้ำได้ exit 0) — QA ไม่แก้ kit เอง, ไม่เปิด secret, ไม่ยิง live · หัวข้อนี้ supersede ครึ่ง kit ของ H-11 ใน §6

**Verdict: ต้องแก้ก่อนส่ง (NOT READY TO SEND as-is)** — ข้อเท็จจริงหลักทุกจุดตรง Release แต่มีคำสั่งดาวน์โหลดขั้นแรกที่พังจริงสำหรับผู้เริ่มในโฟลเดอร์ว่าง (K-1) และจุดเอกสารรองอีก 4 จุด

### 10.1 จุดที่ตรวจแล้วถูกต้อง (เทียบ Release จริง/QA §5)

| ตำแหน่งใน kit | ผลตรวจ |
|:--------------|:--------|
| หัวเอกสาร (บรรทัด 7, 9) | ชื่อ wheel `solocorp-0.2.0rc1-py3-none-any.whl`, tag `v0.2.0-rc.1`, commit `c9a9e123…`, sha เต็ม `8a30b965…48172d70` และ URL Release — ตรง asset ที่ QA คำนวณเองทุกตัวอักษร; คำอ้าง QA §5.1 PASS ตรง §5/§9 ของรายงานนี้ |
| §2 สิ่งที่ต้องมี | Python 3.10+ ตรง `Requires-Python >=3.10` ของ wheel; ชื่อไฟล์+SHA256SUMS+URL ตรง |
| §3 ค่า sha ที่ต้องได้ | ค่า sha และข้อความ `OK` ถูกต้อง (ตัวคำสั่งโหลดมี defect ดู K-1) |
| §4 ติดตั้ง / §5 เปิดแอป | ชื่อไฟล์ในคำสั่ง pipx/venv ตรง; fresh modules core 3 enabled + ล็อก, ที่เหลือ disabled — ตรง rehearsal จริง (§5) |
| §6 งานแรก | ต้องเปิด content-creator ก่อน, draft ขณะ disabled → exit 1 + hint ตรงข้อความจริงที่ QA รัน; หลังเปิด → exit 0 ได้ไฟล์+sha ไม่ต้องใช้ key (QA รันจริง 2 รอบ) |
| §8 evidence | คำสั่ง `evidence --task … --out …` + `verify.sh` exit 0/ tamper exit 1 — ตรงที่ QA รันจริง; รายการไฟล์ใน bundle ตรง |
| §10 ข้อจำกัด | F10 อัปเดตแล้ว: baked anchor `c9a9e123`, กรณีไม่มีทั้ง `.git`/anchor ยัง `unknown`, ยัง **unsigned**, ห้ามเคลม signed/audited (บรรทัด 282, 289) · F11 `/responses`, F12 vendor เดียว, F08 `unknown`, pre-alpha — ครบทุกข้อตาม release notes |
| คำต้องห้าม/overclaim | สแกนทั้งไฟล์: `audited/bank/insured` โผล่เฉพาะในประโยคห้ามใช้ (บรรทัด 282, 289, 335) — ไม่มีคำอ้างเกิน; ไม่พบข้อความ “RC ยังไม่เผยแพร่” เหลืออยู่; E1 ยังไม่ปิดระบุชัด (บรรทัด 52, 291, 321) |
| Addendum checklist §10 (`2027-RC-FREEZE-CHECKLIST.md:366-383`) | **ไม่ติ๊กเกินหลักฐาน** — แถว ✅ ทุกแถวอ้าง QA §5 ถูกต้อง (release/tag/sha/rehearsal ข้อ 1–9/notes ฝั่ง notes); แถว kit เขียนชัด `(รอ QA recheck)` และบรรทัด 379 คง ☐ ไว้ครบ: Rung 1 E1, Phase 5 E1, App D3 รวม, D4, W-4, W-5 signing, F12 vendor ที่สอง, QA recheck kit — **ผ่านข้อนี้** (ข้อสังเกตเชิงนำเสนอ: เซลล์ kit มีทั้ง ✅ และ ☐ ในแถวเดียวกัน อ่านแล้วสับสนว่า “✅ sync” ≠ “✅ อนุมัติแล้ว” — รอบแก้ควรเปลี่ยนเป็น ☐ จนกว่า recheck นี้จะผ่านหลังแก้ K-1) |

### 10.2 จุดต้องแก้ก่อนส่ง (Product เป็น Maker แก้, QA ไม่แก้ kit เอง)

| รหัส | ตำแหน่ง | ปัญหาที่ QA พิสูจน์ | แนวแก้ขั้นต่ำ |
|:-----|:--------|:-------------------|--------------|
| **K-1 (กั้นการส่ง)** | `OUTSIDER-KIT.md` §3 บรรทัด 99: `gh release download v0.2.0-rc.1` | รันในโฟลเดอร์ว่างนอก git repo (จุดเริ่มจริงของผู้ใช้ชั้น A) → **exit 1** `fatal: not a git repository` (QA รันพิสูจน์ใน `/tmp/opencode/rc-qa-kitcheck-2027`) · ขัดกับบรรทัด 90 “ไม่ต้องมีบัญชี GitHub” เพราะไม่บอก repo ให้ gh | เติม `--repo Dr-SoloDev/axis-framework` (QA พิสูจน์ซ้ำในโฟลเดอร์ว่าง: exit 0 + `sha256sum -c` OK) และ/หรือเพิ่มทางดาวน์โหลดผ่านเบราว์เซอร์จาก URL บรรทัด 9 เป็นทางหลัก/ทางเลือก |
| K-2 | `OUTSIDER-KIT.md` §2/§7 (ข้อจำกัดต้นทุน) | มีเพียง “ไม่มีค่าใช้จ่ายจากเรา” (15) + “ไม่รับเงิน” (332) — ยังไม่มีประโยคชัดว่า **ผู้ใช้จ่ายค่า key/provider เอง** และ SoloCorp ไม่มี billing ใน Rung 1 ตามที่ release notes/freeze §3 กำหนดให้ปรากฏใน kit | เพิ่มประโยค BYO-key ชัดเจน 1 ประโยคใน §2 หรือ §7 |
| K-3 | `OUTSIDER-KIT.md` บรรทัด 339 (footer เก่า) | ยังมีบรรทัดประวัติ `ทดสอบจาก wheel solocorp-0.1.1 (sha256 ed213f9f…)` ค้างอยู่แม้มีบรรทัด R4 (341) กำกับต่อท้าย — ผู้อ่านนอกอาจหยิบเลขเก่าไปใช้ผิด | ลบบรรทัดประวัติ 339 หรือแปะป้าย “ประวัติเดิม ไม่ใช่เวอร์ชันปัจจุบัน” ให้ชัด (บรรทัด 281/288 ที่อ้าง v0.1.1 เป็นประวัติ F04/F01–F09 อธิบายถูกแล้ว ไม่ต้องแตะ) |
| K-4 | `OUTSIDER-KIT.md` §10 บรรทัด 254 + แถว Departments (286) | (ก) หัวข้ออ้างสถานะ “ณ 2026-12-15” ทั้งที่เนื้อหาเป็น RC 2027-01-01 (ข) ข้อความ “อาจเปลี่ยนหรือถูก disable โดยไม่แจ้งล่วงหน้าในเอกสารฉบับนี้” ตึงกับ release notes ที่สัญญาว่าจะประกาศตัดสิน W-4 แยกก่อน 2027-01-31 | ปรับวันที่หัวข้อให้ตรง RC และถ้อยคำ departments ให้ตรง release notes; คง ☐ การตัดสิน W-4 ไว้ตามเดิม |
| K-5 (รอง) | `OUTSIDER-KIT.md` §7 ขั้น 1 (บรรทัด 209) และ §8 (บรรทัด 236) | (ก) บอกเปิด `/settings` ทั้งที่ฟอร์ม provider อยู่ `/settings/provider` (มีลิงก์จากหน้าแรกอยู่จริง จึงไม่พัง แค่เสี่ยงถามเพิ่ม—กระทบ M2) (ข) อ้าง `QUICKSTART.md §9` ซึ่งไม่อยู่ในชุดส่ง 3 ไฟล์ | ชี้ URL ตรง `/settings/provider`; เปลี่ยน QUICKSTART เป็นคำสั่งติดตั้ง Git for Windows ในตัวหรือตัดอ้างอิงออก |

### 10.3 ขอบเขตการรับรองรอบนี้

- คำสั่งที่ QA **เคยรันจริงและยืนยันซ้ำได้**: โหลด Release (+ `--repo` ในโฟลเดอร์ว่าง), `sha256sum`/`-c`, ติดตั้ง venv + `solocorp --help`, draft (disabled→1 / enabled→0), evidence, verify/tamper, health/preset/fresh modules — kit เขียนกลุ่มนี้ถูกต้อง
- คำสั่ง/คำอ้างใน kit ที่รอบเอกสารนี้**ไม่ได้รันซ้ำ** (อ้างประวัติเดิม ไม่ใช่ข้อเท็จจริงของ Release โดยตรง): ทาง pipx เฉพาะตัว, exit 2/3 ของ port/host (§5), interacting connecting→connected (§6.0), ขั้น 7 แบบ live/ค่าตัวเลข estimate, §9 ถอนด้วย pipx, OpenCode path ทั้งก้อน — การส่ง kit ให้คนชั้น A จะเป็นแบบทดสอบคำสั่งกลุ่มนี้ครั้งแรก ไม่ใช่หลักฐานว่าใช้ได้แล้ว
- **ยืนยัน: E1 ยังไม่ผ่าน** และหัวข้อนี้คือการตรวจเอกสารเท่านั้น — ไม่เปลี่ยนสถานะ Rung 1 E1 / Phase 5 E1 / App D3 รวม / D4 ใด ๆ; checklist §10 คง ☐ รายการเหล่านั้นไว้ถูกต้องแล้ว

---

---

## 11. Kit R4 Final Recheck — ตรวจปิด K-1..K-5 ใน kit ฉบับแก้แล้ว (2027-01-01, QA รอบสุดท้าย)

> ขอบเขต: การตรวจเอกสารเท่านั้น (ซ้ำรอย K-1 ในโฟลเดอร์ว่างใหม่ของ QA) — ไม่แก้ kit/checklist, ไม่ commit, ไม่เปิด secret, ไม่ยิง live · หัวข้อนี้ supersede verdict ครึ่ง kit ใน §10

**Verdict: PASS — Kit พร้อมใช้ส่งผู้ทดสอบชั้น A ได้ เมื่อ human signoff ครบ** (Owner consent ให้จัดรอบ E1 + แต่งตั้ง checker ≠ ผู้สอนตาม protocol; การตัดสินสื่อสาร W-4 เรื่อง departments หมดอายุ 2027-01-31 ตามที่ kit/release notes ประกาศไว้แล้ว) · **ยืนยันว่าเป็นการตรวจเอกสารเท่านั้น: E1 ยังไม่ผ่าน** (ยังไม่มีมนุษย์ชั้น A ทดสอบ) และไม่แตะ App D3 รวม / D4 / Phase 5 E1

| รหัส | ผลปิดจริงในไฟล์ (QA ตรวจสด) | หลักฐาน |
|:-----|:-----------------------------|---------|
| K-1 | **ปิด** — §3 (บรรทัด 103) เป็น `gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework` พร้อมหัวข้อ “รันในโฟลเดอร์ว่างได้ ไม่ต้องอยู่ใน git repo” และทาง B เบราว์เซอร์พร้อมลิงก์ตรง wheel+SHA256SUMS (บรรทัด 112+) | QA รันเองในโฟลเดอร์ว่าง**ใหม่** `/tmp/opencode/rc-qa-kitfinal-2027` (ไม่ใช่โฟลเดอร์เดิม): `gh release download … --repo …` **exit 0**, `sha256sum` คำนวณเอง `8a30b965…48172d70` exit 0, `sha256sum -c SHA256SUMS` → `OK` **exit 0** |
| K-2 | **ปิด** — บรรทัด 92: ผู้จ่ายค่า API key/provider เองโดยตรง, SoloCorp **ไม่มี billing และไม่เรียกเก็บเงินใน Rung 1** | grep ยืนยันข้อความอยู่ในไฟล์ |
| K-3 | **ปิด** — ไม่เหลือ `ed213f9f` ในไฟล์ทั้งฉบับ (grep exit 1); ข้อความ `v0.1.1` ที่เหลือมีเฉพาะบันทึกประวัติการแก้ F04/F01–F09 (บรรทัด 289, 296) ไม่ใช่ขั้นตอนดาวน์โหลด/เวอร์ชันปัจจุบัน | grep สดรอบนี้ |
| K-4 | **ปิด** — หัวข้อข้อจำกัดเป็น “ณ 2027-01-01 (RC `0.2.0-rc.1`)” (บรรทัด 262, 285); แถว departments (294) ระบุชัด AXIS จะประกาศการตัดสิน W-4 ให้ทราบ**ก่อน**หมดอายุ 2027-01-31 ตรงกับ release notes | grep สดรอบนี้ |
| K-5 | **ปิด** — ไม่เหลือ `QUICKSTART` ในไฟล์ (grep exit 1, ข้อความ Git for Windows อยู่ในตัว §8 แล้ว); ทุกจุดอ้าง settings เป็น `/settings/provider` ทั้งสองแห่ง (บรรทัด 152, 217) ไม่มี `/settings` เปล่าเหลือ | grep สดรอบนี้ |

**สแกนทั้งฉบับรอบสุดท้าย:** คำต้องห้าม `audited/bank/insured` โผล่เฉพาะประโยคห้ามใช้ (บรรทัด 290, 297, 343) — ไม่มี overclaim; ข้อจำกัดที่ต้องคงอยู่ครบ: unsigned (4), vendor เดียว (3), `/responses` (3), baked anchor (3), pre-alpha (5), departments 2027-01-31 (2), สถานะ E1 ยังไม่ปิด/ไม่นับ OpenCode (3) · checklist §10 คืนแถว kit เป็น `☐ รอ QA recheck รอบสุดท้าย` ถูกต้อง — Product ติ๊ก ✅ ได้เมื่อ CEO/Owner เห็น verdict นี้ (QA ไม่แก้ checklist เอง)

**ขอบเขตที่ verdict นี้ไม่ครอบคลุม (คงเดิมจาก §10.3):** ทาง pipx เฉพาะตัว, exit 2/3 ของ port/host, ขั้น 7 แบบ live, สถานะ connecting ใน UI และ OpenCode path — เป็นคำอ้างเดิมที่ผู้ทดสอบชั้น A จะได้พิสูจน์ครั้งแรก ไม่ใช่สิ่งที่ recheck เอกสารนี้ยืนยันว่าใช้ได้แล้ว

---

*QA Head (`@qa`) · 2027-01-01 · Checker≠Maker — อัปเดตรอบ Release: §5.1 PASS; Kit R4 Final Recheck (หัวข้อ 11): K-1..K-5 ปิดครบ, kit พร้อมส่งผู้ทดสอบชั้น A เมื่อ human signoff ครบ — เป็นการตรวจเอกสารเท่านั้น E1 ยังไม่ผ่าน และไม่ประกาศ Ph5 E1/App D3 รวม/D4 ผ่าน*

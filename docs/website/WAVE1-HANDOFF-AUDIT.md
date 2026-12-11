# WAVE 1 HANDOFF AUDIT — Wave 1 → Wave 2

> **ผู้ทำ / auditor:** `@orchestrator-wut` (AXIS Orchestrator function ใต้ COO) · **ผู้ตรวจ audit ฉบับนี้:** CEO · **ระดับ:** L3 (handoff/audit)
> **วันที่ตรวจ:** 2026-12-11 · **Worktree:** `shiny-tiger` (detached HEAD `589a9ae`) · **ขอบเขตเขียน:** ไฟล์นี้ไฟล์เดียว — ห้าม commit/push/publish ใน Wave 1
> **หน้าที่เอกสาร:** บันทึกเฉพาะสิ่งที่ตรวจพิสูจน์ได้จากการรันคำสั่งจริงและอ่านไฟล์จริง เพื่อให้ CEO สั่ง Wave 2B ต่อได้โดยไม่ต้องถามว่าใครทำอะไร ตรวจอย่างไร และข้อขัดแย้งถูกกักไว้ตรงไหน — **เอกสารนี้ไม่ตัดสินข้อขัดแย้งแทน CEO/Owner และไม่ใช่การอนุมัติเผยแพร่ (L5 ยังค้าง)**

---

## สรุปผู้บริหาร (PREP ย่อ)

- **Point:** Wave 1 ส่งมอบครบ 8 ไฟล์ — sha256 ตรวจซ้ำเอง **ตรง 8/8**, ทุกไฟล์มีผู้ทำและผู้ตรวจที่ระบุชื่อ (prototype มี QA อิสระรอรอบ Wave 2 ตามแผน ไม่ใช่ orphan), repo สะอาดเฉพาะ untracked ของเว็บ, ไม่มี commit/push/publish — **ไม่ blocked** พร้อมให้ CEO สั่ง Wave 2B
- **Reason:** ตรวจด้วย `sha256sum` จริงเทียบค่าที่ผู้ส่งรายงาน + `git status`/`git ls-files` + อ่านไฟล์ต้นทางที่ขัดแย้ง (`docs/STATUS.md`, `README.md`, PRD, Certification Registry, `solocorp_app/static/*`) ครบ 6 ประเด็น conflict ที่โจทย์กำหนด
- **Example:** sha ตรง 8/8 (ตาราง §1) · `git status --porcelain` เห็นเพียง `?? docs/website/` และ `?? website/` · `python3 scripts/report-doc-counts.py` ออกจริง `profiles 22` ขัดกับ `README.md:284` ที่ยังเขียน 21
- **Point (next):** CEO ใช้ตารางมอบหมาย §3 สั่ง Wave 2B — ข้อขัดแย้ง 6 ข้อถูกกักใน decision log §2 พร้อม backlog แก้เอกสารต้นทางแยกจากงานเว็บ และเรื่องโดเมน/วันเผยแพร่/ข้อความสาธารณะยังรอ **Owner L5** ห้ามตัดสินแทน

---

## 1. ตารางตรวจ Wave 1 — 8 ไฟล์ (sha256 ตรวจซ้ำเอง)

คำสั่งที่รันจริงใน worktree นี้:

```bash
sha256sum docs/website/WEBSITE-MVP-BRIEF.md docs/website/WEBSITE-MESSAGING.md \
  docs/website/WEBSITE-VISUAL-DIRECTION.md docs/website/WEBSITE-TECH-PLAN.md \
  docs/website/WEBSITE-CLAIMS-GUARDRAIL.md website/index.html website/styles.css website/README.md
wc -l docs/website/WEBSITE-MVP-BRIEF.md docs/website/WEBSITE-MESSAGING.md \
  docs/website/WEBSITE-VISUAL-DIRECTION.md docs/website/WEBSITE-TECH-PLAN.md \
  docs/website/WEBSITE-CLAIMS-GUARDRAIL.md website/index.html website/styles.css website/README.md
# ผล wc -l: 233 + 171 + 265 + 180 + 99 + 156 + 143 + 18 = 1265 บรรทัดรวม
```

| # | Path | SHA-256 จากผู้ส่งงาน | SHA-256 จากการตรวจซ้ำของผู้ตรวจ (audit นี้) | ผล | ผู้ทำ | ผู้ตรวจ (ระบุในไฟล์ต้นทาง) |
|:--:|------|----------------------|---------------------------------------------|:--:|-------|------------------------------|
| 1 | `docs/website/WEBSITE-MVP-BRIEF.md` | `002e8e463e79f9e9f69e8e8a5b243892cdec2681522e81303dc9cc0096fcd748` | `002e8e463e79f9e9f69e8e8a5b243892cdec2681522e81303dc9cc0096fcd748` | ✅ ตรง | `@product-produck` (Product) — หัวเอกสารบรรทัด 6 | CEO (ตรวจรวม Wave 1) → Orchestrator `@orchestrator-wut` ตรวจ handoff ข้ามแผนก — บรรทัด 7 |
| 2 | `docs/website/WEBSITE-MESSAGING.md` | `23c2e8000e33390839cad5ada5afd38d4303341c5b5feab2cb8f11ff3da962a2` | `23c2e8000e33390839cad5ada5afd38d4303341c5b5feab2cb8f11ff3da962a2` | ✅ ตรง | CMO `@cmo-mark` — บรรทัด 4 | CEO ตรวจทิศทาง Wave 1 + `@legal-tulya` ตรวจกรอบคำอ้าง — บรรทัด 4 |
| 3 | `docs/website/WEBSITE-VISUAL-DIRECTION.md` | `143de8daa0ccace54d5c3fb75470cda641a19882abfeffeaa901d4fa1f4e5a89` | `143de8daa0ccace54d5c3fb75470cda641a19882abfeffeaa901d4fa1f4e5a89` | ✅ ตรง | `@design-kreet` (Head of Design) — บรรทัด 4 | CEO รอบ Wave 1; รอบสร้างจริง UI reviewer/QA แยกจากผู้สร้าง — บรรทัด 3 |
| 4 | `docs/website/WEBSITE-TECH-PLAN.md` | `1abbd353363d5e9e9fd88e71981819133eca68ad82fe848c141981527078521a` | `1abbd353363d5e9e9fd88e71981819133eca68ad82fe848c141981527078521a` | ✅ ตรง | `@architect-songsak` — บรรทัด 4 | CEO (เลือกทางเทคนิค L4) + `@orchestrator-wut` (handoff) — บรรทัด 4 |
| 5 | `docs/website/WEBSITE-CLAIMS-GUARDRAIL.md` | `30e5901df7280b97b865ca48f8083a105593f59330abdf501027cc9ff0c19e14` | `30e5901df7280b97b865ca48f8083a105593f59330abdf501027cc9ff0c19e14` | ✅ ตรง | ตุลย์ `@legal-tulya` — บรรทัด 3 | CEO (Wave 1) — บรรทัด 4; ผู้ตรวจอิสระจากผู้เขียนข้อความ + Owner L5 อีกรอบก่อนเผยแพร่ — บรรทัด 5, 10, 88 |
| 6 | `website/index.html` | `abc50675d2e544d30924592ae1c7792b36e4d5df63beadfd09b94319257a3780` | `abc50675d2e544d30924592ae1c7792b36e4d5df63beadfd09b94319257a3780` | ✅ ตรง | prototyper (ตาม `WEBSITE-TECH-PLAN.md` §1 ข้อ 8 และ §6 ขั้น 1–2) | CEO ตรวจรวม Wave 1; **QA อิสระ≠ผู้ทำกำหนดไว้ใน Wave 2 แล้ว** (`WEBSITE-TECH-PLAN.md` §6 ขั้น 3, §7) — ยังไม่รันใน Wave 1 ไม่ใช่ orphan |
| 7 | `website/styles.css` | `aff27dc21e26aede37f4857c1b4ed259edff2d61a18c229a6a30709f2cb5cc42` | `aff27dc21e26aede37f4857c1b4ed259edff2d61a18c229a6a30709f2cb5cc42` | ✅ ตรง | prototyper (set เดียวกับข้อ 6) | เช่นเดียวกับข้อ 6 |
| 8 | `website/README.md` | `9b76057c0cab7e7365f9112891f0272427df2c7facd75f47b2ce9f666d871bff` | `9b76057c0cab7e7365f9112891f0272427df2c7facd75f47b2ce9f666d871bff` | ✅ ตรง | prototyper (set เดียวกับข้อ 6) | เช่นเดียวกับข้อ 6 |

**ผลรวม: ตรง 8/8 · ไม่ตรง 0** — ไม่มีเงื่อนไขหยุด "sha ตรวจซ้ำไม่ตรง" เกิดขึ้นในรอบนี้

หมายเหตุขอบเขตผู้ตรวจ prototype: ไฟล์ `website/*` เองไม่ได้พิมพ์ชื่อผู้ตรวจแยกไว้ในตัวไฟล์ (มีเพียงป้าย Draft) แต่แผนต้นทาง `WEBSITE-TECH-PLAN.md` §6–§7 มอบหมาย QA คนละคนกับ prototyper ไว้ชัดแล้ว — audit นี้จึงบันทึกสถานะเป็น "มีเจ้าของผู้ตรวจและรอรอบ Wave 2" ไม่ถือเป็นงานลอย และไม่ถือว่าผ่าน QA แล้ว

---

## 2. Decision & conflict log — ข้อขัดแย้งถูกกักไว้ที่ไหน

> วิธีอ่าน: ทุกข้อระบุ **หลักฐานที่อ่านเอง** → **คำตัดสิน CEO ปัจจุบันที่บันทึกไว้ (ห้ามตีความใหม่ในงานนี้)** → **ผลกระทบต่อ Wave 2** → **backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ ไม่ปนกัน)** — ผู้ตรวจฉบับนี้ไม่เลือกข้างข้อขัดแย้งเอง

### C-01 — R-03: Content E2E (`Verified 1 vendor` ใน STATUS vs `still pending` ใน README/PRD)

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `docs/STATUS.md:22` = **Verified (app path + CLI, 1 real vendor)** `maxplus.ai / deepseek-v4-flash`, evidence `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md` · `README.md:55` และ `README.md:344` = real Content E2E **still pending** · PRD `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md:205` = **Still pending** · `WEBSITE-CLAIMS-GUARDRAIL.md:26,67` จัดเป็น BLOCKED-CONFLICT (R-03) |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | ใช้ถ้อยคำจุดร่วม **"ทดสอบจริงกับ 1 vendor"** (`WEBSITE-MVP-BRIEF.md` §7.1, `WEBSITE-MESSAGING.md` §4 proof point แถว vendor) — พูดได้เฉพาะขอบเขตแคบนี้ ห้ามขยายเป็นทุก provider / ห้ามอ้าง certified E2E; tracked task path ที่ app level (`docs/STATUS.md:17`) เป็นจุดร่วมที่ทุกแหล่งเห็นตรงกัน |
| ผลกระทบต่อ Wave 2 | งาน copy (W2-01) ใช้ถ้อยคำจุดร่วมนี้พร้อม qualifier ชื่อ vendor เดียว; งาน legal claims รอบสุดท้าย (W2-05) ต้องจับคู่คำอ้างนี้กับรหัส A-01/A-02 ใน guardrail ก่อน frontend freeze — ห้ามเขียนบนเว็บว่า E2E ผ่านการรับรองอิสระ |
| backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ) | **B-01:** CEO reconcile ต้นทาง — ปรับ `README.md:55,344` และ PRD:205 ให้ตรง/อ้างอิงแถววันที่ 2026-12-04 ใน STATUS (หรือแก้ STATUS หากหลักฐานไม่พอ) โดยผู้ตรวจ≠ผู้แก้ งานนี้ไม่แตะสามไฟล์นั้น |

### C-02 — R-06: CTO D-level (`STATUS` D2/D3-not-claimed vs Registry D1–D4)

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `docs/STATUS.md:57-59` = `cto` MCP **D2 … D3 not claimed** · `profiles/CERTIFICATION-REGISTRY.md:4` สรุป "ผ่าน D1–D4: … `cto` …" และ `:16` ตาราง cto MCP **✅ ผ่านทั้ง D1–D4** พร้อมหลักฐาน D3/D4 · `WEBSITE-CLAIMS-GUARDRAIL.md:27,70` จัดเป็น BLOCKED-CONFLICT (R-06) |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | **ไม่พูดถึง CTO D-level บนหน้าเว็บเลย** ใน Wave 2 — ถ้อยคำแทนที่อนุญาตมีเพียงว่า CTO เป็นหนึ่งใน 3 โมดูลที่เปิดโดยค่าเริ่มต้นในการติดตั้งใหม่ (guardrail R-06) |
| ผลกระทบต่อ Wave 2 | copy และ frontend ห้ามใส่ระดับ D ของ CTO (และห้ามเหมารวมระดับ D รายแผนกเป็นผลของแอป/เว็บตาม `WEBSITE-MVP-BRIEF.md` §7.3); legal final check (W2-05) ต้อง grep ทิ้งคำอ้าง D-level ของ CTO ก่อนส่ง CEO synthesis |
| backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ) | **B-02:** CEO/checker เท่านั้น reconcile `STATUS.md` §3 กับ Registry:4,16 (Registry ระบุเองว่าอัปเดตโดยผู้ตรวจ/CEO — `profiles/CERTIFICATION-REGISTRY.md:2`) — งานเว็บไม่แตะทั้งสองไฟล์ |

### C-03 — ตัวเลขนับ profile/agent ไม่ตรง (21 vs 22)

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `README.md:284` = **21 profile directories** (snapshot 2026-11-29) · `docs/STATUS.md:35` = **22** (รวม `02-coo`, `cto`, `20-caio`) และ `:43` = **22/22** ใน `config/departments.json` · รัน `python3 scripts/report-doc-counts.py` จริงรอบนี้ (exit 0) ได้ `profiles 22 · agent files (.opencode) 95 · config agents 24` และ `ls -d profiles/*/` นับได้ 22 จริง — ตรง STATUS ไม่ตรง README |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | **ไม่ใส่ตัวเลข inventory (จำนวน profile/agent/MCP/department) บนหน้าเว็บ MVP** (`WEBSITE-MVP-BRIEF.md` §5 หมายเหตุ, `WEBSITE-MESSAGING.md` หัวเอกสารข้อ 1) จนกว่าจะ regenerate พร้อมวันที่กำกับ |
| ผลกระทบต่อ Wave 2 | copy/UI/frontend ห้าม hardcode ตัวเลข 21/22/95 ใด ๆ ลง HTML; ถ้า Wave 2 ต้องการตัวเลขใดต้องผูกวันที่ + คำสั่งตรวจในหน้าเดียวกันและผ่าน legal (W2-05) ก่อน |
| backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ) | **B-03:** regenerate ด้วย `python3 scripts/report-doc-counts.py` แล้วแก้ `README.md:284` (21→ค่าที่คำสั่งยืนยันพร้อมวันที่) และตรวจตัวเลขก้อนเดียวกันใน `docs/STATUS.md` §2 ให้ตรงกัน — แยกเป็นงานเอกสาร ไม่ใช่เงื่อนไขเปิด Wave 2B |

### C-04 — Design drift: โทน v0 (ฟ้า/มิ้นต์) vs token จริงใน `solocorp_app`

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `docs/design/AXIS-HOME-DESIGN-v0.md:51,61-62` = `--bg #08090B`, `--accent #7DD3FC`, `--accent-2 #86EFAC` (Approved 2026-11-29) · `solocorp_app/static/app.css:18-20` (light `--accent #6a55d6`) และ `home.css:25-27,42-44` = ชุด violet บนขาว/ดำที่ ship จริง พร้อม comment "violet accent is the AXIS differentiator" · `WEBSITE-VISUAL-DIRECTION.md` §0 สรุป drift นี้เองและประกาศยึดชุดที่ ship เป็น canonical |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | **ยึด token จากโค้ดที่ ship จริง** (`solocorp_app/static/app.css`/`home.css`) เป็นฐานของเว็บตาม Visual Direction §2 — การคืนโทนฟ้า/มิ้นต์ v0 คือเปลี่ยน brand identity ระดับองค์กร = **L5 Owner** เท่านั้น สเปกไม่ตัดสินแทน (Visual §0) |
| ผลกระทบต่อ Wave 2 | UI spec (W2-02) และ frontend (W2-03) ต้องใช้ token ชุด violet + กฎ contrast ใน Visual §2.2–2.3 (`--ok-text` สำหรับข้อความสถานะ light, ห้าม `--accent-2` เป็นพื้นปุ่มข้อความปกติ ฯลฯ); ห้ามลอกค่า v0 จาก prototype ปัจจุบัน |
| backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ) | **B-04:** CEO เสนอ/Owner L5 ตัดสินว่าจะ amend สถานะสเปก v0 ให้สะท้อนว่าโค้ดจริงเลิกใช้โทนนั้นแล้ว หรือคง v0 เป็นประวัติศาสตร์ — pending L5, ไม่กั้น Wave 2B เพราะ Wave 2 ใช้ชุด ship เป็นฐานตามคำตัดสินข้างบน |

### C-05 — พอร์ต preview: `website/README.md` 8767 ไม่ผูก loopback vs canonical 8000 `--bind 127.0.0.1`

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `website/README.md:9-11` = `cd website` + `python3 -m http.server 8767` (ไม่มี `--bind` = ฟังทุก interface ตามค่าเริ่มต้นของคำสั่ง) · `WEBSITE-TECH-PLAN.md` §1 ข้อ 7–8 พิสูจน์ preview ด้วย `--bind 127.0.0.1` ตอบ HTTP 200 และ §2/§9 กำหนด canonical เดียว |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | **Canonical preview: `python3 -m http.server 8000 --bind 127.0.0.1 --directory website` รันจาก root ของ repo** — Tech Option A (static `website/` ไม่ build) เป็นทางที่เลือก (§2–§3) |
| ผลกระทบต่อ Wave 2 | frontend (W2-03) ต้องแก้ `website/README.md` ให้เหลือวิธีเปิดดูแบบ canonical เพียงแบบเดียวและตรวจ path เป็น relative; QA (W2-04) เปิดด้วยคำสั่งนี้เท่านั้น ห้ามใช้ 8767/0.0.0.0 |
| backlog/งานแก้ | **W2-03 (งานเว็บเอง ไม่ใช่ backlog เอกสารต้นทาง):** แก้ 1 บรรทัดใน `website/README.md` ระหว่าง build — ไม่มีไฟล์ต้นทางนอกเว็บที่ต้องแก้จากประเด็นนี้ |

### C-06 — สี placeholder ของ prototype ถูกแทนโดย visual direction

| รายการ | เนื้อหา |
|:--|:--|
| หลักฐานที่อ่านจริง | `website/styles.css:1-6` ระบุเองว่าเป็น placeholder โทน v0 (`#7DD3FC`/`#86EFAC`) รอ design ออกแบบละเอียด Wave 2 · `website/index.html:152` และ `website/README.md:15` ระบุตรงกันว่าเป็น placeholder ชั่วคราว · `WEBSITE-VISUAL-DIRECTION.md` §0/§2 ให้ token canonical ชุดใหม่แทนที่แล้ว |
| คำตัดสิน CEO ปัจจุบัน (บันทึกไว้) | สี/ฟอนต์ placeholder **ถูกแทนโดย Visual Direction** — prototype ชุดปัจจุบันเป็นเพียงโครงร่างดูทิศทาง ไม่ใช่สเปกสีที่ส่งต่อไปใช้สร้างจริง (`website/README.md:14-18`) |
| ผลกระทบต่อ Wave 2 | frontend ห้ามส่งต่อค่า `--accent #7dd3fc` ฯลฯ ของเดิมเป็นของจริง — ต้องแทนด้วย token ใน Visual §2.1 ทั้ง light/dark พร้อม contrast กฎ §2.3; QA/a11y (W2-04/W2-06) ตรวจจาก snapshot หลังแทนค่าสีแล้วเท่านั้น |
| backlog/งานแก้ | ไม่มี backlog เอกสารต้นทางแยก — งานแทนค่าสีอยู่ในขอบเขต W2-02/W2-03 โดยตรง (ถือเป็นงานเว็บ ไม่ใช่การแก้ `solocorp_app` หรือไฟล์ออกแบบเดิม ซึ่ง Visual §0/§9 ห้ามแตะ) |

### ข้อตัดสิน CEO อื่นที่ผูก Wave 2 (บันทึก ห้ามตีความใหม่)

| เรื่อง | คำตัดสินปัจจุบัน |
|:--|:--|
| CTA หลัก | ลิงก์ภายใน **`#get-started`** เพียงปุ่มเด่นเดียวบนหน้า (prototype ปัจจุบันใช้ `#start` — Wave 2 ต้องจัด anchor ให้ตรงคำตัดสินนี้) |
| ภาษา/hero | ไทยเป็นหลัก + hero อังกฤษตรง README (`One Axis, Multiple Identities.`) |
| Analytics | **ไม่ใช้** analytics/tracking ภายนอก (`WEBSITE-TECH-PLAN.md` §5 ข้อ 2) |
| ตัวเลข inventory | **ไม่ใส่** บนหน้า MVP (ดู C-03) |
| Tech | **Option A static `website/`** ไม่ build step, ไม่มี `package.json` (§2–§4) |
| เผยแพร่/โดเมน | **L5 Owner ค้างไว้** — Wave ทุกขั้นห้ามตัดสินวันเผยแพร่/โดเมน/ข้อความสาธารณะแทน (`WEBSITE-TECH-PLAN.md` §8, `WEBSITE-MVP-BRIEF.md` Q2) |

---

## 3. Wave 2 dependency graph + ตารางมอบหมาย

### 3.1 Dependency graph (ขั้นไหนรอขั้นไหน — สั่ง Wave 2B ตามนี้)

```
[Wave1 เอกสาร 5 ฉบับ + prototype 3 ไฟล์ — §1 ผ่าน sha 8/8]
        │
        ├──► W2-01 Copy (CMO) ──────────────► W2-05 Legal claims รอบสุดท้าย (Legal)
        │            │                                  │
        │            └──► (ข้อความนิ่ง) ────────────────┤
        └──► W2-02 UI spec (Design) ──► W2-03 Frontend build (prototyper/frontend)
                                                  │
                          W2-05 ผ่านก่อน freeze ◄─┤
                                                  ▼
                              ┌── W2-04 QA อิสระ≠ผู้ทำ (QA session แยก)
                              └── W2-06 a11y check (Accessibility Auditor)
                                                  │
                                                  ▼
                                    W2-07 CEO synthesis (CEO)
                                                  │
                                                  ▼
                                    W2-08 Owner L5: โดเมน / วันเผยแพร่ / ข้อความสาธารณะ
```

กติกาเส้นพึ่งพา: W2-03 เริ่มจาก token ของ W2-02 และข้อความที่ผ่าน W2-01; ห้าม freeze หน้าเว็บก่อน W2-05 ผ่าน; W2-04/W2-06 ต้องตรวจ snapshot คนละ sha ที่ผู้ทำส่งและรันหลักฐานเอง (maker ≠ checker); W2-08 เป็น **gate เดียวที่อยู่เหนือ CEO** — ทุกขั้นก่อนหน้าเป็นงานภายใน ห้ามเผยแพร่ก่อน Owner อนุมัติเวอร์ชันที่ระบุ sha256

### 3.2 ตารางมอบหมาย (งาน → ผู้ทำ → ผู้ตรวจ≠ผู้ทำ → เกณฑ์ผ่าน → สถานะ)

| รหัส | งาน | ผู้ทำ | ผู้ตรวจ (≠ผู้ทำ) | เกณฑ์ผ่าน (เส้นชัย) | สถานะ ณ วันตรวจ |
|:--:|:--|:--|:--|:--|:--|
| W2-01 | Copy หน้าเว็บฉบับรวม (hero/structure/สถานะ/เริ่มใช้) ใช้ถ้อยคำจาก Messaging + Brief โดย CTA หลัก `#get-started`, ไทยหลัก+hero อังกฤษตรง README | CMO `@cmo-mark` | Legal `@legal-tulya` (ตรวจ claims เบื้องต้น) แล้ว CEO ใน W2-07 | ทุกคำอ้างจับคู่รหัส G/A ใน guardrail ได้; ไม่มีตัวเลข inventory/analytics; สถานะ E1/certification ไม่ผ่านยังเห็นชัด ไม่ซ่อน footer | ⏳ รอ CEO สั่ง Wave 2B (Wave 2A 3 งานคู่ขนานตามโจทย์ — audit นี้ไม่รับรองผลลัพธ์ที่ยังไม่อยู่ในไฟล์ §1) |
| W2-02 | UI spec ฉบับสร้างจริงจาก Visual Direction (token light/dark, type, layout, components, responsive ≤720/721–900/>900, reduced-motion) | Design `@design-kreet` | CEO (ตรวจทิศ) + frontend ใน W2-03 ทักท้วงถ้า token ขัดโค้ดจริง — ห้าม frontend แก้ทิศเอง | dev สร้างต่อได้โดยไม่เดาสี/font/ขนาด; ทุก token อ้าง `solocorp_app` จริง; contrast ผ่านตาราง Visual §2.2 | ⏳ รอสั่ง Wave 2B |
| W2-03 | Frontend build ใน `website/` (Option A static ไม่ build): แทนสี placeholder ด้วย token จาก Visual Direction §2, แก้ `website/README.md` เป็น canonical 8000 loopback, anchor CTA `#get-started`, relative path, ไม่มี external load/secret/analytics | prototyper / frontend | QA อิสระใน W2-04 (≠ผู้ทำ) | เปิดด้วย canonical preview ได้ HTTP 200; `grep` external auto-load = 0, secret = 0; รายงาน PREP + sha256 ของ `index.html`/`styles.css` จริง (`WEBSITE-TECH-PLAN.md` §6–§7) | ⏳ รอสั่ง Wave 2B (ต้นร่างปัจจุบันยังเป็น placeholder ตาม C-06) |
| W2-04 | QA อิสระครบเกณฑ์ Tech §7 (ไฟล์จริง+sha, เปิดหน้า 200, responsive ~375/~1280, asset ภายในไม่ 404, external/secret grep, `git status` สะอาด, พื้นฐาน HTML) | QA ใน session แยกจากผู้ทำ W2-03 | CEO อ่านหลักฐาน QA ใน W2-07 (ไม่ใช้หลักฐานผู้ทำเป็นข้อสรุป) | ทุกข้อ 1–8 มีผลรันเองพร้อม exit/HTTP code; ไม่ผ่านข้อใด = blocked พร้อมหลักฐาน ไม่ใช่ "ผ่านโดยมีข้อสังเกต" | ⏳ รอ W2-03 ส่ง snapshot |
| W2-05 | Legal claims รอบสุดท้าย: จับคู่ทุกคำอ้างบนร่างหน้าเว็บ↔รหัส G/A/R, ตรวจ qualifier ไม่ถูกตัด, ยืนยันไม่มีคำต้องห้าม (CTO D-level, certified E2E, audited/bank/insured ฯลฯ) | Legal `@legal-tulya` | CEO (Wave นี้) — และผู้ตรวจอิสระจากผู้เขียนข้อความอีกรอบก่อนเผยแพร่จริงตาม guardrail บรรทัด 88 | ตารางจับคู่คำอ้าง→รหัสครบทุกประโยคสำคัญ; R-03 ใช้เฉพาะ "ทดสอบจริงกับ 1 vendor", R-06 ไม่ปรากฏ; เหลือ 0 คำอ้างไม่มีแหล่ง | ⏳ รอร่าง copy จาก W2-01 (ตรวจคู่ขนานได้ แต่ต้องผ่านก่อน W2-03 freeze) |
| W2-06 | a11y check ตามเช็กลิสต์ Visual §8 (contrast ≥4.5:1, touch ≥44px, keyboard/focus, skip link/landmarks, reflow 320px, reduced-motion, lang/alt) | Accessibility Auditor (specialist QA) | QA head อิสระจากผู้ตรวจเช็กลิสต์ (อ่านหลักฐานรันเอง) | เช็กลิสต์ทุกข้อมีผลตรวจจริง (ตัวเลข contrast/ขนาดจอ/วิธีทดสอบ) ไม่มีข้อ ❌ ค้างโดยไม่มีทางแก้ที่บันทึก | ⏳ รอ snapshot จาก W2-03 |
| W2-07 | CEO synthesis: อ่านรายงาน W2-04/W2-05/W2-06 + audit นี้ แล้วตัดสินไปต่อ/แก้/หยุด โดย**ไม่เผยแพร่** | CEO | Orchestrator (handoff/audit trail) — ผู้ตรวจ audit ฉบับนี้คือ CEO ตามที่มอบหมาย จึงไม่ให้ CEO ตรวจงานตัวเองในขั้นเผยแพร่ (ไปต่อที่ W2-08) | คำตัดสินระบุ sha ของเวอร์ชันที่ตรวจ + รายการแก้ค้าง (ถ้ามี) ชัดพอให้ Owner ตัดสิน L5 ได้โดยไม่ต้องไล่ถาม | ⏳ รอ W2-04/05/06 |
| W2-08 | **Owner L5:** โดเมน/โฮสต์, วันเผยแพร่, ข้อความสาธารณะฉบับอนุมัติ (ระบุเวอร์ชัน/sha256) | Owner (Dr.solodev) | — (L5 สูงสุด ไม่มีผู้ตรวจเหนือกว่า; Orchestrator/CEO เป็นผู้บันทึกรายละเอียดคำตัดสินลง audit trail) | มีบันทึกอนุมัติระบุไฟล์+sha256 ชัดเจนจึงเผยแพร่ได้; ปากเปล่า "ทำเว็บต่อได้" ไม่นับ (`WEBSITE-TECH-PLAN.md` §8) | 🔴 **ค้างรอ Owner — ห้ามตัดสินแทนในทุกขั้นก่อนหน้า** |

---

## 4. ขอบเขตสถานะ repo ขณะตรวจ

คำสั่งที่รันจริงก่อนเขียนเอกสารนี้:

```bash
git status --porcelain=v1 -b   # → ## HEAD (no branch) / ?? docs/website/ / ?? website/
git branch --show-current      # → (ว่าง — detached HEAD)
git log --oneline -3           # → 589a9ae Merge PR #204 ... (งานเดิม ไม่ใช่งานเว็บ)
git diff --stat                # → ว่าง (exit 0) ไม่มีไฟล์ tracked ถูกแก้
git ls-files website docs/website   # → ว่าง (ทุกไฟล์เว็บยัง untracked)
find docs/website website -type f | sort   # → ไฟล์ 8 ไฟล์ตามตาราง §1 เป๊ะ
```

| รายการตรวจ | ผล |
|:--|:--|
| ไฟล์ untracked นอกขอบเขตเว็บ | **ไม่มี** — มีเพียง `docs/website/` และ `website/` (2 โฟลเดอร์ตามขอบเขตงาน) |
| ไฟล์ tracked ถูกแก้ไข (`git diff`) | **ไม่มี** — diff ว่าง |
| commit ใน Wave 1 | **ไม่มี** — โฟลเดอร์เว็บทั้งสองยัง untracked และ `git ls-files` ว่าง; HEAD เป็นงานเดิม (`589a9ae` Merge PR #204) ไม่ใช่งานเว็บ |
| push / publish | **ไม่มี** — ไม่มี branch ปลายทางใน worktree นี้และไม่มีการเผยแพร่ใด ๆ ในขอบเขตที่ตรวจ; การเผยแพร่รอ Owner L5 (W2-08) |
| ไฟล์นอก 8 ไฟล์ในโฟลเดอร์เว็บ | **ไม่มี** ก่อนเขียน audit นี้ (หลังเขียนจะมีไฟล์นี้เพิ่มเป็นไฟล์ที่ 9 ใน `docs/website/` เท่านั้น) |

**เงื่อนไขหยุด (blocked) ที่โจทย์กำหนด — ผลตรวจรอบนี้:** sha ไม่ตรง = ไม่เกิด (8/8 ตรง) · ไฟล์นอกขอบเขตใน git status = ไม่พบ · งาน Wave 1 ไม่มีผู้ตรวจแยก = ไม่พบ (ทุกไฟล์ระบุผู้ตรวจได้; prototype มี QA แยกกำหนดใน Wave 2 ตาม §1 หมายเหตุ) — **จึงไม่ blocked**

---

## 5. บัญชี backlog แก้เอกสารต้นทาง (แยกจากงานเว็บ — ไม่ปนกับ Wave 2B)

| รหัส | งานเอกสาร | เจ้าของที่เสนอ | ผู้ตรวจ/ผู้ตัดสิน | อ้างอิง |
|:--:|:--|:--|:--|:--|
| B-01 | Reconcile R-03: อัปเดต `README.md:55,344` + PRD:205 ให้ตรงแถว STATUS 2026-12-04 (หรือแก้ STATUS ถ้าหลักฐานไม่พอ) | CEO มอบหมายผู้แก้เอกสาร | CEO (≠ผู้แก้) | C-01 |
| B-02 | Reconcile R-06: ปรับ `STATUS.md` §3 หรือ Registry ให้ตรงกันเรื่อง CTO D-level | CEO/checker เท่านั้น (Registry ห้ามผู้ทำแก้เอง) | CEO | C-02 |
| B-03 | Regenerate ตัวเลขด้วย `python3 scripts/report-doc-counts.py` แล้วแก้ `README.md:284` จาก 21 เป็นค่าที่คำสั่งยืนยัน + วันที่ | ผู้แก้เอกสารตามที่ CEO มอบ | CEO ตรวจซ้ำด้วยคำสั่งเดียวกัน | C-03 |
| B-04 | ตัดสินสถานะสเปก design v0 เทียบ token ที่ ship จริง (amend/supersede) | CEO เสนอ | **Owner L5** (เปลี่ยน brand identity) | C-04 |
| B-05 | (สำรอง) ทบทวนข้อความ STATUS ฉบับเต็มทุกครั้งที่สถานะเปลี่ยนตามวงจร guardrail ข้อ 3 — งานประจำ ไม่ใช่เงื่อนไข Wave 2B | เจ้าของ STATUS | CEO | C-01/C-02 |

งานเว็บของ Wave 2 (W2-01–W2-08) ดำเนินต่อได้โดยไม่รอ B-01–B-04 เพราะคำตัดสิน CEO ปัจจุบันใน §2 กักข้อขัดแย้งไว้ด้วยถ้อยคำปลอดภัยแล้ว — แต่ **ห้าม**หยิบด้านใดด้านหนึ่งของข้อขัดแย้งขึ้นเว็บโดยอ้างว่า backlog เสร็จแล้ว

---

## 6. คำสั่งส่งมอบต่อ (Handoff Artifact)

| รายการ | ค่า |
|:--|:--|
| From Agent | `@orchestrator-wut` (Wave 1 checker ด้าน handoff) |
| To Agent | CEO (ผู้ตรวจ audit นี้ และผู้สั่ง Wave 2B) → ต่อ W2-08 Owner L5 |
| Context & Artifacts | เอกสารนี้ + 8 ไฟล์ Wave 1 ในตาราง §1 (sha256 ยืนยันแล้ว) + decision/conflict log §2 + ตารางมอบหมาย §3 + backlog §5 |
| Acceptance Criteria | CEO อ่านแล้วสั่ง Wave 2B ต่อได้โดยไม่ต้องถามว่าใครทำอะไร ตรวจอย่างไร และข้อขัดแย้งถูกกักไว้ตรงไหน — ถ้าต้องถามกลับ แปลว่า audit นี้ไม่ผ่านและต้องแก้ก่อน |
| สถานะ | พร้อมส่ง CEO ตรวจ · **blocked: ไม่มี** (หลักฐาน §4) · เผยแพร่: **ยังไม่เผยแพร่ รอ Owner L5** |

*Orchestrator (`@orchestrator-wut`) · 2026-12-11 · ตรวจด้วยคำสั่งจริงใน worktree `shiny-tiger` — ผู้ตรวจฉบับนี้: CEO*

# WEBSITE-MESSAGING — ตำแหน่งและข้อความหลักของเว็บ AXIS (ร่าง)

> **สถานะเอกสาร:** DRAFT สำหรับตรวจ — ยังไม่ใช่ข้อความที่อนุมัติให้เผยแพร่/เปิดเว็บ
> **ผู้ทำ:** CMO (@cmo-mark) · **ผู้ตรวจทิศทาง:** CEO (Wave 1) · **ผู้ตรวจกรอบคำอ้าง:** @legal-tulya (ขนานกันและรอบเผยแพร่)
> **การอนุมัติข้อความใช้เผยแพร่จริง/เปิดเว็บ:** Owner (L5) — ห้ามถือว่าไฟล์นี้แทนการอนุมัตินั้น
> **วันที่สังเคราะห์:** 2026-12-11 · **ขอบเขต:** ข้อความและตำแหน่งเท่านั้น — ยังไม่เขียนหน้าเว็บจริง ไม่ทำสื่อ
> **วิธีใช้ไฟล์นี้:** checker แยกทันทีจากตาราง §6 — ทุกข้อความสำคัญต้องมี `path` กำกับ ถ้าไม่มีแหล่ง = ยังพูดไม่ได้

## ลำดับแหล่งที่มาเมื่อข้อมูลขัดกัน (อ่านก่อนใช้)

| เรื่อง | ยึดแหล่งนี้ | เหตุผล |
|:--|:--|:--|
| Hero / motto / วิสัยทัศน์ | `README.md` เท่านั้น | แหล่งเดียวของ motto — ห้ามแต่ง motto ใหม่ทับ (README footer ระบุ single source) |
| สถานะจริง/ตัวเลขปัจจุบัน | `docs/STATUS.md` | ระบุตัวเองว่าเป็น single source of truth สำหรับข้อเท็จจริง (§หัวเอกสาร) และใหม่กว่า |
| ทิศทางผลิตภัณฑ์/ขอบเขต MVP | `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md` | Owner-approved product direction (PRD บรรทัด Status) |
| ภาษาสำหรับคนนอก/ไม่ใช้ศัพท์เทคนิค | `docs/rung1/OUTSIDER-KIT.md` §1, §10 | ชุดส่งมอบให้ผู้ใช้ภายนอก |
| หน้าตาแอป (ไม่ใช่ข้อความเว็บ) | `docs/design/AXIS-HOME-DESIGN-v0.md` (Approved v0) | v1 mobile ถูก PARKED (v1 หัวเอกสาร) — ห้ามอ้าง mobile เป็นเป้าหมายหลัก |

**จุดขัดที่เจอและวิธีตัดสิน (ห้ามขึ้นเว็บโดยไม่กำกับ):**

1. **จำนวน profile:** README (snapshot 2026-11-29) นับ 21 · STATUS §2 นับ 22 (รวม `20-caio`) →
   **ห้ามพูดตัวเลขนี้บนเว็บ** จนกว่าจะ regenerate ด้วย `python3 scripts/report-doc-counts.py` (คำสั่งใน STATUS §6) แล้วลงวันที่กำกับ
2. **Content module E2E:** PRD §13 และ README §NOT done เขียนว่ายัง pending (ข้อความเก่ากว่า) ·
   STATUS §1 อัปเดตว่า **Verified กับ 1 vendor จริง** (`maxplus.ai / deepseek-v4-flash`, หลักฐาน `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md`) →
   พูดได้เฉพาะแบบมี qualifier "1 vendor ที่ทดสอบ" ตาม STATUS §4 ห้ามขยายเป็นทุก provider

---

## 1. Positioning statement

> **เพื่อใคร:** solo operator / developer ที่ใช้ AI agents (PRD บรรทัด Primary user; PRD §3)
> และผู้ใช้ภายนอกที่อยากลองงาน AI ชิ้นแรกบนเครื่องตัวเองโดยไม่ต้องตั้งระบบทั้งองค์กร (OUTSIDER-KIT §1)
>
> **ปัญหา:** ใช้ AI ตัวเดียวแบบพรอมต์เดียวแล้วงานไม่มีเจ้าของ ไม่มีการส่งต่อที่ชัดเจน —
> "work disappears between turns" (README §The Problem We Solve) และตั้งค่า MCP แยกตาม client
> ไม่มี registry/queue ร่วมกัน (README §The Problem We Solve; PRD §2)
>
> **AXIS คืออะไร:** โปรแกรม local-first บนเครื่องผู้ใช้ — "organizational OS for AI agents"
> ที่จำลององค์กร: หัวหน้าแผนก (Head) เป็นเจ้าของผลลัพธ์, specialist เป็นผู้ลงมือ,
> ทุก handoff มีโครงสร้างและบันทึกไว้ (README บรรทัด 41 และ §What is SoloCorp OS?);
> ในรูปแอปคือ SoloCorp App ที่มี CEO experience เดียว, department MCPs ที่เปิด/ปิดได้,
> module registry และ task queue (README §Current product direction; PRD §1)
>
> **ต่างจากทางเลือกอย่างไร (เชิงโครงสร้าง ไม่ใช่เชิงผลลัพธ์ที่วัดแล้ว):**
> แทนที่จะเป็นพรอมต์เดียวที่รับผิดชอบทั้งการเงิน สถาปัตยกรรม QA และคอนเทนต์พร้อมกัน
> (README §What is SoloCorp OS? — "Why departments instead of one agent?") AXIS แยก
> *การตัดสินใจ* ออกจาก *การลงมือ* เป็นแผนกที่มีเจ้าของชื่อชัด และ department MCP
> แต่ละตัวใช้แยกจาก external MCP client ได้โดยไม่ต้องพึ่ง CEO/App (PRD §6.1, FR-07;
> README §Key Features — MCP-standalone depth)
>
> **สถานะที่ต้องอยู่คู่กับ positioning ทุกครั้ง:** pre-release ไม่ใช่ delivered MVP
> (README บรรทัด 45 และ 55) — เว็บต้องมีป้ายสถานะนี้ใกล้ hero ไม่ใช่ซ่อนใน footer

## 2. ข้อความ Hero ที่เสนอ (ไม่เกิน 3 แบบ)

### แบบ A — แบบหลัก (แนะนำ) · สืบกลับ motto ใน README ได้ตรงตัว

- **H1:** `One Axis, Multiple Identities.` — คัดลอกจาก README บรรทัด 35 ตรงตัว ไม่แต่งใหม่
- **Subhead (ข้อความอธิบาย ไม่ใช่ motto):** โปรแกรมบนเครื่องคุณที่จำลอง "องค์กร" ของเอเจนต์ AI —
  บรีฟงานครั้งเดียว งานมีเจ้าของเป็นแผนก และส่งกลับมาเป็นไฟล์จริงที่ตรวจซ้ำได้
  (ที่มาเชิงความหมาย: README บรรทัด 41; OUTSIDER-KIT §1)
- **ป้ายสถานะใต้ hero (บังคับ):** `Pre-release · Local-first · รันบนเครื่องคุณ (127.0.0.1)`
  (ที่มา: README บรรทัด 45, 55; OUTSIDER-KIT §1)
- **CTA ที่พูดได้:** "ติดตั้งและลองงานแรก" → ต้องผูกขั้นตอนจริง 6.0–6.2 ใน OUTSIDER-KIT
  (เปิด Content Creator 1 คลิกก่อน แล้วจึงได้ไฟล์แรกโดยไม่ต้องใช้ key)

### แบบ B — วิสัยทัศน์ (ใช้เป็นข้อความวิสัยทัศน์เท่านั้น)

- **H1:** `โลกทั้งใบ เปลี่ยนได้ด้วยพลังของคนคนเดียว — AXIS` (README บรรทัด 38 ตรงตัว)
  คู่กับ EN: `One builder. World-scale impact — AXIS.` (README บรรทัด 39)
- **เงื่อนไขบังคับ:** ติดป้ายกำกับว่าเป็น "วิสัยทัศน์/Vision" เท่านั้น — ห้ามอ่านเป็นผลลัพธ์ที่เกิดขึ้นแล้ว
  (ดูตารางห้ามพูด §5 แถว "world-scale impact")
- กลุ่มผู้ใช้ที่รองรับข้อความนี้: solo operator (PRD บรรทัด Primary user)

### แบบ C — ข้อความงานร่างจากโครงสร้างจริง (ไม่ใช่ motto)

- **H1 (ร่าง):** สั่งงานเป็นทีม ไม่ใช่พรอมต์เดียวที่งานหายไประหว่างทาง
- **ที่มา:** สกัดจาก README บรรทัด 41, 163, 167 — เป็น working line สำหรับตรวจเท่านั้น
  **ห้ามใช้แทน motto และห้ามเผยแพร่ก่อน Owner (L5) อนุมัติข้อความ** ตามกรอบใน brief
- หมายเหตุสำหรับ checker (Legal): คำว่า `premier` ใน README บรรทัด 36 เป็น brand descriptor
  ในแหล่งต้นทาง ไม่ใช่การจัดอันดับที่ตรวจยืนยันได้ — แบบ A จึงไม่ยกมาเป็นข้อกล่าวอ้างเชิงอันดับ

## 3. เสาหลักการสื่อสาร 3 ข้อ (พร้อมหลักฐานทุกข้อ)

### เสาหลักที่ 1 — งานทุกชิ้นมีเจ้าของชื่อชัด ไม่หายระหว่างพรอมต์

- Head เป็นเจ้าของผลลัพธ์ (outcome) ไม่ใช่ลงมือเอง; specialist ลงมือ; handoff มีโครงสร้างและถูกบันทึก
  (README §What is SoloCorp OS? และ §Key Features — Named ownership)
- โครงสร้างสองชั้น: คำสั่ง/สถานะวิ่ง Head-to-Head, ข้อมูล (โค้ด/ไฟล์/รายงาน) วิ่งผ่าน Central Bus —
  หัวหน้าไม่ส่งไฟล์ตรง (README §Architecture — Two-Tier; `docs/ARCHITECTURE.md` §Two-Tier Architecture)
- **วิธีพูดบนเว็บ:** "ทุกงานมีแผนกเจ้าของและบันทึกการส่งต่องาน" — พูดเชิงโครงสร้างได้
  ห้ามอ้างคุณภาพ/ความเร็วผลลัพธ์ที่ไม่ได้วัด

### เสาหลักที่ 2 — Local-first เป็นโมดูล: ใช้เฉพาะที่ต้องใช้ บนเครื่องของคุณ ด้วย key ของคุณ

- รันบนเครื่องผู้ใช้ ไม่ต้องมีเซิร์ฟเวอร์ของเรา, เปิดเฉพาะ `127.0.0.1`, ข้อมูลอยู่บนเครื่องผู้ใช้
  (OUTSIDER-KIT §1; PRD §4 หลักการ 1 — Local-first)
- ติดตั้งได้โดยไม่ต้องมี OpenCode/repo/Docker/GPU/account; ต้องมี Python 3.10+ · pipx · อินเทอร์เน็ตตอนติดตั้ง
  (README §ติดตั้งแอป; OUTSIDER-KIT §2)
- เปิด/ปิดโมดูลและดูสถานะได้จาก registry; ค่าเริ่มต้นติดตั้งใหม่เปิด 3 ตัวล็อกไว้
  (`solocorp`, `central-bus`, `cto`) ตัวอื่นเริ่ม `disabled` (STATUS §2; OUTSIDER-KIT §5, §6.0)
- Provider/model ให้ผู้ใช้ตั้งค่าเองแบบ explicit ไม่มี silent fallback model ในทิศทาง MVP
  (PRD §4 หลักการ 6; STATUS §1 — Provider configuration: Implemented ที่มีหลักฐาน test กำกับ)

### เสาหลักที่ 3 — ไม่พูดว่า "เสร็จ" ลอย ๆ: ไฟล์จริง + หลักฐานที่คนอื่นตรวจซ้ำได้

- งานแรกได้ไฟล์จริงพร้อม `sha256` และ `human_review_required: true` — เนื้อหาบางส่วนเป็น
  scaffold/placeholder ต้องให้คนเติม/รีวิวก่อนใช้ (OUTSIDER-KIT §6.1–6.2)
- ชุดหลักฐาน `solocorp evidence` + `verify.sh`: bundle มี MANIFEST/task/artifact/SHA256SUMS/usage —
  แก้ไฟล์ 1 byte แล้ว verify ต้อง exit 1 (STATUS §1 — Evidence bundle E6; OUTSIDER-KIT §8)
- หลักองค์กร: รายงาน "blocked พร้อมหลักฐาน" คือผลงานที่ถูกต้อง, "เสร็จ" โดยไม่มีหลักฐานคือ failure
  (README §Contributing; `rules/06-certification.md` §3 กฎเหล็กข้อ 4)
- **วิธีพูดบนเว็บ:** เน้น "ตรวจไฟล์และหลักฐานเองได้" ได้ทันที · ห้ามแปลงเป็นคำรับประกันคุณภาพเผยแพร่

## 4. Proof points — ข้อความที่พูดได้ | แหล่งที่มา

ทุกแถวใช้บนเว็บได้เมื่อใส่ qualifier ในแถวเดียวกัน ห้ามตัด qualifier ออก

| ข้อความที่พูดได้ | แหล่งที่มา (path + section) | Qualifier บังคับติดไปทุกครั้ง |
|:--|:--|:--|
| แอป shell หน้า Home/Chat/Modules/Tasks/Settings/Live มีอยู่จริงใน `solocorp_app/` | `docs/STATUS.md` §1 (Local app shell) | เป็น app-level tracked task path — ไม่เท่ากับ/certified E2E (STATUS §1 ใต้ตาราง) |
| ติดตั้งเองบนเครื่องตัวเองได้โดยไม่ต้องมี OpenCode, repo, Docker, GPU หรือ account จากเรา | `README.md` §ติดตั้งแอป; `docs/rung1/OUTSIDER-KIT.md` §2 | ต้องมี Python 3.10+, pipx และอินเทอร์เน็ตตอนติดตั้ง |
| งานแรก (Content draft) ได้ไฟล์จริง + sha256 โดยยังไม่ต้องใส่ key — หลังเปิด Content Creator 1 คลิกที่หน้า Modules | `docs/rung1/OUTSIDER-KIT.md` §6.0–6.2; `README.md` บรรทัด 80–85 | `human_review_required=true`; Draft อาจเป็น placeholder ไม่ใช่งานพร้อมเผยแพร่ |
| เส้นทางจริงกับ provider ภายนอก 1 รายเคยรันจบและได้ artifact + sha256 | `docs/STATUS.md` §1 (Real Content module E2E) | ระบุชื่อ vendor เดียวที่ทดสอบ (`maxplus.ai / deepseek-v4-flash`) และว่า provider อื่น/phrase `/responses`-only ยังไม่รองรับ (STATUS §4) |
| เห็นต้นทุนประมาณก่อนรันคำสั่งที่เสียเงิน | `docs/STATUS.md` §1 (Cost estimate E7); OUTSIDER-KIT §7 | เฉพาะรุ่นที่รู้จักใน price config; ไม่รู้จัก = แสดง `unknown` ไม่เดา |
| สร้าง evidence bundle แล้วตรวจซ้ำได้ — ไฟล์ถูกแก้จะตรวจไม่ผ่าน | `docs/STATUS.md` §1 (E6); OUTSIDER-KIT §8 | ระบุคำสั่งจริง `solocorp evidence --task <id>` และ exit code ที่คาด |
| เลือกเปิด/ปิดโมดูลและดูสุขภาพ/สถานะเชื่อมต่อได้ | `docs/STATUS.md` §1–§2 (Module registry UI; Default enabled 3) | โมดูลส่วนใหญ่เริ่ม disabled ต้องเปิดเอง; Support เป็น planned (profile only, ไม่มี MCP) |
| ใช้ department MCP แยกกับ external MCP client ได้โดยไม่พึ่ง CEO/App เป็นทิศทางที่ออกแบบไว้ | PRD §6.1, FR-07; README §Key Features | พูดเป็น "ออกแบบให้ใช้แยกได้" — ห้ามอ้างว่าทุก department ผ่านการยืนยันภายนอกครบ |
| ระบบยังเป็น pre-release และ v2.4.0 คือ product-pack line ไม่ใช่ OS เสร็จสมบูรณ์ | `README.md` บรรทัด 45, 55; STATUS §4 | ป้ายนี้ต้องอยู่ใกล้ hero/CTA ไม่ใช่เฉพาะ footer |

> ตัวเลขในเอกสารต้นทาง (เช่นจำนวน tests ณ 2026-11-08 ใน README §Remaining unverified facts)
> ใช้บนเว็บได้ก็ต่อเมื่อลงวันที่และคำสั่งตรวจกำกับในหน้าเดียวกัน — ห้ามยกตัวเลขลอย ๆ
> และห้าม hardcode ตัวเลขจาก mockup ลงหน้าเว็บ (กติกานี้อยู่ใน `docs/design/AXIS-HOME-DESIGN-v1.md` §2 กติกาข้อมูล)

## 5. ข้อความที่ห้ามพูด — พร้อมเหตุผลอ้างสถานะจริง

| ห้ามพูด | เหตุผล/สถานะจริง (แหล่ง) |
|:--|:--|
| "production complete / production-ready / delivered MVP / พร้อมใช้งานเชิงพาณิชย์" | README บรรทัด 45, 55: pre-release, "not a delivered MVP"; STATUS §4: Full MVP delivery ยังไม่ทำ |
| "certified" (โดยไม่ระบุขอบเขตแคบ ๆ) หรือ "app shell ผ่าน D3/D4" | STATUS §1 และ §3 ท้ายตาราง: Independent app-shell certification **Not passed**; App shell — D3 not passed. การรับรองราย department แยกต่างหากใน `profiles/CERTIFICATION-REGISTRY.md` ห้ามเหมารวม |
| "ผู้ใช้ภายนอกทดสอบผ่านแล้ว / E1 passed / มีผู้ใช้ยืนยันแล้ว" | STATUS §1: Rung 1 external-user test (E1) **Not passed** — "no outside user yet"; เกณฑ์ E1 อยู่ใน OUTSIDER-KIT §12 เป็นเกณฑ์รอวัด ไม่ใช่ผล |
| "world-scale impact" หรือผลลัพธ์/ยอดผู้ใช้/รายได้ เป็นข้อเท็จจริงที่เกิดขึ้นแล้ว | README บรรทัด 38–39 เป็น Vision; ไม่มีข้อมูลผลลัพธ์ผู้ใช้ในเอกสารอ้างอิง — OUTSIDER-KIT §10 ระบุชัดว่าไม่มีการรับประกันผลของโมเดล |
| "มีครบทุกแผนก/ทุกเอเจนต์ในแอป" หรือนับจำนวน department แบบเหมารวม | PRD §7 Out of Scope: All departments ไม่ใช่ MVP; STATUS §2: operational 10 / planned 1 (Support) / default enabled 3 — และจำนวน profile ขัดกันระหว่าง README/STATUS (ดูหัวเอกสาร) |
| "cloud / hosted / ทีมหลายผู้ใช้ / marketplace / ระบบชำระเงินพร้อมใช้" | OUTSIDER-KIT §10: ยังไม่มี (Rung 2/3); STATUS §4: hosted multi-user, billing ยังไม่ทำ; PRD §6.3 เป็น Future |
| "สร้างภาพ/วิดีโอจริงจากในแอปได้แล้ว" (ในบริบท Rung 1) | OUTSIDER-KIT §10: "ยังไม่เปิดใน Rung 1" |
| "Concat render ใช้งานได้บนเครื่องนี้" | README บรรทัด 278, 341; STATUS §4: `render_campaign_with_concat` ไม่เคยรันบนโฮสต์นี้ ไม่มี render proof |
| "เผยแพร่แบบ degraded ได้" | README บรรทัด 342 / STATUS §4: Degraded publication **NO-GO** รอ D1 waiver + real degraded render |
| "CTO build tools สร้าง/รีวิวโค้ดให้ได้" | STATUS §4: `engineering_build_backend/frontend`, `engineering_code_review` คืน `not_implemented` |
| "ใช้ได้กับทุก provider / ทุก OpenAI-compatible gateway" | STATUS §4: ทดสอบจริง 1 vendor; gateway ที่มีเฉพาะ `/responses` ไม่รองรับ (แอปเรียก `/chat/completions`) |
| คำว่า `audited / bank / insured` และการรับประกันผลลัพธ์/คำแนะนำกฎหมาย·แพทย์·การเงิน | OUTSIDER-KIT §13 ข้อ 5 และ §10 (ห้ามใช้คำเหล่านี้; ไม่รับประกันผลโมเดล) |
| ตัวเลขประสิทธิภาพ/จำนวนผู้ใช้/อันดับ "premier/อันดับหนึ่ง" โดยไม่มีวิธีตรวจและวันที่ | README หัวเอกสาร: "No number without a verify command"; ไม่มีแหล่งจัดอันดับในเอกสารอ้างอิง |
| motto หรือสโลแกนใหม่ที่แต่งเองโดยไม่มีที่มาใน README | brief กำหนดให้ README hero เป็นแหล่งเดียว; แบบ C ใน §2 เป็นเพียง working line รอ Owner L5 |

## 6. ตารางตัดสินเร็วสำหรับ early checker (พูดได้ / พูดไม่ได้)

**พูดได้ทันที (ใส่ qualifier ใน §4 คู่กัน):**
hero แบบ A พร้อมป้าย pre-release · โครงสร้างเจ้าของงาน/แผนก · local-first บน `127.0.0.1` ด้วย key ของผู้ใช้ ·
ติดตั้งโดยไม่ต้องมี OpenCode/Docker/GPU · ไฟล์แรก + sha256 หลังเปิด Content Creator ·
evidence bundle ตรวจซ้ำได้ · เห็นต้นทุนก่อนรัน (เฉพาะรุ่นที่รู้จัก)

**พูดได้แบบมีเงื่อนไขเท่านั้น:**
E2E จริง = "1 vendor ที่ทดสอบ" เท่านั้น · standalone department = "ออกแบบให้ใช้แยกได้" ·
ตัวเลขใด ๆ = ต้องมีวันที่ + คำสั่งตรวจในหน้าเดียวกัน · วิสัยทัศน์แบบ B = ติดป้าย Vision เสมอ

**ห้ามพูดเด็ดขาดจนกว่าจะมีแหล่งใหม่และผู้ตรวจแยกยืนยัน:**
production/certified/E1 ผ่าน/มีผู้ใช้ภายนอกยืนยัน · cloud/multi-user/marketplace/billing ·
ทุกแผนกพร้อมใช้ · Concat render/degraded publication พร้อม · CTO build tools ใช้งานจริง ·
ทุก provider ใช้ได้ · คำว่า audited/bank/insured · ผลลัพธ์ที่รับประกัน

> ขั้นต่อไปในกรอบ brief: CEO ตรวจทิศทาง (Wave 1) และ @legal-tulya ตรวจกรอบคำอ้างแยกจากผู้ทำ
> ข้อความในไฟล์นี้จะใช้เผยแพร่/เปิดเว็บได้ต่อเมื่อ Owner (L5) อนุมัติตามที่ระบุไว้หัวเอกสารเท่านั้น

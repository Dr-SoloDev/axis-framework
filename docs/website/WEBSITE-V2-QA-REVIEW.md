# WEBSITE-V2-QA-REVIEW — ตรวจชุดสไตล์ v2 แบบอิสระด้วยเช็กลิสต์ §8 (18 ข้อ)

> **ผู้ตรวจ:** `@qa` ผู้ตรวจเดิมจาก WAVE3 (ไม่ใช่ผู้สร้าง v2) · **ผู้ตรวจซ้ำ:** CEO
> **เกณฑ์:** `WEBSITE-UI-SPEC-V2.md` §8 (18 ข้อ) + `WEBSITE-COPY.md` เดิม + พฤติกรรม regression จาก WAVE3-QA-REVIEW/REVERIFY ของผม · รายงานผู้ทำใช้ประกอบเท่านั้น ไม่คัดลอกคำตัดสิน
> **ขอบเขต:** ชุด v2 + regression พื้นฐาน ไม่เปิดประเด็นเนื้อหาใหม่ · **ไม่ใช่คำตัดสินเผยแพร่ (L5 Owner)**

## คำตัดสินสรุป

**GO-MINOR-FIXES สำหรับ draft v2 ภายในเครื่อง** — ข้อที่วัดได้ใน §8 ทั้ง 18 ข้อ **PASS ทุกข้อ** ไม่มี FAIL ของโค้ดเว็บเหลืออยู่ และโหมดสว่างที่ผู้สร้างยังไม่ได้วัด computed นั้นผม emulation วัดเองครบทั้งสองธีม (เครื่องมือทำได้ ไม่ใช่ NOT VERIFIED) คำว่า MINOR-FIXES ในรอบนี้หมายถึงงานปิดหลักฐานค้าง (zoom 200%, เทียบเคียงเว็บอ้างอิงฝั่ง Legal, scan contrast ทั้งหน้าด้วยเครื่องมือมาตรฐาน) และเอกสารอ้างสเปกใน README ที่ยังชี้ v1 — ไม่ใช่รายการแก้โค้ดหน้าเว็บ

## Sha gate (เทียบตอนเริ่มและตอนจบ — ตรงทั้งสองครั้ง)

```
2585b5cb4ba05d3ef6d3fee78844234db6bc7ebafc7bafa3ddd753ffd501782b  website/index.html   (429 บรรทัด, 37512B)
de28f205e6265eaf1098e8069e83ca72b6cf9ca0c78c2bd2cd1ba25fea4ad8b5  website/styles.css   (1028 บรรทัด, 20607B)
6f58c2e3b7929a00e98245a2b6bf286db087a180c1757ea0c3b801e402dbb3d7  website/README.md    (21 บรรทัด, 2125B — ตรง prefix 6f58c2e3… ที่มอบให้; เต็มชุดตามที่วัดได้)
6ee2d7597b04cbfd43e1aae55ccbb2f90cb7146935a0c5edbff313e37e0651e9  docs/website/WEBSITE-UI-SPEC-V2.md (ตรง prefix ที่มอบให้)
```

canonical server ผมเปิดเองจาก root (`python3 -m http.server 8000 --bind 127.0.0.1 --directory website`): `curl / = 200`, `curl /styles.css = 200`, sha ของไฟล์ที่ serve ตรง gate ทั้งคู่ ปิด server หลังตรวจแล้ว (curl หลัง kill = 000)

## ตารางตัดสิน §8 รายข้อ (18 ข้อ)

| # | เกณฑ์ | ผล | หลักฐานที่ผมวัดเอง |
|:-:|:--|:--|:--|
| 1 | ไฟล์จริง + ไม่มี asset ภายนอก | **PASS** | curl 200/200 + sha ตรง (ด้านบน) · `<img` 0, `<svg` จริง 0, `@font-face/@import/url(` = 0/0/0, `script src` 0 (inline 1 ตัวที่ CEO อนุญาตรอบก่อน) · `https?://` ที่เหลือมีเฉพาะ favicon data-URI (`xmlns=http://www.w3.org/2000/svg` ไม่ใช่การโหลด) กับข้อความ `127.0.0.1:8766` ในเนื้อความ · external href/src = 0 รายการ |
| 2 | Token v2 ตรงสเปก | **PASS** | สคริปต์อ่านค่าจากไฟล์ + computed ใน Chrome ทั้งสองธีม: stage tokens คงที่ทั้ง light/dark (`#0B0B0D/#FCFCFC/#9E9E9E/#A78BFA/#1D1145/#FCFCFC/#26262B`, ไม่มี override ใน dark block ตามสเปก) · `--accent` light `#6A55D6` / dark `#A78BFA` · radius vars 999/16/16/10/16/8/6 ตรงตาราง · `--stage-shadow` light `rgba(16,16,20,.18)` / dark `rgba(0,0,0,.45)` · grep บล็อก `.stage-*` ที่มี `var(--accent)` = 0 |
| 3 | Hero โครง + คำยักษ์ | **PASS** | `.axis-stage-word` 1 ตัว เป็น `<p aria-hidden="true">AXIS</p>` (index:45) ไม่ใช่ heading · `<h1>` = 1 ข้อความเดิม · `hero-mark` ใน HTML/CSS = 0/0 · computed: จอ 1280 = **120px**/800/lh 120px/letter-spacing −3.6px (=−0.03em) สี accent ประจำธีม · จอ 375/360/320 = **56px** (floor) ทุกความกว้าง, `scrollWidth == clientWidth` (740/328/313/273) ไม่ล้น |
| 4 | Type scale v2 | **PASS** | computed 1280: H1 **52px**/650/lh 57.2px (=1.1) · 360px: H1 **34px**/lh 37.4px (floor clamp ใหม่) · lead 20px/400/31px · H2 28px/650/35px · body 16px/24.8px · pre (code block) 13px/22.1px · card-text 14px · `lang="en"` บน H1 ยังอยู่ · ฟอนต์ภายนอก grep ว่าง (ข้อ 1) |
| 5 | Hero spacing + ปุ่มคู่ | **PASS** | computed ทุกจอ: `.hero` padding-block **48px/40px** · `.hero-cta` margin-bottom **0** · `.stage-panel` margin-top **32px** · `.hero-codeblock` margin-top **32px** · ปุ่มหลักและปุ่มรองสูง **48px เท่ากันเป๊ะ** ทั้งที่ 1280 (แถวเดียวกัน y=480) และ 375 (stack เต็มแถวตัวละ 48px) · ปุ่มรอง: พื้น transparent, ขอบ 1px `--muted` (light `rgb(95,95,99)`, dark `rgb(158,158,158)`), radius 999px, 15px/600, เส้นใต้คงเดิม, href `#status` เดิม · `.btn-primary` มี 2 ตำแหน่งเท่าเดิม ไม่มี CTA ที่สาม |
| 6 | Stage Panel เนื้อหา | **PASS** | เทียบทีละตัวอักษรกับ markup §4.2: หัวข้อ/ข้อความ 3 ขั้นตรงเป๊ะ รวม `<span class="stage-step-code">human_review_required: true</span>` · figcaption ตรงเป๊ะ **"ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง"** (เช็กด้วยสคริปต์ equality) · ใน `<figure>` มี `<a>` 0, `<button>` 0, `<code>` เปลือย 0 · ตัวเลขในแผงมีเฉพาะเลขขั้น 1/2/3 + `SHA-256` ตามสเปก ไม่มีสถิติ/`%`/คำต้องห้าม (grep 0) |
| 7 | Stage Panel สไตล์/motion | **PASS** | computed ทั้งสองธีม: พื้น `rgb(11,11,13)` (#0B0B0D) · radius 16px · shadow ตรง stage token ประจำธีม · padding 24px (16px ที่ 375/360/320) · desktop กริด `1fr auto 1fr auto 1fr` ลูกศร 2 ตัว display:block สี stage-accent · ≤720: กริด `1fr` ลูกศร display:none ขั้น 2–3 มี `border-top: 1px solid` · ไฟล์มี `animation` แค่บรรทัด reduced-motion เดิม และ `transition:` มีเฉพาะกฎ `a/summary` เดิม (styles:85,89) ไม่มีบนแผง/คำยักษ์ |
| 8 | Radius การ์ด 16px | **PASS** | computed `border-radius` ของ `.card`, `.step-card`, `.status-panel` = **16px** ทั้งสามตัว (ทุกจอที่วัด) · `box-shadow: none` การ์ด · `.codeblock` 10px · `.copy-button` 8px |
| 9 | Nav ไม่ถดถอย | **PASS** | Tab walk desktop จริง 1280: skip-link → brand → nav 6 ตัวครบลำดับ → ปุ่มหลัก → ปุ่มรอง → ปุ่มคัดลอก Hero (11 ขั้น) · header สูง 56px ที่ desktop (อ่านจาก rect) CSS `position: sticky` (styles:179) + `scroll-margin-top: 72px` (styles:137) คงเดิม · `aria-controls="site-nav-list"` ชี้ id ที่มีจริง · N-1: มือถือ Enter ที่ลิงก์ #what และคลิก #status ล้วนจบที่ `SECTION` ปลายทาง ขอบบน 72px ไม่ถูก header (67px) บัง แผงปิดถูกต้อง (ดูข้อ 3 ด้านล่าง) |
| 10 | ปุ่มคัดลอก/JS hooks | **PASS** | กดทั้ง 3 บล็อกใน Chrome: ประกาศ "คัดลอกแล้ว" ใน live region ของบล็อกตัวเองทั้ง 3 (selection 0 = สาขาสำเร็จ ไม่ใช่ fallback) · ปุ่ม 44×44 ทุกตัว · inline script 1 บล็อก ไม่มี `src=`/`fetch`/cookie (grep ว่าง) hooks `.nav-menu-button`, `#site-nav-list`, `.copy-button`, `.copy-status[aria-live]` ครบ |
| 11 | เส้นใต้ลิงก์ + focus | **PASS** | computed `text-decoration-line = underline` ที่ `.nav-link`, `.text-cta`, `.footer-links a` ใน light และ dark (วัด dark แยกต่างหากแล้ว) + สถานะ hover ของ `.text-cta` และ `.nav-link` ตัวที่ 2 = underline เช่นกัน · Tab ทุกขั้นเห็น focus (ภาพ mobile เปิดเมนูแสดง outline ปุ่มเมนู) · skip link เป็น Tab แรก · **active state NOT VERIFIED** (วัด hover แล้ว active ยังเป็น CSS-only) |
| 12 | Contrast ทุกคู่ | **PASS** (คำนวณคู่ใช้จริง) | ผมคำนวณ WCAG luminance เองจาก token จริงในไฟล์: Stage text 19.17:1, stage-muted 7.34:1, stage-accent 7.23:1, stage-accent-ink บน accent 6.33:1, คำยักษ์ accent บนพื้น 5.41:1 (light) / 7.72:1 (dark), ขอบ muted (ปุ่มรอง/คัดลอก) 6.36:1 — ผ่านเกณฑ์ข้อความปกติ/non-text ทุกคู่ และตรงตาราง §7 ที่สเปกคำนวณไว้ · `var(--faint)`/`var(--accent-2)` ในน้ำหนักข้อความ = ใช้ 0 จุด · **scan ทั้งหน้าด้วยเครื่องมือมาตรฐาน NOT VERIFIED** (ไม่มีเครื่องมือ scan ในรอบนี้ ใช้วิธีคำนวณคู่ใช้จริงแบบรอบก่อน) |
| 13 | สีต้องห้าม = 0 | **PASS** | `grep -niE "009957|7dd3fc|ff6b35" website/index.html website/styles.css` ว่าง · `mausbot` = 0 ทั้งสองไฟล์ (ข้อ 18) |
| 14 | Responsive | **PASS*** | ไม่มี horizontal scroll ที่ 375 (scrollWidth 360 ≤ 375), 360 (345 ≤ 360), 320 (305 ≤ 320) · กริดวัดจริง: 800px → What 2 คอลัมน์/How 2×2/Status 2/Stage 3 คอลัมน์+ลูกศร · 375px → ทุกกริด 1 คอลัมน์ · `@media` ความกว้างมีแค่ 900/720 · *zoom 200% **NOT VERIFIED** (ไม่ได้ emulate zoom; ผ่านที่ 320px ซึ่งแคบกว่า effective width ของ zoom 200% ที่ 1280 มาก เป็นหลักฐานสนับสนุน ไม่ใช่การทดลอง) |
| 15 | พื้นที่แตะ ≥44px | **PASS** | สแกน bounding box element ที่มองเห็น: desktop 25 ตัว ตัวเล็กกว่า 44×44 = **0** · มือถือ 375 (ปิดเมนู) 20 ตัว = **0** · ปุ่มคู่ Hero 48px ทั้งคู่ ปุ่มคัดลอก 44×44 ปุ่มเมนู 44×44 |
| 16 | Reduced motion | **PASS** | emulation reduce แล้ววัด computed ที่ `.btn-primary`, `.text-cta`, `.nav-menu-button`, `.copy-button`, `.stage-panel`, `.axis-stage-word`: ทุกตัว `transition: none / 0s` · บล็อกท้ายไฟล์ตรงตัวสเปก (styles:1027) |
| 17 | HTML เปลี่ยนเฉพาะที่อนุญาต (§6) | **PASS*** | ตรวจได้ครบตามบัญชี: (ก) `hero-mark` หายทั้ง HTML/CSS → `.axis-stage-word` `<p>` ตำแหน่งเดิม (b) `figure.stage-panel` แทรกหลัง `.hero-cta` ก่อน `.hero-codeblock` (ลำดับ hero ในโค้ดเพิ่มขึ้นต่อเนื่องทุกขั้น) · id/ลำดับ 8 section/anchors/Draft markers (banner, meta, title, header+hero pill, footer caption) ครบเท่าเดิม · JS hooks ครบ (ข้อ 10) · *ข้อจำกัดวิธี: ไฟล์เดิมถูกทับและไม่ได้อยู่ใน git จึงทำ diff บรรทัดต่อบรรทัดกับชุดก่อนไม่ได้ — ตัดสินจากบัญชีอนุญาต + โครง/ข้อความที่ตรวจพบข้างต้น ไม่ใช่ diff สมบูรณ์ |
| 18 | IP/provenance | **PASS*** | `grep -ni mausbot website/` = 0 · ไม่มีรูป/ไอคอน/ฟอนต์/asset ภายนอก (ข้อ 1) · ประโยค provenance ในสเปกมีจริงท้ายเอกสารหลัง §9 (`WEBSITE-UI-SPEC-V2.md:416`) · ผมดูภาพหน้า v2 ทั้ง light/dark ด้วยตา: ไม่มีมาสคอต สีเขียว ป้ายราคา/ดาว หรือชื่อเว็บอ้างอิง · *การเทียบเคียงข้างกับเว็บต้นแบบโดยตรง **NOT VERIFIED** ฝั่งผม (ไม่ได้เปิดเว็บอ้างอิงเทียบ — เป็นส่วนของ Legal/CEO ตามสายงานสเปก) |

## 2. Stage Panel เจาะลึก (โจทย์ข้อ 2)

- **มองเห็นใต้ CTA ทั้งสองธีม:** วัด rect ที่ 1280 — แถว CTA จบที่ y=528, แผงเริ่ม y=560 (ห่าง 32px เป๊ะตามสเปก) สูง 255px; พื้น `rgb(11,11,13)` ทั้ง light และ dark (computed dark ได้ค่าเดียวกัน) ภาพ light/dark ที่ผมดูเองเห็นแผงครบ 3 ขั้น ลูกศร → และ figcaption กำกับว่าเป็นภาพประกอบไม่ใช่ผลรันจริง
- **ลูกศร/stack:** desktop ลูกศร 2 ตัว rect 20×28 สี `rgb(167,139,250)`; ที่ 375/360/320 display:none ทั้งคู่ กริดขั้นละ 1 คอลัมน์ ขั้น 2–3 มีเส้นคั่นบน ไม่มี overflow (`scrollWidth ≤ innerWidth` ทุกความกว้าง)
- **ไม่มี interactive:** `<a>`/`<button>` ใน figure = 0/0 (grep จากมาร์กอัปจริง) — Tab walk รอบนี้ก็ไม่มีขั้นใดตกในแผง

ข้อสังเกต (ไม่ตกเกณฑ์): ที่ viewport สูง 800px แผงเริ่มที่ y=560 สูง 255 จึงเลยขอบล่างหน้าจอไป ~15px — figcaption อยู่ต่ำสุดจึงถูกตัดครึ่งในภาพแรกจอนี้ (เห็นเส้นบนของ caption) แต่ตัวสเปกไม่ได้กำหนดเกณฑ์ "ทั้งแผงต้องอยู่เหนือ fold ที่ 800px" และเลื่อนเพียงเล็กน้อยก็เห็นครบ ผมบันทึกเป็นข้อสังเกตเชิงองค์ประกอบ ไม่ใช่ FAIL

## 3. Regression พฤติกรรมเดิม (โจทย์ข้อ 3)

```
Desktop Tab (1280, light): skip → brand → nav ×6 → btn-primary → text-cta → copy-button(Hero) = 11 ขั้นตรงลำดับเดิม
Mobile 375 N-1: Tab ถึงปุ่มเมนู → Enter เปิด (expanded=true) → Tab ถึง #what → Enter → activeElement = SECTION#what,
  expanded=false, hidden=true, sectionTop=72px (header 67px ไม่บัง) — ไม่หล่นไป BODY
  เปิดใหม่ + คลิก #status → SECTION#status, top=72px เช่นกัน
Escape: focus ปุ่ม → เปิดแล้ว Escape → expanded=false และ activeElement กลับ BUTTON.nav-menu-button
ปุ่มคัดลอก: ประกาศ "คัดลอกแล้ว" ครบ 3 บล็อก (รอบก่อน PASS อยู่แล้ว ไม่ถดถอย)
Console: เปิด capture ก่อนโหลดซ้ำ ทำทุกพฤติกรรมข้างต้น แล้วยังไม่มี uncaught error เลย (entries ว่าง):
  **console errors = []**
```

## 5. ข้อความใหม่เทียบ COPY เดิม (โจทย์ข้อ 5 · วิธีของผมเอง)

ตัดแท็ก+ยุบ whitespace จาก `index.html` แล้วเทียบ: (ก) ข้อความ Stage ทั้ง 7 รายการตรง markup §4.2 ทุกตัวอักษร (รวม figcaption ที่เป็นข้อความใหม่อย่างเดียว segment นี้) — จึงไม่เป็นการอ้างว่า substring ของ COPY ตรงทุกประโยค เพราะหัวข้อขั้นและประโยคขั้น 3 เป็นข้อความประกอบจากชิ้นส่วน COPY ตามตารางที่มาในสเปก §4.2 (ผมเช็กแล้วว่าชิ้นส่วนหลัก เช่น "คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก" และ "ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้" อยู่ใน COPY) (ข) ประโยคเนื้อความเดิมที่สุ่มตรวจ 6 ประโยคหนัก (hero lead, vendor เดียว+ชื่อผู้ให้บริการ, E1 ยังไม่ผ่าน, เงื่อนไขติดตั้ง Get started, standalone MCP, footer contact) ยังตรงต้นฉบับ COPY เป๊ะทุกประโยค (ค) ลำดับ Hero ใหม่เรียงตามสเปก: คำยักษ์ → pill → H1 → lead → CTA → Stage Panel → code block → caption

## รายการที่ยังค้าง (FAIL = ไม่มี)

| รายการ | สถานะ |
|---|---|
| FAIL ของโค้ดเว็บชุดนี้ | **ไม่มี** |
| zoom 200% (§8.14) | NOT VERIFIED (ย่อย) |
| เทียบเคียงเว็บอ้างอิงข้างหน้า (§8.18) | NOT VERIFIED ฝั่งผม — งาน Legal/CEO |
| scan contrast ทั้งหน้าด้วยเครื่องมือมาตรฐาน (§8.12) | NOT VERIFIED — ใช้คำนวณคู่ใช้จริงแทน |
| สถานะ active ของลิงก์ (§8.11) | NOT VERIFIED ย่อย (hover วัดแล้ว) |
| diff เต็มบรรทัดกับชุดก่อน (§8.17) | NOT VERIFIED เชิงวิธี (ไม่มีไฟล์ baseline) — ตรวจตามบัญชีอนุญาตแทน |
| MINOR doc | `website/README.md` แก้ "ไม่มี JS" แล้วในรอบนี้ แต่บรรทัดอ้างสเปกยังชี้ `WEBSITE-UI-SPEC.md` (v1) ควรเติม v2 ในรอบเอกสารหน้า |

## สรุป

**GO-MINOR-FIXES สำหรับ draft v2 ภายในเครื่อง** บนชุด sha `2585b5cb…` / `de28f205…` — โค้ดเว็บไม่มีรายการแก้ ส่วน minor คือหลักฐานที่ยังไม่ได้ปิด (zoom/เทียบเคียง/scan) กับเอกสารอ้างสเปกหนึ่งบรรทัด ซึ่ง CEO ปิดได้โดยไม่ต้องแก้หน้าเว็บ การเผยแพร่จริงยังคงเป็น L5 ของ Owner

ภาพหลักฐาน (เก็บที่โฟลเดอร์ไฟล์เบราว์เซอร์ `wave3v2/`, ไม่ commit): `desktop1280-light-top.png`, `desktop1280-dark-top.png`, `desktop1280-light-panel.png`, `mobile375-light-top.png` — ผมดูภาพทั้งสี่ด้วยตาเองในรอบนี้

---
*QA ผู้ตรวจเดิม (`@qa`) · 2026-12-11 · วัดเองใน Chrome จริงบนเซิร์ฟเวอร์ที่เปิดเองทั้งสองธีม — ไม่ได้แก้ `website/*` ในรอบตรวจ · sha256+wc ของไฟล์นี้รายงานกลับในข้อความ PREP*

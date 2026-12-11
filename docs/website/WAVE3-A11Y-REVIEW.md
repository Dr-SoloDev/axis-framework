# WAVE 3 — Accessibility Review (WCAG 2.2 AA) · เว็บ AXIS Draft

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้เชี่ยวชาญอิสระ แยกจากผู้สร้าง — maker ≠ checker) · **ผู้ตรวจรับรอบ:** CEO
> **วันที่ตรวจ:** 2026-12-11 · **ขอบเขต:** `website/index.html` + `website/styles.css` เท่านั้น — ผู้ตรวจ**ไม่แก้ไฟล์เว็บเอง** (ส่ง fix ให้ frontend ทำตาม)
> **เกณฑ์:** WCAG 2.2 AA · `WEBSITE-VISUAL-DIRECTION.md` §2.3 · `WEBSITE-UI-SPEC.md` §10 (12 ข้อ)
> **ไฟล์ที่ตรวจ (sha256 ตรงปกก่อนเริ่มตรวจ):**
> - `website/index.html` — `1a79405c867fa84b71f8d999b556ada551b8900e4cdcf535788fdc876c25bfce` (301 บรรทัด) ✅ ตรงโจทย์
> - `website/styles.css` — `74208a6f0eea3c406f595c4827a4ebefe6ec9185c99948bdacb553e65b54097f` (881 บรรทัด) ✅ ตรงโจทย์

---

## สรุปคำตัดสิน: 🔴 NO-GO (เฉพาะมิติ accessibility ของ draft)

**เหตุผลหลักข้อเดียวที่ตัดสิน NO-GO:** บนจอกว้าง (desktop) ลิงก์เมนูหลัก 6 ลิงก์**มองเห็นบนจอแต่กดด้วยแป้นพิมพ์ไม่ได้และไม่อยู่ใน accessibility tree** — พิสูจน์ซ้ำได้จากการทดสอบจริง (รายละเอียด BLOCKER-1) เป็นความล้ม WCAG **2.1.1 Keyboard (Critical)** และทำให้เช็กลิสต์ UI-SPEC §10 ข้อ 10–11 ตกด้วย งานแก้เป็นงานเล็ก (เปลี่ยนแพทเทิร์นเมนู) แต่สถานะปัจจุบันใช้จริงกับผู้ใช้คีย์บอร์ด/โปรแกรมอ่านจอไม่ได้ จึงยังไม่ใช่ GO-MINOR-FIXES

| มิติ | ผลรวม |
|:--|:--|
| Contrast ข้อความที่มีความหมาย (1.4.3) | ✅ ผ่านทั้งสองธีม — คำนวณเองทุกคู่ ทุกคู่ใช้งานจริง ≥4.5:1 |
| โครงสร้าง (landmarks/headings/lists/skip/language) | ✅ เกือบทั้งหมด — ยกเว้น nav landmark บน desktop ที่ว่างจาก BLOCKER-1 |
| Keyboard / Focus | 🔴 FAIL — BLOCKER-1 (desktop nav) · ที่เหลือ (skip, FAQ, mobile menu, focus ring) ผ่านจากการทดสอบจริง |
| Motion / Reflow / Text spacing | ✅ ผ่าน (ทดสอบจริงที่ 320px, ~200% zoom, prefers-reduced-motion) |
| Screen reader จริง | ⚠️ **NOT VERIFIED** — ไม่มี NVDA/JAWS/VoiceOver ในเครื่องนี้ ใช้ Chrome accessibility tree แทนได้บางส่วน (ระบุชัดทุกจุด) |
| UI-SPEC §10 (12 ข้อ) | ❌ ตกข้อ 9, 10, 11 (ข้อ 9 = ไม่มีปุ่มคัดลอกตามสเปก — ไม่ใช่ WCAG failure โดยตรง) |

---

## 1. วิธีตรวจและเครื่องมือที่ใช้จริง (ทำอะไรจริง อะไรไม่ทำ)

| วิธี | ใช้จริงหรือไม่ | รายละเอียดที่ทำซ้ำได้ |
|:--|:--|:--|
| อ่านโค้ด + grep | ✅ ทำจริง | `index.html` 301 บรรทัด, `styles.css` 881 บรรทัด อ่านทั้งไฟล์ + grep โครงสร้าง/token/landmark/heading |
| คำนวณ contrast เอง | ✅ ทำจริง | สูตร WCAG relative luminance (`c/12.92` ถ้า `c≤0.04045` ไม่งั้น `((c+0.055)/1.055)^2.4` ต่อช่อง sRGB → `L=0.2126R+0.7152G+0.0722B` → `(L1+0.05)/(L2+0.05)`) จากค่า token ใน `styles.css:7-23` (light) และ `:30-46` (dark) + คำนวณผลผสม `color-mix` จริงทุกสถานะ (ดู §3) |
| เบราว์เซอร์จริง | ✅ ทำจริง | Chrome (`chrome-solocorp-main`, CDP ผ่าน browse relay) เปิด `http://127.0.0.1:8000/` ตอบ HTTP 200 — เซิร์ฟเวอร์ canonical `python3 -m http.server 8000 --bind 127.0.0.1 --directory website`; รอบแรกพอร์ตถูกใช้โดยเซิร์ฟเวอร์เดิม (เนื้อหา sha256 ตรงไฟล์เป๊ะ) เซิร์ฟเวอร์นั้นตายกลางรอบจึงสตาร์ทตัวใหม่เอง ทดสอบเสร็จปิดแล้ว |
| Keyboard จริง (Tab/Enter/Space) | ✅ ทำจริง | กด Tab ไล่ลำดับ อ่าน `document.activeElement` + computed outline ทีละขั้น ทั้ง desktop และ emulation 375px — **นี่คือหลักฐานของ BLOCKER-1** |
| Chrome accessibility tree | ✅ ทำจริง (ไม่ใช่ screen reader) | Playwright ARIA snapshot จาก Chrome — ใช้ยืนยัน landmark/role/name ใน Chrome เท่านั้น |
| Screen reader (NVDA/JAWS/VoiceOver) | ❌ **NOT VERIFIED** | เครื่องนี้ไม่มี AT ตัวใดเลย — ห้ามตีความผล Chrome tree ว่าเท่า SR จริง ทุกจุดที่เกี่ยวกับพฤติกรรม SR ระบุ NOT VERIFIED |
| axe-core / Lighthouse | ❌ ไม่ได้รัน | ไม่มีเครื่องมือติดตั้งในเครื่องและไม่โหลดภายนอก — ผลสแกนอัตโนมัติจึงไม่มีในรอบนี้ (การตรวจใช้ manual + browser แทน) |
| Zoom 200% | ✅ โดยประมาณ | ไม่มี UI zoom จริง — จำลองด้วย CSS viewport 683px (= 1366/2) และ 320px โดยตรง ระบุว่าเป็นการประมาณ |
| Text spacing (1.4.12) | ✅ session test | ฉีด stylesheet ทดสอบในเบราว์เซอร์ session นั้นเท่านั้น (line-height 1.5, letter-spacing 0.12em, word-spacing 0.16em, margin-bottom 2em) แล้วถอดออก — ไฟล์จริงไม่ถูกแตะ |
| Forced colors / iOS Safari / Firefox เก่า | ❌ NOT VERIFIED | ไม่ได้ทดสอบ — จุดที่เกี่ยวข้องระบุไว้รายข้อ |

---

## 2. ตารางตัดสินรายข้อ WCAG 2.2 AA

เกณฑ์ตัวเลข: ข้อความปกติ ≥ **4.5:1** · ข้อความใหญ่ (≥24px หรือ ≥18.66px bold) ≥ **3.0:1** · ส่วนประกอบ UI/focus indicator ≥ **3.0:1** เทียบสีข้างเคียง

| ข้อ | เกณฑ์ | ตัดสิน | หลักฐานย่อ (path:line / ค่าวัด) |
|:--|:--|:--|:--|
| 1.1.1 | Non-text Content | ✅ PASS | ไม่มี `<img>`/`<svg>` ในเนื้อหาเลย (grep = 0) · favicon เป็น data-URI (`index.html:9`) ตกแต่งใน browser chrome ไม่ใช่เนื้อหา ไม่ต้องมี alt · ตัวอักษร/สัญลักษณ์ตกแต่งทุกตัวมี `aria-hidden="true"` (25 จุด เช่น brand-mark `:20`, hero-mark `:47`, step-number `:93`) โดยมีข้อความชื่อข้างเคียงเสมอ · `✓/✕` หน้า Who (`:128-139`) เป็น aria-hidden + หัวข้อกลุ่ม (`:126`, `:135`) บอกความหมายแทน |
| 1.3.1 | Info & Relationships | 🔴 FAIL (เฉพาะ desktop nav) / ✅ ที่เหลือ | Landmarks ครบ: `header:17` (banner), `nav:24` aria-label="เมนูหลัก", `main:43`, `footer:266`, nav ท้ายหน้า `:274` aria-label="นำทางท้ายหน้า" — Chrome tree ยืนยัน (banner/navigation/main/contentinfo/region ชื่อจาก `aria-labelledby` ครบ) · Heading: `<h1>` เดียว (`:49`) → `<h2>` 7 → `<h3>` 16 เรียงไม่ข้ามขั้น (ตรวจจากลำดับ DOM ทั้งไฟล์) · Lists เป็น `<ul>/<ol>/<li>` จริง (status `:155-175`, steps เป็น `<ol>:91`, get-started `<ol>:198`) Chrome tree อ่านเป็น list/listitem ✅ · **แต่บน desktop โครง nav ว่างใน tree** เพราะ BLOCKER-1 (ลิงก์ถูกซ่อนจาก a11y โดย `<details>` ปิด) · ข้อควรระวัง Safari: `list-style:none` (`styles.css:230,362,404,473,756`) เคยลบ semantics ใน WebKit — Chrome ผ่าน, Safari **NOT VERIFIED** (ดูข้อเสนอแนะ S-2) |
| 1.4.1 | Use of Color | 🔴 FAIL | จุดสถานะมีข้อความกำกับ ✅ (dot ในหัวข้อสถานะ `:154`, `:167` มีคำ "ทำแล้ว/ยังไม่ผ่าน" ในบรรทัดเดียวกัน; กลุ่ม Who แยกด้วยหัวข้อข้อความ) — **แต่ลิงก์หลายจุดพึ่งสีอย่างเดียวในสถานะปกติ** ไม่มีเส้นใต้: `.text-cta` (`styles.css:603` `text-decoration:none`, เส้นใต้เฉพาะ hover/focus) เทียบข้อความข้างเคียง accent-vs-muted = **1.18:1 (light) / 1.02:1 (dark)**; `.footer-links a` (`:767`) สี `--muted` ตัวเดียวกับข้อความเอกสารข้างเคียงเป๊ะ (1.00:1); `.nav-link` (`:239,243`) muted-vs-text = **2.99:1 light / 2.61:1 dark** ต่ำกว่าเกณฑ์เทคนิค G183 (≥3:1 เทียบข้อความรอบข้างเมื่อไม่มีเส้นใต้) — รายละเอียดและวิธีแก้ใน MAJOR-1 |
| 1.4.3 | Contrast (Minimum) | ✅ PASS | คำนวณเองครบทุกคู่ใช้งานจริงทั้งสองธีม — ทุกข้อความที่มีความหมาย ≥5.02:1 (ดูตาราง §3) · token ที่อัตราตก (`--faint`, `--accent-2`, `--line`) นิยามไว้แต่**ไม่มีจุดใช้งานกับข้อความที่มีความหมายเลย** (grep: `--faint` ปรากฏเฉพาะนิยาม `:15,:38`; `--accent-2` เฉพาะ `:18,:41`) |
| 1.4.10 | Reflow | ✅ PASS | ทดสอบจริง: viewport 320px → `scrollWidth=320` ไม่มี horizontal scroll ของหน้า; 375px เช่นกัน; ~200% zoom (683px) ไม่มี overflow · `pre` เลื่อนแนวนอน**ภายในตัวเอง** (`styles.css:510` `overflow-x:auto` — ที่ 320px วัดได้ client 252px / scroll 898px) ยอมรับได้ตามข้อยกเว้นเนื้อหาที่ต้องจัด 2 มิติ (code) |
| 1.4.12 | Text Spacing | ✅ PASS | โครงสร้าง: ไม่มี fixed height ตัดข้อความ (มีแต่ `min-height` ทั้งไฟล์; fixed height มีเฉพาะ mark ตกแต่ง `:202,:264,:329,:372` และ visually-hidden `:86`) · ทดสอบ session-override (§1) ที่ 800px: หน้าไม่ overflow แนวนอน, ไม่พบองค์ประกอบเนื้อหาที่ถูกตัด |
| 2.1.1 | Keyboard | 🔴 FAIL (Critical) | ทดสอบจริง desktop: Tab จาก brand (ตัวที่ 2) **ข้ามลิงก์ nav ทั้ง 6 ตัว** ไปปุ่ม Hero เลย ทั้งที่ลิงก์แสดงบนจอสูง 44px · `.focus()` โปรแกรมบนลิงก์ nav ไม่ติด · เปิด `<details>` ใน session แล้ว Tab ถึงทันที → ต้นเหตุชัด (BLOCKER-1) · ส่วนอื่นผ่าน: skip เป็น Tab แรก, FAQ เปิด/ปิดด้วย Enter/Space จริง, เมนูมือถือเปิดด้วย Enter แล้ว Tab ต่อถึงลิงก์แรกจริง, ไม่มีกับดักคีย์บอร์ด (ไม่มี JS ในหน้าเลย — `<script>` = 0) |
| 2.4.1 | Bypass Blocks | ✅ PASS | skip link เป็น element แรกใน `<body>` (`index.html:13`) → `#main`, `main tabindex="-1"` (`:43`) — ทดสอบจริง: Tab แรกได้ skip-link, Enter แล้ว focus ย้ายไป `MAIN#main` จริง |
| 2.4.2 | Page Titled | ✅ PASS | `<title>AXIS — Draft (ยังไม่เผยแพร่)</title>` (`index.html:8`) บอกชื่อหน้าและสถานะ draft |
| 2.4.3 | Focus Order | 🔴 FAIL (ผลจาก BLOCKER-1) | ลำดับที่มองเห็น ≠ ลำดับที่ Tab ถึงบน desktop: ลิงก์ nav ที่มองเห็นไม่อยู่ในลำดับเลย (หลักฐาน §1) · นอกนั้นลำดับ DOM สมเหตุสมผล (วัดจริง: skip → brand → Hero CTA → text-cta → pre → FAQ summaries → CTA ท้าย → footer links) |
| 2.4.6 | Headings & Labels | ✅ PASS | หัวข้อสื่อความหมายตรงเนื้อหา (รวมขั้นที่ 1–5 ในข้อความหัวข้อเอง) · `<summary>` FAQ เป็นคำถามเต็มประโยค · 2 nav แยกชื่อชัด "เมนูหลัก" / "นำทางท้ายหน้า" (Chrome tree ยืนยัน) · ปุ่มเมนูมือถือมีชื่อเข้าถึงได้ "เมนูนำทาง" (`.visually-hidden` `:28`) |
| 2.4.7 | Focus Visible | ✅ PASS* | วัดจริง computed style: ทุกตัวที่ Tab ถึงมี `outline: 2px solid accent; outline-offset: 2px` (กฎกลาง `styles.css:76-79`) — skip/brand/btn/text-cta/FAQ summary/footer links วัดได้ตรงกัน · *ข้อยกเว้น 2 จุด: `<pre>` ใน code block เป็น tab stop ใน Chrome (scrollable region) ได้ outline แบบ auto เริ่มต้นของ browser หนา 1px ไม่ใช่ 2px accent ของเว็บ (เห็นชัด ผ่าน AA แต่ไม่สม่ำเสมอ — MAJOR-3) · `main:focus{outline:none}` (`:81`) เป็นแพทเทิร์นที่ยอมรับกันทั่วไปเพราะ skip-link เองมี ring ชัดก่อนเปิดใช้งาน (ไม่ใช่ FAIL) |
| 2.5.8 | Target Size (Minimum) | ✅ PASS | WCAG 2.2 AA ขั้นต่ำ 24×24px — วัดจริงทุกตัวที่มองเห็น (desktop Chrome): nav-link สูง 44px กว้าง 81.6–113.8px, ปุ่มหลักสูง 48px, text-cta สูง 48px, FAQ summary สูง 58px กว้าง 740px, footer links สูง 44px, brand สูง 44px, skip-link (เมื่อ focus) 44px · มือถือ (375px): ปุ่มเมนู 44×44px เป๊ะ · เกินเกณฑ์ AA และตรงมาตรฐาน repo 44px (UI-SPEC §6.7) · หมายเหตุ: หน้าไม่มีลิงก์ inline ในย่อหน้าเลย (17 anchors ทั้งหมดเป็น nav/CTA/footer/brand/skip) ข้อยกเว้น inline จึงไม่เกี่ยวรอบนี้ |
| 3.1.1 | Language of Page | ✅ PASS | `<html lang="th">` (`index.html:2`), `<h1 lang="en">` (`:49`) — ตรงหน้าที่ต้องแยก · เศษอังกฤษสั้น ๆ (Pre-release, "Implemented/Pending" ในหัวข้อ `:154,:167`) ไม่ได้ใส่ lang — ตามข้อยกเว้นสเปก (คำเฉพาะสั้น) แต่แนะนำพัน `lang="en"` ให้ (S-4); ตัดสิน 3.1.2 เต็มรูป = NOT VERIFIED กับ SR จริง |
| 4.1.2 | Name, Role, Value | 🔴 FAIL (BLOCKER-1 + สถานะเมนู) | ลิงก์/ปุ่มมีชื่อเข้าถึงได้จากข้อความจริง (Chrome tree ยืนยันชื่อครบ) · ปุ่มเมนูมือถือ (`:26-29`) มีชื่อ "เมนูนำทาง" แต่ **`aria-expanded` ไม่มีเลยทั้งไฟล์** (grep = 0, วัดจริงในเบราว์เซอร์ = `null` ทั้งก่อน/หลังเปิด) — ขัด UI-SPEC §4.4/§10 ข้อ 11 โดยตรง ส่วน `<details>` native จะสื่อสถานะ collapsed/expanded ใน SR แต่ละตัวหรือไม่นั้น **NOT VERIFIED** (ไม่มี SR จริง) · บน desktop ลิงก์ nav ไม่มีใน tree เลย = name/role ไม่ถูก expose (ผลจาก BLOCKER-1) · FAQ `<summary>`: Chrome tree แสดงเป็น generic ชื่อรวมเครื่องหมาย CSS `+`/`−` (`styles.css:676-685`) และไม่เห็น expanded state — พฤติกรรมใน SR จริง NOT VERIFIED |
| — | Motion (prefers-reduced-motion) | ✅ PASS | transition ทั้งหน้าเกิดเฉพาะ `styles.css:69` (a) และ `:73` (summary) · บล็อกปิดท้าย `:879-881` สั่ง `* { transition:none !important; animation:none !important; }` — ทดสอบจริงจำลอง reduce แล้ว computed transition = `none` ทั้งปุ่มหลักและ FAQ summary · ไม่มี `animation` ตกแต่งและไม่มี `scroll-behavior:smooth` ในไฟล์เลย (grep = 0) |

---

## 3. ตาราง Contrast ที่คำนวณเองจาก token จริง (1.4.3 + 1.4.1 + 1.4.11)

ฐาน token: light `styles.css:7-23`, dark `:30-46` · เกณฑ์ข้อความปกติ **4.5** · ใหญ่/UI/focus **3.0**

### 3.1 ข้อความที่มีความหมาย — ผ่านทุกคู่ทั้งสองธีม

| คู่ใช้งานจริง | Light คำนวณได้ | Dark คำนวณได้ | ตัดสิน |
|:--|:--|:--|:--|
| `--text` บน `--bg` (body/h2/ข้อความหลัก) | `#101012`/`#FFFFFF` = **19.01** | `#FCFCFC`/`#000000` = **20.47** | ✅ |
| `--text` บน `--bg-soft` (draft banner, CTA ท้ายหน้า) | **17.74** | **19.29** | ✅ |
| `--text` บน `--panel` (การ์ด/แผงสถานะ/footer bg) | **19.01** | **18.38** | ✅ |
| `--text` บน `--panel-2`/`--hover` (code block, nav active) | **16.69** | **16.57 / 16.21** | ✅ |
| `--muted` บน `--bg` (nav-link, ข้อความรอง) | `#5F5F63` = **6.36** | `#9E9E9E` = **7.84** | ✅ |
| `--muted` บน `--bg-soft` | **5.93** | **7.39** | ✅ |
| `--muted` บน `--panel` (hero-pill, badge บนการ์ดขาว) | **6.36** | **7.04** | ✅ |
| `--muted` บน `--panel-2` (code prompt *, badge) | **5.58** | **6.35** | ✅ |
| **Caption 12.5px** `.footer-caption/.footer-contact` (`styles.css:736-741`) = muted บน `--bg` ของ footer | **6.36** | **7.84** | ✅ (ข้อความปกติ 12.5px ต้อง ≥4.5) |
| `--accent` เป็นลิงก์/eyebrow บน `--bg` | `#6A55D6` = **5.41** | `#A78BFA` = **7.72** | ✅ |
| `--accent` บน `--bg-soft` / บน `--panel-2` (หมายเลขการ์ด*, code-prompt*) | **5.05 / 4.75** | **7.27 / 6.25** | ✅ (*เป็น aria-hidden ตกแต่งอยู่แล้ว แต่ค่าผ่านเผื่อไว้) |
| `--accent-ink` บน `--accent` (ปุ่มหลัก 15px/600, skip-link, step-number) | `#FFFFFF`/`#6A55D6` = **5.41** | `#1D1145`/`#A78BFA` = **6.33** | ✅ |
| ปุ่มหลัก **hover/focus-visible** = ink บนผลผสม `color-mix(text 12%, transparent)` ทับ accent | ผสม = `#5F4DBE` → ink ได้ **6.38** | ผสม = `#B199FA` → ink ได้ **7.23** | ✅ |
| ปุ่มหลัก **active** = ink บนผลผสม 18% ทับ accent | ผสม = `#5A49B3` → ink ได้ **6.91** | ผสม = `#B69FFA` → ink ได้ **7.66** | ✅ |
| ข้อความสำเร็จ `--ok-text` (หัวข้อ "ทำแล้ว" 20px, สัญลักษณ์ ✓) บน `--panel` | `#15803D` = **5.02** | `#4ADE80` = **10.82** | ✅ |
| `--warn` (หัวข้อ "ยังไม่ผ่าน") บน `--panel` | `#B45309` = **5.02** | `#E3B341` = **9.69** | ✅ |
| `--bad` (สัญลักษณ์ ✕) บน `--bg` | `#B91C1C` = **6.47** | `#F06A6A` = **6.97** | ✅ |
| จุดสถานะ `--ok` (non-text dot 7px) บน `--panel` | **3.30** | **10.82** | ✅ ≥3.0 (และมีข้อความกำกับในบรรทัดเดียวกัน จึงไม่พึ่งสี) |

> หมายเหตุปุ่ม hover/active: อัตราระหว่างพื้นผสมกับพื้นเดิม (accent) มีแค่ **1.18/1.28 (light)** และ **1.14/1.21 (dark)** — ตัวอักษรบนพื้นยังอ่านง่าย (ค่าข้างบน) แต่ "การเปลี่ยนสถานะ hover" มองเห็นค่อนข้างจางจากเพดานสี; ไม่ถือเป็น FAIL ของ 1.4.3 (เป็นเพียงข้อเสนอแนะ S-5)

### 3.2 Token สีนิยามไว้เฉย ๆ ไม่มีจุดใช้งานข้อความ — ไม่ใช่ FAIL ของหน้านี้ (แต่เป็นความเสี่ยงถ้านำไปใช้)

| Token | อัตรา (light / dark) | สถานะในโค้ด |
|:--|:--|:--|
| `--faint` | `#8E8E93` บนขาว **3.26** (ตกข้อความปกติ) / บน panel-2 **2.86** (ตกแม้ 3.0) · dark `#767676` บนดำ 4.62 / บน panel 4.15 | grep ทั้งไฟล์: ปรากฏเฉพาะนิยาม `styles.css:15,38` — **ไม่มีการใช้จริง** |
| `--accent-2` (`#7C6CF0`) | ขาวบนพื้น = **3.99** ทั้งสองธีม (ตกข้อความปกติ 4.5) | นิยามอย่างเดียว `:18,:41` ไม่ถูกใช้ |
| `--line` / `--line-soft` | **1.26 / 1.39** บน bg (เส้นตกแต่ง hairline) | ใช้เป็นเส้นแบ่ง/ขอบการ์ดตกแต่งเท่านั้น — ขอบปุ่มหลักใช้ `--accent` (ผ่าน 3.0) จึงไม่ฝ่า Visual Direction §2.3 ข้อ 4 |

### 3.3 ลิงก์ที่ไม่มีเส้นใต้ — อัตราเทียบข้อความข้างเคียง (เกณฑ์ G183 ≥3.0) ← บริเวณที่ FAIL

| ลิงก์ | คู่ที่เทียบ | Light | Dark | ผล G183 |
|:--|:--|:--|:--|:--|
| ลิงก์เนื้อความทั่วไป (สเปก CSS เตรียมไว้ `.prose a` ฯลฯ `styles.css:638-641`) เทียบ `--text` รอบข้าง | accent vs text | **3.51** ✅ | **2.65** ❌ | รอบนี้ไม่มีลิงก์ลักษณะนี้ในหน้า ( latent — ใช้เมื่อเติมลิงก์ในย่อหน้า dark จะตก) |
| `.nav-link` (muted, ไม่มีเส้นใต้ `:243`) เทียบข้อความ `--text` ใน header | muted vs text | **2.99** ❌ (ขาด 0.01) | **2.61** ❌ | ❌ |
| `.footer-links a` (muted, ไม่มีเส้นใต้ `:767`) เทียบข้อความเอกสาร `--muted` ข้าง ๆ | muted vs muted | **1.00** ❌ | **1.00** ❌ | ❌ สีเดียวกันเป๊ะ แยกด้วยตำแหน่งคอลัมน์อย่างเดียว |
| `.text-cta` (accent, ไม่มีเส้นใต้ปกติ `:603`) เทียบ lead `--muted` เหนือขึ้นไป | accent vs muted | **1.18** ❌ | **1.02** ❌ | ❌ |

### 3.4 Focus indicator 1.4.11 — ผ่าน

เส้น `outline:2px solid var(--accent); outline-offset:2px` (`styles.css:77-78`) เทียบพื้นข้างเคียงนอกองค์ประกอบ: light accent บน `--bg` **5.41** / บน `--panel-2` **4.75** / บน `--bg-soft` **5.05** · dark บน `--bg` **7.72** / `--panel` **6.93** / `--panel-2` **6.25** — ทุกค่า ≥3.0 ✅ · กรณีปุ่มหลัก: เส้น outline เป็นสี accent เดียวกับพื้นปุ่ม แต่ offset 2px เว้นช่องให้เห็นสีพื้นหน้า (ขาว/ดำ) คั่นกลาง จึงยังแยกเส้นออกจากทั้งปุ่มและพื้นหลังได้

---

## 4. รายการแก้ไขให้ frontend (จัดลำดับความรุนแรง — ผู้ตรวจไม่แก้เอง)

### 🔴 BLOCKER — แก้ก่อน draft ถูกใช้จริง

**B-1 · เมนูลิงก์หลักบน desktop ใช้แป้นพิมพ์ไม่ได้และไม่อยู่ใน accessibility tree (WCAG 2.1.1, 2.4.3, 4.1.2, 1.3.1)**
- หลักฐาน: โครงสร้าง `index.html:24-39` ห่อเมนูทั้งหมดใน `<details class="nav-details">` ที่**ปิดอยู่** ปุ่ม `<summary>` ถูกซ่อนด้วย `.nav-menu-button{display:none}` บนจอกว้าง (`styles.css:221`) ขณะที่รายการลิงก์ใช้ CSS บังคับแสดง (`styles.css:223-231`) → ใน Chrome ลิงก์สูง 44px มองเห็นบนจอ แต่ Tab ข้ามหมด (ทดสอบจริง: brand → ปุ่ม Hero ทันที; `.focus()` ไม่ติด; ARIA tree ของ nav ว่าง) เปิด details ใน session แล้ว Tab เข้าถึงทันที = ต้นเหตุยืนยันแล้วว่าเป็นพฤติกรรมของ `<details>` ปิด (เนื้อหาใต้ details ปิดถูกซ่อนจาก focus/a11y แม้ CSS ฝั่งผู้แต่งจะบังคับ display ก็ตาม)
- วิธีแก้ที่ทำได้จริง (เลือกอันใดอันหนึ่ง — แนะนำข้อ ก):
  - **ก. (แนะนำ แทนที่แพทเทิร์นทั้งหมด):** เปลี่ยนเป็น `<button type="button" aria-expanded="false" aria-controls="site-nav-list">` + `<ul id="site-nav-list">` ตรง ๆ, จอ >900px แสดงรายการเสมอและซ่อนปุ่มด้วย media query, จอ ≤900px ใช้ inline `<script>` ตามที่ UI-SPEC §6.9 อนุญาตอยู่แล้วให้สลับ `aria-expanded` + ซ่อน/แสดงรายการ (ปิด JS แล้วรายการยังแสดง — fallback ตามสเปก §4.4) เพิ่ม Escape ปิดแล้วคืน focus ที่ปุ่ม
  - ข. แพทเทิร์นเดิมแต่ใส่ `open` เป็นค่าเริ่มต้นและใช้ JS `matchMedia('(max-width:900px)')` ลบ `open` เฉพาะจอแคบ — รับได้เฉพาะถ้ามี JS เสมอ (JS ปิดบน desktop จะเสียอีก จึงไม่แนะนำ)
  - **ห้ามทำ:** คง `<details>` ปิด + CSS บังคับแสดงรายการแบบปัจจุบัน ไม่ว่าจะแก้ค่า display ใด ๆ
- เกณฑ์ตรวจซ้ำหลังแก้: desktop (1366px) Tab ไล่จาก brand ต้องถึงลิงก์ nav ทั้ง 6 ตัวตามลำดับ, ARIA tree ของ nav ต้องมีลิงก์ครบ, ปิด JS แล้วเมนู desktop ยังใช้ได้

**B-2 · ลิงก์ที่พึ่งสีอย่างเดียว ไม่มีเส้นใต้ในสถานะปกติ (WCAG 1.4.1)**
- จุดที่ตก: `.text-cta` (`styles.css:594-620` — ไม่มีเส้นใต้ปกติที่ `:603` มีเฉพาะ hover/focus/active), `.footer-links a` (`:759-770` — เส้นใต้เฉพาะ hover `:770`), `.nav-link` (`:233-250` — ไม่มีเส้นใต้ทุสถานะ `:243`) + กฎลิงก์เนื้อความที่เตรียมไว้ (`:638-641` ไม่มีเส้นใต้ปกติ; dark ตก G183 ที่ 2.65)
- วิธีแก้: ให้เส้นใต้เป็นค่าเริ่มต้นทุกจุดดังกล่าว เช่น เพิ่ม `text-decoration: underline; text-underline-offset: 4px;` ในกฎปกติของ `.text-cta`, `.footer-links a`, `.nav-link` และกลุ่มลิงก์เนื้อความ (`:638-641`) — คง outline focus เดิมไว้ (เส้นใต้ถาวร + สีต่างกันแล้วผ่านทั้ง light/dark โดยไม่ต้องเปลี่ยน token)
- เกณฑ์ตรวจซ้ำ: ทุกหน้าไม่มีลิงก์ข้อความที่แยกจากข้อความรอบข้างด้วยสีอย่างเดียวในสถานะปกติ

### 🟠 MAJOR — ควรแก้ในรอบเดียวกัน

**M-1 · ปุ่มเมนูมือถือขาด `aria-expanded` (4.1.2 + UI-SPEC §4.4/§10-11)** — วัดจริง `null` ตลอด (เปิด/ปิดด้วย Enter/Space ได้จริง, Tab ต่อถึงลิงก์หลังเปิดได้จริง — พฤติกรรมคีย์บอร์ดมือถือผ่าน) · แก้ในแพทเทิร์นเดียวกับ B-1 ข้อ ก (ปุ่ม + `aria-expanded` สลับค่าสถูกต้อง) · ถ้ายังคง `<details>` ไว้ให้ FAQ อย่างเดียว ให้คง native behavior นั้นไว้และไม่ต้องเติม aria-expanded บน summary (การใส่ `aria-expanded` บน `<summary>` ทับ native semantics อาจซ้ำ/ขัดกันในแต่ละ AT — ตัดสินใจเปลี่ยน FAQ เป็นปุ่มด้วยหรือไม่ให้ frontend เสนอกับ CEO พร้อมผลทดสอบ SR จริง)

**M-2 · ไม่มีปุ่มคัดลอกโค้ดตามสเปก §10 ข้อ 9 (ไม่ใช่ WCAG failure โดยตรง)** — ทั้ง 3 code block (`index.html:55-58, 101-103, 192-196`) ไม่มี `<button>` คัดลอกและไม่มี live region เลย (ทั้งไฟล์ไม่มี `<button>` สักตัว) ตัวโค้ดเองอ่านด้วย SR/เลือกข้อความได้ปกติ ข้อความคำสั่งตรง README และเลื่อนภายในบล็อกที่ 320px ได้จริง (ส่วนย่อยอื่นของข้อ 9 ผ่าน) · ทางออกสองทางให้ CEO ตัดสิน: (ก) เติมปุ่ม 44×44px มี `aria-label="คัดลอกคำสั่ง"` + ข้อความ sr-only `aria-live="polite"` ตาม UI-SPEC §6.3 หรือ (ข) แก้สเปกตัดปุ่มคัดลอกออกอย่างเป็นทางการ — ห้ามปล่อยค้างครึ่ง ๆ กลาง ๆ

**M-3 · `<pre>` ใน code block เป็น tab stop ที่ไม่มีสไตล์ focus ของเว็บ (2.4.7 ส่วนขยาย)** — Chrome ทำให้ scrollable `<pre>` (`styles.css:510`) โฟกัสได้อัตโนมัติ วัดจริงได้ outline auto 1px สีอ่อน ไม่ใช่ 2px accent ตามกฎกลาง `:76-79` (ตัวเลือกครอบเฉพาะ `a, button, summary`) · การหยุดตรงนี้มีประโยชน์ (เลื่อนโค้ดด้วยคีย์บอร์ดได้) จึงไม่แนะนำให้ปิด tab stop แต่ให้เพิ่มกฎ `.codeblock pre:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }`

### 🟡 MINOR / ข้อเสนอแนะ

- **S-1 · `brand` มี `aria-label` ทับข้อความที่เห็น** (`index.html:19` ชื่อเข้าถึงได้ "AXIS — กลับไปด้านบนของหน้า" ไม่รวมคำว่า Pre-release ที่มองเห็น) — ไม่ตก 2.5.3 เพราะชื่อขึ้นต้นด้วย "AXIS" แนะนำถอด `aria-label` ออก (ข้อความ AXIS + badge ที่เห็นคือชื่ออยู่แล้ว) หรือเติม Pre-release เข้าไป
- **S-2 · `list-style:none` กับ semantics รายการใน Safari** (NOT VERIFIED) — จุดเกี่ยวข้อง: `.nav-list:230`, `.steps-grid:362`, `.who-list:404`, `.get-started-steps:473`, `.footer-links:756` Chrome tree อ่าน list ถูกต้อง แต่ WebKit มีประวัติลบ semantics เมื่อไม่มี marker · กันไว้ด้วย `role="list"` บน `<ul>/<ol>` และ `role="listitem"` บน `<li>` ของรายการเหล่านี้หลังทดสอบ Safari จริง (ขั้นตอนการเพิ่มหมายเลขขั้นมีข้อความ "ขั้นที่ 1–5" ใน `<h3>` กำกับอยู่แล้ว ความหมายลำดับจึงไม่หายแม้ semantics หลุด)
- **S-3 · หัวข้อคอลัมน์ footer เป็น `<p>` ไม่ใช่ heading** (`index.html:275, 287`) — อ่านเรียงลำดับได้ แต่ผู้ใช้ heading navigation ข้ามหัวข้อเหล่านี้ · พิจารณาเปลี่ยนเป็น `<h2>` (หลัง CTA ท้ายหน้าที่เป็น h2 อยู่แล้ว) ตามการออกแบบ outline ที่ CEO เห็นชอบ
- **S-4 · คำอังกฤษในประโยคไทย** — พัน `lang="en"` ครอบ `(Implemented)` / `(Pending)` (`index.html:154, 167`) เพื่อให้ SR ออกเสียงถูก (3.1.2)
- **S-5 · สัญญาณ hover ของปุ่มหลักจาง** — พื้นผสม hover/active ต่างจากพื้นเดิมเพียง 1.14–1.28:1 (ข้อความยังผ่านเกณฑ์ §3) พิจารณาเพิ่มสัญญาณอื่นตอน hover เช่นคงเส้นขอบ/เพิ่มความเข้มม่านหลัง CEO อนุมัติค่า token ใหม่ (ปัจจุบันตรงสเปก §6.1 เป๊ะ)
- **S-6 · `:has()` ในเบราว์เซอร์เก่า** (`styles.css:809` `.site-nav:has(.nav-details[open])`) — ใช้เฉพาะปรับความกว้างแถบ nav, เบราว์เซอร์ไม่รองรับ (Firefox <121, Safari <15.4) จะเหลือแผงเมนูไม่เต็มแถวแต่ยังเปิด/ใช้ได้ · หลังแก้ B-1 ด้วยปุ่ม+JS จุดนี้จะหายไปเองโดยธรรมชาติ · สถานะ browser เก่า = NOT VERIFIED
- **S-7 · Token ดักไว้** — `--faint` และ `--accent-2` นิยามแต่ไม่ใช้ (ปลอดภัยรอบนี้) แนะนำเติมคอมเมนต์ใน CSS ว่า "ห้ามใช้กับข้อความที่มีความหมาย" กันการนำไปใช้ผิดในรอบถัดไป

---

## 5. ตัดสินซ้ำเช็กลิสต์ 12 ข้อ — UI-SPEC §10

(สเปกกำหนดว่า "ข้อใดไม่ผ่านข้อหนึ่งถือว่าไม่ผ่านทั้งรอบ" — รอบนี้ตก 3 ข้อ)

| # | เกณฑ์ §10 | ตัดสินซ้ำ | หลักฐาน |
|:--|:--|:--|:--|
| 1 | ไฟล์มีจริง เปิดได้ HTTP 200 | ✅ PASS | `ls/sha256sum` ตรงปก + `curl http://127.0.0.1:8000/` = 200 ทั้งรอบแรกและรอบที่ผู้ตรวจสตาร์ทเอง (หมายเหตุความโปร่งใส: เซิร์ฟเวอร์เดิมตายกลางรอบ ผู้ตรวจสตาร์ทตัวใหม่และปิดหลังตรวจ) |
| 2 | Container/breakpoint ตรงสเปก | ✅ PASS | วัดจริงจอ 1346px: padding 24px, header 56px, H1 48px · media query ความกว้างมีเพียง 900px/720px (`styles.css:783,843`) นอกนั้นเป็น color-scheme/reduced-motion · padding 16px ที่ ≤720 (`:844`) ตามโค้ด (วัดตรงที่ 375px ในรอบแรกไม่ได้บันทึกค่า padding — ยืนยันจากโค้ด) |
| 3 | ไม่มี horizontal scroll ที่ 360/320px + zoom 200% | ✅ PASS | วัดจริง 320px: scrollWidth 320 = innerWidth; 375px เช่นกัน; จำลอง zoom 200% (683px) ไม่ overflow เนื้อหาไม่หาย |
| 4 | Type scale + ฟอนต์ระบบ | ✅ PASS | grep `@font-face/@import/fonts.googleapis` = ว่าง · computed ที่วัดจริงตรงตาราง: body 16px (`:58`), skip 12.5/600, nav 14px, ปุ่ม 15/600, footer 12.5px, H1 clamp (วัดได้ 48px ที่จอกว้าง) |
| 5 | Token สองธีมถูกต้อง | ✅ PASS | วัดจริง light (375px emulation) `--accent #6a55d6`; dark (desktop) `--bg #000000 --text #fcfcfc --accent #a78bfa --accent-ink #1d1145` · ค่าที่เหลือตรงตารางสเปก §2 ทุกตัวจาก `:7-23`/`:30-46` · ไม่มีปุ่มสลับธีมในหน้า |
| 6 | กฎห้ามสีไม่มีฝ่าฝืน | ✅ PASS | grep `7dd3fc\|ff6b35` ใน `website/` ว่าง · `--faint` ไม่ถูกใช้กับข้อความใด (นิยามอย่างเดียว) · ข้อความสำเร็จใช้ `--ok-text` (`styles.css:414,431`) · ไม่มีพื้นปุ่มเป็น `--accent-2` · ตาราง §3 ผ่านทุกคู่ |
| 7 | Nav sticky ถูกต้อง | ✅ PASS | วัดจริง: `position:sticky`, สูง 56px, เลื่อนลง 3000px แล้ว header ยัง top=0 · `scroll-margin-top:72px` (`styles.css:121`) ทำงานตามโค้ดทุก section |
| 8 | Hero/การ์ด 3/ขั้น 4 `<ol>`/สถานะ 2 คอลัมน์ | ✅ PASS | นับจากโค้ด+tree: hero mark+pill+H1+lead+CTA ครบลำดับ, การ์ด `<article>` 3 ใบ, ขั้น How เป็น `<ol>` 4 `<li>`, แผงสถานะ 2 article — grid ยุบตาม breakpoint 900/720 ในโค้ด |
| 9 | Code block + ปุ่มคัดลอก aria-live | ❌ FAIL | ข้อความคำสั่งถูกและเลื่อนภายในได้จริง (320px) แต่**ไม่มีปุ่มคัดลอกและไม่มี live region เลย** (ดู M-2) |
| 10 | ปุ่ม CTA + พื้นที่แตะทุกสถานะ | ❌ FAIL | ส่วนพื้นที่แตะและสถานะปุ่มผ่านหมด (วัดจริงทุกตัว ≥44px, ปุ่มหลัก 48px, hover/focus ม่าน 12% + active 18% ตรง CSS `:571-584`, ปุ่มพื้น accent 2 ตำแหน่งข้อความเดียวกัน) — **แต่เงื่อนไข "Tab ไล่ทุก element โต้ตอบได้" ตก** เพราะลิงก์ nav บน desktop Tab ไม่ถึง (B-1) |
| 11 | โครงสร้างคีย์บอร์ด/SR | ❌ FAIL | ผ่าน: skip Tab แรก→`#main` จริง, landmarks มี, H1=1, FAQ เปิด/ปิดด้วยคีย์บอร์ดจริง, `aria-current="page"` มีที่ลิงก์แรก, สัญลักษณ์ตกแต่งมี aria-hidden — **ตก**: nav landmark บน desktop ว่างใน tree, ปุ่มเมนู ≤900px ไม่มี `aria-expanded` |
| 12 | ซื่อสัตย์เนื้อหา + ไม่มีทรัพยากรภายนอก | ✅ PASS (มิติ a11y) | reduced-motion วัดจริงปิด transition ทั้งหมด · ทรัพยากรโหลดอัตโนมัติจากภายนอก = 0 (grep `https?://` เจอเฉพาะข้อความคำสั่งในหน้า, xmlns ใน favicon data-URI และคำแนะนำใน README — ไม่ใช่การโหลด) · ป้าย Pre-release ปรากฏ header/hero/footer · การจับคู่คำอ้างเนื้อหากับ `docs/STATUS.md` เป็นงาน content audit ไม่ได้ตัดสินในรอบ a11y นี้ (NOT VERIFIED ในมิติเนื้อหา) |

---

## 6. สิ่งที่ NOT VERIFIED ในรอบนี้ (ห้ามตีความว่าผ่าน)

1. **Screen reader จริงทุกตัว** (NVDA/JAWS/VoiceOver/TalkBack) — รวมถึง: ลำดับการอ่านกลุ่ม Who เมื่อสัญลักษณ์ `✓/✕` ถูก aria-hidden, การประกาศสถานะเปิด/ปิดของ `<details>/<summary>` (เมนูมือถือ+FAQ), การอ่านชื่อที่มีเครื่องหมาย CSS `+`/`−` ติดมาในชื่อ summary ของ Chrome tree
2. **Safari (macOS/iOS) และ Firefox** — โดยเฉพาะ `list-style:none` ต่อ semantics (`S-2`), พฤติกรรม `<details>` ปิดใต้ CSS บังคับแสดง (อาจต่างจาก Chrome — เป็นเหตุผลเพิ่มเติมที่ไม่ควรพึ่งแพทเทิร์นนี้), `:has()` ในเวอร์ชันเก่า (`S-6`)
3. **axe-core / Lighthouse** — ไม่ได้ติดตั้งหรือรันในเครื่องนี้ (ไม่มีการอ้างคะแนนสแกนใด ๆ ในรายงานฉบับนี้)
4. **Zoom 200% ใน UI จริงของเบราว์เซอร์และ forced-colors mode** — ใช้ viewport 683px จำลองแทน zoom; forced-colors ไม่ได้เปิดทดสอบ (ควรตรวจเพิ่มหลังแก้ B-1 เพราะ outline/focus ในโหมดนั้นพึ่ง forced color ของระบบ)
5. **การแตะสัมผัสจริงบนอุปกรณ์** — วัดขนาดจาก bounding box ของเบราว์เซอร์ desktop/emulation แทนอุปกรณ์จริง

---

## 7. สรุปส่ง CEO

- **Verdict: NO-GO (มิติ accessibility)** — ด้วย BLOCKER-1 เพียงข้อเดียวก็เพียงพอ การทดสอบจริงเป็นหลักฐาน: บนจอกว้างเมนูหลักมองเห็นแต่ Tab ไม่ถึงและไม่อยู่ใน accessibility tree (Chrome) ซึ่งเป็นอุปสรรคตรงต่อผู้ใช้คีย์บอร์ดและโปรแกรมอ่านจอ
- ความคืบหน้าที่ดีและ**ไม่ต้องแก้**: ระบบ token สองธีมและ contrast ของข้อความทุกคู่ใช้งานจริงผ่านเกณฑ์แบบมีระยะเหลือ, โครงสร้าง landmarks/headings/skip-link/language ถูกต้อง, พื้นที่แตะทุกตัว ≥44px, motion/reflow/text-spacing ผ่านการทดสอบจริง
- งานแก้ที่ต้องทำมีขอบเขตชัดและเล็ก: B-1 เปลี่ยนแพทเทิร์นเมนูเป็นปุ่ม+`aria-expanded` (ตามแบบที่ UI-SPEC §4.4/§6.9 กำหนดไว้แล้วตั้งแต่ต้น), B-2 เส้นใต้ลิงก์ถาวร, M-2 ตัดสินปุ่มคัดลอกกับ CEO · หลังแก้ frontend ต้องรันตรวจซ้ำ: Tab desktop ถึง nav ครบ 6 ลิงก์, ARIA tree nav ไม่ว่าง, มือถือเปิด/ปิดเมนูพร้อม `aria-expanded` สลับถูกต้อง, ตรวจ SR จริงอย่างน้อยหนึ่งตัว
- หลังครบ B-1, B-2, M-1 และตรวจซ้ำผ่าน คาดว่าจะขยับเป็น **GO-MINOR-FIXES** ได้ (M-2 ขึ้นกับการตัดสินของ CEO ว่าจะเติมฟีเจอร์หรือแก้สเปก)

---
*Accessibility Auditor (ผู้ตรวจอิสระ) · 2026-12-11 · ตรวจเฉพาะ `website/index.html` (sha256 `1a79405c…bfce`) + `website/styles.css` (sha256 `74208a6f…979f`) — ไม่ได้แก้ไขไฟล์เว็บในรอบตรวจ · ผู้ตรวจรับ: CEO*

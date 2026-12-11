# WEBSITE V2 — Accessibility Review (WCAG 2.2 AA) · ชุดสไตล์ v2 (คำยักษ์ + Stage Panel)

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้ตรวจเดิมแยกจากผู้สร้าง) · **วันที่ตรวจ:** 2026-12-11 · **ผู้ตรวจรับ:** CEO
> **เกณฑ์:** WCAG 2.2 AA · `WEBSITE-UI-SPEC-V2.md` §2/§7/§8 · เกณฑ์ regression จาก `WAVE3-A11Y-REVIEW.md` + `WAVE3-A11Y-REVERIFY.md` + `WAVE3-A11Y-N1-RECHECK.md`
> **SHA gate (เทียบตอนเริ่มและตอนจบ — ตรงทั้งสองครั้ง):** `index.html` = `2585b5cb4ba05d3ef6d3fee78844234db6bc7ebafc7bafa3ddd753ffd501782b` (429 บรรทัด) · `styles.css` = `de28f205e6265eaf1098e8069e83ca72b6cf9ca0c78c2bd2cd1ba25fea4ad8b5` (1028 บรรทัด)

## สรุปคำตัดสิน: 🟢 GO — สำหรับ draft v2 ชุด sha นี้ (มิติ accessibility เฉพาะขอบเขตที่วัดได้)

ไม่มีรายการแก้โค้ดเว็บเหลือจากรอบนี้: contrast ทุกคู่ใช้งานจริงผ่านทั้ง light/dark รวม Stage Panel (คำนวณเอง ไม่คัดลอกตารางสเปก), คำยักษ์เป็น decorative จริง, Stage Panel ไม่สร้างปัญหาเชิง semantics/focus, และพฤติกรรมเดิมทุกจุด (nav, N-1, Escape, คัดลอก, underline, focus, target, motion) วัดซ้ำแล้วไม่ถดถอย · **เงื่อนไขก่อนเผยแพร่จริง (ไม่ใช่การแก้โค้ด draft):** ยืนยัน zoom 200% โดยตรง 1 จุด (§14) และ CEO ยอมรับรายการ NOT VERIFIED ที่ค้าง (§7) — การเผยแพร่เป็นอำนาจ L5 Owner ตามเดิม

> ความโปร่งใสเรื่องเซิร์ฟเวอร์: พอร์ต 8000 มีเซิร์ฟเวอร์ canonical (`http.server --directory website`) รันอยู่ก่อนรอบตรวจและคืนเนื้อหา `curl | sha256sum` ตรง gate เป๊ะ — ผู้ตรวจใช้เซิร์ฟเวอร์นั้นวัดและไม่ปิดของเซิร์ฟเวอร์อื่น (แตกต่างจากรอบก่อนที่เปิด/ปิดเอง)

---

## 1. Contrast — คำนวณเองจาก token/computed จริง (เกณฑ์: ปกติ ≥4.5 · ใหญ่ ≥3.0 · non-text/focus ≥3.0)

วิธี: สูตร WCAG relative luminance จากค่า hex ใน `styles.css` ชุด v2 (`:7-38` light/stage, dark `:42-63`) และยืนยันด้วย computed สีจาก Chrome จริงทั้งสองธีม (ค่าตรงกันทุกจุดที่วัด) · ผลผสม `color-mix` คำนวณแบบ alpha composite ต่อช่อง sRGB

### 1.1 คู่ใช้งานทั่วไป (เดิม — token hex คงค่าเดิมจาก v1 ทุกตัว)

| คู่ | Light (คำนวณเอง) | Dark (คำนวณเอง) | เกณฑ์/ขนาด | ผล |
|:--|:--|:--|:--|:--|
| text/bg (body/H1) | 19.01 | 20.47 | ปกติ 4.5 | ✅ |
| text/panel · text/panel-2 | 19.01 · 16.69 | 18.38 · 16.57 | ปกติ 4.5 | ✅ |
| muted/bg (nav/footer/caption 12.5px) | 6.36 | 7.84 | ปกติ 4.5 | ✅ |
| muted/bg-soft · muted/panel · muted/panel-2 | 5.93 · 6.36 · 5.58 | 7.39 · 7.04 · 6.35 | ปกติ 4.5 | ✅ |
| accent/bg (ลิงก์/eyebrow/text-cta/คำยักษ์) | 5.41 | 7.72 | ปกติ 4.5 (คำยักษ์ใหญ่ 56–120px เกณฑ์ 3.0) | ✅ |
| accent/bg-soft · accent/panel | 5.05 · 5.41 | 7.27 · 6.93 | ปกติ 4.5 | ✅ |
| accent/panel-2 (หมายเลขการ์ด aria-hidden; text-cta hover บนพื้น hover ค่าเทียบเท่า) | **4.75** | **6.25** | ปกติ 4.5 | ✅ (ต่ำสุดของรอบนี้ — ดูหมายเหตุ) |
| ปุ่มหลัก ink/accent (15px/600) | 5.41 | 6.33 | ปกติ 4.5 | ✅ |
| ปุ่มหลัก hover ม่าน 12% (ผสม `#5F4DBE`/`#B199FA`) | 6.38 | 7.23 | ปกติ 4.5 | ✅ |
| ปุ่มหลัก active ม่าน 18% (ผสม `#5A49B3`/`#B69FFA`) | 6.91 | 7.66 | ปกติ 4.5 | ✅ |
| text-cta hover: accent บนพื้น hover | 4.75 (=panel-2) | 6.11 | ปกติ 4.5 (15px/600 ไม่ใช่ large) | ✅ |
| text-cta active: text บน panel-2 | 16.69 | 16.57 | ปกติ 4.5 | ✅ |
| ok-text/panel · warn/panel · bad/bg | 5.02 · 5.02 · 6.47 | 10.82 · 9.69 · 6.97 | ปกติ 4.5 | ✅ |
| Focus outline accent เทียบ bg/panel-2/noise ข้างเคียง | 5.41 · 4.75 | 7.72 · 6.25 | non-text 3.0 | ✅ |
| ขอบปุ่มรอง `--muted` บน bg (boundary) | 6.36 | 7.84 | non-text 3.0 | ✅ |

### 1.2 คู่เฉพาะ Stage Panel (พื้นคงที่ทั้งสองธีม — วัด computed ซ้ำทั้ง light และ dark ได้ค่าเดียวกัน)

| คู่ (ขนาดตัวอักษร) | ค่าสี | คำนวณเอง | ผล |
|:--|:--|:--|:--|
| หัวข้อขั้น 16px/650 `--stage-text` บน `--stage-bg` | `#FCFCFC`/`#0B0B0D` | 19.17 | ✅ (>4.5) |
| ข้อความขั้น 14px + figcaption 12.5px `--stage-muted` บน `--stage-bg` | `#9E9E9E`/`#0B0B0D` | 7.34 | ✅ |
| code ในขั้น 3 13px mono `--stage-code` บน `--stage-bg` | `#FCFCFC`/`#0B0B0D` | 19.17 | ✅ |
| ลูกศรคั่นขั้น 20px (ตกแต่ง aria-hidden) `--stage-accent` บน `--stage-bg` | `#A78BFA`/`#0B0B0D` | 7.23 | ✅ (เกินเกณฑ์แม้ตีเป็นข้อความ) |
| ตัวเลขวงขั้น 14px/700 (aria-hidden) `--stage-accent-ink` บน `--stage-accent` | `#1D1145`/`#A78BFA` | 6.33 | ✅ (14px bold ไม่ถึงเกณฑ์ large จึงต้อง ≥4.5 — ผ่าน) |
| เส้นขอบแผง `--stage-line` บน `--stage-bg` (ตกแต่ง ไม่ใช่ข้อความ/boundary ของ interactive) | `#26262B`/`#0B0B0D` | 1.31 | ✅ ใช้ตามหน้าที่ตกแต่งเท่านั้น (ในแผงไม่มี interactive — วัดแล้ว 0 ชิ้น) |
| (ตรวจยืนยันกฎห้าม) `--accent` ธีมสว่าง `#6A55D6` บน `--stage-bg` | — | 3.64 | ❌ ถ้าใช้ — แต่ grep บล็อก `.stage-*` ไม่พบ `var(--accent)` จริงเลย (เฉพาะ `--stage-accent`) ✅ ไม่ฝ่าฝืน |

### 1.3 ข้อสังเกตเชิงเอกสาร (ไม่กระทบโค้ด)

- สเปก §7 ตารางบรรทัด accent/panel-2 ฝั่ง dark เขียน **6.35** แต่คำนวณซ้ำได้ **6.25** (6.35 คือค่าของ muted/panel-2 ฝั่ง dark) — ยังผ่านเกณฑ์ 4.5 อยู่มาก ตัวเลขที่ถูกต้องตามสูตรคือ 6.25 ให้แก้เอกสารสเปกเพื่อไม่ให้รอบถัดไปอ้างผิด
- Token ที่เคยตกเกณฑ์ (`--faint` light 3.26, ขาวบน `--accent-2` 3.99) ยังคงนิยามไว้แต่ **ไม่มีการใช้จริง** (grep `var(--faint)`/`var(--accent-2)` = 0 ทั้งไฟล์) และไม่มี `opacity<1` กับข้อความ — กฎห้าม §7 ข้อ 1–3, 5–7 ไม่ถูกฝ่าฝืน

ตัดสินข้อ 1 (contrast): **✅ PASS ทั้งสองธีม ทุกคู่ใช้งานจริง** — คู่เสี่ยงต่ำสุดคือ accent บน panel-2/hover ฝั่ง light ที่ 4.75:1 (ยังเหนือเกณฑ์ 0.25) ซึ่งส่วนใหญ่เป็นองค์ประกอบ aria-hidden ตกแต่ง

---

## 2. คำยักษ์ AXIS (`.axis-stage-word`) — ✅ PASS

| ประเด็น | หลักฐานวัดจริง |
|:--|:--|
| เป็น decorative จริง | `<p class="axis-stage-word" aria-hidden="true">AXIS</p>` (`index.html:45`) · computed 1280px: 120px/800, สี accent (light `rgb(106,85,214)` / dark `rgb(167,139,250)`) · `tabIndex=-1` (ไม่ใช่ tab stop) |
| ไม่อยู่ในชื่อที่เข้าถึงได้ซ้ำ | Chrome ARIA snapshot แสดงเป็น `paragraph [aria-hidden] "AXIS"` ใต้ region ก่อน pill — เป็นโหนดที่ AT ข้าม (annotation ของ tree ไม่ใช่ชื่อที่อ่าน) และไม่มี heading ใดชื่อ AXIS ซ้ำ |
| ไม่กระทบ heading order | นับ heading ทั้งหน้า (วัดจริง): `<h1>` = 1 ตัวเท่าเดิม, ลำดับ H1→H2→H3… ไม่ข้ามขั้นและไม่มี heading จากคำยักษ์/Stage |
| H1 ยังเป็นชื่อหลัก | H1 "One Axis, Multiple Identities." เป็น heading เดียวระดับ 1 (52px ที่ 1280px / 34px ที่ 360–375px วัด computed จริง) |

## 3. Stage Panel semantics — ✅ PASS

| ประเด็น | หลักฐานวัดจริง |
|:--|:--|
| figure/figcaption สัมพันธ์ถูก | Chrome tree: `figure "ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง"` — ชื่อ figure มาจาก `<figcaption>` (`index.html:73`) ตรงตัวอักษร |
| อ่านเรียง 1→2→3 | ลำดับ DOM/tree: ขั้น1 (หัวข้อ+ข้อความ) → ขั้น2 → ขั้น3 ตามลำดับ; ตัวเลขวงและลูกศรเป็น `[aria-hidden]` ทั้งหมด (tree ยืนยัน) — ลำดับสื่อด้วยลำดับการอ่านเอง ไม่พึ่งสี/ตำแหน่ง |
| ไม่สร้าง heading order เพี้ยน | หัวข้อขั้นเป็น `<p class="stage-step-title">` ไม่ใช่ heading (เจตนาตามสเปก §4.2) — heading outline ทั้งหน้าไม่เปลี่ยน |
| ไม่มี interactive ซ่อน | วัด `figure.querySelectorAll('a,button,summary,[tabindex]')` = **0 ชิ้น** และ Tab walk จริงข้ามแผงทั้งแผง (text-cta → ปุ่มคัดลอกบล็อก Hero ทันที) |
| สไตล์ตามสเปก | computed: พื้น `rgb(11,11,13)` ทั้งสองธีม, radius 16px, padding 24px (16px ที่ ≤720px วัดที่ 375/360/320px), shadow ตรง `--stage-shadow`, ที่ ≤720px โครง 1 คอลัมน์และลูกศร `display:none` (วัดจริง) |

ข้อเสนอแนะระดับเอกสาร (ไม่ถือเป็น FAIL): ตัวเลขขั้นถูก aria-hidden ตาม markup ที่สเปกล็อกไว้ — SR จึงรับลำดับจากตำแหน่งการอ่านแทนตัวเลข ซึ่งเพียงพอใน Chrome tree รอบนี้; หาก CEO ต้องการความชัดเชิง SR เพิ่มในอนาคต ให้แก้ที่สเปกก่อน ไม่ใช่ให้ frontend แต่งเอง

## 4. พฤติกรรมเดิมที่ห้ามถดถอย — วัดซ้ำครบ ✅ ไม่ถดถอย

| พฤติกรรม | ผลวัดรอบนี้ |
|:--|:--|
| Nav desktop Tab ครบ (1280px) | brand → ลิงก์ nav 6 ตัวตามลำดับ → ปุ่มหลัก → text-cta → ปุ่มคัดลอก → `<pre>` → ปุ่มคัดลอกถัดไป; ทุกขั้น outline `2px accent` วัด computed ได้ |
| Mobile toggle `aria-expanded` สองสถานะ (375px) | ปิด `"false"`+hidden/inert → Enter เปิด `"true"`+แสดง → วัดได้ทั้งสองสถานะ |
| N-1: Enter ที่ลิงก์ในแผง → โฟกัสปลายทาง | Enter ที่ "สถานะปัจจุบัน" → `activeElement = SECTION#status`, `aria-expanded="false"`, hidden=true, ขอบบนปลายทาง 72px ไม่ถูก header บัง |
| Escape คืนโฟกัส | Escape ขณะเปิด → ปิดแผงและ `activeElement` กลับปุ่มเมนู |
| ปุ่มคัดลอก + aria-live (ทั้ง 3 บล็อก) | Enter จริงทีละบล็อก: live region ประกาศ **"คัดลอกแล้ว"** ครบ 3 บล็อก (Hero/How/Get started — บล็อก 1 วัดในรอบ desktop, บล็อก 2–3 วัดซ้ำอีกรอบ) |
| Link underline cues 3 กลุ่ม | computed `underline` ที่ `.nav-link`, `.text-cta`, `.footer-links a` ทั้ง light (1280px) และ dark (1280px emulation) |
| Focus-visible ทุก interactive | outline 2px accent offset 2px วัดได้ใน Tab walk (nav/ปุ่มคู่/ปุ่มคัดลอก/pre) · คำยักษ์ไม่ใช่ interactive และไม่อยู่ในลำดับ Tab |

## 5. Target size / Reflow / Motion

| ประเด็น | ผลวัดจริง |
|:--|:--|
| ปุ่มคู่ Hero | สูง **48px เท่ากันเป๊ะ** ทั้ง desktop และ mobile (วัด bounding box ที่ 1280/375/360/320px) · ปุ่มรอง computed: พื้น transparent, ขอบ 1px `--muted`, radius 999px, ฟอนต์ 15px/600, underline คงเดิม |
| ปุ่มเมนู/คัดลอก/ลิงก์ | ปุ่มเมนูและปุ่มคัดลอก (3 ตัว) 44×44px ตาม CSS เดิม · สแกน interactive ที่มองเห็นทั้งหมด: desktop 25 ตัว / mobile ปิดเมนู 20 ตัว / เปิดเมนู 26 ตัว — **ไม่มีตัวใดสูงต่ำกว่า 44px** (เกณฑ์ sweep ที่ใช้: height<44 หรือ width<24) |
| Reflow | ที่ 375 / 360 / 320px: `scrollWidth == innerWidth` ทุกความกว้าง ไม่มี horizontal overflow ของหน้า (Stage ยุบ 1 คอลัมน์ ลูกศรซ่อนตามสเปก) |
| Reduced motion | emulation reduce: computed `transition=none` ที่ปุ่มหลัก/ปุ่มรอง/ปุ่มเมนู/ปุ่มคัดลอก/Stage Panel · ทั้งไฟล์ไม่มี `animation` ตกแต่ง (grep พบเฉพาะบล็อก reduced-motion ท้ายไฟล์) |

## 6. เช็กลิสต์ §8 ของสเปก v2 (เฉพาะส่วน a11y — ตัดสินรายข้อ)

| # | เกณฑ์ | ตัดสิน | หลักฐานย่อ |
|:--|:--|:--|:--|
| 1 | ไฟล์จริง + ไม่มี asset ภายนอก | ✅ PASS | sha gate ตรง + served 200 · grep asset (`<img/<svg/@font-face/url(/@import`) ว่าง · `https?://` เหลือเฉพาะ favicon data-URI/text คำสั่ง (ไม่ใช่การโหลด) |
| 2 | Token v2 ตรงสเปก | ✅ PASS | computed ทั้งสองธีม: stage tokens ค่าคงที่เท่ากัน (`#0B0B0D` ฯลฯ), accent light `#6A55D6`/dark `#A78BFA` · radius vars ตรง · บล็อก stage ไม่มี `var(--accent)` |
| 3 | Hero + คำยักษ์ | ✅ PASS | นับ `.axis-stage-word`=1 เป็น `<p aria-hidden>`, `<h1>`=1, `hero-mark`=0 ทั้ง HTML/CSS · วัด 120px (1280px) / 56px (360px) ไม่ล้น |
| 4 | Type scale v2 | ✅ PASS | วัด H1 52px (1280px) / 34px (360px), คำยักษ์ตามข้อ 3, ฟอนต์ภายนอก grep ว่าง |
| 5 | Hero spacing + ปุ่มคู่ | ✅ PASS | `.hero` padding วัด 48/40 · ปุ่มคู่สูง 48px เท่ากันทุกจอ · ปลายทาง `#get-started`/`#status` เดิม (snapshot) · ปุ่มรอง pill ขอบ muted+underline วัด computed |
| 6 | Stage Panel เนื้อหา | ✅ PASS (มิติ a11y) | เทียบ markup กับสเปก §4.2 ตรง ทีละขั้นรวม figcaption · ไม่มี `<a>/<button>` ใน figure (วัด 0) · เลขในแผงมีเฉพาะขั้น 1/2/3 · การตัดสิน claim/IP เชิงเนื้อหาเป็นของ Legal ไม่ตัดสินซ้ำในรอบนี้ |
| 7 | Stage สไตล์/motion | ✅ PASS | พื้น/radius/shadow/padding วัดตรงทั้งสองธีม · ≤720px 1 คอลัมน์ ลูกศรซ่อน · ไม่มี animation ใหม่ |
| 8 | Radius การ์ด 16px | ✅ PASS | computed `.card/.step-card/.status-panel`=16px, `.codeblock`=10px, `.copy-button`=8px |
| 9 | Nav ไม่ถดถอย | ✅ PASS | Tab walk ครบ + toggle/Escape/scroll-margin (ปลายทาง 72px) วัดซ้ำในรอบนี้ (§4) |
| 10 | ปุ่มคัดลอก/JS ไม่ถดถอย | ✅ PASS | กดจริง 3 บล็อก ประกาศครบ (§4) · inline script ยัง 1 บล็อกเดิม (`index.html:307-394` โดยประมาณ) ไม่มี `src=` |
| 11 | เส้นใต้ + focus ทุกจุด | ✅ PASS | underline computed ทั้งสองธีม · outline ทุกขั้นใน Tab walk · skip Tab แรก (วัดรอบนี้ที่ 375px ได้ `skip-link`) |
| 12 | Contrast ทุกคู่ | ✅ PASS | คำนวณเองครบ (§1) · `--faint`/`--accent-2` ไม่ถูกใช้จริง (grep=0) — มีข้อสังเกตตัวเลขเอกสารสเปก 1 จุด (§1.3) |
| 13 | สีต้องห้าม = 0 | ✅ PASS | grep `009957\|7dd3fc\|ff6b35` ว่างทั้งสองไฟล์ |
| 14 | Responsive ไม่มี h-overflow | ✅ PASS* | วัดจริง 320/360/375px ไม่มี overflow + breakpoints มีเฉพาะ 900/720 (grep) — *ส่วน zoom 200% ไม่ได้วัดโดยตรงในรอบนี้ (อนุมานจากพฤติกรรมที่ 320px ซึ่งแคบกว่า 200% ของจอทั่วไป) จัดเป็นเงื่อนไขยืนยันก่อนเผยแพร่ด้านล่าง |
| 15 | พื้นที่แตะ ≥44px | ✅ PASS | sweep ทั้งหน้า desktop+mobile ไม่มีตัวเตี้ยกว่า 44px (§5) |
| 16 | Reduced motion | ✅ PASS | emulation วัด transition=none ครบทุกกลุ่มปุ่ม (§5) |
| 17 | โครงสร้างที่อนุญาต | ✅ PASS (มิติ a11y) | diff เชิงโครงสร้างที่ตรวจได้: `.hero-mark`→คำยักษ์, เพิ่ม `figure.stage-panel` ก่อน code block, Draft markers (title/banner/badge/pill/footer caption) อยู่ครบ · การเทียบ diff ทั้งไฟล์กับชุดก่อนหน้าโดยตรงทำไม่ได้เพราะไฟล์ชุดเดิมถูกเขียนทับแล้ว (ไม่มี base ใน git) — ประเด็น provenance นี้เป็นของ Legal/QA |
| 18 | IP/provenance | — ไม่ตัดสินในรอบ a11y | เป็นขอบเขต Legal (`WEBSITE-UI-SPEC-V2-LEGAL-REVIEW.md`) · ส่วนที่เกี่ยว a11y (ไม่มี asset ภายนอก) ผ่านตามข้อ 1 |

## 7. รายการ NOT VERIFIED ที่ยังคงค้าง (ห้ามตีความว่าผ่าน)

1. **Screen reader จริงทุกตัว** (NVDA/JAWS/VoiceOver/TalkBack) — รอบนี้ใช้ Chrome accessibility tree เท่านั้น: การประกาศชื่อ figure จาก figcaption, การข้ามคำยักษ์, การอ่านลำดับขั้นใน Stage Panel และ live region ปุ่มคัดลอกใน SR จริงยังไม่ได้ทดสอบ
2. **Safari / Firefox** — พฤติกรรม `hidden`/`inert`/`focus(preventScroll)` ของเมนู, การใช้ `color-mix`, และการอ่าน figure/semantics ต่าง browser ไม่ได้ทดสอบ
3. **axe-core / Lighthouse** — ยังไม่ได้รัน (ไม่มีติดตั้งในเครื่อง; ไม่มีการอ้างคะแนนสแกนใด ๆ)
4. **No-JS รันจริง** — fallback เมนู (รายการแสดงเมื่อไม่มี JS) ตรวจจากโค้ดตามรอบก่อน ไม่ได้ปิด JS รันจริงในรอบนี้
5. **Zoom 200% โดยตรง** — วัดที่ 320/360/375px แทน (แคบกว่า-equivalent ของ zoom 200% บนจอทั่วไป) แต่ไม่ได้สั่ง zoom จริงของเบราว์เซอร์

## สรุปส่ง CEO

Draft v2 ชุด sha นี้ **GO ในมิติ accessibility** — contrast ผ่านทุกคู่ที่คำนวณเอง (ต่ำสุดที่มีความหมาย 4.75:1 ที่ accent บน panel-2 ฝั่ง light), คำยักษ์และ Stage Panel ไม่กระทบโครงสร้าง/focus/heading, และ regression ทั้งชุดจาก WAVE3 (nav/N-1/Escape/copy/underline/target/motion/reflow) วัดซ้ำแล้วไม่ถดถอย · รายการแก้โค้ดเว็บ: **ไม่มี** · งานค้างก่อนเผยแพร่มีเฉพาะ (ก) แก้ตัวเลขในเอกสารสเปก §7 (dark accent/panel-2 6.35→6.25) (ข) ยืนยัน zoom 200% โดยตรง (ค) CEO ยอมรับ/สั่งตรวจเพิ่มรายการ NOT VERIFIED ใน §7 — การเผยแพร่จริงยังคงเป็น L5 Owner

---
*Accessibility Auditor · 2026-12-11 · วัดเองใน Chrome จริง + คำนวณเองทุกคู่ — ไม่ได้แก้ `website/*` ในรอบตรวจ · ผู้ตรวจรับ: CEO*

# WAVE3-QA-REVERIFY — ตรวจซ้ำเฉพาะรายการที่ตก (R1–R3, §10 ข้อ 9/10/11)

> **ผู้ตรวจ:** `@qa` ผู้ตรวจเดิมจาก `docs/website/WAVE3-QA-REVIEW.md` (ไม่ใช่ผู้สร้างงานแก้) · **ผู้ตรวจซ้ำรายงาน:** CEO
> **ขอบเขต:** ตรวจเฉพาะจุดที่ตกในรอบก่อน + regression ขั้นต่ำ ไม่ตรวจเนื้อหา/copy ใหม่ทั้งหน้า ไม่แก้ `website/*`
> **เกณฑ์:** รีวิวเดิมของผม (R1–R3, D2–D7 ที่ยอมรับแล้วยังยึดเดิม) + `WEBSITE-UI-SPEC.md` §10 · คำตัดสิน CEO ใหม่: inline `<script>` สำหรับเมนู+คัดลอกได้รับอนุญาต (supersedes ข้อห้าม no-JS เดิม)
> **ไม่ใช่คำตัดสินเผยแพร่** — เผยแพร่จริงเป็น L5 ของ Owner

## คำตัดสินสรุป

**GO-MINOR-FIXES สำหรับ draft ภายใน ชุด sha นี้** — R1, R2, R3 และ §10 ข้อ 9/10/11 ที่เคยตก ตอนนี้ **PASS ทุกข้อจากหลักฐานที่ผมเปิด Chrome วัดเอง** ไม่มี FAIL ของเว็บเหลืออยู่ รายการค้างเป็นเพียง minor doc (README บรรทัด "ไม่มี JS" ล้าสมัย ซึ่ง CEO รับทราบแล้วและโจทย์รอบนี้กำหนดว่าไม่ให้ตก verdict เว็บ) กับ NOT VERIFIED เชิงขอบเขตที่แจกแจงข้างล่าง

## Sha gate

ตอนเริ่มตรวจ รันเอง:

```
f7716b4ec6db47ef47882784c92583e5faff1295263e54ef99f28a02ba4d72cc  website/index.html   (396 บรรทัด, 35045B)
6f3ca4d19166706ccd9cdacfe748c6724685403b5e068f38136a578d672878f4  website/styles.css   (920 บรรทัด, 18247B)
6d27ec8ae74226668d950231d391ee1bddbc2ed6f383de2eafefb6f2cc1576c3  website/README.md    (21 บรรทัด, 2005B)
e3d20ef08747cbb2e60c5d7ee05a03f9fb720d6cbfd45f8bb92884f9c3dc3b13  docs/website/WAVE3-QA-REVIEW.md (รีวิวเดิม ไม่ถูกแตะ)
```

**PASS** — ตรง sha gate ที่มอบให้ครบ และตรวจซ้ำตอนจบได้ค่าเท่าเดิมทั้ง 4 ไฟล์ (sha ไม่เปลี่ยนแปลงระหว่างตรวจ) canonical server ที่ผมเปิดเอง: `python3 -m http.server 8000 --bind 127.0.0.1 --directory website` → `curl / = 200`, `curl /styles.css = 200`, sha ของไฟล์ที่ serve มาตรงกับดิสก์ทั้งคู่, ปิด server หลังตรวจแล้ว (curl หลัง kill = 000)

## 1. R1 (เดิม Blocker) — nav desktop ที่ 1280px · **PASS**

เดิมตกเพราะ: `index.html` เดิมห่อ nav ใน `<details>` ปิด และ summary ซ่อนที่ desktop → `.site-nav/.nav-list` วัดกว้าง 0 ลิงก์ไม่ถูก paint (ภาพ clip ขาวเปล่าในรีวิวเดิม) รอบนี้วัดใหม่ใน Chrome (`chrome-solocorp-main`) ที่ viewport 1280×800, สี light, รอ transition จบ 700ms:

```
.site-nav rect 603×44 ที่ (546,43) · .nav-list rect 603×44 hidden=false display:flex
ลิงก์ 6 ตัวเรียงแถวเดียว y=43 ทุกตัว สูง 44px: AXIS คืออะไร x=546 w=99 · ทำงานอย่างไร x=646 w=102 ·
สำหรับใคร x=750 w=82 · สถานะปัจจุบัน x=834 w=101 · คำถามที่พบบ่อย x=937 w=114 · เริ่มต้นใช้งาน x=1053 w=96
elementFromPoint(กลางลิงก์ตัวแรก) = A.nav-link "AXIS คืออะไร" · ตัวที่ 4 = A.nav-link "สถานะปัจจุบัน"
header sticky สูง 56px · docScrollWidth 1265 ≤ innerWidth 1280
screenshot desktop-1280.png (1265×800, 107938B เก็บที่โฟลเดอร์ไฟล์เบราว์เซอร์ wave3b/) — ผมดูภาพจริง:
ลิงก์ nav ทั้ง 6 ตัวมองเห็นในแถว header ฝั่งขวา ตัวแรกมีพื้น active, ปุ่มคัดลอก ⧉ มุมขวาบนของ code block Hero
```

**Tab walk ด้วยแป้น Tab จริงจากบนสุด (12 ครั้ง บันทึก activeElement ทุกขั้น):**

```
1 skip-link → #main · 2 brand → #top · 3–8 nav-link #what/#how/#who/#status/#faq/#get-started (ตามลำดับ)
9 btn-primary → #get-started · 10 text-cta → #status · 11 BUTTON.copy-button (aria-label "คัดลอกคำสั่ง", Hero)
12 PRE ของ code block ขั้น How (scrollable region ที่ Chrome ทำให้โฟกัสได้โดยธรรมชาติ มี :focus-visible outline ใน CSS:532)
```

ลำดับ Tab ถูกต้อง ไม่มี element ที่มองไม่เห็นโผล่มาในลำดับ และปุ่มเมนู (display:none ที่ desktop) ไม่ถูกโฟกัสถูกต้องตามคาด

## 2. R1 mobile ที่ 375px — เปิด/ปิด/Escape/Enter · **PASS**

วัดใน Chrome viewport 375×667 ต่อเนื่องครบวงจร:

```
เริ่มต้น (JS รันแล้ว, html.js): ปุ่มเมนู display:flex rect 44×44 ที่ (300,65) aria-expanded="false"
  aria-controls="site-nav-list" · แผง: hidden=true, inert=true, display:none, rect 0×0, ลิงก์ทั้ง 6 rect 0×0
Tab ตอนปิด: 1 skip-link → 2 brand → 3 nav-menu-button (aria-expanded=false) → 4 btn-primary (#get-started)
  → 5 text-cta — ลิงก์ nav ที่ปิดอยู่ถูกข้ามจริง (hidden+inert) ไม่ใช่แค่ซ่อนตา
คลิกปุ่มเปิด: aria-expanded="true", hidden=false, inert=false · แผง 328×286 · ลิงก์ 6 ตัว 328×44 เรียงแนวตั้ง
Tab จากปุ่มตอนเปิด: ตกที่ nav-link #what ทันที (expanded ยังเป็น true)
Escape (ขณะโฟกัสอยู่ที่ลิงก์): aria-expanded="false", hidden=true, inert=true และ activeElement กลับเป็น
  BUTTON.nav-menu-button — focus คืนปุ่มจริงตามที่ frontend อ้าง
Enter บนปุ่มที่ได้ focus คืน: เปิดอีกครั้ง aria-expanded="true", แผง 328×286
screenshot mobile-375-open.png (360×667) — ดูภาพจริง: แผงเมนูเปิดใต้ header ลิงก์ 6 แถวอ่านชัด ปุ่ม ≡ มีเส้น focus
```

## 3. R2 / §10 ข้อ 9 — ปุ่มคัดลอกทั้ง 3 บล็อก · **PASS**

เดิมตกเพราะไม่มีปุ่มเลย รอบนี้ตรวจโครงและพฤติกรรมจริง:

```
โครง: .copy-button มี 3 ตัวเป๊ะ (Hero index.html:56, How:104, Get started:200) ทุกตัว type="button"
aria-label="คัดลอกคำสั่ง" ขนาดวัดจริง 44×44 (desktop rect ที่ x=950/551/950) · ข้างปุ่มมี
<span class="sr-only copy-status" aria-live="polite"> ว่างอยู่เดิมทุกบล็อก · pre padding-right วัดได้ 56px
ที่ desktop และ 52px ที่ 375px (ตาม §6.3)
พฤติกรรม (กดจริงใน Chrome รอผล 1800ms ต่อบล็อก):
  บล็อก Hero · How · Get started — ครบ 3 บล็อก: ประกาศใน .copy-status ของตัวเอง "คัดลอกแล้ว" ทั้ง 3
  กด Enter ผ่านแป้นพิมพ์บนปุ่ม Hero ซ้ำ: ประกาศ "คัดลอกแล้ว" อีกครั้ง
  selection หลังกด = 0 ตัวอักษรทั้ง 4 ครั้ง — เป็นลายเซ็นของสาขาสำเร็จในโค้ด (index.html:382 ประกาศ
  "คัดลอกแล้ว" เมื่อ writeText ตอบ ok) ไม่ใช่สาขา fallback (ซึ่งจะเลือกข้อความใน pre และประกาศ
  "คัดลอกอัตโนมัติไม่ได้ เลือกข้อความในบล็อกไว้ให้แล้ว" index.html:373)
ขอบเขตที่บันทึกตรง ๆ: ผมไม่ได้อ่านเนื้อ clipboard กลับมาตรง ๆ — การเรียก readText จากฝั่ง harness
ของผู้ตรวจค้างจน timeout 30 วินาทีในบล็อกแรก (เป็นข้อจำกัดของบริบทผู้ตรวจ ไม่ใช่พฤติกรรมของเว็บ
เพราะ writeText ของเว็บตอบ ok ทันทีจนเข้าสาขา "คัดลอกแล้ว") จึงตัดสินจากประกาศ aria-live +
ลายเซ็น selection ตามที่โจทย์กำหนดให้ตัดสินจากพฤติกรรมที่วัดได้
```

## 4. R3 / §10 ข้อ 11 — aria-expanded/aria-controls สองสถานะ · **PASS**

```
DOM: <button class="nav-menu-button" aria-expanded="false" aria-controls="site-nav-list"> (index.html:25)
     <ul class="nav-list" id="site-nav-list"> (index.html:29) — id ที่ controls ชี้มีจริง 1 ตัว ไม่ซ้ำ
วัดจริงทุกสถานะ: desktop = expanded "false" (ปุ่ม display:none ไม่ถูก expose) + hidden=false/list โชว์
มือถือปิด = "false" + hidden=true + inert=true · มือถือเปิด (คลิกและ Enter) = "true" + hidden=false + inert=false
Escape ปิดแล้วพา focus กลับปุ่ม (ข้อ 2) · โครงสร้างข้อ 11 อื่นที่เคยผ่าน (landmarks, H1=1, skip-link ตัวแรก,
FAQ native expanded) ไม่ได้ถูกรื้อ — nav เดิมที่เป็น <details> ถูกแทนด้วย <button>+<ul> ทั้งชุด 5 ตัวของ FAQ ยังเป็น <details> เดิม
```

## 5. §10 ข้อ 10 — ตัดสินใหม่เทียบของเดิม · **PASS**

ของเดิมในรีวิวผม: ข้อ 10 ตัดสิน **PASS** อยู่แล้วเฉพาะส่วน CTA/พื้นที่แตะ (ปุ่มหลัก 2 ตำแหน่ง สูง 48px element ที่มองเห็นเล็กกว่า 44 = 0) แต่มี NOT VERIFIED ย่อยคือ "การไล่ Tab จริง" และข้อ 11 ตกจาก nav desktop มองไม่เห็น รอบนี้ปิดส่วนที่ขาดนั้น: Tab walk จริงครบทั้ง desktop 1280 (11 ขั้นถึงปุ่มคัดลอก Hero) และมือถือ 375 ทั้งตอนปิดและเปิด (ข้อ 1–2) พร้อมสแกนซ้ำ

```
btn-primary เป๊ะ 2 จุด ข้อความ/ปลายทางเดิม (#get-started) สูง 48px · smallTargets ตัวเล็กกว่า 44×44 = 0
ทั้ง desktop (มองเห็น 25 ตัวรวมปุ่มคัดลอก 3 ตัว) และมือถือ 375 (มองเห็น 20 ตัว ตอนปิด ปุ่มคัดลอก Hero วัด 44×44)
hover/active states: ยังตัดสินจาก CSS อย่างเดียวเช่นเดิม = NOT VERIFIED ย่อย (ไม่ได้ hover ในรอบนี้)
```

ข้อสังเกตใหม่ (minor ไม่ตกเกณฑ์): `.nav-link` ตอนนี้มีขีดเส้นใต้เสมอ (styles.css:243-245) จากเดิมไม่มี — ต่างจากตารางสถานะ §4.5 ที่เขียนว่าปกติไม่มีขีดเส้นใต้ แต่ช่วยการแยกแยะลิงก์โดยไม่พึ่งสี ซึ่งสอดคล้องเจตนา §2.2 ข้อ 8 ผมบันทึกเป็นข้อเสนอแนะให้แก้เอกสารสเปกหรือ CSS ให้ตรงกันในโอกาสหน้า ไม่ให้ตก §10.10/11 ซึ่งเกณฑ์วัดไม่ได้รวมจุดนี้

## 6. Regression ขั้นต่ำ · **PASS**

รันเองทั้งหมด:

```
curl / = 200 · curl /styles.css = 200 · sha ที่ serve มาตรง gate ทั้งคู่ · server ปิดแล้ว (000)
anchors: href 19 จุด (anchor 17) missing targets = ไม่มี · id ซ้ำ = ไม่มี
h1 = 1 · <script> มี 1 ตัวแบบ inline (อนุญาตใหม่โดย CEO) และ src=0 · <img = 0
CSS: @import 0 · @font-face 0 · url( 0 · external href/src ที่เป็น http = 0 รายการ
สคริปต์ inline: ไม่มี fetch / cookie / XMLHttpRequest (grep ว่าง) — ทำเฉพาะเมนูกับคัดลอกตามที่อนุญาต
Draft markers ยังอยู่: banner (index.html:15), meta/title (7-8), header badge (22), hero pill (46), footer (276-277)
README canonical: website/README.md:11 เป็นคำสั่ง 8000 loopback ตรงเป๊ะ · grep 8767 ใน website/ ว่าง · README sha ไม่เปลี่ยนจาก gate
มือถือ 375: scrollWidth 360 ≤ 375 (ไม่มี horizontal scroll), h1=1
forbidden words: production-ready/certified/audited ใน website/ = ว่าง (ตรวจแถม)
```

## รายการค้าง (ไม่ใช่ FAIL ของเว็บชุดนี้)

- **[MINOR doc — งานเอกสาร CEO รับทราบแล้ว]** `website/README.md:17` ยังเขียนว่า "HTML/CSS ล้วน ไม่มี JS" ทั้งที่ตอนนี้มี inline script ที่ได้รับอนุญาตแล้ว และบรรทัดเดียวกันยังพูดว่าไม่มี script ภายนอก (ส่วนหลังยังจริง) ให้แก้ข้อความนี้ในรอบเอกสารครั้งหน้า ไม่เกี่ยวข้องกับพฤติกรรมเว็บที่วัดผ่าน
- **[NOT VERIFIED]** เนื้อ clipboard ที่อ่านกลับมาตรง ๆ (harness readText ค้าง ดูข้อ 3), hover/active visual states, zoom 200% (ค้างจากรอบก่อน ไม่รวมในขอบเขตตรวจซ้ำรอบนี้), เบราว์เซอร์อื่นนอกจาก Chrome, screen reader จริง
- **[ข้อเสนอแนะ]** ขีดเส้นใต้ nav-link ตลอดเวลา vs §4.5 (ข้อ 5), `aria-expanded="false"` ที่ desktop ขณะ list โชว์ (ปุ่ม display:none จึงไม่ถูก expose ในทางปฏิบัติ อ่านโค้ด `syncNav` index.html:321-325 แล้วเห็นว่าเป็นจงใจ ไม่ใช่บั๊กที่วัดเจอ)

## สรุป verdict

| รายการ | เดิม (WAVE3) | รอบนี้ |
|:-:|:--|:--|
| R1 nav desktop/mobile | FAIL (Blocker) | **PASS** |
| R2/§10.9 ปุ่มคัดลอก | FAIL | **PASS** |
| R3/§10.11 aria-expanded/controls | FAIL | **PASS** |
| §10.10 CTA/พื้นที่แตะ/Tab | PASS* (NV ย่อย Tab) | **PASS** (Tab วัดจริงแล้ว) |
| Regression ขั้นต่ำ | — | **PASS** |

**GO-MINOR-FIXES** สำหรับ draft ภายในเครื่องบนชุด sha `index.html f7716b4e…` / `styles.css 6f3ca4d1…` — minor ที่ค้างคือเอกสาร README:17 (งานเอกสาร ไม่ใช่โค้ดเว็บ) เท่านั้น การเผยแพร่จริงยังคงเป็น L5 ของ Owner และอยู่นอกคำตัดสินนี้

หลักฐานภาพ (ไม่ commit ตามขอบเขต): `wave3b/desktop-1280.png`, `wave3b/mobile-375-closed.png`, `wave3b/mobile-375-open.png` ในโฟลเดอร์ไฟล์ส่วนตัวของเบราว์เซอร์ ผมดูภาพ desktop และมือถือตอนเปิดเมนูด้วยตาเองในรอบนี้

---
*QA ผู้ตรวจเดิม (`@qa`) · 2026-12-11 · เขียนเฉพาะไฟล์นี้ ไม่แก้ `website/*` หรือ WAVE3-QA-REVIEW.md ไม่ commit/push/publish · sha256+wc ของไฟล์นี้รายงานกลับในข้อความ PREP*

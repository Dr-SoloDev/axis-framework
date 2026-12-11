# WAVE 3 — Re-verification (เฉพาะข้อ FAIL จากรอบแรก) · เว็บ AXIS Draft ชุดแก้

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้ตรวจเดิมรอบ Wave 3 — ไม่ได้แก้โค้ดเอง) · **ผู้ตรวจรับรอบ:** CEO
> **วันที่ตรวจซ้ำ:** 2026-12-11 · **ไฟล์รายงานนี้แยกจากรีวิวเดิม** (`WAVE3-A11Y-REVIEW.md` ไม่ถูกแตะ)
> **อ้างอิงเกณฑ์เดิม:** `WAVE3-A11Y-REVIEW.md` (BLOCKER-1, MAJOR-1/2, §10 ข้อ 9/10/11) · WCAG 2.2 AA · UI-SPEC §4.4/§6.9/§10

**SHA gate (เทียบตอนเริ่มและตอนจบ — ตรงทั้งสองครั้ง):**

| ไฟล์ | คาดหวัง | วัดได้ |
|:--|:--|:--|
| `website/index.html` (396 บรรทัด) | `f7716b4ec6db47ef47882784c92583e5faff1295263e54ef99f28a02ba4d72cc` | ✅ ตรง |
| `website/styles.css` (920 บรรทัด) | `6f3ca4d19166706ccd9cdacfe748c6724685403b5e068f38136a578d672878f4` | ✅ ตรง |
| `docs/website/WAVE3-A11Y-REVIEW.md` (รีวิวเดิม) | `7228da1d…328fc33` | ✅ ไม่ถูกแตะ |

**วิธีตรวจรอบนี้:** Chrome จริง (`chrome-solocorp-main` ผ่าน browse) กับเซิร์ฟเวอร์ canonical `python3 -m http.server 8000 --bind 127.0.0.1 --directory website` (พอร์ตมีเซิร์ฟเวอร์เดิมรันอยู่และคืนเนื้อหา sha256 ตรง gate; `curl` = HTTP 200) — emulation viewport 1280px (desktop) / 375px (mobile), สลับ light/dark, กด Tab/Enter/Space/Escape จริง อ่าน `activeElement`/computed style/ARIA snapshot (Chrome accessibility tree) ทุกขั้น · contrast คำนวณซ้ำเองด้วยสูตรเดิมจาก token ชุดใหม่ · **Screen reader จริงยังไม่มีในเครื่อง = คงสถานะ NOT VERIFIED เหมือนเดิมทุกข้อที่เกี่ยวกับ SR**

---

## สรุปคำตัดสินใหม่: 🟡 GO-MINOR-FIXES (เฉพาะมิติ accessibility ของ draft ชุด sha นี้)

ข้อ FAIL รุนแรงของรอบแรกทั้ง 3 กลุ่ม (CRITICAL nav, MAJOR link cues, MAJOR aria-expanded) **ผ่านการพิสูจน์ซ้ำในเบราว์เซอร์จริงครบ** และ §10 ข้อ 9/10/11 ตัดสินใหม่เป็น PASS ดังนั้น NO-GO ของรอบแรกถูกยกเลิกสำหรับชุด sha นี้ — เหลือเพียงข้อเสนอแนะระดับ Minor 1 ข้อที่พบใหม่ (N-1: focus หล่นไป `<body>` หลังกดลิงก์เมนูมือถือด้วยคีย์บอร์ด) กับรายการ NOT VERIFIED ที่ค้างจากข้อจำกัดเครื่องมือ (SR จริง/Safari/Firefox/axe) ซึ่งไม่ใช่หลักฐานว่า "ผ่าน" แต่เป็นงานตรวจเสริมก่อนเผยแพร่จริง

| ข้อที่ตรวจซ้ำ | เดิม (Wave 3) | ใหม่ (หลักฐานรอบนี้) |
|:--|:--|:--|
| CRITICAL nav desktop 2.1.1/2.4.3/4.1.2 | 🔴 FAIL | ✅ PASS |
| CRITICAL nav mobile (ปุ่ม/expanded/controls) | (ส่วนหนึ่งของ FAIL) | ✅ PASS |
| MAJOR link cues 1.4.1 | 🔴 FAIL | ✅ PASS |
| MAJOR aria-expanded 4.1.2 | 🔴 FAIL | ✅ PASS |
| §10 ข้อ 9 ปุ่มคัดลอก+live region | ❌ FAIL (ไม่มีปุ่มเลย) | ✅ PASS (แยกมิติสเปกจาก WCAG ชัดเจนด้านล่าง) |
| §10 ข้อ 10 CTA+พื้นที่แตะ+Tab ไล่ครบ | ❌ FAIL (Tab ไม่ถึง nav) | ✅ PASS |
| §10 ข้อ 11 โครงสร้างคีย์บอร์ด/SR | ❌ FAIL (nav ว่าง + ไม่มี aria-expanded) | ✅ PASS ตามเกณฑ์เดิม (มีข้อสังเกต Minor ใหม่ N-1 นอกเกณฑ์ข้อ 11 ที่ระบุไว้) |
| Regression (landmarks/skip/target/motion/focus) | ✅ ส่วนใหญ่ผ่าน | ✅ ยังผ่าน (วัดซ้ำจุดสัมผัสใน §5) |

---

## 1. CRITICAL nav — ผ่านการพิสูจน์ซ้ำด้วยอาการเดิม (2.1.1 / 2.4.3 / 4.1.2)

แพทเทิร์นใหม่ในโค้ด: `<button type="button" class="nav-menu-button" aria-expanded="false" aria-controls="site-nav-list">` (`index.html:25-28`) + `<ul id="site-nav-list">` (`:29`) + inline JS เฉพาะเมนู/คัดลอก (`:307-394`, ได้รับอนุญาตตาม UI-SPEC §6.9) — ไม่มี `<details>` ห่อเมนูแล้ว

### 1.1 Desktop 1280px (light) — เกณฑ์เดิม: "Tab จาก brand ต้องไม่ข้ามลิงก์ nav แม้จุดเดียว"

| การวัด | ผลดิบที่วัดได้ |
|:--|:--|
| ขนาดจอ / สีธีม | `innerWidth=1280`, light |
| ปุ่มเมนู | `display:none`, box 0×0 (ซ่อนถูกต้องบน desktop), `aria-expanded="false"`, `aria-controls="site-nav-list"` |
| รายการลิงก์ | `hidden=false`, inert=false, display=flex — ลิงก์ทั้ง 6 ตัว paint สูงตัวละ 44px กว้าง 81.6–113.8px |
| `.focus()` โปรแกรมบนลิงก์ nav | ✅ **ติด** (`activeElement` คือลิงก์นั้น) — ตรงข้ามกับรอบก่อนที่ focus ไม่ติด |
| **Tab walk จาก brand (อาการเดิม)** | brand → **AXIS คืออะไร → ทำงานอย่างไร → สำหรับใคร → สถานะปัจจุบัน → คำถามที่พบบ่อย → เริ่มต้นใช้งาน** (nav ครบ 6 ตัวตามลำดับ DOM) → ปุ่มหลัก Hero → text-cta → ปุ่มคัดลอกบล็อกแรก → `<pre>` — ทุกขั้นมี outline `solid 2px rgb(106,85,214) offset 2px` (accent light ตรงกฎกลาง) |
| ARIA tree (Chrome) | `navigation "เมนูหลัก"` มี `list > listitem > link` ครบ ไม่ว่างเหมือนรอบก่อน |

ตัดสิน: **2.1.1 ✅ PASS · 2.4.3 ✅ PASS · 4.1.2 (ส่วน nav desktop) ✅ PASS** ใน Chrome

### 1.2 Mobile 375px (dark) — ปุ่ม, expanded สองสถานะ, controls, Escape/focus-return

| ขั้น | `aria-expanded` | แผง (`#site-nav-list`) | focus อยู่ที่ | หมายเหตุวัดได้ |
|:--|:--|:--|:--|:--|
| เริ่มต้น (ปิด) | `"false"` | hidden=true, inert=true, display=none, สูง 0 | BODY | ปุ่ม display=flex ขนาด **44×44px**, `aria-controls` ชี้ `site-nav-list` ซึ่งมีอยู่จริง |
| ลอง `.focus()` ลิงก์ในแผงตอนปิด | — | unchanged | **ไม่ติด** (ตกที่เดิม) | ลิงก์ตอนปิด focus ไม่ได้ ✅ ตามเกณฑ์ |
| Tab จาก brand | `"false"` | unchanged | ปุ่มเมนู (`nav-menu-button`) | ลำดับ Tab ถูกต้อง |
| กด **Enter** | **`"true"`** | hidden=false, inert=false, display=flex, สูง 286px | ปุ่มเมนู (คงเดิม) | เปิดด้วยคีย์บอร์ดได้จริง |
| กด **Tab** ต่อ | `"true"` | unchanged | ลิงก์แรก "AXIS คืออะไร" | Tab ต่อถึงลิงก์เมื่อเปิด ✅ |
| กด **Escape** (ขณะ focus อยู่ลิงก์แรก) | **`"false"`** | hidden=true, display=none | **คืนปุ่มเมนู** | focus-return วัดได้จริง ✅ |
| กด **Space** ที่ปุ่ม | **`"true"`** | display=flex | ปุ่มเมนู | เปิด/ปิดสลับสองสถานะครบ ✅ |
| ARIA snapshot (Chrome, ตอนเปิด) | — | — | — | `button "เมนูนำทาง" [expanded]` — role เป็น button และ state expanded ถูก expose (รอบก่อนเป็น generic ไม่มี state) |

ตัดสิน: **ปุ่มเมนูมือถือ ✅ PASS ทุกเกณฑ์ที่สั่งวัด** (มีอยู่จริง 44×44px, Enter/Space เปิดได้, expanded false↔true วัดได้ทั้งสองสถานะ, controls ชี้แผงจริง, Tab ถึงลิงก์เมื่อเปิด/ไม่ถึงเมื่อปิด, Escape ปิด+คืน focus)

> **No-JS fallback (ตรวจโค้ด ไม่ได้รันสด):** ปุ่มถูกซ่อนโดยค่าเริ่มต้น (`styles.css:219`) และแสดงเฉพาะเมื่อมี `html.js` ที่ ≤900px (`:835`) ส่วน `hidden` ของแผงถูกตั้งโดย JS เท่านั้น (`index.html:318`) — JS ปิดอยู่จึงเห็นรายการลิงก์เต็มตามสเปก §4.4 · การรันจริงแบบปิด JS = **NOT VERIFIED** (เครื่องมือรอบนี้ปิด JS ให้ไม่ได้)

### 1.3 ข้อสังเกตใหม่ N-1 (Minor — ไม่พลิก verdict)

- **อาการ:** เปิดเมนูมือถือ → Tab ไปลิงก์แรก → กด Enter → หน้าเลื่อนไป `#what` และเมนูปิดถูกต้อง (`aria-expanded="false"`) แต่ **focus หล่นไป `<body>`** (วัดได้ `tag=BODY`) เพราะ handler ปิดแผง+ใส่ inert (`index.html:330-334`) ขณะองค์ประกอบที่ focus อยู่ถูกซ่อน — กด Tab ต่อจะเริ่มจาก skip-link ต้นหน้า ไม่ใช่ตำแหน่งที่ผู้ใช้อยู่
- **เกณฑ์เดิมที่อ้าง:** ไม่ถือเป็น FAIL ของ CRITICAL (ลิงก์เข้าถึงและใช้งานได้ครบ) และไม่ติดเงื่อนไข §10 ข้อ 11 ตามตัวอักษร แต่ขัดเจตนารมณ์ 2.4.3 (focus ควรต่อเนื่องกับบริบท) ในระดับ Minor
- **วิธีแก้ให้ frontend (เลือกอย่างใดอย่างหนึ่ง):** (ก) เมื่อคลิกลิงก์ตอน JS จัดการอยู่ ให้ย้าย focus ไปยังปลายทาง (`document.querySelector(hash)`, เติม `tabindex="-1"` ให้ section ปลายทางถ้ายังไม่มี แล้ว `.focus()`) หรือ (ข) ปิดแผงเฉพาะการคลิกเมาส์ (`event.detail > 0`) ปล่อยให้คีย์บอร์ดเปิดแผงค้างไว้ — ห้ามย้าย focus ไปปุ่มเมนูเฉย ๆ เพราะผู้ใช้จะหลงตำแหน่งจากส่วนที่กระโดดไป

---

## 2. MAJOR link cues (1.4.1) — ผ่าน ด้วยเส้นใต้ถาวร

วัด computed `text-decoration-line` ในเบราว์เซอร์จริงทั้งสองธีม (desktop light 1280px และ mobile dark 375px ให้ผลเดียวกัน):

| ลิงก์ | กฎในโค้ด | computed (light) | computed (dark) | ตัดสิน |
|:--|:--|:--|:--|:--|
| `.nav-link` | `styles.css:243-245` underline ถาวร offset 4px หนา 1px | `underline` | `underline` | ✅ |
| `.text-cta` | `styles.css:643-645` (+คงเส้นใต้ใน hover/focus/active `:649-662`) | `underline` | `underline` | ✅ |
| `.footer-links a` | `styles.css:811-813` (hover `:816` คงเดิม) | `underline` | `underline` | ✅ |
| กลุ่มลิงก์เนื้อความ `.prose a` ฯลฯ (latent) | `styles.css:680-685` เปลี่ยนเป็น underline ถาวรแล้ว | (โค้ด) `underline` | (โค้ด) `underline` | ✅ ปิดช่อง dark G183 2.65 ที่เคยเตือนไว้ |

เมื่อมีเส้นใต้ถาวร เกณฑ์ G183 (contrast เทียบข้อความรอบข้าง ≥3:1) ไม่จำเป็นต้องใช้เป็นทางเลือกอีกต่อไป — การแยกแยะลิงก์ไม่ได้พึ่งสีอย่างเดียวในทุกธีมแล้ว

**คำนวณซ้ำคู่สีเดิม (token ไม่เปลี่ยนค่าจากรอบก่อน — ยืนยันจาก `styles.css:4-49` ชุดใหม่):**

| คู่สุ่มสำคัญ | Light (คำนวณซ้ำ) | Dark (คำนวณซ้ำ) |
|:--|:--|:--|
| text/bg | 19.01 | 20.47 |
| muted/bg (nav-link/footer, รวม caption 12.5px บน bg) | 6.36 | 7.84 |
| muted/panel-2 | 5.58 | 6.35 |
| accent/bg (text-cta, eyebrow, ลิงก์เนื้อความ) | 5.41 | 7.72 |
| ink บน accent (ปุ่มปกติ) | 5.41 | 6.33 |
| ink บนพื้นผสม hover 12% (`#5F4DBE` / `#B199FA`) | 6.38 | 7.23 |
| ink บนพื้นผสม active 18% (`#5A49B3` / `#B69FFA`) | 6.91 | 7.66 |

ทุกคู่ ≥4.5:1 ✅ ตรงกับตัวเลขรอบแรก (สูตร WCAG luminance เดิม)

ตัดสิน: **1.4.1 ✅ PASS**

---

## 3. §10 ข้อ 9 — ปุ่มคัดลอก + aria-live: ✅ PASS (มิติสเปก) — แยกจาก WCAG ให้ชัด

ปุ่มคัดลอกไม่ใช่ข้อบังคับ WCAG โดยตรง (ไม่มีปุ่มก็ไม่ถือว่า fail WCAG เพราะข้อความโค้ดอ่าน/เลือกได้อยู่แล้ว) — **ข้อ 9 เป็นเกณฑ์สเปก UI-SPEC §6.3/§10** และรอบนี้ตัดสินเฉพาะมิตินั้น:

| บล็อก | วิธีทดสอบ | ผลวัดได้จริง |
|:--|:--|:--|
| 1 Hero (`index.html:53-58`) | focus ปุ่ม → Enter จริง | live region ประกาศ **"คัดลอกแล้ว"** (อ่าน `textContent` ของ `.copy-status` หลังหน่วง 1.9 วิ) |
| 2 ขั้นที่ 2 How (`:104-105`) | focus → Enter จริง | ประกาศ **"คัดลอกแล้ว"** (เฉพาะบล็อกของตัวเอง) |
| 3 Get started (`:200-201`) | focus → Enter จริง | ประกาศ **"คัดลอกแล้ว"** |
| Fallback (บังคับ clipboard พังใน main world ของ session ทดสอบเท่านั้น — ไฟล์จริงไม่ถูกแตะ) | ยิง `writeText` ให้ reject → Enter | ประกาศ **"คัดลอกอัตโนมัติไม่ได้ เลือกข้อความในบล็อกไว้ให้แล้ว"** และ selection จริงคือข้อความใน `<pre>` ("$ pipx install … $ solocorp") ✅ |

รายละเอียดประกอบ: ปุ่มทั้ง 3 ตัวชื่อเข้าถึงได้ `aria-label="คัดลอกคำสั่ง"` (สัญลักษณ์ ⧉ เป็น aria-hidden), live region เป็น `aria-live="polite"` แยกทุกบล็อก, ขนาดวัดจริง **44×44px** ทุกตัว, padding ขวาของ `<pre>` เว้นที่ให้ปุ่มแล้ว (56px desktop `styles.css:511` / 52px mobile `:909`) — เส้นทางสำเร็จวัดได้ใน Chrome รอบนี้ (secure context แบบ loopback); ข้อความประกาศใน SR จริง = **NOT VERIFIED** (ไม่มี SR)

ตัดสิน §10 ข้อ 9: **✅ PASS**

---

## 4. §10 ข้อ 10 และ 11 — ตัดสินใหม่เทียบเกณฑ์เดิมของผู้ตรวจ

**เกณฑ์เดิมของรอบแรก (ที่ทำให้ตก):** ข้อ 10 ตกเพราะ "Tab ไล่ทุก element โต้ตอบได้" ไม่ผ่าน (nav desktop หายจากลำดับ) · ข้อ 11 ตกเพราะ nav landmark ว่างใน tree + ปุ่มเมนูไม่มี `aria-expanded`

| ข้อ | ตัดสินใหม่ | หลักฐานรอบนี้ |
|:--|:--|:--|
| §10 ข้อ 10 (CTA + พื้นที่แตะ + Tab ครบ) | ✅ **PASS** | Tab walk จาก brand ถึง nav 6 ตัวครบแล้วไป CTA/copy/pre ตามลำดับ (§1.1) · พื้นที่แตะวัดซ้ำ: nav-link สูง 44px, ปุ่มคัดลอก 44×44px (×3), ปุ่มเมนู 44×44px, ปุ่มหลัก/text-cta เดิม 48px (token/CSS ไม่เปลี่ยนมิติ) · สถานะปุ่มหลัก hover/focus/active คงสเปกเดิม (contrast §2) |
| §10 ข้อ 11 (skip/landmarks/H1/FAQ/aria-expanded/aria-current) | ✅ **PASS** | skip เป็น Tab แรกจริง (`skip-link → #main`, วัดซ้ำรอบนี้) · landmarks อยู่ครบ header/nav×2 (label "เมนูหลัก"/"นำทางท้ายหน้า")/main/footer และ nav ไม่ว่างแล้วใน tree · H1 = 1 · `aria-current="page"` อยู่ที่ลิงก์แรกและเข้าถึงด้วย Tab แล้ว · `aria-expanded` วัดได้ false/true ตรงสถานะจริง (§1.2) · FAQ `<details>/<summary>` โครงเดิมไม่เปลี่ยนจากรอบก่อน (keyboard เปิด/ปิดผ่านในการทดสอบรอบแรก — รอบนี้ไม่ได้กดซ้ำเพราะอยู่นอกขอบเขตชุดแก้; พฤติกรรมใน SR จริงยัง NOT VERIFIED) |

ข้อสังเกต N-1 (§1.3) อยู่**นอกเกณฑ์ตัวอักษรของข้อ 11** ตามที่สเปกระบุ จึงไม่ทำให้ข้อ 11 กลับไปตก แต่บันทึกเป็น Minor ให้ frontend แก้ก่อนเผยแพร่

---

## 5. Regression จุดสัมผัส (วัดซ้ำเฉพาะจุดที่สั่ง)

| จุด | ผลวัดรอบนี้ |
|:--|:--|
| Landmarks / headings | header ✅, nav 2 ตัวมี label แยกชัด ✅, main ✅, footer ✅, `<h1>` = 1 ตัว (วัดซ้ำ) |
| Skip link | Tab แรกจากต้นหน้า = skip-link → `#main` ✅ |
| Target size ปุ่มเมนู + ปุ่มคัดลอก | เมนูมือถือ **44×44px** ✅, ปุ่มคัดลอก **44×44px ทั้ง 3 ตัว** ✅ (เกินเกณฑ์ WCAG 2.5.8 ขั้นต่ำ 24px ที่ใช้ตัดสินเดิม และตรงมาตรฐาน repo 44px) |
| Focus visible | ปุ่มเมนู/ปุ่มคัดลอก/ลิงก์ nav: outline 2px accent offset 2px วัดได้จริงตอน Tab ถึง (เช่นปุ่มคัดลอกบล็อกแรกในลำดับ §1.1) · `<pre>` ที่เคยได้ outline auto ในรอบแรก ได้รับการแต่ง `pre:focus-visible` (`styles.css:532-535`) แล้ว — ใน Tab walk รอบนี้ `pre` ได้ outline accent 2px วัดได้จริง |
| Reduced motion | จำลอง `prefers-reduced-motion` แล้ววัด computed `transition = none` ที่ปุ่มหลัก, ปุ่มเมนู และปุ่มคัดลอก ✅ (บล็อก `styles.css:918-920` อยู่ครบท้ายไฟล์) |
| Underline ทั้งสองธีม | light และ dark วัด computed = `underline` ทุกลิงก์ที่สั่ง (§2) ✅ |

ขอบเขต re-verify รอบนี้จำกัดตามโจทย์เฉพาะข้อที่เคยตกและจุดสัมผัสข้างต้น — ประเด็นอื่นในรีวิวเดิม (contrast เต็มตาราง, reflow, text-spacing, ข้อเสนอแนะ S-1 ถึง S-7) ไม่ได้ตัดสินใหม่ในรอบนี้ ผลเดิมยังคงอ้างอิงได้สำหรับไฟล์ชุดเดิมในส่วนที่ไม่เปลี่ยน (token และโครงเนื้อหาหลักไม่เปลี่ยนค่า)

---

## 6. รายการ NOT VERIFIED ที่ยังคงค้าง (ห้ามตีความว่าผ่าน)

1. **Screen reader จริงทุกตัว** — การประกาศ "เมนูนำทาง" ตอนเปิด/ปิด (Chrome tree เห็น `[expanded]` แล้ว แต่ NVDA/JAWS/VoiceOver อาจอ่านต่าง), การประกาศ live region ปุ่มคัดลอก, การอ่าน FAQ `<details>` และกลุ่ม Who — เครื่องนี้ไม่มี AT ใดเลยเหมือนเดิม
2. **Safari (macOS/iOS) และ Firefox** — โดยเฉพาะพฤติกรรม `hidden`/`inert` ของแผงเมนู, `list-style:none` ต่อ semantics (`S-2` รอบแรก), พฤติกรรม `<details>` ของ FAQ ต่าง browser
3. **axe-core / Lighthouse** — ยังไม่ได้รันในรอบนี้เช่นกัน (ไม่มีติดตั้งในเครื่อง; ไม่มีการอ้างคะแนนสแกนใด ๆ)
4. **No-JS แบบรันจริง** — ยืนยันได้เฉพาะการตรวจโค้ด (§1.2 หมายเหตุ) เพราะเครื่องมือรอบนี้ปิดการทำงานของ JavaScript ให้ไม่ได้
5. **Fallback ปุ่มคัดลอกบนเครื่องผู้ใช้จริง** — พิสูจน์เส้นทาง code branch แล้วด้วย clipboard ที่บังคับพังใน session ทดสอบ แต่ประสบการณ์จริงเมื่อ permission ถูกปฏิเสธในแต่ละเบราว์เซอร์ไม่ได้ทดสอบ

## 7. สรุปส่ง CEO

- ชุดแก้ sha `f7716b4e…` / `6f3ca4d1…` **แก้ตรงจุดที่ผู้ตรวจ FAIL ไว้ครบทั้ง 3 กลุ่ม** และพิสูจน์ซ้ำใน Chrome จริงด้วยอาการเดิม (Tab walk จาก brand): CRITICAL nav ผ่านทั้ง desktop และ mobile, MAJOR link cues ผ่านด้วย underline ถาวรวัด computed ได้ทั้งสองธีมพร้อม contrast เดิมยัง ≥4.5:1, `aria-expanded` วัดได้สองสถานะจริง — **verdict ใหม่ 🟡 GO-MINOR-FIXES** แทน NO-GO เดิม
- Minor ที่ควรเก็บก่อนเผยแพร่มีข้อเดียว: **N-1** focus หล่นไป `<body>` หลังกดลิงก์เมนูมือถือด้วยคีย์บอร์ด (§1.3) — frontend แก้ด้วยการย้าย focus ไปปลายทางหรือปิดแผงเฉพาะคลิกเมาส์ แล้วผู้ตรวจยืนยันซ้ำเฉพาะจุดนี้ได้ในรอบสั้น
- การยอมรับข้อยกเว้นใด ๆ จากรายการ NOT VERIFIED (§6) เป็นอำนาจ CEO (L4) / Owner (L5) ตามระดับเดิม — รายงานนี้ไม่เหมารวมว่าส่วนที่ทดสอบไม่ได้ได้ผ่าน

---
*Accessibility Auditor (ผู้ตรวจเดิม) · 2026-12-11 · ตรวจเฉพาะชุด sha ตามตาราง gate ด้านบน — ไม่ได้แก้ไข `website/*` หรือรีวิวเดิมในรอบตรวจซ้ำ · ผู้ตรวจรับ: CEO*

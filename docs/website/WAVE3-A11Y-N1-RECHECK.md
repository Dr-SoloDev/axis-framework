# WAVE 3 — N-1 Recheck (โฟกัสหล่น `<body>` หลังกดลิงก์เมนูมือถือ) · เฉพาะจุด

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้ตรวจเดิมที่ออกข้อสังเกต N-1 ใน `WAVE3-A11Y-REVERIFY.md`) · **ผู้ตรวจรับ:** CEO
> **วันที่ตรวจซ้ำ:** 2026-12-11 · ขอบเขตเฉพาะ N-1 + regression จุดสัมผัส ไม่เปิดรอบตรวจเต็มใหม่
> **อ้างอิงอาการเดิม:** รอบ re-verify วัดได้ว่า Enter ที่ลิงก์แรกในแผงเมนูมือถือ (375px) ทำให้ `activeElement` กลายเป็น `BODY` เพราะ handler เดิมปิดแผง+ใส่ inert ขณะลิงก์ที่ focus อยู่ถูกซ่อน (`website/index.html` ชุดก่อน ~บรรทัด 330-334)

**SHA gate (เทียบตอนเริ่มและตอนจบ — ตรงทั้งสองครั้ง):**

| ไฟล์ | คาดหวัง | วัดได้ |
|:--|:--|:--|
| `website/index.html` | `9e5395660fb240a4b8aa14764afbab589d75e7b035e7f4589490fdf98124603d` | ✅ ตรง |
| `website/styles.css` | `6f3ca4d19166706ccd9cdacfe748c6724685403b5e068f38136a578d672878f4` | ✅ ตรง (ไม่เปลี่ยน) |
| `docs/website/WAVE3-A11Y-REVERIFY.md` | `4beadb6a…452d22` | ✅ ไม่ถูกแตะ |

**วิธีตรวจ:** เซิร์ฟเวอร์ canonical ผู้ตรวจเปิดเองจาก root (`python3 -m http.server 8000 --bind 127.0.0.1 --directory website`, ตอบเนื้อหา sha256 ตรง gate, HTTP 200, ปิดหลังตรวจ) → Chrome จริงผ่าน browse, emulation 375px (mobile) และ 1280px (desktop) — กด Tab/Enter/Escape และคลิกเมาส์จริง อ่าน `document.activeElement`/`aria-expanded`/`hidden`/ตำแหน่ง scroll ทุกขั้น ชุดแก้ที่ตรวจคือ handler ใหม่ `index.html:330-345` (ย้าย focus ไป `tabindex="-1"` ของ section ปลายทางด้วย `preventScroll` ก่อน `setNavExpanded(false)`)

---

## ผลตัดสิน N-1: ✅ PASS

ทำซ้ำอาการเดิมครบทุกสถานการณ์ที่สั่ง — **ไม่มีกรณีใดโฟกัสหล่นไป `<body>`**

### 1. Mobile 375px — คีย์บอร์ด Enter ที่ลิงก์แรก (#what) — อาการเดิมโดยตรง

| ขั้น | activeElement ที่วัดได้ | aria-expanded | แผง hidden | หมายเหตุ |
|:--|:--|:--|:--|:--|
| Tab จาก brand → ปุ่มเมนู | `BUTTON.nav-menu-button` | `"false"` | true (inert=true) | ก่อนเปิดปกติ |
| Enter เปิดเมนู | `BUTTON.nav-menu-button` | `"true"` | false | ไม่เปลี่ยนจากเดิม |
| Tab → ลิงก์แรก | `A.nav-link` "AXIS คืออะไร" | `"true"` | false | |
| **Enter ที่ลิงก์แรก → หลังหน่วง 500ms** | **`SECTION#what`** | **`"false"`** | **true** | เดิมวัดได้ `BODY` — รอบนี้จบที่ปลายทาง ✅ |

ตำแหน่งหลังเปิดใช้งาน: `scrollY=846`, ขอบบนของ section ปลายทาง (`SECTION#what`) อยู่ที่ **72px** จากขอบจอ — ตรงค่า `scroll-margin-top:72px` พอดี และอยู่ใต้แถบ header ที่วัดได้สูง 67px (ขอบล่าง header = 67) จึง**ไม่ถูก header บัง** (เหลือช่องว่าง 5px)

### 2. Mobile 375px — คีย์บอร์ด Enter ที่ลิงก์ตัวอย่างอื่น (#status, ตัวที่ 4 ในแผง)

เปิดเมนูใหม่ → Tab 4 ครั้งถึงลิงก์ "สถานะปัจจุบัน" → Enter → วัดได้:

- `activeElement` = **`SECTION#status`** (ไม่ใช่ BODY) · `aria-expanded="false"` · แผง hidden=true · `hash=#status`
- ขอบบนปลายทาง = **72px** เท่าเดิม ใต้ขอบล่าง header (67px) ไม่ถูกบัง · `scrollY=3678`

ผลเดียวกันกับข้อ 1 จึงไม่ใช่พฤติกรรมเฉพาะ `#what`

### 3. Mobile 375px — คลิกเมาส์ที่ลิงก์ในแผง (#faq)

เปิดเมนู → คลิกเมาส์จริงที่ลิงก์ "คำถามที่พบบ่อย" ในแผง (ref จาก ARIA snapshot) → วัดได้:

- `activeElement` = **`SECTION#faq`** · `aria-expanded="false"` · แผง hidden=true · `hash=#faq`
- ขอบบนปลายทาง = **72px** เช่นกัน · `scrollY=6600`

เส้นทางเมาส์จบที่ปลายทางและแผงปิดถูกต้อง ไม่ต่างจากเส้นทางคีย์บอร์ด

### 4. Regression — Escape จากปุ่มเมนู (mobile 375px)

Focus ปุ่มเมนู → Enter เปิด (`aria-expanded="true"`) → กด **Escape**:

- `aria-expanded="false"`, แผง hidden=true
- `activeElement` = **`BUTTON.nav-menu-button`** — ปิดและคืนโฟกัสปุ่มถูกต้อง ไม่ถดถอยจาก handler ชุดใหม่

### 5. Regression — Desktop 1280px spot-check

Viewport 1280px → focus brand → Tab 7 ครั้ง วัดได้ลำดับ: ลิงก์ nav ทั้ง 6 ตัวครบตามลำดับ (`#what` → `#how` → `#who` → `#status` → `#faq` → `#get-started`) แล้วต่อปุ่มหลัก Hero — การแก้ handler ไม่กระทบลำดับ Tab บน desktop · สถานะแผงบน desktop: `aria-expanded="false"`, `hidden=false` (แสดงรายการตลอดตามเดิม)

---

## รายการ NOT VERIFIED ที่ยังคงค้าง (ไม่พลอยผ่านตามผลรอบนี้)

1. **Screen reader จริง** — การประกาศปลายทางเมื่อ focus ย้ายไป `<section>` (Chrome tree/element focus วัดได้ แต่ SR จะอ่านชื่อ section จาก `aria-labelledby` หรือไม่เป็นพฤติกรรมเฉพาะ AT) — เครื่องนี้ไม่มี NVDA/JAWS/VoiceOver
2. **Safari / Firefox** — พฤติกรรม `focus({preventScroll:true})` + การกระโดด anchor ควบคู่กันอาจต่าง browser (ลำดับ focus/scroll race) ไม่ได้ทดสอบ
3. **No-JS รันจริง** — ชุดแก้เป็น JS ล้วน (handler อยู่ใต้ `<script>`); โหมดไม่มี JS ไม่เกี่ยวข้องกับ N-1 (แผงไม่ถูกปิดอัตโนมัติตั้งแต่ต้น) แต่ยังไม่ได้รันยืนยันในรอบนี้
4. **ขอบเขตไฟล์อื่น** — รอบนี้ตรวจเฉพาะ N-1 และ regression จุดสัมผัสตามโจทย์ ไม่ได้ตัดสินประเด็นอื่นในรีวิวเดิม/ใบ re-verify ใหม่ (ผลเหล่านั้นยังคงอ้างอิงตามเอกสารเดิม โดยเฉพาะ verdict รวม GO-MINOR-FIXES ใน `WAVE3-A11Y-REVERIFY.md` ซึ่งใบนี้ไม่ได้ยกเลิกหรือยืนยันซ้ำทั้งฉบับ)

## สรุปส่ง CEO

ข้อสังเกต **N-1 ตัดสิน ✅ PASS** สำหรับชุด sha `9e539566…` / `6f3ca4d1…`: อาการเดิม (focus หล่น `<body>` หลัง Enter ที่ลิงก์เมนูมือถือ) ไม่เกิดขึ้นอีกในทุกเส้นทางที่วัด — คีย์บอร์ด 2 ลิงก์ (`#what`, `#status`) และคลิกเมาส์ (`#faq`) ล้วนจบที่ `SECTION` ปลายทาง โดยมีแผงปิดถูกต้องทุกครั้ง ขอบบนปลายทางคง 72px ไม่ถูก header บัง และ Escape-from-button กับ Tab walk บน desktop ไม่ถดถอย — พร้อมให้ CEO ปิดงาน draft ในมิติ N-1 นี้ (รายการ NOT VERIFIED ข้างต้นเป็นอำนาจ CEO/Owner ในการยอมรับก่อนเผยแพร่จริงตามเดิม)

---
*Accessibility Auditor (ผู้ตรวจเดิม) · 2026-12-11 · วัดเองใน Chrome จริงบนเซิร์ฟเวอร์ที่เปิดเอง — ไม่ได้แก้ `website/*` ในรอบตรวจ · ผู้ตรวจรับ: CEO*

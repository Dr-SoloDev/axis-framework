# AXIS Website — UI Spec (Wave 2A)

> **สถานะ:** สเปก UI ระดับ pixel สำหรับ Wave 2B — frontend สร้างตามไฟล์นี้ + `WEBSITE-VISUAL-DIRECTION.md` ได้โดยไม่ต้องตีความขนาด/ระยะ/สี
> **เจ้าของงาน:** `@nak-aukbaep-ui` (UI Designer) · **ผู้ตรวจ:** CEO (Wave 2A) · frontend/QA ใช้ §10 เป็นเกณฑ์ใน Wave 2B/3
> **วันที่:** 2026-12-11 · **ขอบเขต:** เอกสารนี้เท่านั้น — ห้ามแก้ `website/index.html`/`website/styles.css` ในรอบนี้ (เป็นงาน Wave 2B)
> **แหล่งที่ล็อกแล้ว:** `WEBSITE-VISUAL-DIRECTION.md` (token/type/layout กติกาสี) · `WEBSITE-MVP-BRIEF.md` §5 (ลำดับส่วน) · `WEBSITE-TECH-PLAN.md` (static ไม่มี build) · ค่าจริงใน `solocorp_app/static/app.css` + `home.css` (อ่านประกอบ)
> **การตัดสินที่ document นี้ทำแทน CEO guidance:** light เป็นค่าเริ่ม โหมดมืดตาม `prefers-color-scheme` เท่านั้น (ไม่มีปุ่มสลับธีมใน MVP) · ห้าม `--faint` เป็นข้อความ · ห้ามขาวบน `--accent-2` · ข้อความเขียวใช้ `--ok-text #15803D` · touch target ≥44px · ไม่มี horizontal scroll ที่ 360px และ 320px

## 0. กติกาการใช้เอกสารนี้ (อ่านก่อนสร้าง)

1. ค่าทุกตัวในเอกสารนี้เป็นค่าบังคับ (บังคับ = QA ตรวจไม่ผ่านถ้าต่าง) เว้นหัวข้อที่ระบุชัดว่า "จุดเปิด" ใน §11
2. ลำดับส่วนยึด `WEBSITE-MVP-BRIEF.md` §5: Hero → What → How → Who → Status → Get started → FAQ → CTA ท้ายหน้า → Footer ส่วน `VISUAL-DIRECTION §4` ใช้เป็นรายการ component ห้ามสลับลำดับเอง
3. สี/ฟอนต์/type scale ยึด `VISUAL-DIRECTION §2–§3` และตาราง token ใน §2 ของเอกสารนี้ — ค่าใดขัดกัน ให้หยุดและรายงาน CEO ห้ามแก้ token เอง (การเปลี่ยนทิศ brand เป็น L5 Owner)
4. ห้ามโหลดฟอนต์/รูป/ไอคอน/script จากภายนอก ห้าม `@font-face` ห้าม framework ห้าม build step — ไฟล์เว็บมี `website/index.html` + `website/styles.css` + inline `<script>` ขนาดเล็กตาม §6.5/§6.9 เท่านั้น

---

## 1. โครงหน้าและคอนเทนเนอร์

### 1.1 ค่าคอนเทนเนอร์ (บังคับทุกหน้า)

| รายการ | ค่า |
|:--|:--|
| กล่องคอนเทนเนอร์หลัก (`.container`) | `max-width: 1080px; margin-inline: auto;` |
| padding ข้าง desktop/tablet (>720px) | `padding-inline: 24px` |
| padding ข้าง mobile (≤720px) | `padding-inline: 16px` |
| คอลัมน์อ่านหนังสือ (`.reading`) | `max-width: 740px; margin-inline: auto` (ใช้กับ Who / FAQ / Get started / CTA ท้ายหน้า และข้อความนำของ Hero) |
| `box-sizing` | `border-box` ทั่วทั้งหน้า (`* { box-sizing: border-box }`) |
| พื้นหลัง `body` | `var(--bg)` ล้วน — ห้าม gradient ทั้งหน้า ห้ามภาพพื้นหลัง ห้ามวิดีโอ |

### 1.2 ลำดับส่วนในหน้า (id ของ anchor ใช้ตามนี้เป๊ะ)

| # | ส่วน | `id` | ความกว้างเนื้อหา | หมายเหตุเชิงโครงสร้าง |
|:-:|:--|:--|:--|:--|
| 0 | Skip link «ข้ามไปที่เนื้อหา» | — | — | องค์ประกอบแรกที่ tab ถึง (§4.1) |
| 1 | Header/Nav (sticky) | — | `.container` | §4 |
| 2 | Hero | `id="top"` บน `<body>`; ส่วน hero ไม่มี id แยก | `.reading` กึ่งกลาง | mark → eyebrow pill → H1 → lead → CTA → code block (§5.1) |
| 3 | What — AXIS คืออะไร | `id="what"` | `.container` | การ์ด 3 ใบ (§5.2) |
| 4 | How — งานแรก 4 ขั้นตอน | `id="how"` | `.container` | ขั้นตอน 4 ขั้น (§5.3) |
| 5 | Who — เหมาะกับใคร | `id="who"` | `.reading` | §5.4 |
| 6 | Status — สถานะจริง | `id="status"` | `.container` | คอลัมน์สถานะ 2 คอลัมน์ (§5.5) |
| 7 | Get started — เริ่มติดตั้ง | `id="get-started"` | `.reading` | ข้อกำหนดเบื้องต้น + code block + ลิงก์เอกสาร (§5.6) |
| 8 | FAQ | `id="faq"` | `.reading` | `<details>` 7 ข้อ (§5.7) |
| 9 | CTA ท้ายหน้า | ไม่มี id (ใช้ `aria-labelledby` ชี้หัวข้อ) | `.reading` กึ่งกลาง | พื้น `--bg-soft` (§5.8) |
| 10 | Footer | — | `.container` | §5.9 |

ทุก `<section>` ที่ไม่ใช่ Hero และไม่ใช่ CTA ท้ายหน้า มี `border-top: 1px solid var(--line-soft)` และ `scroll-margin-top: 72px` (header 56px + ระยะหายใจ 16px) — CTA ท้ายหน้าใช้ `border-top: 1px solid var(--line)` แทน

### 1.3 Spacing scale (4pt — ห้ามใช้ค่าระหว่างขั้น)

`4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96`

| บริบท | ค่า desktop/tablet | ค่า mobile ≤720px |
|:--|:--|:--|
| padding บน–ล่างของทุก section | `64px` | `48px` |
| ช่องว่างหัวส่วน: eyebrow → H2 | `margin-bottom: 12px` ที่ eyebrow | เท่าเดิม |
| ช่องว่าง H2 → ข้อความนำ | `margin-bottom: 12px` ที่ H2 | เท่าเดิม |
| ช่องว่างข้อความนำ → เนื้อหากริด/แผง | `margin-bottom: 32px` | `24px` |
| ช่องว่างระหว่างการ์ด/ขั้น/แผง (grid `gap`) | `16px` | `16px` |
| ภายในบล็อกข้อความอ่าน (`.prose p`) | `<p>` ทุกตัว `margin: 0 0 16px` ยกเว้นตัวสุดท้าย `margin-bottom: 0` | เท่าเดิม |
| รายการ `<li>` ในรายการอ่าน | `margin-bottom: 8px` · `<ul>` มี `padding-left: 24px; margin: 0 0 16px` | เท่าเดิม |

### 1.4 Radius (บังคับ)

การ์ด/แผง `14px` · code block `10px` · ปุ่ม/pill/badge `999px` · brand mark ใหญ่ `16px` · brand mark ใน nav `8px` · ปุ่มคัดลอก `8px` · ห้ามตั้ง radius ค่าอื่น

---

## 2. Design Tokens — Light / Dark

คัดลอกจาก `solocorp_app/static/app.css` ตาม `VISUAL-DIRECTION §2.1` ห้ามแก้ค่า hex — เพิ่มเฉพาะ `--ok-text` (light) ตามที่ visual direction กำหนดไว้แล้ว ให้ใช้ Dark ผ่าน media query เท่านั้น ห้ามใช้ `data-theme` และห้ามมีปุ่มสลับธีมใน MVP (§4.3)

```css
:root {
  color-scheme: light dark;
  --bg: #ffffff;          /* พื้นหลังหน้า */
  --bg-soft: #f7f7f7;     /* พื้นแถบรอง / header fallback / พื้น CTA ท้ายหน้า */
  --panel: #ffffff;       /* พื้นการ์ด */
  --panel-2: #f0f0f1;     /* พื้น hover · เม็ดไอคอน · พื้น code block (light) */
  --line: #e5e5e7;        /* เส้นแบ่งตกแต่ง */
  --line-soft: #ececee;   /* เส้นแบ่งจาง / เส้นใต้ header */
  --text: #101012;        /* ข้อความหลัก */
  --muted: #5f5f63;       /* ข้อความรองที่มีความหมาย */
  --faint: #8e8e93;       /* ตกแต่งล้วน — ห้ามเป็นข้อความที่มีความหมาย (§2.2) */
  --hover: #f0f0f1;
  --accent: #6a55d6;      /* ปุ่มหลัก · ลิงก์ · focus ring */
  --accent-2: #7c6cf0;    /* ตกแต่งล้วน — ห้ามเป็นพื้นปุ่ม/สีลิงก์ (§2.2) */
  --accent-ink: #ffffff;  /* ข้อความบน --accent */
  --ok: #16a34a;          /* dot / เส้นขอบสถานะ — ห้ามเป็นข้อความปกติใน light */
  --ok-text: #15803d;     /* ข้อความสถานะสำเร็จใน light (5.02:1) */
  --warn: #b45309;
  --bad: #b91c1c;
  --panel-shadow: 0 2px 14px rgba(16, 16, 20, 0.07);
  /* อ้างอิงเงา: MVP นี้ไม่ใช้เงาบนการ์ด (ดู §5.2) — token นี้เก็บไว้เผื่อแผงลอยเท่านั้น */
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --bg: #000000;
    --bg-soft: #0a0a0b;
    --panel: #111113;
    --panel-2: #1c1c1f;
    --line: #26262b;
    --line-soft: #1e1e22;
    --text: #fcfcfc;
    --muted: #9e9e9e;
    --faint: #767676;     /* ใช้บนพื้น --bg เท่านั้น ใน dark ห้ามบน --panel/--panel-2 */
    --hover: #1e1e21;
    --accent: #a78bfa;
    --accent-2: #7c6cf0;  /* ตกแต่งล้วนทั้งสองธีม */
    --accent-ink: #1d1145;
    --ok: #4ade80;
    --ok-text: #4ade80;   /* dark ใช้ค่าเดียวกับ --ok (12.05:1 บน --bg) */
    --warn: #e3b341;
    --bad: #f06a6a;
    --panel-shadow: 0 8px 30px rgba(0, 0, 0, 0.45);
  }
}
```

### 2.1 ตาราง token ที่ frontend ต้องใช้ (สรุปหน้าเดียว)

| Token | Light | Dark (`prefers-color-scheme: dark`) | ใช้กับ |
|:--|:--|:--|:--|
| `--bg` | `#FFFFFF` | `#000000` | body, พื้น header โปร่ง |
| `--bg-soft` | `#F7F7F7` | `#0A0A0B` | พื้น CTA ท้ายหน้า, พื้น code block (dark) |
| `--panel` | `#FFFFFF` | `#111113` | พื้นการ์ด/แผงสถานะ |
| `--panel-2` | `#F0F0F1` | `#1C1C1F` | เม็ดไอคอน, พื้น active ของ nav, พื้น code block (light) |
| `--line` / `--line-soft` | `#E5E5E7` / `#ECECEE` | `#26262B` / `#1E1E22` | เส้นตกแต่ง/faint divider เท่านั้น |
| `--text` | `#101012` | `#FCFCFC` | ข้อความหลัก |
| `--muted` | `#5F5F63` | `#9E9E9E` | ข้อความรองที่มีความหมาย, ขอบปุ่มรอง/ขอบ interactive |
| `--accent` | `#6A55D6` | `#A78BFA` | ปุ่มหลัก, ลิงก์, focus ring |
| `--accent-2` | `#7C6CF0` | `#7C6CF0` | ตกแต่งไม่มีข้อความปกติเท่านั้น |
| `--accent-ink` | `#FFFFFF` | `#1D1145` | ตัวอักษรบน `--accent` |
| `--ok-text` | `#15803D` | `#4ADE80` | ข้อความสถานะสำเร็จเท่านั้น |
| `--ok` / `--warn` / `--bad` | `#16A34A` / `#B45309` / `#B91C1C` | `#4ADE80` / `#E3B341` / `#F06A6A` | dot เส้นขอบ (ข้อความสถานะดูข้อห้าม §2.2) |

### 2.2 กฎห้ามใช้สีแบบ naive (ตรวจใน QA — ฝ่าฝืนข้อใดข้อหนึ่ง = ไม่ผ่าน)

ที่มาและตัวเลข contrast: `VISUAL-DIRECTION §2.2–§2.3` (คำนวณตามสูตร WCAG luminance แล้ว) — ห้ามสร้างคำอธิบายใหม่ทับ

1. **ห้าม `--faint` เป็นข้อความที่มีความหมาย** — light `#8E8E93` บนขาว = 3.26:1 (ตกเกณฑ์ข้อความปกติ 4.5:1) · dark `#767676` บน `--bg` = 4.62:1 ใช้ได้เฉพาะบนพื้นหน้า บน `--panel` = 4.15:1 ห้ามใช้ · ข้อความที่มีความหมายทุกตัวตั้งแต่ caption 12.5px ลงไปใช้ `--muted` เป็นขั้นต่ำ
2. **ห้ามขาวบน `--accent-2`** — ขาวบน `#7C6CF0` = 3.99:1 ตกเกณฑ์ข้อความปกติทั้งสองธีม · `--accent-2` ห้ามเป็นพื้นปุ่มที่มีข้อความปกติ ห้ามเป็นสีลิงก์ ใช้ได้เฉพาะ brand mark/พื้นตกแต่งที่ไม่มีข้อความอ่านเดี่ยว
3. **ห้าม `--ok #16A34A` เป็นข้อความใน light** — บนขาว = 3.30:1 ตกเกณฑ์ · ข้อความสำเร็จใน light ใช้ `--ok-text #15803D` (5.02:1) เท่านั้น · `--ok` ใช้กับ dot 7px และเส้นขอบเท่านั้น · dark ข้อความสำเร็จใช้ `--ok-text #4ADE80`
4. **ห้ามสีฟ้า placeholder `#7DD3FC` และส้ม `#FF6B35` ของเอกสารเก่า** — `#7DD3FC` เป็นข้อความบนขาว = 1.67:1 · ขาวบนส้ม = 2.84:1 · ทั้งสองสีห้ามปรากฏใน `styles.css` (QA grep = 0)
5. **ห้ามใช้ `--line`/`--line-soft` เป็นขอบเดียวที่บอกว่า element โต้ตอบได้** — เส้น hairline เหล่านี้มี contrast ต่ำกว่าเกณฑ์ non-text 3:1 โดยตั้งใจ · ขอบของปุ่มคัดลอก/ปุ่มรองที่สื่อ boundary ใช้ `1px solid var(--muted)` (light 6.36:1 · dark 7.84:1 บนพื้นหน้า)
6. **ห้ามสื่อสถานะด้วยสีอย่างเดียว** (WCAG 1.4.1) — dot ทุกจุดต้องมีคำพูดประกอบในบรรทัดเดียวกัน เช่น `● พร้อมใช้งาน` ห้ามมี dot เปล่าเป็นข้อมูลชิ้นเดียว
7. **ห้าม `opacity` < 1 กับข้อความที่มีความหมาย** — ห้ามลอก `.chip--muted { opacity: .8 }` จากแอปมาใช้กับเว็บ เพราะทำให้ตัวเลขในตาราง §2.2 ไม่ตรงค่าจริงที่ผู้ใช้เห็น
8. **ลิงก์ในเนื้อความ** ใช้สี `--accent` ห้าม `--accent-2` · สถานะปกติไม่มีขีดเส้นใต้ · hover/focus-visible ต้องขีดเส้นใต้เสมอ (ห้ามพึ่งสีอย่างเดียวแยกแยะลิงก์จากข้อความปกติ)

---

## 3. ตัวอักษร (System Stack เท่านั้น)

ห้าม `@font-face` ห้าม `<link>` ฟอนต์ภายนอก ห้าม `@import` — ใช้ stack นี้ตรง ๆ (ต่อเนื่องจาก `VISUAL-DIRECTION §3`)

```css
:root {
  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", "Garuda", sans-serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, Consolas, "JetBrains Mono", monospace;
}
body { font-family: var(--font-sans); }
```

### 3.1 Type scale (ค่าบังคับ — 1rem = 16px)

| บทบาท | ขนาด | น้ำหนัก | line-height | สี/หมายเหตุ |
|:--|:--|:--|:--|:--|
| H1 (Hero) | `clamp(32px, 5vw, 48px)` | 650 | 1.15 | `--text` · `letter-spacing: -0.02em` · `margin: 0 0 16px` · ที่ ≤720px ค่า clamp ตกที่ 32px เสมอ |
| Lead ใต้ H1 | 20px (≤720px: 18px) | 400 | 1.55 | `--muted` · `max-width: 640px` · `margin: 0 auto 32px` |
| H2 ส่วน | 28px (≤720px: 24px) | 650 | 1.25 (≤720px: 1.3) | `--text` · `letter-spacing: -0.01em` · `margin: 0 0 12px` |
| H3 การ์ด/ขั้น/แผง | 20px (≤720px: 18px) | 600 | 1.3 | `--text` · `margin: 0 0 8px` (ในขั้นตอนใช้ 18px/600 — ดู §5.3) |
| Body/ข้อความอ่าน | **16px** | 400 | **1.55** | `--text` · ห้ามต่ำกว่า 1.5 สำหรับภาษาไทย |
| Small (คำอธิบายการ์ด/ขั้น/แผง) | 14px | 400 | 1.55 | `--muted` |
| Caption/meta | 12.5px | 400 | 1.5 | `--muted` เท่านั้น ห้าม `--faint` |
| Eyebrow | 12px | 700 | 1.4 | `--accent` · `text-transform: uppercase; letter-spacing: 0.04em` · `margin: 0 0 12px` |
| Nav link/brand | ลิงก์ 14px/500/1.4 · ชื่อ AXIS 16px/650/1.2 | — | — | ลิงก์ `--muted` → hover `--text` |
| ปุ่มหลัก | 15px | 600 | 1.4 | `--accent-ink` บน `--accent` |
| Badge/pill สถานะ | 12px | 600 | 1.4 | padding `3px 10px` · radius `999px` |
| Mono/code | 13px | 400 | 1.7 | ใช้เฉพาะ code block, คำสั่ง inline, sha256 |
| Footer ข้อความ | 12.5px | 400 | 1.6 | `--muted` · หัวคอลัมน์ลิงก์ 14px/650/1.4 `--text` |

กฎท้าย type scale: (1) ห้าม `font-weight` ต่ำกว่า 400 กับข้อความที่มีความหมาย (2) `overflow-wrap: anywhere` ใช้ได้เฉพาะคำยาว/URL/code inline ห้ามใช้กับย่อหน้าไทยปกติ (3) ความกว้างบรรทัดอ่านของ `.reading` ไม่เกิน 740px ตาม §1.1

### 3.2 โครง HTML พื้นฐานที่ต้องมี (frontend ห้ามลดทอน)

`<html lang="th">` · `<meta name="color-scheme" content="light dark">` · `<meta name="viewport" content="width=device-width, initial-scale=1">` · `<title>` มีคำว่า AXIS · `<main id="main" tabindex="-1">` ครอบ §1.2 ข้อ 2–9 · landmarks `header`/`nav`/`main`/`footer` ครบ · H1 มีเพียงตัวเดียวต่อหน้า (Hero) · favicon ใช้ inline SVG data-URI เท่านั้น ไม่โหลดไฟล์ภายนอก:

```html
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%236A55D6'/%3E%3Ctext x='16' y='23' font-family='sans-serif' font-size='19' font-weight='700' fill='white' text-anchor='middle'%3EA%3C/text%3E%3C/svg%3E">
```

H1 ใน Hero เป็นข้อความอังกฤษจาก messaging แบบ A — ใส่ `lang="en"` ที่ตัว `<h1>` เพราะ `<html>` เป็น `lang="th"`

---

## 4. Header / Nav (sticky — ตัดสินแล้ว ไม่ต้องเลือกใหม่)

### 4.1 พฤติกรรม scroll ที่เลือก + เหตุผล

**เลือก: `position: sticky; top: 0` ตลอดทั้งหน้า — ไม่ใช้ fixed ไม่ซ่อนเมื่อเลื่อน ไม่เลื่อนตามแนวตั้งแบบ JS**

- เหตุผล: header ต้องถือทางลัดไป `Get started` + ป้าย pre-release ตลอดการอ่านหน้าเดียวยาว (ข้อกำหนด header ใน MVP brief §5) โดยไม่ต้องเขียน JS sticky/fixed offset เอง — sticky อยู่ใน flow ปกติ ไม่ต้องเผื่อ padding ให้ body ไม่เกิดช่องว่างทับเนื้อหา ไม่ต้องคำนวณ offset เวลา anchor กระโดด (ใช้ `scroll-margin-top: 72px` จุดเดียวได้ครบทุก section)
- ทางที่ปฏิเสธ: fixed + hide-on-scroll (ต้องการ JS วัดทิศทางการเลื่อน เพิ่มพื้นผิวบั๊กและ motion ที่ขัดกฎ §7) · header แบบไม่ sticky (ผู้อ่านเลื่อนลงไปส่วน Status แล้วย้อนกลับขึ้นข้างบนเสียจังหวะ — ขัดหน้าที่ของ header ใน brief §5)

### 4.2 ขนาดและพื้น (ค่าบังคับ)

| รายการ | ค่า |
|:--|:--|
| ความสูงแถบหลัก | `56px` (ต่อเนื่อง `.topbar` ของแอป) |
| โครงสร้างภายใน | `.container` แถวเดียว: brand (ซ้าย) · รายการลิงก์ (กลาง–ซ้ายต่อจาก brand) · กลุ่มขวา (ลิงก์ติดตั้งแบบข้อความ + ปุ่มเมนูเฉพาะ ≤900px) |
| พื้นเริ่มต้น (fallback บังคับมาก่อน) | `background: var(--bg)` พื้นทึบ |
| พื้นเมื่อรองรับ `color-mix` | `background: color-mix(in srgb, var(--bg) 92%, transparent)` + `backdrop-filter: blur(8px)` ใส่ภายใต้ `@supports` เท่านั้น — เบราว์เซอร์ที่ไม่รองรับเห็นพื้นทึบตาม fallback ด้านบน |
| เส้นใต้header | `border-bottom: 1px solid var(--line-soft)` |
| `z-index` | `50` (skip link `100`) |
| Brand mark ใน nav | กล่อง `32×32px` radius `8px` พื้น `--accent` ตัว `A` สี `--accent-ink` 16px/700 อยู่กึ่งกลาง · `aria-hidden="true"` (มีข้อความ `AXIS` ข้าง ๆ ทำหน้าที่ชื่ออยู่แล้ว) |
| ชื่อแบรนด์ | ข้อความ `AXIS` 16px/650 `--text` + pill `Pre-release` ข้างชื่อ (badge §6.4) · pill นี้ซ่อนที่ ≤720px (Hero ยังมี eyebrow pill แสดงสถานะซ้ำ ดู §5.1) |

### 4.3 รายการลิงก์ใน nav (ชุดนี้ชุดเดียว ห้ามเพิ่ม/ตัด)

| ลำดับ | ข้อความลิงก์ | ปลายทาง | หมายเหตุ |
|:-:|:--|:--|:--|
| 1 | ภาพรวม | `#what` | |
| 2 | วิธีทำงาน | `#how` | |
| 3 | สถานะจริง | `#status` | ต้องเห็นจาก header ตาม brief §5 ข้อ 0 |
| 4 | ติดตั้ง | `#get-started` | กลุ่มขวาเป็นลิงก์ข้อความ เริ่มติดตั้ง (ดูด้านล่าง) ห้ามทำเป็นปุ่มพื้น accent ใน header |
| 5 | คำถามที่พบบ่อย | `#faq` | |

- ลิงก์หน้าที่ผู้ใช้อยู่ปัจจุบัน (ค่าเริ่มต้นของหน้านี้ = Hero/ภาพรวม) ใส่ `aria-current="page"` ที่ลิงก์นั้น และ active state เป็นพื้น `--panel-2` + ข้อความ `--text` (แพทเทิร์น `.nav-item.active` ของแอป — ห้ามแถบ accent ใต้ลิงก์)
- กลุ่มขวาของ header เป็น **ลิงก์ข้อความ** «เริ่มติดตั้ง» สี `--accent` (ไม่ใช่ปุ่มหลัก) — เหตุผล: ปุ่มพื้น accent เต็มรูปแบบมีได้เพียงตำแหน่ง Hero และ CTA ท้ายหน้า (§6.1) เพื่อไม่ให้มี CTA แข่งกันหลายจุดตาม MVP brief §4.3 · ลิงก์นี้ซ่อนที่ ≤720px (ปุ่มเมนูและ CTA ใน Hero อยู่ใกล้จออยู่แล้ว)
- **ไม่มีปุ่มสลับธีม** — โหมดมืดมาจาก `prefers-color-scheme` ของผู้ใช้ตามการตัดสินในหัวเอกสาร · ห้ามเพิ่มปุ่ม toggle/ไอคอนพระจันทร์ใน MVP

### 4.4 พฤติกรรม ≤900px (tablet รวม mobile — เมนูยุบ)

- ที่ความกว้าง **≤900px**: ซ่อนรายการลิงก์กลางทั้งหมด แสดงปุ่มเมนู `44×44px` ที่มุมขวาของแถบ (ไอคอนเส้นสามเส้นสร้างด้วย CSS หรืออักษร `≡` เป็นข้อความ — ห้ามโหลดรูปไอคอน) ปุ่มมี `aria-expanded="false"` เริ่มต้น และ `aria-controls` ชี้ไอดีของแผงเมนู
- แผงเมนูเมื่อเปิด: บล็อกเต็มความกว้างใต้แถบ header อยู่ใน flow ของ `<header>` (ไม่ใช้ overlay/fixed ข้ามหน้า ไม่ล็อก scroll ของหน้า) · ลิงก์ในแผงเรียงแนวตั้งตัวละแถว `min-height: 44px; padding: 12px 16px; display: flex; align-items: center` คั่นด้วย `border-top: 1px solid var(--line-soft)` (แถวแรกไม่มีเส้น) · ปิดแผงเมื่อกดลิงก์ในแผง (anchor พาไปส่วนปลายทางตามปกติ)
- **ไม่มี bottom tab bar** ในทุกขนาดจอ — แพทเทิร์นนั้นเป็นของแอปมือถือ ห้ามลอกมาใช้บนเว็บ
- พฤติกรรมนี้ต้องทำงานโดยมี JS แค่เปิด/ปิดแผง (§6.5) — ถ้า JS ปิดอยู่ แผงเมนูต้องแสดงรายการลิงก์ไว้เลย (ห้ามซ่อนลิงก์ทั้งหมดจนผู้ใช้ไปต่อไม่ได้)

### 4.5 สถานะของลิงก์ nav (ทุกตัวทุกขนาดจอ)

| สถานะ | พื้น | ข้อความ | ขอบ/อื่น ๆ |
|:--|:--|:--|:--|
| ปกติ | โปร่ง | `--muted` 14px/500 | `border-radius: 999px` · `min-height: 44px` · `padding: 0 12px` · `display: inline-flex; align-items: center` |
| Hover | `--hover` | `--text` | ไม่มีขีดเส้นใต้ |
| Active/ปัจจุบัน (`aria-current`) | `--panel-2` | `--text` | ไม่มีขีดเส้นใต้ |
| Focus-visible | โปร่งหรือ `--hover` ตามสถานะเดิม | คงเดิม | `outline: 2px solid var(--accent); outline-offset: 2px` (`:focus-visible` เท่านั้น — ห้าม `:focus` ทั่วไป) |
| Active (ขณะกดค้าง) | `--panel-2` | `--text` | ไม่ขยับตำแหน่ง (ไม่มี transform) |

---

## 5. ส่วนเนื้อหาแต่ละส่วน (ขนาด/ระยะบังคับต่อส่วน)

ลำดับ spacing ภายในทุกส่วนใช้ตัวเลขจาก §1.3 — ตารางนี้ล็อกค่าเฉพาะส่วนที่ต่างจากค่าเริ่มต้น

### 5.0 Eyebrow + หัวส่วนมาตรฐาน (ทุก section เนื้อความ)

```html
<p class="eyebrow">ภาพรวม</p>
<h2>AXIS คืออะไร</h2>
<p class="section-lead">…</p>   <!-- 14–16px --muted, max-width 740px, margin 0 0 32px (24px ที่ ≤720px) -->
```

- Eyebrow เป็นข้อความไทยตัวพิมพ์เล็กแปลงเป็นตัวใหญ่ด้วย CSS ตาม type scale §3.1 — ข้อความ eyebrow ประจำส่วน: What=`ภาพรวม` · How=`วิธีทำงาน` · Who=`เหมาะกับใคร` · Status=`สถานะจริง` · Get started=`เริ่มติดตั้ง` · FAQ=`คำถามที่พบบ่อย`

### 5.1 Hero

| รายการ | ค่าบังคับ |
|:--|:--|
| พื้นหลัง | `--bg` ล้วน ห้าม gradient/ภาพ/วิดีโอ |
| padding ของ section | `padding-block: 64px 48px` (≤720px: `48px 40px`) |
| การจัดวาง | `text-align: center` ภายใน `.reading` · code block ข้างใต้จัดชิดซ้ายเสมอ (`text-align: left` เฉพาะบล็อก) |
| Brand mark ใหญ่ | `72×72px` radius `16px` พื้น `--accent` ตัว `A` สี `--accent-ink` 32px/700 กึ่งกลางกล่อง · `margin: 0 auto 24px` · `aria-hidden="true"` (≤720px: `56×56px` ตัว `A` 24px) |
| Eyebrow pill | pill สถานะ «Pre-release · Local-first · รันบนเครื่องคุณ» — โครง badge §6.4 ข้อความ `--muted` ขอบ `--line` บนพื้น `--panel` · `margin: 0 0 16px` (pill อยู่เหนือ H1 เสมอ ห้ามย้ายไป footer อย่างเดียว) |
| H1 | ข้อความอังกฤษแบบ A จาก messaging: `One Axis, Multiple Identities.` (ใส่ `lang="en"`) · type scale §3.1 · `margin: 0 0 16px` |
| Lead | ข้อความอธิบายงานแรกที่ได้ไฟล์จริง 1–2 บรรทัด ใช้ถ้อยคำจาก messaging แบบ A (subhead) ห้ามแต่งคำอ้างใหม่ · `margin: 0 auto 32px` |
| แถว CTA | `display: flex; gap: 12px; justify-content: center; flex-wrap: wrap` · ปุ่มหลัก (§6.1) + ลิงก์รองแบบข้อความ (§6.2) · `margin-bottom: 32px` |
| แถว CTA ที่ ≤720px | `flex-direction: column; align-items: stretch` — ปุ่มหลักและลิงก์รองกว้างเต็มแถว `width: 100%` ข้อความกึ่งกลาง |
| Code block ใน Hero | `.codeblock` ตาม §6.3 ความกว้างเต็ม `.reading` (`max-width: 740px; margin-inline: auto`) เนื้อหา 2 บรรทัดตามตาราง §6.3 |

### 5.2 What — การ์ด 3 ใบ

หัวส่วนใช้โครง §5.0 (eyebrow `ภาพรวม` · H2 `AXIS คืออะไร`) แล้วตามด้วยกริดการ์ด — **ไม่มีส่วน Features แยก** กริด 3 ใบนี้คือกริดการ์ดของหน้าทั้งหน้า ห้ามสร้างกริดที่สองซ้ำ

| รายการ | ค่า |
|:--|:--|
| กริด desktop (>900px) | `grid-template-columns: repeat(3, 1fr); gap: 16px` |
| กริด tablet (721–900px) | `repeat(2, 1fr)` — การ์ดใบที่ 3 `grid-column: 1 / -1` (เต็มแถวล่าง) |
| กริด mobile (≤720px) | `1fr` เรียงแนวตั้ง |
| การ์ด | พื้น `--panel` · `border: 1px solid var(--line)` · radius `14px` · `padding: 20px` (≤720px: `16px`) · `box-shadow: none` ทุกสถานะ (ไม่มี hover lift) |
| เม็ดตัวเลขในการ์ด | กล่อง `40×40px` radius `12px` พื้น `--panel-2` ตัวเลข `01`/`02`/`03` ฟอนต์ mono 13px/700 สี `--accent` กึ่งกลาง · `margin-bottom: 16px` — ใช้ตัวเลขข้อความแทนรูปไอคอน ห้ามโหลดไอคอนภายนอก ห้ามระบายสีแยกแผนกแบบ dept chip ของแอป |
| หัวข้อการ์ด (H3) | `margin: 0 0 8px` — เรื่องประจำการ์ด: ใบที่ 1 «งานมีเจ้าของเป็นแผนก» · ใบที่ 2 «รันบนเครื่องของคุณ» · ใบที่ 3 «พิสูจน์ได้ด้วยไฟล์จริง» (เนื้อความหยิบจากเสาหลัก 3 ข้อใน messaging §3 ห้ามแต่งสถาปัตย์ Central Bus เพิ่มจาก README/ARCHITECTURE) |
| ข้อความการ์ด | 14px `--muted` `margin: 0` |
| ลิงก์ในการ์ด (ถ้ามี) | «อ่านต่อ» สี `--accent` `margin-top: 16px` `display: inline-block` ขีดเส้นใต้เฉพาะ hover/focus-visible ตาม §2.2 ข้อ 8 · ปลายทางหยิบจาก §11 จุดเปิดข้อ 1 |

### 5.3 How — ขั้นตอน 4 ขั้น

หัวส่วนใช้โครง §5.0 (eyebrow `วิธีทำงาน` · H2 ใช้ข้อความบอกว่าเป็นงานแรก 4 ขั้นตอนตาม brief §5 ข้อ 3 — หัวข้อจริงใช้ตัวอักษร: «งานแรกของคุณใน 4 ขั้นตอน») แล้วตามด้วย `<ol class="steps">` ซึ่งเป็นโครงสร้างลำดับขั้นตามความหมายโดยตรง ห้ามทำเป็น `<div>` ล้วน

| รายการ | ค่า |
|:--|:--|
| กริด desktop (>900px) | `repeat(4, 1fr); gap: 16px` |
| กริด tablet (721–900px) | `repeat(2, 1fr)` (2×2) |
| กริด mobile (≤720px) | `1fr` เรียงแนวตั้ง |
| ขั้นแต่ละขั้น | พื้น `--panel` · `border: 1px solid var(--line)` · radius `14px` · `padding: 20px` (≤720px: `16px`) |
| วงหมายเลขขั้น | วงกลม `32×32px` พื้น `--accent` ตัวเลขสี `--accent-ink` 14px/700 กึ่งกลาง · `margin-bottom: 16px` · ตัวเลขเป็นข้อความใน HTML (screen reader อ่านลำดับขั้นจาก `<ol>` อยู่แล้ว) |
| หัวข้อขั้น (H3) | 18px/600/1.3 `--text` `margin: 0 0 8px` |
| ข้อความขั้น | 14px `--muted` `margin: 0` · คำสั่งจริงใช้ `<code>` inline ตาม §6.3 |
| 4 ขั้นที่ต้องมี (เนื้อความยึด brief §5 ข้อ 3 + OUTSIDER-KIT §6) | 1) เปิดโมดูล Content Creator ที่หน้า Modules 1 คลิก (ขั้นนี้ไม่ต้องใช้ key) · 2) สั่งงานแรกด้วย `solocorp draft` (ใส่คำสั่งจริงจาก README) · 3) ได้ไฟล์ `.md` + SHA-256 + `human_review_required: true` · 4) รีวิวโดยคนก่อนใช้ — เป็น scaffold/draft ไม่พร้อมเผยแพร่ทันที |
| หมายเหตุใต้กริด | ย่อหน้าเดียว 14px `--muted` `margin-top: 16px` ความหมาย: ถ้ายังไม่เปิดโมดูลแล้วสั่ง `solocorp draft` คำสั่งจะหยุดที่ exit 1 พร้อมคำแนะนำเป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด (ห้ามสัญญาว่าเนื้อหาในไฟล์พร้อมเผยแพร่) |

### 5.4 Who — เหมาะกับใคร

หัวส่วนตามโครง §5.0 ภายใน `.reading` แล้วต่อด้วยสองกลุ่มรายการเรียงแนวตั้ง (ไม่ใช้กริด ไม่ใช้การ์ด):

| รายการ | ค่า |
|:--|:--|
| กลุ่ม | หัวข้อย่อย 14px/650 `--text` (`margin: 0 0 8px`) ตามด้วย `<ul>` รายการละบรรทัด 16px `--text` |
| สัญลักษณ์หน้ารายการ | ใช้ตัวอักษรข้อความ `✓` (กลุ่มเหมาะ) และ `✕` (กลุ่มไม่เหมาะ) เป็น `<span aria-hidden="true">` สี `--ok-text` / `--bad` ตามลำดับ (ห้ามใช้ `--ok` เป็นสีตัวอักษรใน light) · ความหมายครบถ้วนอยู่ในข้อความหัวข้อกลุ่ม สัญลักษณ์เป็นของตกแต่งประกอบเท่านั้น |
| เนื้อหา 3 รายการต่อกลุ่ม | «เหมาะ»: solo operator/developer ที่อยากลองติดตั้งเอง · ผู้ใช้ MCP ภายนอกที่ต้องการ department ตัวเดียวแบบ standalone · self-hosting builder ที่อยาก inspect config — «ไม่เหมาะ»: ผู้ต้องการ hosted ทีม/cloud ทันที · ผู้ต้องการชำระเงิน/ปลดล็อกแพ็ก · ผู้ต้องการสร้างภาพ/วิดีโอจริงในแอปตอนนี้ (ยึด brief §2/§5 ข้อ 4 ห้ามโปรยใส่ทุกกลุ่ม) |

### 5.5 Status — คอลัมน์สถานะ 2 คอลัมน์

หัวส่วนตามโครง §5.0 (ไม่ใส่ข้อความนำยาว — ข้อความนำถ้ามีใช้ 1 ประโยค 14px `--muted` `margin-bottom: 32px` เท่านั้น) แล้วตามด้วยกริด 2 คอลัมน์ — ส่วนนี้บังคับมีและห้ามซ่อนไว้ท้ายหน้า ห้ามย่อจนเหลือแต่ด้านบวก

| รายการ | ค่า |
|:--|:--|
| กริด desktop/tablet (>720px) | `repeat(2, 1fr); gap: 16px` |
| กริด mobile (≤720px) | `1fr` เรียงแนวตั้ง (คอลัมน์ «ทำได้วันนี้» มาก่อนเสมอ) |
| แผงแต่ละคอลัมน์ | พื้น `--panel` · `border: 1px solid var(--line)` · radius `14px` · `padding: 24px` (≤720px: `20px`) |
| หัวคอลัมน์ | H3 20px/600 `--text` มี dot `7px` นำหน้า (`flex: 0 0 7px; border-radius: 50%`) + ช่องว่าง `8px` · คอลัมน์ซ้ายหัวข้อ «ทำได้วันนี้» dot `--ok` ข้อความหัวข้อสี `--ok-text` · คอลัมน์ขวาหัวข้อ «ยังไม่ได้หรือยังไม่ผ่าน» dot `--warn` ข้อความหัวข้อสี `--warn` — dot มีคำพูดประกอบเสมอตาม §2.2 ข้อ 6 |
| แถวสถานะในแผง | แต่ละรายการเป็นบล็อก `padding-block: 12px` คั่นด้วย `border-bottom: 1px solid var(--line-soft)` ยกเว้นรายการสุดท้าย (ไม่มีเส้น) · บรรทัดหลัก 14px/600 `--text` · บรรทัดรายละเอียด 14px `--muted` `margin-top: 2px` |
| รายการคอลัมน์ซ้าย (ยึด brief §7.1) | แอป shell/home/registry/provider/track task path implement แล้ว · งานแรกได้ไฟล์จริง+sha256 โดยเปิด Content Creator ก่อน (ไม่ต้องใช้ key) · ใส่ provider key ของตัวเอง + เห็นต้นทุนก่อนรันเฉพาะรุ่นที่รู้จัก · evidence bundle + `verify.sh` ตรวจไฟล์ในเครื่องได้ (บอกชัดว่าไม่ใช่ลายเซ็นบุคคลที่สาม) |
| รายการคอลัมน์ขวา (ยึด brief §7.2) | การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่าน — ยังไม่มีผู้ใช้ภายนอกทดสอบ · การรับรองแอปแบบอิสระยังไม่ผ่าน · ทดสอบ provider จริงเพียง 1 ราย และ gateway แบบ `/responses` อย่างเดียวใช้ไม่ได้ · ยังไม่มี hosted/billing/marketplace/ทุก department พร้อมใช้ |
| ใต้กริด | ลิงก์ข้อความ «อ่านสถานะฉบับเต็มใน docs/STATUS.md» สี `--accent` `margin-top: 16px` ขีดเส้นใต้เฉพาะ hover/focus-visible · ปลายทางใช้จุดเปิดข้อ 1 ใน §11 |
| ข้อห้ามในส่วนนี้ | ห้ามแถบเปอร์เซ็นต์ความคืบหน้า ห้ามตัวเลขที่ไม่มีคำสั่งตรวจซ้ำ ห้ามคำว่า certified/audited กับตัวแอป (item ทุกแถวต้องจับคู่รหัสใน `WEBSITE-CLAIMS-GUARDRAIL.md` ได้ — frontend แนบตารางจับคู่ในรายงาน Wave 2B) |

### 5.6 Get started — เริ่มติดตั้ง

หัวส่วนตามโครง §5.0 ภายใน `.reading`: ข้อความนำ 1 ย่อหน้าบอกว่าเว็บนี้ให้แค่สรุปขั้นติดตั้ง ไม่คัดลอกคู่มือฉบับเต็ม ตามด้วยรายการข้อกำหนดและ code block:

| รายการ | ค่า |
|:--|:--|
| รายการข้อกำหนด (`<ul>`) | ข้อความ 16px `--text` + ส่วนขยายท้ายรายการเป็น 14px `--muted` ในวงเล็บได้ — รายการบังคับ: ต้องมี Python 3.10+ · ต้องมี pipx (หรือ venv) · ต้องมีอินเทอร์เน็ตตอนติดตั้ง · ตรวจ SHA-256 ของ wheel เทียบ `SHA256SUMS` ก่อนติดตั้ง · ห้ามแตกไฟล์ `.whl` · เปิดแอปที่ `127.0.0.1:8766` (ที่อยู่ใช้ฟอนต์ mono ใน `<code>` inline) |
| Code block ติดตั้ง | `.codeblock` ตาม §6.3 เนื้อหา 3 บรรทัดตามตาราง §6.3 วางใต้รายการข้อกำหนด `margin-top: 16px` |
| ลิงก์เอกสารใต้บล็อก | สองลิงก์ข้อความเรียงแถวเดียวกัน `gap: 24px; flex-wrap: wrap; margin-top: 16px` — «อ่าน QUICKSTART ฉบับเต็ม» และ «อ่านคำแนะนำสำหรับผู้ใช้ใหม่ (OUTSIDER-KIT)» ข้อความ 14px สี `--accent` ขีดเส้นใต้เฉพาะ hover/focus-visible · ปลายทางใช้จุดเปิดข้อ 1 ใน §11 |

### 5.7 FAQ

หัวส่วนตามโครง §5.0 ภายใน `.reading` แล้วตามด้วย `<details>` 7 ข้อใช้คำถามจากตาราง FAQ ใน MVP brief §9 ทุกข้อ (ต้องมี account หรือเซิร์ฟเวอร์ไหม · AI ใช้ key ของใคร · ไฟล์พร้อมเผยแพร่เลยไหม · ใช้ department MCP ตัวเดียวโดยไม่ลงทั้งระบบได้ไหม · ระบบเสร็จสมบูรณ์/ได้รับการรับรองแล้วหรือยัง · สร้างภาพ/วิดีโอในแอปได้เลยไหม · ค่าใช้จ่ายเท่าไร) — คำตอบใช้เฉพาะคำตอบที่อนุญาตในตารางนั้น ห้ามแต่งเงื่อนไขราคา/การรับประกันใหม่

| รายการ | ค่า |
|:--|:--|
| แต่ละข้อ | `<details>` · `border-bottom: 1px solid var(--line-soft)` · ข้อแรกมี `border-top: 1px solid var(--line)` ด้วย |
| `<summary>` | `padding-block: 16px` · 16px/600 `--text` · `cursor: pointer` · `list-style: none` (ปิด marker เริ่มต้นของเบราว์เซอร์) · `display: flex; justify-content: space-between; gap: 16px; align-items: center` · `min-height: 44px` |
| เครื่องหมายเปิด/ปิด | ใช้ `summary::after` เป็นตัวอักษรข้อความ `+` และเมื่อ `[open]` เป็น `−` (22px/400 `--muted` `flex: 0 0 auto`) — เป็นของตกแต่ง `content` ใน CSS เท่านั้น screen reader รับสถานะเปิด/ปิดจาก `<details>` เองโดยตรง |
| คำตอบ | `<p>` 16px/1.55 `--text` · `padding: 0 0 16px` · `margin: 0` · ถ้าคำตอบยาวเกิน 1 ย่อหน้าให้ย่อหน้าเว้น `margin-bottom: 16px` ระหว่างย่อหน้า (ตัวสุดท้ายเป็น 0) |
| พฤติกรรม | เปิดได้ทีละข้อหรือหลายข้อพร้อมกันก็ได้ (พฤติกรรม native ของ `<details>` ห้ามเขียน JS บังคับเปิดทีละข้อ) · คีย์บอร์ดกด Enter/Space ที่ summary เปิด–ปิดได้โดย native · focus-visible บน summary ใช้ outline §6.6 |

### 5.8 CTA ท้ายหน้า

| รายการ | ค่า |
|:--|:--|
| พื้นและขอบ | พื้น `--bg-soft` · `border-top: 1px solid var(--line)` |
| padding section | `64px` (≤720px: `48px`) เท่ากับ section ปกติ |
| เนื้อหา | ภายใน `.reading` จัดกึ่งกลาง: H2 (28px ตาม type scale) `margin: 0 0 12px` · ประโยคเดียว 16px `--muted` `margin: 0 auto 24px; max-width: 640px` · ปุ่มหลักปุ่มเดียวใช้ข้อความและปลายทางเดียวกับปุ่มหลักใน Hero (§6.1) ห้ามสร้างปุ่มที่สองที่แข่งกันในส่วนนี้ |
| ข้อความห้ามใช้ | ห้าม «สมัครใช้งาน» «ซื้อแพ็ก» «จองเดโม» ในตำแหน่ง CTA (MVP brief §4.3) |

### 5.9 Footer

| รายการ | ค่า |
|:--|:--|
| พื้นและขอบ | พื้น `--bg` · `border-top: 1px solid var(--line)` |
| padding | `padding-block: 32px` (≤720px: `24px`) |
| กริด desktop | `grid-template-columns: 1fr 1fr 1fr; gap: 24px` — คอลัมน์ที่ 1 แบรนด์ (mark 32px + ชื่อ AXIS + บรรทัดสถานะ pre-release 12.5px `--muted`) · คอลัมน์ที่ 2 หัวข้อ «เอกสาร» + ลิงก์ STATUS/README/PRD/OUTSIDER-KIT/QUICKSTART · คอลัมน์ที่ 3 หัวข้อ «โปรเจกต์» + ลิงก์ GitHub + License MIT |
| กริด tablet (721–900px) | คอลัมน์แบรนด์ `grid-column: 1 / -1` แถวบน · สองคอลัมน์ลิงก์อยู่แถวล่าง `1fr 1fr` |
| กริด mobile (≤720px) | `1fr` เรียงแนวตั้งทั้งสามคอลัมน์ |
| ลิงก์ในคอลัมน์ | 12.5px `--muted` เรียงแนวตั้ง · แต่ละลิงก์ `display: flex; align-items: center; min-height: 44px; padding-block: 6px` (พื้นที่แตะครบ 44px) · hover สี `--text` + ขีดเส้นใต้ · หัวคอลัมน์ลิงก์ 14px/650 `--text` `margin-bottom: 8px` |
| แถวล่างสุด | `border-top: 1px solid var(--line-soft); margin-top: 24px; padding-top: 16px` ข้อความ caption 12.5px `--muted`: ลิขสิทธิ์ปี 2026 SoloCorp OS contributors · MIT · ระบุว่างานนี้เป็น pre-release ตรง ๆ · ห้ามถ้อยคำ «production-ready» · ห้ามตัวเลขสถิติองค์กรที่ตรวจซ้ำไม่ได้ |
| ลิงก์ feedback | ไม่มีใน MVP (รอการตัดสินช่องทาง — §11 จุดเปิดข้อ 2) ห้ามใส่ฟอร์มเก็บอีเมล/ปุ่มติดต่อที่ส่งข้อมูลไปไหน |

---

## 6. Component ร่วม (ใช้ซ้ำทั้งหน้า)

### 6.1 ปุ่มหลัก CTA (primary) — ทุกสถานะด้วย token จริง

ใช้เป็น `<a class="btn-primary" href="…">` เสมอใน MVP (งานนี้ไม่มีปุ่มกดที่ต้อง disable) ข้อความปุ่มเดียวทั้งหน้า: **«เริ่มติดตั้ง AXIS บนเครื่องของคุณ»** ปลายทางยึดจุดเปิดข้อ 1 ใน §11 (ห้ามเปลี่ยนข้อความปุ่มระหว่าง Hero กับ CTA ท้ายหน้า)

| สถานะ | ค่าบังคับ |
|:--|:--|
| ขนาด/พื้น | `min-height: 48px` · `padding: 12px 24px` · `border-radius: 999px` · `border: 1px solid var(--accent)` · `background: var(--accent)` · `color: var(--accent-ink)` · ฟอนต์ 15px/600/1.4 · `display: inline-flex; align-items: center; justify-content: center; gap: 8px` · `text-decoration: none` · `cursor: pointer` |
| Hover (`:hover`) | พื้น/ขอบ/สีคงเดิม + `box-shadow: inset 0 0 0 999px color-mix(in srgb, var(--text) 12%, transparent)` (ม่านทึบสีข้อความ 12% เหนือพื้น accent — ใน light ทำให้พื้นเข้มขึ้น ใน dark ทำให้พื้นสว่างขึ้น ทิศทางทั้งคู่เพิ่ม contrast กับ `--accent-ink`) · `text-decoration: none` คงเดิม |
| Focus-visible (`:focus-visible`) | `outline: 2px solid var(--accent); outline-offset: 2px` + ม่าน overlay 12% แบบเดียวกับ hover (ผู้ใช้คีย์บอร์ดเห็นทั้งเส้นรอบปุ่มและพื้นเปลี่ยน) |
| Active (`:active` ขณะกดค้าง) | ม่าน overlay 18%: `inset 0 0 0 999px color-mix(in srgb, var(--text) 18%, transparent)` · ห้าม `transform` ขยับปุ่ม |
| Disabled (เฉพาะเมื่อเรนเดอร์เป็น `<button disabled>` ในอนาคต) | `background: var(--panel-2); border-color: var(--line); color: var(--muted); cursor: not-allowed` ห้ามใช้ `opacity` (ทำลายตัวเลข contrast ใน §2) — MVP นี้ไม่มีปุ่ม disabled หน้าแรก QA ข้อนี้ตรวจเฉพาะค่าที่เขียนไว้ใน CSS |

ขอบของปุ่มหลักมี contrast กับพื้นข้างเคียงผ่านเกณฑ์ non-text แล้ว: light `--accent` บนขาว 5.41:1 · dark `#A78BFA` บนดำ 7.72:1 — ขอบใช้สีเดียวกับพื้นโดยตั้งใจ ห้ามเปลี่ยนเป็น `--accent-2`

### 6.2 ลิงก์รอง (CTA รองแบบข้อความ) — ทุกสถานะ

ใช้ใต้ปุ่มหลักใน Hero เท่านั้น ข้อความ: **«อ่านสถานะจริงและข้อจำกัด»** ลิงก์ไป `#status` ในหน้าเดียวกัน ห้ามทำเป็นปุ่มขอบเพื่อให้ไม่แข่งกับปุ่มหลักตาม MVP brief §4.2

| สถานะ | ค่าบังคับ |
|:--|:--|
| ปกติ | ข้อความ 16px/600 สี `--accent` · ไม่มีขีดเส้นใต้ · `min-height: 48px` · `padding: 0 8px` · `display: inline-flex; align-items: center` · `text-decoration: none` |
| Hover | สีคง `--accent` + `text-decoration: underline; text-underline-offset: 4px` (แยกแยะด้วยเส้น ไม่ใช่ด้วยสีอย่างเดียว) |
| Focus-visible | `outline: 2px solid var(--accent); outline-offset: 2px` + ขีดเส้นใต้แบบ hover |
| Active | สี `--text` + ขีดเส้นใต้คงเดิม |
| ที่ ≤720px | กว้างเต็มแถว อยู่ใต้ปุ่มหลัก ข้อความกึ่งกลาง (ตามแถว CTA ใน Hero §5.1) |

### 6.3 Code block และ code inline

| รายการ | ค่าบังคับ |
|:--|:--|
| กล่องบล็อก (`.codeblock`) | `position: relative` · พื้น light `var(--panel-2)` / dark `var(--bg-soft)` (สลับด้วย media query ธีม) · `border: 1px solid var(--line)` · radius `10px` |
| ตัว `<pre>` | `margin: 0` · `padding: 16px 56px 16px 16px` (กันพื้นที่ปุ่มคัดลอกมุมขวาบน) · ≤720px: `padding: 12px 52px 12px 12px` · mono 13px/1.7 สี `--text` · `overflow-x: auto` (เลื่อนแนวนอนภายในบล็อกเท่านั้น) · `white-space: pre` |
| เครื่องหมาย `$` ท้าย/หัวบรรทัด | `<span aria-hidden="true">$</span>` สี `--accent` (ของตกแต่งมี `aria-hidden` — screen reader อ่านเฉพาะตัวคำสั่ง) |
| ปุ่มคัดลอก | มุมขวาบนของกล่อง (`position: absolute; top: 8px; right: 8px`) ขนาด `44×44px` · พื้น `--panel` · `border: 1px solid var(--line)` · radius `8px` · สัญลักษณ์คัดลอกใช้ตัวอักษรข้อความสองช่องเหลี่ยมซ้อนกันด้วย CSS หรืออักษร `⧉` ขนาด 18px สี `--muted` · `aria-label="คัดลอกคำสั่ง"` |
| สถานะปุ่มคัดลอก | Hover: พื้น `--hover` สี `--text` · Focus-visible: `outline: 2px solid var(--accent); outline-offset: 2px` · Active: พื้น `--panel-2` สี `--text` |
| ประกาศผลคัดลอก | มีข้อความ sr-only ข้างปุ่ม (`class="sr-only"` · `aria-live="polite"`) เริ่มต้นว่าง กดคัดลอกสำเร็จให้ใส่ข้อความ «คัดลอกแล้ว» — ห้ามเปลี่ยนข้อความปุ่มเป็นหลักฐานเดียว |
| พฤติกรรม JS (≤30 บรรทัด inline ท้าย body) | ใช้ `navigator.clipboard.writeText` จากข้อความใน `<pre>` · ถ้า clipboard ใช้ไม่ได้ให้เลือกข้อความในบล็อกแทน (ห้ามส่งข้อมูลออกเครือข่าย) · ปุ่มทำงานโดยไม่มี JS ก็ยังมองเห็นและเลือกข้อความเองได้ |
| `<code>` inline ในเนื้อความ | พื้น `--panel-2` · `border: 1px solid var(--line-soft)` · radius `6px` · `padding: 2px 6px` · mono 13px สี `--text` · `overflow-wrap: anywhere` (คำสั่งยาวในขั้นที่ 2 ของ How ต้องไม่ดันให้หน้าเลื่อนแนวนอนที่ 360px) |

**เนื้อหา code block ที่บังคับ (คัดลอกจาก README ห้ามแต่ง flag ใหม่):**

| ตำแหน่ง | บรรทัดในบล็อก (ไม่นับเครื่องหมาย `$` ที่มี `aria-hidden`) |
|:--|:--|
| Hero (§5.1) — 2 บรรทัด | `pipx install ./solocorp-0.1.0-py3-none-any.whl` · `solocorp` |
| Get started (§5.6) — 3 บรรทัด | `sha256sum solocorp-0.1.0-py3-none-any.whl` · `pipx install ./solocorp-0.1.0-py3-none-any.whl` · `solocorp` |
| ขั้นที่ 2 ใน How (inline ไม่ใช่บล็อก) | `solocorp draft --title "ทดสอบ" --topic "ทำไมทีมเล็กต้องมีระบบ" --audience "เจ้าของธุรกิจ"` — ใช้ข้อความคำสั่งจริงจาก README บรรทัดคำสั่ง draft โดยตรง |

### 6.4 Badge / Pill สถานะ (ใช้ซ้ำ)

`display: inline-flex; align-items: center; gap: 6px` · `padding: 3px 10px` · radius `999px` · `border: 1px solid var(--line)` · พื้น `--panel` · ข้อความ 12px/600/1.4 · ค่าเริ่มต้นข้อความ `--muted` (pill ใน header และ Hero) · pill สถานะสำเร็จใช้ข้อความ `--ok-text` พร้อม dot `--ok` 6px นำหน้า · pill สถานะเตือนใช้ข้อความ `--warn` พร้อม dot `--warn` — dot ทุก pill มีคำพูดประกอบเสมอ (§2.2 ข้อ 6) · สถานะ «กำลังจะมา» ใช้ pill ข้อความ `--muted` ขอบ `--line` ห้ามระบายสีพื้น accent

### 6.5 Skip link

แพทเทิร์นจาก `home.css` ใช้ตรง ๆ: ซ่อนเหนือจอ (`top: -48px; left: 12px; position: absolute; z-index: 100`) โผล่เป็น `top: 12px` เมื่อ `:focus` · พื้น `--accent` ข้อความ `--accent-ink` · `padding: 10px 16px` (พื้นที่แตะสูงเกิน 44px เมื่อรวม line-height 12.5px — ให้ตั้ง `min-height: 44px; display: inline-flex; align-items: center` กำกับ) · ข้อความ «ข้ามไปที่เนื้อหา» ลิงก์ไป `#main` · `main` มี `tabindex="-1"` และห้ามมี outline เกะกะเมื่อถูกพามาโดย skip link (`main:focus { outline: none }`)

### 6.6 Focus ทั่วทั้งหน้า (ค่ากลางเดียว)

ทุก element ที่โต้ตอบได้ (ลิงก์ ปุ่ม summary ปุ่มเมนู ปุ่มคัดลอก) เมื่อ `:focus-visible` ต้องมี `outline: 2px solid var(--accent); outline-offset: 2px` — ห้าม `outline: none` โดยไม่มีสิ่งทดแทนที่เห็นชัดเท่ากัน · ห้ามใช้ `:focus` แทน `:focus-visible` เพราะจะเห็นเส้น focus ค้างตอนคลิกเมาส์

### 6.7 พื้นที่แตะขั้นต่ำ (บังคับทุก element)

ทุกปุ่ม/ลิงก์เมนู/ไอคอนกดได้/ลิงก์ footer ต้องมีพื้นที่แตะจริง **≥44×44px** ที่ทุกช่วงความกว้างจอ (วัดจาก bounding box ของ element ไม่นับจาก padding ของพ่อแม่) — มาตรฐานนี้สูงกว่าเกณฑ์ WCAG 2.5.8 AA ขั้นต่ำ 24px ตามนโยบาย repo และห้ามต่ำกว่านี้

### 6.8 Motion ที่อนุญาต (มีเพียงชนิดเดียว)

`transition` เปลี่ยนสี/พื้นหลัง/ขอบเท่านั้น ค่าเดียวทั้งหน้า: `transition: background-color .15s ease, color .15s ease, border-color .15s ease;` ห้าม animation การขยับ/เลื่อนเข้า/จางหายตกแต่งทุกชนิด ห้าม `scroll-behavior: smooth` (anchor กระโดดทันทีเสมอ) และต้องมีบล็อกนี้ท้าย `styles.css` ตรงตัว:

```css
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
```

### 6.9 JavaScript ที่อนุญาต (static ล้วน)

อนุญาตเฉพาะ inline `<script>` ท้าย `<body>` ทำสองพฤติกรรมนี้เท่านั้น: (1) เปิด/ปิดแผงเมนูมือถือพร้อมสลับ `aria-expanded` และค่าเริ่มต้นเมื่อไม่มี JS ให้แผงแสดงอยู่แล้ว (§4.4) (2) ปุ่มคัดลอกใน code block (§6.3) — พฤติกรรมอื่น (เลื่อนหน้าเอง เก็บข้อมูล analytics โหลดทรัพยากรภายนอก) ห้ามมี · ห้ามไฟล์ JS แยก ห้าม `fetch` ห้าม cookie

---

## 7. Breakpoints ที่ใช้จริง (มีเพียงสองค่า) และพฤติกรรมแต่ละช่วง

frontend ห้ามเพิ่ม breakpoint ค่าอื่น (เช่น 640px/980px จาก `app.css`) — ค่า `≤720px` และช่วง `721–900px` เป็นค่าทางการของเว็บนี้เท่านั้น

| ช่วงกว้างจอ | นิยาม media query | Header/Nav | Hero | What (การ์ด 3 ใบ) | How (4 ขั้น) | Status (2 คอลัมน์) | padding ข้าง container | padding section |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| **Desktop** | `> 900px` | ลิงก์กลางแสดงครบ + ลิงก์ «เริ่มติดตั้ง» แบบข้อความ · pill Pre-release แสดง | mark 72px · Lead 20px · CTA แถวเดียวกึ่งกลาง | 3 คอลัมน์ | 4 คอลัมน์แถวเดียว | 2 คอลัมน์ | 24px | 64px |
| **Tablet** | `721px – 900px` | เมนูยุบเป็นปุ่ม 44px + แผงลิงก์ใต้ header (§4.4) · ลิงก์ «เริ่มติดตั้ง» ใน header ยังแสดง | เท่า desktop (H1 ลดตามสูตร clamp เอง) | 2 คอลัมน์ ใบที่ 3 เต็มแถวล่าง | 2×2 | 2 คอลัมน์ (เท่า desktop) | 24px | 64px |
| **Mobile** | `≤ 720px` | เมนูยุบเท่า tablet + ซ่อน pill Pre-release ใน header และซ่อนลิงก์ «เริ่มติดตั้ง» ใน header | mark 56px · H1 32px · Lead 18px · CTA เต็มแถวเรียงแนวตั้ง · code block เต็ม `.reading` | 1 คอลัมน์ | 1 คอลัมน์ | 1 คอลัมน์ («ทำได้วันนี้» ก่อน) | 16px | 48px (Hero: บน 48 ล่าง 40) |

กฎเสริมทุกช่วงจอ (ตรวจใน QA):

- ที่ความกว้างจอ **360px และ 320px** เอกสารทั้งหน้าไม่มี horizontal scroll (`document.documentElement.scrollWidth <= window.innerWidth`) — ตัวการที่ต้องกันคือ code block (เลื่อนภายในตัวเองตาม §6.3) คำสั่ง inline ยาว (`overflow-wrap: anywhere`) และตาราง (หน้า MVP นี้ไม่มีตารางกว้าง — ห้ามเพิ่มตารางที่บีบหน้า)
- ที่ zoom 200% เนื้อหาไม่หาย ไม่ทับกัน และเลื่อนแนวตั้งถึงทุกส่วนได้ (reflow WCAG 1.4.10)
- H1 ที่ความกว้าง 360px ต้องวัดได้ 32px พอดี (ค่าต่ำสุดของ clamp) และไม่ล้นขอบจอ

---

## 8. โครงสร้าง CSS ที่ frontend ต้องส่ง (ลำดับใน `styles.css`)

ลำดับนี้บังคับเพื่อไม่ให้ media query ทับค่าผิดชั้น: (1) token `:root` light + dark media (§2) (2) base: `box-sizing` `body` พื้นฐาน type (3) skip link + focus กลาง (§6.5–§6.6) (4) container/reading/section/eyebrow (§1/§5.0) (5) header/nav + แผงเมนู (§4) (6) hero (§5.1) (7) การ์ด/ขั้น/แผงสถานะ (§5.2/§5.3/§5.5) (8) code block/inline code (§6.3) (9) ปุ่มหลัก/ลิงก์รอง/badge (§6.1/§6.2/§6.4) (10) who/faq/cta/footer (§5.4/§5.7/§5.8/§5.9) (11) `@media (max-width: 900px)` แล้ว `@media (max-width: 720px)` (12) `@media (prefers-reduced-motion: reduce)` ปิดท้ายไฟล์เสมอ

ตัวอย่างค่ากลางที่ต้องปรากฏตรงตัวในไฟล์ (frontend คัดลอกไปใช้ ห้ามพิมพ์ค่าเองใหม่):

```css
.container { max-width: 1080px; margin-inline: auto; padding-inline: 24px; }
.reading { max-width: 740px; margin-inline: auto; }
section { padding-block: 64px; border-top: 1px solid var(--line-soft); scroll-margin-top: 72px; }
a:focus-visible, button:focus-visible, summary:focus-visible {
  outline: 2px solid var(--accent); outline-offset: 2px;
}
.btn-primary {
  min-height: 48px; padding: 12px 24px; border-radius: 999px;
  border: 1px solid var(--accent); background: var(--accent); color: var(--accent-ink);
  font-size: 15px; font-weight: 600; line-height: 1.4; text-decoration: none;
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
}
.btn-primary:hover {
  box-shadow: inset 0 0 0 999px color-mix(in srgb, var(--text) 12%, transparent);
}
.btn-primary:active {
  box-shadow: inset 0 0 0 999px color-mix(in srgb, var(--text) 18%, transparent);
}
@media (max-width: 720px) {
  .container { padding-inline: 16px; }
  section { padding-block: 48px; }
}
```

---

## 9. ภาพและไอคอน (ล็อกจบ — ไม่มีรายการเปิด)

- รูปภาพประกอบ: **ไม่มีเลยใน MVP** — ห้าม stock photo ห้ามภาพ generate ห้าม screenshot (รอบนี้ตัดทิ้งเพื่อให้ frontend สร้างจบรอบเดียวและไม่ต้องรอเนื้อหาไฟล์ภาพ) · asset ที่อนุญาตมีเพียง favicon data-URI ใน §3.2 และ brand mark ที่สร้างด้วย CSS/text ตาม §4.2/§5.1
- ไอคอน: ห้ามโหลดไฟล์ไอคอนภายนอก — ใช้ได้เฉพาะตัวอักษร/สัญลักษณ์ข้อความที่ระบุไว้ในสเปกนี้ (`A` บน mark · ตัวเลข `01–03` ในการ์ด · ตัวเลขขั้นใน How · `+`/`−` ของ FAQ · `⧉` บนปุ่มคัดลอก · `≡` หรือเส้น CSS สามเส้นบนปุ่มเมนู · `✓`/`✕` หน้ากลุ่มใน Who โดยทุกตัวเป็นของตกแต่งที่มีข้อความชื่อกำกับข้างเคียงเสมอ)
- ทุกสัญลักษณ์ตกแต่งใส่ `aria-hidden="true"` และต้องมีข้อความหรือ `aria-label` ที่ทำหน้าที่เดียวกันอยู่ข้าง ๆ เสมอ

---

## 10. เช็กลิสต์ส่งมอบให้ QA (ตัดสินผ่าน/ไม่ผ่านได้ทันที — 12 ข้อ)

ผู้ตรวจต้องเป็นคนละคนกับผู้สร้าง (maker ≠ checker) รันเองจาก root ของ repo ข้อใดไม่ผ่านข้อหนึ่งถือว่าไม่ผ่านทั้งรอบ ให้รายงานรายการที่ตกเป็นรายข้อพร้อมหลักฐาน (ค่าที่วัดได้/ภาพหน้าจอ/ผล grep) ห้ามรายงาน «เสร็จโดยมีข้อสังเกต»

| # | เกณฑ์ | วิธีตรวจที่ทำซ้ำได้ | ผ่านเมื่อ |
|:-:|:--|:--|:--|
| 1 | ไฟล์มีจริงและเปิดหน้าได้ | `ls -l website/index.html website/styles.css && sha256sum website/index.html` แล้วเปิด preview ตาม `WEBSITE-TECH-PLAN §2` (พอร์ต 8000 loopback) และ `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/` | ไฟล์จริงมีครบ + ตอบ `200` · ปิดเซิร์ฟเวอร์หลังตรวจ |
| 2 | คอนเทนเนอร์และ breakpoint วัดตรงสเปก | วัด `.container` ที่จอกว้าง 1280px / 800px / 375px ด้วยเครื่องมือวัดองค์ประกอบ (computed `max-width` และ padding ข้าง) | 1280px: ขอบข้าง 24px · 800px: 24px โหมด tablet · 375px: 16px โหมด mobile · ไม่พบ breakpoint อื่นใน `styles.css` |
| 3 | ไม่มี horizontal scroll ที่จอแคบ | ที่ viewport 360px และ 320px สั่งตรวจ `document.documentElement.scrollWidth <= window.innerWidth` ในคอนโซลเบราว์เซอร์ รวมตอน zoom 200% | เป็นจริงทั้งสองความกว้างและที่ zoom 200% เนื้อหาไม่หาย/ไม่ทับกัน |
| 4 | Type scale และฟอนต์ระบบ | อ่าน computed style ของ H1/H2/body/ข้อความ 14px/code ที่จอ 1280px + `grep -n "@font-face\|fonts.googleapis\|@import" website/styles.css website/index.html` | ขนาด/น้ำหนัก/line-height ตรงตาราง §3.1 ทุกบทบาท · ผล grep ว่าง (ไม่มีการโหลดฟอนต์) |
| 5 | Token สองธีมถูกต้อง | ตั้งค่า emulation เป็น light แล้ว dark (`prefers-color-scheme`) อ่านตัวแปร `--bg/--text/--accent/--accent-ink` จาก `:root` | Light `#FFFFFF/#101012/#6A55D6/#FFFFFF` · Dark `#000000/#FCFCFC/#A78BFA/#1D1145` ตรง §2 ทุกตัว · ไม่มีปุ่มสลับธีมในหน้า |
| 6 | กฎห้ามสี §2.2 ไม่มีฝ่าฝืน | `grep -ni "7dd3fc\|ff6b35" website/` ต้องว่าง · ตรวจ computed color ของข้อความที่มีความหมายทุกจุดใน light ว่าไม่มีตัวใดใช้ `--faint` และข้อความสถานะสำเร็จใช้ `--ok-text` · สแกน contrast ด้วยเครื่องมือมาตรฐานผ่านทุกข้อความ | ผล grep ว่าง · ไม่พบข้อความที่มีความหมายสี `--faint` ใน light · ข้อความสำเร็จ light เป็น `#15803D` · ไม่มีพื้นปุ่มข้อความใดเป็น `--accent-2` |
| 7 | Nav sticky ถูกต้อง | เลื่อนหน้าลงสุดแล้ววัดตำแหน่ง header ยังติดขอบบน · วัดความสูงแถบ = 56px · กดลิงก์ «สถานะจริง» แล้วหัวส่วน `#status` ไม่ถูก header บัง | header `position: sticky` ติดขอบบนตลอด · สูง 56px · หัวส่วนที่กระโดดไปอยู่ต่ำกว่าแถบ header เสมอ (scroll-margin 72px ทำงาน) |
| 8 | โครง Hero/การ์ด 3 ใบ/ขั้น 4 ขั้น/สถานะ 2 คอลัมน์ | นับองค์ประกอบและวัดจำนวนคอลัมน์ของกริดที่จอ 1280px / 800px / 375px | Hero มี mark+pill+H1+Lead+CTA ครบตามลำดับ · การ์ด What 3 ใบ (3→2+เต็มแถว→1 คอลัมน์) · ขั้น How 4 ขั้นเป็น `<ol>` (4→2×2→1) · Status 2 คอลัมน์→1 คอลัมน์ที่ ≤720px |
| 9 | Code block ถูกต้อง | เทียบข้อความในบล็อกกับคำสั่งจริงใน README (Hero 2 บรรทัด Get started 3 บรรทัด) · ที่จอ 360px เลื่อนบล็อกเฉพาะข้างในได้โดยหน้าไม่เลื่อนตาม · กดปุ่มคัดลอกแล้วข้อความ sr-only ประกาศ «คัดลอกแล้ว» | ข้อความตรง README ทุกตัวอักษร · หน้าไม่มี horizontal scroll · ปุ่มขนาด 44×44px มี `aria-label` และ live region ประกาศผล |
| 10 | ปุ่ม CTA และพื้นที่แตะทุกสถานะ | ใช้คีย์บอร์ด Tab ไล่ทุก element โต้ตอบได้ · วัด bounding box ของ element โต้ตอบได้ทุกตัว · ตรวจ style ของปุ่มหลักใน hover/focus-visible/active | ปุ่มหลักทุกสถานะตรงตาราง §6.1 (outline focus 2px `--accent` offset 2px) · ปุ่มพื้น accent มี **2 ตำแหน่งเท่านั้น** (Hero + CTA ท้ายหน้า ข้อความเดียวกัน) · element โต้ตอบได้ทุกตัวสูง/กว้าง ≥44px (ปุ่มหลัก ≥48px) |
| 11 | โครงสร้างเพื่อผู้ใช้คีย์บอร์ดและโปรแกรมอ่านจอ | Tab จากบนสุดต้องถึง skip link เป็นตัวแรกแล้วเข้า `#main` · ตรวจ landmarks `header/nav/main/footer` · นับ H1 = 1 · เปิด/ปิด FAQ ทุกข้อด้วยคีย์บอร์ด · ที่ ≤900px ปุ่มเมนูมี `aria-expanded` สลับค่าสถูกต้อง | ครบทุกข้อตาม §4.4/§5.7/§6.5–§6.6 · ไม่มีกับดักคีย์บอร์ด · ลิงก์ปัจจุบันมี `aria-current` · สัญลักษณ์ตกแต่งทุกตัวมี `aria-hidden` พร้อมข้อความชื่อข้างเคียง |
| 12 | ความซื่อสัตย์ของเนื้อหา + ไม่มีทรัพยากรภายนอก | เปิด emulation ลดการเคลื่อนไหวแล้วตรวจ transition เป็น none ตรง §6.8 · `grep -RnE "https?://" website/` แยกแยะลิงก์ `<a href>` ที่ตั้งใจกับทรัพยากรโหลดอัตโนมัติใน `<script>/<link>/<img>` · เทียบคำอ้างสถานะบนหน้า (โดยเฉพาะส่วน Status) กับ `docs/STATUS.md` และรหัสใน `WEBSITE-CLAIMS-GUARDRAIL.md` · `grep -ni "production-ready\|audited\|certified" website/index.html` | Transition ถูกปิดเมื่อลด motion · ทรัพยากรโหลดอัตโนมัติจากภายนอก = 0 รายการและไม่มี `@font-face` · ทุกคำอ้างจับคู่รหัส G/A ได้และไม่มีคำต้องห้าม · ป้าย pre-release ปรากฏทั้งใน Hero และ Footer |

---

## 11. จุดที่จงใจเปิดไว้ให้ frontend ตัดสิน (มีเพียง 2 จุด — นอกนั้นห้ามตีความเอง)

| # | จุดเปิด | ขอบเขตที่ frontend ตัดสินได้ | การตัดสินที่ล็อกแล้วและเหตุผล |
|:-:|:--|:--|:--|
| 1 | ปลายทางจริงของลิงก์เอกสารและ CTA หลัก (GitHub URL / ไฟล์ Releases / path สัมพัทธ์) | frontend เลือกใช้ path สัมพัทธ์ภายใน repo (`../docs/STATUS.md` เป็นต้น) สำหรับ local preview ใน Wave 2B **หรือ** URL ที่ชี้เอกสารใน repo ถ้ามี URL จริงที่ตรวจได้ในเครื่อง — ห้ามเดาโดเมนใหม่ ห้ามสร้าง URL ไม่มีอยู่จริง | รอคำถามค้าง Q1/Q2 ใน MVP brief §12 ซึ่งผู้ตัดสินคือ CEO/Owner (ปลายทาง CTA ผูกมัด + โดเมนเผยแพร่เป็น L5) — ค่า `href` จริงจึงตัดสินในสเปกนี้ไม่ได้โดยไม่รุกล้ำอำนาจนั้น · QA ข้อ 12 นับเฉพาะการโหลดอัตโนมัติ ไม่นับ `<a href>` ในจุดนี้เป็นตก |
| 2 | ช่องทาง feedback ของผู้ทดสอบภายนอกใน Footer | frontend **ไม่ใส่**ลิงก์ feedback/ฟอร์มใด ๆ ใน Wave 2B (เว้นที่ว่างไว้ตามโครง §5.9) | รอคำถามค้าง Q5 (CEO ตัดสินช่องทางและเจ้าของตอบ) — การใส่ช่องทางที่ไม่มีเจ้าของดูแลจะทำให้วัดผล E1 ไม่ได้ ห้ามแต่งอีเมล/ฟอร์มขึ้นเอง |

นอกเหนือสองจุดนี้ frontend ไม่มีดุลยพินิจเรื่องขนาด ระยะ สี ฟอนต์ ลำดับส่วน หรือพฤติกรรมหน้าจอใด ๆ — จุดใดที่สเปกนี้ไม่มีคำตอบ ให้หยุดและรายงาน CEO พร้อมหลักฐาน (ข้อความบทที่ขาด) แทนการเดาค่าเอง

> *UI Designer (`@nak-aukbaep-ui`) · 2026-12-11 · อ้างอิง `WEBSITE-VISUAL-DIRECTION.md` sha256 `143de8da…a89`, `WEBSITE-MVP-BRIEF.md`, `WEBSITE-TECH-PLAN.md` — ผู้ตรวจรอบนี้: CEO (Wave 2A) · QA ใน Wave 3 ใช้ §10 ตัดสิน*

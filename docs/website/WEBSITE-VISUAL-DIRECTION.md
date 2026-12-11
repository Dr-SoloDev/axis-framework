# AXIS Website — Visual Direction v1

> **สถานะ:** สเปกกำหนดทิศทางภาพ (Wave 1) — ยังไม่ใช่หน้าเว็บจริง · ผู้ตรวจรอบนี้: CEO · รอบสร้างจริง: UI reviewer/QA แยกจากผู้สร้าง
> **เจ้าของงาน:** `@design-kreet` (Head of Design) · ระดับ L2–L3 ภายใน brief
> **แหล่งอ้างอิง (ตรวจแล้วใน repo):** [`docs/design/AXIS-HOME-DESIGN-v0.md`](../design/AXIS-HOME-DESIGN-v0.md) (Approved 2026-11-29), [`AXIS-HOME-DESIGN-v1.md`](../design/AXIS-HOME-DESIGN-v1.md) (mobile, PARKED 2026-12-05), โค้ดที่ ship จริง `solocorp_app/static/app.css` + `home.css` + `mobile.css`, `README.md`, `docs/STATUS.md`
> **ขอบเขต:** เอกสารนี้เท่านั้น — ห้ามแตะ `solocorp_app`, ไฟล์ออกแบบต้นฉบับ, หรือไฟล์แผนกอื่น

---

## 0. ข้อค้นพบสำคัญก่อนใช้สเปกนี้ (อ่านก่อน)

งานออกแบบเดิมมี **3 โทนสีที่ขัดกันเอง** — สเปกนี้เลือกชุดที่ ship จริงให้เป็น canonical ของเว็บ และระบุเหตุผลไว้ชัด:

| แหล่ง | โทน | สถานะ |
|:--|:--|:--|
| `docs/design/AXIS-HOME-DESIGN-v0.md` §3 + mockup `docs/design/mockups/axis-home-v0/index.html` | ฟ้า `#7DD3FC` + มิ้นต์ `#86EFAC` บน `#08090B` | สเปกที่ Owner approve 2026-11-29 แต่**โค้ดจริงไม่ได้ใช้ชุดนี้แล้ว** |
| `solocorp_app/static/app.css` / `home.css` (ค่าเดียวกันทั้งสองไฟล์) | ม่วง violet บน near-white `#FFFFFF` / near-black `#000000` (comment ในโค้ด: "Grok-inspired … violet accent is the AXIS differentiator") | **ชุดที่ผู้ใช้เห็นจริงวันนี้ → ใช้เป็นฐานของเว็บนี้** |
| `README.md` badges `shields.io` | ส้ม `#FF6B35` | เฉพาะ badge รูปภาพภายนอก — **ไม่ใช้** (ขาวบนส้ม = 2.84:1 ไม่ผ่าน AA และเป็นรูปโหลดภายนอก) |

**การตัดสิน:** เว็บต้องต่อเนื่องกับแอปที่ผู้ใช้เปิดจริง ไม่ใช่สเปกที่โค้ดทิ้งไปแล้ว → ยึด token จาก `solocorp_app` (§2). การคืนโทนฟ้า/มิ้นต์ของ v0 คือการเปลี่ยน brand identity ระดับองค์กร = **L5 Owner** เท่านั้น สเปกนี้ไม่ตัดสินแทนและไม่ถือเป็น blocked เพราะชุด violet ที่ ship อยู่ใช้ได้โดยมีเงื่อนไขการใช้งานใน §2.3

---

## 1. แนวคิดภาพ (1 ย่อหน้า)

เว็บ AXIS คือ **หน้า "ระบบที่ทำงานได้จริง" ไม่ใช่หน้า dashboard การตลาด**: พื้นผิวเกือบขาว/เกือบดำแบบ hairline-border ที่สงบ อ่านง่าย และเร็ว (ต่อเนื่องกับ shell ของ SoloCorp App) มี accent ม่วงใช้เฉพาะจุดที่ต้องกด/โฟกัส/มาร์กแบรนด์เท่านั้น ไม่เคยเป็นพื้นหลังทั้งหน้า, พาดหัวใช้โทนเดียวกับ hero ของแอป (น้ำหนัก 650, tracking −0.02em) และเนื้อหาเรียงเป็น funnel เดียวกับ README — Hook → Prerequisite → Try → Evidence — โดยบล็อกสถานะ/roadmap ต้องซื่อสัตย์แบบ README/STATUS (pre-release, ไม่มีแถบเปอร์เซ็นต์, ไม่มีตัวเลขที่ไม่มีคำสั่งยืนยัน) ภาพประกอบหลักคือ code/command block และเครื่องหมาย "A" ที่สร้างด้วย CSS/SVG ใน repo เอง ไม่ใช่ stock photo หรือภาพ generate เสียเงิน

---

## 2. สี — Design Tokens

### 2.1 Tokens หลัก (คัดลอกจากโค้ดจริง ห้ามแก้ค่า)

ที่มา: `solocorp_app/static/app.css:1-51` (ซ้ำค่าเดียวกันใน `home.css:14-47`) — dev คัดลอกชุดนี้ตรง ๆ เป็น `:root` ของเว็บ

**Light (default — ต่อเนื่องกับ `data-theme="light"` เป็นค่าเริ่มต้นของแอป)**

| Token | Hex | ใช้ทำอะไร |
|:--|:--|:--|
| `--bg` | `#FFFFFF` | พื้นหลังหน้า |
| `--bg-soft` | `#F7F7F7` | พื้นแถบรอง / header |
| `--sidebar` | `#F7F7F7` | (เว็บไม่มี sidebar — ใช้เท่ากับ `--bg-soft` เมื่อต้องการแถบข้าง) |
| `--panel` / `--bg-card` | `#FFFFFF` | พื้นการ์ด |
| `--panel-2` | `#F0F0F1` | พื้น hover / เม็ดไอคอน / พื้น chip |
| `--line` | `#E5E5E7` | เส้นแบ่งตกแต่งเท่านั้น (ดู §2.3) |
| `--line-soft` | `#ECECEE` | เส้นแบ่งจาง |
| `--text` | `#101012` | ข้อความหลัก |
| `--muted` | `#5F5F63` | ข้อความรองที่มีความหมาย |
| `--faint` | `#8E8E93` | **ตกแต่ง/meta ที่ไม่มีความหมายล้วน ๆ เท่านั้น** (ดู §2.3) |
| `--hover` | `#F0F0F1` | พื้น hover |
| `--accent` | `#6A55D6` | ปุ่มหลัก, ลิงก์, focus ring, active state |
| `--accent-2` | `#7C6CF0` | ไล่สีตกแต่ง/brand mark เท่านั้น ห้ามเป็นพื้นปุ่มที่มีข้อความปกติ |
| `--accent-ink` | `#FFFFFF` | ข้อความบน `--accent` |
| `--ok` | `#16A34A` | จุดสถานะ/เส้นขอบ (ไม่ใช่ข้อความปกติ ดู §2.3) |
| `--warn` | `#B45309` | สถานะเตือน (ข้อความ+ไอคอน) |
| `--bad` | `#B91C1C` | สถานะผิดพลาด (ข้อความ+ไอคอน) |
| `--ok-text` | `#15803D` | **เฉพาะเว็บนี้:** ข้อความสถานะ "สำเร็จ" ขนาดปกติใน light (เพิ่มจากชุดเดิม เหตุผลใน §2.3) |

**Dark (ตัวเลือก, `data-theme="dark"` / `prefers-color-scheme: dark`)**

| Token | Hex | ใช้ทำอะไร |
|:--|:--|:--|
| `--bg` | `#000000` | พื้นหลังหน้า |
| `--bg-soft` / `--sidebar` | `#0A0A0B` | พื้นแถบรอง |
| `--panel` / `--bg-card` | `#111113` | พื้นการ์ด |
| `--panel-2` | `#1C1C1F` | พื้น hover / เม็ดไอคอน |
| `--line` | `#26262B` | เส้นแบ่งตกแต่ง |
| `--line-soft` | `#1E1E22` | เส้นแบ่งจาง |
| `--text` | `#FCFCFC` | ข้อความหลัก |
| `--muted` | `#9E9E9E` | ข้อความรองที่มีความหมาย |
| `--faint` | `#767676` | meta บน `--bg` เท่านั้น (บน panel ไม่ผ่าน ดู §2.3) |
| `--hover` | `#1E1E21` | พื้น hover |
| `--accent` | `#A78BFA` | ปุ่มหลัก, ลิงก์, focus ring, active state |
| `--accent-2` | `#7C6CF0` | ตกแต่งเท่านั้น |
| `--accent-ink` | `#1D1145` | ข้อความบน `--accent` |
| `--ok` | `#4ADE80` | สถานะสำเร็จ (ข้อความได้ใน dark) |
| `--warn` | `#E3B341` | สถานะเตือน |
| `--bad` | `#F06A6A` | สถานะผิดพลาด |
| `--ok-text` | `#4ADE80` | ใน dark ใช้ `--ok` ตรง ๆ (ผ่านอยู่แล้ว) |

เงาต้องใช้ `--panel-shadow` จากชุดเดิมเท่านั้น (light `0 2px 14px rgba(16,16,20,.07)` / dark `0 8px 30px rgba(0,0,0,.45)`) — แนวทางเดิมคือเงาจางเกือบไม่มี ห้ามสร้างเงาหนักใหม่

### 2.2 Contrast ที่ตรวจแล้ว (คำนวณด้วยสูตร WCAG luminance จริง รอบนี้)

เกณฑ์: ข้อความปกติ ≥ 4.5:1 · ข้อความใหญ่ (≥18pt หรือ ≥14pt bold) ≥ 3:1 · UI boundary/icon ≥ 3:1

| คู่สี | อัตรา | ผล | หมายเหตุ |
|:--|:--:|:--|:--|
| light `--text #101012` บน `#FFFFFF` | 19.01 | ✅ | |
| light `--muted #5F5F63` บน `#FFFFFF` / บน `#F7F7F7` | 6.36 / 5.93 | ✅ | ใช้แทน `--faint` ทุกข้อความที่มีความหมาย |
| light `--faint #8E8E93` บน `#FFFFFF` | 3.26 | ❌ ข้อความปกติ | ใช้ได้เฉพาะของตกแต่ง หรือข้อความใหญ่ ≥18pt |
| light `--accent #6A55D6` บน `#FFFFFF` (ลิงก์) | 5.41 | ✅ | |
| light `--accent-ink #FFFFFF` บน `--accent` (ปุ่มหลัก) | 5.41 | ✅ | ปุ่มหลักต้องเป็นพื้น `--accent` ล้วน |
| light ขาว บน `--accent-2 #7C6CF0` | 3.99 | ❌ ข้อความปกติ | ห้ามใช้ accent-2 เป็นพื้นปุ่มข้อความปกติ |
| light `--ok #16A34A` บน `#FFFFFF` | 3.30 | ❌ ข้อความปกติ | จึงมี `--ok-text #15803D` = 5.02 ✅ สำหรับข้อความสถานะ |
| light `--warn #B45309` / `--bad #B91C1C` บน `#FFFFFF` | 5.02 / 6.47 | ✅ | |
| dark `--text #FCFCFC` บน `#000000` / บน `#111113` | 20.47 / 18.38 | ✅ | |
| dark `--muted #9E9E9E` บน `#000000` / บน `#111113` | 7.84 / 7.04 | ✅ | |
| dark `--faint #767676` บน `#000000` / บน `#111113` | 4.62 / 4.15 | ✅ เฉพาะบน bg / ❌ บน panel | faint ใน dark ใช้บนพื้นหน้าอย่างเดียว |
| dark `--accent #A78BFA` บน `#000000` (ลิงก์) | 7.72 | ✅ | |
| dark `--accent-ink #1D1145` บน `--accent` | 6.33 | ✅ | |
| dark ขาว/`#1D1145` บน `--accent-2` | 3.99 / 4.32 | ❌ ข้อความปกติ | accent-2 ตกแต่งเท่านั้น (สองธีม) |
| dark `--ok #4ADE80` / `--warn #E3B341` / `--bad #F06A6A` บน `#000000` | 12.05 / 10.79 / 6.97 | ✅ | |
| (เทียบ) v0 `--accent #7DD3FC` เป็นข้อความบนขาว | 1.67 | ❌❌ | เหตุผลเสริมที่ไม่ยึดชุด v0 สำหรับเว็บ |
| (เทียบ) ขาว บนส้ม README `#FF6B35` | 2.84 | ❌ | ไม่ใช้ส้มนี้อีก |

### 2.3 กฎการใช้สีที่ผูกกับตารางข้างบน (dev ห้ามฝ่าฝืน)

1. ข้อความที่มีความหมายทุกตัวใช้ `--text` หรือ `--muted` เท่านั้น — `--faint` ห้ามใช้กับข้อความที่มีความหมายใน light ทุกขนาดปกติ และใน dark ห้ามบน `--panel/--panel-2`
2. สถานะสำเร็จที่เป็น**ข้อความ**ใน light ใช้ `--ok-text #15803D`; `--ok` ใช้กับจุดไข่ปลา (dot), เส้นขอบ, ไอคอนเท่านั้น
3. ปุ่มหลัก (CTA) พื้น `--accent` ล้วน + `--accent-ink` — ไล่สี `--accent → --accent-2` ใช้ได้เฉพาะ brand mark/hero mark ที่ไม่มีข้อความปกติ หรือข้อความใหญ่เท่านั้น
4. `--line`/`--line-soft` คือเส้นตกแต่ง (1.26:1 บนขาวใน light — ต่ำกว่าเกณฑ์ non-text 3:1 โดยตั้งใจแบบ hairline ของแอป) → **ห้ามใช้เป็นขอบเดียวที่บอกว่าช่องกรอก/ปุ่มคือ interactive**; ขอบของ input/button ที่ต้องสื่อ boundary ใช้ `--muted` (6.36:1 light, 7.84:1 dark ✅)
5. สถานะห้ามสื่อด้วยสีอย่างเดียว (WCAG 1.4.1): ทุก badge/dot ต้องมีข้อความประกอบเสมอ เช่น `● พร้อมใช้งาน` เหมือน status pill ใน `solocorp_app/templates/base.html`
6. ลิงก์ในเนื้อความต้องขีดเส้นใต้เมื่อ hover/focus และห้ามใช้ `--accent-2` เป็นสีลิงก์

---

## 3. ตัวอักษร — System Stack เท่านั้น (ไม่โหลดฟอนต์)

เว็บห้ามมี `@font-face`, `@import` ฟอนต์, หรือ `<link>` ไป Google Fonts/paid font โดยเด็ดขาด (ต่อเนื่องกับ `base.html` ปัจจุบันที่ไม่มีการโหลดฟอนต์ภายนอกเลย — ชื่อฟอนต์เป็นเพียง fallback ในเครื่องผู้ใช้)

```css
--font-sans: system-ui, -apple-system, "Segoe UI", Roboto,
             "Noto Sans Thai", "Garuda", sans-serif;
--font-mono: ui-monospace, "SF Mono", Menlo, Consolas,
             "JetBrains Mono", monospace;
```

- ลำดับนี้ตั้งใจให้ system-ui ทำงานก่อนบนทุก OS และภาษาไทย (TH) ตกที่ฟอนต์ไทยในเครื่อง (Noto Sans Thai/Garuda บน Linux, ฟอนต์ระบบบน Windows/macOS) — ชื่อเหล่านี้อ้างเฉพาะฟอนต์ที่มีในเครื่องผู้ใช้ ห้ามฝังไฟล์ฟอนต์เพิ่ม
- Mono ใช้เฉพาะ code block, คำสั่ง, ตัวเลขทางเทคนิค/sha256, trace id

### Type scale (px, `rem` = px/16 ในสเปกเว็บ)

| บทบาท | ขนาด / น้ำหนัก / line-height | ที่มา |
|:--|:--|:--|
| H1 hero | `clamp(32px, 5vw, 48px)` / 650 / 1.15 / tracking −0.02em | ต่อเนื่อง hero 31px/650 ของ home (v0 §4, `home.css .hero h1`) ขยายสำหรับเว็บ |
| Lead ใต้ H1 | 18–20px / 400 / 1.55, สี `--muted` | แบบ subtitle 20px muted ของ mobile v1 §2 |
| H2 ส่วน | 28px / 650 / 1.25 | |
| H3 การ์ด/รายการ | 20px / 600 / 1.3 | |
| Body | **16px** / 400 / **1.55** (ไทยห้ามต่ำกว่า 1.5 — v1 §6) | ขนาดเว็บมาตรฐาน กัน iOS auto-zoom; แอปใช้ 14–15px เป็น shell ภายใน ไม่ลอกขนาดนั้นมาที่เว็บ |
| Small / คำอธิบายการ์ด | 14px / 400 / 1.55, สี `--muted` | |
| Caption/meta ที่มีความหมาย | 12.5px / 400 / 1.5, สี `--muted` ห้าม `--faint` | (แอปใช้ faint 10–11px ใน shell — เว็บห้ามลอก เพราะไม่ผ่าน §2.2) |
| Mono/code | 13px / 400 / 1.7 | ต่อเนื่อง `.term` ใน `home.css` |
| Eyebrow/label ส่วน | 12px / 700 / uppercase / tracking 0.04em, สี `--accent` (บน bg ผ่านตามตาราง) | แบบ `.catalog-hero-tag` |

กฎฟอนต์: ห้าม `font-weight` ต่ำกว่า 400 กับข้อความที่มีความหมาย, ห้ามตัดคำไทยกลางคำ (`overflow-wrap` ใช้ได้กับคำยาว/URL/mono เท่านั้น), ความกว้างอ่านง่าย body ไม่เกิน 78ch (ต่อเนื่อง `.lede` ใน `app.css`)

---

## 4. โครงหน้า (Layout) — ลำดับส่วนตายตัว

คอนเทนเนอร์หลัก `max-width: 1080px` + padding ข้าง 24px (ต่อเนื่อง `.page` ใน `app.css`), คอลัมน์อ่านหนังสือ `max-width: 740px` กึ่งกลาง (ต่อเนื่อง main column ของ v0 §2 / thread 768px ในแอป)

### Desktop (>900px)

1. **Skip link** — «ข้ามไปที่เนื้อหา» โผล่เมื่อ focus (ลอกแพทเทิร์น `.skip-link` ใน `base.html`/`home.css` ตรง ๆ)
2. **Nav (sticky top)** — brand mark "A" + ชื่อ AXIS ซ้าย · ลิงก์แบน: ภาพรวม · ติดตั้ง · วิธีทำงาน · สถานะ/Roadmap · GitHub · ปุ่ม CTA ขวา «ดาวน์โหลด/เริ่มใช้» · ปุ่มสลับธีม light/dark (ถ้ามี) เป็น icon button 44px พร้อม `aria-label`
3. **Hero** — brand mark 72px (CSS, radius 16, พื้น `--accent` ตัว "A" ขาว 32px/700 — ต่อเนื่องจาก `.hero-mark`/mobile v1 §2) → H1 → lead muted → CTA หลัก + CTA รอง → code block ติดตั้งสั้น ๆ ใต้ CTA (ดู §5.4)
4. **Status strip** — แถบสถานะจริงแบบ status pill: เวอร์ชัน/สถานะ pre-release เป็นข้อความ + dot ไม่ใช่เปอร์เซ็นต์ (ดู §5.5)
5. **วิธีทำงาน (How it works)** — 3 การ์ดแถวเดียว: คนคนเดียวสั่งงาน · แผนกที่มีเจ้าของงาน · Central Bus เป็นตัวกลาง (เนื้อหาตาม README "What is SoloCorp OS?" / Two-Tier — ห้ามแต่งสถาปัตย์ใหม่)
6. **ฟีเจอร์/โมดูล** — grid การ์ด 3 คอลัมน์ (module/department ที่มีจริงใน `docs/STATUS.md` เท่านั้น)
7. **หลักฐาน (Evidence)** — ตาราง/รายการสถานะจริงพร้อมลิงก์เอกสารใน repo (แทน KPI ลอย ๆ)
8. **CTA ท้ายหน้า** — พื้น `--panel-2` หรือแถบ `--accent` เต็มแถบพร้อมข้อความ `--accent-ink` (ขาวบน accent = 5.41 ✅), ปุ่มเดียวเด่นชัด
9. **Footer** (ดู §5.6)

### Mobile (≤720px — ยึด breakpoint เดียวกับ v1 §1)

ลำดับเดียวกันทุกส่วน เรียงคอลัมน์เดียว: nav ยุบเป็นปุ่มเมนู 44×44px (`aria-expanded`) เปิดเป็นแผงรายการเต็มความกว้างใต้ header — **เว็บไม่มี bottom tab bar** (นั่นเป็นแพทเทิร์นของแอปมือถือใน `mobile.css` ไม่ใช่เว็บการตลาด ห้ามลอกมา), hero mark ลดเหลือ 54–72px, การ์ดเรียง 1 คอลัมน์, code block เลื่อนแนวนอนภายในตัวเองได้ (ห้ามดันทั้งหน้า), chips ของ CTA ยาวเต็มแถว

ช่วง 721–900px: sidebar/panel ของแอปไม่มีบนเว็บ — ใช้กฎเดียวคือ การ์ดฟีเจอร์ 2 คอลัมน์, nav ซ่อนลิงก์รองเหลือเมนู (ต่อเนื่อง right-panel-overlay ของ v0 §2 ในแง่ "ไม่มี layout พังช่วงกลาง")

---

## 5. Components ที่ต้องใช้ (dev สร้างตามนี้ ห้ามออกแบบเพิ่มเอง)

ทุก component ใช้ token ใน §2, radius และ spacing ใน §6, ไอคอนเป็น inline SVG stroke `currentColor` stroke-width 1.8 ขนาด 18px (แพทเทิร์น `.ico` ใน `home.css` / sprite ใน `_icons.html`) — ห้ามใช้รูปไอคอนจากเว็บภายนอก

### 5.1 Nav
สูง 56px (ต่อเนื่อง `.topbar` ของแอป), พื้น `--bg` โปร่งเมื่อเลื่อนใช้ `color-mix(in srgb, var(--bg) 92%, transparent)` + blur เฉพาะจุดที่มีรองรับ มี fallback พื้นทึบก่อน (แพทเทิร์น `.mobile-tabs` ใน `mobile.css`), เส้นใต้ `--line-soft` 1px, active state เป็น pill พื้น `--panel-2` + ข้อความ `--text` (แพทเทิร์น `.nav-item.active` ปัจจุบัน ไม่ใช่แถบ accent), ลิงก์ทุกตัวแตะได้ ≥44×44px, มี `aria-current="page"` บนหน้าที่อยู่

### 5.2 Hero
จัดกึ่งกลาง, mark/H1/lead/CTA ตาม §4, พื้นหลังหน้าเป็น `--bg` ล้วน — **ห้าม gradient ทั้งหน้า, ห้ามภาพพื้นหลัง, ห้ามวิดีโอ** (trade-off ของ brief: ความเร็วและความเข้าถึงมาก่อนลูกเล่น), CTA หลักปุ่ม `--accent` สูง 48px radius 999 (ต่อเนื่องปุ่มส่งแบบ gradient→เปลี่ยนเป็น accent ล้วนตามกฎ §2.3 ข้อ 3), CTA รองขอบ `--muted` พื้นใส

### 5.3 Cards (ฟีเจอร์/วิธีทำงาน/โมดูล)
พื้น `--panel`, ขอบ 1px `--line`, radius 14px (ช่วง 12–16px ของแอป), padding 16–20px, หัวข้อ H3 + ข้อความ 14px `--muted` + ลิงก์อ่านต่อที่ขีดเส้นใต้เมื่อ hover, เม็ดไอคอน 36–48px พื้น `--panel-2` ตัวอักษร/ไอคอนสี `--text` หรือ `--accent` (ห้ามระบายสีแผนกด้วยสีแยก 5 สีแบบ dept chip ในแอปบนเว็บการตลาด — ใช้โทนเดียวทั้งเว็บ), grid gap 16px, desktop 3 คอลัมน์ → ≤900px 2 คอลัมน์ → ≤720px 1 คอลัมน์

### 5.4 Code / Command Block
พื้น `--panel-2` (light) / `--bg-soft` (dark) หรือพื้น terminal มืดของแอป (`.term` ใน `home.css`), ขอบ 1px `--line`, radius 10px, mono 13px/1.7, prefix `$` ใช้สี `--accent` ได้เพราะเป็นของตกแต่งประกอบคำสั่ง ไม่ใช่ข้อความอ่านเดี่ยว (ข้อความคำสั่งต้องเป็น `--text`), ปุ่มคัดลอกมุมขวาบน 44×44px มี `aria-label="คัดลอกคำสั่ง"` และประกาศผลด้วย `aria-live="polite"` («คัดลอกแล้ว»), เลื่อนแนวนอนภายในบล็อกเมื่อยาว ห้ามทำให้หน้าเลื่อนแนวนอน, คำสั่งที่ยกมาต้องเป็นคำสั่งจริงจาก README (ติดตั้ง/เริ่มแอป) เท่านั้น ห้ามแต่ง flag

### 5.5 Status / Roadmap Block
พื้น `--panel`, ขอบ `--line`, radius 14px, ภายในเป็นแถวสถานะ: dot 7px (`--ok`/`--warn`/`--bad` ตามความหมาย) + ข้อความสถานะเป็นคำพูด (`--text` หรือ `--ok-text` ใน light ตาม §2.3) + รายละเอียด `--muted` — ห้ามแถบเปอร์เซ็นต์ความคืบหน้า (กติกาของ README), ห้ามตัวเลขที่ไม่มีแหล่งยืนยัน (เช่นจำนวน test, uptime %) เกินจริง — ถ้าไม่มีข้อมูลให้แสดง `—` หรือข้อความ pre-release ตรง ๆ ตาม `docs/STATUS.md`, ช่อง «กำลังจะมา» ให้ใช้ badge ข้อความ `--muted` ขอบ `--line` ไม่ใช่สีระบาย

### 5.6 CTA + Footer
CTA ท้ายหน้า: หัวข้อ H2 + ประโยคเดียว + ปุ่มหลักปุ่มเดียว (ซ้ำ CTA ของ hero ได้), พื้น `--bg-soft` ขอบบน `--line`
Footer: ขอบบน `--line`, ข้อความ 12.5px `--muted` (ห้าม `--faint` ใน light), ลิงก์เป็นคอลัมน์: เอกสาร (README/STATUS/PRD ใน repo), GitHub, License MIT + copyright ตาม footer ของ README — ระบุว่าเว็บ/โปรเจกต์เป็น pre-release ตรง ๆ ห้ามใช้ถ้อยคำ "production-ready"

### 5.7 ปุ่ม/ป้ายร่วม (ใช้ซ้ำทุกหน้า)
- ปุ่มหลัก: 48px, radius 999, พื้น `--accent`, ข้อความ `--accent-ink` 15px/600
- ปุ่มรอง: พื้นใส, ขอบ 1px `--muted`, ข้อความ `--text`
- Badge/Pill: radius 999, padding 3px 10px, 12px/600, ขอบ `--line`, ข้อความสถานะตาม §2.3 ข้อ 5 (dot + คำพูดเสมอ)
- Focus ทุกตัวที่โต้ตอบได้: `outline: 2px solid var(--accent); outline-offset: 2px` (แพทเทิร์น `:focus-visible` ของแอป ใช้ตรง ๆ)

---

## 6. ระยะห่าง / รัศมี / พื้นที่แตะ

- Spacing scale (4pt): `4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96` — ระยะห่างระหว่างส่วน (section) ใช้ 64px desktop / 48px mobile, ภายในส่วนใช้ 16/24px
- Radius: การ์ด 14px · code block 10px · ปุ่ม/pill/badge 999px · mark 16px · input 8px
- **พื้นที่แตะขั้นต่ำ 44×44px ทุกปุ่ม/ลิงก์เมนู/ไอคอนกดได้** (มาตรฐานของ repo — v1 §6 และ `mobile.css .mobile-tab {min-width/min-height:44px}`) แม้ WCAG 2.5.8 AA จะกำหนดขั้นต่ำ 24px เว็บนี้ใช้ 44px ตามของเดิมและห้ามต่ำกว่านี้
- Padding หน้า: desktop 24px ข้าง, mobile 16px ข้าง, เนื้อหาล่างสุดเผื่อ `env(safe-area-inset-bottom)` เฉพาะเมื่อมี element ตรึงล่าง (เว็บนี้ไม่มี bottom bar จึงไม่มี padding-bottom พิเศษ)
- ห้าม horizontal scroll ที่ viewport 320px ทุกหน้า (กฎจาก v1 §1/§7) — ตัวการที่ต้องระวังคือ code block, ตาราง, คำยาว/mono ให้ wrap หรือ scroll ภายในกรอบตัวเอง

---

## 7. Responsive + Motion

| ช่วงกว้าง | พฤติกรรม |
|:--|:--|
| >900px | Desktop เต็มรูปแบบตาม §4 (ต่อเนื่อง breakpoint หลักของ v0) |
| 721–900px | การ์ด 2 คอลัมน์, nav ยุบเหลือน้อยลง/เมนู, hero H1 ลดตาม clamp |
| ≤720px | Mobile: คอลัมน์เดียว, ปุ่มเมนู 44px, CTA เต็มแถว, การ์ด 1 คอลัมน์ (ต่อเนื่อง v1 §1) |
| 320px | ไม่มี horizontal scroll, ข้อความ mono ยาว wrap ได้ |

Motion: transition เดียวที่อนุญาตคือเปลี่ยนสี/พื้นหลัง 0.15s ease ตอน hover/focus (แพทเทิร์นแอป) — ห้าม animation การเคลื่อนไหวตกแต่ง/เลื่อนเข้า

```css
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
```

(คัดลอกจาก `home.css` ท้ายไฟล์ + `mobile.css` §reduced-motion — ใช้ตรง ๆ)

ธีม: ค่าเริ่มต้น light (ต่อเนื่องการตัดสินข้อ 6 ของ v0) + dark จากการกดสลับหรือ `prefers-color-scheme`, ตั้ง `color-scheme: light dark` บน `:root` และ `meta name="color-scheme"` (ต่อเนื่อง `base.html`)

---

## 8. เช็กลิสต์ WCAG AA ที่ dev ต้องผ่านทุกข้อก่อนส่งตรวจ

อ้างเกณฑ์พักธีม repo เดิม (v1 §6, `AXIS-HOME-DESIGN-v0.md` §10) ขยายเป็นเช็กลิสต์ส่งมอบ:

- [ ] ข้อความปกติทุกตัว ≥4.5:1 ตามตาราง §2.2 — โดยเฉพาะห้าม `--faint` (light), ห้าม `--accent-2` เป็นพื้นปุ่มข้อความ, ข้อความสำเร็จใน light ใช้ `--ok-text`
- [ ] ขอบเขตของ input/ปุ่มที่สื่อด้วยเส้น ≥3:1 vs พื้นข้างเคียง (ใช้ `--muted` ไม่ใช่ `--line`)
- [ ] สถานะไม่สื่อด้วยสีอย่างเดียว — dot ต้องมีคำพูดประกอบทุกจุด (1.4.1)
- [ ] พื้นที่แตะ ≥44×44px ทุก element โต้ตอบได้ รวมปุ่มคัดลอกและปุ่มเมนู (เกินขั้น AA 2.5.8 = 24px ตามมาตรฐาน repo)
- [ ] คีย์บอร์ดครบ: ทุกอย่าง tab ถึง, focus-visible ring ชัด (`outline 2px var(--accent)`), ไม่มีกับดักคีย์บอร์ด, ปุ่มเมนูมี `aria-expanded`, หน้าที่อยู่มี `aria-current="page"`, ปุ่มคัดลอกประกาศผลทาง `aria-live`
- [ ] มี skip link «ข้ามไปที่เนื้อหา» เป็นตัวแรกที่ tab ถึง + landmarks (`header/nav/main/footer`) + หัวข้อเรียงลำดับไม่ข้ามขั้น (H1 เดียวต่อหน้า)
- [ ] `lang="th"` ที่ `<html>`; ส่วนเนื้อหาภาษาอังกฤษล้วน (คำสั่ง/ชื่อเฉพาะ) ไม่ต้องใส่ lang เพิ่มเว้นแต่เป็นประโยคยาว
- [ ] Reflow: ไม่มี horizontal scroll ที่ 320px และที่ zoom 200% เนื้อหาไม่หาย/ไม่ทับกัน (1.4.10)
- [ ] `prefers-reduced-motion` ปิด transition/animation ทั้งหมดตาม §7
- [ ] รูป/ไอคอนทุกชิ้นมี alt หรือ `aria-hidden="true"` ถ้าตกแต่ง; ไอคอนที่มีความหมายต้องมีข้อความหรือ `aria-label` คู่เสมอ
- [ ] ตัวเลข/สถานะในหน้า (เวอร์ชัน, จำนวนโมดูล, สถานะ pre-release) ตรงกับ `docs/STATUS.md`/`README.md` ณ วันที่สร้าง — ห้ามตัวเลข hardcode จาก mockup (กฎจาก v1 §2 เช่นห้าม `841 tests`, `99.9%`)
- [ ] ไม่มีฟอนต์โหลดภายนอก, ไม่มีรูป stock/paid/generated — asset ใช้ได้เฉพาะ: `solocorp_app/static/favicon.svg` (ไฟล์ใน repo, MIT), mark "A" ที่สร้างด้วย CSS, ภาพ screenshot ของแอปจริงใน `docs/design/mockups/axis-home-v0/screenshots/` เฉพาะไฟล์ที่ถ่ายจากแอปที่ ship แล้ว (phase2/phase3) และต้องมี alt อธิบายหน้าจอ ถ้าไม่จำเป็นอย่าใส่ภาพเลย

---

## 9. สิ่งที่ดึงมาใช้ / สิ่งที่ไม่ทำในสเปกนี้

**ดึงมาใช้ (อ้างอิงตรวจได้):** token ชุดปัจจุบันจาก `solocorp_app/static/app.css`+`home.css` · ฟอนต์แบบ fallback ไม่โหลด (ไม่มีใน `base.html`) · hero แบบ 650-weight (`home.css .hero`) · focus ring + reduced-motion + skip link (แพทเทิร์นเดิม) · breakpoint 720/900 และกฎ 320px/44px (v1) · ความซื่อสัตย์ของสถานะ (README/STATUS)

**ไม่ทำ:** ไม่สร้างหน้าเว็บจริงในรอบนี้ · ไม่เปลี่ยน token ใน `solocorp_app` · ไม่คืนโทนฟ้า/มิ้นต์ v0 หรือส้ม README (เป็น L5 Owner ถ้าจะเปลี่ยนทิศ) · ไม่ใช้ bottom tab bar ของมือถือบนเว็บ · ไม่ใช้ภาพเสียเงิน/stock/webfont ภายนอก · ไม่แต่งตัวเลข KPI/เปอร์เซ็นต์

**เงื่อนไขส่งต่อ:** dev หยิบไฟล์นี้สร้างได้เลยโดยไม่ต้องเดาสี/font/ขนาด — ถ้าระหว่างสร้างพบว่า token ชุดนี้ต้องเปลี่ยนทิศจริง (ไม่ใช่แค่ข้อจำกัดการใช้ตาม §2.3) ให้หยุดและรายงานกลับเป็น L5 ไม่แก้เอง

*Design (ครีเอท) · 2026-12-11 · อ้างอิงงานเดิมตาม §0/§9 — ผู้ตรวจ: CEO (Wave 1)*

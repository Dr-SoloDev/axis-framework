# AXIS Website — UI Spec v3 (ฟ้าโคบอลต์×ดำ + สลับธีม + ไทย/อังกฤษ/จีน)

> **สถานะ:** สเปก styles.css/index.html ฉบับที่ล็อกค่าครบสำหรับรอบสร้าง v3 — frontend สร้างจากไฟล์นี้ไฟล์เดียวได้โดยไม่ต้องเดาค่า · **เจ้าของงาน:** `@nak-aukbaep-ui` (UI Designer) · **ผู้ตรวจ:** CEO (สเปก) → `@legal-tulya` (เฉพาะจุดข้อความ/Stage) → frontend สร้าง → `@qa` + `@accessibility-auditor` ตรวจด้วยเช็กลิสต์ §9
> **วันที่:** 2026-12-11 · **งบ:** 0 บาท
> **ขอบเขตงานสเปกนี้:** เขียนเฉพาะเอกสารนี้ — ห้ามแตะ `website/index.html` / `website/styles.css` ในรอบเขียนสเปก (การสร้างจริงเป็นรอบถัดไปภายใต้ §8)
> **รวมสามเรื่องในฉบับเดียว:** (1) สีหลักใหม่ฟ้าโคบอลต์×ดำตัดจาก `COLOR-DIRECTION-V3.md §2.5` (ทิศที่ Owner เสนอและยืนยันตอนเห็นของจริง) (2) ปุ่มสลับโหมดมืด/สว่าง (3) ตัวเปลี่ยนภาษา ไทย/อังกฤษ/จีน Simplified — โดยคงพฤติกรรมที่สอบผ่านมาแล้วทุกตัว (เมนูมือถือ, ปุ่มคัดลอก 3 บล็อก, โฟกัสหลัง Enter, เส้นใต้ลิงก์ถาวร, Draft markers, Stage Panel ไม่ใส่ interactive)
> **แทนที่:** `WEBSITE-UI-SPEC-V2.md` เฉพาะ (ก) ค่า token สีทุกตัวใน §2 ของ v2 (ข) กลไกธีมจาก media query (ค) ขนาด header/`scroll-margin-top` (ง) รายการ HTML/CSS ที่อนุญาต (§6 ของ v2) และเช็กลิสต์ (§8 ของ v2) — ส่วนอื่นของ v2 ที่ v3 ไม่ระบุให้เปลี่ยน ให้ยึด v2 ต่อ (ลำดับส่วน, type scale, Stage markup/ข้อความไทย, spacing/radius, motion, ข้อห้าม asset/gradient)

---

## 0. ไฟล์ต้นทางที่ตรวจ sha256 แล้วตอนเริ่มงาน (บังคับเทียบก่อนสร้าง)

| ไฟล์ | sha256 จริงรอบนี้ | บรรทัด | ใช้ทำอะไร |
|:--|:--|:--|:--|
| `docs/website/COLOR-DIRECTION-V3.md` | `c1db4450361ed6a704e615e4504f2f823d1a7b2992560996840dce9277ef1bc6` | 304 | แหล่งความจริงของ token v3 (§2.5) + ตาราง contrast (§4) — ห้ามแก้ค่าโดยไม่คำนวณซ้ำ |
| `docs/website/UX-THEME-LANGUAGE-SPEC.md` | `c1ec92ecbfed1c85667851c08e8cb84520d1378f5b487c265b75d15e69176a81` | 275 | แหล่งความจริงของพฤติกรรมธีม/ภาษา, ตำแหน่งคอนโทรล, APG radiogroup, ป้ายคอนโทรล (§2.4/§3.4) |
| `docs/website/WEBSITE-COPY-I18N.md` | `f02ca49d6bc2e762a593d5913e01be18f06bd7b03d1966ef0cc9e37974c419ca` | 573 | แหล่งความจริงของข้อความ 3 ภาษาทุกคีย์ (ตารางหลัก + JSON ภาคผนวก) — ห้ามเรียบเรียง/ตัดเงื่อนไขคำอ้างเอง |
| `docs/website/WEBSITE-UI-SPEC-V2.md` | `6ee2d7597b04cbfd43e1aae55ccbb2f90cb7146935a0c5edbff313e37e0651e9` | 420 | โครง v2 ที่ยังใช้อยู่ (Stage/type/spacing) + ประวัติพฤติกรรมห้ามถดถอย |
| `website/index.html` | `2585b5cb4ba05d3ef6d3fee78844234db6bc7ebafc7bafa3ddd753ffd501782b` | 429 | ไฟล์จริงปัจจุบัน (อ่านอย่างเดียวรอบนี้) — โครง header `:17-39`, JS เดิม `:330-426` |
| `website/styles.css` | `de28f205e6265eaf1098e8069e83ca72b6cf9ca0c78c2bd2cd1ba25fea4ad8b5` | 1028 | ไฟล์จริงปัจจุบัน — token `:3-65`, header `:178-201`, media `:933-1028` |
| `docs/website/WAVE3-QA-REVERIFY.md` / `WAVE3-A11Y-REVERIFY.md` | `3fd50397…` / `4beadb6a…` | — | พฤติกรรมที่สอบผ่านแล้ว ห้ามถดถอย (§7) |

**คำตัดสินของ CEO ที่ล็อกแล้ว (ห้ามตีความใหม่ในรอบสร้าง):** มือถือเห็นคอนโทรลตลอดใน header · desktop แคบ 901–1150px ห่อสองแถวได้ · จีน Simplified (`lang="zh-Hans"`) · ภาษาเริ่มต้น ไทย · ธีมเริ่มต้นตามระบบ · H1 อังกฤษคงรูปทุกภาษา · คำสั่ง/พาธ/ตัวเลขไม่แปล

---

## 1. Token v3 — ล็อกตายตัว (แหล่งเดียว: COLOR-DIRECTION-V3.md §2.5)

### 1.1 ระบบชื่อที่ตัดสิน (จบในฉบับเดียว ห้ามสองระบบปนกัน)

- ชื่อจริง (canonical) ใน `:root` คือชุด **`--axis-*`** ตามเอกสารสีเป๊ะทุกชื่อ (§2.5) — เป็นชื่อที่เสนอให้แอปใช้ต่อในรอบโอน (§1.4)
- ชื่อเดิมของเว็บ (`--accent`, `--bg`, `--stage-*` ฯลฯ) คงไว้เป็น **alias ชี้ไปชุด `--axis-*`** นิยามครั้งเดียวใน `:root` (§1.2) เพื่อให้ selector เดิมทั้งหมดทำงานต่อโดยไม่ต้องไล่แก้ — ห้ามพิมพ์ค่า hex ของสีที่มีความหมายลอยนอกนิยามชุด `--axis-*`/alias
- `--accent-2` **ลบออก** (ในไฟล์ปัจจุบันนิยามไว้แต่ไม่มี selector ใดใช้ — grep ยืนยันการใช้เฉพาะ token definition) — ห้ามนำม่วงเดิมกลับมาในบทบาทใด

### 1.2 CSS ที่ frontend ต้องวาง (แทนที่บล็อก `:root` + media dark `:3-65` ปัจจุบันทั้งก้อน)

```css
:root {
  color-scheme: light;
  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", "Garuda", sans-serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, Consolas, "JetBrains Mono", monospace;

  /* ค่าคงเดิมจาก v2 (ไม่เปลี่ยน) */
  --panel-shadow: 0 2px 14px rgba(16, 16, 20, 0.07);
  --stage-shadow: 0 18px 48px rgba(16, 16, 20, 0.18);
  --radius-pill: 999px;
  --radius-card: 16px;
  --radius-panel: 16px;
  --radius-code: 10px;
  --radius-mark: 16px;
  --radius-small: 8px;
  --radius-inline: 6px;

  /* ชุด v3 จริง — คัดจาก COLOR-DIRECTION-V3 §2.5 ตรงตัว (โหมดสว่าง) */
  --axis-blue-primary: #0050B3;
  --axis-blue-primary-hover: #003E8C;
  --axis-blue-primary-active: #003065;
  --axis-blue-on-primary: #FFFFFF;
  --axis-blue-tint: #E6EEF9;
  --axis-cut-black: #05070A;
  --axis-surface-page: #FFFFFF;
  --axis-surface-soft: #F4F7FA;
  --axis-surface-panel: #FFFFFF;
  --axis-surface-panel-2: #E9EEF3;
  --axis-surface-hover: #E9EEF3;
  --axis-text: #0A0F16;
  --axis-text-muted: #4E5D6C;
  --axis-text-faint: #71808F;      /* ตกแต่งล้วน ห้ามเป็นข้อความที่มีความหมาย */
  --axis-line: #D7DEE6;             /* ตกแต่งล้วน */
  --axis-line-soft: #E3E9F0;        /* ตกแต่งล้วน */
  --axis-border-strong: #4E5D6C;
  --axis-ok-text: #146C2E;
  --axis-warn-text: #8A5410;
  --axis-danger-text: #B42318;
  --axis-stage-bg: #05070A;
  --axis-stage-text: #F5F8FB;
  --axis-stage-muted: #9FB0C1;
  --axis-stage-accent: #74ACFF;
  --axis-stage-accent-ink: #04142B;
  --axis-stage-code: #F5F8FB;
  --axis-stage-line: #263242;

  /* alias ชื่อเดิม -> ชุด v3 (นิยามครั้งเดียว; ค่ามืดตาม --axis-* ใน [data-theme=dark] อัตโนมัติ) */
  --bg: var(--axis-surface-page);
  --bg-soft: var(--axis-surface-soft);
  --panel: var(--axis-surface-panel);
  --panel-2: var(--axis-surface-panel-2);
  --line: var(--axis-line);
  --line-soft: var(--axis-line-soft);
  --text: var(--axis-text);
  --muted: var(--axis-text-muted);
  --faint: var(--axis-text-faint);
  --hover: var(--axis-surface-hover);
  --accent: var(--axis-blue-primary);
  --accent-ink: var(--axis-blue-on-primary);
  --ok: var(--axis-ok-text);
  --ok-text: var(--axis-ok-text);
  --warn: var(--axis-warn-text);
  --bad: var(--axis-danger-text);
  --stage-bg: var(--axis-stage-bg);
  --stage-text: var(--axis-stage-text);
  --stage-code: var(--axis-stage-code);
  --stage-muted: var(--axis-stage-muted);
  --stage-accent: var(--axis-stage-accent);
  --stage-accent-ink: var(--axis-stage-accent-ink);
  --stage-line: var(--axis-stage-line);

  /* ค่าเริ่มต้นก่อน JS วัดจริง (§4.3) — JS ทับด้วยค่าที่วัดจาก header จริง */
  --header-offset: 73px;
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --axis-blue-primary: #74ACFF;
  --axis-blue-primary-hover: #8FBFFF;
  --axis-blue-primary-active: #A9D0FF;
  --axis-blue-on-primary: #04142B;
  --axis-blue-tint: #16283F;
  --axis-surface-page: #05070A;
  --axis-surface-soft: #0A0E14;
  --axis-surface-panel: #0F141B;
  --axis-surface-panel-2: #171F28;
  --axis-surface-hover: #171F28;
  --axis-text: #F5F8FB;
  --axis-text-muted: #9FB0C1;
  --axis-text-faint: #7C8FA3;    /* ตกแต่งล้วน */
  --axis-line: #263242;           /* ตกแต่งล้วน */
  --axis-line-soft: #1C2733;      /* ตกแต่งล้วน */
  --axis-border-strong: #9FB0C1;
  --axis-ok-text: #4CC38A;
  --axis-warn-text: #E8B44A;
  --axis-danger-text: #F27D72;
  /* stage tokens + --axis-cut-black + alias ไม่ประกาศซ้ำ: ค่าคงที่/ชี้ตามชุดนี้ทั้งสองธีมโดยเจตนา */
  --panel-shadow: 0 8px 30px rgba(0, 0, 0, 0.45);
  --stage-shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
}
```

### 1.3 ตารางแมป token เดิม → ค่า v3 ทุกตัว (ผู้ตรวจเทียบจากตารางนี้เท่านั้น)

| Token เดิมใน styles.css | ชื่อ v3 (canonical) | สว่าง | มืด | หมายเหตุการใช้ |
|:--|:--|:--|:--|:--|
| `--accent` | `--axis-blue-primary` | `#0050B3` | `#74ACFF` | ลิงก์/eyebrow/ตัวเลขการ์ด/คำยักษ์/focus/brand-mark — **ห้ามใช้ใน Stage Panel** (ใช้ `--axis-stage-accent` คงที่) |
| `--accent-2` | — (ลบ) | — | — | ไม่ถูกใช้ใน selector ใดเลย ลบทิ้งทั้งไฟล์ |
| `--accent-ink` | `--axis-blue-on-primary` | `#FFFFFF` | `#04142B` | ตัวหนังสือบนปุ่มหลัก/brand-mark/skip link |
| (ใหม่) hover/active ของปุ่มหลัก | `--axis-blue-primary-hover` / `-active` | `#003E8C` / `#003065` | `#8FBFFF` / `#A9D0FF` | แทน hover/active แบบม่าน `color-mix` เดิม (§3.4) |
| `--bg` | `--axis-surface-page` | `#FFFFFF` | `#05070A` | พื้นหน้า (มืด = ดำตัด) |
| `--bg-soft` | `--axis-surface-soft` | `#F4F7FA` | `#0A0E14` | CTA ท้ายหน้า/code block โหมดมืด |
| `--panel` | `--axis-surface-panel` | `#FFFFFF` | `#0F141B` | การ์ด/แผงสถานะ/ปุ่มคัดลอก |
| `--panel-2` | `--axis-surface-panel-2` | `#E9EEF3` | `#171F28` | พื้นยกขั้นสอง — พื้นตัดสิน contrast ที่เข้มสุดของชุด |
| `--hover` | `--axis-surface-hover` | `#E9EEF3` | `#171F28` | เท่า panel-2 โดยเจตนา |
| `--text` | `--axis-text` | `#0A0F16` | `#F5F8FB` | ข้อความหลัก |
| `--muted` | `--axis-text-muted` | `#4E5D6C` | `#9FB0C1` | ข้อความรองที่มีความหมาย + ขอบสื่อ boundary (คู่กับ `--axis-border-strong` ค่าเดียวกัน) |
| `--faint` | `--axis-text-faint` | `#71808F` | `#7C8FA3` | **ตกแต่งล้วน ห้ามข้อความที่มีความหมายทั้งสองธีม** |
| `--line` / `--line-soft` | `--axis-line` / `--axis-line-soft` | `#D7DEE6` / `#E3E9F0` | `#263242` / `#1C2733` | เส้นตกแต่งล้วน ห้ามเป็นขอบ element โต้ตอบได้ |
| (ใหม่) ขอบต้องสื่อ boundary | `--axis-border-strong` | `#4E5D6C` | `#9FB0C1` | ปุ่มรอง/ปุ่มคัดลอก/ปุ่มเมนู/ขอบ segmented (§3) — แทนการใช้ `--muted` เป็นขอบโดยตรงในจุดที่ต้องสื่อการกด |
| `--ok` / `--ok-text` | `--axis-ok-text` (dot = ค่าเดียวกัน) | `#146C2E` | `#4CC38A` | dot ต้องมีคำพูดประกอบเสมอ |
| `--warn` | `--axis-warn-text` (dot = ค่าเดียวกัน) | `#8A5410` | `#E8B44A` | คู่ต่ำสุดของชุด 5.35:1 (§6) |
| `--bad` | `--axis-danger-text` (dot = ค่าเดียวกัน) | `#B42318` | `#F27D72` | ห้ามเป็นพื้นปุ่ม |
| `--stage-bg` | `--axis-stage-bg` | `#05070A` คงที่ | `#05070A` คงที่ | พื้น Stage Panel ทั้งสองธีม |
| `--stage-text` / `--stage-code` | `--axis-stage-text` / `--axis-stage-code` | `#F5F8FB` คงที่ | `#F5F8FB` คงที่ | หัวข้อขั้น/flag ในแผง |
| `--stage-muted` | `--axis-stage-muted` | `#9FB0C1` คงที่ | `#9FB0C1` คงที่ | ข้อความขั้น/figcaption |
| `--stage-accent` / `--stage-accent-ink` | `--axis-stage-accent` / `--axis-stage-accent-ink` | `#74ACFF` / `#04142B` คงที่ | คงที่ | วงหมายเลข+ลูกศร — ห้ามสลับเป็นค่าฟ้าโหมดสว่าง |
| `--stage-line` | `--axis-stage-line` | `#263242` คงที่ | `#263242` คงที่ | ขอบ/เส้นคั่นตกแต่งในแผงเท่านั้น |
| `--panel-shadow` / `--stage-shadow` / radius ทั้งชุด | คงชื่อ+ค่าทั้งสองธีมตาม §1.2 | เท่า v2 | เท่า v2 | ไม่ใช่สีบทบาทแบรนด์ เปลี่ยนเฉพาะค่ามืดของเงาเท่าเดิม |
| (ใหม่) พื้นฟ้าจาง | `--axis-blue-tint` | `#E6EEF9` | `#16283F` | เม็ดไอคอน/ตัวเลขการ์ดขนาดเล็กเท่านั้น ห้ามข้อความขาวบน tint |

### 1.4 ชื่อ semantic ที่เสนอให้แอปใช้ต่อ (โอนในรอบแยก ห้ามแก้ `solocorp_app` ในรอบนี้)

ใช้ชื่อเป๊ะตาม `COLOR-DIRECTION-V3.md §6.1`: `--axis-blue-primary` (+`-hover`/`-active`/`-on-primary`), `--axis-surface-page`/`-soft`/`-panel`/`-panel-2`, `--axis-text`/`--axis-text-muted`, `--axis-line`/`--axis-border-strong`, `--axis-cut-black` (พื้นมืดของแอป), `--axis-ok-text`/`--axis-warn-text`/`--axis-danger-text`; alias `--accent: var(--axis-blue-primary)` เป็นขั้นโอนชั่วคราวเท่านั้น ห้ามคงสองระบบในแอปถาวร

### 1.5 กฎสีที่คงจากเอกสารสี (ตรวจ grep/computed รอบสร้างได้)

1. ห้าม gradient ที่มีสีเป็นองค์ประกอบทุกชนิด และห้ามเรืองแสง/`box-shadow` สี/`filter: blur` รอบปุ่ม-คำ (ข้อยกเว้นเดียว: `backdrop-filter` ของ header กึ่งโปร่งเดิม)
2. ห้ามพื้นฟ้าเต็มหน้า/เต็มส่วนเนื้อหา — ฟ้าโผล่เฉพาะปุ่ม/ลิงก์/focus/วงหมายเลข/คำยักษ์ทึบ/tint ขนาดเล็ก
3. สีต้องห้ามใน `website/` = violet เดิม (`6a55d6`, `a78bfa`, `7c6cf0`, `1d1145`) + เขียวต้นแบบ/ฟ้าอ่อน v0/ส้มเดิม (`009957`, `7dd3fc`, `ff6b35`) — ยกเว้นบรรทัด favicon data-URI เดิม (`index.html:9`, รอรอบ favicon แยก ดู §10) และข้อความเอกสารเปรียบเทียบในคอมเมนต์
4. ห้าม `--axis-text-faint`, `--axis-line*` เป็นข้อความที่มีความหมายหรือขอบเดียวของ element โต้ตอบได้ทุกธีม; ห้ามสื่อสถานะ/ลิงก์ด้วยสีอย่างเดียว (คงเส้นใต้ถาวร + dot มีคำพูด)

---

## 2. สถาปัตยกรรมธีม — `data-theme` แทน media query

1. **กลไกเดียว:** ชุดมืดอยู่ใน `:root[data-theme="dark"]` (§1.2) · ชุดสว่างคือ `:root` ค่าเริ่มต้น · **ลบ `@media (prefers-color-scheme: dark)` ทั้งสองบล็อก** (บล็อก token `:42-65` และบล็อก `.codeblock` ที่ `:516-518`) — แทนบล็อกหลังด้วยกฎ `:root[data-theme="dark"] .codeblock { background: var(--axis-surface-soft); }` ค่าเท่าเดิมเป๊ะ
2. `<meta name="color-scheme" content="light dark">` คงเดิม · `color-scheme: light` ใน `:root` และ `color-scheme: dark` ในบล็อกมืด (§1.2) ให้ scrollbar/UI ของเบราว์เซอร์ตรงธีมที่เลือกเอง
3. `prefers-color-scheme` มีบทบาท**เฉพาะก่อนผู้ใช้ตั้งค่าเองครั้งแรก** ผ่าน head script (§5.1): ไม่มีค่าจำ → อ่านระบบครั้งเดียวตอนโหลด · ถ้ายังไม่มีค่าจำและระบบเปลี่ยนระหว่างเปิดหน้า ให้ตามระบบไปด้วย (ฟัง `matchMedia` change เฉพาะกรณียังไม่เคยเลือก — §5.2) · หลังผู้ใช้เลือกเอง ค่าที่จำชนะระบบเสมอ
4. **ห้าม transition กระพริบผิดธีมตอนโหลด:** head script แบบ synchronous วาง**ก่อน** `<link rel="stylesheet">` จึงไม่มีเฟรมที่วาดผิดธีม (§5.1) · ตอนสลับธีมระหว่างใช้งาน อนุญาต transition ชุดเดิมของหน้า (`background-color/color/border-color .15s` บน `a`/`summary` และเพิ่มบทเดียวกันให้ปุ่ม segmented §3.3) — เป็น crossfade ตั้งใจ ไม่ใช่ flash · บล็อก `prefers-reduced-motion` เดิมปิดทุก transition ให้อยู่แล้ว ห้ามแก้
5. ไม่มี JS: `data-theme` ไม่ถูกตั้ง → ค่า `:root` สว่างล้วนตาม fallback ใน §5.4 (ยอมรับได้ตามสเปก UX §3.8 — หน้าไม่มีคอนโทรลตาย)


## 3. `.site-controls` — คอนโทรลธีม+ภาษาใน header (ตำแหน่ง/ขนาดล็อกตัวเลข)

### 3.1 โครง DOM และตำแหน่ง (บังคับ)

- เพิ่ม `<div class="site-controls">` เป็น**พี่น้องถัดจาก `<nav class="site-nav">`** ภายใน `.header-inner` (ลำดับ DOM: `.brand` → `.site-nav` → `.site-controls`) — ไม่ใช่ลูกของ `#site-nav-list` เพื่อไม่แตะ logic เมนูเดิมแม้แต่บรรทัดเดียว และคอนโทรลไม่อยู่ในแผงที่พับได้
- **Desktop >1150px:** อยู่ขวาสุดในแถวเดียวกัน (`.site-nav` คง `margin-left:auto` เดิมดันกลุ่มขวา, `.site-controls` ต่อท้ายทันที)
- **901–1150px:** `.site-controls` ห่อลงแถวที่สองเต็มกว้าง (`order:3; flex:1 1 100%`) — header สูงสองแถวโดยเจตนา (คำตัดสิน CEO)
- **≤900px:** แถวของตัวเองใต้แถว brand นอกแผงเมนู เห็นตลอด (`order:3; flex:1 1 100%`) — `.site-nav` คง `flex:1 1 100%` เดิมและปุ่มเมนู absolute มุมขวาบนเท่าเดิม (คนละแถว ไม่ชนกัน)
- Tab order ตรงลำดับภาพทุกขนาดจอ: skip link → brand → ลิงก์/ปุ่มเมนู → กลุ่มธีม → กลุ่มภาษา

### 3.2 ขนาด/ระยะที่ล็อก (วัดจากโครง header ปัจจุบัน: `.header-inner` padding-block 5px, gap 12px, brand และ nav-link สูง 44px)

| รายการ | ค่าล็อก (บังคับ) | เหตุผลวัดได้ |
|:--|:--|:--|
| ช่องว่างระหว่างสองกลุ่ม | `gap: 8px` | อ่านเป็นหน่วยตั้งค่าหนึ่งก้อน แยกกลุ่มชัด |
| ความสูงปุ่มแต่ละปุ่ม | `min-height: 44px` ทุกปุ่ม (ธีม+ภาษา) | เป้าแตะขั้นต่ำที่สอบผ่านมาทุกหน้า |
| ความกว้างปุ่ม | `min-width: 52px; padding: 0 12px` | ป้ายสั้นสุด (`EN`, `มืด`) ไม่บีบต่ำกว่า 52px และไม่ต่ำกว่า 44px ในทิศใด |
| ความสูง track รวมขอบ | 46px (ปุ่ม 44 + ขอบ 1px ×2, padding ของ track = 0) | ทำให้แถวคอนโทรลสูง 46px คำนวณ `--header-offset` ใน §4 ได้เป๊ะ |
| ฟอนต์ปุ่ม | `600 14px/1.4 var(--font-sans)` · ตัวที่เลือก 650 | เท่าขนาด nav-link เดิม อ่านเป็นชุดเดียวกับ header |
| ≤720px | `.site-controls{flex-wrap:wrap}` แต่ละกลุ่ม `flex:1 1 100%` (ธีมแถวบน, ภาษาแถวล่าง, row-gap 8px) | ที่ 320px เนื้อใน ~288px วางสองกลุ่มข้างกันไม่ได้โดยไม่บีบปุ่มต่ำกว่า 52px — ห่อสองแถวแทนการบีบ (ตามที่สเปก UX §3.3 เปิดไว้) |

### 3.3 รูปแบบและสถานะ (segmented radiogroup ทั้งสองกลุ่ม)

```css
.site-controls { display: none; gap: 8px; align-items: center; }
html.js .site-controls { display: flex; }            /* ไม่มี JS = ไม่เห็นคอนโทรล (§5.4) */
.segmented {
  display: inline-flex; align-items: stretch;
  border: 1px solid var(--axis-border-strong);
  border-radius: var(--radius-pill);
  background: var(--axis-surface-panel);
  padding: 0;
}
.segmented button {
  min-height: 44px; min-width: 52px; padding: 0 12px;
  border: 0; border-radius: var(--radius-pill);
  background: transparent; color: var(--axis-text-muted);
  font: 600 14px/1.4 var(--font-sans); cursor: pointer;
  transition: background-color .15s ease, color .15s ease;
}
.segmented button:hover { background: var(--axis-surface-hover); color: var(--axis-text); }
.segmented button[aria-checked="true"] { background: var(--axis-text); color: var(--axis-surface-page); font-weight: 650; }
.segmented button[aria-checked="true"]:hover { background: var(--axis-text); color: var(--axis-surface-page); } /* สถานะเลือกชัดตลอด ไม่จางเมื่อชี้ */
.segmented button:focus-visible { outline: 2px solid var(--axis-blue-primary); outline-offset: 2px; }
```

- สถานะ "เลือก" แยกจาก "โฟกัส" ด้วยตาเปล่า: เลือก = พื้น `--axis-text` ตัวอักษร `--axis-surface-page` น้ำหนัก 650 · ไม่เลือก = โปร่ง ตัวอักษร `--axis-text-muted` — contrast ทุกคู่ใน §6
- Markup บังคับ (APG radiogroup + roving tabindex + `lang` รายปุ่มภาษา):

```html
<div class="site-controls">
  <div class="segmented" role="radiogroup" aria-label="ธีม" data-i18n-aria-label="controls.themeGroup">
    <button type="button" role="radio" aria-checked="true" tabindex="0" data-theme-choice="light" data-i18n="controls.themeLight">สว่าง</button>
    <button type="button" role="radio" aria-checked="false" tabindex="-1" data-theme-choice="dark" data-i18n="controls.themeDark">มืด</button>
  </div>
  <div class="segmented" role="radiogroup" aria-label="ภาษา" data-i18n-aria-label="controls.langGroup">
    <button type="button" role="radio" aria-checked="true" tabindex="0" lang="th" data-lang-choice="th" data-i18n="controls.langTh">ไทย</button>
    <button type="button" role="radio" aria-checked="false" tabindex="-1" lang="en" data-lang-choice="en" data-i18n="controls.langEn">EN</button>
    <button type="button" role="radio" aria-checked="false" tabindex="-1" lang="zh-Hans" data-lang-choice="zh" data-i18n="controls.langZh">中文</button>
  </div>
</div>
```

- คีย์บอร์ดตาม APG: `←/→/↑/↓` ย้ายและเลือกทันที · `Space`/`Enter` เลือกตัวที่โฟกัส · Tab เข้ากลุ่มครั้งเดียวที่ตัวที่เลือก (roving) · `aria-checked` สลับทันที · โฟกัสไม่ย้ายออกจากปุ่มที่กดเมื่อเปลี่ยนธีม/ภาษาด้วยการคลิกหรือคีย์บอร์ด
- ป้ายที่เห็นของกลุ่มภาษาเป็น **endonym คงรูปทุกภาษาปัจจุบัน** (`ไทย|EN|中文`) และป้ายธีมเปลี่ยนตามภาษาปัจจุบัน (§5.3 ตารางแมปคีย์)

### 3.4 ขนาดจอเฉพาะคอนโทรล (สรุปพฤติกรรมห่อแถว)

| ช่วงจอ | พฤติกรรม `.site-controls` |
|:--|:--|
| >1150px | แถวเดียวขวาสุด ต่อจาก nav |
| 901–1150px | `order:3; flex:1 1 100%` แถวที่สองเต็มกว้าง กลุ่มเรียงซ้าย (ไม่ยืดปุ่ม) |
| 721–900px | แถวเต็มกว้างใต้ brand/nav ที่พับ (นอกแผงเมนู) กลุ่มเรียงซ้าย |
| ≤720px | เต็มกว้างและห่อสองแถว: ธีมเต็มแถวบน, ภาษาเต็มแถวล่าง (กลุ่มละ `flex:1 1 100%`, ปุ่มในกลุ่มยืดแบ่งเท่ากัน) |

---

## 4. `--header-offset` — ค่า offset ของ anchor ที่ล็อกและวัดจริง

### 4.1 ที่มา (สูตรเดียวกันทุกช่วง: ความสูง header จริง + 16px)

ส่วนประกอบที่วัดจาก CSS ปัจจุบัน: `.header-inner` `padding-block:5px` · `gap:12px` ระหว่างแถว · แถว brand/nav สูง 44px · แถวคอนโทรลสูง 46px (§3.2) · เส้นขอบล่าง header 1px. คำนวณ:

| ช่วงจอ | โครงแถวใน header | ความสูง header (คำนวณ) | `--header-offset` (CSS เริ่มต้น) |
|:--|:--|:--|:--|
| >1150px | 1 แถว: 5 + 46 + 5 + ขอบ 1 = **57px** | 57px | **73px** |
| 901–1150px | 2 แถว: 5 + 44 + 12 + 46 + 5 + ขอบ 1 = **113px** | 113px | **129px** |
| 721–900px | brand 44 + nav (พับ: สูง 0, ปุ่ม absolute, list hidden) + controls 46: 5 + 44 + 12 + 0 + 12 + 46 + 5 + ขอบ 1 = **125px** | 125px | **141px** |
| ≤720px | อย่างช่วงก่อนแต่คอนโทรลสองแถว (46+8+46=100): 5 + 44 + 12 + 0 + 12 + 100 + 5 + ขอบ 1 = **179px** | 179px | **195px** |

### 4.2 นิยามตัวแปรและการใช้ (บังคับ)

```css
section { scroll-margin-top: var(--header-offset); }   /* แทนค่า 72px ตายตัวเดิม */
@media (max-width: 1150px) { :root { --header-offset: 129px; } }
@media (max-width: 900px)  { :root { --header-offset: 141px; } }
@media (max-width: 720px)  { :root { --header-offset: 195px; } }
```

### 4.3 ค่าวัดจริงจาก JS ทับค่า CSS (สัญญาบังคับ — กันกรณีห่อแถวคาดเคลื่อนจากความยาวข้อความ EN)

- สคริปต์หลัก (§5.2) ต้องมีขั้นตอนวัด: `headerHeight = document.querySelector('.site-header').offsetHeight` แล้วตั้ง `document.documentElement.style.setProperty('--header-offset', (headerHeight + 16) + 'px')`
- เรียกวัดซ้ำทุกครั้งที่ความสูงอาจเปลี่ยน: ตอน init · `resize` (debounce แบบเดียวกับโค้ดเดิมถ้ามี ใช้ rAF) · หลังสลับภาษา (ข้อความ EN ยาวอาจห่อแถวใหม่) · หลังเมนูมือถือเปิด/ปิด (ใน `requestAnimationFrame` หลัง `syncNav`/toggle) — ค่าที่วัดได้จริงชนะตาราง CSS เริ่มต้นเสมอ
- เกณฑ์ตรวจ: หลังทุกการเปลี่ยนรูป ให้ `getComputedStyle(section).scrollMarginTop` เท่ากับความสูง header ที่วัดจริง + 16px และ anchor ทุกจุดเลื่อนไม่ถูก header บัง (§9)

---

## 5. พฤติกรรม JS ที่ frontend ต้องทำ (สัญญา — ไม่ใช่โค้ดตัวอย่างให้คัดลอกบทบาทอื่น)

### 5.1 Head init script (บังคับตำแหน่งและลำดับ — กันกระพริบผิดธีม/ผิดภาษา)

- วาง inline script ใน `<head>` **ก่อน** `<link rel="stylesheet" href="styles.css">` และก่อน `<body>`; เป็น synchronous ไม่มี `async`/`defer`; ห้ามย้ายไปท้าย body
- อ่าน `localStorage["axis.theme.v1"]` ด้วย try/catch ของตัวเอง: ค่า `light`/`dark` เท่านั้นที่ใช้ได้ (whitelist) มิฉะนั้นใช้ `matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'`
- อ่าน `localStorage["axis.lang.v1"]` ด้วย try/catch ของตัวเอง: ค่า `th`/`en`/`zh` เท่านั้น มิฉะนั้น `th`
- ตั้งก่อน CSS วาด: `document.documentElement.dataset.theme = ค่าธีม` · `document.documentElement.lang = {th:'th', en:'en', zh:'zh-Hans'}[ค่าภาษา]` · `document.documentElement.classList.add('js')` (กลไกเดียวกับเดิมที่ท้าย body — ย้ายมาไว้ที่นี่เพียงจุดเดียว ห้ามมีสองจุดเติมคลาส `js`)
- ทุก try/catch กลืน exception เงียบ ๆ แยกตามแหล่งอ่าน (ธีม/ภาษา/media) — อ่านไม่ได้ = ใช้ค่าเริ่มต้นของส่วนนั้น ห้ามสคริปต์พังทั้งก้อนและห้ามมี error โชว์ผู้ใช้

### 5.2 สคริปต์หลักท้าย body (ต่อยอดจาก IIFE เดิม ห้ามทำพฤติกรรมเดิมพัง)

งานใหม่ทั้งหมดอยู่ใน try ของตัวเองแยกจากบล็อก nav/copy เดิม และต้องทำครบ:

1. **Init สถานะคอนโทรล:** อ่านค่าที่ head script ใช้ (หรือค่าจาก `data-theme`/`documentElement.lang` ที่ตั้งแล้ว) → ตั้ง `aria-checked` + roving tabindex ให้ตรงสถานะจริงทั้งสองกลุ่ม (markup ตั้งค่าเริ่มต้นเป็นสว่าง/ไทยไว้แล้ว สคริปต์แก้ให้ตรงค่าจำก่อนผู้ใช้โต้ตอบ)
2. **สลับธีม:** คลิกหรือคีย์บอร์ดเลือกรายการ → `documentElement.dataset.theme = ค่า` → อัปเดต `aria-checked`/roving ของกลุ่มธีม → บันทึก `axis.theme.v1` (try/catch) → ประกาศข้อความ `controls.themeAnnouncedLight/Dark` ในภาษาปัจจุบันลง `#i18n-status` (§5.3) → ไม่ reload ไม่เลื่อน scroll ไม่ย้ายโฟกัส
3. **ตามระบบเฉพาะก่อนเคยเลือก:** ถ้าไม่มีค่า `axis.theme.v1` ที่ถูกต้องในที่เก็บ ให้ฟัง `matchMedia('(prefers-color-scheme: dark)')` แบบ change แล้วปรับ `data-theme` + สถานะ radiogroup ตาม (ไม่เขียนทับที่เก็บ) — ทันทีที่ผู้ใช้กดเลือกเอง ให้หยุดฟังตามระบบถาวรของรอบหน้านั้น
4. **คีย์บอร์ด radiogroup ทั้งสองกลุ่ม:** `ArrowLeft/Right/Up/Down` ย้าย+เลือกทันที (ทิศซ้าย/ขึ้น = รายการก่อนหน้า, ขวา/ลง = รายการถัดไป, ห่อรอบปลาย) · `Space`/`Enter` เลือกตัวโฟกัส · `Home`/`End` ไม่บังคับใช้ในกลุ่มเล็กนี้ (ถ้าใส่ต้องตรง APG) — ห้ามให้ Tab หยุดทีละปุ่มในกลุ่ม
5. **สลับภาษา:** คลิกหรือคีย์บอร์ด → ตั้งค่าตามรายการครบในคราวเดียว (§5.3) → บันทึก `axis.lang.v1` (try/catch) → อัปเดต `aria-checked`/roving กลุ่มภาษา → ประกาศชื่อภาษาใหม่**ในภาษาใหม่**ลง `#i18n-status` → วัด `--header-offset` ใหม่ (§4.3) → ไม่ reload ไม่เลื่อน scroll ไม่ย้ายโฟกัส ไม่เปลี่ยน anchor/ลำดับส่วน
6. **กลไกภาษาบังคับ:** เดินไล่ `[data-i18n]` ตั้งเนื้อความจากดิกชันนารี §5.3 · `[data-i18n-aria-label]` ตั้ง `aria-label` · `<title>`/`<meta name="description">` จากคีย์ `meta.title`/`meta.description` · ห้ามไล่แก้ DOM ด้วย selector เนื้อความเฉพาะทาง (ตกหล่นและตรวจซ้ำไม่ได้)
7. **ข้อความปุ่มคัดลอกตามภาษาปัจจุบัน:** ประกาศ `copy.done`/`copy.fallback` อ่านจากดิกชันนารีภาษาปัจจุบัน ณ วินาทีที่กด (ข้อความเก่าที่ค้างใน live region ไม่ต้องไล่แก้) — พฤติกรรมคัดลอก/โฟกัสเลือกข้อความเดิมห้ามเปลี่ยน (§7)
8. **วัด `--header-offset`** ตาม §4.3 ใน try ของตัวเอง (วัดไม่ได้ = ใช้ค่า CSS เริ่มต้น)

### 5.3 ดิกชันนารีภาษาและตารางแมปคีย์ (แหล่งความจริง: WEBSITE-COPY-I18N + ป้ายคอนโทรลจาก UX spec)

- ฝังดิกชันนารี 3 ภาษาทุกคีย์จากตารางหลักและ JSON ภาคผนวกของ `WEBSITE-COPY-I18N.md` ไว้ในสคริปต์เดียวกัน — ห้ามแปล/ตัดเงื่อนไขคำอ้างเองโดยเด็ดขาด (นักแปลยืนยันแล้วในเอกสารนั้น)
- คีย์ผสมแท็ก: ค่าที่ในตาราง I18N เขียนด้วย backtick/เครื่องหมาย `**` กลางประโยค ให้แปลงเป็น `<code>`/`<strong>` ตำแหน่งเทียบเท่าและใช้ `innerHTML` เฉพาะคีย์กลุ่มนี้ (ค่าทั้งหมดเป็นสตริงนิ่งของเว็บเอง ไม่มีข้อมูลผู้ใช้) — ข้อความใน `<code>` ห้ามแปล (รายการใน I18N §คำที่ห้ามแปล)
- **ตารางแมปคีย์คอนโทรลที่ล็อกในสเปกนี้** (ชื่อคีย์ที่ frontend ใช้จริงใน `data-i18n` คือชื่อฝั่งซ้าย; ค่าล็อกตาม UX §2.4/§3.4 ซึ่งตรงกับค่าชั่วคราวใน I18N):

| คีย์ที่ใช้จริง (UX) | คีย์คู่ใน I18N | ไทย (เห็น/ประกาศ) | English | 中文 | หมายเหตุ |
|:--|:--|:--|:--|:--|:--|
| `controls.themeGroup` | `controls.theme.label` | ธีม | Theme | 主题 | aria-label กลุ่มธีม |
| `controls.themeLight` | `controls.theme.light` | สว่าง | Light | 浅色 | ป้ายปุ่ม (สั้นโดยเจตนา) |
| `controls.themeDark` | `controls.theme.dark` | มืด | Dark | 深色 | ป้ายปุ่ม |
| `controls.themeAnnouncedLight` | — (เพิ่มใหม่ตาม UX §2.4) | โหมดสว่าง | Light mode | 浅色模式 | ประกาศ SR หลังสลับธีม |
| `controls.themeAnnouncedDark` | — (เพิ่มใหม่ตาม UX §2.4) | โหมดมืด | Dark mode | 深色模式 | ประกาศ SR หลังสลับธีม |
| `controls.langGroup` | `controls.language.label` | ภาษา | Language | 语言 | aria-label กลุ่มภาษา |
| `controls.langTh` | `controls.language.th` | ไทย | ไทย | ไทย | **ป้ายที่เห็นคง endonym ไทยทุกภาษา** (ไม่ใช้ค่าอธิบายใน I18N) |
| `controls.langEn` | `controls.language.en` | EN | EN | EN | คง `EN` ทุกภาษา |
| `controls.langZh` | `controls.language.zh` | 中文 | 中文 | 中文 | คง `中文` ทุกภาษา |
| `controls.langAnnouncedTh` | — (เพิ่มใหม่ตาม UX §3.4) | ภาษาไทย | ไทย | ไทย | ประกาศในภาษาใหม่เมื่อเลือกไทย (ทุกช่องประกาศเป็น ไทย) |
| `controls.langAnnouncedEn` | — (เพิ่มใหม่ตาม UX §3.4) | English | English | English | ประกาศเมื่อเลือก EN |
| `controls.langAnnouncedZh` | — (เพิ่มใหม่ตาม UX §3.4) | 中文 | 中文 | 中文 | ประกาศเมื่อเลือก ZH |

- คีย์ provisional ของ I18N ที่**ไม่ใช้**ใน v3: `controls.theme.auto` (ไม่มีตัวเลือก "ตามระบบ" ใน segmented — มีเพียง สว่าง|มืด), `controls.theme.aria`, `controls.language.aria` (ใช้คีย์กลุ่มข้างบนแทน) — ห้ามใส่ปุ่ม/ป้ายเพิ่มจากคีย์เหล่านี้
- **ฉบับสั้นที่ล็อกใช้แทนค่าเต็ม** (จากตาราง "คีย์เสี่ยงปุ่มล้น" ของ I18N เอง — ใช้เป็นค่าเริ่มต้น ไม่ใช่ดุลยพินิจรอบสร้าง): `nav.who` EN = `Who` (ZH คง `适用人群`) · `nav.status` EN = `Status`, ZH = `状态` — ใช้คีย์เดียวกันทั้ง nav บนและ footer จึงไม่มีข้อความขัดกัน · คีย์อื่นทุกตัวยึดค่าตารางหลัก (รวม `hero.cta.statusLink` EN เต็มประโยคที่ห่อหลายบรรทัดได้ใน Hero)
- `#i18n-status` live region เพิ่มท้าย `<body>` ตัวเดียว: `<span class="sr-only" id="i18n-status" aria-live="polite"></span>` · ประกาศด้วยวิธีล้างค่า → ตั้งใหม่หลังหน่วง 50ms แบบเดียวกับ `announce()` ของปุ่มคัดลอกเดิม · ห้าม `assertive`

### 5.4 เมื่อไม่มี JavaScript / ที่เก็บใช้ไม่ได้

1. ไม่มี JS: คอนโทรลซ่อนโดยปริยาย (`.site-controls{display:none}` และแสดงเฉพาะ `html.js`) · หน้าเป็นไทยตาม markup ตั้งต้น · ธีมเป็นสว่าง (ค่า `:root` เริ่มต้น) — ยอมรับตามสเปก UX §3.8 ห้ามมีปุ่มที่กดแล้วไม่ทำงานให้เห็น
2. `localStorage` ใช้ไม่ได้: ทุกการอ่าน/เขียนอยู่ใน try/catch แยกส่วน → ทำงานด้วยค่าเริ่มต้นในรอบหน้านั้น (ธีมตามระบบ, ภาษาไทย) สลับได้ภายในรอบ ไม่มี error ใน console จากงานธีม/ภาษา


## 6. ตาราง contrast v3 (คำนวณเองครบทุกคู่ใช้งานจริง — A11y คำนวณซ้ำจาก computed จริง)

วิธี: สูตร WCAG relative luminance มาตรฐาน รอบนี้คำนวณจากค่า §1.2 ทุกคู่ (ค่าคู่หลักตรงกับ `COLOR-DIRECTION-V3.md §4` ที่ตรวจ sha แล้ว) + คู่ segmented/ปุ่มที่เพิ่มใน v3 คำนวณด้วยสูตรเดียวกัน · เกณฑ์: ข้อความปกติ ≥4.5:1 · ข้อความใหญ่ ≥3:1 · non-text/focus ≥3:1 · **คู่ต่ำสุดของชุด = 5.35:1 (`--axis-warn-text` บน tint) ผ่านเกณฑ์ข้อความปกติ**

| คู่ใช้งาน | สว่าง | มืด | ผล |
|:--|:--|:--|:--|
| `--axis-text` บน page/panel/soft/panel-2 | 19.22 / 19.22 / 17.87 / 16.46 | 18.92 / 17.34 / 18.15 / 15.60 | ✅ |
| `--axis-text-muted` บน page/panel/soft/panel-2 (lead/nav/caption/footer/ badge) | 6.76 / 6.76 / 6.29 / 5.79 | 9.08 / 8.32 / 8.71 / 7.49 | ✅ |
| `--axis-blue-primary` บน page/panel/soft/panel-2 (ลิงก์ทุกชนิด/eyebrow/ตัวเลขการ์ด/`code-prompt`) | 7.50 / 7.50 / 6.98 / 6.43 | 8.73 / 8.00 / 8.37 / 7.19 | ✅ |
| `--axis-blue-primary` บน `--axis-blue-tint` (ตัวเลขบนเม็ด) | 6.42 | 6.45 | ✅ |
| `--axis-text-muted` / `--axis-text` บน tint | 5.78 / 16.44 | 6.71 / 13.98 | ✅ |
| ปุ่มหลักปกติ: on-primary บน primary | 7.50 | 7.97 | ✅ |
| ปุ่มหลัก hover: on-primary บน primary-hover | 10.16 | 9.70 | ✅ |
| ปุ่มหลัก active: on-primary บน primary-active | 13.04 | 11.54 | ✅ |
| ปุ่มหลัก disabled: muted บน panel-2 (คงพฤติกรรมเดิม) | 5.79 | 7.49 | ✅ (disabled ได้รับยกเว้น แต่ผ่านอยู่ดี) |
| ปุ่มรอง: primary บนโปร่ง(page) + hover บน surface-hover (text บน panel-2) | 7.50 / hover text 16.46 | 8.73 / hover text 15.60 | ✅ |
| **Segmented ไม่ถูกเลือก:** muted บน panel (พื้น track) | 6.76 | 8.32 | ✅ |
| **Segmented ไม่เลือก+hover:** text บน surface-hover | 16.46 | 15.60 | ✅ |
| **Segmented ถูกเลือก:** surface-page บน text (พื้นตัวที่เลือก) | 19.22 | 18.92 | ✅ |
| ขอบ track/boundary: `--axis-border-strong` บน page | 6.76 | 9.08 | ✅ non-text |
| Focus outline: `--axis-blue-primary` บน page / panel-2 | 7.50 / 6.43 | 8.73 / 7.19 | ✅ non-text |
| ลิงก์เนื้อความ primary บน page/panel/soft + เส้นใต้ถาวร | 7.50 / 7.50 / 6.98 | 8.73 / 8.00 / 8.37 | ✅ |
| `--axis-ok-text` บน page/panel/soft/panel-2/tint | 6.53 / 6.53 / 6.08 / 5.60 / 5.59 | 9.10 / 8.34 / 8.73 / 7.51 / — | ✅ |
| `--axis-warn-text` บน page/panel/soft/panel-2/tint | 6.26 / 6.26 / 5.82 / 5.36 / **5.35** | 10.62 / 9.73 / 10.18 / 8.76 / — | ✅ **ต่ำสุดของชุด** |
| `--axis-danger-text` บน page/panel/soft/panel-2/tint | 6.57 / 6.57 / 6.11 / 5.63 / 5.62 | 7.64 / 7.00 / 7.32 / 6.30 / — | ✅ |
| brand-mark/skip: on-primary บน primary | 7.50 | 7.97 | ✅ |
| คำยักษ์ AXIS ตกแต่ง (aria-hidden) primary บน page | 7.50 | 8.73 | ✅ เกินเกณฑ์ปกติ ไม่พึ่งข้อยกเว้น |
| **Stage:** text บน stage-bg (คงที่) | 18.92 | 18.92 | ✅ |
| **Stage:** muted บน stage-bg / code บน stage-bg | 9.08 / 18.92 | 9.08 / 18.92 | ✅ |
| **Stage:** accent บน stage-bg (ลูกศรตกแต่ง วัดเผื่อ) | 8.73 | 8.73 | ✅ |
| **Stage:** accent-ink บน stage-accent (ตัวเลขวงขั้น) | 7.97 | 7.97 | ✅ |

**คู่ที่ห้ามใช้:** `--axis-text-faint` เป็นข้อความที่มีความหมาย (สว่างบน page 4.05:1 ตกเกณฑ์) · `--axis-line*` เป็นข้อความ/ขอบสื่อกด · `--axis-blue-primary` โหมดสว่างบน Stage/พื้นมืด · ข้อความขาวบน tint · accent โหมดสว่างเป็นพื้นปุ่มในโหมดมืด (ต้องใช้ค่าตามธีมใน §1.2 เสมอ ห้าม hardcode ข้ามธีม)

**หมายเหตุผูกปุ่มหลักเข้ากับ token ใหม่ (ใช้ประกอบตารางข้างบน และอ้างจาก §8.2):**

`.btn-primary` คงโครง/ขนาด/สถานะเดิมทุกตัว เปลี่ยนเฉพาะที่มาของสี:
- `:hover` และ `:focus-visible` เดิมใช้ม่าน `color-mix` ทับพื้น — **แทนด้วย** `background: var(--axis-blue-primary-hover)` (focus-visible คง outline เดิม + พื้น hover ใหม่) · `:active` ใช้ `background: var(--axis-blue-primary-active)` · `:disabled` คงเดิม (panel-2/line/muted)
- `.brand-mark`, `.skip-link`, focus กลาง (`a/button/summary:focus-visible` + `.codeblock pre:focus-visible`) ไม่ต้องแก้ selector เลย (อ้าง alias `--accent`/`--accent-ink` ที่ชี้ชุด v3 แล้ว)
- `.copy-button`/`.nav-menu-button` ขอบเปลี่ยนจาก `--muted` เป็น `--axis-border-strong` (ค่าเท่ากันเป๊ะทั้งสองธีมตามตารางแมป — เป็นการเปลี่ยนชื่ออ้างอิง ไม่ใช่เปลี่ยนสี)

---

## 7. พฤติกรรมห้ามถดถอย (คงจาก v2/WAVE3 — ตกข้อใดข้อหนึ่งรอบสร้างไม่ผ่าน)

1. เมนูมือถือ ≤900px: `aria-expanded`/`aria-controls`/`hidden`/`inert`/Escape คืนโฟกัส — logic เดิม (`index.html:334-380`) ห้ามแก้พฤติกรรม ต่อยอด JS ใหม่ได้เฉพาะชั้นนอกของ try แยกส่วน
2. คลิกเมนูลิงก์บนมือถือต้องโฟกัสปลายทางก่อนปิดแผง (กันโฟกัสหล่น body) — คงเดิมเป๊ะ
3. ปุ่มคัดลอก 3 บล็อก + `aria-live` + timeout/fallback เดิม — เปลี่ยนได้เฉพาะข้อความประกาศให้อ่านจากดิกชันนารีภาษาปัจจุบัน (§5.2 ข้อ 7)
4. เส้นใต้ลิงก์ถาวรทุกชนิด ทุกสถานะ; focus-visible outline 2px offset 2px ทุก interactive; skip link เป็น Tab แรก
5. ทุก element โต้ตอบได้ ≥44px (รวมปุ่มคอนโทรลใหม่ §3.2)
6. Draft markers ครบเท่าเดิมทุกจุด (banner/meta/title/badge/pill/footer caption) — ข้อความเปลี่ยนตามภาษาผ่านคีย์เท่านั้น ห้ามลบทิ้ง
7. Stage Panel: markup/ข้อความไทยตั้งต้นเดิมเป๊ะ (ผูกคีย์ภาษาเท่านั้น) ไม่มี interactive/ตัวเลขผลลัพธ์/claim ใหม่ — ตรวจข้อความ/Stage เป็นรอบของ Legal ขนานกับรอบสร้าง
8. Motion เดิม: transition เปลี่ยนสี/พื้น/ขอบ 0.15s เท่านั้น ไม่มี animation ใหม่; `prefers-reduced-motion` คงเดิมตรงตัว
9. ไม่มี asset ภายนอก/ฟอนต์เว็บ/framework/build step ใหม่ (ดิกชันนารีภาษาฝังในสคริปต์เดิมของไฟล์เดียวกัน)

---

## 8. รายการ HTML/CSS ที่อนุญาตให้แก้ — รายการปิด (รอบสร้างจริง)

### 8.1 `website/index.html` — อนุญาตเฉพาะ 6 ข้อ

1. **Head init script** ตาม §5.1 วางก่อน stylesheet (ลบการเติมคลาส `js` ที่ท้าย body เดิมออก ให้เหลือจุดเดียวใน head script)
2. **`.site-controls` markup** ตาม §3.3 ตรงตัว เป็นพี่น้องถัดจาก `</nav>` ใน `.header-inner`
3. **`data-i18n` / `data-i18n-aria-label`** บนทุก element ที่มีข้อความ/aria-label ไทยตามบัญชีคีย์ใน I18N (ตารางหลักทุกคีย์ที่มองเห็น + aria) — ข้อความตั้งต้นใน markup คงเป็นไทยเดิมเป๊ะทุกตัวอักษร (เฉพาะสถานะ no-JS) · ห้ามเปลี่ยนข้อความ/ลำดับส่วน/`id`/`href`/โครงสร้างอื่น
4. **`<span class="sr-only" id="i18n-status" aria-live="polite"></span>`** ต่อท้าย `<body>` ก่อนสคริปต์หลัก
5. **ขยายสคริปต์หลักท้าย body** ตาม §5.2 (งานธีม/ภาษา/ประกาศ/วัด offset) โดยคง logic เมนู/คัดลอกเดิมไว้ — เปลี่ยนเฉพาะ: ข้อความประกาศคัดลอกอ่านจากดิกชันนารีภาษาปัจจุบัน และการเรียกวัด `--header-offset` หลัง `syncNav`/toggle
6. **`.header-inner`/`.site-nav` ไม่แก้ markup** (แก้เฉพาะ CSS §3.4/§4) — ถ้าต้องแก้เกิน 6 ข้อนี้ ให้หยุดและเสนอแยก

### 8.2 `website/styles.css` — อนุญาตเฉพาะรายการนี้

1. แทนบล็อก token `:3-65` ด้วย §1.2 ทั้งก้อน (รวม alias + ลบ `--accent-2`) · ลบ media dark ทั้งสองบล็อก แทนด้วย `:root[data-theme="dark"] .codeblock` (§2 ข้อ 1)
2. `section { scroll-margin-top: var(--header-offset) }` + ค่าเริ่มต้นตามช่วงจอ §4.2
3. เพิ่มกฎ `.site-controls`/`.segmented` ตาม §3.3/§3.4 (รวมกฎห่อแถวตามช่วงจอและ `html.js`)
4. `.btn-primary:hover/:focus-visible/:active` เปลี่ยนที่มาพื้นเป็น token hover/active (§6 หมายเหตุท้ายตาราง) · `.copy-button`/`.nav-menu-button` เปลี่ยนขอบเป็น `var(--axis-border-strong)`
5. นอกเหนือจากนี้ selector/ค่าเดิมทุกตัวคงค่าเดิม (Stage/type/spacing/radius/motion/media 900·720 ที่ไม่เกี่ยวกับ header คงเดิม)

### 8.3 ห้ามแตะโดยเด็ดขาด

ข้อความเนื้อความเดิมทุกตัวนอกเหนือการผูกคีย์ภาษา · `id`/ลำดับส่วน/`href` · logic เมนู/คัดลอกเดิมนอกเหนือ §8.1 ข้อ 5 · Draft markers · Stage markup/ข้อความไทยตั้งต้น · H1 และ `lang="en"` ของมัน · ข้อความใน `<pre>`/คำสั่ง/พาธทุกตัว

### 8.4 asset

ห้ามเพิ่ม `<img>`/`<svg>`/ไอคอน/ไฟล์ฟอนต์/asset ใด ๆ ภายในหรือภายนอก `website/` และห้ามเพิ่มข้อความใดนอกเหนือ markup §3.3 + คีย์ I18N (ข้อความประกาศใหม่ 5 คีย์ใน §5.3 รวมอยู่ในบัญชีนี้) — favicon data-URI เดิมคงไว้ตาม §10

---

## 9. เช็กลิสต์ยอมรับ v3 (QA/A11y/Legal ตัดสินได้ทันที — ตกข้อหนึ่งข้อใด = ไม่ผ่านทั้งรอบ)

วิธีตรวจพื้นฐานทุกข้อ: เบราว์เซอร์จริงที่ **1280 / 1024 / 768 / 360 / 320px** × ธีม 2 × ภาษา 3 (1024 คือตัวแทนช่วง 901–1150) + คีย์บอร์ดล้วน + screen reader หนึ่งตัว + ล้างที่เก็บค่าเริ่มทุกแขนงที่ระบุ — ข้อใดไม่มีภาพ/ผลรันประกอบถือว่าไม่ผ่าน

| # | เกณฑ์ | วิธีตรวจที่ทำซ้ำได้ | ผ่านเมื่อ |
|:--|:--|:--|:--|
| 1 | Token v3 ตรง §1.2 | emulation light/dark อ่าน `:root` computed ทั้งชุด `--axis-*` + alias · `grep -nE "6a55d6\|a78bfa\|7c6cf0\|1d1145" website/styles.css` = ว่าง (index grep ยกเว้นบรรทัด favicon `:9`) | ทุกค่าตรงตาราง §1.3 · `--accent-2` ไม่มีในไฟล์ · media `prefers-color-scheme` เหลือ 0 บล็อก |
| 2 | ธีมเริ่มต้น+จำค่า | ล้าง `axis.theme.v1` จำลอง OS มืด/สว่างสลับกัน · เลือกธีมเองแล้วรีโหลด/เปิดใหม่โดย OS อยู่ฝั่งตรงข้าม | ครั้งแรกตามระบบทั้งสองฝั่ง · หลังเลือกเองค่าที่จำชนะระบบและคงอยู่ · สลับธีมไม่ reload ไม่เลื่อน scroll โฟกัสอยู่ปุ่มที่กด |
| 3 | ไม่มีกระพริบผิดธีม/ภาษาตอนโหลด | รีโหลด 5 ครั้งแบบค่าที่จำตรงข้าม OS และภาษาที่จำไม่ใช่ไทย (บันทึกเฟรมแรก/วิดีโอ) | ทุกครั้งวาดธีมที่จำตั้งแต่เฟรมแรก ไม่เห็นเฟรมผิดธีม/ไทยแวบเกินหนึ่งเฟรมปกติ |
| 4 | ภาษาครบทุกคีย์ ไม่มีไทยตกค้าง | สลับครบ 3 ภาษา ไล่ทุก section + header/footer/stage/banner/meta/aria ทุกตัว (ค้นข้อความไทยในหน้า) | ข้อความที่มองเห็น+aria เปลี่ยนครบตาม I18N · ไทยตกค้างเหลือเฉพาะรายการยกเว้น §9 หมายเหตุ ก. |
| 5 | `lang`/title/meta ถูกต้อง | ตรวจ `document.documentElement.lang`, แถบ tab, View Source หลังสลับครบ 3 ภาษา | `th`/`en`/`zh-Hans` ตรงภาษาปัจจุบัน · title/meta ตรงคีย์ `meta.*` |
| 6 | คอนโทรล APG | Tab walk จากบนสุด · ลูกศร 4 ทิศ + Space ในทั้งสอง radiogroup · อ่านด้วย SR | Tab หยุดกลุ่มละครั้งที่ตัวเลือก · ลูกศรย้าย+เลือกทันที `aria-checked` ตรงภาพ · SR ได้ยินประกาศเปลี่ยนธีม/ภาษาในภาษาปัจจุบัน/ภาษาใหม่ตามลำดับ |
| 7 | ขนาดแตะ/เลย์เอาต์คอนโทรล | วัด bounding box ทุกปุ่มคอนโทรลที่ 1280/1024/768/360/320 × 3 ภาษา · `scrollWidth<=innerWidth` | ทุกปุ่ม ≥44px สูง และไม่มีปุ่มต่ำกว่า 52px กว้าง · ไม่มี horizontal scroll ทุกขนาด/ภาษา (EN คือเคสยาวสุด) |
| 8 | ตำแหน่งคอนโทรลตามช่วงจอ | ภาพหน้าจอ 1280/1024/768/360/320 ทั้งสองธีม | >1150 แถวเดียวขวาสุด · 901–1150 แถวสองเต็มกว้าง · ≤900 เห็นตลอดนอกแผงเมนู · ≤720 สองกลุ่มสองแถว — ตรง §3.4 เป๊ะ |
| 9 | `--header-offset` วัดจริง | อ่าน `scrollMarginTop` computed ของทุก `section` เทียบ `.site-header.offsetHeight + 16` หลัง init/สลับภาษา/resize ที่ทุกขนาดจอ · คลิก anchor `#what`…`#faq` ครบ | ค่าเท่ากันเป๊ะทุกจุดเวลา · anchor ทุกจุดไม่ถูก header บัง (รวมโหมดมือถือเมนูปิดหลังคลิก) |
| 10 | ไม่มี JS / ที่เก็บใช้ไม่ได้ | ปิด JS เปิดหน้า · เปิดโหมดส่วนตัว/บล็อก localStorage แล้วสลับธีม/ภาษาในรอบนั้น | ไม่มี JS: ไม่มีคอนโทรล หน้าไทยใช้ได้ เมนู/คัดลอกเดิมทำงาน · ที่เก็บพัง: ไม่มี error โชว์ สลับได้ในรอบ ใช้ค่าเริ่มต้นถูกส่วน |
| 11 | Contrast ทุกคู่ §6 | A11y คำนวณซ้ำจาก computed จริงทุกคู่ในตาราง §6 (รวม segmented 4 คู่ + ปุ่ม 3 สถานะ + Stage 5 คู่) | ทุกคู่ข้อความปกติ ≥4.5:1 (ต่ำสุด warn บน tint 5.35±ค่าตรวจซ้ำ) · focus/border ≥3:1 · ไม่มีข้อความ `--faint` ที่มีความหมาย |
| 12 | Regression พฤติกรรมเดิม | เมนูมือถือเปิด/ปิด/Escape/Enter→โฟกัสปลายทาง · คัดลอก 3 บล็อกใน 3 ภาษา (live ประกาศภาษาปัจจุบัน) · FAQ details · เส้นใต้ลิงก์ · skip link Tab แรก | ผ่านเท่า WAVE3 ทุกข้อในทุกภาษาหลัก (อย่างน้อย EN ที่ 360px) |
| 13 | ข้อความ/Stage (Legal) | เทียบข้อความ Stage 3 ภาษากับ I18N ทีละคีย์ (รวม figcaption ทุกภาษาว่าไม่ใช่หน้าจอจริง/ผลรันจริง) · ตรวจไม่มี claim/ตัวเลขผลลัพธ์ใหม่ในแผง · grep สีต้องห้าม §1.5 ข้อ 3 | Stage markup ไม่มี interactive/`<a>`/`<button>` · ไม่มีถ้อยคำเกิน I18N/COPY · สีต้องห้าม = 0 (ยกเว้น favicon) |
| 14 | โครงสร้างที่อนุญาตเท่านั้น | `diff` เทียบชุดเดิมตาม §8 · Draft markers ครบ · `<pre>`/คำสั่ง/พาธ/H1 เท่าเดิมทุกภาษา | ไม่มี diff นอกบัญชี §8 · แท็ก `<code>`/`<strong>` ในประโยคผสมยังครบและเนื้อใน `<code>` ไม่ถูกแปล |

**หมายเหตุ ก. รายการยกเว้นไทยตกค้าง (อนุญาตให้เห็นในโหมด EN/ZH):** คำสั่ง/ตัวอย่างโค้ดและค่าตัวอย่างใน `<pre>` ทั้งก้อน (รวมค่าตัวอย่างไทยใน `solocorp draft --title …` ในฐานะ literal ที่ผู้ใช้คัดลอก) · พาธ/ชื่อไฟล์ทุกตัว · ตัวเลขและรหัส (`127.0.0.1`, `Python 3.10+`, `0600`, `exit 1`, `SHA-256`, `/chat/completions`) · `human_review_required: true`, `unknown` · ชื่อเฉพาะ (`AXIS`, `Central Bus`, `Content Creator`, `Modules`, `Settings`, `MCP hub`, `maxplus.ai`, `deepseek-v4-flash`) · H1 อังกฤษคงรูป · ป้าย endonym `ไทย`/`EN`/`中文` ของกลุ่มภาษา · คำว่า `Draft` ใน `meta.title`/banner ตามค่าคีย์ I18N

**หมายเหตุ ข. ไม่ผ่านโดยอัตโนมัติถ้า:** พบเฟรมผิดธีมตอนโหลด · พบไทยตกค้างนอกหมายเหตุ ก. · ค่าไม่จำหลังรีโหลดโดยที่เก็บใช้ได้ · ปุ่มใดต่ำกว่า 44px หรือล้นจอที่ 320px · anchor ถูก header บัง · พฤติกรรมเดิมถดถอยข้อใดข้อหนึ่ง

---

## 10. จุดที่จงใจเปิดไว้ (นอกนั้นไม่มีดุลยพินิจ)

| # | จุดเปิด | ขอบเขต |
|:--|:--|:--|
| 1 | favicon/brand-mark โลโก้รอบเปลี่ยนสีหลัก | คง favicon data-URI เดิม (`#6A55D6`) ไว้ก่อนในรอบสร้างนี้ (brand-mark ในหน้าเปลี่ยนตาม token อัตโนมัติ) — รอบ asset แยกต้องตัดสินก่อนแตะบรรทัด favicon |
| 2 | ข้อความประกาศ 5 คีย์เพิ่มใหม่ (§5.3) | ค่าล็อกตาม UX spec แล้ว — นักแปลยืนยันสำนวนไม่ได้เปลี่ยนความหมายก่อนสร้างจริง ถ้าแก้สำนวนให้แก้ที่เอกสาร I18N/UX ต้นทางก่อน ไม่แก้ในโค้ดลอย ๆ |
| 3 | ปลายทางลิงก์เอกสาร/CTA หลัก | คงเดิมจาก v1/v2: path สัมพัทธ์ภายใน repo สำหรับ local preview หรือ URL จริงที่ตรวจได้ — ห้ามเดาโดเมนใหม่ |

นอกเหนือสามจุดนี้ frontend ไม่มีดุลยพินิจเรื่องสี/ขนาด/ระยะ/ตำแหน่ง/ข้อความ/พฤติกรรม — จุดใดที่สเปกนี้ไม่มีคำตอบ ให้หยุดและรายงาน CEO พร้อมหลักฐานแทนการเดาค่าเอง

---

**ประโยคยืนยันบังคับ (REFERENCE-IP-GUARDRAIL §4.2 — วางท้ายเอกสารนี้ ไม่ใช่บนหน้าเว็บ):**

> งานออกแบบนี้สร้างใหม่โดย AXIS จากหลักการเชิงนามธรรมที่สังเกตจากเว็บอ้างอิงที่เปิดเผยสาธารณะ ไม่ได้คัดลอกโค้ด ข้อความ รูปภาพ ไอคอน โลโก้ มาสคอต ไฟล์ฟอนต์ หรือ asset ใดจากเว็บอ้างอิง และไม่ได้ใช้ชื่อเว็บอ้างอิงบนหน้าเว็บจริง

---

> *UI Designer (`@nak-aukbaep-ui`) · 2026-12-11 · อ้างอิง: `COLOR-DIRECTION-V3.md` + `UX-THEME-LANGUAGE-SPEC.md` + `WEBSITE-COPY-I18N.md` + `WEBSITE-UI-SPEC-V2.md` + `website/index.html`/`styles.css` (อ่านอย่างเดียวรอบนี้) + ผล WAVE3-QA-REVERIFY/A11Y-REVERIFY — ผู้ตรวจรอบนี้: CEO (สเปก) → `@legal-tulya` (เฉพาะข้อความ/Stage) → frontend สร้างตาม §8 → `@qa` + `@accessibility-auditor` + Legal ตรวจหน้าเว็บจริงด้วย §9*

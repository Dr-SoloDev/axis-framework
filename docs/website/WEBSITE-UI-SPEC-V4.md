# AXIS Website — UI Spec v4 (ย้ายคอนโทรล: ธีมไป Hero, ภาษาไป Footer)

> **สถานะ:** สเปกเฉพาะส่วนต่างจาก v3 สำหรับรอบสร้าง v4 — frontend อ่านคู่กับ `WEBSITE-UI-SPEC-V3.md` ฉบับเต็ม · **เจ้าของงาน:** `@nak-aukbaep-ui` · **ผู้ตรวจ:** CEO → frontend สร้าง → `@qa` + `@accessibility-auditor` + `@legal-tulya` ตรวจหน้า v4 จริง
> **วันที่:** 2026-12-11 · **งบ:** 0 บาท · **ขอบเขตงานสเปกนี้:** เขียนเฉพาะเอกสารนี้ — ห้ามแก้ `website/index.html` / `website/styles.css` ในรอบนี้ (และห้ามแตะเซิร์ฟเวอร์พอร์ต 8000 ซึ่งเป็น preview ของ Owner)
> **ที่มา:** Owner รีวิวหน้า v3 จริงแล้วสั่งย้ายตำแหน่งทั้งสองตัว — ธีมเป็นไอคอนเดี่ยวข้างปุ่มหลักใน Hero, ภาษาลงไปท้ายเว็บที่ Footer ใต้บรรทัด Draft · เอกสารนี้ล็อกเฉพาะการย้ายตำแหน่งและผลข้างเคียง (ขนาด/พฤติกรรม/offset) โดยไม่เปลี่ยนดีไซน์อื่นที่ผ่านตรวจแล้ว

---

## 0. ไฟล์ต้นทางที่ตรวจ sha256 แล้ว

| ไฟล์ | sha256 จริงรอบนี้ | บรรทัด | สถานะ |
|:--|:--|:--|:--|
| `docs/website/WEBSITE-UI-SPEC-V3.md` | `357dd1c8f5e072b126deccea15f68944c36c7208e8083a451c5fadc32e2cb3a4` | 482 | สเปกแม่บท — ส่วนที่ v4 ไม่ระบุให้เปลี่ยนให้ยึด v3 ต่อ (§1) |
| `docs/website/UX-THEME-LANGUAGE-SPEC.md` | `c1ec92ecbfed1c85667851c08e8cb84520d1378f5b487c265b75d15e69176a81` | 275 | พฤติกรรมเดิมที่ยังใช้: roving tabindex, จำค่า, ประกาศ SR (§4) |
| `docs/website/WEBSITE-COPY-I18N.md` | `abf6477ee3aa7f3018e7cd3de9b8a9593fdc36aefae667b1249dd7f1475d2c3b` | 573 | ข้อความ 3 ภาษา — **คีย์ `controls.themeToggleToDark`/`controls.themeToggleToLight` ยังไม่มีในไฟล์รอบนี้ (นักแปลกำลังเติม)** สเปกนี้อ้างคีย์เฉย ๆ ห้ามแต่งค่าแปลเอง (§2.3) |
| `website/index.html` | `5a5336c11936dea6f789da3129d1c32775c167897acaddbd49110312ecf73048` | 1037 | หน้า v3 ที่สร้างแล้ว (มี `.site-controls` ใน header `:61-72`, `.hero-cta` `:81-84`, Footer brand col ท้ายไฟล์) — อ่านอย่างเดียวรอบนี้ |
| `website/styles.css` | `3c8d903adf8aa6f3053fadc81cb2cad5d64e03f1bbc8e7866b497f5b4be4c3b8` | 1112 | สไตล์ v3 ปัจจุบัน (`.site-controls`/`.segmented` `:306-338`, `.hero-cta` `:382-388`, media ต่อช่วง `:1002-1071`) |

> หมายเหตุเงื่อนไขเปิดงานสร้าง: ก่อน frontend ลงมือ คีย์ `controls.themeToggleToDark` และ `controls.themeToggleToLight` ต้องมีค่าครบ 3 ภาษาใน `WEBSITE-COPY-I18N.md` แล้ว (ข้อความตั้งต้นไทยใน markup + ค่า EN/ZH ในดิกชันนารีมาจากไฟล์นั้น ไม่ใช่จากสเปกนี้)

---

## 1. ขอบเขต — อะไรของ v3 ยังใช้ตามเดิม ห้ามแตะ

| ส่วนของ v3 | สถานะใน v4 |
|:--|:--|
| Token สีชุด `--axis-*` + alias ทั้งชุด (§1.2/§1.3), กฎห้ามสี/gradient (§1.5) | **ใช้ตามเดิมเป๊ะ** |
| สถาปัตยกรรมธีม `[data-theme]` + head init script + ลำดับธีมเริ่มต้น (ตามระบบก่อนเคยเลือก) + `axis.theme.v1`/`axis.lang.v1` | **ใช้ตามเดิม** (ย้ายเฉพาะจุดกด ไม่เปลี่ยนกลไกจำค่า) |
| ตาราง contrast คู่เดิมทุกคู่ (§6 ของ v3) | **ใช้ตามเดิม** (v4 เพิ่มเฉพาะคู่คอนโทรลย้ายที่ §6 ของเอกสารนี้) |
| Type scale, Stage Panel, spacing/radius, Hero structure อื่น, การ์ด/ขั้น/สถานะ/FAQ/CTA/Footer เนื้อหา | **ใช้ตามเดิมเป๊ะ** |
| พฤติกรรมห้ามถดถอย (§7 ของ v3): เมนูมือถือ, Enter→โฟกัสปลายทาง, Escape, คัดลอก 3 บล็อก, เส้นใต้ลิงก์, focus-visible, Draft markers | **ใช้ตามเดิมเป๊ะทุกข้อ** |
| `.site-controls` ใน header + segmented ธีม 2 ปุ่ม + ค่า `--header-offset` เดิม 73/129/141/195px + กฎห่อ header ของ v3 | **ถูกแทนที่โดยเอกสารนี้** (§2–§4) |
| ป้ายคอนโทรลเดิม `controls.themeLight/themeDark` | **เลิกใช้** (ปุ่มธีมไม่มีป้ายข้อความ) — คีย์กลุ่มภาษาเดิมใช้ต่อ (§3) |

---

## 2. ปุ่มธีมไอคอนเดี่ยวใน Hero

### 2.1 ตำแหน่งและลำดับ (บังคับ)

- วางภายใน `.hero-cta` ทันทีถัดจากปุ่มหลัก ลำดับ: **Primary → ปุ่มธีม → ลิงก์รองเดิม** (DOM order = ทิศ Tab order) · โครง `.hero-cta` ปัจจุบัน (`styles.css:382-388`) เป็น `display:flex; flex-wrap:wrap; justify-content:center; gap:12px` อยู่แล้ว — ปุ่มใหม่เป็น flex item ตัวที่สองโดยไม่ต้องแก้โครง flex
- Markup บังคับ (วางระหว่าง `</a>` ปุ่มหลักกับ `<a class="text-cta">` เดิม):

```html
<button type="button" class="theme-toggle" data-i18n-aria-label="controls.themeToggleToDark" aria-label="<ค่า TH ของ controls.themeToggleToDark จาก I18N>">
  <span class="theme-glyph" aria-hidden="true"></span>
</button>
```

- ค่า `aria-label` ตั้งต้นใน markup เป็นภาษาไทยของ `controls.themeToggleToDark` (เส้นทางเดียวกับข้อความตั้งต้นอื่นทั้งหน้า — รอไฟล์ I18N ฉบับเติมคีย์) · สคริปต์จริงแก้ค่านี้ตามธีม+ภาษาปัจจุบัน (§2.3) · ไม่มี JS = ปุ่มไม่แสดง (§2.4) จึงไม่มีป้ายตายที่กดไม่ได้ให้เห็น

### 2.2 รูปทรง ขนาด และ glyph (ข้อความ Unicode ล้วน)

```css
.theme-toggle {
  display: none;                       /* แสดงเฉพาะเมื่อมี JS (§2.4) */
  flex: 0 0 auto;
  width: 48px; height: 48px; min-width: 48px; min-height: 48px;
  padding: 0;
  align-items: center; justify-content: center;
  border: 1px solid var(--axis-border-strong);
  border-radius: 50%;                  /* วงกลม — ตระกูลเดียวกับ pill ของ v3 */
  background: var(--axis-surface-panel);
  color: var(--axis-text);
  cursor: pointer;
  transition: background-color .15s ease, color .15s ease, border-color .15s ease;
}
html.js .theme-toggle { display: inline-flex; }
.theme-toggle:hover { background: var(--axis-surface-hover); }
.theme-toggle:active { background: var(--axis-surface-panel-2); }
.theme-toggle:focus-visible { outline: 2px solid var(--axis-blue-primary); outline-offset: 2px; }
.theme-glyph { font-size: 20px; line-height: 1; }
.theme-glyph::before { content: "\263E\FE0E"; }                              /* โหมดสว่าง: ☾ จันทร์ (text presentation) */
:root[data-theme="dark"] .theme-glyph::before { content: "\2600\FE0E"; }    /* โหมดมืด: ☀ อาทิตย์ (text presentation) */
```

- ขนาด **48×48px** (≥44px ทุกทิศ, สูงเท่าแถวปุ่ม Hero `min-height:48px` พอดี) · glyph เป็นตัวอักษร Unicode **U+263E ☾ / U+2600 ☀ + U+FE0E (VS15 บังคับ text presentation)** เท่านั้น — ห้าม emoji สี ห้าม `<svg>`/`<img>`/ไอคอนฟอนต์/ไฟล์ภาพใด ๆ · สลับ glyph ด้วย CSS `[data-theme]` ล้วน ไม่ใช้ JS แตะตัวอักษร และไม่พึ่งรูปทรงหมุน/สี
- ความหมายของภาพ: โหมดสว่างเห็นจันทร์ = "กดแล้วไปมืด" · โหมดมืดเห็นอาทิตย์ = "กดแล้วไปสว่าง" (แสดงปลายทาง ไม่ใช่สถานะปัจจุบัน — ตรงกับ `aria-label` §2.3)

### 2.3 `aria-label` ไดนามิก พฤติกรรมกด และประกาศ SR

- `aria-label` สลับตามธีมปัจจุบัน+ภาษาปัจจุบัน: ธีมสว่าง → คีย์ `controls.themeToggleToDark` · ธีมมืด → คีย์ `controls.themeToggleToLight` (ค่าจาก I18N เท่านั้น — สเปกนี้ไม่แต่งค่า) · ตั้งค่าใหม่ทุกครั้งที่: init · สลับธีม · สลับภาษา · ธีมตามระบบเปลี่ยนก่อนเคยเลือก (§4)
- กดปุ่ม (คลิก/Enter/Space): สลับ `data-theme` เป็นฝั่งตรงข้ามทันที → บันทึก `axis.theme.v1` (try/catch เดิม) → อัปเดต `aria-label` เป็นทิศกลับ → ประกาศผ่าน `#i18n-status` ด้วยคีย์ `controls.themeAnnouncedDark`/`controls.themeAnnouncedLight` ตามธีมใหม่ในภาษาปัจจุบัน (วิธีล้าง→ตั้งใหม่ 50ms เดิม) → ไม่ reload ไม่เลื่อน scroll ไม่ย้ายโฟกัส · วัด `--header-offset` ซ้ำไม่ได้จำเป็น (ความสูง header ไม่เปลี่ยนตามธีม) แต่เรียกตัววัดเดิมได้โดยไม่ผิด
- **ตัดสิน `aria-pressed`: ไม่ใช้** — เหตุผล: (1) ชื่อปุ่มของเราบอก "ปลายทางที่จะไป" แบบไดนามิกอยู่แล้ว การใส่ `aria-pressed="true"` ในโหมดมืดจะชนกับชื่อ "สลับเป็นสว่าง" จน SR อ่านขัดกันเอง (pressed อ่านเป็นสถานะเปิดของปุ่มนี้ ไม่ใช่สถานะธีมของหน้า) (2) `aria-pressed` ของ toggle button ต้องคู่กับชื่อคงที่ตามแพทเทิร์น APG ซึ่งขัดกับชื่อไดนามิกที่ล็อกไว้ (3) สถานะธีมจริงสื่อสารได้จากตัวหน้าเอง (สีทั้งหน้าเปลี่ยน) + ข้อความประกาศ SR หลังสลับ — ไม่ต้องการสถานะแฝงบนปุ่ม · ห้ามใส่ `aria-pressed`, `role="radio"`/`radiogroup` ให้ปุ่มนี้โดยเด็ดขาด

### 2.4 ไม่มี JS และ responsive

- ไม่มี JS: `.theme-toggle` ไม่แสดง (กฎ `display:none` + `html.js` ข้างบน) — ไม่มีปุ่มตายใน Hero · glyph เริ่มต้นตาม `:root` สว่างคือจันทร์ (ไม่โผล่ให้เห็นเพราะปุ่มซ่อน)
- **>720px:** อยู่แถวเดียวกับปุ่มหลักเสมอ (`flex-wrap` เดิม) — ถ้าลิงก์รองยาวจนต้องห่อ ปุ่มธีมยังอยู่ข้างปุ่มหลักในแถวแรก (ลำดับ DOM)
- **≤720px (ล็อก):** คงแถวปุ่มหลักเต็มกว้างเดิมเป็นแถวที่ 1 · แถวที่ 2 คือปุ่มธีม (48px) ถัดด้วยลิงก์รองเดิม (`flex:1`) — CSS:
  ```css
  @media (max-width: 720px) {
    .hero-cta .btn-primary { flex: 1 1 100%; }
    .hero-cta .theme-toggle { order: 2; }
    .hero-cta .text-cta { order: 3; flex: 1 1 auto; width: auto; }
  }
  ```
  (กฎเดิมที่ `:1081-1082` ให้ปุ่มหลัก/ปุ่มรอง `width:100%` ในคอลัมน์ — แทนด้วยกฎแถวคู่ข้างบนเฉพาะ `.text-cta` ส่วน `.btn-primary` คงเต็มแถว) · ปุ่มธีมไม่ถูกยืด ไม่บีบต่ำกว่า 48px และไม่ล้นจอที่ 320px

---

## 3. ตัวเปลี่ยนภาษาที่ Footer (คง segmented radiogroup เดิม ย้ายที่ลงล่าง)

### 3.1 ตำแหน่งและ markup (บังคับ)

- วางใน `.footer-brand-col` **ใต้** `<p class="footer-caption">` (บรรทัด Draft — ปัจจุบันอยู่ท้าย brand col ตามลำดับ brand → caption) เป็นลูกตรงของคอลัมน์ ไม่ใช่ลูกของ `<p>` ใด ๆ · ก๊อปโครง radiogroup ภาษาเดิมจาก header ทุกประการ (3 ปุ่ม ไทย|EN|中文 + `lang="th"/"en"/"zh-Hans"` รายปุ่ม + roving tabindex + คีย์เดิม) เปลี่ยนเฉพาะคลาสครอบเป็น `.footer-controls`:

```html
<div class="footer-controls">
  <div class="segmented segmented--footer" role="radiogroup" aria-label="ภาษา" data-i18n-aria-label="controls.langGroup">
    <button type="button" role="radio" aria-checked="true" tabindex="0" lang="th" data-lang-choice="th" data-i18n="controls.langTh">ไทย</button>
    <button type="button" role="radio" aria-checked="false" tabindex="-1" lang="en" data-lang-choice="en" data-i18n="controls.langEn">EN</button>
    <button type="button" role="radio" aria-checked="false" tabindex="-1" lang="zh-Hans" data-lang-choice="zh" data-i18n="controls.langZh">中文</button>
  </div>
</div>
```

### 3.2 ขนาด/ระยะล็อก (เล็กตามคำสั่ง Owner แต่แตะได้มาตรฐานเดิม)

```css
.footer-controls { display: none; margin-top: 16px; }        /* ระยะใต้บรรทัด Draft = 16px ทุกขนาดจอ */
html.js .footer-controls { display: block; }
.segmented--footer button { min-height: 44px; min-width: 48px; padding: 0 10px; font-size: 13px; }
```

- ป้ายกลุ่มใช้คีย์ `controls.langGroup` เดิม (aria-label เปลี่ยนตามภาษาปัจจุบัน) · ปุ่มสูงขั้นต่ำ **44px** เท่าเดิม (ขนาดตัวอักษร 13px/600 ทำให้ดูเล็กโดยไม่ลดเป้าแตะ) · ความกว้างรวมโดยประมาณ 146px (48×3 + ขอบ) วางในคอลัมน์แรกได้ทุกจอรวม 320px · ไม่ยืดปุ่มในจอแคบ (ลบกฎยืดเดิมของ `.site-controls` ที่ ≤720px — §4) · ระยะขอบล่าง: กลุ่มอยู่ภายใน `.footer-brand-col` เหนือเส้นแบ่งคอลัมน์/ข้อความติดต่อตามโครง grid เดิม — ไม่เพิ่ม padding ให้ Footer (คง `padding-block:32px` เดิม)

---

## 4. ถอด `.site-controls` ออกจาก Header + ค่า `--header-offset` ใหม่

### 4.1 โครง header ใหม่ (บังคับ)

`.header-inner` เหลือ: `.brand` → `.site-nav` (ปุ่มเมนูมือถือ + `#site-nav-list`) **เท่านั้น** — ลบ markup `<div class="site-controls">…</div>` ทั้งก้อน (รวม segmented ธีมและภาษาเดิม) · header กลับเป็น**แถวเดียวทุกขนาดจอ**เมื่อเมนูพับ (เมนูเปิดบนมือถือยังขยายแผงใต้ header ตามพฤติกรรมเดิม — นั่นไม่ใช่แถวคอนโทรล)

### 4.2 คำนวณ `--header-offset` ใหม่จากโครงจริง (สูตรเดิม: สูง header จริง + 16px)

ส่วนวัดจาก CSS ปัจจุบัน: `.header-inner` padding-block 5px, gap 12px · brand/nav-link สูง 44px · header `min-height:56px` (border-box) + ขอบล่าง 1px:

| ช่วงจอ | โครงแถว (เมนูพับ) | สูง header คำนวณ | `--header-offset` CSS ตั้งต้นใหม่ |
|:--|:--|:--|:--|
| >900px (รวม 901–1150px เดิม) | แถวเดียว: สูงสุด(brand 44, nav 44) = 44 → `min-height:56px` คุม | **56px** | **72px** |
| ≤900px | brand 44 (แถว 1) + nav พับสูง 0 (แถว 2, ปุ่ม absolute/list hidden): 5+44+12+0+5+1 = **67px** | 67px | **83px** |
| ≤720px | เท่าช่วง ≤900 (badge header ซ่อนไม่ลดสูงแถว) | 67px | **83px** |

CSS ที่ต้องแก้ (แทนค่าเดิม 73/129/141/195 + กฎห่อแถว):

```css
:root { --header-offset: 72px; }                                  /* ค่าเริ่มต้นในบล็อก token (แทน 73px) */
@media (max-width: 900px) { :root { --header-offset: 83px; } }   /* แทน 141px; ลบ override 129px (1150) และ 195px (720) ออก */
```

- **JS วัดจริงยังครอบคลุมและคงไว้:** ฟังก์ชันเดิมที่ตั้ง `--header-offset = header.offsetHeight + 16` จากสคริปต์หลัก (ปัจจุบันที่ท้ายไฟล์) ไม่ต้องเปลี่ยนสูตร — มันวัดค่าจริงหลังลบแถวคอนโทรลออกเองโดยอัตโนมัติทุกกรณีห่อแถวที่เหลือ (เช่น nav-list ห่อสองแถวในจอแคบหรือเมนูเปิด) · ค่า CSS ข้างบนเป็นเพียงค่าตั้งต้นก่อน JS วัด + ค่าเมื่อไม่มี JS

### 4.3 จุดลบ/แก้ใน CSS และ HTML ให้ครบ (รายการปิดของข้อนี้)

| ไฟล์ | จุดที่แก้ |
|:--|:--|
| `index.html` | ลบ `<div class="site-controls">` ทั้งก้อนใน header · คง `<nav>`/brand/ปุ่มเมนูทุกตัวอักษรเดิม |
| `styles.css` | ลบกฎ `.site-controls` (display/gap), `html.js .site-controls`, `@media1150 .site-controls{order}`, `@media720 .site-controls{flex-wrap}` และกฎยืด `.site-controls .segmented/button` ที่ ≤720px · แก้ค่า `--header-offset` ตาม §4.2 · คงกฎ `.segmented` base ไว้ใช้กับ Footer (§3) |
| `index.html` (JS) | ถอด handler กลุ่มธีมแบบ radiogroup (`data-theme-choice`) ออก แทนด้วย handler ปุ่มเดี่ยว §2.3 · handler ภาษา (`data-lang-choice`) คง logic เดิมทุกบรรทัด (ปุ่มย้ายที่แต่ attribute เดิม — ตัวเลือก DOM เป็น document-wide อยู่แล้ว) |

---

## 5. รายการแก้ที่อนุญาต — รายการปิด (รอบสร้าง v4)

### 5.1 HTML (`website/index.html`) — อนุญาตเฉพาะ 5 ข้อ

1. ลบ markup `.site-controls` ใน header ทั้งก้อน (§4.3)
2. เพิ่มปุ่มธีมใน `.hero-cta` ตาม §2.1 ตรงตัว (ระหว่างปุ่มหลักกับปุ่มรอง)
3. เพิ่มกลุ่มภาษาใน `.footer-brand-col` ใต้ `.footer-caption` ตาม §3.1 ตรงตัว
4. ผูก `data-i18n-aria-label` ปุ่มธีมกับคีย์ `controls.themeToggleToDark` (ค่าตั้งต้น) ตาม §2.1 — คีย์กลุ่มภาษาและป้ายภาษาใช้ attribute เดิมที่ก๊อปมาตรงตัว ไม่เพิ่มคีย์ใหม่นอกเหนือสองคีย์ธีม-toggle
5. สคริปต์หลัก: แทน handler ธีม radiogroup ด้วย handler ปุ่มเดี่ยว §2.3 + ตั้ง `aria-label` ปุ่มธีมตอน init/สลับธีม/สลับภาษา (§4.3) · ข้อความประกาศธีมใช้คีย์ `controls.themeAnnounced*` เดิม

### 5.2 CSS (`website/styles.css`) — อนุญาตเฉพาะ

1. เพิ่มกฎ `.theme-toggle`/`.theme-glyph` ตาม §2.2 + กฎแถว ≤720px ใน §2.4
2. เพิ่มกฎ `.footer-controls`/`.segmented--footer` ตาม §3.2
3. ลบ/แก้กฎ header ตาม §4.3 และค่า `--header-offset` ตาม §4.2
4. นอกเหนือจากนี้ selector/ค่าเดิมทุกตัวคงเดิมเป๊ะ (รวมกฎ `.segmented` base ที่ย้ายไปใช้ใน Footer)

### 5.3 JS — สัญญา (ไม่เขียนโค้ดแทน)

handler ปุ่มธีมเดี่ยว: คลิก/Enter/Space → สลับ `data-theme` → เซฟ `axis.theme.v1` → อัปเดต `aria-label` (ทิศกลับตามธีมใหม่+ภาษาปัจจุบัน) → ประกาศ `#i18n-status` → โฟกัสไม่ย้าย · ธีมตามระบบก่อนเคยเลือก: `matchMedia` change อัปเดตทั้ง `data-theme` และ `aria-label` ของปุ่ม (glyph สลับเองผ่าน CSS) · กลุ่มภาษาใช้กลไกเดิมทุกข้อ (จำค่า `axis.lang.v1`, ประกาศภาษาใหม่, วัด offset) — เปลี่ยนเฉพาะที่ตั้งปุ่มใน DOM

### 5.4 ห้ามแตะ

ข้อความเนื้อความ/Stage/H1 ทุกตัว · `id`/`href`/ลำดับส่วน · logic เมนู/คัดลอกเดิม · Draft markers · head init script (คงเดิม — ตั้ง `data-theme`+`lang`+คลาส `js` ก่อนวาดเหมือน v3) · สี/type/spacing อื่นทุกตัว

---

## 6. ตาราง contrast คอนโทรลใหม่ (คำนวณด้วยสูตร WCAG เดียวกับ v3 §6)

| คู่ใช้งาน | สว่าง | มืด | ผล |
|:--|:--|:--|:--|
| ปุ่มธีม glyph: `--axis-text` บน `--axis-surface-panel` (พื้นปุ่มปกติ) | 19.22 | 17.34 | ✅ |
| ปุ่มธีม hover: `--axis-text` บน `--axis-surface-hover` | 16.46 | 15.60 | ✅ |
| ปุ่มธีม active: `--axis-text` บน `--axis-surface-panel-2` | 16.46 | 15.60 | ✅ |
| ขอบปุ่มธีม: `--axis-border-strong` บนพื้น Hero (`--axis-surface-page`) | 6.76 | 9.08 | ✅ non-text |
| Focus ปุ่มธีม: outline `--axis-blue-primary` บน page / บนพื้นปุ่ม panel | 7.50 / 7.50 | 8.73 / 8.00 | ✅ non-text |
| Footer segmented ไม่ถูกเลือก: muted บน panel | 6.76 | 8.32 | ✅ |
| Footer segmented ไม่เลือก+hover: text บน surface-hover | 16.46 | 15.60 | ✅ |
| Footer segmented ถูกเลือก: surface-page บน text | 19.22 | 18.92 | ✅ |
| ขอบ Footer segmented: `--axis-border-strong` บน `--axis-surface-page` (พื้น Footer) | 6.76 | 9.08 | ✅ non-text |
| Focus Footer segmented: outline primary บน page | 7.50 | 8.73 | ✅ non-text |

คู่ต่ำสุดในชุดย้ายที่นี้ = 6.76:1 (ขอบสื่อ boundary) ผ่านเกณฑ์ ≥3:1 · glyph เป็นตกแต่ง `aria-hidden` แต่ค่าสีผ่านเกณฑ์ข้อความปกติ ≥4.5:1 ในทุกสถานะอยู่ดี

---

## 7. เช็กลิสต์ตรวจซ้ำ v4 (QA/A11y/Legal — ตกข้อหนึ่ง = ไม่ผ่านทั้งรอบ)

วิธีตรวจ: เบราว์เซอร์จริงที่ 1280 / 1024 / 768 / 360 / 320px × ธีม 2 × ภาษา 3 + คีย์บอร์ดล้วน + SR หนึ่งตัว · หลักฐานภาพประกอบทุกข้อตำแหน่ง

| # | เกณฑ์ | วิธีตรวจ | ผ่านเมื่อ |
|:--|:--|:--|:--|
| 1 | ตำแหน่งปุ่มธีมใน Hero | ภาพหน้าจอทุกขนาดจอ: ลำดับ Primary → ปุ่มธีม → ลิงก์รอง · ที่ ≤720 ปุ่มธีมอยู่แถวที่ 2 ข้างลิงก์รอง ไม่แยกเดี่ยวลอย | ตรง §2.1/§2.4 เป๊ะ · ใน `.hero-cta` เท่านั้น ไม่มีปุ่มธีมใน header/ที่อื่น |
| 2 | glyph สลับถูกทิศทุกธีม/ภาษา | สลับธีมครบ 2 ฝั่ง × 3 ภาษา ดู glyph + ตรวจ DOM ว่าไม่มี `<svg>`/`<img>`/emoji ในปุ่ม (`grep` ในองค์ประกอบปุ่ม) | สว่าง=☾ text presentation (ไม่มีสี), มืด=☀ · สลับด้วย CSS อย่างเดียว |
| 3 | `aria-label` ไดนามิก + ไม่มี `aria-pressed` | SR/ตรวจ attribute: 4 สถานะ (ธีม×ภาษา) ว่า label ชี้ปลายทางถูกทิศและเป็นภาษาปัจจุบัน · `aria-pressed` ต้องไม่มี | label ตรงคีย์ `themeToggleToDark/ToLight` ตามธีม · ไม่มี `aria-pressed`/`role=radio` ในปุ่มธีม |
| 4 | พฤติกรรมสลับธีม+จำค่า | กดสลับครบทิศ ล้าง/รีโหลด/เปิดใหม่ OS ฝั่งตรงข้าม · ธีมตามระบบก่อนเคยเลือก | บันทึก `axis.theme.v1` เดิม · ค่าที่จำชนะระบบ · ประกาศ SR ธีมใหม่ภาษาปัจจุบัน · ไม่ reload/scroll/focus ไม่ย้าย |
| 5 | กลุ่มภาษาย้ายไป Footer ใต้ Draft | ภาพจอทุกขนาด: อยู่ใต้บรรทัด Draft ใน brand col ระยะ 16px · ปุ่มสูงวัดจริง ≥44px · radiogroup/roving/ลูกศรใช้ได้เหมือนเดิม | ตรง §3 เป๊ะ · ไม่มีกลุ่มภาษาใน header |
| 6 | ไม่มีคอนโทรลค้างใน header | ตรวจ header ทุกขนาดจอ + `grep site-controls website/index.html website/styles.css` = ว่าง | header มีเพียง brand+nav+ปุ่มเมนู |
| 7 | `--header-offset` ใหม่ทุกขนาดจอ | `scrollMarginTop` computed เทียบ `header.offsetHeight+16` ที่ 1280/1024/768/360/320 (เมนูพับ) + คลิก anchor ครบ #what…#faq | ค่า CSS ตั้งต้น 72px (>900) / 83px (≤900) และค่าที่ JS วัดตรงกัน · ไม่มี anchor ถูกบัง |
| 8 | Contrast คอนโทรลใหม่ | A11y คำนวณซ้ำคู่ใน §6 จาก computed จริง | ทุกคู่ข้อความ ≥4.5:1 · focus/border ≥3:1 |
| 9 | Regression N-1 | เมนูมือถือ (เปิด/ปิด/Escape/Enter→โฟกัส) · คัดลอก 3 บล็อก 3 ภาษา · skip link · FAQ · เส้นใต้ลิงก์ · ไม่มี JS: ปุ่มธีม+กลุ่มภาษาไม่โผล่ หน้าไทยใช้ได้ | ผ่านเท่า v3/WAVE3 ทุกข้อ |
| 10 | ขอบเขตปิด §5 | `diff` เทียบ v3: ต่างเฉพาะรายการ §5 + คีย์ใหม่ 2 คีย์ใน I18N (Legal ตรวจคีย์/ค่าธีม-toggle และข้อความ Stage ไม่เปลี่ยน) | ไม่มี diff นอกบัญชี · Draft/Stage/H1 เนื้อความเดิมครบ |

**ไม่ผ่านโดยอัตโนมัติถ้า:** พบ glyph เป็น emoji สี/`svg`/`img` · พบ `aria-pressed` ในปุ่มธีม · พบ `.site-controls` ค้างใน header · ปุ่มใดต่ำกว่า 44px · anchor ถูก header บัง · ค่าธีม/ภาษาไม่จำหลังรีโหลด

---

## 8. จุดเปิดที่เหลือ (นอกนั้นไม่มีดุลยพินิจ)

| # | จุดเปิด | ขอบเขต |
|:--|:--|:--|
| 1 | ค่าแปล `controls.themeToggleToDark/ToLight` ×3 ภาษา | รอไฟล์ I18N ฉบับเติมคีย์ (นักแปลกำลังทำ) — สเปกอ้างคีย์เฉย ๆ รอบสร้างเริ่มหลังคีย์มีจริงเท่านั้น |
| 2 | favicon รอบเปลี่ยนสี (สืบทอดจาก v3 §10) | คงเดิมในรอบนี้ ไม่แตะ |

---

> *UI Designer (`@nak-aukbaep-ui`) · 2026-12-11 · อ้างอิง: `WEBSITE-UI-SPEC-V3.md` + `UX-THEME-LANGUAGE-SPEC.md` + `WEBSITE-COPY-I18N.md` (abf6477e…) + `website/index.html`/`styles.css` ชุด v3 ปัจจุบัน (อ่านอย่างเดียว) — ผู้ตรวจ: CEO → frontend สร้างตาม §5 → `@qa` + `@accessibility-auditor` + `@legal-tulya` ตรวจด้วย §7*

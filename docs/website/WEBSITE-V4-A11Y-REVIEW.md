# WEBSITE V4 — Accessibility Review (เฉพาะคอนโทรลชุดใหม่ + regression จุดสัมผัส)

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้ตรวจเดิม) · **วันที่ตรวจ:** 2026-12-11 · **ผู้ตรวจรับ:** CEO
> **SHA gate (เริ่ม+จบ — ตรงทั้งสองครั้ง):** `index.html` = `c8c521b0d1e25ee353506df257f2e7d6c23b23004e33ce9c24fba1c272220627` (1055 บรรทัด) · `styles.css` = `656531a804db6c7a65642eafa9f1170a43ff3f6e36fd2ef6dbf0acd4f7255955` (1135 บรรทัด)
> **เครื่องมือรอบนี้ (โปร่งใส):** CDP browser ยังหลุดอยู่ (paired-offline ตลอดรอบ) จึงวัดด้วย in-app browser ของ OpenCode (หน้าต่างคงที่ 1000×700px — `resizeTo` ไม่เปลี่ยนขนาด) บนเซิร์ฟเวอร์พอร์ต 8000 ของ Owner ที่ใช้ร่วมและไม่ได้แตะ/ปิด (เนื้อหา sha256 ตรง gate) · ผลคือ **วัดสดได้ที่ความกว้าง 1000px ทั้งสองธีม ส่วนแถบมือถือและสถานะที่ต้อง emulation ระบุ NOT VERIFIED รายข้อด้านล่าง** · ล้างค่า theme/lang ที่บันทึกจากการทดสอบแล้ว

## สรุปคำตัดสิน: 🟡 GO-MINOR-FIXES (accessibility v4)

**ไม่พบรายการแก้โค้ดจากหลักฐานที่วัดได้ในขอบเขต v4** — ปุ่มธีมไอคอนเดี่ยวชื่อเข้าถึงได้ถูกต้องตามทิศทางทั้ง TH/EN/ZH ไม่มี `aria-pressed`/role ผิด, glyph เป็น CSS `::before` บน span `aria-hidden` ไม่ถูกอ่านซ้ำ, ขนาด 48×48 วัดจริง, contrast ไอคอน+ขอบผ่านสูงทั้งสองธีม (คำนวณเอง) · กลุ่มภาษา Footer เป็น radiogroup APG ถูกต้องและ Tab ถึงท้ายเว็บตามลำดับ DOM · header ไม่มีคอนโทรลแล้ว ความสูง/offset ตรง และไม่มี focus ซ่อน · Minor ที่เหลือเป็น**งานวัดยืนยันแถบมือถือ/reduced-motion/zoom** เมื่อเครื่องมือพร้อม (เหตุผลเดียวกับ verdict v3) ไม่ใช่ข้อบกพร่องที่พบในโค้ด

---

## 1. ปุ่มธีมไอคอนเดี่ยว (Hero) — ✅ PASS

โครงสร้างที่ตรวจ: `<button class="theme-toggle" data-i18n-aria-label="controls.themeToggleToDark" aria-label="สลับไปโหมดมืด"><span class="theme-glyph" aria-hidden="true"></span></button>` (`index.html:72-74`) — glyph เป็น `::before` ล้วน (`styles.css:418-422` ☾ ในโหมดสว่าง / ☀ ในโหมดมืด) ไม่มีตัวอักษรในเนื้อปุ่ม

| การวัด | ผลดิบ |
|:--|:--|
| ชื่อเข้าถึงได้ ทิศทางถูกต้อง (TH, ตั้งต้นมืดตาม OS หลังล้าง storage) | `aria-label="สลับไปโหมดมืด"`, snapshot แสดง `button "สลับไปโหมดมืด"` — ชื่อจาก aria-label ไม่ใช่ตัวอักษรจันทร์/อาทิตย์ |
| กด Enter (คีย์บอร์ด) → สว่าง | `data-theme=light`, aria-label เปลี่ยนเป็น **"สลับไปโหมดมืด"**, glyph `::before` เปลี่ยนเป็น ☾, live region "โหมดสว่าง", storage บันทึก, focus คงที่ปุ่ม |
| กด Space → มืด | กลับมืด, label "สลับไปโหมดสว่าง", glyph ☀, live "โหมดมืด" |
| ไม่มี role/pressed ผิด | `aria-pressed=null`, `role=null` (ปุ่ม native ล้วน) — toggle แบบไม่มีสถานะกดค้าง ถูกต้องตามแพทเทิร์นปุ่มสลับสถานะชั่วคราวนี้ |
| ขนาด (วัด bounding box) | **48×48px** เป๊ะ (CSS `styles.css:392-410` width/height/min 48px) |
| Focus-visible (Tab ลงปุ่มจริง) | outline `solid 2px rgb(116,172,255) offset 2px` ฝั่งมืด (primary `#74ACFF`) — ฝั่งสว่างใช้ token เดียวกันตามกฎ `styles.css:416` |
| Contrast ไอคอน (glyph ใช้สี `--axis-text` บนพื้น panel ของปุ่ม) | สว่าง `#0A0F16`/`#FFFFFF` = **19.22** · มืด `#F5F8FB`/`#0F141B` = **17.34** (คำนวณเอง; computed จริงตรง: light `rgb(10,15,22)`/ขาว, dark `rgb(245,248,251)`/`rgb(15,20,27)`) |
| Contrast ขอบปุ่ม (`--axis-border-strong` เทียบพื้นหน้า) | สว่าง `#4E5D6C`/`#FFFFFF` = **6.76** · มืด `#9FB0C1`/`#05070A` = **9.08** (ผ่าน non-text 3.0 ทั้งสองธีม; computed ตรง) |
| ชื่อใน EN / ZH (วัดหลังสลับภาษา) | EN ขณะโหมดสว่าง: **"Switch to dark mode"** · ZH ขณะสว่าง: **"切换到深色模式"** · กลับไทย: "สลับไปโหมดมืด" — label สลับคู่ทิศทางถูกต้องทุกภาษา (กลไก `updateThemeToggleLabel` `index.html:844-851` + เรียกหลัง `applyLang`/สลับระบบ) |

## 2. กลุ่มภาษาใน Footer — ✅ PASS

| ประเด็น | ผลวัดจริง |
|:--|:--|
| APG radiogroup | `role="radiogroup"` + ปุ่ม `role="radio"` ไทย checked=true/tabindex=0, EN/ZH checked=false/tabindex=−1 (roving ถูกต้อง); ArrowRight ย้าย+เลือกทันที focus ตาม; Space เลือกซ้ำได้; snapshot แสดง `[radio] "ไทย" checked=true` ฯลฯ (ตรรกะ `initSegmented` เดิมจาก v3 `index.html:958-1006` ไม่เปลี่ยน) |
| ชื่อกลุ่มตามภาษาปัจจุบัน | aria-label กลุ่มวัดได้ ไทย "ภาษา" → EN "Language" → ZH "语言" |
| `lang` รายปุ่ม | ไทย `lang="th"`, EN `lang="en"`, ZH `lang="zh-Hans"` คงเดิมทุกสถานะ (วัดหลังสลับครบทั้งสามภาษา) — ป้าย endonym คงรูป (ไทย/EN/中文) |
| ขนาดเป้าหมาย | ทุกปุ่มวัดจริง **สูง 44px กว้าง 48px** (CSS `.segmented--footer` `styles.css:340` min-width 48px) — ผ่านเกณฑ์ ≥44px สูงและ ≥24px (2.5.8) ทั้งสองมิติ |
| ตำแหน่ง Tab (ท้ายเว็บ) | วัดจริง: focus ปุ่ม CTA ท้ายหน้า → Tab → ปุ่มภาษาที่เลือก (ไทย) → Tab → ลิงก์ footer แรก (`#what`) — กลุ่มภาษามาถึงตามลำดับเอกสาร (อยู่ในคอลัมน์แรกของ footer ก่อนลิงก์นำทางท้ายหน้า) ไม่ตกหล่น |
| สถานะ selected แยกมากกว่าสี | ตัวที่เลือกต่างจากตัวอื่นพร้อมกัน 3 ช่องทางที่วัดได้: (ก) พื้น `--axis-text` ตัวอักษร `--axis-surface-page` (contrast 19.22/18.92) เทียบตัวไม่เลือกโปร่ง+muted, (ข) น้ำหนักตัวอักษร 650, (ค) `aria-checked=true` ใน tree — ไม่ได้แยกด้วยสีอย่างเดียว |

## 3. Header ไม่มีคอนโทรลแล้ว — ✅ PASS (ขอบเขต 1000px)

- วัด `querySelector('.site-header .segmented')` = ไม่มี และ `[data-lang-choice]` ใน header = ไม่มี (กลุ่มภาษาอยู่ footer ที่เดียว) — ไม่มี focus ซ่อนจากคอนโทรลเก่า
- Tab order โดยรวม (วัดที่ 1000px): brand → ลิงก์ nav 6 ตัว → ปุ่มหลัก → **ปุ่มธีม** → ปุ่มรอง (text-cta) → ปุ่มคัดลอก… ตรงลำดับภาพ/เอกสารใน Hero; ปลายเว็บ: CTA ท้ายหน้า → กลุ่มภาษา → ลิงก์ footer (ข้อ 2)
- Offset: header สูงวัดจริง **56px** (แถวเดียว ไม่มีห่อสองแถวอีก), `--header-offset` computed = **72px** (= 56+16 เป๊ะ จาก JS วัดซ้ำ `index.html:802-807`) และ `scroll-margin-top` ของ section = 72px ตรงกัน — เนื้อหาปลายทาง anchor ไม่ถูก header บังตามกลไก offset นี้ (ที่ความกว้างนี้)
- skip link: โครงเดิมเป็น element แรกของ body (`index.html:13`) ไม่เปลี่ยน — รอบนี้การวัด "Tab แรก" ด้วยวิธี blur มี artifact (browser จำจุดเริ่ม sequential focus จากองค์ประกอบที่โฟกัสก่อนหน้า จึงลงที่ลิงก์ nav ตัวที่สอง ไม่ใช่การถดถอยของหน้า) จึงไม่นับการวัดนั้นเป็นหลักฐานสด; อ้างอิงผลยืนยันจากรอบ v2/v3 ที่วัดไว้และโค้ดไม่เปลี่ยน

## 4. Regression จุดสัมผัส

| จุด | ผลรอบนี้ |
|:--|:--|
| Link underline cues | computed `underline` ที่ `.nav-link`/`.text-cta`/`.footer-links a` (วัดฝั่งสว่าง 1000px) — กฎไม่เปลี่ยนจากรอบที่เคยผ่าน |
| Copy live region ≥2 ภาษา | EN วัดข้อความประกาศเฉพาะภาษาได้จริงและ ZH เช่นกัน — รอบนี้ clipboard ของเบราว์เซอร์ทดสอบถูกปฏิเสธ จึงเป็นข้อความ fallback เฉพาะภาษา ("Automatic copy failed…" / "无法自动复制…") ซึ่งพิสูจน์เส้นทาง live region + การอ่านดิกชันนารีตามภาษาปัจจุบัน; ข้อความสำเร็จเฉพาะภาษา EN/ZH ("Copied"/"已复制") ตรวจจากโค้ดดิกชันนารี ยังไม่ได้วัดสดแบบสำเร็จในเบราว์เซอร์นี้ (ไทยสำเร็จเคยวัดผ่านในรอบก่อนหน้า) |
| Contrast spot-check 3 คู่เดิม (คำนวณซ้ำจาก token ชุดปัจจุบัน — ค่า hex ไม่เปลี่ยนจาก v3) | accent บน panel-2 (สว่าง) **6.43** · warn บน tint (สว่าง) **5.35** · stage accent-ink บน stage-accent **7.97** — ตรงรอบ v3 ทุกตัวเลข |
| เมนูมือถือ toggle/Escape/N-1 ที่ 375px | **NOT VERIFIED รอบนี้** — เครื่องมือรอบนี้ปรับ viewport ไม่ได้ (in-app คง 1000px, CDP หลุด) · ตรวจโค้ด: logic เมนู (`index.html:870-905` โดยประมาณ) คงพฤติกรรมเดิมทุกขั้น (expanded/hidden/inert, ย้ายโฟกัสปลายทางก่อนปิด, Escape คืนโฟกัส) ไม่มีการแก้เชิงพฤติกรรมใน v4 นอกจากจุดเรียกวัด offset เพิ่ม |
| Reflow 320–375 / reduced-motion สด / zoom | **NOT VERIFIED รอบนี้** (เหตุผลเครื่องมือเดียวกับข้อบน) · เชิงโค้ด: media query มีเฉพาะ 900/720 + reduced-motion, บล็อก reduced-motion ท้ายไฟล์ตรงตัว (`styles.css:1133-1135`) และ transitions ใหม่ของปุ่มธีม/segmented (`.15s` เปลี่ยนสี/พื้น/ขอบเท่านั้น `:329,:407`) อยู่ภายใต้บล็อกเดียวกัน — รอวัดสดเมื่อ emulation ใช้ได้ |

## 5. รายการ NOT VERIFIED ที่ยังค้าง (ระบุเฉพาะที่รอบนี้ยังไม่ได้วัด)

1. **แถบมือถือทั้งหมด** (≤900/≤720px): เมนู toggle+Escape+N-1 ที่ 375px, reflow 320/360/375 ไม่มี overflow, ขนาดปุ่มธีม/ภาษาที่จอแคบ (ปุ่มธีมเป็นหลัก 48px สูงคงที่ตาม CSS แต่ไม่ได้วัด bounding box ที่มือถือ), header offset ช่วง ≤720
2. **Screen reader จริงทุกตัว** — ใช้ in-app browser snapshot (tree ของเบราว์เซอร์) แทนบางส่วนเท่านั้น ชื่อปุ่มธีมจาก aria-label/glyph CSS และการประกาศ live region ใน SR จริงยังไม่ได้ทดสอบ
3. **Safari / Firefox**, **axe-core / Lighthouse** (ไม่ได้รัน), **no-JS รันจริง** (ตรวจโค้ด: กลุ่มภาษา/ปุ่มธีมซ่อนโดยไม่มี `html.js` — `styles.css:306-308,410` — แต่ไม่ได้ปิด JS รันจริง), **zoom 200% โดยตรง**
4. ข้อความความสำเร็จปุ่มคัดลอก EN/ZH แบบสด (วัดได้เฉพาะ fallback เฉพาะภาษาในเบราว์เซอร์รอบนี้ — ดูข้อ 4)

## สรุปส่ง CEO

Draft v4 **GO-MINOR-FIXES ในมิติ accessibility** — ปุ่มธีมไอคอนเดี่ยวและกลุ่มภาษา Footer ที่ย้ายตำแหน่งทำงานถูกต้องครบตามที่วัดได้ (ชื่อ/ทิศทางทุกภาษา, APG, Tab ท้ายเว็บ, ขนาด 48×48 และ 44×48, contrast ไอคอน/ขอบผ่านสูงทั้งสองธีม, header สะอาดเหลือแถวเดียว offset 72px ตรงเป๊ะ) และไม่พบรายการแก้โค้ด · Minor ที่เหลือเป็นงานวัดยืนยันแถบมือถือและ emulation (reflow/reduced-motion/zoom) เมื่อ CDP browser กลับมาเชื่อมต่อ — หาก CEO จะปิด v4 โดยยอมรับ NOT VERIFIED ข้างต้น เป็นการตัดสินระดับ L4 เอง บันทึกนี้ไม่ถือว่าส่วนดังกล่าวผ่าน

---
*Accessibility Auditor · 2026-12-11 · วัดเองใน Chrome (in-app browser) + คำนวณ contrast เอง — ไม่ได้แก้ `website/*` และไม่ได้ปิดเซิร์ฟเวอร์พอร์ต 8000 ของ Owner · ผู้ตรวจรับ: CEO*

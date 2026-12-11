# ตรวจกฎหมาย/กำกับหน้าเว็บจริง v4 รอบสุดท้าย (เฉพาะจุดที่เปลี่ยน — IP/Claims)

> **ผู้ตรวจ:** ตุลย์ (`@legal-tulya`) · **ผู้ตรวจซ้ำ:** CEO · **การเผยแพร่:** Owner (L5) — ตรวจอย่างเดียว ไม่แก้ `website/*`
> **วันที่ตรวจ:** 2026-12-11 · **ขอบเขต:** จุดที่เปลี่ยนจาก v3 เท่านั้น (ปุ่มธีมไอคอน + กลุ่มภาษาย้ายที่) และ regression คำอ้างสำคัญ ไม่เปิดประเด็นอื่นซ้ำ ไม่ตัดสิน aesthetic/เทคนิคอื่น
> **เอกสารนี้เป็นกรอบตรวจภายในองค์กร ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ และใช้แทนทนายความไม่ได้**
>
> **Verdict draft v4 (ขอบเขต IP/claims): GO** — ไม่มีคำอ้าง/asset ใหม่หลุดมาในจุดที่แก้และ regression คำอ้างสำคัญยังตรงกรอบเดิม
> **เผยแพร่สาธารณะ: ยัง NO-GO** จนกว่า P1–P3 ใน §5 จะเคลียร์

## 1. Sha gate และวิธีตรวจ

รันเทียบตอนเริ่มและซ้ำตอนจบ: `website/index.html` = `c8c521b0d1e25ee353506df257f2e7d6c23b23004e33ce9c24fba1c272220627` (1055 บรรทัด) · `website/styles.css` = `656531a804db6c7a65642eafa9f1170a43ff3f6e36fd2ef6dbf0acd4f7255955` (1135 บรรทัด) · `website/README.md` = `efbc37bdfccf28c1afe67d09e9495a5cf2f7bb85c4994b1ae4a29a2046d1422e` — **ตรงค่ามอบหมายทั้งสามไฟล์ sha gate PASS** เกณฑ์ที่บันทึก hash ตอนเริ่ม: `WEBSITE-UI-SPEC-V4.md` `26621cb3…`, `WEBSITE-COPY-I18N.md` ฉบับเติมคีย์ธีม `692b4c06…`, `REFERENCE-IP-GUARDRAIL.md` `03471e54…`, รีวิว v3 ของผู้ตรวจ `2dfd5a64…`, รีวิว I18N (G1) `3448f2a3…`

**วิธีตรวจ (ระบุตามจริง):** รอบนี้ไม่ได้สลับภาษา/ธีมในเบราว์เซอร์จริง จึงไม่เคลมว่าเห็นหน้าจอที่เรนเดอร์แล้ว — ตรวจจากไฟล์/DOM จริงด้วย grep และอ่านเส้นทางการสลับในโค้ด: ปุ่มธีม (`website/index.html:72-74`, สคริปต์ `updateThemeToggleLabel` `:844-851` เรียกตอนสลับภาษา `:868`, กดปุ่ม `:1010-1019` และธีมตามระบบเปลี่ยน `:1030-1035`), กลุ่มภาษาใน Footer (`:324-330` + handler ภาษาเดิม `:1007,1022-1027`) และเทียบค่า dictionary ฝังหน้า (`:364-789`) กับคีย์ในไฟล์แปลฉบับ `692b4c06…` ด้วย parser (dictionary 141 คีย์/ภาษา ครบ DOM distinct keys 118 คีย์ในทุกภาษา missing = NONE; คีย์เสี่ยงที่สุ่มเทียบตรงไฟล์แปลทุกค่า)

## 2. ข้อ 1 — ปุ่มธีมไอคอน: ตัวอักษรล้วน ไม่ใช่ asset และ aria-label ไดนามิกตรงคีย์ใหม่ทั้งสองทิศ × 3 ภาษา

- **Glyph เป็นตัวอักษร Unicode เท่านั้น:** ปุ่มใน DOM เป็น `<button class="theme-toggle"><span class="theme-glyph" aria-hidden="true"></span></button>` (`index.html:72-74`) ไม่มีข้อความข้างใน; เครื่องหมายที่ผู้ใช้เห็นมาจาก CSS ล้วน `.theme-glyph::before { content: "\263E\FE0E" }` โหมดสว่าง = ☾ (U+263E + VS15 บังคับ text presentation) และ `:root[data-theme="dark"]` = `"\2600\FE0E"` โหมดมืด = ☀ (U+2600 + VS15) ที่ `website/styles.css:420-422` — ไม่ใช่ `<svg>`/`<img>`/ไอคอนฟอนต์/ไฟล์ภาพ และ VS15 บังคับอักษรแบบข้อความจึงไม่ใช่ emoji สี (grep `<img|<video|<svg|@font-face|@import|url(` ในสองไฟล์ = NONE; grep สตริงต้นแบบ `mausbot|supamaus|009957|3fae6e` = NONE) ไม่มีชื่อ/ข้อความ/สัญลักษณ์ของเว็บต้นแบบในปุ่มนี้ ป้ายที่เข้าถึงได้มาจาก `aria-label` ไม่ใช่รูป
- **Aria-label ไดนามิกสองทิศ:** สถานะเริ่มต้นใน markup คือทิศไปโหมดมืด (`aria-label="สลับไปโหมดมืด"` + `data-i18n-aria-label="controls.themeToggleToDark"` ที่ `index.html:72`) และ `updateThemeToggleLabel()` ตั้งค่าใหม่ทุกครั้งตามธีมปัจจุบัน: มืด → `controls.themeToggleToLight`, สว่าง → `controls.themeToggleToDark` (`:844-849`) โดยถูกเรียกตอนสลับภาษาใน `applyLang` (`:868`, ทับค่าจาก `data-i18n-aria-label` ชั้นแรกให้ถูกทิศตามธีม), ตอนกดปุ่ม (`:1017`) และเมื่อธีมตามระบบเปลี่ยน (`:1034`) — ปุ่มไม่มี `aria-pressed`/`role=radio` ค้าง (ตรวจบรรทัดปุ่ม `:72` ไม่มีแอตทริบิวต์ดังกล่าว)
- **ค่าตรงคีย์ใหม่ในไฟล์แปลฉบับ `692b4c06…` ทุกภาษา:** TH `สลับไปโหมดมืด`/`สลับไปโหมดสว่าง` (`index.html:505-506`) · EN `Switch to dark mode`/`Switch to light mode` (`:648-649`) · ZH `切换到深色模式`/`切换到浅色模式` (`:791-792`) — ตรงการวางคีย์ในต้นฉบับแปล (`WEBSITE-COPY-I18N.md:152-153` + JSON `:310-311,441-442,572-573`) เป็นป้ายบอกทิศการกระทำเท่านั้น ไม่ใช่คำอ้างเชิงคุณภาพ/สถานะ

**ตัดสินข้อ 1: ผ่าน** — ไอคอนเป็นตัวอักษรล้วนที่สเปก v4 ล็อกไว้ ไม่มีการโหลด asset ภายนอก และชื่อที่เข้าถึงได้สลับทิศถูกต้องตามคีย์ทั้งสองทิศใน 3 ภาษา

## 3. ข้อ 2 — กลุ่มภาษาใน Footer: ป้ายและ endonym ถูกต้อง รวมถึง ZH ของภาษาไทยเป็น `泰语`

- กลุ่มภาษาย้ายลง `.footer-brand-col` ใต้บรรทัด Draft จริง: `<div class="segmented segmented--footer" role="radiogroup" data-i18n-aria-label="controls.langGroup">` ที่ `index.html:324-330` วางใต้ `<p class="footer-caption">` (`:323`) ป้ายกลุ่มใช้ `controls.langGroup` = ภาษา/Language/语言 ตรงทุกภาษา
- ปุ่มมองเห็นเป็น endonym สั้นที่คงรูปทุกภาษาตามสเปก: `ไทย` / `EN` / `中文` (`:326-328`, คีย์ `controls.langTh/langEn/langZh` ค่าเดียวกันใน dictionary ทั้งสามภาษาที่ `:497-499,640-642,783-785`) พร้อม `lang="th"/"en"/"zh-Hans"` รายปุ่มถูกต้อง
- **ค่าเต็มของตัวเลือกภาษาไทยฝั่ง ZH เป็น `泰语` แล้ว ไม่ถอยกลับค่ากำกวมเดิม:** `controls.language.th` ใน dictionary ZH คือ `"泰语"` ที่ `index.html:775` ตรงไฟล์แปลฉบับแก้แล้ว (`WEBSITE-COPY-I18N.md:153,567`) และไม่ใช่ "中文（泰语）" อีกต่อไป (grep ค่ากำกวมเดิมในหน้า = ไม่พบ) ค่าเต็มภาษาอื่นในคีย์เดียวกันก็ระบุถูก (EN ของ th = "ไทย (Thai)" `:632`; ZH ของ en = "英文（English）" `:776`; ZH ของ zh = "中文（简体）" `:777`)

**ตัดสินข้อ 2: ผ่าน** — ย้ายที่ลง Footer โดยไม่เปลี่ยนป้าย/พฤติกรรมกลุ่มภาษา และป้ายภาษาไทยฝั่ง ZH ยังเป็นค่าที่แก้แล้วตาม G1

## 4. ข้อ 3 — Regression คำอ้างสำคัญไม่มีหลุด และคอนโทรลเก่าใน header หายจริง

- **คอนโทรลเก่าไม่ค้างบนหน้า:** grep `site-controls` ใน `website/index.html website/styles.css` = **NONE** และ grep `data-theme-choice` = **NONE** — header เหลือเพียง brand/nav/ปุ่มเมนู (`index.html:38-60`) ส่วน segmented ธีมแบบเดิม (ปุ่ม "สว่าง/มืด" ใน header) ไม่มี element ใดใน DOM ผูกคีย์ `controls.themeLight/themeDark` อีก (grep `data-i18n="controls.themeLight|themeDark"` = NONE) ค่าคีย์เดิมที่ยังอยู่ใน dictionary ฝังหน้าเป็นสตริงเฉย ๆ ที่ไม่มี element ใดเรียกใช้และผู้ใช้ไม่เห็น จึงไม่ใช่ข้อความค้างบนหน้าและไม่ก่อคำอ้าง (กลุ่ม `.segmented` ที่เหลืออยู่จริงคือกลุ่มภาษาใน Footer เท่านั้น)
- **คำอ้างสำคัญคงขอบเขตเดิมทุกภาษา (ตรวจจาก dictionary ฝังหน้า + DOM default):** เทียบ parser แล้วคีย์เสี่ยงตรงไฟล์แปลฉบับปัจจุบันทุกค่า ได้แก่ Implemented item5 1 vendor (`index.html:434,575,716`), Pending item2 E1 ยังไม่ผ่าน (`:439,580,721`), Pending item3 app-shell D3/D4 ยังไม่ผ่าน (`:440,581,722`), Pending item4 ขอบเขต provider เดียว (`:441,582,723`), `stage.figcaption` ไม่ใช่หน้าจอจริง/ผลรันจริง (`:397,538,679`) และ Get-started การดาวน์โหลด+ตรวจ `SHA256SUMS` (`:448-450,589-591,730-732` รวม `hero.codeCaption` `:390,531,672`) — ไม่มีจุดใดใน EN/ZH กล่าวว่าผ่าน/รับรอง/พร้อมใช้เกินต้นฉบับไทย และ DOM ไทยตั้งต้นของข้อเหล่านี้ยังเหมือนเดิม (`index.html:217,227-228,245-261`)
- **ใหม่ในจุดที่แก้ไม่เพิ่มคำอ้าง:** ปุ่มธีมไม่มีข้อความมองเห็นนอกจาก glyph ตัวอักษรและการประกาศชื่อโหมดผ่าน live region เดิม (`controls.themeAnnounced*` ที่เรียกใช้ `:1018`) — เป็นชื่อโหมด ไม่ใช่ข้อความการตลาด/สถานะ

## 5. ข้อ 4 — P1–P3 ยังค้างและ Draft markers อยู่ครบทุกภาษา

| รหัส | สถานะล่าสุด | หลักฐาน |
|:--|:--|:--|
| **P1 ยืนยัน Releases วันเผยแพร่** | ยังค้าง — ขั้นตอนดาวน์โหลด/ตรวจไฟล์ใน Get-started ครบทุกภาษาแล้ว แต่รอบนี้ไม่ได้ยืนยันไฟล์ภายนอก | `test -f solocorp-0.1.0-py3-none-any.whl → exit 1` (ไม่มีในเครื่องตรวจ); คีย์ `getStarted.step1.body`/`hero.codeCaption` ทุกภาษาตาม §4 |
| **P2 ต้นทาง R-03 ขัดแย้ง** | ยังค้าง — ถ้อยคำ 1 vendor บนหน้าทุกภาษาแคบถูกแล้ว แต่แหล่งยังขัดกัน | `docs/STATUS.md:22` = Verified (1 real vendor) เทียบ `README.md:55,344` = still pending (ตรวจซ้ำรอบนี้ยังพบทั้งสามบรรทัด); ประโยคหน้า `index.html:217` ไม่เปลี่ยนขอบเขต |
| **P3 โฮสต์/ช่องติดต่อ/ถอด Draft** | ยังค้าง — `footer.contact` ยังเป็นข้อความเลื่อนประกาศรอ Owner (`index.html:356` DOM + dictionary ทุกภาษา) เอกสารท้ายหน้ายังเป็น path ข้อความ (`:349-352`) | Draft markers อยู่ครบ: meta/title (`:7-8` + `meta.*` ทุกภาษา), banner (`:36`), badges Pre-release (DOM `:43,67,330` + dictionary) และ footer caption Draft (`:323` + `footer.captionDraft` ทุกภาษา "ยังไม่เผยแพร่/not yet published/尚未发布") — การถอด/ตัดสินโฮสต์จะเปลี่ยน sha ของหน้า ต้องตรวจซ้ำบนชุดเผยแพร่จริง |

## 6. สรุป Verdict

| ขอบเขต | Verdict |
|:--|:--|
| **Draft v4 (sha `c8c521b0…`/`656531a8…`/`efbc37bd…`) ขอบเขต IP/claims** | **GO** — ปุ่มธีมเป็น glyph ตัวอักษร ☾/☀ ล้วน ไม่มี `<svg>`/`<img>`/emoji/asset ภายนอกหรือสัญลักษณ์ต้นแบบ aria-label ไดนามิกตรงคีย์ `controls.themeToggleToDark/ToLight` ทั้งสองทิศ × 3 ภาษา กลุ่มภาษาใน Footer ใต้ Draft ป้าย/ปุ่ม endonym ถูกทุกภาษาโดยเฉพาะ ZH ของภาษาไทยเป็น `泰语` ไม่มี `.site-controls`/segmented ธีมเก่าค้างใน header และ regression คำอ้างสำคัญ (Implemented/Pending, E1, 1 vendor, Draft, figcaption, Get-started/`SHA256SUMS`) ไม่เปลี่ยนขอบเขตในภาษาใด |
| **เผยแพร่สาธารณะ** | ยัง **NO-GO** จนกว่า P1–P3 ใน §5 จะเคลียร์ |

---

*ผู้ตรวจ: ตุลย์ (`@legal-tulya`) · 2026-12-11 · ตรวจบน `website/index.html` sha256 `c8c521b0d1e25ee353506df257f2e7d6c23b23004e33ce9c24fba1c272220627` และ `website/styles.css` sha256 `656531a804db6c7a65642eafa9f1170a43ff3f6e36fd2ef6dbf0acd4f7255955` เทียบ `REFERENCE-IP-GUARDRAIL.md`, รีวิว v3, รีวิว I18N (G1), `WEBSITE-UI-SPEC-V4.md` — กรอบตรวจภายใน ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ การตัดสินเผยแพร่เป็นของ Owner (L5)*

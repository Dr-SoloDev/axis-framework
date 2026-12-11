# ตรวจกฎหมาย/กำกับหน้าเว็บจริง v3 รอบสุดท้าย (IP/Claims Final Review)

> **ผู้ตรวจ:** ตุลย์ (`@legal-tulya`) · **ผู้ตรวจซ้ำ:** CEO · **การเผยแพร่:** Owner (L5) — ตรวจอย่างเดียว ไม่แก้ `website/*`
> **วันที่ตรวจ:** 2026-12-11 · **ขอบเขต:** IP/claims/provenance ของหน้า v3 (โทนสีโคบอลต์ + 3 ภาษา) เท่านั้น ไม่ตัดสิน aesthetic/contrast/เทคนิคอื่น และไม่ตัดสินลิขสิทธิ์รายชิ้นของต้นแบบเกินหลักฐานวิจัยที่มี
> **เอกสารนี้เป็นกรอบตรวจภายในองค์กร ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ และใช้แทนทนายความไม่ได้**
>
> **Verdict draft v3 (ขอบเขต IP/claims): GO** — ไม่พบชิ้นงานต้นแบบหลุดมาในโทนสีใหม่ และข้อความ EN/ZH บนหน้าจริงรักษาขอบเขตคำอ้างเดียวกับต้นฉบับไทย
> **เผยแพร่สาธารณะ: ยัง NO-GO** จนกว่า P1–P3 ใน §6 จะเคลียร์ — งานนี้ไม่เคลียร์แทน Owner

## 1. Sha gate และวิธีตรวจ (ระบุวิธีสลับภาษาตามจริง)

รันเทียบตอนเริ่มและซ้ำตอนจบ: `website/index.html` = `5a5336c11936dea6f789da3129d1c32775c167897acaddbd49110312ecf73048` (1037 บรรทัด) · `website/styles.css` = `3c8d903adf8aa6f3053fadc81cb2cad5d64e03f1bbc8e7866b497f5b4be4c3b8` (1112 บรรทัด) · `website/README.md` = `97d5b4980674a105714865b64a283c1e5097c468b396061111c15aff490877c0` (21 บรรทัด) — **ตรงค่ามอบหมายทั้งสามไฟล์ sha gate PASS** เกณฑ์ที่บันทึก hash ตอนเริ่ม: `COLOR-DIRECTION-V3.md` `c1db4450…`, `REFERENCE-IP-GUARDRAIL.md` `03471e54…`, รีวิว I18N ของผู้ตรวจ `3448f2a3…`, รีวิว v2 `df57a570…`, `WEBSITE-CLAIMS-GUARDRAIL.md` `30e5901d…` และไฟล์แปลฉบับแก้แล้ว `WEBSITE-COPY-I18N.md` `abf6477e…`

**วิธีตรวจภาษา (ไม่เคลมเกิน):** รอบนี้**ไม่ได้สลับภาษาในเบราว์เซอร์จริง** จึงไม่เคลมว่า "เห็น" หน้า EN/ZH ที่เรนเดอร์แล้ว — ตรวจแบบ dictionary+DOM แทน: (ก) อ่าน DOM ค่าเริ่มต้นภาษาไทยครบทุกส่วน (`website/index.html:1-360`) ซึ่งทุกข้อความมี `data-i18n`/`data-i18n-aria-label` ผูกคีย์, (ข) แยกออบเจ็กต์ `I18N` ที่ฝังในสคริปต์ (`:365-789`) ด้วย parser และเทียบกับ DOM keys + ตารางแปล, (ค) อ่านเส้นทางการใช้จริงในโค้ด: สคริปต์หัวหน้าเรื่องอ่านภาษาที่บันทึกไว้และตั้ง `lang` (`:21-28`) ปุ่มภาษาเรียก `applyLang` (`:1003-1008`) และ `applyLang` เขียนค่าจาก dictionary ลง `[data-i18n]`/`[data-i18n-aria-label]`/title/meta description (`:839-855`), โหลดหน้าแล้วรัน `applyLang(currentLang)` (`:1011`) ดังนั้นค่า EN/ZH ใน dictionary คือค่าที่กลไกสลับภาษาจะใส่ลง DOM นั้นจริงตามโค้ดที่ตรวจ

ผลเทียบเชิงโครงสร้างด้วย parser: dictionary ฝังมี **139 คีย์ต่อภาษา** (th/en/zh เท่ากัน) ครอบคลุม DOM distinct keys 120 คีย์ครบในทุกภาษา (missing = NONE) ค่า 127 คีย์หลักตรงภาคผนวก JSON ของไฟล์แปลทุกคีย์ ยกเว้น 3 จุดที่เป็น **ฉบับสั้นสำรอง nav ที่ตารางแปลอนุมัติไว้เอง** (`WEBSITE-COPY-I18N.md:164-165`): EN `nav.who` = "Who" (หน้า `:522`), EN `nav.status` = "Status" (`:523`), ZH `nav.status` = "状态" (`:664`) — เป็นป้าย nav สั้นเท่านั้น หัวข้อเต็มในเนื้อความยังเป็น "Who it is for"/"Current status"/"当前状态" (`:558,568,699,709`) ไม่กระทบขอบเขตคำอ้าง

## 2. ข้อ 1 — IP/asset/สีโคบอลต์

**Grep ผลดิบ:**

```bash
grep -niE "mausbot|supamaus|009957|7dd3fc|ff6b35|f4f4f5|3fae6e|production-ready|audited" website/index.html website/styles.css
→ NONE
grep -nE "<img|<video|<svg|@font-face|@import|url\(|<script[^>]*src|src=" website/index.html website/styles.css
→ NONE
grep -nE "https?://|url\(" website/styles.css → NONE styles
```

- อ่านเนื้อหาที่ผู้ใช้เห็นจริงทั้งหน้า (DOM ไทย `:34-359` + ค่า EN/ZH ใน dictionary) แล้ว: **ไม่พบชื่อ Mausbot (หรือชื่อใกล้เคียง) โลโก้ มาสคอต/ตัวละคร ข้อความ รูปภาพ ไอคอน วิดีโอ หรือภาพหน้าจอของต้นแบบ** ในภาษาใด สัญลักษณ์ที่เห็นเป็นตัวควบคุม/ตกแต่งทั่วไปของ AXIS (≡, ⧉, ✓/✕, ลูกศรแผง → ที่ `aria-hidden`) เท่านั้น
- `href` ทั้งไฟล์เป็น anchor ภายในหน้า + `styles.css` แบบ relative + **favicon data-URI เดิมที่อนุญาตตามสเปก** (`index.html:9` SVG ตัวอักษร A เข้ารหัส data URI ซึ่งเป็นสตริง namespace ไม่ใช่การโหลดภายนอก) เท่านั้น ไม่มีโหลด asset/ฟอนต์จากโดเมนภายนอกใด ฟอนต์ใช้เฉพาะตัวแปร system/mono ของ AXIS (`styles.css:6-7` และจุดใช้ `var(--font-sans/mono)`) ไม่มี `@font-face`
- **ชื่อ class/token ใหม่เป็นชื่อสเปก AXIS เอง:** `axis-stage-word`, `stage-panel/stage-*` (สืบจาก Spec v2), `site-controls`/`segmented` สำหรับคอนโทรลธีม-ภาษา (`index.html:59-69`) และตระกูล token `--axis-blue-*`/`--axis-stage-*` — grep ชื่อเฉพาะต้นแบบที่หลักฐานวิจัยบันทึกไว้ (Tailwind เชิงยูทิลิตี้ เช่น `max-w-6xl`, `rounded-full`, `text-4xl/6xl`, `h-16`, `tabular-nums` ฯลฯ) ในสองไฟล์ = NONE โครงสร้างแผงยังเป็นข้อความ 3 ขั้นของ AXIS ไม่ใช่ sidebar+แชทของต้นแบบที่ deconstruction บันทึก (`REFERENCE-MAUSBOT-DECONSTRUCTION.md:40`)
- **สีโคบอลต์เป็นชุดสร้างเอง:** โทเคนหลักใน `website/styles.css:20-43` (`--axis-blue-primary #0050B3` โหมดสว่าง, `--axis-cut-black #05070A`, `--axis-stage-accent #74ACFF` ฯลฯ) และ alias `--accent: var(--axis-blue-primary)` คือค่าชุดเดียวกับที่ `COLOR-DIRECTION-V3.md` §2.5 ล็อกไว้ (`:108-138`) ซึ่งทิศทางนั้นกำหนดเหตุผลแยกจากต้นแบบชัด: ครอบครัวน้ำเงินโคบอลต์ตัดดำเป็นระบบของ AXIS เอง ปฏิเสธครอบครัวเขียว/มิ้นต์ของต้นแบบโดยสิ้นเชิงเพราะเสี่ยง trade dress และตกเกณฑ์ข้อความ (`COLOR-DIRECTION-V3.md:31,42`) — บนหน้าจริง grep ห้าเหลี่ยมเขียวมิ้นต์ต้นแบบ (`#009957/#3FAE6E` และคำ mint) = NONE และสีหลักที่มองเห็นคือน้ำเงินโคบอลต์ผ่าน token ข้างต้น ไม่ใช่เขียวมิ้นต์เป็นสีหลัก (สีเขียวเชิงความหมายเดียวที่เหลืออยู่ในระบบคือ `--axis-ok-text` สำหรับข้อความสถานะตามทิศทาง §2 ซึ่งไม่ใช่สีหลักของแบรนด์และไม่ใช่ค่าต้นแบบ) favicon สีม่วงเดิมใน data-URI เป็นข้อยกเว้นเดิมที่อนุญาต ไม่ใช่สีต้นแบบ

**ตัดสินข้อ 1: ผ่าน** — ไม่มีชิ้นงานต้นแบบหลุดมา ไม่มีโหลดภายนอก (นอกเหนือ favicon data-URI เดิมที่อนุญาต) และโทนสีใหม่เป็นระบบโคบอลต์ของ AXIS ตามทิศทาง ไม่ใช่ค่าต้นแบบ

## 3. ข้อ 2 — คำอ้าง 3 ภาษาบนหน้าจริงรักษาขอบเขตเดียวกับไทย

ตรวจจาก dictionary ฝังหน้าเทียบ DOM ไทยและต้นฉบับ COPY (อ้างคีย์รายจุด ค่า EN/ZH ซ้ำใน JSON แปลที่ตรวจแล้วในรอบ I18N และค่าตรงกันในไฟล์จริงรอบนี้):

| ประโยคเสี่ยง | TH บน DOM / dictionary | EN / ZH ใน dictionary ฝังหน้า | ตัดสิน |
|:--|:--|:--|:--|
| Implemented 7 ข้อ (`status.implemented.item1–7`) | DOM `index.html:213-219` คีย์เดียวกัน | EN `:571-577` / ZH `:712-718` ใช้ implemented/已实现 และคง qualifier สำคัญ: item4 "at the app level … fake MCP client" / "应用层面…fake MCP client" | ✅ ตรงขอบเขต G/A เดิม ไม่ขยายเป็นเสร็จสมบูรณ์/รับรองทั้งแอป |
| **Content 1 vendor (item5, R-03)** | DOM `:217` | EN "was tested in real operation with a **single provider (1 vendor)** — `maxplus.ai`/`deepseek-v4-flash`" (`:575`) / ZH "已与**单个提供方（1 vendor）**进行真实运行测试" (`:716`) | ✅ คงรายเดียว+ระบุชื่อรายเดียวทั้งสองภาษา ไม่มีคำว่ารับรอง/ผ่านทั่วไป/E2E verified — ไม่ขยายเกินถ้อยคำร่วม CEO ฉบับไทย |
| Pending 6 ข้อ (`status.pending.item1–6`) | DOM `:226-231` | EN `:579-584` / ZH `:720-725` ใช้ "**not yet passed**" / "**尚未通过**" ทุกจุดเสี่ยง รวมถึง EN "instead of **giving guarantees**" อยู่ใต้ปฏิเสธ และ ZH "而非作出保证" | ✅ ความหมายยังไม่ผ่าน/ยังไม่มีตรงไทย ไม่กลายเป็นคำยืนยันในภาษาใด |
| E1 (3 จุด) | DOM `:227` (Status), `:246` (GetStarted), FAQ a4 `:304` | EN "has **not yet passed** its criteria" (`:580,588,608`) / ZH "**尚未通过**其标准" (`:721,729,749`) | ✅ ครบ 3 จุดและชัดทุกภาษา |
| app-shell D3/D4 (`status.pending.item3`) | DOM `:228` | EN "(app-shell D3/D4 **not yet passed**)" (`:581`) / ZH "（app-shell D3/D4 **尚未通过**）" (`:722`) | ✅ เป็น app-shell เชิงปฏิเสธ ไม่ใช่ CTO D-level และไม่ใช่คำรับรอง |
| Draft/Pre-release | DOM `:36,78,330-331` คีย์ `draft.banner`, `hero.pill`, `nav/footer.badgePreRelease`, `footer.captionDraft` | EN "not yet published" ทุกจุด (`:508-511,616`) / ZH "尚未发布" + badge "预发布" (`:649-652,756-757`) | ✅ ผู้อ่านทุกภาษาเข้าใจว่ายังไม่เผยแพร่/pre-release |
| figcaption แผง | DOM `:105` | EN "illustration only, not a real app screen or a real run result" (`:538`) / ZH "仅为示意图，不是真实的应用界面或真实运行结果" (`:679`) | ✅ ไม่สื่อว่าเป็นหน้าจอจริง/ผลรันจริง/คำรับรอง (ไม่มีภาษารับรองในแผง) |
| Get-started เงื่อนไขติดตั้ง | DOM `:245-277` | EN/ZH ใน dictionary (`:587-599,:728-740`) คง Python 3.10+/`pipx`/อินเทอร์เน็ต, ดาวน์โหลดไฟล์+`SHA256SUMS` จาก Releases ตรวจด้วย `sha256sum` ก่อนติดตั้ง ห้ามแตก `.whl` เอง, เปิด Content Creator ก่อนงานแรก และ `exit 1` เมื่อยังไม่เปิดโมดูล | ✅ ไม่ตัดเงื่อนไข A-06/A-07/A-08 ภาษาใด และคำสั่ง/พาธคงรูป (`hero.codeCaption` EN `:531` / ZH `:672` ก็คงเงื่อนไขเดียวกัน) |

Grep คำยืนยันเชิงบวกยืนยันบริบท: คำกลุ่ม `certif*/认证`, `guarantee*/保证` ที่พบใน EN/ZH ล้วนอยู่ในรูปปฏิเสธ (ยังไม่ผ่าน/แทนการรับประกัน) หรือรูปคำถาม+คำตอบว่า "ยัง/还没有" (FAQ q4/a4) เท่านั้น — ไม่มีจุดใดใน EN/ZH กล่าวว่า ผ่าน/รับรอง/พร้อมใช้ เกินต้นฉบับไทย โครงสร้างการฝังยังบังคับใช้ชุดนี้: คีย์เสี่ยงทุกคีย์มี `data-i18n` ผูกใน DOM (เช่น `status.pending.item2` ที่ `:227`, `getStarted.e1Line` ที่ `:246`, `stage.figcaption` ที่ `:105`) ไม่ใช่ข้อความตกค้างภาษาเดียว

## 4. ข้อ 3 — G1 ป้ายภาษาไทยฝั่ง ZH และ H1 คงรูป

- **`controls.language.th` ฝั่ง ZH แก้แล้วจริง:** ค่าใน dictionary ฝังหน้าคือ `"泰语"` ที่ `index.html:772` (และในไฟล์แปลฉบับแก้ `WEBSITE-COPY-I18N.md:153,567`) — ไม่ใช่ค่าเดิมกำกวม "中文（泰语）" อีกต่อไป ปุ่มเลือกภาษาบน DOM ยังใช้ป้ายสั้น endonym/รหัสที่อ่านถูก (`index.html:65-67` ไทย/EN/中文) ส่วนค่าเต็ม `controls.language.th` ใน EN เป็น "ไทย (Thai)" (`:631`) ระบุภาษาไทยถูกต้อง
- **H1 คงรูปทุกภาษา:** `hero.title` = "One Axis, Multiple Identities." เหมือนเดิมใน TH/EN/ZH (`index.html:79` DOM lang="en", dictionary `:386,527,668`) ตามคำตัดสินคง H1 อังกฤษต้นฉบับ เป็นชื่อ/มอตโต้ประจำแบรนด์ ไม่มีกริยาเชิงผลลัพธ์ จึงไม่ก่อคำอ้างใหม่

## 5. ข้อ 4 — คำประกาศใหม่ 5 คีย์และป้ายคอนโทรล: ไม่ใช่คำอ้างทางการตลาด/สถานะ

คีย์ประกาศใหม่ที่เพิ่มจากตารางแปลหลักมี 5 คีย์ประกาศผ่าน live region `#i18n-status` (`index.html:361`, `announceStatus` `:814-821`): `controls.themeAnnouncedLight/Dark` และ `controls.langAnnouncedTh/En/Zh` — ค่าในสามภาษาเป็นเพียงชื่อโหมด/ชื่อภาษาที่ผู้ใช้เพิ่งเลือก (เช่น EN "Light mode"/"Dark mode"/"ไทย"/"English"/"中文" ที่ `:642-646`, ZH "浅色模式"/"深色模式"/"ไทย"/"English"/"中文" ที่ `:783-787`) ประกาศเมื่อกดปุ่มที่ `:1001,1006` เท่านั้น ไม่มีเนื้อความเชิงคุณภาพ/สถานะผลิตภัณฑ์ จึงไม่ใช่คำอ้างการตลาด ชุดป้ายประกอบ (group/button keys `controls.themeGroup/themeLight/themeDark/langGroup/langTh/langEn/langZh` ที่ `:494-500,635-641,776-782`) ก็เป็นชื่อคอนโทรล/ตัวเลือกภาษา-ธีมเท่านั้น และข้อความประกาศคัดลอกเดิม (`live.copied/live.copyFallback` ผ่าน `t()` ที่ `:930,939`) ยังคงเป็น feedback การกระทำของผู้ใช้ ไม่ใช่คำอ้าง

## 6. ข้อ 5/6 — P1–P3 ยังค้างและ Draft markers อยู่ทุกภาษา

| รหัส | สถานะล่าสุดรอบนี้ | หลักฐาน |
|:--|:--|:--|
| **P1 ยืนยัน Releases วันเผยแพร่** | ยังค้าง — ขั้นตอนดาวน์โหลด+ตรวจไฟล์แปลครบและคงในหน้าทุกภาษาแล้ว แต่ไม่ได้พิสูจน์ไฟล์ภายนอก | `test -f solocorp-0.1.0-py3-none-any.whl → exit 1` (ไม่มีในเครื่องตรวจ); `hero.codeCaption` ทุกภาษาที่ `index.html:390,531,672` ยังสั่งดาวน์โหลดจาก Releases + เทียบ `SHA256SUMS` |
| **P2 ต้นทาง R-03 ขัดแย้ง** | ยังค้าง — ถ้อยคำ 1 vendor ทุกภาษาแคบถูกแล้ว (§3) แต่แหล่งยังขัด: `docs/STATUS.md:22` Verified vs `README.md:55,344` still pending (ตรวจซ้ำรอบนี้ยังพบทั้งสามบรรทัด) | `index.html:217` DOM + dictionary `:434,575,716` (ข้อความหน้า) เทียบแหล่งต้นทางข้างต้น |
| **P3 โฮสต์/ช่องติดต่อ/ถอด Draft** | ยังค้าง — `footer.contact` ทุกภาษายังเป็นข้อความเลื่อนประกาศรอ Owner (`index.html:357` DOM, `:483,624,765` dictionary) เอกสารท้ายหน้ายังเป็น path ข้อความ (`:349-352`) และ Draft markers ยังอยู่: meta/title (`:7-8` + dictionary `meta.*` ทุกภาษา), banner (`:36`), badges Pre-release และ footer caption (`:331` + dictionary ทุกภาษา) | ตามบรรทัดอ้างข้างต้น การเคลียร์ P3 จะเปลี่ยน sha ของหน้าและต้องถอดข้อความ Draft ที่แปลแล้วทุกภาษาพร้อมกัน |

## 7. สรุป Verdict

| ขอบเขต | Verdict |
|:--|:--|
| **Draft v3 (sha `5a5336cb…`/`3c8d903a…`/`97d5b498…`) ขอบเขต IP/claims** | **GO** — ไม่มีชิ้นงาน/ชื่อ/asset ต้นแบบ (grep NONE นอกเหนือ favicon data-URI เดิมที่อนุญาต) สีหลักคือโคบอลต์ชุดสร้างเองตาม COLOR-DIRECTION-V3 ไม่ใช่เขียวมิ้นต์ต้นแบบ ข้อความ EN/ZH บนหน้าจริงรักษาขอบเขต Implemented/Pending, E1, D3/D4, Content 1 vendor, Draft, figcaption และ Get-started ตรงต้นฉบับไทยทุกจุดเสี่ยง ป้าย `controls.language.th` ฝั่ง ZH เป็น `泰语` แล้ว H1 คงรูป และคำประกาศคอนโทรลใหม่ไม่ใช่คำอ้าง |
| **เผยแพร่สาธารณะ** | ยัง **NO-GO** จนกว่า P1 (ยืนยันไฟล์ Releases/`SHA256SUMS` จริงวันเผยแพร่), P2 (reconcile R-03 ต้นทางหรือ Owner ยอมรับถ้อยคำแคบโดยชัดแจ้ง) และ P3 (โฮสต์/href/ช่องติดต่อและถอด Draft markers ทุกภาษา) จะเคลียร์ |

หมายเหตุวิธี: การตัดสินภาษา EN/ZH ในรอบนี้มาจาก dictionary ฝังหน้าเทียบ DOM และเส้นทางการสลับภาษาในโค้ด (§1) ไม่ได้อ้างว่าได้เห็นหน้าเรนเดอร์ EN/ZH ในเบราว์เซอร์จริง — หาก CEO ต้องการหลักฐานภาพเรนเดอร์ ให้เป็นรอบ QA แยก

---

*ผู้ตรวจ: ตุลย์ (`@legal-tulya`) · 2026-12-11 · ตรวจบน `website/index.html` sha256 `5a5336c11936dea6f789da3129d1c32775c167897acaddbd49110312ecf73048` และ `website/styles.css` sha256 `3c8d903adf8aa6f3053fadc81cb2cad5d64e03f1bbc8e7866b497f5b4be4c3b8` เทียบ `REFERENCE-IP-GUARDRAIL.md`, รีวิว I18N (G1), รีวิว v2, `WEBSITE-CLAIMS-GUARDRAIL.md`, `COLOR-DIRECTION-V3.md` — กรอบตรวจภายใน ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ การตัดสินเผยแพร่เป็นของ Owner (L5)*

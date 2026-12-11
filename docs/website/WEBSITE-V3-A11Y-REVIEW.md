# WEBSITE V3 — Accessibility Review (WCAG 2.2 AA) · โคบอลต์ + สลับธีมได้ + 3 ภาษา

> **ผู้ตรวจ:** `@accessibility-auditor` (ผู้ตรวจเดิม) · **วันที่ตรวจ:** 2026-12-11 · **ผู้ตรวจรับ:** CEO
> **SHA gate (เริ่ม+จบ — ตรงทั้งสองครั้ง):** `index.html` = `5a5336c11936dea6f789da3129d1c32775c167897acaddbd49110312ecf73048` (1037 บรรทัด) · `styles.css` = `3c8d903adf8aa6f3053fadc81cb2cad5d64e03f1bbc8e7866b497f5b4be4c3b8` (1112 บรรทัด)
> **คำตัดสิน CEO ที่ผูกไว้ก่อนตรวจ:** การห่อสองแถวของ header บนเดสก์ท็อป (waive UI-SPEC-V3 §3.4) ยอมรับได้ถ้าคอนโทรลเข้าถึงด้วยคีย์บอร์ดครบและเนื้อหาไม่ถูกบังจาก offset ที่วัดจริง — ไม่ใช่ข้อ FAIL ในตัวเอง (ตัดสินผลกระทบจริงใน §4)

## สรุปคำตัดสิน: 🟡 GO-MINOR-FIXES (accessibility v3)

**ไม่พบรายการแก้โค้ดเว็บจากหลักฐานที่วัดได้** — contrast ทุกคู่ผ่านทั้งสองธีม (คำนวณเอง), radiogroup ทำงานตาม APG ครบด้วยคีย์บอร์ดจริง, `lang`/title/meta/ประกาศ live region เปลี่ยนตามภาษาถูกต้อง, regression หลัก (nav/คัดลอก/underline/focus/target) ไม่ถดถอยที่ความกว้างวัดได้ · ส่วนที่ทำให้ยังไม่ใช่ GO เต็มคือ **ขอบเขตที่วัดไม่ได้ในรอบนี้เพราะเครื่องมือ CDP browser หลุดการเชื่อมต่อ (paired-offline) และ in-app browser ที่ใช้แทนปรับ viewport ไม่ได้**: แถบมือถือ 320–375px (toggle/N-1 ที่ 375, reflow, ขนาดปุ่มที่จอแคบ), reduced-motion แบบ emulation สด, zoom 200% โดยตรง — ทั้งหมดระบุ NOT VERIFIED รายข้อด้านล่าง ห้ามตีความว่าผ่าน และต้องวัดยืนยันก่อน CEO ปิด §9 ของสเปก (หรือ CEO ยอมรับข้อยกเว้นระดับ L4)

> ความโปร่งใสเครื่องมือ: เซิร์ฟเวอร์พอร์ต 8000 เป็นของ Owner (pid เดิมตั้งแต่ก่อนตรวจ) ผู้ตรวจใช้ร่วมตามคำสั่ง ไม่แตะ/ไม่ปิด — เนื้อหาที่เสิร์ฟ `curl | sha256sum` ตรง gate · การวัดสดใช้ in-app browser ของ OpenCode (หน้าต่าง 1000×700px ปรับขนาดไม่ได้ — ทดลอง `resizeTo` แล้ว innerWidth คง 1000) หลังเสร็จลบค่า theme/lang ที่บันทึกในโปรไฟล์ทดสอบคืนค่าเริ่มต้นแล้ว

---

## 1. Contrast — คำนวณเองทุกคู่จาก token ชุด v3 + ยืนยัน computed จริงทั้งสองธีม

เกณฑ์: ข้อความปกติ ≥4.5 · ใหญ่ ≥3.0 · non-text/focus/boundary ≥3.0 · ค่า computed ที่วัดจริงใน Chrome ตรงกับ hex ที่คำนวณทุกคู่ที่สุ่มตรวจ (accent light `rgb(0,80,179)`, dark `#74ACFF`, stage bg `rgb(5,7,10)` ทั้งสองธีม ฯลฯ)

| กลุ่มคู่ | สว่าง (คำนวณเอง) | มืด (คำนวณเอง) | ผล |
|:--|:--|:--|:--|
| text บน page/panel/soft/panel-2 | 19.22 / 19.22 / 17.87 / 16.46 | 18.92 / 17.34 / 18.15 / 15.60 | ✅ |
| muted บน page/panel/soft/panel-2 (รวม caption/segmented ไม่เลือกบน panel) | 6.76 / 6.76 / 6.29 / 5.79 | 9.08 / 8.32 / 8.71 / 7.49 | ✅ |
| primary (accent) บน page/panel/soft/panel-2/tint; บน hover surface เช่นเดียวกัน | 7.50 / 7.50 / 6.98 / 6.43 / 6.42 | 8.73 / 8.00 / 8.37 / 7.19 / 6.45 | ✅ |
| ปุ่มหลัก ink บน primary / hover / active | 7.50 / 10.16 / 13.04 | 7.97 / 9.70 / 11.54 | ✅ ปุ่มใช้ token hover/active จริง (ไม่ใช่ color-mix แบบเดิมอีก) |
| ปุ่มรอง text-cta: primary บนโปร่ง (page), hover พื้น hover, active text บน panel-2 | 7.50 · 6.43 · 16.46 | 8.73 · 7.19 · 15.60 | ✅ |
| **Segmented ไม่เลือก:** muted บน panel (พื้น track) | 6.76 | 8.32 | ✅ (วัด computed จริงตรง: light `rgb(78,93,108)`/`#4E5D6C`) |
| **Segmented เลือก:** surface-page บน text (พื้นตัวเลือก) | 19.22 | 18.92 | ✅ (วัดจริง light: พื้น `rgb(10,15,22)` ตัวอักษรขาว) |
| Segmented ไม่เลือก+hover: text บน surface-hover | 16.46 | 15.60 | ✅ |
| ขอบ track/ปุ่มรอง `--axis-border-strong` บน page (boundary) | 6.76 | 9.08 | ✅ non-text |
| **Focus outline** primary บน page / panel-2 (+ วัด outline จริงบนปุ่ม segmented: `solid 2px rgb(0,80,179) offset 2px` ฝั่ง light) | 7.50 / 6.43 | 8.73 / 7.19 | ✅ non-text |
| warn-text บน page/panel/soft/panel-2/tint | 6.26 / 6.26 / 5.82 / 5.36 / **5.35** | 10.62 / 9.73 / 10.18 / 8.76 / 7.85 | ✅ **ต่ำสุดของตารางสเปก = warn บน tint 5.35 (light)** |
| ok-text บน page/panel/soft/panel-2/tint | 6.53 / 6.53 / 6.08 / 5.60 / 5.59 | 9.10 / 8.34 / 8.73 / 7.51 / 6.73 | ✅ |
| danger-text บน page/panel/soft/panel-2/tint | 6.57 / 6.57 / 6.11 / 5.63 / 5.62 | 7.64 / 7.00 / 7.32 / 6.30 / — | ✅ |
| คำยักษ์ decorative: primary บน page (56–120px, เกณฑ์ข้อความใหญ่ 3.0; ได้รับยกเว้นในฐานะตกแต่ง aria-hidden แต่ค่าผ่านเกณฑ์ปกติด้วย) | 7.50 | 8.73 | ✅ ไม่พึ่งข้อยกเว้น |
| **Stage:** text หัวข้อขั้น 16px บน stage-bg คงที่ | 18.92 | 18.92 | ✅ |
| **Stage:** muted ข้อความขั้น 14px + figcaption 12.5px | 9.08 | 9.08 | ✅ |
| **Stage:** code 13px | 18.92 | 18.92 | ✅ |
| **Stage:** accent ลูกศรตกแต่ง 20px บน stage-bg | 8.73 | 8.73 | ✅ |
| **Stage:** ตัวเลขวง ink บน accent 14px/700 (ไม่ถึงเกณฑ์ large จึงเทียบ 4.5) | 7.97 | 7.97 | ✅ |
| Stage line ขอบแผง (ตกแต่ง) | 1.55 | 1.55 | ✅ ตามหน้าที่ (ไม่มี interactive ในแผง) |
| (ตรวจกฎห้าม) primary ฝั่งสว่างบน stage-bg | 2.69 | — | ❌ ถ้าใช้ — grep ยืนยันไม่มีการใช้ใน Stage (ใช้ `--axis-stage-accent` คงที่) ✅ ไม่ฝ่าฝืน |

หมายเหตุความถูกต้องของตารางสเปก §6: ตัวเลขที่คำนวณซ้ำตรงกับตารางสเปกทุกคู่หลัก (รวมต่ำสุด warn/tint 5.35) ยกเว้นคู่ tint ฝั่งมืดที่สเปกเว้น "—" แต่คำนวณได้ (ok 6.73, warn 7.85) และ `--axis-blue-tint` **ไม่มี selector ใดใช้จริง** (grep พบเฉพาะนิยาม token 2 จุด) — คู่ต่ำสุดที่เกิดขึ้นจริงบนหน้าคือ warn บน panel-2 โดยสเปกตั้งใจให้ 5.36/5.35 เป็นเพดานเผื่อไว้ ไม่ใช่ FAIL · `--axis-text-faint` (light บนขาว 4.05) ไม่ถูกใช้กับข้อความที่มีความหมายใด (grep การใช้ `var(--axis-text-faint)` = 0) · สีต้องห้ามเดิม (`6a55d6/a78bfa/7c6cf0/1d1145`) grep ใน styles.css = ว่าง (ใน index เหลือเฉพาะบรรทัด favicon เดิมตามข้อยกเว้น §10)

ตัดสินข้อ 1: **✅ PASS** — คู่ต่ำสุดที่มีความหมายและใช้จริงอยู่เหนือเกณฑ์ในทั้งสองธีมโดยมีระยะเหลือ ≥0.85

## 2. Radiogroup APG (ธีม/ภาษา) — ✅ PASS จากคีย์บอร์ดจริง

วัดด้วย Tab/Arrow/Home/End/Space จริงใน Chrome (โฟกัส + `aria-checked`/tabindex/`data-theme`/live region อ่านค่าหลังทุกขั้น):

| แอ็กชัน | ผลวัดได้ |
|:--|:--|
| ตั้งต้น (ล้าง storage, OS มืด) | data-theme=`dark` ตามระบบ, กลุ่มธีม dark checked=true/tabindex=0, กลุ่มภาษา th checked; ปุ่มทุกตัวสูง 44px กว้าง ≥52px |
| ArrowLeft ที่กลุ่มธีม (dark→light) | checked สลับทันที, roving tabindex ย้ายตาม, `data-theme=light`, focus อยู่ปุ่ม light, live region = **"โหมดสว่าง"**, storage บันทึก `light` |
| ArrowRight (light→dark) | กลับมืด, live = "โหมดมืด" |
| Home / End | Home→ตัวแรก (light), End→ตัวสุดท้าย (dark) ทำงานถูกต้อง (APG เสริมจากสเปก) |
| Tab ออกจากกลุ่มธีม | หยุดที่ปุ่มที่เลือกของกลุ่มภาษาเพียงครั้งเดียว (ไม่ใช่ทีละปุ่ม) — roving ถูกต้อง |
| ArrowRight ที่กลุ่มภาษา (th→en) | `html lang=en`, title "AXIS — Draft (not yet published)", meta description อังกฤษ, live = **"English"**, aria-label กลุ่มเป็น Theme/Language, ป้ายปุ่ม endonym คงรูป (ไทย/EN/中文) และ `lang` รายปุ่มคง th/en/zh-Hans |
| สลับธีมขณะอยู่ EN | live = **"Light mode"** (ประกาศภาษาปัจจุบันถูกต้อง) |
| ArrowRight (en→zh) | `html lang=zh-Hans`, title/meta จีน, live = **"中文"**, ชื่อกลุ่ม 主题/语言, ป้ายธีม 浅色/深色 |
| Space ที่ปุ่มภาษาที่เลือก | เลือกซ้ำ/ประกาศซ้ำถูกต้อง ไม่หลุดโฟกัส |
| ArrowLeft ×2 (zh→en→th) คืนค่า | `lang=th`, live = "ภาษาไทย" |

ตัดสิน: **role=radio/aria-checked/roving tabindex ✅ · ลูกศร 4 ทิศมีซ้าย/ขวาใช้จริง (ขึ้น/ลงมี handler ในโค้ด `index.html:978-979` แต่รอบนี้กดซ้าย/ขวาเป็นหลัก — ทิศขึ้น/ลงไม่ได้กดซ้ำแยก ระบุตามจริง) · Home/End/Tab ✅ · ชื่อเข้าถึงได้ทุกภาษา + lang กำกับ ✅ · live region ประกาศทั้งเปลี่ยนธีมและภาษา วัดข้อความจริงได้ทุกภาษา ✅**

หมายเหตุปุ่มคัดลอกต่างภาษา: ใน EN/ZH รอบนี้ clipboard ถูกปฏิเสธโดยเบราว์เซอร์ทดสอบ จึงวัด **ข้อความ fallback แบบเฉพาะภาษา** ได้จริง ("Automatic copy failed…" / "无法自动复制…") ส่วนข้อความสำเร็จเฉพาะภาษา ("Copied"/"已复制") ตรวจจากดิกชันนารีในโค้ด (`index.html:516,657`) ยังไม่ได้ยิน/วัดสดในเซฟนี้ — ไม่นับเป็น FAIL ของ radiogroup (เส้นทาง live region ทำงานทั้งสองแขนง) แต่ระบุเป็น NOT VERIFIED ย่อยใน §6

## 3. ภาษา/title/tree — ✅ PASS (ขอบเขตวัดได้)

- `html lang` เปลี่ยนตรง: th→en→zh-Hans วัดจาก `document.documentElement.lang` ทุกขั้น; `<title>` และ meta description เปลี่ยนตามคีย์ `meta.*` ทุกภาษา (วัดข้อความจริงทั้งสามภาษา)
- H1 ชื่อเดียว "One Axis, Multiple Identities." คงรูปทุกภาษา (ตั้งใจตามหมายเหตุ ก.) และคำยักษ์ AXIS ยังเป็น `<p aria-hidden>` ไม่ใช่ heading — ใน ARIA snapshot ภาษาไทยไม่ปรากฏคำยักษ์เป็นข้อความที่อ่าน และ heading outline เป็น H1 เดียว→H2/H3 ไม่เพี้ยน
- Stage Panel: figure อ่านเรียง 1→2→3 ในทุกภาษาที่วัด (snapshot/ข้อความ figcaption เปลี่ยนตามภาษา: ไทย/อังกฤษ "Example of how AXIS works — illustration only"/จีน) และไม่มี interactive ซ่อนในแผง (คงเดิมจาก v2 ที่วัดไว้ 0 ชิ้น — โครงแผงไม่เปลี่ยนใน v3 นอกจากผูกคีย์ภาษา)
- ข้อความไทยตกค้าง: ไม่ได้ไล่ค้นทั้งหน้าแบบ §9 ข้อ 4 ในรอบนี้ (เครื่องมือค้นที่ 1000px ทำได้บางส่วน) — รายการยกเว้นตามหมายเหตุ ก. ของสเปกยังต้องให้ QA ยืนยันภาพรวม

## 4. Header สองแถว (คำตัดสิน CEO/waive §3.4) — ✅ ผลกระทบจริงยอมรับได้ตามเกณฑ์ที่ตั้ง

ที่ความกว้างวัดได้ 1000px (ช่วง 901–1150): header สูงวัดจริง **113px** (สองแถวตามที่คำนวณในสเปก), กลุ่มคอนโทรลอยู่แถวสอง (`top` ของปุ่ม ≈100px ในกรอบ header) ไม่บัง brand/nav, Tab ถึงครบตามลำดับภาพ (brand→nav 6→ธีม→ภาษา→CTA), `--header-offset` ที่ JS วัดซ้ำ = **129px = 113+16 เป๊ะ** และ computed `scroll-margin-top` ของ section = 129px ตรงกัน — เนื้อหาปลายทางจึงไม่ถูก header บังตามกลไก offset ที่วัดจริง (การคลิก anchor จริงทุกจุดที่ 1000px ไม่ได้กดซ้ำทุก anchor ในรอบนี้) · ที่ 1280px ไม่ได้วัดเพราะหน้าต่างเครื่องมือรอบนี้อยู่ที่ 1000px (แถวเดียวเหนือ 1150px เป็นไปตาม CSS/สเปก แต่จัดเป็น NOT VERIFIED ย่อย) · แถบมือถือ ≤900 ไม่ได้วัดในรอบนี้ (§6)

## 5. Regression (วัดซ้ำเท่าที่เครื่องมือรอบนี้ทำได้)

| จุด | ผลรอบนี้ |
|:--|:--|
| Nav Tab walk (1000px) | brand→nav 6 ลิงก์→ปุ่มธีมที่เลือก→ปุ่มภาษาที่เลือก→ปุ่มหลัก→ปุ่มรอง ถูกต้อง (roving ไม่หยุดทีละปุ่ม) |
| Link underline cues | คงเดิมเชิง CSS (ตรวจโค้ดรอบนี้ไม่ได้เปลี่ยนกฎเส้นใต้) — ไม่ได้วัด computed ใต้ทุกสถานะซ้ำในรอบนี้เพราะธีม/ภาษาสลับหลายรอบ; กฎในไฟล์ยังเป็น underline ถาวรทุกกลุ่ม |
| Focus-visible | outline `2px solid primary offset 2px` วัดบนปุ่ม segmented จริง (light `rgb(0,80,179)`) |
| Copy live region | ไทย: เคยวัด "คัดลอกแล้ว" ในรอบก่อนหน้า (handler เดิม) · รอบนี้ EN/ZH วัดข้อความ fallback เฉพาะภาษาจริง (§2 หมายเหตุ) |
| Target size คอนโทรล | ปุ่มธีม/ภาษาวัดจริงสูง 44px กว้าง 52–53px ทุกปุ่มที่ 1000px |
| Mobile toggle / N-1 / Escape ที่ 375px | **NOT VERIFIED รอบนี้** (เครื่องมือปรับ viewport ไม่ได้ — §6) โค้ด handler ไม่เปลี่ยนพฤติกรรมจากรอบที่เคยผ่าน (ตรวจโค้ด `index.html:856-905` ตรงชุดที่เคยยืนยัน) |
| Reflow 320–375 / reduced-motion สด | **NOT VERIFIED รอบนี้** — โค้ดยังเป็น media 900/720 และบล็อก reduced-motion ท้ายไฟล์ตรงตัว; transitions มีเฉพาะชุดสี/พื้น 0.15s 3 จุดรวม segmented (`styles.css:121,125,329`) |

## 6. รายการ NOT VERIFIED (ห้ามพลอยผ่าน)

1. **แถบมือถือทั้งหมด**: toggle เมนูที่ ≤900px, N-1 โฟกัสปลายทางที่ 375px, ขนาดปุ่ม/การห่อแถวที่ 720/360/320px, reflow ไม่มี overflow ที่ 320–375px ภาษา EN (เคสยาวสุด), header offset ที่แถบ ≤720px — เพราะ CDP browser หลุด (paired-offline ตลอดรอบ) และ in-app browser ปรับขนาดหน้าต่างไม่ได้ (ลอง `resizeTo` แล้ว innerWidth คง 1000)
2. **Screen reader จริงทุกตัว** — ใช้ in-app browser accessibility snapshot/ข้อความใน tree แทนบางส่วนเท่านั้น ไม่ใช่การทดสอบ SR
3. **Safari / Firefox** — โดยเฉพาะ `inert`, `focus({preventScroll})`, roving radiogroup และการอ่าน `aria-checked`
4. **axe-core / Lighthouse** — ไม่ได้รัน (ไม่มีติดตั้ง)
5. **No-JS รันจริง / storage ใช้ไม่ได้จริง** — ตรวจโค้ด: `.site-controls` ซ่อนเมื่อไม่มี `html.js` (`styles.css:306-308`) และทุกการอ่าน storage มี try/catch แยกส่วน แต่ไม่ได้ปิด JS/บล็อก storage รันจริง · ข้อความสำเร็จปุ่มคัดลอก EN/ZH แบบสด (วัดได้เฉพาะ fallback เฉพาะภาษาในรอบนี้)
6. **Zoom 200% โดยตรง, reduced-motion emulation สด, ที่เก็บค่าธีมข้ามรีโหลดแบบ OS สลับฝั่ง** (head script อ่านโค้ดตรงสเปก ใช้ได้เชิงโค้ด แต่ไม่ได้ทดสอบเฟรมแรก/รีโหลดข้าม browser profile)

## สรุปส่ง CEO

Draft v3 **GO-MINOR-FIXES ในมิติ accessibility** โดยไม่มีรายการแก้โค้ดจากหลักฐานที่วัดได้: contrast ต่ำสุดที่ใช้จริงยังผ่านทั้งสองธีม (ต่ำสุดตารางสเปก warn/tint 5.35 คำนวณซ้ำตรง), radiogroup APG ผ่านด้วยคีย์บอร์ดจริงครบทุกทิศที่กดวัด พร้อมประกาศ live region ทุกภาษา, `lang`/title/meta เปลี่ยนถูกต้อง, header สองแถวที่ 1000px มี offset วัดจริง 129px ตรงเป๊ะและคอนโทรล Tab ถึงครบตามเงื่อนไข waive ของ CEO · **Minor ที่เหลือเป็นงานวัดยืนยัน ไม่ใช่แก้โค้ด**: (1) วัดแถบมือถือ 320–375px + toggle/N-1/Escape + offset ≤720px เมื่อ CDP browser กลับมา (2) reduced-motion emulation สด + zoom 200% โดยตรง (3) ข้อความคัดลอกสำเร็จ EN/ZH แบบสด (4) SR จริงหนึ่งตัวก่อนปิด §9 — หาก CEO จะปิดงาน draft โดยยอมรับ NOT VERIFIED เหล่านี้แทน เป็นการตัดสินระดับ L4 ของ CEO เอง บันทึกนี้ไม่ถือว่าส่วนดังกล่าวผ่าน

---
*Accessibility Auditor · 2026-12-11 · คำนวณเองทุกคู่ + วัดเองใน Chrome (in-app browser) — ไม่ได้แก้ `website/*` และไม่ได้ปิดเซิร์ฟเวอร์พอร์ต 8000 ของ Owner · ผู้ตรวจรับ: CEO*

# AXIS Website — UI Spec v2 (สลับสไตล์เฉพาะชั้นนำเสนอ)

> **สถานะ:** สเปก styles.css ฉบับใหม่ที่ล็อกค่าครบ — frontend สร้าง v2 จากไฟล์นี้ไฟล์เดียวได้โดยไม่ต้องเดาค่า · **เจ้าของงาน:** `@nak-aukbaep-ui` (UI Designer) · **ผู้ตรวจ:** CEO (สเปก) → `@legal-tulya` (IP/provenance + Stage ไม่มี claim ใหม่) → frontend สร้าง → `@qa` + `@accessibility-auditor` ตรวจซ้ำด้วยเช็กลิสต์ §8
> **วันที่:** 2026-12-11 · **ขอบเขตงานชุดสเปกนี้:** เขียนเฉพาะเอกสารนี้ — ห้ามแตะ `website/index.html` / `website/styles.css` ในรอบเขียนสเปก (การแก้เว็บจริงเป็นรอบสร้างถัดไปภายใต้ §6)
> **ระดับ:** L2–L3 ภายใต้ทิศทาง Design ที่อนุมัติแล้ว · การเปลี่ยน brand identity หลักเป็น L5 — v2 **คงฐาน violet เดิมทุกตัว** เสริมเฉพาะ Stage Panel / pill / type ของ Hero ตามหลักการที่แปลงแล้ว (§1)
> **แทนที่:** `WEBSITE-UI-SPEC.md` (v1) เฉพาะส่วนสไตล์ (§2 token เพิ่ม stage, §3 type ของ Hero, §5.1 Hero, §6.1/§6.2 สถานะปุ่ม, §1.4 radius การ์ด, §10 เช็กลิสต์) — ส่วนที่ v1 ผ่านการตรวจแล้วและ v2 ไม่ระบุให้เปลี่ยน ให้ยึด v1 ต่อ (ลำดับส่วน, พฤติกรรม, motion, JS)
> **ไฟล์ต้นทางที่ตรวจ sha256 แล้วตอนเริ่มงาน:** `REFERENCE-MAUSBOT-DECONSTRUCTION.md` `36c1be5b…` · `REFERENCE-IP-GUARDRAIL.md` `03471e54…` · `WEBSITE-UI-SPEC.md` `00064da1…` · `WEBSITE-COPY.md` `5dba18c0…` · `website/index.html` `9e539566…` (407 บรรทัด) · `website/styles.css` `6f3ca4d1…` (920 บรรทัด) — ค่า sha เต็มให้ผู้ตรวจเทียบจากไฟล์จริง

## 0. กติกาการใช้เอกสารนี้

1. ค่าทุกตัวเป็นค่าบังคับ (บังคับ = QA ตัดสินไม่ผ่านถ้าต่าง) เว้น §9 ที่ระบุชัดว่าเปิดไว้
2. ข้อความทุกคำบนหน้าเว็บยึด `WEBSITE-COPY.md` เท่านั้น — สเปกนี้ห้ามเพิ่มข้อความ/ตัวเลข/claim ใหม่ ยกเว้นข้อความกำกับใน Stage Panel ที่ล็อกไว้ใน §4.2 และผูกกับแหล่งใน COPY ทีละคำ
3. ห้ามโหลดฟอนต์/รูป/ไอคอน/script/gradient asset จากภายนอก ห้าม `@font-face` ห้าม framework ห้าม build step (คงกติกา v1 §0.4)
4. คง breakpoints เดิม `>900px` / `721–900px` / `≤720px` — v2 ไม่เพิ่ม breakpoint ใหม่ (เหตุผล: ชุดเดิมผ่าน QA/A11y แล้ว การเพิ่มค่าจะเพิ่มพื้นผิว regression โดยไม่มีประโยชน์ที่วัดได้)
5. คงพฤติกรรมที่ห้ามถดถอยจาก WAVE3-QA-REVERIFY + WAVE3-A11Y-REVERIFY: nav toggle (`aria-expanded`/`aria-controls`/`hidden`/`inert`/Escape คืน focus), ปุ่มคัดลอก 3 บล็อก + `aria-live`, เส้นใต้ลิงก์ถาวร, focus-visible outline — รายข้อใน §5/§8

---

## 1. Provenance — แยก "สังเกต" ออกจาก "ตัดสินใจสร้างใหม่" ตาม REFERENCE-IP-GUARDRAIL §4

| # | หลักการที่สังเกตจากเว็บอ้างอิง (บรรยายเชิงนามธรรม ไม่คัดข้อความ/ค่า) | การตัดสินใจสร้างใหม่ของ AXIS |
|:-:|:--|:--|
| 1 | จอแรกควรรวมพาดหัวสั้นจัดกึ่งกลางเข้ากับหลักฐานของผลิตภัณฑ์ในจอเดียวกัน แทนการให้ผู้อ่านเลื่อนไปหาหลักฐานเอง | Hero คงพาดหัวกึ่งกลางเดิม แล้ววาง **Stage Panel** (สร้างด้วย HTML/CSS ของ AXIS เอง) ใต้แถว CTA ทันที (§4) เนื้อหาเป็นขั้นตอนงานแรกจริงจาก COPY ไม่ใช่ภาพจำลองหน้าตาแอปของต้นแบบ |
| 2 | ปุ่มคู่ใน Hero ควรสูงเท่ากันและแยกชั้นกันชัดด้วยพื้นทึบเทียบขอบโปร่ง โดยไม่ต้องพึ่งสีสด | คงปุ่มหลักพื้น `--accent` (violet เดิม) และแปลงลิงก์รองเดิมให้เป็น **pill ขอบโปร่ง** ด้วย CSS อย่างเดียว (§6.2 v2) — ปลายทางเดิมเป๊ะ: หลัก → `#get-started`, รอง → `#status` ไม่มี CTA แข่งเพิ่ม |
| 3 | โทนรวมควรเป็นพื้น/ผิว/เส้น/ข้อความรองที่เป็นกลาง และให้สีแบรนด์โผล่เฉพาะจุด nhấn | คง palette violet เดิมของแอปทุกตัว (§2) — สีแบรนด์ใช้เฉพาะปุ่มหลัก/ลิงก์/focus/คำยักษ์ตกแต่ง · **ปฏิเสธสีเขียวของต้นแบบโดยสิ้นเชิง** (ทั้งเป็น accent และเป็นข้อความ) |
| 4 | ตัวอักษรชื่อแบรนด์ขนาดมหาศาลทำหน้าที่เป็นภาพจำของจอแรกได้โดยไม่ต้องใช้รูปถ่าย | แปลงเป็น **คำว่า `AXIS` แบบนิ่ง** ขนาด `clamp(56px,12vw,120px)` สี `--accent` ไม่มีแถวคำวิ่งวน ไม่มีรูปประกอบลอย ไม่มี animation และเป็น `aria-hidden` ตกแต่งอย่างเดียว ไม่ใช่ heading แทน H1 (§3) |
| 5 | แผงตัวอย่างที่สร้างด้วยโค้ดและกำกับชัดว่าเป็นตัวอย่าง จะซื่อสัตย์กว่าภาพถ่ายหน้าจอ | Stage Panel เป็น `figure` + `figcaption` กำกับว่าเป็นตัวอย่างขั้นตอนการทำงาน (§4.2) — หลัก anti-fake เดียวกับที่หน้า AXIS ใช้กับส่วน Status อยู่แล้ว |
| 6 | Header แบบ sticky กึ่งโปร่งพร้อมลิงก์แบนเป็นแพทเทิร์นที่ผู้ใช้คุ้นเคย | ยืนยันทิศเดิมของ AXIS: sticky สูง **56px** (ตัดสินใน §5) พื้นกึ่งโปร่งใต้ `@supports` — ไม่เพิ่มปุ่ม/ป้าย/ตัวเลขใดใน header |
| 7 | พาดหัวควรใหญ่และกระชับขึ้นเล็กน้อยโดยยังอ่านจบใน 1–2 บรรทัด | H1 ขยับเพดาน `48px → 52px` (สูตรใหม่ §3) เหตุผลคืออารมณ์ "เวทีพาดหัว" ตามหลักการข้อ 1 ไม่ใช่การคัดขนาดจากต้นแบบ |
| 8 | Hover ควรเปลี่ยนสี/พื้นเท่านั้น ไม่ขยับตำแหน่ง (กัน layout shift) | คง motion ชุดเดิมของ v1: `transition` เปลี่ยนสี/พื้น/ขอบ 0.15s เท่านั้น ไม่มี animation ใหม่ทั้งหน้า (§5) |
| 9 | ลำดับส่วนแบบเปิดด้วยพาดหัว → หลักฐาน → เหตุผล เป็นจังหวะการเล่าที่อ่านง่าย | คงลำดับส่วนเดิมของ AXIS ทั้งชุด (Hero → What → How → Who → Status → Get started → FAQ → CTA ท้ายหน้า → Footer) — ไม่สลับ ไม่เพิ่มส่วนราคา/สถิติ/ป้ายใด |
| 10 | พฤติกรรมที่ต่ำกว่ามาตรฐานของเรา (เป้าแตะเล็ก, สลับคำอัตโนมัติ) ไม่ควรหยิบตาม | ปฏิเสธทั้งหมด: ทุก element โต้ตอบได้ ≥44px (ปุ่มคู่ 48px) · ไม่สลับคำพาดหัวอัตโนมัติ (H1 ข้อความเดิมตายตัว) · ไม่มีปุ่มสลับธีมเพิ่มในรอบนี้ (คง `prefers-color-scheme` ตาม v1) |
| 11 | แผงตัวอย่างคงพื้นมืดแม้หน้าในโหมดสว่างช่วยให้หลักฐานแยกจากพื้นหน้า | Stage Panel ของ AXIS ใช้ --stage-bg มืดคงที่ทั้งสองธีม (§2.1) เนื้อหา/ข้อความ/โค้ดทั้งหมดสร้างเองใน §4.2 |
| 12 | ภาษารูปทรงแยกบทบาท (ปุ่มมนสุด การ์ดมนกลาง ขอบเส้นบาง) อ่านโครงสร้างได้โดยไม่ต้องใช้รูป | ใช้ token radius ของ AXIS ใน §2.2 (pill 999 / การ์ดและแผง 16 / code 10) เป็นระบบของ AXIS ไม่คัดโค้ดจากต้นแบบ |

**ประโยคยืนยันบังคับ (REFERENCE-IP-GUARDRAIL §4.2 — วางในเอกสารนี้ ไม่ใช่บนหน้าเว็บ):**

> งานออกแบบนี้สร้างใหม่โดย AXIS จากหลักการเชิงนามธรรมที่สังเกตจากเว็บอ้างอิงที่เปิดเผยสาธารณะ ไม่ได้คัดลอกโค้ด ข้อความ รูปภาพ ไอคอน โลโก้ มาสคอต ไฟล์ฟอนต์ หรือ asset ใดจากเว็บอ้างอิง และไม่ได้ใช้ชื่อเว็บอ้างอิงบนหน้าเว็บจริง

หมายเหตุทิศทางที่ v2 ตัดสินชัด (ผู้ตรวจ IP ให้ยืนยัน): (ก) ลิงก์รองใน COPY ระบุให้เป็น "ลิงก์ข้อความธรรมดา ไม่ใช่ปุ่ม" — v2 คงสถานะนั้นในระดับองค์ประกอบ (ยังเป็น `<a class="text-cta">` ไม่ใช่ `<button>`) และเปลี่ยนเฉพาะการตกแต่งเป็น pill ขอบโปร่งตามโจทย์รอบนี้ ปลายทาง/ข้อความเดิมทุกตัว (ข) เอกสาร deconstruction เสนอ Stage ใต้ code block แต่โจทย์รอบนี้ล็อกให้ **ใต้ CTA** — v2 ยึดโจทย์รอบนี้ และ code block เดิมอยู่ใต้ Stage ต่อ (ลำดับ §4.1)

---

## 2. Design Tokens v2 — ค่าคอนกรีตทุกตัว

token เดิมทุกตัวคงค่า hex เดิมเป๊ะ (ความต่อเนื่องกับ `solocorp_app` และตัวเลข contrast ที่ตรวจผ่านแล้วใน WAVE3) — เพิ่มเฉพาะกลุ่ม stage + radius + shadow ของแผงตัวอย่าง frontend ห้ามแก้ค่าในตารางนี้ ห้ามพิมพ์ hex ลอยใน selector อื่นนอกจากต้องอ้าง token สำหรับสีที่มีความหมาย (เส้นตกแต่ง Stage ใช้ `--stage-line` ตามตาราง)

```css
:root {
  color-scheme: light dark;
  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", "Garuda", sans-serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, Consolas, "JetBrains Mono", monospace;

  /* คงเดิมจาก v1 §2 — ห้ามแก้ hex */
  --bg: #ffffff;
  --bg-soft: #f7f7f7;
  --panel: #ffffff;
  --panel-2: #f0f0f1;
  --line: #e5e5e7;
  --line-soft: #ececee;
  --text: #101012;
  --muted: #5f5f63;
  --faint: #8e8e93;
  --hover: #f0f0f1;
  --accent: #6a55d6;
  --accent-2: #7c6cf0;
  --accent-ink: #ffffff;
  --ok: #16a34a;
  --ok-text: #15803d;
  --warn: #b45309;
  --bad: #b91c1c;
  --panel-shadow: 0 2px 14px rgba(16, 16, 20, 0.07);

  /* ใหม่ v2 — Stage Panel คงมืดทั้งสองธีม ใช้ค่าคงที่ ไม่ผูก --accent/--text ของธีม */
  --stage-bg: #0b0b0d;
  --stage-text: #fcfcfc;
  --stage-code: #fcfcfc;
  --stage-muted: #9e9e9e;
  --stage-accent: #a78bfa;
  --stage-accent-ink: #1d1145;
  --stage-line: #26262b;
  --stage-shadow: 0 18px 48px rgba(16, 16, 20, 0.18);

  /* ใหม่ v2 — radius เป็น token (ค่าตามตาราง §2.2) */
  --radius-pill: 999px;
  --radius-card: 16px;
  --radius-panel: 16px;
  --radius-code: 10px;
  --radius-mark: 16px;
  --radius-small: 8px;
  --radius-inline: 6px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #000000;
    --bg-soft: #0a0a0b;
    --panel: #111113;
    --panel-2: #1c1c1f;
    --line: #26262b;
    --line-soft: #1e1e22;
    --text: #fcfcfc;
    --muted: #9e9e9e;
    --faint: #767676;
    --hover: #1e1e21;
    --accent: #a78bfa;
    --accent-2: #7c6cf0;
    --accent-ink: #1d1145;
    --ok: #4ade80;
    --ok-text: #4ade80;
    --warn: #e3b341;
    --bad: #f06a6a;
    --panel-shadow: 0 8px 30px rgba(0, 0, 0, 0.45);
    /* stage tokens ไม่ประกาศซ้ำใน dark — ค่าคงที่จาก :root ใช้ทั้งสองธีมโดยเจตนา */
    --stage-shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
  }
}
```

### 2.1 ตาราง stage tokens (ใช้เฉพาะใน Stage Panel)

| Token | ค่า (ทั้งสองธีม) | ใช้กับ | ห้ามใช้กับ |
|:--|:--|:--|:--|
| `--stage-bg` | `#0B0B0D` | พื้น Stage Panel | พื้น body/การ์ดทั่วไป |
| `--stage-text` | `#FCFCFC` | หัวข้อขั้นในแผง | — |
| `--stage-muted` | `#9E9E9E` | ข้อความขั้น/figcaption ในแผง | ข้อความนอกแผง (นอกแผงใช้ `--muted`) |
| `--stage-accent` | `#A78BFA` | วงหมายเลขขั้น (พื้น) · ลูกศรคั่นขั้น | ข้อความปกติบนพื้นสว่าง · ห้ามแทนด้วย `--accent` ในธีมสว่าง (ดู §7) |
| `--stage-accent-ink` | `#1D1145` | ตัวเลขบนวงพื้น `--stage-accent` | — |
| `--stage-code` | `#FCFCFC` | ส่วน flag ในข้อความขั้นที่ 3 | — |
| `--stage-line` | `#26262B` | ขอบแผง + เส้นคั่นตกแต่งในแผง | ขอบ element โต้ตอบได้ (ไม่มี interactive ในแผง — §4.2) · ข้อความทุกชนิด |
| `--stage-shadow` | light `0 18px 48px rgba(16,16,20,.18)` · dark `0 18px 48px rgba(0,0,0,.45)` | เงา Stage Panel เท่านั้น | การ์ด/ขั้น/แผงสถานะ (คง `box-shadow: none`) |

ตัดสินใจสำคัญ: ในแผงมืด **ห้ามใช้ `var(--accent)`** เพราะธีมสว่าง `--accent #6A55D6` บน `--stage-bg` = 3.64:1 ตกเกณฑ์ข้อความปกติ — แผงจึงใช้ค่าดาร์กคงที่ `#A78BFA` (7.23:1) ทั้งสองธีม และนี่คือเหตุผลที่ stage tokens แยกชุด ไม่ใช่การเปลี่ยนสีแบรนด์

### 2.2 Radius / shadow / spacing ที่เปลี่ยนจาก v1

| รายการ | v2 (บังคับ) | v1 เดิม | เหตุผล |
|:--|:--|:--|:--|
| การ์ด What (`.card`) · ขั้น How (`.step-card`) · แผง Status (`.status-panel`) | `border-radius: var(--radius-card)` = **16px** | 14px | อารมณ์มนกลางตามหลักการข้อ 1/§2 ของตาราง provenance โดยยังเป็นค่าของ AXIS |
| Stage Panel | `border-radius: var(--radius-panel)` = **16px** + `box-shadow: var(--stage-shadow)` (เงาเดียวของทั้งหน้า) | ไม่มี | แผงหลักฐานเป็นจุดโฟกัสเดียวของจอแรก เงาจึงมีงบเฉพาะจุดนี้ |
| ปุ่มทุกชนิด/ pill / badge / skip link | `var(--radius-pill)` 999px (คงเดิม) | 999px | — |
| code block | `var(--radius-code)` 10px (คงเดิม) | 10px | — |
| ปุ่มคัดลอก · brand mark ใน nav/footer (32px) | `var(--radius-small)` 8px (คงเดิม) | 8px | — |
| brand mark ใหญ่ใน Hero (`.hero-mark`) | **ลบ selector ทิ้งทั้งไฟล์** (องค์ประกอบถูกแทนด้วยคำยักษ์ §4) | 16px | ไม่ใช้โค้ดซ้ำสองชั้น (กล่อง A + คำ AXIS) ให้รกจอแรก |
| `<code>` inline ทั่วไป | `var(--radius-inline)` 6px (คงเดิม) | 6px | — |
| การ์ดทั่วไป shadow | `none` ทุกสถานะ (คงเดิม) | none | hover ห้าม lift |
| Hero padding | `padding-block: 48px 40px` ทุกขนาดจอ | desktop 64/48 · mobile 48/40 | จังหวะแน่นใน Hero ตามหลักการ "แน่นใน hero โปร่งในเนื้อหา" — เวทีคำยักษ์กินพื้นที่เอง ไม่ต้องเผื่อบน 64px |
| Spacing scale กลาง | คง `4·8·12·16·24·32·48·64·96` และระยะ section อื่นทุกตัว | เท่าเดิม | ลด regression |

---

## 3. Type Scale v2 — System Stack เท่านั้น

ห้าม `@font-face` / ฟอนต์ภายนอก / Inter — stack เดิมเป๊ะ: `--font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", "Garuda", sans-serif` · `--font-mono: ui-monospace, "SF Mono", Menlo, Consolas, "JetBrains Mono", monospace`

| บทบาท | v2 (บังคับ) | ต่างจาก v1 |
|:--|:--|:--|
| **คำยักษ์ AXIS ตกแต่ง** (`.axis-stage-word`) | `font-size: clamp(56px, 12vw, 120px)` · น้ำหนัก **800** · `line-height: 1` · `letter-spacing: -0.03em` · สี `var(--accent)` · `margin: 0 0 8px` · `text-align: inherit` (กึ่งกลางตาม Hero) | ใหม่ · เป็น `<p aria-hidden="true">AXIS</p>` **ไม่ใช่ heading** ห้ามใช้ `<h1>`/`<h2>` แทน H1 จริง · ที่จอ 360px วัดได้ 56px (ค่าต่ำสุด clamp) ไม่ล้น · แม้ตกแต่งและได้รับยกเว้นเกณฑ์ข้อความ แต่ค่าสีผ่านเกณฑ์ข้อความใหญ่ทั้งสองธีมอยู่แล้ว (§7) |
| **H1 Hero** (`.hero h1` / `h1`) | `clamp(34px, 5.5vw, 52px)` · 650 · lh **1.1** · `letter-spacing: -0.02em` · `--text` · `margin: 0 0 16px` · คง `lang="en"` ที่ตัว `<h1>` | เพดาน 48→52px, floor 32→34px, lh 1.15→1.1 · ที่จอ 360px วัดได้ **34px** (floor) — เช็กลิสต์ §8 ใช้ค่านี้แทนค่า 32px ของ v1 |
| Lead ใต้ H1 | 20px (≤720px: 18px) / 400 / 1.55 / `--muted` (คงเดิม) | — |
| H2 / H3 / body / small / caption / eyebrow / mono / nav / ปุ่ม / footer | คงตาราง v1 §3.1 ทั้งชุดทุกตัว (รวมปุ่มหลัก 15px/600) ยกเว้นแถวปุ่มรอง §6.2 v2 | ยกเว้นที่ระบุ |
| ปุ่มรอง (`.text-cta` รูป pill v2) | **15px/600/1.4** (เท่าปุ่มหลัก เพื่อให้คู่สูงเท่ากันอ่านเป็นคู่เดียวกัน) | จาก 16px/600 |

กฎคงเดิม: น้ำหนักข้อความที่มีความหมายห้ามต่ำกว่า 400 · `overflow-wrap: anywhere` เฉพาะคำยาว/code inline · H1 มีเพียงตัวเดียวต่อหน้า

---

## 4. Hero + Stage Panel

### 4.1 โครง Hero v2 (ลำดับบังคับ — เปลี่ยนจาก v1 เฉพาะข้อ 1 และ 6)

1. คำยักษ์ตกแต่ง `.axis-stage-word` (แทน `.hero-mark` เดิมในตำแหน่งเดียวกัน)
2. Eyebrow pill `.badge.hero-pill` (คงเดิมเป๊ะ)
3. H1 `One Axis, Multiple Identities.` (คงเดิม, `lang="en"`)
4. Lead ไทย (คงเดิม)
5. แถว CTA `.hero-cta`: ปุ่มหลัก `.btn-primary` → `#get-started` + ปุ่มรองขอบโปร่ง `.text-cta` → `#status` (ปลายทาง/ข้อความเดิม จงใจไม่เพิ่ม CTA ที่สาม)
6. **Stage Panel** `.stage-panel` (ใหม่ — §4.2)
7. Code block `.codeblock.hero-codeblock` (คงเดิมเป๊ะ รวมปุ่มคัดลอก + live region)
8. `.code-caption` (คงเดิม)

ระยะล็อก: `.hero { padding-block: 48px 40px }` · `.axis-stage-word { margin: 0 0 8px }` · `.hero-pill { margin: 0 0 16px }` (คงเดิม) · `.hero-cta { margin-bottom: 0 }` (เปลี่ยนจาก 32px) · `.stage-panel { margin: 32px auto 0 }` · `.hero-codeblock { margin-top: 32px }` (เดิมไม่มี margin-top — เพิ่มโดยเติมกฎใน selector เดิม) · `.code-caption { margin-top: 8px }` (คงเดิม)

### 4.2 Stage Panel — สเปกเต็ม (สร้างด้วย HTML/CSS ของ AXIS เอง ห้ามภาพ/ไอคอน)

**markup ที่ frontend ต้องวางตรงตัว** (วางระหว่าง `.hero-cta` กับ `.hero-codeblock` ภายใน `.reading.hero-inner`):

```html
<figure class="stage-panel">
  <div class="stage-steps">
    <div class="stage-step">
      <span class="stage-step-number" aria-hidden="true">1</span>
      <p class="stage-step-title">บรีฟงาน</p>
      <p class="stage-step-text">บรีฟงานครั้งเดียว</p>
    </div>
    <span class="stage-arrow" aria-hidden="true">→</span>
    <div class="stage-step">
      <span class="stage-step-number" aria-hidden="true">2</span>
      <p class="stage-step-title">ไฟล์จริง + SHA-256</p>
      <p class="stage-step-text">คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก</p>
    </div>
    <span class="stage-arrow" aria-hidden="true">→</span>
    <div class="stage-step">
      <span class="stage-step-number" aria-hidden="true">3</span>
      <p class="stage-step-title">ให้คนรีวิว</p>
      <p class="stage-step-text">ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ และระบุ <span class="stage-step-code">human_review_required: true</span></p>
    </div>
  </div>
  <figcaption class="stage-caption">ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง</figcaption>
</figure>
```

**ที่มาของข้อความในแผง (ทุกถ้อยคำหยิบจาก COPY เดิม — ห้ามแต่งเพิ่ม):**

| ข้อความในแผง | แหล่งใน WEBSITE-COPY.md |
|:--|:--|
| หัวข้อ "บรีฟงาน" (ขั้น 1) | `COPY:41` ตัดจาก "บรีฟงานครั้งเดียว" |
| "บรีฟงานครั้งเดียว" (ขั้น 1) | §2 Hero lead: "บรีฟงานครั้งเดียว งานมีเจ้าของเป็นแผนก…" |
| หัวข้อ "ไฟล์จริง + SHA-256" (ขั้น 2) | `COPY:41` "ไฟล์จริง" + `COPY:94` "SHA-256 ของไฟล์ร่างแรก" |
| "คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก" (ขั้น 2) | §4 ขั้นที่ 3 — เป็น substring ตรงต้นฉบับ `COPY:94` |
| หัวข้อ "ให้คนรีวิว" (ขั้น 3) | `COPY:93` "…แล้วให้คนรีวิว" |
| "ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้" + `human_review_required: true` (ขั้น 3) | §4 ขั้นที่ 3 · §8 FAQ ข้อ 2 — เป็น substring ตรงต้นฉบับ `COPY:94` ตามลำดับ |
| figcaption "ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง" | ข้อความกำกับใหม่เฉพาะกิจตามโจทย์รอบนี้ — เป็นคำกำกับสถานะ ไม่ใช่ claim เชิงข้อเท็จจริง · Legal ตรวจยืนยันข้อความนี้ในรอบตรวจสเปก |

ห้ามมีในแผง: ตัวเลขผลลัพธ์/สถิติ/เวลา/จำนวนผู้ใช้ · คำรับประกัน · ลิงก์/ปุ่ม/element โต้ตอบได้ทุกชนิด (กัน `--stage-line` ที่ contrast ต่ำไม่กลายเป็นขอบของปุ่ม และกันพฤติกรรม JS ไปเกี่ยวแผง) · `<code>` เปลือย (ใช้ `.stage-step-code` แทน เพราะ `<code>` ทั่วไปมีพื้นสว่างของตัวเอง)

**สไตล์บังคับ (ค่าครบ สร้างต่อได้ทันที):**

```css
.stage-panel {
  max-width: 740px;
  margin: 32px auto 0;
  padding: 24px;
  background: var(--stage-bg);
  border: 1px solid var(--stage-line);
  border-radius: var(--radius-panel);
  box-shadow: var(--stage-shadow);
  color: var(--stage-text);
  text-align: left;
}
.stage-steps {
  display: grid;
  grid-template-columns: 1fr auto 1fr auto 1fr;
  align-items: start;
  gap: 16px;
}
.stage-step { min-width: 0; }
.stage-step-number {
  display: flex; align-items: center; justify-content: center;
  width: 32px; height: 32px; margin-bottom: 12px;
  border-radius: 50%;
  background: var(--stage-accent); color: var(--stage-accent-ink);
  font-size: 14px; font-weight: 700; line-height: 1.4;
}
.stage-arrow { margin-top: 6px; color: var(--stage-accent); font-size: 20px; line-height: 1.4; }
.stage-step-title { margin: 0 0 4px; color: var(--stage-text); font-size: 16px; font-weight: 650; line-height: 1.4; }
.stage-step-text { margin: 0; color: var(--stage-muted); font-size: 14px; font-weight: 400; line-height: 1.55; overflow-wrap: anywhere; }
.stage-step-code { font-family: var(--font-mono); font-size: 13px; color: var(--stage-code); background: transparent; border: 0; padding: 0; }
.stage-caption { margin: 16px 0 0; padding-top: 12px; border-top: 1px solid var(--stage-line); color: var(--stage-muted); font-size: 12.5px; font-weight: 400; line-height: 1.5; }
```

กฎประกอบ: `figure` มี margin ค่าเริ่มต้นของเบราว์เซอร์ — กฎ `.stage-panel` ด้านบนทับเป็น `margin: 32px auto 0` บังคับ (ห้ามพึ่งค่าเริ่มต้น) · แผงอยู่ภายใน `.reading` จึงกว้างสุด 740px เท่าคอลัมน์อ่าน ไม่ใช่เต็ม `container` · ไม่มีพื้นผิวขั้นย่อย (ขั้นโปร่งบนพื้นแผง คั่นด้วยลูกศร/เส้นตกแต่ง)

**Responsive ของแผง:** ที่ `≤720px` ให้ `.stage-panel { padding: 16px }` · `.stage-steps { grid-template-columns: 1fr; gap: 12px }` · `.stage-arrow { display: none }` · `.stage-step + .stage-arrow + .stage-step` ไม่ใช้ — แทนด้วย `.stage-step:not(:first-child) { border-top: 1px solid var(--stage-line); padding-top: 12px }` เฉพาะช่วง ≤720px · ที่ 721–900px ใช้โครง 3 คอลัมน์แบบ desktop (แผงแคบสุด ~672px ตัวข้อความขั้นที่ 2 ยาวสุดยังพอ) · ห้าม horizontal scroll จากแผงที่ 360/320px (count วงหมายเลขเป็นลำดับขั้น ไม่ใช่ตัวเลขผลลัพธ์ — อนุญาตเฉพาะ `1/2/3` ตาม markup ข้างบน)

### 4.3 ปุ่มคู่ Hero v2

| | ปุ่มหลัก `.btn-primary` (คงเดิมทุกสถานะ) | ปุ่มรอง `.text-cta` (แปลงเป็น pill ขอบโปร่ง) |
|:--|:--|:--|
| องค์ประกอบ | `<a class="btn-primary" href="#get-started">เริ่มต้นใช้งาน</a>` | `<a class="text-cta" href="#status">อ่านสถานะจริงและข้อจำกัด</a>` (คง class/element เดิมเป๊ะ — เปลี่ยนเฉพาะ CSS) |
| พื้น/ขอบ | `background: var(--accent); border: 1px solid var(--accent); color: var(--accent-ink)` | `background: transparent; border: 1px solid var(--muted); color: var(--accent)` |
| ขนาด | `min-height: 48px; padding: 12px 24px; border-radius: var(--radius-pill); font-size: 15px; font-weight: 600; line-height: 1.4; display: inline-flex; align-items: center; justify-content: center; gap: 8px; text-decoration: none` | ค่าเดียวกันทุกตัวของปุ่มหลัก (สูง 48px เท่ากันเป๊ะ) ยกเว้น `text-decoration: underline; text-underline-offset: 4px` (คงพฤติกรรมเส้นใต้ถาวรที่ WAVE3 ยืนยันแล้ว — ห้ามถอด) |
| Hover | ม่าน 12% เดิม (`color-mix` บน `--text`) | `background: var(--hover); color: var(--accent); border-color: var(--muted)` + เส้นใต้คงเดิม · ไม่ขยับตำแหน่ง |
| Focus-visible | `outline: 2px solid var(--accent); outline-offset: 2px` + ม่าน 12% (เดิม) | `outline: 2px solid var(--accent); outline-offset: 2px` + เส้นใต้คงเดิม |
| Active | ม่าน 18% (เดิม) | `background: var(--panel-2); color: var(--text)` + เส้นใต้คงเดิม |
| ≤720px | กว้างเต็มแถว (กฎเดิม `.hero-cta .btn-primary`) | กว้างเต็มแถวด้วย (กฎเดิม `.hero-cta .text-cta` ใช้ต่อ ห้ามเปลี่ยน selector) ข้อความกึ่งกลาง |

แยกชั้นด้วยพื้นทึบเทียบขอบโปร่ง + ขอบ `--muted` (contrast กับพื้นหน้า 6.36:1 light / 7.84:1 dark ผ่านเกณฑ์ non-text) — ไม่ใช่สีอย่างเดียว และปุ่มพื้น accent ยังมีเพียง 2 ตำแหน่งเดิม (Hero + CTA ท้ายหน้า)

---

## 5. Component Mapping ครบทุกส่วน (selector ที่มีอยู่เดิมใน index.html/styles.css)

คอลัมน์ "การตัดสิน" คือคำสั่งสร้าง v2 — `คงเดิม` = ใช้กฎ/ตัวเลข v1 ต่อเป๊ะ · `แก้ค่า` = เปลี่ยนเฉพาะค่าที่ระบุ · `ลบ` = ถอดออกจากไฟล์ · `ใหม่` = selector ใหม่ใน §4.2

| ส่วน | Selector/class ที่มีอยู่ | การตัดสิน v2 |
|:--|:--|:--|
| ฐาน | `:root` (light) + `@media (prefers-color-scheme: dark) :root` | แก้ค่า: เพิ่มกลุ่ม stage + radius ตาม §2 (ค่าเดิมทุกตัวไม่แตะ) |
| ฐาน | `*`, `body`, `h1,h2,h3,p,ul,ol` margin | คงเดิม |
| ฐาน | `a`, `summary` transition | คงเดิม (ชุด transition เดียวของทั้งหน้า) |
| Focus กลาง | `a:focus-visible, button:focus-visible, summary:focus-visible` · `main:focus` · `.codeblock pre:focus-visible` | คงเดิมทุกตัว — ห้ามแก้ outline/offset |
| a11y | `.visually-hidden, .sr-only`, `.skip-link`, `.skip-link:focus` | คงเดิมเป๊ะ (skip link คือ Tab แรก) |
| โครง | `.container`, `.reading`, `section` (+`scroll-margin-top: 72px`), `.eyebrow`, `h2`, `.section-lead` | คงเดิม (section padding 64/48px — Hero แยกกฎต่างหาก §4.1) |
| Draft | `.draft-banner` | คงเดิมเป๊ะ — ห้ามแก้ข้อความ/สี/ตำแหน่ง (เครื่องหมาย Draft ห้ามแตะ) |
| **Nav** | `.site-header` | คงเดิม + ล็อกความสูง **56px** (`min-height: 56px` เดิม) — **ตัดสินไม่ใช้ 64px**: (1) ค่าเดิมสอบผ่าน QA วัดจริงและ `scroll-margin-top: 72px` (=56+16) ผูกกับค่านี้อยู่แล้ว เปลี่ยนเป็น 64 ต้องไล่แก้/ตรวจซ้ำทุก anchor โดยไม่มีประโยชน์ที่วัดได้ (2) แถวเดิมจุ brand-mark 32px + ลิงก์สูง 44px พอดี ไม่เบียด · พื้นกึ่งโปร่ง `@supports` + `backdrop-filter: blur(8px)` คงเดิม |
| Nav | `.header-inner`, `.brand`, `.brand-mark` (32px, radius 8), `.brand-text`, `.badge--header` (+ ซ่อน ≤720px) | คงเดิม — เปลี่ยนเฉพาะ radius ให้อ้าง `var(--radius-small)` ค่าเท่าเดิม |
| Nav | `.site-nav`, `.nav-menu-button` (`display:none` บน desktop), `.nav-menu-icon`, `.nav-list`, `.nav-list[hidden]`, `.nav-link` (+`:hover`, `[aria-current="page"]`, `:active`) | คงเดิมทุกพฤติกรรม/เส้นใต้ถาวร — ห้ามแตะ `aria-*`/JS hooks · เฉพาะ ≤900px (`html.js .nav-menu-button` 44×44 ขอบ `--muted` radius 8) คงเดิม |
| Hero | `.hero`, `.hero-inner` | แก้ค่า: `.hero` padding เป็น `48px 40px` ทุกจอ (§2.2) · `.hero-inner` คงกึ่งกลาง |
| Hero | `.hero-mark` (+ กฎ ≤720px) | **ลบ** — ทั้งกฎหลักและกฎใน media 720 ออกจาก styles.css (องค์ประกอบถูกแทนด้วย `.axis-stage-word` ตาม §6) |
| Hero | **`.axis-stage-word`** | ใหม่: ค่าตาม §3 · `margin: 0 0 8px` |
| Hero | `.hero-pill` (ใช้ร่วม `.badge`) | คงเดิม (margin `0 0 16px` อยู่แล้ว) |
| Hero | `h1` | แก้ค่า: `clamp(34px,5.5vw,52px)`, lh 1.1 ตาม §3 |
| Hero | `.hero-lead` (+18px ที่ ≤720px) | คงเดิม |
| Hero | `.hero-cta` (+ กฎ ≤720px: column/stretch/width 100%) | แก้ค่า: `margin-bottom: 0` (ระยะตามไปอยู่ที่ Stage) · โครง flex/gap 12/กึ่งกลางคงเดิม |
| ปุ่ม | `.btn-primary` + `:hover/:focus-visible/:active/:disabled` | คงเดิมทุกสถานะ (radius อ้าง `var(--radius-pill)` ค่าเท่าเดิม 999px) |
| ปุ่ม | `.text-cta` + `:hover/:focus-visible/:active` | แก้ทั้งชุดเป็น pill ขอบโปร่งตามตาราง §4.3 (เส้นใต้ถาวรคงไว้ทุกสถานะ) |
| ร่วม | `.badge`, `.badge--header` | คงเดิม (radius อ้าง token ค่าเท่าเดิม) |
| **Stage** | `.stage-panel`, `.stage-steps`, `.stage-step`, `.stage-step-number`, `.stage-arrow`, `.stage-step-title`, `.stage-step-text`, `.stage-step-code`, `.stage-caption` | ใหม่ทั้งหมด ตาม §4.2 ตรงตัว (รวมกฎ ≤720px ใน media เดิม) |
| Code | `.codeblock` (+ dark bg-soft), `.codeblock pre`, `.codeblock code`, `.code-prompt`, `code` (inline ทั่วไป) | คงเดิม (radius codeblock อ้าง `var(--radius-code)` ค่าเท่าเดิม · `code` inline อ้าง `var(--radius-inline)`) |
| Code | `.copy-button` + `:hover/:active`, `.copy-status` (sr-only/aria-live ใน HTML) | คงเดิมเป๊ะ 44×44 ขอบ `--muted` — ห้ามแตะพฤติกรรม/hook |
| Code | `.code-caption`, `.code-caption--lead`, `.hero-codeblock`, `.step-codeblock`, `.get-started-codeblock` | แก้ค่าเฉพาะ `.hero-codeblock { margin-top: 32px }` (เติมใน selector เดิม) · ที่เหลือคงเดิม |
| What | `.card-grid`, `.card`, `.card-number`, `.card h3`, `.card-text` | แก้ค่าเฉพาะ radius การ์ด 14→`var(--radius-card)` 16px · padding/grid/shadow คงเดิม (tablet ใบที่ 3 เต็มแถวคงเดิม) |
| How | `.steps-grid`, `.step-card`, `.step-number`, `.step-card h3`, `.step-text` | แก้ค่าเฉพาะ radius การ์ดเป็น 16px token เดียวกับ What · ที่เหลือคงเดิม |
| Who | `.who-group`, `.who-group-title`, `.who-list`, `.who-list li`, `.who-symbol(--ok/--bad)` | คงเดิมทั้งชุด |
| Status | `.status-grid`, `.status-panel`, `.status-panel-title(--done/--pending)`, `.status-dot(--done/--pending)`, `.status-list li` | แก้ค่าเฉพาะ radius แผงเป็น 16px · สีหัวข้อ/dot/เส้นคั่นคงเดิม |
| เนื้อความ | `.prose p` (+ `:last-child`), กลุ่มลิงก์เนื้อความ `.prose a, .status-panel a, .card a, .step-card a, .get-started-steps a, .faq-answer a` (+hover/focus-visible) | คงเดิม (เส้นใต้ถาวรห้ามถอด) |
| Get started | `.get-started-steps` (+ li/h3/p), `.prose` | คงเดิม |
| FAQ | `.faq-list details` (+`:first-child`), `.faq-list summary` (+`::-webkit-details-marker`, `::after` `+`/`−` ใน `[open]`), `.faq-answer p` | คงเดิม — ห้ามแตะพฤติกรรม native `<details>` |
| CTA ท้าย | `.cta-final`, `.cta-inner`, `.cta-inner h2`, `.cta-text` | คงเดิม (ปุ่มหลักตำแหน่งที่ 2 ข้อความ/ปลายทางเดิม) |
| Footer | `.site-footer`, `.footer-grid`, `.footer-brand-col`, `.footer-brand`, `.brand-mark--small`, `.footer-caption`, `.footer-heading`, `.footer-links`, `.footer-links a` (+hover), `.footer-docs-list`, `.footer-docs-list li/code`, `.footer-contact` | คงเดิม (radius mark อ้าง token ค่าเท่าเดิม) |
| Media | `@media (max-width: 900px)` ทั้งบล็อก | คงเดิมทุกกฎ (nav ยุบ/กริด 2 คอลัมน์/footer) — ไม่เติมกฎ Stage ที่ 721–900px (ใช้ค่า desktop ตาม §4.2) |
| Media | `@media (max-width: 720px)` ทั้งบล็อก | แก้เฉพาะ: ลบกฎ `.hero-mark` · ลบ/คงกฎ `.hero` ได้ (ค่าเท่ากับฐาน v2 แล้ว — ให้ลบเพื่อกันสับสน) · เพิ่มกฎ Stage Panel ตาม §4.2 · ที่เหลือคงเดิมเป๊ะ (container 16px, section 48px, CTA เต็มแถว, การ์ด 1 คอลัมน์, ซ่อน badge header) |
| Motion | `@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }` ท้ายไฟล์ | คงเดิมตรงตัว — v2 **ไม่มี animation ใหม่** จึงไม่มีอะไรต้องปิดเพิ่ม (คำยักษ์/แผงนิ่งสนิท) |
| ลำดับไฟล์ | โครงลำดับ CSS 11 ชั้นของ v1 §8 | คงเดิม — แทรกกฎ Stage ต่อจากกลุ่ม Hero/code (หลัง `.hero-cta`/ก่อนหรือหลังกลุ่ม codeblock ได้ แต่ต้องอยู่ก่อน media 900/720 และก่อน reduced-motion เสมอ) |

---

## 6. HTML ที่อนุญาตให้แก้ — รายการปิด (รอบสร้างจริง)

อนุญาต**เฉพาะสามข้อต่อไปนี้**ใน `website/index.html` — นอกเหนือจากนี้ห้ามแตะ ข้อความ/ลำดับส่วน/`id`/JS hooks/เครื่องหมาย Draft โดยเด็ดขาด (JS hooks ที่ห้ามแตะ: `.nav-menu-button` + `aria-expanded`/`aria-controls`, `#site-nav-list`, `.copy-button`, `.copy-status[aria-live]`, `.codeblock pre`, inline `<script>` ทั้งบล็อก)

ห้ามเพิ่ม `<img>`, `<svg>`, ไอคอน, ไฟล์ฟอนต์ หรือ asset ใด ๆ (ภายในหรือภายนอกโฟลเดอร์ `website/`) และห้ามเพิ่มข้อความใดนอกเหนือ markup §4.2; การแก้ `website/styles.css` ทำได้เฉพาะ token, selector และค่าที่ §2, §3, §4.2, §4.3 และ §5 ระบุเท่านั้น — นอกเหนือจากนี้ให้หยุดและเสนอแยกตามข้อ 4

1. **แทนที่คำยักษ์ตกแต่ง:** ลบ `<div class="hero-mark" aria-hidden="true">A</div>` แล้วใส่ `<p class="axis-stage-word" aria-hidden="true">AXIS</p>` ในตำแหน่งเดียวกันเป๊ะ (ก่อน `.hero-pill`)
2. **ใส่ Stage Panel:** วาง markup `figure.stage-panel` ตาม §4.2 ตรงตัว ระหว่าง `</div>` ของ `.hero-cta` กับ `<div class="codeblock hero-codeblock">`
3. **เติม class:** ไม่จำเป็นเลยใน v2 (ปุ่มรองแปลงด้วย CSS บน `.text-cta` เดิม) — ถ้า frontend เห็นว่าต้องเติม class/แก้ markup เกินสามข้อนี้ ให้หยุดและส่งเป็นข้อเสนอแยกตามข้อ 4

4. **ข้อเสนอแยก (ไม่อยู่ในสเปกสร้าง — ห้ามทำปนในรอบสร้าง):** ปุ่มสลับธีมใน header · การสลับคำพาดหัว · แถวคำวิ่งวน/มาสคอต/วงแสง · การย้าย code block เข้าไปใน Stage Panel · การเปลี่ยน class ของปุ่มรอง · การแก้ข้อความใดใน COPY — ทุกข้อต้องผ่าน CEO/Legal เป็นสเปกแยกก่อน จึงแตะ HTML ได้

---

## 7. Contrast — ตารางคำนวณรอบนี้ (หลักฐานสเปก · a11y คำนวณซ้ำรอบตรวจจริง)

วิธี: สูตร WCAG relative luminance มาตรฐาน รอบนี้คำนวณเองครบทุกคู่ใช้งานจริงทั้งสองธีม + Stage (ค่ารอบนี้เป็นหลักฐานของสเปก — `@accessibility-auditor` ต้องคำนวณซ้ำจากไฟล์จริงในรอบตรวจ และตัวเลขที่วัดจากเบราว์เซอร์จริงชนะตารางนี้) เกณฑ์: ข้อความปกติ ≥4.5:1 · ข้อความใหญ่ (≥24px หรือ ≥18.66px/700) ≥3:1 · non-text/ขอบสื่อboundary ≥3:1

| คู่ใช้งาน | Light | Dark | ผล |
|:--|:--|:--|:--|
| `--text` บน `--bg` (body/H1/H2) | 19.01:1 | 20.47:1 | ✅ |
| `--text` บน `--panel` / `--panel-2` (การ์ด/พื้นที่ active) | 19.01 / 16.69:1 | 18.38 / 16.57:1 | ✅ |
| `--muted` บน `--bg` (lead/nav/footer/caption) | 6.36:1 | 7.84:1 | ✅ |
| `--muted` บน `--bg-soft` (CTA ท้าย/code dark) | 5.93:1 | 7.39:1 | ✅ |
| `--muted` บน `--panel` / `--panel-2` (ข้อความการ์ด/ขั้น/icon เม็ด) | 6.36 / 5.58:1 | 7.04 / 6.35:1 | ✅ |
| `--accent` บน `--bg` (ลิงก์เนื้อความ/eyebrow/`.text-cta`) | 5.41:1 | 7.72:1 | ✅ |
| `--accent` บน `--bg-soft` / `--panel-2` (eyebrow บนแถบรอง · ตัวเลขการ์ดบนเม็ด) | 5.05 / 4.75:1 | 7.27 / 6.35:1 | ✅ |
| `--accent-ink` บน `--accent` (ปุ่มหลัก/skip link/วงหมายเลขขั้น) | 5.41:1 | 6.33:1 | ✅ |
| ม่าน hover 12% บนปุ่มหลัก (พื้นผสม `#5F4DBE` / `#B199FA`) | 6.38:1 | 7.23:1 | ✅ |
| ม่าน active 18% บนปุ่มหลัก (พื้นผสม `#5A49B3` / `#B69FFA`) | 6.91:1 | 7.66:1 | ✅ |
| `--ok-text` บน `--bg`/`--panel` (ข้อความสำเร็จ/หัวแผง Status) | 5.02:1 | 12.05:1 | ✅ |
| `--warn` บน `--bg` (หัวแผง Pending เป็นข้อความ) | 5.02:1 | 10.79:1 | ✅ |
| `--bad` บน `--bg` (สัญลักษณ์ Who เป็นตกแต่งมีคำกำกับ — ค่าวัดเผื่อ) | 6.47:1 | 6.97:1 | ✅ |
| คำยักษ์ `AXIS` (ตกแต่ง `aria-hidden` — ขนาดใหญ่ทุกจอ) `--accent` บน `--bg` | 5.41:1 | 7.72:1 | ✅ เกินเกณฑ์ข้อความใหญ่ด้วย |
| **Stage:** `--stage-text #FCFCFC` บน `--stage-bg` (หัวข้อขั้น) | 19.17:1 | 19.17:1 | ✅ |
| **Stage:** `--stage-muted #9E9E9E` บน `--stage-bg` (ข้อความขั้น/figcaption 12.5px) | 7.34:1 | 7.34:1 | ✅ |
| **Stage:** `--stage-code #FCFCFC` บน `--stage-bg` (mono 13px) | 19.17:1 | 19.17:1 | ✅ |
| **Stage:** `--stage-accent #A78BFA` บน `--stage-bg` (ลูกศรตกแต่ง) | 7.23:1 | 7.23:1 | ✅ |
| **Stage:** `--stage-accent-ink #1D1145` บน `--stage-accent` (ตัวเลขวงขั้น 14px/700) | 6.33:1 | 6.33:1 | ✅ |
| ขอบสื่อ boundary: `--muted` 1px (ปุ่มคัดลอก/ปุ่มรอง/ปุ่มเมนู) บนพื้นข้างเคียง | 6.36:1 | 7.84:1 | ✅ non-text |
| Focus outline `--accent` 2px offset 2px บน `--bg` | 5.41:1 | 7.72:1 | ✅ non-text |

**กฎห้ามใช้สีคู่ที่ตกเกณฑ์ (ฝ่าฝืนข้อใดข้อหนึ่ง = ไม่ผ่าน — รวมกติกา v1 §2.2 ที่ยังบังคับต่อ):**

1. ห้าม `--faint` เป็นข้อความที่มีความหมายทุกธีม/พื้น (light 3.26:1 บนขาวตกเกณฑ์; dark บน panel 4.15:1 ตกเกณฑ์ข้อความปกติ)
2. ห้ามขาว/`--accent-ink` บน `--accent-2` (3.99:1) และห้าม `--accent-2` เป็นสีลิงก์/ข้อความปกติ — ตกแต่งล้วน
3. ห้าม `--ok #16A34A` เป็นข้อความใน light (3.30:1) — ใช้ `--ok-text` เท่านั้น
4. **ห้าม `--accent` (ธีมสว่าง `#6A55D6`) เป็นข้อความ/พื้นหมายเลขใดบน `--stage-bg`** (3.64:1 — ตกเกณฑ์ข้อความปกติ) และห้ามใช้ `var(--accent)` ใน Stage Panel ทุกจุด — ใช้ stage tokens คงที่เท่านั้น
5. ห้าม `--stage-line` (1.31:1 บน `--stage-bg`) และ `--line/--line-soft` เป็นข้อความ หรือเป็นขอบเดียวที่สื่อว่า element โต้ตอบได้ — ใช้ได้เฉพาะเส้นตกแต่ง/เส้นคั่น
6. ห้ามสีเขียวของเว็บอ้างอิงและสี placeholder เก่า (`#009957`, `#7DD3FC`, `#FF6B35`) ปรากฏใน `website/` แม้แต่จุดตกแต่ง (QA/Legal grep = 0)
7. ห้าม `opacity < 1` กับข้อความที่มีความหมาย และห้ามสื่อสถานะ/ลิงก์ด้วยสีอย่างเดียว (คงเส้นใต้ถาวร + dot มีคำพูดประกอบตามเดิม)

---

## 8. เช็กลิสต์ส่งมอบ v2 (แทน §10 ของ v1 เฉพาะส่วนสไตล์ — QA/A11y/Legal ตัดสินได้ทันที)

ผู้ตรวจแยกจากผู้สร้าง (maker ≠ checker) · ตกข้อหนึ่งข้อใด = ไม่ผ่านทั้งรอบ พร้อมหลักฐานรายข้อ (ค่าที่วัด/ผล grep/ข้อความประกาศ) ห้ามรายงาน "เสร็จโดยมีข้อสังเกต"

| # | เกณฑ์ | วิธีตรวจที่ทำซ้ำได้ | ผ่านเมื่อ |
|:-:|:--|:--|:--|
| 1 | ไฟล์จริง + ไม่มี asset ภายนอก | `ls -l + sha256sum website/index.html website/styles.css` · serve loopback (`python3 -m http.server 8000 --bind 127.0.0.1 --directory website`) แล้ว `curl` = 200 ทั้งคู่ · `grep -RnE "https?://" website/index.html website/styles.css` แยก `<a href>` ที่ตั้งใจออกจากทรัพยากรโหลดอัตโนมัติ · `grep -n "@font-face\|@import\|url(" website/styles.css` | ไฟล์จริงมี + 200 · ทรัพยากรโหลดอัตโนมัติภายนอก = 0 · grep ว่าง (favicon data-URI และปุ่มคัดลอก/เมนูเดิมยังอยู่) · `grep -nE "<img|<svg|@font-face|url\(" website/index.html website/styles.css` ต้องว่าง (favicon data-URI เดิมไม่เข้าข่ายเพราะเป็นสตริงเข้ารหัส ไม่ใช่แท็ก `<svg>` จริง) |
| 2 | Token v2 ตรงสเปก | emulation light/dark อ่าน `:root` computed: stage tokens เท่ากันทั้งสองธีม (`#0B0B0D/#FCFCFC/#9E9E9E/#A78BFA/#1D1145/#FCFCFC/#26262B`) · light accent `#6A55D6` / dark `#A78BFA` · radius vars 999/16/16/10/16/8/6 | ทุกค่าตรง §2 · ไม่มี hex สีที่มีความหมายลอยนอก token (Stage ห้ามมี `var(--accent)` — grep เฉพาะบล็อก `.stage-` = 0) |
| 3 | Hero โครง + คำยักษ์ | นับ `.axis-stage-word` = 1 ตัว `aria-hidden="true"` ข้อความ `AXIS` · นับ `<h1>` = 1 (ข้อความเดิม) · `.hero-mark` ใน HTML/CSS = 0 (`grep hero-mark website/`) · วัด computed คำยักษ์ที่จอ 1280/360px | คำยักษ์เป็น `<p>` ไม่ใช่ heading · ที่ 1280px = 120px/800/ls −0.03em · ที่ 360px = 56px ไม่ล้น · H1 เดิมยังเป็น heading เดียว |
| 4 | Type scale v2 | computed ของ H1/lead/H2/body/code ที่จอ 1280px และ H1 ที่ 360px | H1 `clamp(34px,5.5vw,52px)` 650/1.1 — ที่ 360px วัด **34px** · บทบาทอื่นตรงตาราง v1 (§3) · grep ฟอนต์ภายนอกว่าง (ข้อ 1) |
| 5 | Hero spacing + ปุ่มคู่ | วัด `.hero` padding-block = 48/40 ทุกจอ · `.hero-cta` margin-bottom 0 · `.stage-panel` margin-top 32 · `.hero-codeblock` margin-top 32 · วัดสูงปุ่มหลัก/ปุ่มรองเท่ากันเป๊ะ · computed ปุ่มรอง: transparent + ขอบ 1px `--muted` + radius 999 + เส้นใต้ | สูงคู่ละ 48px · ปลายทาง `#get-started`/`#status` เดิม · ปุ่มพื้น accent มี 2 ตำแหน่งเท่าเดิม · ไม่มี CTA ที่สาม |
| 6 | Stage Panel เนื้อหา + ไม่มี claim ใหม่ | เทียบข้อความในแผงกับ markup §4.2 ทีละตัวอักษร (รวม figcaption) · `grep` ห้ามในแผง: ตัวเลขสถิติ/`%`/`production-ready\|certified\|audited`/ราคา/ชื่อเว็บอ้างอิง (อนุญาตเฉพาะเลขขั้น 1/2/3) · ตรวจไม่มี `<a>/<button>` ใน `figure.stage-panel` | ตรง §4.2 เป๊ะ · ไม่มี claim/ตัวเลขผลลัพธ์ใหม่ · figcaption กำกับว่าเป็นตัวอย่าง/ไม่ใช่ผลรันจริงอยู่ครบ |
| 7 | Stage Panel สไตล์/motion | computed พื้น `#0B0B0D` ทั้งสองธีม · radius 16px · shadow ตรง `--stage-shadow` · padding 24 (16 ที่ ≤720px) · ที่ ≤720px: โครง 1 คอลัมน์ ลูกศรซ่อน เส้นคั่นขั้นบนมี · ไม่มี `animation` ใดในไฟล์นอกจากบล็อก reduced-motion เดิม | ตรง §4.2 ทุกค่า · แผงนิ่งสนิท (ไม่มี transition/animation ใหม่บนแผง/คำยักษ์) |
| 8 | Radius การ์ด 16px + สถานะเดิมของการ์ด | computed `border-radius` ของ `.card/.step-card/.status-panel` = 16px · `box-shadow: none` ทุกสถานะ · `.codeblock` 10px · `.copy-button` 8px | ตรง §2.2 · ไม่มี hover lift/เงาใหม่ |
| 9 | Nav ไม่ถดถอย (พฤติกรรมห้ามพัง) | Tab walk จริง desktop + mobile · วัด `.site-header` สูง 56px sticky ติดขอบบนตลอด · เปิด/ปิดเมนู ≤900px: `aria-expanded` สองสถานะถูกต้อง + Escape คืน focus + ลิงก์ตอนปิดถูกข้าม · กดลิงก์ `#status` หัวส่วนไม่ถูก header บัง (scroll-margin 72px) | ผ่านทุกขั้นแบบ WAVE3 (nav 6 ลิงก์ Tab ถึงครบ · ปุ่มเมนู 44×44 · `aria-controls` ชี้ `#site-nav-list` จริง) |
| 10 | ปุ่มคัดลอก/JS hooks ไม่ถดถอย | กดคัดลอกทั้ง 3 บล็อก (Hero/How/Get started) แล้ว live region ประกาศ "คัดลอกแล้ว" ของบล็อกตัวเอง · inline `<script>` ยังมี 1 บล็อกเดิม ไม่มี `src=`/`fetch`/cookie · `.copy-button` 44×44 ทุกตัว | พฤติกรรมเท่า WAVE3 เป๊ะ · script ไม่ถูกแก้ (ผู้ตรวจเทียบเนื้อหา hook สำคัญครบ) |
| 11 | เส้นใต้ลิงก์ + focus ทุกจุด | computed `text-decoration-line` ของ `.nav-link`, `.text-cta`, `.footer-links a`, ลิงก์เนื้อความ = `underline` ทั้งสองธีม (รวมสถานะ hover/focus/active) · Tab ไล่ทุก element โต้ตอบได้เห็น outline `2px var(--accent) offset 2px` | ไม่มีลิงก์ใดแยกด้วยสีอย่างเดียว · ไม่มีกับดักคีย์บอร์ด · skip link เป็น Tab แรกเข้า `#main` |
| 12 | Contrast ทุกคู่ใช้งานจริง | a11y คำนวณซ้ำจาก token จริงตามสูตร WCAG (อย่างน้อยคู่ในตาราง §7 ทั้งหมด รวม Stage 5 คู่ + ม่าน hover/active) · scan ข้อความที่มีความหมายทุกจุดในสองธีม | ทุกคู่ข้อความปกติ ≥4.5:1 · ข้อความใหญ่ ≥3:1 · ขอบสื่อ boundary ≥3:1 · ไม่มีข้อความสี `--faint`/พื้น `--accent-2` (grep/computed ยืนยัน) |
| 13 | สีต้องห้าม = 0 | `grep -niE "009957\|7dd3fc\|ff6b35" website/index.html website/styles.css` | ผลว่าง (รวมจุดตกแต่ง) |
| 14 | Responsive + ไม่มี horizontal scroll | ที่ viewport 360px และ 320px: `document.documentElement.scrollWidth <= window.innerWidth` · วัดกริด What 3→2+เต็ม→1 · How 4→2×2→1 · Status 2→1 · Stage 3→1 · zoom 200% เนื้อหาไม่หาย | เป็นจริงทุกความกว้าง · ไม่พบ media query ค่าอื่นนอกจาก 900/720 (`grep -n "@media" website/styles.css`) |
| 15 | พื้นที่แตะ ≥44px ทุกตัว | สแกน bounding box ของ element โต้ตอบได้ที่มองเห็นทุกตัว ที่ desktop + 375px (รวมปุ่มคัดลอก 3 · ปุ่มเมนู · ลิงก์ footer) | ตัวเล็กกว่า 44×44 = 0 · ปุ่มคู่ Hero = 48px |
| 16 | Reduced motion | emulation `prefers-reduced-motion: reduce` วัด computed `transition = none` ที่ปุ่มหลัก/ปุ่มรอง/ปุ่มเมนู/ปุ่มคัดลอก · ตรวจบล็อกท้ายไฟล์ตรงตัว §5 | ปิดสนิท · ทั้งหน้าไม่มี animation ตกแต่งใหม่ |
| 17 | โครงสร้าง HTML ที่อนุญาตเท่านั้น (§6) | `diff`/เทียบกับชุดเดิม: ต่างเฉพาะ (ก) `.hero-mark` → `.axis-stage-word` (ข) `figure.stage-panel` แทรกก่อน `.hero-codeblock` · id/ลำดับส่วน/ข้อความเนื้อความ/Draft markers (banner/meta/title/badge/pill/footer caption) ครบเท่าเดิม | ไม่มี diff นอกบัญชีอนุญาต · Draft markers ครบทุกจุด |
| 18 | IP/provenance (Legal) | `grep -ni "mausbot" website/index.html website/styles.css` = 0 · ไม่มีรูป/ไอคอน/ฟอนต์จากภายนอก (ข้อ 1) · เปิดเทียบหน้าเว็บจริงกับเว็บอ้างอิงเคียงข้างโดยผู้ที่ไม่ใช่ผู้ทำ: ไม่สับสนว่าเป็นผลิตภัณฑ์เดียวกัน (trade dress — ไม่มีมาสคอต/เขียว/คำ/ป้ายราคา-ดาว) · เอกสาร provenance ในสเปกนี้มีประโยคยืนยัน §4.2 ครบ**และปรากฏท้ายเอกสารหลัง §9** | ผ่านทุกข้อ · ชื่อต้นแบบไม่ปรากฏบนหน้าเว็บจริง |

---

## 9. จุดที่จงใจเปิดไว้ (สืบทอดจาก v1 §11 — นอกนั้นไม่มีดุลยพินิจ)

| # | จุดเปิด | ขอบเขตที่ frontend ตัดสินได้ในรอบสร้าง |
|:-:|:--|:--|
| 1 | ปลายทางจริงของลิงก์เอกสาร/CTA หลัก (GitHub/Releases/path สัมพัทธ์) | คงเดิมจาก v1: ใช้ path สัมพัทธ์ภายใน repo สำหรับ local preview หรือ URL จริงที่ตรวจได้เท่านั้น — ห้ามเดาโดเมนใหม่ (ผู้ตัดสินปลายทางเผยแพร่คือ Owner/CEO) สเปก v2 ไม่เปลี่ยนจุดนี้ |
| 2 | ช่องทาง feedback ใน Footer | คงเดิมจาก v1: **ไม่ใส่**ลิงก์/ฟอร์มใด ๆ ในรอบสร้าง (รอคำตัดสินช่องทาง) |

นอกเหนือสองจุดนี้ frontend ไม่มีดุลยพินิจเรื่องสี/ขนาด/ระยะ/ข้อความ/พฤติกรรม — จุดใดที่สเปกนี้ไม่มีคำตอบ ให้หยุดและรายงาน CEO พร้อมหลักฐานแทนการเดาค่าเอง

> งานออกแบบนี้สร้างใหม่โดย AXIS จากหลักการเชิงนามธรรมที่สังเกตจากเว็บอ้างอิงที่เปิดเผยสาธารณะ ไม่ได้คัดลอกโค้ด ข้อความ รูปภาพ ไอคอน โลโก้ มาสคอต ไฟล์ฟอนต์ หรือ asset ใดจากเว็บอ้างอิง และไม่ได้ใช้ชื่อเว็บอ้างอิงบนหน้าเว็บจริง

---

> *UI Designer (`@nak-aukbaep-ui`) · 2026-12-11 · อ้างอิง: `REFERENCE-MAUSBOT-DECONSTRUCTION.md` + `REFERENCE-IP-GUARDRAIL.md` (กรอบ IP §4) + `WEBSITE-UI-SPEC.md` v1 + `WEBSITE-COPY.md` + ผล WAVE3-QA-REVERIFY/A11Y-REVERIFY — ผู้ตรวจรอบนี้: CEO (สเปก) → `@legal-tulya` (IP/provenance + ไม่เพิ่ม claim ใน Stage) → frontend สร้างตาม §6 → `@qa` + `@accessibility-auditor` ตรวจด้วย §8*

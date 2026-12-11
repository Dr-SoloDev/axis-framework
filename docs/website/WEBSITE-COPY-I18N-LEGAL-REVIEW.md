# ตรวจกฎหมาย/กำกับตารางแปล 3 ภาษา — WEBSITE-COPY-I18N-LEGAL-REVIEW

> **ผู้ตรวจ:** ตุลย์ (`@legal-tulya`) · **ผู้ตรวจความครบถ้วนตาราง:** CEO · **การเผยแพร่:** Owner (L5) — ตรวจอย่างเดียว ไม่แก้ไฟล์แปลหรือเว็บ
> **วันที่ตรวจ:** 2026-12-11 · **ขอบเขต:** ความหมายเชิงคำอ้าง/สถานะของ EN/ZH เทียบต้นฉบับไทยเท่านั้น ไม่ตัดสินความสละสลวยเชิงภาษา (งานนักแปล/Content)
> **เอกสารนี้เป็นกรอบตรวจภายในองค์กร ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ และใช้แทนทนายความไม่ได้**
>
> **Verdict: GO-MINOR** — ใช้ตารางนี้ฝังเว็บได้หลังแก้ **คีย์เดียว** `controls.language.th` ฝั่ง ZH ตามรายการ G1 ใน §6 (แก้ทั้งตารางและ JSON) · นอกนั้นขอบเขตคำอ้างและเงื่อนไขสถานะตรงต้นฉบับไทยทุกกลุ่มเสี่ยง
> **เผยแพร่สาธารณะยัง NO-GO** จนกว่า P1–P3 เดิมจะเคลียร์ (§7) — การแปลที่ถูกต้องไม่ปลดล็อก publish-blocking เหล่านั้น

## 1. Sha gate และวิธีตรวจ

| ไฟล์ | ผลรันจริงตอนเริ่ม | เทียบค่ามอบหมาย |
|:--|:--|:--|
| `WEBSITE-COPY-I18N.md` (573 บรรทัด) | `f02ca49d6bc2e762a593d5913e01be18f06bd7b03d1966ef0cc9e37974c419ca` | ✅ ตรง |
| `WEBSITE-COPY.md` ต้นฉบับไทย (277 บรรทัด) | `5dba18c047a9abc9a3e22bf1439a7fa975c7080b8228ea509d617f48de00f730` | ✅ ตรง |
| `WEBSITE-CLAIMS-GUARDRAIL.md` (99 บรรทัด) | `30e5901df7280b97b865ca48f8083a105593f59330abdf501027cc9ff0c19e14` | ✅ ตรง |
| `docs/STATUS.md` (121 บรรทัด) | `0adde36504149c45faa645c2599ac6ad610a94d9622acb1ba0baac6a46323242` | บันทึกไว้ |

**Sha gate: PASS.** อ่านตารางหลักและ JSON ภาคผนวกครบทั้งเอกสาร (573 บรรทัด) ไม่ใช่เฉพาะจุดที่ผู้แปลเน้น แล้วตรวจเพิ่มด้วยวิธีของผู้ตรวจเอง:

- แยก JSON ในภาคผนวก (บรรทัด 183–573) ด้วย parser และเทียบทุกคีย์กับตารางหลักช่วงบรรทัด 30–156 ทีละภาษา: **127 คีย์ต่อภาษา (th/en/zh) ตรงกันทุกคีย์ ไม่มี mismatch** — ค่าชุดสั้นสำรองในตารางบรรทัด 158–170 เป็นทางเลือกปุ่มที่เอกสารกำหนดให้ใช้แทนเมื่อพื้นที่ไม่พอโดยเจตนา ไม่ใช่ค่าหลักใน JSON
- Grep ข้ามภาษาด้วยคำเสี่ยง (`vendor`, `not yet passed/尚未通过`, `not yet published/尚未发布`, `certif*/认证`, `guarantee*/保证`, `production-ready`) และอ่านบริบททุกจุดที่พบแวดล้อมคำยืนยันเชิงบวก
- เทียบทุกประโยคเสี่ยงกลับต้นฉบับ `WEBSITE-COPY.md` และข้อความบนหน้า `website/index.html` ชุดปัจจุบัน (sha `2585b5cb…`) ตามที่ตารางอ้างที่มาไว้

## 2. ข้อ 1 — Implemented (7 ข้อ) และ Pending (6 ข้อ): ความหมายสถานะตรงทุกข้อ

อ้างคีย์ชุด `status.implemented.item1–7` และ `status.pending.item1–6` ในตารางหลัก EN/ZH ที่ `WEBSITE-COPY-I18N.md:93-106` (ค่าชุดเดียวกันซ้ำใน JSON EN `:378-391` และ ZH `:507-520` ซึ่งเทียบแล้วตรงกัน):

| กลุ่ม/คีย์เสี่ยง | EN/ZH ที่ตรวจ | ตัดสินเทียบไทย `WEBSITE-COPY.md` §6 |
|:--|:--|:--|
| Implemented item1 (แอป local-first implement แล้ว) | EN "has an implemented local-first SoloCorp app: home…live pages" / ZH "已实现本地优先的 SoloCorp 应用" (`:93`) | ✅ ตรง G-01 ไม่ขยายเป็นเสร็จสมบูรณ์/MVP delivered |
| Implemented item4 (tracked path + fake client) | EN "implemented at the app level and tested — … uses a fake MCP client" / ZH "已在应用层面实现并完成测试——…使用 fake MCP client" (`:96`) | ✅ คง qualifier A-01 ครบทั้ง "ระดับแอป" และ fake client ในประโยคเดียวกัน |
| **Implemented item5 (Content 1 vendor — R-03)** | EN "**was tested in real operation with a single provider (1 vendor)** — the tested provider is `maxplus.ai`/`deepseek-v4-flash`" / ZH "**已与单个提供方（1 vendor）进行真实运行测试**——测试的提供方为…" (`:97`) | ✅ **ผ่าน** ทั้งสองภาษาคงขอบเขตผู้ให้บริการรายเดียว/ระบุชื่อรายเดียว และไม่มีคำว่ารับรอง/ผ่านการทดสอบทั่วไป/E2E verified — "real operation/真实运行" เป็นคำแปลตรงของไทย "ทดสอบการทำงานจริง" ตามถ้อยคำร่วมที่ CEO อนุญาต ไม่ได้ขยายขอบเขต และ Pending item4 ในส่วนเดียวกันจำกัด provider อื่นทันที (ด้านล่าง) |
| Implemented item6–7 (ต้นทุน/`unknown`, evidence bundle) | EN/ZH คง "estimated cost … shows `unknown` instead of guessing" และ "re-verified with `verify.sh`" (`:98-99`) | ✅ G-06/G-07 ตรง ไม่เติมตัวเลขราคา |
| Pending title + item1 (pre-release แทนคำประกัน) | EN "Not yet passed / not yet available (Pending)" และ "instead of giving guarantees" / ZH "尚未通过 / 尚不存在" และ "而非作出保证" (`:100-101`) | ✅ คำว่า guarantees/保证 อยู่ใต้ปฏิเสธ "แทน/而非" เป็นถ้อยคำแทน R-04 เดิม ไม่ใช่การรับประกัน |
| **Pending item2 (E1)** | EN "**has not yet passed** its criteria — no external human has tested it yet" / ZH "**尚未通过**其标准——尚无外部人员进行测试" (`:102`) | ✅ ตรงสูตรบังคับของตารางเอง (`:11`) และ `STATUS:26` ทั้งสองประโยค (ยังไม่ผ่านเกณฑ์ + ยังไม่มีมนุษย์ภายนอกทดสอบ) |
| **Pending item3 (รับรองอิสระ + app-shell D3/D4)** | EN "Independent certification … **has not yet passed** … (**app-shell D3/D4 not yet passed**)" / ZH "独立认证**尚未通过**……（app-shell D3/D4 **尚未通过**）" (`:103`) | ✅ ตรง R-02 และเป็น app-shell เชิงปฏิเสธ ไม่ใช่ CTO D-level; ZH เติม "一次" ใน "有一次 operational run" เป็นการแคบลง (มี run หนึ่งครั้ง) ไม่ขยายคำอ้าง |
| Pending item4 (provider เดียว + gateway) | EN "uses a single provider … a gateway that only has `/responses` **is not yet supported**, so providers other than the actually tested path are **not yet supported**" / ZH "使用单个提供方……仅有 `/responses` 的 gateway **尚不受支持**……其他 provider **尚不受支持**" (`:104`) | ✅ ขอบเขต A-02 ตรงทุกเงื่อนไข ไม่สรุปว่ารองรับ provider อื่น |
| Pending item5–6 (ยังไม่มี hosted/ชำระเงิน/ทุกแผนก/อัตโนมัติเต็มรูปแบบ; ยังไม่เปิดภาพ-วิดีโอจริง) | EN "There is **not yet** a hosted service…, a payment system…, use of all departments ready-to-use…, or a full-scale automation work pool" / ZH "**尚无**……全部部门开箱即用的功能，也没有完整规模的自动化工作池" (`:105-106`) | ✅ ปฏิเสธครอบรายการทั้งหมด ไม่กลายเป็นคำอ้างเชิงบวกใน EN/ZH |

นอกจากนี้ `status.lead` (`:91`) EN "what has **not yet passed** or does not yet exist" / ZH "尚未通过或尚不存在" คงกรอบอ่านสองกลุ่มคู่กันก่อนติดตั้งตรงต้นฉบับ

## 3. ข้อ 2 — Draft banner / Pre-release / figcaption: ครบทั้ง 3 ภาษา ไม่สื่อว่าเผยแพร่แล้วหรือเป็นหน้าจอจริง

| คีย์ | EN / ZH (อ้างบรรทัดตารางหลัก) | ตัดสิน |
|:--|:--|:--|
| `meta.title`, `meta.description`, `draft.banner`, `footer.captionDraft` | EN ใช้ "**not yet published**" ทุกจุด / ZH ใช้ "**尚未发布**" ทุกจุด (`:30-33,138`) โดย banner ไทยยังเหลือความหมายว่าไม่ใช่หน้าเว็บที่เผยแพร่จริงครบ: EN "is not yet a published web page" / ZH "尚不是正式发布的网页" | ✅ ผู้อ่าน EN/ZH ไม่เข้าใจว่าเผยแพร่แล้ว badge `Pre-release` แปลเป็น ZH "预发布" (`:41,48,137`) ความหมาย pre-release เดิมคงอยู่ |
| `stage.figcaption` | EN "Example of how AXIS works — **illustration only, not a real app screen or a real run result**" / ZH "AXIS 工作流程示例——仅为示意图，**不是真实的应用界面或真实运行结果**" (`:60`) | ✅ ครบทั้งสองชั้นเสมือนต้นฉบับวงเล็บไทยฉบับแก้ G3 (ไม่ใช่หน้าจอจริง + ไม่ใช่ผลรันจริง) ไม่สื่อว่าเป็นผลรัน/คำรับรอง |

## 4. ข้อ 3 — Get-started: เงื่อนไขและรูปคำสั่ง/พาธคงครบ ไม่ตัด qualifier

ตรวจชุด `getStarted.intro`, `getStarted.codeLead`, `getStarted.step1–5` (`WEBSITE-COPY-I18N.md:109-121` ซ้ำใน JSON EN `:394-406` / ZH `:523-535`):

- **เงื่อนไขก่อนติดตั้งครบ:** EN "Python 3.10+, `pipx`, and an internet connection are required … OpenCode, a repo, Docker, a GPU, and a user account are **not required**. A fresh install enables **only** `solocorp`, `central-bus`, and `cto`" / ZH "安装需要 Python 3.10+、`pipx` 和互联网连接——不需要 OpenCode、repo、Docker、GPU 或用户账户。全新安装**仅启用**…" (`:109`) — ตรง A-06 ทุกองค์ประกอบ (รวมเปิด Content Creator 1 คลิกก่อนงานแรกและใส่ key ภายหลัง) การกล่าว `cto` ยังเป็นชื่อโมดูลเปิดโดยค่าเริ่มต้น ไม่กล่าวระดับ D
- **ดาวน์โหลด + ตรวจไฟล์ครบ:** `hero.codeCaption` และ `getStarted.step1.body` (`:53,113`) คงชื่อไฟล์ `solocorp-0.1.0-py3-none-any.whl`, แหล่ง Releases (*v0.1.0-rung1*), `SHA256SUMS` ร่วมกัน, ตรวจด้วย `sha256sum` เทียบค่าที่ประกาศก่อนติดตั้ง และ "do not unpack the `.whl` file yourself" / "不要自行解压" — ไม่ตัดเงื่อนไขใด และประโยคนำ `getStarted.codeLead` (`:111`) ยังกำหนดลำดับ "หลังดาวน์โหลดและเทียบ…แล้วจึงรัน"
- **คำสั่ง/พาธ/ตัวเลขคงรูป:** `pipx install ./solocorp-0.1.0-py3-none-any.whl` (`:115`), `solocorp`, `http://127.0.0.1:8766`, `/modules`, `content-creator`, `provider.credentials.json` + สิทธิ์ `0600` และ "does not pass through our server" / "不会经过我们的服务器" (`:121`) คงตามกติกาไม่แปล (`:21-24`) ไม่ขยายเป็นคำรับประกันความปลอดภัยสัมบูรณ์ (A-11 เดิม)
- **พฤติกรรม exit 1 คงครบ:** `getStarted.step4.body` (`:119`) EN/ZH ยังระบุหยุดที่ `exit 1` พร้อมคำแนะนำไป MCP hub และเป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด — ไม่ตัดเงื่อนไขเปิดโมดูลก่อนของ A-07

## 5. ข้อ 4 — FAQ และส่วนที่เหลือ: ไม่มีคำอ้าง/ตัวเลข/คำสรรเสริญใหม่; คำต้องห้ามคงรูปจริง

อ่านครบทุกกลุ่มที่เหลือ (`hero.*`, `stage.step1–3`, `what.card1–3`, `how.step1–4`, `who.fit/item*` และ `who.notFit/item*`, `faq.q1–q5/a1–a5`, `ctaFinal.*`, `footer.*` ที่ `:50-88,122-146`) เทียบต้นฉบับไทยทีละกลุ่มและ grep คำเสี่ยงข้ามภาษา ตัดสินสรุป:

- **FAQ:** Q4 EN "Is AXIS **complete or certified yet**?" / ZH "AXIS 完成了吗？获得认证了吗？" (`:129`) เป็นคำถามและคำตอบนำทันทีด้วย "Not yet." / "还没有。" พร้อม E1 และ independent certification ที่ยังไม่ผ่าน (`:130`) — รูปปฏิเสธเดียวกันกับไทย ไม่ใช่คำยืนยัน; Q2/A2 ไฟล์แรกยังไม่พร้อมเผยแพร่/ยังไม่ใช่คำตอบพร้อมใช้ (`:125-126`); A1/A3/A5 คงขอบเขต local/loopback/key ของผู้ใช้/standalone เชิงออกแบบตรงต้นฉบับ ไม่มีเงื่อนไขถูกตัด
- **ส่วนเนื้อความอื่น:** Hero lead, What 3 การ์ด, How 4 ขั้น (รวมเงื่อนไขเปิดโมดูลก่อน, placeholder, exit 1 ในขั้น 3 ที่ `:76`) และ Who ทั้งสองกลุ่มแปลตรงสาระเดิมโดยไม่มีคำสรรเสริญเชิงการตลาดใหม่ (ไม่มีคำอย่าง powerful/seamless/best/领先/顶尖 หรือจำนวนผู้ใช้/รางวัล/ส่วนลดใน EN/ZH ที่ตรวจ) และไม่มีตัวเลขใหม่ — ตัวเลขที่ปรากฏทั้งหมดเป็นของเดิมที่กติกาสั่งคงรูป (เช่น `1 vendor`, `D3/D4`, `E1`, `Python 3.10+`, `0600`, `exit 1`) ตัวอย่าง `--audience "เจ้าของธุรกิจ 10 คน"` ในคำสั่งจริงไม่ได้อยู่ในคีย์แปลนี้: ตารางแปลเฉพาะประโยคนำ "Run the first-draft command, for example:" (`how.step2.body` `:74`) และกำกับไว้ที่กติกา `:21` กับจุดกำกวมข้อ 3 (`:176`) ว่าค่าข้างใน flag เป็นข้อมูลตัวอย่างที่คง literal ไทยเดิม — ในมิติคำอ้างนี่ไม่ใช่คำกล่าวอ้างตลาด/จำนวนผู้ใช้ เป็นเพียงสตริงตัวอย่างที่ CEO/Content ตัดสินเรื่องการแปลแยกต่างหาก ไม่กระทบ verdict นี้
- **Grep คำยืนยันเชิงบวก:** ในค่าตรา EN/ZH ที่ฝังจริง (JSON) คำกลุ่ม `certified/guarantee/production-ready` พบเฉพาะในรูปคำถาม+ปฏิเสธ (FAQ Q4) และรูปปฏิเสธแทนคำรับประกัน (Pending item1) เท่านั้น; ZH คำว่า 认证/保证/完成/通过/发布 ที่พบทั้งหมดอยู่ในบริบทเดียวกับต้นฉบับ (ยังไม่ผ่าน/ไม่ใช่/คำถามที่ตอบว่า "ยัง") — ไม่มีจุดใดกลายเป็นคำยืนยันความสำเร็จ/รับรอง/เผยแพร่แล้วใน EN/ZH
- **สิ่งห้ามแปลคงรูปจริง:** คำสั่ง/flags, ชื่อไฟล์/พาธ, `SHA256SUMS`, `127.0.0.1`, `0600`, `unknown`, `human_review_required: true`, ชื่อเฉพาะ (`maxplus.ai`, `deepseek-v4-flash`, `/chat/completions`, `/responses`, `fake MCP client`, `evidence bundle` ฯลฯ) คงรูปตามตาราง `:19-24` และตรวจพบรูปเดียวกันในทุกคีย์ที่เกี่ยวข้องทั้งตารางหลักและ JSON

## 6. ข้อ 5 — ป้ายคอนโทรลชั่วคราวและ H1: ผ่านยกเว้นป้ายภาษาไทยฝั่ง ZH (G1)

- **H1 คงรูปทุกภาษา:** คีย์ `hero.title` เป็น "One Axis, Multiple Identities." เหมือนเดิมทั้ง TH/EN/ZH (`:49`, JSON `:205,334,463`) ตามกติกา `:15` — เป็นชื่อ/มอตโต้ประจำแบรนด์ ไม่มีกริยาเชิงผลลัพธ์ (ไม่มีคำว่าเร็ว/สำเร็จ/ใครใช้ได้ผล) จึงไม่ก่อคำอ้างและความเข้าใจผิดว่าเป็นคำกล่าวอ้างผลลัพธ์
- **ป้ายธีมชั่วคราว:** `controls.theme.*` (`:147-151`) EN Theme/Light/Dark/System/Switch theme และ ZH 主题/浅色/深色/跟随系统/切换主题 เป็นคำชื่อคอนโทรลทั่วไปไม่มีคำอ้างสถานะ และตารางกำกับ PROVISIONAL ชัดว่า UI-SPEC-V2 สั่งไม่มีปุ่มสลับธีมในรอบนั้น (`:14`) — นำไปฝังในฐานะป้ายชั่วคราวได้โดยไม่ถือเป็นข้อตกลงถาวรตามที่ตารางระบุ
- **ป้ายภาษาชั่วคราว:** ส่วนใหญ่ถูกต้อง (`controls.language.label/aria` และการแสดงตัวเลือก EN/ZH ตรงภาษาเป้าหมาย) **ยกเว้นจุดเดียว:**
  - **G1 (แก้ก่อนฝัง): คีย์ `controls.language.th` ฝั่ง ZH** — ปัจจุบันเป็น "中文（泰语）" ทั้งในตาราง (`WEBSITE-COPY-I18N.md:153`) และ JSON (`:567`) ขณะที่หมายเหตุของคีย์เองสั่งให้แสดง endonym ของแต่ละภาษา (`:153`) ฝั่ง ZH ชื่อภาษาไทยที่ถูกต้องและอ่านไม่กำกวมคือ **"泰语"** ส่วน "中文（泰语）" อ่านได้ว่า "Chinese (Thai)" คือระบุผิดภาษา/กำกวมจนผู้ใช้ภาษาจีนอาจเลือกตัวเลือกผิด ถือเป็นความเข้าใจผิดในป้ายคอนโทรลตามเกณฑ์ข้อนี้
  - **ถ้อยคำแทนเป๊ะ ๆ:** เปลี่ยนค่า ZH ของ `controls.language.th` จาก `中文（泰语）` เป็น **`泰语`** ทั้งสองแห่ง (ตารางหลักบรรทัด 153 และ JSON ภาคผนวก ZH บรรทัด 567) — ไม่ต้องแก้ภาษาอื่นในคีย์นี้ (TH "ไทย" และ EN "ไทย (Thai)" ระบุภาษาไทยถูกต้องอยู่แล้ว) และไม่กระทบขอบเขตคำอ้างอื่น

ตัดสินข้อ 5: หลังแก้ G1 จุดเดียวแล้ว ไม่มีป้ายคอนโทรล/H1 จุดใดก่อคำอ้างหรือความเข้าใจผิดเชิงสถานะ

## 7. สถานะ P1–P3 สำหรับการเผยแพร่ (ยืนยันค้างตามเดิม)

| รหัส | สถานะล่าสุด | หลักฐานรอบนี้ |
|:--|:--|:--|
| **P1 ยืนยันไฟล์ติดตั้งจริงวันเผยแพร่** | ยังค้าง — การแปลคงขั้นตอนดาวน์โหลด/ตรวจไฟล์ไว้ครบ (ข้อ 3) แต่แปลถูกต้องไม่ได้พิสูจน์ว่าไฟล์มีอยู่จริงภายนอก | รันซ้ำ `test -f solocorp-0.1.0-py3-none-any.whl → exit 1` (ไม่มีไฟล์ใน worktree); ต้องยืนยัน Releases `v0.1.0-rung1` + `SHA256SUMS` เข้าถึงได้และ hash ตรง ณ วันเผยแพร่ |
| **P2 ข้อขัดแย้งต้นทาง R-03** | ยังค้าง — EN/ZH ของ `status.implemented.item5` แปลถ้อยคำร่วมเดิมตรงขอบเขต 1 vendor แล้ว (§2) แต่แหล่งยังขัดกัน: `docs/STATUS.md:22` = Verified (1 real vendor) เทียบ `README.md:55,344` = still pending (hash STATUS ไม่เปลี่ยน `0adde365…`) | `WEBSITE-COPY-I18N.md:97,177` ระบุ BLOCKED-CONFLICT ไว้เองตรงกับข้อเท็จจริง |
| **P3 โฮสต์/href/ช่องติดต่อ/ถอด Draft** | ยังค้าง — คีย์ Draft (`meta.*`, `draft.banner`, `footer.captionDraft`) แปล "ยังไม่เผยแพร่" ครบทั้ง 3 ภาษาแล้วจึงเป็นข้อความ draft ที่ถูกต้องสำหรับขั้นฝังภายในเท่านั้น; `footer.contact` (`:146`) ยังเป็นข้อความเลื่อนประกาศช่องทางติดต่อรอ Owner ยืนยัน และ `footer.doc1–4` (`:142-145`) ยังเป็น path ข้อความ ไม่ใช่ href โฮสต์จริง — การเคลียร์ P3 จะเปลี่ยน sha ของหน้าเว็บที่ฝังจริง | `WEBSITE-COPY-I18N.md:30-33,138,142-146` |

## 8. สรุป Verdict

| ขอบเขต | Verdict |
|:--|:--|
| **ตารางแปลสำหรับฝังเว็บ (ขอบเขตคำอ้าง/สถานะ)** | **GO-MINOR** — แก้คีย์เดียวตาม G1 (`controls.language.th` ฝั่ง ZH: `中文（泰语）` → `泰语` ทั้งตารางบรรทัด 153 และ JSON บรรทัด 567) แล้วใช้ตารางนี้ฝังได้; Implemented/Pending ทั้ง 13 ข้อ Draft/Pre-release/figcaption Get-started FAQ และส่วนที่เหลือรักษาขอบเขตคำอ้างตรงต้นฉบับไทยครบ ไม่มีคำอ้าง/ตัวเลข/คำสรรเสริญใหม่ใน EN/ZH และ JSON ตรงตารางหลักทุกคีย์ |
| **เผยแพร่สาธารณะ** | ยัง **NO-GO** จนกว่า P1–P3 ใน §7 จะเคลียร์ (P1 ยืนยันไฟล์จริงวันเผยแพร่ / P2 reconcile R-03 หรือ Owner ยอมรับถ้อยคำแคบโดยชัดแจ้ง / P3 ตัดสินโฮสต์ ช่องติดต่อ และถอดข้อความ Draft ทุกภาษา) |

---

*ผู้ตรวจ: ตุลย์ (`@legal-tulya`) · 2026-12-11 · ตรวจบน `WEBSITE-COPY-I18N.md` sha256 `f02ca49d6bc2e762a593d5913e01be18f06bd7b03d1966ef0cc9e37974c419ca` เทียบ `WEBSITE-COPY.md`, `WEBSITE-CLAIMS-GUARDRAIL.md`, `docs/STATUS.md` — กรอบตรวจภายในองค์กร ไม่ใช่คำแนะนำทางกฎหมายวิชาชีพ การตัดสินเผยแพร่เป็นของ Owner (L5)*

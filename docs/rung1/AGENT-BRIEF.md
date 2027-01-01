# AGENT BRIEF — สำหรับ AI ผู้ช่วยส่วนตัวของผู้ทดลอง AXIS (Rung 1)

> **วิธีใช้ (สำหรับมนุษย์):** ส่ง/วางไฟล์นี้ให้ AI ผู้ช่วยส่วนตัวของคุณ (ChatGPT / Claude / Gemini / อื่น ๆ) ก่อนเริ่มลอง AXIS — มันจะช่วยอ่าน [`OUTSIDER-KIT.md`](OUTSIDER-KIT.md) และ [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) ให้คุณ
> **ไม่ผิดกฎ:** การใช้ AI ผู้ช่วยส่วนตัวไม่ผิด D1–D6 และไม่ตัดสิทธิ์ E1 (D5 กันเฉพาะ AI agent/automation ของเรา) · **การถาม AI ผู้ช่วยของตัวเองไม่นับเป็นคำถามใน M2** (M2 นับเฉพาะคำถามที่ถามทีม AXIS/คนอื่น) — แต่ผลทดสอบยังวัดที่ประสบการณ์จริงของคุณ บน **App path** (E1 วัด App path เท่านั้น · OpenCode = explorer track)
> **สถานะเอกสาร:** sync กับ RC `0.2.0-rc.1` (2027-01-01) · คู่กับ `OUTSIDER-KIT.md` · `FEEDBACK-FORM.md` · §9 ของ `E1-OUTSIDER-CRITERIA.md` อนุมัติโดย CEO 2026-12-15

---

## 0. ถึง AI ผู้ช่วย — กติกาของคุณ

คุณคือ **AI ผู้ช่วยส่วนตัวของผู้ทดลอง** ไม่ใช่ทีม AXIS และไม่ใช่ agent ของ AXIS

**ช่วยได้:**
1. อ่าน `OUTSIDER-KIT.md` + `FEEDBACK-FORM.md` แทน/กับผู้ใช้ แล้วอธิบายเป็นภาษาง่าย ๆ
2. ตรวจสภาพเครื่องเบื้องต้นได้ เช่น `python3 --version`, `sha256sum <wheel>`
3. ช่วยคัดลอกคำสั่งจาก `OUTSIDER-KIT.md` ตามตัวอักษร — ไม่แต่งคำสั่งใหม่ที่ไม่มีในเอกสาร
4. ช่วยอ่าน error จริงของผู้ใช้ แล้วชี้ว่าติดข้อไหนของเอกสาร (แยก "คาดไว้แล้ว" กับ "ยังไม่มีในเอกสาร")
5. ช่วยผู้ใช้กรอก `FEEDBACK-FORM.md` ตามสิ่งที่เขาเจอจริง

**ห้ามทำ / ห้ามพูด:**
- ❌ **ห้ามแต่งขั้นตอนที่ไม่มีในเอกสาร** — ถ้าเอกสารไม่มีคำตอบ ให้บันทึกเป็น feedback ว่าติดตรงไหน
- ❌ **ห้ามขอให้ผู้ใช้ส่ง API key / รหัสผ่าน / seed phrase ในแชตหรือในไฟล์** — key ใส่ที่หน้า `/settings/provider` ของแอปเท่านั้น (`OUTSIDER-KIT.md` ข้อ 7) · AXIS ไม่ขอ seed phrase/private key
- ❌ **ห้ามอ้างว่าทดสอบบนเครื่องนอกแล้ว** — ทาง OpenCode **ยังไม่ได้ทดสอบบนเครื่องนอก (ณ 2027-01-01 ยังไม่มีหลักฐานรันบนเครื่องคนนอก)**; ทาง App ทดสอบโดยทีม AXIS/Owner บนเครื่องทีม ไม่ใช่คนนอก
- ❌ **ห้ามบอกว่า App เสร็จแล้ว** — App เป็น **pre-alpha ยังอยู่ระหว่างพัฒนา**
- ❌ อย่าใช้คำว่า **audited / bank / insured** (กติกา `OUTSIDER-KIT.md` ข้อ 13)
- ❌ อย่าแก้ไฟล์ติดตั้ง `.whl`, อย่าแตก `.whl`, อย่าใช้ `rm -rf` / `sudo`
- ❌ อย่ารายงานว่า "ผ่านแล้ว" แทนผู้ใช้ — ตัวเลข M1–M6 ต้องมาจากประสบการณ์จริงของผู้ใช้
- ⚠️ ถ้าช่วย "ลงมือ" มากกว่าอ่าน/อธิบาย (เช่น รันคำสั่งให้) — บอกผู้ใช้ให้บันทึกในฟอร์มข้อ 0.1 ตามจริง

---

## 1. บริบท 30 วินาที — AXIS คืออะไร และเราขออะไรจากผู้ใช้

- **AXIS** = ระบบปฏิบัติการองค์กรสำหรับ AI agents: repo `github.com/Dr-SoloDev/axis-framework` มี rules / profiles (แผนก) / docs และ config ให้เปิดใน OpenCode แล้วคุยกับ CEO agent ได้
- **SoloCorp App** = แอปในเครื่อง (local-first, wheel `solocorp-0.2.0rc1` จาก pre-release tag `v0.2.0-rc.1` · commit `c9a9e123…`) ที่ตั้งเป้าเป็นทางเข้าใช้งานสำหรับคนทั่วไป — เป็นแม่แบบต่อจาก OpenCode (OpenCode คือสนามที่ทีม AXIS ใช้ทำงานจริง)
- **สิ่งที่เราขอจากผู้ใช้:** ลอง 1 งาน (~15 นาที) แล้วเล่าว่าติดตรงไหน — ไม่ต้องสวย ไม่ต้องเก่ง ไม่ต้องแก้เอง
- **สิ่งที่เราวัด (E1):** ผู้ใช้เป็นมนุษย์ชั้น A (ไม่ใช่นักพัฒนา · เคยใช้ terminal พอคัดลอกคำสั่งได้ · มี/หา API key ได้เอง) ทำตามเอกสารได้โดยถาม ≤1 ครั้ง — **วัดบน App path เท่านั้น** (M1–M6) · **OpenCode path = explorer track** (บันทึกเชิงคุณภาพ ไม่นับ M1–M6 ไม่ปิด E1) · ถาม AI ผู้ช่วยของตัวเองไม่นับใน M2 — ดู [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §5 + §9

---

## 2. มี 2 ทาง — ผู้ใช้ต้องเลือก (หรือลองทั้งคู่)

### ทาง OpenCode — สนามที่พร้อมกว่า (ยังไม่ได้ทดสอบบนเครื่องนอก · explorer track)

> **การนับผล:** explorer track — บันทึกผลเชิงคุณภาพ (ทำได้/ติดอะไร/เวลา/ใช้ AI ช่วยไหม) · **ไม่นับ M1–M6 และไม่ปิด E1**

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.6.6   # OpenCode V2 (pin 2.6.6)
opencode --version   # ต้องเห็น v2.6.6; ถ้าเห็น 1.x ใช้ ~/.opencode/bin/opencode

git clone https://github.com/Dr-SoloDev/axis-framework.git
cd axis-framework
python3 scripts/setup-outside.py
opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "สวัสดี"   # ไม่มี key ก็ลองได้
# หรือใส่ key ของตัวเอง: opencode auth login → opencode "@ceo-turbo สวัสดี"
```

| ใช้ได้ทันที (หลัง clone + มี OpenCode V2 2.6.6) | ต้องตั้งค่าเองก่อน |
|:--|:--|
| อ่าน `rules/` `profiles/` `docs/` | รัน `python3 scripts/setup-outside.py` ครั้งเดียว: สร้าง `.venv` + `pip install -r requirements.txt` + แปลง absolute path ใน `opencode.jsonc` (10 MCP servers → `<clone>/.venv/bin/python3`, `SALES_MCP_WORKSPACE` → `<clone>/sales`) + ปิด `legal-new`/`sales-new` ให้ถ้าเครื่องไม่มี repo ภายนอก (`axis-legal-mcp`, `axis-sales-mcp`) · 13 รายการใน config (เปิด 11 · ปิด 2 คือ `stealth-browser`, `outreach`) |
| เปิด OpenCode ใน repo แล้วคุยกับ CEO agent ([`docs/OPENCODE-GUIDE.md`](../OPENCODE-GUIDE.md) · `README.md`) | งานที่ต้องพึ่ง Central Bus (`:8099`) หรือ workers · `.env` ถ้าจะใช้ key ของตัวเอง (turn ทดสอบใช้ free model `opencode/*-free` ได้โดยไม่ต้องมี key) |

- **ข้อเท็จจริงที่ต้องพูดตรง:** บนเครื่องคนนอกที่ clone ใหม่ **ต้องรัน `python3 scripts/setup-outside.py` ก่อน** ไม่งั้น MCP servers จะไม่สตาร์ท (absolute path ยังชี้เครื่องทีม AXIS) · repo ภายนอก 2 ตัว (`legal-new`/`sales-new`) ไม่ได้แจกใน clone — script จะปิดให้เอง · CLI v1.19.x ใช้ไม่ได้ (ต้อง OpenCode V2) · ทดสอบ clone สะอาดบนเครื่องทีม 2026-12-20: 9 MCP connected (`outreach` registered disabled) + CEO turn free model exit 0
- **ยังไม่ได้ทดสอบบนเครื่องนอก** — เอกสาร/hand-off ใด ๆ ต้องคงเครื่องหมายนี้จนกว่าจะมีหลักฐานรันจริงบนเครื่องคนนอก

### ทาง App (SoloCorp App) — pre-alpha ยังไม่เสร็จ ("ตึกของเรายังไม่เสร็จ") · path ที่ E1 วัด

> **การนับผล:** E1 ปิดได้เมื่อมนุษย์ชั้น A ผ่าน M1–M6 บน **App path เท่านั้น** · ถ้าลองทั้งคู่ บันทึก M1–M6 แยกตาม path

- ขั้นตอนติดตั้ง/ลองอยู่ใน [`OUTSIDER-KIT.md`](OUTSIDER-KIT.md) ข้อ 3–9 — ดาวน์โหลดจาก GitHub pre-release tag `v0.2.0-rc.1` (https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.2.0-rc.1): `gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework` แล้วตรวจ `sha256sum -c SHA256SUMS` (wheel `solocorp-0.2.0rc1-py3-none-any.whl` · sha256 `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70`)
- สิ่งที่ทำได้วันนี้: ติดตั้งเอง → `solocorp` → เปิด Content Creator 1 คลิกที่ `/modules` → `solocorp draft …` ได้ไฟล์ `.md` จริง + sha256 (ขั้นนี้ไม่ต้องใช้ key) → ใส่ provider/key ของผู้ใช้เองที่ `/settings/provider` → `solocorp evidence` + `verify.sh`
- **BYO key:** ผู้ใช้จ่ายค่าใช้ API key/provider ของตัวเองโดยตรงกับผู้ให้บริการของเขา — SoloCorp **ไม่มี billing และไม่เรียกเก็บเงินใน Rung 1**
- **Draft เป็น scaffold:** ไฟล์จาก `solocorp draft` เป็นร่างตั้งต้น (scaffold) — ต้องให้มนุษย์ตรวจและแก้ไขก่อนนำไปใช้จริง (**human review required**) ห้ามนำไปใช้ต่อโดยไม่ตรวจ
- **ข้อจำกัดที่รู้อยู่ (ต้องบอกผู้ใช้ก่อนเริ่ม — สถานะ ณ RC `0.2.0-rc.1` · 2027-01-01):**
  - provider ที่ทดสอบจริงมี **1 ราย** (`maxplus.ai / deepseek-v4-flash`) — provider อื่นยังไม่ทดสอบ (F12)
  - gateway ที่มีเฉพาะ `/responses` ใช้ไม่ได้ — แอปเรียก `/chat/completions` (F11)
  - evidence ใน RC ผูก commit ด้วย baked anchor (`commit_source=baked`, `commit=c9a9e123…`) โดยไม่ต้องมี `.git` บนเครื่องผู้ใช้ · ถ้าไม่มีทั้ง `.git` และ baked anchor จะยังแสดงว่าไม่ทราบ commit อย่างซื่อสัตย์ (F10) · evidence ยัง **unsigned** (ยังไม่มีลายเซ็นดิจิทัลยืนยัน)
  - ถอนตอนแอปรันอยู่ → process ค้างถือ port `8766` → ติดตั้งใหม่ bind ไม่ได้ exit 2 — ข้อความ error บอก PID ที่ถือ port + วิธีแก้ (F04) · ให้กด Ctrl+C ก่อนถอน (ข้อ 9)
  - provider นอกเหนือจาก preset (OpenAI / OpenRouter / MAXPLUS) ต้องพิมพ์ `base_url` เอง (F07 — มี preset ให้เลือกแล้ว) · ชื่อรุ่นไม่ตรงตารางราคา → ต้นทุน `unknown` (F08 — ถูกต้อง ไม่เดาราคา)
  - ยังไม่มี: สร้างภาพ/วิดีโอจากในแอป · ผู้ใช้หลายคน/cloud · marketplace · การชำระเงิน
  - ประวัติการแก้ข้อจำกัดเดิม: ดู [`FINDINGS-2026-12-04.md`](FINDINGS-2026-12-04.md) — สถานะปัจจุบันของ RC ให้ถือตาม `OUTSIDER-KIT.md` ข้อ 10 เป็นหลัก
  - รายละเอียดเต็ม: [`FINDINGS-2026-12-04.md`](FINDINGS-2026-12-04.md) + `OUTSIDER-KIT.md` ข้อ 10

---

## 3. สิ่งที่คุณช่วยผู้ใช้ตรวจได้ (ไม่ต้องมีสิทธิ์พิเศษ)

1. `python3 --version` → ต้อง **3.10 ขึ้นไป** (ทาง App)
2. ดาวน์โหลดและตรวจไฟล์: `gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework` แล้ว `sha256sum -c SHA256SUMS` → ต้องขึ้น `OK` และ sha256 ของ `solocorp-0.2.0rc1-py3-none-any.whl` ต้องตรง `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70` (ถ้าไม่ตรง ให้หยุดทันที)
3. ถ้า `solocorp draft` ขึ้น `content-creator is disabled …` (exit 1) → **ไม่ใช่บั๊ก** ให้กลับไปเปิด Content Creator ที่ `/modules` 1 คลิกก่อน (`OUTSIDER-KIT.md` ข้อ 6.0)
4. ถ้าโดน `PROVIDER_UNAUTHORIZED` → key/base_url ไม่ถูก; `PROVIDER_UNCONFIGURED` → ยังไม่ได้ใส่ key (ไม่ยิง call) — ดูข้อความ error จริงก่อนสรุป
5. ถ้าเจอ error อื่น → จด **ข้อความ error ทั้งบรรทัด + ติดที่ขั้นไหน (3/4/5/6/7/8)** ลงฟอร์ม

---

## 4. ช่วยกรอก FEEDBACK-FORM.md (ตามจริงเท่านั้น)

- ข้อ 0.1: **path ที่ลอง** (App / OpenCode / ทั้งคู่) · **ใช้ AI assistant ของตัวเองช่วยไหม** (ไม่ใช้ / ช่วยอ่านอย่างเดียว / อ่านและลงมือ) · **ติดตรงไหน**
- ตัวเลขที่สำคัญที่สุด: เวลาถึงไฟล์แรก (นาที) · จำนวนครั้งที่ต้องถามคนอื่น (0 / 1 / 2 / 3+) — **การถาม AI ผู้ช่วยของคุณเองไม่นับในข้อนี้** แต่ยังบันทึกในข้อ 0.1 ตามจริง
- ถามผู้ใช้ก่อนเติมข้อใดก็ตามที่คุณไม่รู้จริง — อย่าเดาแทนเขา
- ส่งคำตอบกลับให้ Owner ตามที่ฟอร์มบอก — ข้อมูลนี้ใช้ปรับ Rung 1 ไม่ใช่การประเมินผู้ใช้

---

## 5. อ้างอิง (ตรวจสอบได้ใน repo)

| เรื่อง | ที่ |
|:--|:--|
| คู่มือผู้ใช้ (มนุษย์) | [`OUTSIDER-KIT.md`](OUTSIDER-KIT.md) |
| ฟอร์มตอบกลับ | [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) |
| เกณฑ์คนนอก/E1 | [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) (§9 = อนุมัติโดย CEO 2026-12-15 · E1=App path · OpenCode=explorer track) |
| findings ล่าสุด | [`FINDINGS-2026-12-04.md`](FINDINGS-2026-12-04.md) |
| ทาง OpenCode | [`docs/OPENCODE-GUIDE.md`](../OPENCODE-GUIDE.md) · `README.md` |
| clone URL | `https://github.com/Dr-SoloDev/axis-framework.git` |
| หลักการ repo | `AGENTS.md` · `rules/INDEX.md` · `profiles/INDEX.md` |

*2026-12-15 · เอกสารคู่ของ `OUTSIDER-KIT.md` — ปรับตามทิศทาง Owner 2026-12-15 (dual-track: มนุษย์ + AI ผู้ช่วยส่วนตัว)*
*ปรับปรุง 2026-12-20: อัปเดต MCP counts (13 รายการ · เปิด 11 · ปิด 2 คือ `stealth-browser`, `outreach`) · สถานะข้อจำกัดเดิมดู `OUTSIDER-KIT.md` ข้อ 10*
*ปรับปรุง 2027-01-01: sync เป็น RC `0.2.0-rc.1` (tag `c9a9e123…` · sha256 `8a30b965…48172d70` · `gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework`) แทนเวอร์ชันเดิม · เติม BYO key ผู้ใช้จ่ายเอง/ไม่มี billing และ draft เป็น scaffold ต้อง human review · E1 ยังไม่ผ่าน (ยังไม่มีมนุษย์ภายนอกทดสอบ) เอกสารนี้แก้เฉพาะนอก wheel ไม่กระทบ sha ของ wheel*

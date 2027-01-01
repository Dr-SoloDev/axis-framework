# ชุดส่งมอบให้คนนอก — AXIS Rung 1

> **ใช้เอกสารนี้เมื่อ:** จะให้คนที่ **ไม่ใช่ทีมเรา** ลอง AXIS บนเครื่องตัวเอง
> **สิ่งที่เราขอ:** ลอง 1 งาน แล้วเล่าว่าติดตรงไหน — ไม่ต้องสวย ไม่ต้องเก่ง ไม่ต้องแก้เอง
> **เวลาที่ต้องใช้:** ~15 นาที
> **มี 2 ทางให้เลือก** (สรุปอยู่ข้อถัดไป) · ถ้าคุณมี **AI ผู้ช่วยส่วนตัว** ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มันอ่านได้เลย
> **เวอร์ชันที่ตรวจ:** คำแนะนำในเอกสารนี้ตรวจกับ wheel `solocorp-0.2.0rc1-py3-none-any.whl` (pre-release tag `v0.2.0-rc.1` · commit `c9a9e123…` · sha256 `8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70`) — wheel เวอร์ชันอื่นหน้าตา/พฤติกรรมอาจต่างจากเอกสาร
>
> **ดาวน์โหลด:** GitHub pre-release `v0.2.0-rc.1` ที่ https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.2.0-rc.1 — QA โหลด asset จาก Release จริงและตรวจแล้ว (§5.1 PASS: `sha256sum -c SHA256SUMS` exit 0 และ sha ตรงบรรทัดด้านบน) · คำสั่งดาวน์โหลด/ตรวจไฟล์อยู่ในข้อ 3 และคำสั่งติดตั้งอยู่ในข้อ 4

---

## เริ่มตรงไหนก่อน — 2 ทาง (ตัดสินใจตรงนี้)

> เลือกได้ว่าจะเริ่มที่ **OpenCode** หรือ **App ของเรา** — ลองทั้งคู่ก็ได้ · ไม่มีค่าใช้จ่ายจากเรา

### ทาง OpenCode — สนามที่พร้อมกว่า (ทีม AXIS ใช้ทำงานจริงเป็นประจำ · explorer track)

OpenCode คือโปรแกรมที่ทีม AXIS เปิด repo นี้แล้วคุยกับ CEO agent ได้เลย — เป็น **แม่แบบ** ของ SoloCorp App (แอปตั้งเป้าให้เทียบเท่าหรือดีกว่า)
ถ้าคุณอยากลอง "สนามที่มีความพร้อมกว่าตอนนี้" → **เริ่มทางนี้**
> **สถานะการนับผล:** OpenCode path = **explorer track** — บันทึกผลเชิงคุณภาพ (ทำได้/ติดอะไร/เวลา/ใช้ AI ช่วยไหม) · **ไม่นับ M1–M6 และไม่ปิด E1** (E1 วัดที่ App path เท่านั้น)

### 0. ติดตั้ง OpenCode V2 (pin 2.6.6)

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.6.6
opencode --version      # ต้องเห็น v2.6.6 — ถ้าเห็น 1.x แปลว่า PATH ยังชี้ตัวเก่า → ใช้ ~/.opencode/bin/opencode
```
> ทางเลือก: `npm install -g @opencode/cli@2.6.6` (official docs 2026-12-20; `@opencode/cli` latest = 2.6.6) · CLI v1.19.x **ปฏิเสธ** `opencode.jsonc` (permission schema V2)

```bash
git clone https://github.com/Dr-SoloDev/axis-framework.git
cd axis-framework
python3 scripts/setup-outside.py      # สร้าง .venv + ติดตั้ง deps + แปลง path ใน opencode.jsonc ให้เป็น clone ของคุณ
# ยังไม่มี provider key? ลอง turn แรกด้วย free model:
opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "สวัสดี"
# หรือใส่ key ของคุณเอง (opencode auth login) แล้วใช้: opencode "@ceo-turbo สวัสดี"
```

- **ต้องมี:** OpenCode V2 (pin 2.6.6) + Git + Python 3.10+ · model/key ของคุณเอง **หรือ** free model `opencode/*-free` สำหรับ turn ทดสอบ — พิสูจน์ 2026-12-20: `opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "…"` → exit 0 ตอบ `OK` โดยไม่ใช้ key (ส่วน `opencode run` เปล่า ๆ เลือก `prime-intellect/intellect-4` แล้ว fail `No cookie auth credentials found`)
- **`scripts/setup-outside.py` ทำอะไร (รันซ้ำได้ ไม่ลบอะไร):**
  1. สร้าง `.venv` + `pip install -r requirements.txt` (ข้ามถ้า venv มี dependencies ครบแล้ว · `--dry-run` ดูอย่างเดียวก่อนได้)
  2. แปลง absolute path ใน `opencode.jsonc` เป็นของ clone คุณ: 10 MCP servers ใน repo (`.venv/bin/python3`) + `SALES_MCP_WORKSPACE` → `<clone>/sales` (ยังคงเป็น absolute ตาม Worktree MCP Contract — ห้ามใช้ relative)
  3. ถ้าเครื่องคุณไม่มี repo ภายนอก `axis-legal-mcp` / `axis-sales-mcp` → เขียน `.opencode/opencode.json` (gitignored) ปิด 2 ตัวนั้น (`legal-new`, `sales-new`) ให้เอง · `stealth-browser` ปิดอยู่แล้ว (config 13 รายการ: เปิด 11 · ปิด 2 คือ `stealth-browser`, `outreach`)
- **หลัง setup:** `opencode mcp list` ควรเห็น MCP ใน repo 10 ตัว registered — 9 ตัว connected (`central-bus`, `cto`, `content-creator`, `departments`, `cmo`, `web3`, `cfo`, `coo`, `axis-status`) + `outreach` disabled (เปิดจาก MCP hub เมื่อพร้อม) · `stealth-browser` disabled · `legal-new` / `sales-new` disabled (ถ้าไม่มี repo ภายนอก)
  - ถ้าเป็นครั้งแรกที่ service เพิ่งสตาร์ท `mcp list` อาจยังขึ้น `No MCP servers configured` — รันซ้ำอีกครั้งจะเห็นสถานะจริง (ทดสอบ 2026-12-20)
- **ยังต้องตั้งค่าเอง:** `.env` เฉพาะเมื่อจะใช้ key ของตัวเอง (`cp .env.example .env` แล้วใส่ key) · งานที่ต้องพึ่ง Central Bus (`:8099`) หรือ workers ก็ต้องเปิด service เอง
- **สถานะทดสอบ (2026-12-20):** clone สะอาด + venv ใหม่ + HOME แยก บนเครื่องทีม → setup exit 0 · V2 `debug config` ผ่าน · `opencode mcp list` = 9 connected + 4 disabled (`stealth-browser`, `outreach`, `legal-new`, `sales-new`) · CEO turn ผ่านด้วย free model — **ยังไม่ใช่เครื่องคน Outsider จริง/ยังไม่มีมนุษย์ภายนอกทดสอบ**

### ทาง App (SoloCorp App) — ตึกของเราที่ยังไม่เสร็จ (pre-alpha)

App คือแอปในเครื่องจาก wheel `solocorp-0.2.0rc1` (pre-release tag `v0.2.0-rc.1`) — เอกสารนี้พาทำทีละขั้นที่ **ข้อ 3–9** และเป็น **path เดียวที่ E1 วัด** — เกณฑ์ M1–M6 อยู่ที่ [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §5 (ตารางข้อ 12 ด้านล่างเป็นสรุป E1–E7 แบบเดิม) — E1 ปิดได้เมื่อมนุษย์ชั้น A ผ่าน M1–M6 บน App path เท่านั้น

- **สถานะ: pre-alpha · ยังอยู่ระหว่างพัฒนา** — อย่าคาดหวังความครบเหมือนโปรแกรมที่ขายแล้ว
- **ได้อะไร:** ติดตั้งเอง → เปิด Content Creator 1 คลิก → `solocorp draft` ได้ไฟล์ `.md` จริง + sha256 (ไม่ต้องใช้ key) → ใส่ key เอง → `solocorp evidence` + `verify.sh`
- **ข้อจำกัดที่รู้อยู่:** ดู **ข้อ 10** — เช่น provider ที่ทดสอบจริงมีรายเดียว (`maxplus.ai`), หลักฐานใน RC ผูก commit ด้วย baked anchor (F10 · ดูตารางข้อ 10) แต่ evidence ยัง unsigned, gateway เฉพาะ `/responses` ใช้ไม่ได้, ถอนตอนแอปรันอยู่แล้ว port ค้าง (มี guard บอก PID แล้ว)

### ถ้าคุณมี AI ผู้ช่วยส่วนตัว (ChatGPT / Claude / Gemini / อื่น ๆ)

- ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มันอ่านได้เลย — เขียนไว้ให้ AI ช่วยคุณอ่าน/ตรวจ/แก้ error
- **ไม่ผิดกฎ ไม่ตัดสิทธิ์ E1** — ข้อห้าม D5 กันเฉพาะ AI agent/automation **ของเรา** ([`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §2)
- แต่ผลการทดสอบยังวัดที่ **คุณ** — ตอบ [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) ตามที่คุณเจอเอง และบอกเราด้วยว่าใช้ AI ช่วยไหม (มีคำถามในข้อ 0.1 ของฟอร์ม)

---

## 1. AXIS คืออะไร (30 วินาที)

> AXIS คือ **โปรแกรมบนเครื่องคุณ** ที่จำลอง "องค์กร" ให้ทำงานแทนคุณ
> มีแผนก (content, การเงิน, กฎหมาย, การตลาด ฯลฯ) รับบรีฟแล้วส่งงานกลับมาเป็น **ไฟล์จริง**
>
> - **ไม่ต้องมี account** · **ไม่ต้องสมัคร** · **ไม่มีเซิร์ฟเวอร์ของเรา**
> - ข้อมูลทุกอย่างอยู่บนเครื่องคุณ · เปิดได้เฉพาะ `127.0.0.1` (คนอื่นในวงเน็ตเวิร์กเข้าไม่ได้)
> - AI ที่ใช้ **เป็น key ของคุณเอง** (ต้องมีเฉพาะขั้นที่ 7 — ขั้นที่ 6 ไม่ต้องใช้ key)
>
> **งานแรกต้องเปิดโมดูล Content Creator ก่อน 1 คลิก** — ทำที่หน้า Modules ในแอป (ขั้นที่ 6 บอกทีละสเต็ป)

---

## 2. สิ่งที่ต้องมี (สำหรับทาง App)

| ต้องมี | ค่า |
|:--|:--|
| Python | **3.10 ขึ้นไป** (`python3 --version`) |
| pipx | แนะนำ — หรือใช้ `venv` (ทาง B) |
| อินเทอร์เน็ต | **ต้องมีตอนติดตั้ง** (pip ดึง dependencies จาก PyPI) |
| ไฟล์ติดตั้ง | `solocorp-0.2.0rc1-py3-none-any.whl` + `SHA256SUMS` จาก GitHub pre-release `v0.2.0-rc.1` (https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.2.0-rc.1) |
| API key ของโมเดล | เฉพาะขั้นที่ 7 (OpenAI-compatible) |
| AI ผู้ช่วยส่วนตัว (ไม่บังคับ) | ใช้ช่วยอ่าน/แก้ error ได้ — ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มัน |

ไม่ต้องมี: Docker · GPU · บัญชี GitHub · key จากเรา

> **ค่าใช้จ่าย key:** ผู้ใช้จ่ายค่าใช้ API key/provider ของท่านเองกับผู้ให้บริการของท่านโดยตรง — SoloCorp **ไม่มี billing และไม่เรียกเก็บเงินใน Rung 1** (ข้อความ “ไม่มีค่าใช้จ่ายจากเรา” ในเอกสารนี้หมายถึงฝั่ง SoloCorp เท่านั้น ไม่ใช่ค่า key ของท่าน)

> ทาง OpenCode มีสิ่งที่ต้องมีต่างออกไป (OpenCode + model/key ของคุณเอง + Git) — ดู «เริ่มตรงไหนก่อน» ด้านบน

---

## 3. ตรวจไฟล์ก่อนติดตั้ง

**ทาง A — ดาวน์โหลดด้วย `gh` (รันในโฟลเดอร์ว่างได้ ไม่ต้องอยู่ใน git repo):**

```bash
gh release download v0.2.0-rc.1 --repo Dr-SoloDev/axis-framework
sha256sum solocorp-0.2.0rc1-py3-none-any.whl
# ต้องได้: 8a30b9652e7f0d30af3807af899ef0f8006003c8c563b57e5f2f459d48172d70
sha256sum -c SHA256SUMS
# ต้องขึ้น: solocorp-0.2.0rc1-py3-none-any.whl: OK
```

> ถ้าไม่ตรง **หยุดทันที** — ไฟล์อาจถูกแก้ระหว่างทาง

**ทาง B — ดาวน์โหลดผ่านเบราว์เซอร์ (ไม่ต้องใช้ `gh`):** เปิดหน้า pre-release https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.2.0-rc.1 แล้วดาวน์โหลดไฟล์จากลิงก์ตรงต่อไปนี้ แล้วตรวจด้วย `sha256sum -c SHA256SUMS` แบบเดียวกับทาง A:
- wheel: https://github.com/Dr-SoloDev/axis-framework/releases/download/v0.2.0-rc.1/solocorp-0.2.0rc1-py3-none-any.whl
- `SHA256SUMS`: https://github.com/Dr-SoloDev/axis-framework/releases/download/v0.2.0-rc.1/SHA256SUMS

---

## 4. ติดตั้ง

> ⚠️ **ห้ามแตกไฟล์ `.whl`** — ข้างในเป็น zip จริง แต่ **ต้องส่งไฟล์ให้ pipx/pip ตรง ๆ**
> ถ้าแตกเองจะไม่มี dependencies และไม่มีคำสั่ง `solocorp` → ใช้งานไม่ได้
> (เหมือน `.exe` ที่ต้อง “ติดตั้ง” ไม่ใช่แตกไฟล์)

### ทาง A — pipx (แนะนำ)

```bash
pipx install ./solocorp-0.2.0rc1-py3-none-any.whl
solocorp --help          # ต้องเห็น usage
```

### ทาง B — venv (ถ้าไม่มี pipx)

```bash
python3 -m venv ~/.venvs/solocorp
~/.venvs/solocorp/bin/pip install ./solocorp-0.2.0rc1-py3-none-any.whl
~/.venvs/solocorp/bin/solocorp --help
```

---

## 5. เปิดแอป

```bash
solocorp
# SoloCorp App on http://127.0.0.1:8766  (loopback only)
```

เปิด `http://127.0.0.1:8766` แล้วลอง:
- `/` หน้าแรก
- `/modules` ต้องเห็นโมดูลหลัก 3 ตัว (`solocorp`, `central-bus`, `cto`) สถานะ **enabled** พร้อมป้าย **ล็อก** · โมดูลอื่นขึ้น `disabled`
  — จำนวนรวมอาจต่างกันตามเวอร์ชันที่คุณติดตั้ง ไม่ต้องตรงกับเอกสาร
- `/settings/provider` (ขั้นที่ 7 ค่อยใส่ key)

> พอร์ตไม่ว่าง → exit 2 พร้อมข้อความ · ถ้าสั่ง bind host อื่น → exit 3 (โดยดีไซน์)

---

## 6. งานแรก — ได้ไฟล์จริง (ยังไม่ต้องใช้ key)

### 6.0 เปิด Content Creator ที่หน้า Modules (1 คลิก)

1. เปิด `http://127.0.0.1:8766/modules` — หน้า **MCP hub**
2. หาการ์ด **Content Creator** (`content-creator`) — ตอนนี้สถานะขึ้น **`disabled`**
3. กดสวิตช์เปิดที่การ์ดนั้น (สวิตช์เดียว ไม่มีฟอร์มให้กรอก)
4. ต้องเห็นสวิตช์เปิด + สถานะเปลี่ยนเป็น **`connecting`** — พอโมดูลเชื่อมต่อได้จะเปลี่ยนเป็น `connected`
   (`enabled` = เปิดในตั้งค่า · `connected` = เชื่อมต่อแล้ว · ถ้าไม่มาให้ดู `Last error`)

> ค่าเริ่มต้นของการติดตั้งใหม่เปิดแค่ `solocorp`, `central-bus` และ `cto`
> (สามตัวนี้ล็อกไว้ ปิดไม่ได้) — โมดูลอื่นปิดอยู่จนกว่าคุณจะเปิดเอง

### 6.1 สั่งงาน

```bash
solocorp draft \
  --title "ทดสอบระบบครั้งแรก" \
  --topic "อธิบายว่าทำไมทีมเล็กควรมีระบบจัดการงาน" \
  --audience "เจ้าของธุรกิจ 10 คน"
```

### 6.2 ผลลัพธ์ที่ควรเห็น (JSON)

> (ตัวอย่างย่อ — JSON จริงมีคีย์เพิ่ม: `filename`, `bytes`, `data_root`, `provider`)

```json
{
  "status": "completed",
  "task_id": "task-20de89d44578",
  "tool": "create_content_draft",
  "module": "content-creator",
  "artifact": "/home/<you>/.local/share/solocorp/central_bus/content/<ชื่อ>.md",
  "sha256": "afd8f5a9…",
  "human_review_required": true
}
```

- **เปิดไฟล์ที่ `artifact`** — ไฟล์จริง + อ่านได้
- เนื้อหาเป็น **scaffold + Brief + Brand Context + โครงสำเร็จรูป** (เช่น Hook / Outline / Draft) · `Draft` และช่อง `[...]` อาจเป็น placeholder ไม่ใช่งานเผยแพร่
- `human_review_required` = true → **ต้องคนเติม/รีวิวก่อนใช้** · เนื้อหาจากโมเดลในแชต (ขั้นที่ 7) ไม่ได้เซฟกลับในไฟล์นี้โดยอัตโนมัติ
- ไฟล์หลักฐานทั้งหมดอยู่ที่ `~/.local/share/solocorp/`
  (Windows/macOS: ดู path ที่พิมพ์ออกมาใน `artifact`)
- ถ้า `status` เป็น `failed` → ไม่มีไฟล์จริง ให้ส่งข้อความ error กลับมา

> **ถ้ายังไม่ได้เปิดโมดูลในขั้น 6.0** คำสั่งจะจบด้วย **exit 1** และพิมพ์แบบนี้ —
> **นี่คือพฤติกรรมที่ถูกต้อง ไม่ใช่บั๊ก** กลับไปเปิดที่ขั้น 6.0 แล้วรันใหม่:
>
> ```
> solocorp draft failed: content-creator is disabled (it starts disabled in the default module set).
> hint: run `solocorp`, open Modules (MCP hub), enable content-creator, then run `solocorp draft` again.
> ```

> **ขั้นนี้พิสูจน์ว่า** ติดตั้งได้ · โมดูลทำงาน · ได้ไฟล์จริง + sha256

---

## 7. ใส่ key ของคุณ + ลอง AI 1 turn

1. เปิด `http://127.0.0.1:8766/settings/provider`
2. ใส่ provider / model / **API key ของคุณ** → Save
3. กลับไปหน้าแชต พิมพ์บรีฟสั้น ๆ เช่น *"เขียนโพสต์เปิดตัวบริการของเรา"*
4. ต้องได้คำตอบ + task ที่มีไฟล์

```bash
# ตรวจต้นทุนก่อนรัน (ไม่เสียเงิน ไม่เรียก provider)
solocorp draft --title "x" --topic "y" --audience "z" --estimate
# ≈ $0.0006 (in ~100 / out ~800 tokens) · <model>
```

> ถ้า key ไม่ถูกต้อง → ต้องขึ้น `PROVIDER_UNAUTHORIZED` (ไม่ใช่ crash)
> ถ้าไม่ได้ใส่ key → ขึ้น `PROVIDER_UNCONFIGURED` และ **ไม่ยิง call**

---

## 8. เก็บหลักฐานที่คนอื่นตรวจซ้ำได้

```bash
solocorp evidence --task <task_id จากข้อ 6> --out ./my-evidence
bash ./my-evidence/verify.sh
# OK: bundle intact (… listed files)  → exit 0
```

- แก้ไฟล์ใน bundle 1 byte → `verify.sh` ต้อง exit **1**
- bundle มี: `MANIFEST.md` · `task.json` · `artifact/` · `SHA256SUMS` · `usage.json` · `verify.sh`

> Windows: ต้องมี **Git Bash / Git for Windows** สำหรับ `verify.sh` — ถ้าไม่มี bash ให้ติดตั้ง Git for Windows จากเว็บไซต์ทางการของ Git (git-scm.com) แล้วเปิด Git Bash ที่มากับตัวติดตั้งมารันคำสั่ง · คำสั่ง `solocorp evidence` เองไม่ต้องใช้ bash

---

## 9. ถอนการติดตั้ง (ปิดแอปก่อน)

> **กด Ctrl+C ใน terminal ที่รัน `solocorp` ก่อนถอน** — ถ้าถอนตอนแอปรันอยู่
> จะเหลือ process ค้างถือ port 8766 (ต้องหา PID มาปิดเองด้วย `ss -ltnp | grep 8766`
> หรือ `lsof -nP -iTCP:8766`)

```bash
pipx uninstall solocorp
# ข้อมูล/key ไม่ถูกลบ: rm -r ~/.local/share/solocorp   (เมื่อแน่ใจ)
```

## 10. AXIS ทำได้วันนี้ / ยังทำไม่ได้

> **สถานะ App: pre-alpha — ยังอยู่ระหว่างพัฒนา ("ตึกของเรายังไม่เสร็จ")**
> ตารางด้านล่างคือสิ่งที่ทดสอบแล้ว (บนเครื่องทีมเรา + CI) และข้อจำกัดที่รู้อยู่ ณ 2027-01-01 (RC `0.2.0-rc.1`)

### ✅ ทำได้

| เรื่อง | สถานะ |
|:--|:--|
| ติดตั้งเองบนเครื่องตัวเอง (Linux/Windows/macOS) | ✅ มี CI smoke ทุก OS |
| Content draft → ไฟล์จริง + sha256 | ✅ เปิด Content Creator ก่อน (1 คลิก) · ไม่ต้องใช้ key |
| ใส่ provider/key ของตัวเอง + AI turn | ✅ |
| เห็นต้นทุนก่อนรัน | ✅ (รุ่นที่รู้จัก) |
| ชุดหลักฐาน + `verify.sh` | ✅ ตรวจการแก้ไฟล์/ไฟล์เกิน |
| เลือกเปิด/ปิดโมดูล + ดูสุขภาพ | ✅ ทุกโมดูลที่ไม่ล็อก · 3 ตัวหลัก (`solocorp`, `central-bus`, `cto`) ล็อกไว้ |

### ❌ ยังทำไม่ได้ (บอกตรง ๆ)

| เรื่อง | สถานะ |
|:--|:--|
| สร้างภาพ/วิดีโอจริงจากในแอป | ยังไม่เปิดใน Rung 1 |
| ผู้ใช้หลายคน / ทีม / cloud | ไม่มี — local-first เท่านั้น |
| marketplace / ติดตั้ง MCP ของคนอื่น | ยังไม่มี (Rung 2) |
| การชำระเงิน / ปลดล็อกแพ็ก | ยังไม่มี (Rung 3) |
| รับประกันผลของโมเดล | ไม่มี — ไม่ใช่คำแนะนำทางกฎหมาย/แพทย์/การเงิน |

### ⚠️ ข้อจำกัดที่รู้อยู่ของ App (สถานะ ณ RC `0.2.0-rc.1` · 2027-01-01 — ประวัติ walkthrough เดิม 2026-12-04 สำหรับ F04/F08/F11/F12 และแถว F10 อัปเดตตามพฤติกรรม RC ที่ QA พิสูจน์แล้ว)

| เรื่อง | สิ่งที่คุณอาจเจอ | สถานะ |
|:--|:--|:--|
| ถอนตอนแอปรันอยู่ (F04) | process ค้างถือ port `8766` → ติดตั้งใหม่แล้ว bind ไม่ได้ (exit 2) · ข้อความ error บอก PID ที่ถือ port + วิธีแก้ (`kill <pid>` หรือ `SOLOCORP_APP_PORT`) · วิธีปิดดูข้อ 9 | แก้แล้วใน wheel v0.1.1 (guard ในโค้ด) — ยังควรกด Ctrl+C ก่อนถอน |
| หลักฐานผูก commit (F10) | **RC `0.2.0-rc.1`:** wheel ที่ build จาก git worktree มี baked anchor ในตัว — evidence แสดง `commit_source=baked` และ `commit=c9a9e123…` โดยไม่ต้องมี `.git` บนเครื่องผู้ใช้ · กรณีไม่มีทั้ง `.git` และ baked anchor ระบบยังแสดงว่าไม่ทราบ commit (`unknown`) อย่างซื่อสัตย์ ไม่เดา commit ให้ และ evidence ยัง **unsigned** | แก้แล้วใน RC `0.2.0-rc.1` (QA พิสูจน์จาก handed-off wheel: `commit_source=baked`, commit ตรง anchor `c9a9e123…`) — **ห้ามเคลมว่า evidence เป็น signed/audited** |
| gateway เฉพาะ `/responses` (F11) | provider ที่มีแต่ `/responses` ใช้ไม่ได้ (แอปเรียก `/chat/completions` เท่านั้น) | ยังไม่รองรับ |
| ทดสอบ vendor เดียว (F12) | พิสูจน์กับ `maxplus.ai / deepseek-v4-flash` รายเดียว — provider อื่นยังไม่ทดสอบ | ยังไม่เพิ่ม vendor ที่ 2 |
| ชื่อรุ่นพิมพ์อิสระ (F08) | ชื่อรุ่นไม่ตรงตารางราคา → ต้นทุนขึ้น `unknown` (พฤติกรรมถูก — ไม่เดาราคา) | ยังไม่แก้ |
| Departments bridge หมดอายุ | bridge `departments` มีวันหมดอายุ **2027-01-31** — การขยายอายุ/ปลดออกยังรอ CEO เคาะ (W-4) และ AXIS จะประกาศการตัดสินดังกล่าวให้ทราบ**ก่อน**วันหมดอายุ ส่วนผลจะออกมาเป็นขยายอายุ ปลดออก หรือ disable หลังหมดอายุจะต้องรอประกาศนั้น | ยังไม่ตัดสิน — อย่าพึ่ง bridge นี้เป็นเงื่อนไขงานหลัก |

> **แก้แล้วใน wheel v0.1.1 (2026-12-20):** F01–F03, F05 (merged 2026-12-04 หลัง tag เดิม) · F06 ชื่อไฟล์ไทย (`ครั้ง` เก็บอักษรไทยได้) · F07 provider preset (OpenAI / OpenRouter / MAXPLUS — provider อื่นยังพิมพ์ `base_url` เอง) · F04 orphan-port guard · F09 test residue
> **F10 ใน RC `0.2.0-rc.1`:** เปลี่ยนจากพฤติกรรม wheel เก่า (ไม่มี git repo บนเครื่องผู้ใช้แล้วอ้าง commit ไม่ได้) เป็น baked anchor ตามแถว F10 ด้านบน — เฉพาะกรณีที่ขาดทั้ง `.git` และ baked anchor เท่านั้นที่จะยังแสดง `unknown` และ evidence ทุกกรณียัง unsigned ห้ามเคลม signed/audited
> รายละเอียดเต็ม: [`FINDINGS-2026-12-04.md`](FINDINGS-2026-12-04.md)
> ภาพรวม: App ผ่านการทดสอบกับ Owner 1 รอบ (12 checkpoints) + vendor จริง 1 ราย — ยังไม่มีคนนอกทดสอบ (E1 ยังไม่ปิด)

---

## 11. ถ้าติดปัญหา — บันทึก 5 อย่างนี้

ใช้ [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) หรือตอบในแชต:

1. ติดที่ขั้นไหน (3 / 4 / 5 / 6 / 7 / 8)
2. ข้อความ error ทั้งบรรทัด
3. ระบบปฏิบัติการ + `python3 --version`
4. เวลาตั้งแต่เริ่มจนได้ไฟล์แรก (นาที)
5. **ต้องถามคนอื่นกี่ครั้ง** (ข้อนี้สำคัญที่สุด)

> ไม่ต้องแก้เอง ไม่ต้องหาสาเหตุ — เล่าให้ตรงก็พอ

---

## 12. สิ่งที่เราจะวัด (E1)

| # | เกณฑ์ | ผ่านเมื่อ |
|:-:|:--|:--|
| E1 | ติดตั้งเองได้ | ทำตามเอกสารแล้วรันได้ · ถาม ≤1 ครั้ง |
| E2 | ใช้ key ของตัวเอง | ข้อ 7 ผ่าน (AI turn ใช้ key ของเขา) |
| E3 | งานจบครบ path | ข้อ 6 ได้ไฟล์จริง |
| E4 | ไม่มี fake | Content MCP จริง + provider ของเขา |
| E5 | ถึงผลงานแรก | < 30 นาที |
| E6 | มีหลักฐาน | ข้อ 8 exit 0 |
| E7 | เห็นต้นทุนก่อนรัน | มีตัวเลข หรือ `unknown` ชัดเจน |

> **M1–M6 (เกณฑ์วัดจริง) อยู่ที่ [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §5** — ตารางด้านบนเป็นสรุป E1–E7 แบบเดิม (จาก `docs/strategy/LADDER-1-PLATFORM.md` §3)
>
> เกณฑ์ว่าใครนับเป็น "คนนอก" → [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md)
>
> **2026-12-15 (อนุมัติโดย CEO):** บันทึก **path ที่ลอง** (App / OpenCode / ทั้งคู่) ใน [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) ข้อ 0.1 · รองรับ AI ผู้ช่วยส่วนตัว · **E1 verdict ใช้ App path เท่านั้น** — OpenCode = explorer track (ไม่นับ M1–M6 / ไม่ปิด E1) · รายละเอียด: [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §9

---

## 13. กติกาที่เรายึด

1. **ไม่ขอ seed phrase / private key** — AXIS เป็นโปรแกรม ไม่ใช่กระเป๋าเงิน
2. **ไม่รับเงิน** ใน Rung 1
3. **แอปไม่ส่งข้อมูลขึ้นเซิร์ฟเวอร์ของเราโดยอัตโนมัติ** — แต่ฟอร์ม/ไฟล์/**หลักฐานที่คุณเลือกส่งกลับให้ทีมโดยสมัครใจ** จะถูกทีมเก็บตามข้อความยินยอมในชุดทดสอบนี้ (ตามวัตถุประสงค์ รายการข้อมูล ระยะเก็บ และวิธีถอนความยินยอมที่ได้แจ้งและได้รับความยินยอมจากคุณ) · การรับสมัคร/คัดกรองผู้ทดสอบอาจทำผ่านแบบฟอร์ม Google Forms ซึ่งคำตอบถูกเก็บในบัญชี Google ของ AXIS โดย Google LLC เป็นผู้ให้บริการประมวลผลแทน และข้อมูลอาจถูกเก็บ/ประมวลผลนอกประเทศไทยตามเงื่อนไขของ Google · ระยะเก็บไม่เกิน 90 วัน · ถอนตัว/ลบได้ที่ axis.ai32@gmail.com หัวเรื่อง [PRIVACY] โดยทีมจะลบหรือทำให้ไม่สามารถระบุตัวตนได้ภายใน 30 วันนับจากได้รับคำขอ · เรา**ไม่ขอ** API key, รหัสผ่าน, seed phrase/private key ของคุณ และคุณต้องไม่ส่งสิ่งเหล่านี้มาในฟอร์ม แชท หรือภาพหน้าจอ (คงคำเตือนข้อ 1 ไว้เต็ม — ดูข้อ 1 ด้านบน)
4. **ไม่บอกว่า "เสร็จ" ถ้าไม่มีไฟล์** — task จะ `failed` ไม่ใช่ `completed`
5. **ไม่ใช้คำว่า audited / bank / insured**

---

*ปรับปรุง 2026-12-15 (Owner direction): เพิ่ม «เริ่มตรงไหนก่อน — 2 ทาง» · เอกสารคู่ `AGENT-BRIEF.md` · ข้อจำกัด App pre-alpha — ทาง OpenCode ยังไม่ได้ทดสอบบนเครื่องนอก*
*ปรับปรุง 2027-01-01 (R4 · Product Head): sync ขั้นดาวน์โหลด/ติดตั้งเป็น pre-release `v0.2.0-rc.1` (wheel `solocorp-0.2.0rc1-py3-none-any.whl` · sha256 `8a30b965…48172d70` ตาม `SHA256SUMS` บน Release · QA §5.1 PASS บน asset จริง) — แก้เอกสารนอก wheel เท่านั้น sha ของ wheel ไม่เปลี่ยน · ข้อความรอเผยแพร่เดิมถูกลบเพราะไม่จริงแล้ว ข้อจำกัดที่เหลือ (unsigned, vendor เดียว, `/responses`, BYO key, departments expiry 2027-01-31, pre-alpha) คงไว้ตามตารางข้อ 10 · แก้รอบ QA Kit R4 Recheck (K-1..K-5) แล้ว รอ QA recheck รอบสุดท้าย · เติมช่องทาง Google Forms ใน §13 ตาม Legal §10 (C4)*

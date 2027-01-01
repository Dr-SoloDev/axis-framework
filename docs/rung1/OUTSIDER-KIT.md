# ชุดส่งมอบให้คนนอก — AXIS Rung 1

> **ใช้เอกสารนี้เมื่อ:** จะให้คนที่ **ไม่ใช่ทีมเรา** ลอง AXIS บนเครื่องตัวเอง
> **สิ่งที่เราขอ:** ลอง 1 งาน แล้วเล่าว่าติดตรงไหน — ไม่ต้องสวย ไม่ต้องเก่ง ไม่ต้องแก้เอง
> **เวลาที่ต้องใช้:** ~15 นาที
> **ระบบที่รองรับ:** Linux/macOS · Windows ผ่าน WSL (Ubuntu) เท่านั้น
> **มี 2 ทางให้เลือก** (สรุปอยู่ข้อถัดไป) · ถ้าคุณมี **AI ผู้ช่วยส่วนตัว** ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มันอ่านได้เลย
> **เวอร์ชันที่ตรวจ:** คำแนะนำในเอกสารนี้ตรวจกับ wheel `solocorp-0.1.1-py3-none-any.whl` (tag `v0.1.1-rung1` · sha256 `ed213f9fecd42fc1e06ee8f1f2a3a9152ad671793ac7bc5041775a639b30a106`) — wheel เวอร์ชันอื่นหน้าตา/พฤติกรรมอาจต่างจากเอกสาร

---

## เริ่มตรงไหนก่อน — 2 ทาง (ตัดสินใจตรงนี้)

> เลือกได้ว่าจะเริ่มที่ **OpenCode** หรือ **App ของเรา** — ลองทั้งคู่ก็ได้ · ไม่มีค่าใช้จ่ายจากเรา

### ทาง OpenCode · O1–O4 (explorer track)

OpenCode คือโปรแกรมที่ทีม AXIS เปิด repo นี้แล้วคุยกับ CEO agent ได้เลย — เป็น **แม่แบบ** ของ SoloCorp App (แอปตั้งเป้าให้เทียบเท่าหรือดีกว่า)
ถ้าคุณอยากลอง "สนามที่มีความพร้อมกว่าตอนนี้" → **เริ่มทางนี้**
> **สถานะการนับผล:** OpenCode path = **explorer track** — บันทึกผลเชิงคุณภาพ (ทำได้/ติดอะไร/เวลา/ใช้ AI ช่วยไหม) · **ไม่นับ M1–M6 และไม่ปิด E1** (E1 วัดที่ App path เท่านั้น)

#### O1. ติดตั้ง OpenCode V2 (pin 2.6.6)

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.6.6
opencode --version      # ต้องเห็น v2.6.6
```

> ถ้า `opencode --version` ขึ้น **1.x** = PATH ยังชี้ตัวเก่า → ใช้ full path `~/.opencode/bin/opencode` ทุกคำสั่ง หรือตั้ง alias ครั้งเดียวใน terminal นี้:
>
> ```bash
> alias opencode=~/.opencode/bin/opencode
> ```

> ทางเลือก: `npm install -g @opencode/cli@2.6.6` (official docs 2026-12-20; `@opencode/cli` latest = 2.6.6) · CLI v1.19.x **ปฏิเสธ** `opencode.jsonc` (permission schema V2)

#### O2. clone repo + เตรียม environment

> repo เป็น **public**: `github.com/Dr-SoloDev/axis-framework` — clone ได้เลย ไม่ต้องขอ access
> ถ้าเจอ `401`/`404` ตอน clone ให้แจ้ง Owner เพื่อขอ access ผ่าน GitHub

```bash
cd ~ && git clone https://github.com/Dr-SoloDev/axis-framework.git
cd ~/axis-framework                  # O4 ลบ path นี้ (ถ้า clone ที่อื่น ให้แก้ path ตาม)
python3 scripts/setup-outside.py      # สร้าง .venv + ติดตั้ง deps + แปลง path ใน opencode.jsonc ให้เป็น clone ของคุณ
```

- **`scripts/setup-outside.py` ทำอะไร (รันซ้ำได้ ไม่ลบอะไร):**
  1. สร้าง `.venv` + `pip install -r requirements.txt` (ข้ามถ้า venv มี dependencies ครบแล้ว · `--dry-run` ดูอย่างเดียวก่อนได้)
  2. แปลง absolute path ใน `opencode.jsonc` เป็นของ clone คุณ: 10 MCP servers ใน repo (`.venv/bin/python3`) + `SALES_MCP_WORKSPACE` → `<clone>/sales` (ยังคงเป็น absolute ตาม Worktree MCP Contract — ห้ามใช้ relative)
  3. ถ้าเครื่องคุณไม่มี repo ภายนอก `axis-legal-mcp` / `axis-sales-mcp` → เขียน `.opencode/opencode.json` (gitignored) ปิด 2 ตัวนั้น (`legal-new`, `sales-new`) ให้เอง
- **หลัง setup:** `opencode mcp list` ควรเห็น **13 MCP registered = 9 connected + 4 disabled** (ชุดตัวเลขเดียวกันทั้งเอกสารนี้และฟอร์ม):
  - **9 connected:** `central-bus`, `cto`, `content-creator`, `departments`, `cmo`, `web3`, `cfo`, `coo`, `axis-status`
  - **4 disabled:** `stealth-browser`, `outreach`, `legal-new`, `sales-new` (`stealth-browser`/`outreach` ปิดโดยค่าเริ่มต้น · `legal-new`/`sales-new` ปิดเพราะเครื่องคุณไม่มี repo ภายนอก)
  - ถ้าเป็นครั้งแรกที่ service เพิ่งสตาร์ท `mcp list` อาจยังขึ้น `No MCP servers configured` — รันซ้ำอีกครั้งจะเห็นสถานะจริง (ทดสอบ 2026-12-20)

#### O3. turn แรก (ไม่ต้องมี key)

```bash
# ยังไม่มี provider key? ลอง turn แรกด้วย free model:
opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "สวัสดี"
# หรือใส่ key ของคุณเอง (opencode auth login) แล้วใช้: opencode "@ceo-turbo สวัสดี"
```

- **ต้องมี:** OpenCode V2 (pin 2.6.6) + Git + Python 3.10+ · model/key ของคุณเอง **หรือ** free model `opencode/*-free` สำหรับ turn ทดสอบ
- **turn ทดสอบไม่ต้องเปิด service ใด ๆ** (ไม่ต้องเปิด Central Bus หรือแอป) — พิสูจน์ 2026-12-20: `opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "…"` → exit 0 ตอบ `OK` โดยไม่ใช้ key (ส่วน `opencode run` เปล่า ๆ เลือก `prime-intellect/intellect-4` แล้ว fail `No cookie auth credentials found`)
- ถ้าอยากใช้ MCP ที่พึ่ง Central Bus (`:8099`): เปิด terminal อีกหน้าต่าง → `cd ~/axis-framework && source .venv/bin/activate` แล้ว `uvicorn central_bus.main:app --host 127.0.0.1 --port 8099`
- `.env` เฉพาะเมื่อจะใช้ key ของตัวเอง (`cp .env.example .env` แล้วใส่ key)

#### O4. คืนเครื่อง (เมื่อเลิกใช้)

> ⚠️ `~/.opencode`, `~/.local/share/opencode`, `~/.config/opencode` เป็นของ **OpenCode ทั้งเครื่อง** (ตัวติดตั้ง · credential · session · config) ไม่ใช่เฉพาะการลองนี้ — **ถ้าใช้ OpenCode อยู่แล้วให้ข้าม 3 บรรทัดนั้น**

```bash
# ปิด OpenCode ก่อน แล้วลบของทดลอง:
rm -r ~/axis-framework            # repo clone + .venv (+ .env ถ้าสร้างไว้ข้างใน) — path เดียวกับ O2
rm -r ~/axis-rung1               # โฟลเดอร์ wheel ที่ดาวน์โหลดไว้ (ถ้าลองทาง App ด้วย)
rm -r ~/.opencode                # ตัวติดตั้ง OpenCode V2 (ข้ามถ้าใช้อยู่แล้ว)
rm -r ~/.local/share/opencode     # credential จาก `opencode auth login` + session (ข้ามถ้าใช้อยู่แล้ว)
rm -r ~/.config/opencode         # config ของ OpenCode (ข้ามถ้าใช้อยู่แล้ว)
```

- ถ้าติดตั้งด้วย npm: `npm uninstall -g @opencode/cli`
- ไม่มีอย่างอื่นติดตั้งลงระบบ

> **สถานะทดสอบ (2026-12-20):** clone สะอาด + venv ใหม่ + HOME แยก บนเครื่องทีม → setup exit 0 · V2 `debug config` ผ่าน · `opencode mcp list` = 9 connected + 4 disabled (`stealth-browser`, `outreach`, `legal-new`, `sales-new`) · CEO turn ผ่านด้วย free model — **ยังไม่ใช่เครื่องคน Outsider จริง/ยังไม่มีมนุษย์ภายนอกทดสอบ**

### ทาง App · ข้อ 3–9 (SoloCorp App) — ตึกของเราที่ยังไม่เสร็จ (pre-alpha)

App คือแอปในเครื่องจาก wheel `solocorp-0.1.1` — เอกสารนี้พาทำทีละขั้นที่ **ข้อ 3–9** และเป็น **path เดียวที่ E1 วัด** — เกณฑ์ M1–M6 อยู่ที่ [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §5 (ตารางข้อ 12 ด้านล่างเป็นสรุป E1–E7 แบบเดิม) — E1 ปิดได้เมื่อมนุษย์ชั้น A ผ่าน M1–M6 บน App path เท่านั้น

- **สถานะ: pre-alpha · ยังอยู่ระหว่างพัฒนา** — อย่าคาดหวังความครบเหมือนโปรแกรมที่ขายแล้ว
- **ได้อะไร:** ติดตั้งเอง → เปิด Content Creator 1 คลิก → `solocorp draft` ได้ไฟล์ `.md` จริง + sha256 (ไม่ต้องใช้ key) → ใส่ key เอง → `solocorp evidence` + `verify.sh`
- **ข้อจำกัดที่รู้อยู่:** ดู **ข้อ 10** — เช่น provider ที่ทดสอบจริงมีรายเดียว (`maxplus.ai`), `commit: unknown` ในหลักฐาน, gateway เฉพาะ `/responses` ใช้ไม่ได้, ถอนตอนแอปรันอยู่แล้ว port ค้าง (มี guard บอก PID แล้ว)

### ถ้าคุณมี AI ผู้ช่วยส่วนตัว (ChatGPT / Claude / Gemini / อื่น ๆ)

- ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มันอ่านได้เลย — เขียนไว้ให้ AI ช่วยคุณอ่าน/ตรวจ/แก้ error
- **ไม่ผิดกฎ ไม่ตัดสิทธิ์ E1** — ข้อห้าม D5 กันเฉพาะ AI agent/automation **ของเรา** ([`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md) §2)
- แต่ผลการทดสอบยังวัดที่ **คุณ** — ตอบ [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) ตามที่คุณเจอเอง และบอกเราด้วยว่าใช้ AI ช่วยไหม (มีคำถามในข้อ 0.1 ของฟอร์ม)

---

## 1. AXIS คืออะไร (30 วินาที)

> AXIS คือ **โปรแกรมบนเครื่องคุณ** ที่จำลอง "องค์กร" ให้ทำงานแทนคุณ
> มีแผนก (content, การเงิน, กฎหมาย, การตลาด ฯลฯ) รับบรีฟแล้วส่งงานกลับมาเป็น **ไฟล์จริง**
>
> - **ไม่ต้องมี account ของ AXIS** · **ไม่ต้องสมัคร** · **ไม่มีเซิร์ฟเวอร์ของเรา** (account ของผู้ให้บริการโมเดลเป็นอีกเรื่อง — ดูข้อ 7)
> - ข้อมูลทุกอย่างอยู่บนเครื่องคุณ · เปิดได้เฉพาะ `127.0.0.1` (คนอื่นในวงเน็ตเวิร์กเข้าไม่ได้)
> - AI ที่ใช้ **เป็น key ของคุณเอง** (ทาง App: ต้องมีเฉพาะขั้นที่ 7 — ขั้นที่ 6 ไม่ต้องใช้ key · ทาง OpenCode: turn ทดสอบใช้ free model ได้ ไม่ต้องมี key)
>
> **งานแรกต้องเปิดโมดูล Content Creator ก่อน 1 คลิก** — ทำที่หน้า Modules ในแอป (ขั้นที่ 6 บอกทีละสเต็ป)

---

## 2. สิ่งที่ต้องมี (สำหรับทาง App)

| ต้องมี | ค่า |
|:--|:--|
| ระบบปฏิบัติการ | **Linux/macOS · Windows ผ่าน WSL (Ubuntu) เท่านั้น** — ไม่รองรับ native Windows ในรอบนี้ |
| Python | **3.10 ขึ้นไป** (`python3 --version`) |
| pipx | แนะนำ — หรือใช้ `venv` (ทาง B) · Ubuntu/Debian (รวม WSL): `sudo apt install pipx` · macOS: `brew install pipx` |
| python3-venv | เฉพาะทาง B ถ้าไม่มี pipx · Ubuntu/Debian: `sudo apt install python3-venv` |
| อินเทอร์เน็ต | **ต้องมีตอนติดตั้ง** (pip ดึง dependencies จาก PyPI) |
| ไฟล์ติดตั้ง | `solocorp-0.1.1-py3-none-any.whl` + `SHA256SUMS` — ดาวน์โหลดจาก GitHub Releases tag `v0.1.1-rung1` (repo public): <https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.1.1-rung1> |
| API key ของโมเดล | เฉพาะขั้นที่ 7 (OpenAI-compatible) — ขั้นที่ 6 ไม่ต้องใช้ |
| AI ผู้ช่วยส่วนตัว (ไม่บังคับ) | ใช้ช่วยอ่าน/แก้ error ได้ — ส่ง [`AGENT-BRIEF.md`](AGENT-BRIEF.md) ให้มัน |

ไม่ต้องมี: Docker · GPU · บัญชี GitHub · key จากเรา

> ทาง OpenCode มีสิ่งที่ต้องมีต่างออกไป (OpenCode V2 + Git + Python 3.10+ · model/key ของคุณเองหรือ free model) — ดู «เริ่มตรงไหนก่อน» ด้านบน

---

## 3. ดาวน์โหลด + ตรวจไฟล์ก่อนติดตั้ง

> ดาวน์โหลดจาก GitHub Releases tag `v0.1.1-rung1` (repo public) — หน้า release: <https://github.com/Dr-SoloDev/axis-framework/releases/tag/v0.1.1-rung1>

```bash
mkdir -p ~/axis-rung1 && cd ~/axis-rung1
curl -LO https://github.com/Dr-SoloDev/axis-framework/releases/download/v0.1.1-rung1/solocorp-0.1.1-py3-none-any.whl
curl -LO https://github.com/Dr-SoloDev/axis-framework/releases/download/v0.1.1-rung1/SHA256SUMS
sha256sum -c SHA256SUMS
# → solocorp-0.1.1-py3-none-any.whl: OK
```

> macOS ไม่มี `sha256sum` → ใช้ `shasum -a 256 -c SHA256SUMS`
> ถ้า SHA256SUMS มีหลายบรรทัด แล้วขึ้น ERROR/FAILED เฉพาะไฟล์ที่คุณยังไม่ได้ดาวน์โหลด → ตรวจเฉพาะบรรทัดของ wheel:
> `grep solocorp-0.1.1 SHA256SUMS | sha256sum -c -`
> ถ้าไม่ตรง (ขึ้น FAILED สำหรับ wheel) **หยุดทันที** — ไฟล์อาจถูกแก้ระหว่างทาง
> คำสั่งติดตั้งด้านล่างให้รันจากโฟลเดอร์ `~/axis-rung1` นี้ (เพราะใช้ path `./solocorp-0.1.1-py3-none-any.whl`)

---

## 4. ติดตั้ง

> ⚠️ **ห้ามแตกไฟล์ `.whl`** — ข้างในเป็น zip จริง แต่ **ต้องส่งไฟล์ให้ pipx/pip ตรง ๆ**
> ถ้าแตกเองจะไม่มี dependencies และไม่มีคำสั่ง `solocorp` → ใช้งานไม่ได้
> (เหมือน `.exe` ที่ต้อง “ติดตั้ง” ไม่ใช่แตกไฟล์)

> ไม่มี pipx และไม่อยากติดตั้ง? ข้ามไป **ทาง B** ได้เลย · ทาง B ขึ้น `ensurepip is not available` → `sudo apt install python3-venv` (Ubuntu/Debian)

### ทาง A — pipx (แนะนำ)

```bash
pipx install ./solocorp-0.1.1-py3-none-any.whl
pipx ensurepath          # ทำให้คำสั่ง solocorp อยู่ใน PATH
# ปิด terminal แล้วเปิดใหม่ 1 ครั้ง (ให้ PATH มีผล)
solocorp --help          # ต้องเห็น usage
```

### ทาง B — venv (ถ้าไม่มี pipx)

```bash
python3 -m venv ~/.venvs/solocorp
~/.venvs/solocorp/bin/pip install ./solocorp-0.1.1-py3-none-any.whl
source ~/.venvs/solocorp/bin/activate      # ทุก terminal ที่จะใช้ solocorp ต้อง activate ก่อน
solocorp --help
```

> ไม่ activate ก็ได้ — ใช้ full path `~/.venvs/solocorp/bin/solocorp` แทนทุกคำสั่ง (เช่น `~/.venvs/solocorp/bin/solocorp draft …`)
> บน WSL (Ubuntu) ใช้ `source ~/.venvs/solocorp/bin/activate` ได้ตามปกติ (เป็น bash/Linux เหมือนกัน)

---

## 5. เปิดแอป

> `solocorp` รันแบบ **foreground** — terminal นี้จะถูกจองไว้จนกว่าจะกด **Ctrl+C**
> เปิด **terminal ที่ 2** สำหรับงานถัดไป · **ห้ามปิดแอป** ระหว่างใช้งาน (ข้อยกเว้นเดียว: ปิดได้หลังเปิดโมดูล Content Creator เสร็จ — ดู 6.1)

```bash
solocorp
# SoloCorp App on http://127.0.0.1:8766  (loopback only)
```

เปิด `http://127.0.0.1:8766` แล้วลอง:
- `/` หน้าแรก
- `/modules` ต้องเห็นโมดูลหลัก 3 ตัว (`solocorp`, `central-bus`, `cto`) สถานะ **enabled** พร้อมป้าย **ล็อก** · โมดูลอื่นขึ้น `disabled`
  — จำนวนรวมอาจต่างกันตามเวอร์ชันที่คุณติดตั้ง ไม่ต้องตรงกับเอกสาร
- `/settings` (ขั้นที่ 7 ค่อยใส่ key)

> พอร์ตไม่ว่าง (เช่น แอปเปิดค้างจากรอบก่อน) → exit 2 พร้อมข้อความ — wheel นี้ guard จะบอก **PID ที่ถือ port + วิธีแก้** ให้ · ดูข้อ 10 แถว F04 · ถ้าสั่ง bind host อื่น → exit 3 (โดยดีไซน์)

---

## 6. งานแรก — ได้ไฟล์จริง (ยังไม่ต้องใช้ key)

### 6.0 เปิด Content Creator ที่หน้า Modules (1 คลิก)

1. เปิด `http://127.0.0.1:8766/modules` — หน้า **MCP hub**
2. หาการ์ด **Content Creator** (`content-creator`) — ตอนนี้สถานะขึ้น **`disabled`**
3. กดสวิตช์เปิดที่การ์ดนั้น (สวิตช์เดียว ไม่มีฟอร์มให้กรอก)
4. ต้องเห็นสวิตช์เปิด + สถานะเปลี่ยนเป็น **`connecting`** — พอโมดูลเชื่อมต่อได้จะเปลี่ยนเป็น `connected`
   (`enabled` = เปิดในตั้งค่า · `connected` = เชื่อมต่อแล้ว · ถ้าไม่มาให้ดู `Last error`)

> ถ้าค้างที่ `connecting` นาน หรือมี `Last error` → จดข้อความนั้นไว้ใส่ฟอร์ม (ข้อ 0.1) แล้วเล่าต่อได้เลย ไม่ต้องรอจนครบ

> ค่าเริ่มต้นของการติดตั้งใหม่เปิดแค่ `solocorp`, `central-bus` และ `cto`
> (สามตัวนี้ล็อกไว้ ปิดไม่ได้) — โมดูลอื่นปิดอยู่จนกว่าคุณจะเปิดเอง

### 6.1 สั่งงาน (terminal ที่ 2)

> เปิด **terminal ที่ 2** รันคำสั่งนี้ · ห้ามปิด terminal ที่รันแอปอยู่
> (ถ้าเปิดโมดูลเสร็จแล้ว อยากปิดแอปด้วย Ctrl+C ก็ได้ — `solocorp draft` เป็น CLI ที่เรียกโมดูลเอง ไม่ต้องเปิดแอปค้างไว้ · แต่ **ต้องเปิด Content Creator ที่หน้า `/modules` ก่อนเสมอ**)

```bash
solocorp draft \
  --title "ทดสอบระบบครั้งแรก" \
  --topic "อธิบายว่าทำไมทีมเล็กควรมีระบบจัดการงาน" \
  --audience "เจ้าของธุรกิจ 10 คน"
```

### 6.2 ผลลัพธ์ที่ควรเห็น (JSON)

> (ตัวอย่างย่อ — JSON จริงยังมีคีย์ `provider` (state/model/usage/estimate) อีกกลุ่ม)

```json
{
  "status": "completed",
  "task_id": "task-xxxxxxxxxxxx",
  "tool": "create_content_draft",
  "module": "content-creator",
  "filename": "ทดสอบระบบครั้งแรก.md",
  "bytes": 2345,
  "data_root": "/home/<you>/.local/share/solocorp",
  "artifact": "/home/<you>/.local/share/solocorp/central_bus/content/<slug>.md",
  "sha256": "afd8f5a9…",
  "human_review_required": true
}
```

- `task_id` ของคุณคือค่าจริงในผลลัพธ์ — เก็บไว้ใช้ขั้นที่ 8 (เอกสารนี้เขียนแทนด้วย `<TASK_ID>`)
- **เปิดไฟล์ที่ `artifact`** — ไฟล์จริง + อ่านได้
- เนื้อหาเป็น **scaffold + Brief + Brand Context + โครงสำเร็จรูป** (เช่น Hook / Outline / Draft) · `Draft` และช่อง `[...]` อาจเป็น placeholder ไม่ใช่งานเผยแพร่
- `human_review_required` = true → **ต้องคนเติม/รีวิวก่อนใช้** · เนื้อหาจากโมเดลในแชต (ขั้นที่ 7) ไม่ได้เซฟกลับในไฟล์นี้โดยอัตโนมัติ
- ไฟล์หลักฐานทั้งหมดอยู่ที่ `~/.local/share/solocorp/`
  (macOS/WSL: ดู path ที่พิมพ์ออกมาใน `artifact`)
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

> ถ้าปิดแอปไปในข้อ 6.1 → **เปิดแอปใหม่ (`solocorp`) ก่อนทำข้อนี้** เพราะข้อ 7 ใช้หน้าเว็บที่ `http://127.0.0.1:8766`
> **key มาจากไหน:** คุณต้องมี account กับผู้ให้บริการโมเดลเอง (OpenAI / OpenRouter / MAXPLUS / อื่น ๆ) แล้วสร้าง API key จากหน้า dashboard/API keys ของเขา · AXIS ไม่มี key ให้ และไม่เคยเห็น key ของคุณ (เก็บบนเครื่องคุณเท่านั้น)

1. เปิด `http://127.0.0.1:8766/settings`
2. เลือก preset หรือพิมพ์เอง: provider / model / **API key ของคุณ** → Save
   (หน้า Settings แสดง **"จะเรียก: <endpoint>"** ให้ตรวจก่อนบันทึก)
3. กลับไปหน้าแชต `http://127.0.0.1:8766/chat` พิมพ์บรีฟสั้น ๆ เช่น *"เขียนโพสต์เปิดตัวบริการของเรา"*
4. ต้องได้คำตอบ + task ที่มีไฟล์

| Preset | base_url (เติมให้อัตโนมัติเมื่อเลือก preset) | ตัวอย่าง model |
|:--|:--|:--|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` (อยู่ในตารางราคา → เห็นตัวเลข) |
| OpenRouter | `https://openrouter.ai/api/v1` | `openai/gpt-4o-mini` (ชื่อแบบ vendor/model) |
| MAXPLUS | `https://api.maxplus-ai.cc/chinese-ai/v1` | `deepseek-v4-flash` (รุ่นเดียวที่ทดสอบจริง → ต้นทุนขึ้น `unknown`) |
| Custom | พิมพ์ base_url เอง — ต้องเป็นราก API เช่น `https://host/v1` | ตาม provider นั้น |

> ชื่อรุ่นเป็น **ตัวอย่างรูปแบบ** — เลือกรุ่นที่ account คุณมีจริง · base_url ต้องเป็น **ราก API** ไม่ใช่ endpoint (`…/models`, `…/chat/completions`) — แอปจะ reject พร้อมบอกวิธีแก้ (F02)

```bash
# ตรวจต้นทุนก่อนรัน (ไม่เสียเงิน ไม่เรียก provider)
solocorp draft --title "x" --topic "y" --audience "z" --estimate
# ≈ $0.0006 (in ~100 / out ~800 tokens) · <model>
# ขึ้น "≈ unknown" = ชื่อรุ่นไม่อยู่ในตารางราคา → ปกติ ไม่ใช่ error (F08)
```

> ถ้า key ไม่ถูกต้อง → ต้องขึ้น `PROVIDER_UNAUTHORIZED` (ไม่ใช่ crash)
> ถ้าไม่ได้ใส่ key → ขึ้น `PROVIDER_UNCONFIGURED` และ **ไม่ยิง call**

---

## 8. เก็บหลักฐานที่คนอื่นตรวจซ้ำได้

> `<TASK_ID>` = ค่า `task_id` จากผลลัพธ์ข้อ 6.2 ของคุณเอง

```bash
solocorp evidence --task <TASK_ID> --out ./my-evidence
# ตัวอย่างจริง: solocorp evidence --task task-xxxx --out ./my-evidence

cd my-evidence && bash verify.sh     # รันจากโฟลเดอร์ bundle ที่สร้าง
# OK: bundle intact (… listed files)  → exit 0
cd ..

# ลอง tamper โดยไม่พังต้นฉบับ:
cp -r ./my-evidence ./my-evidence-tamper
echo tamper >> ./my-evidence-tamper/artifact/*.md     # เติมท้ายไฟล์ 1 บรรทัด (hash เปลี่ยนแน่นอน)
# หรือแก้ 1 byte แรกแบบเจาะจง:
# printf 'X' | dd of=./my-evidence-tamper/artifact/<FILE>.md bs=1 seek=0 count=1 conv=notrunc
bash ./my-evidence-tamper/verify.sh  # ต้อง exit 1 (ต้นฉบับ my-evidence ยังต้อง exit 0)
```
- bundle มี: `MANIFEST.md` · `task.json` · `artifact/` · `SHA256SUMS` · `usage.json` · `verify.sh`

> Windows: ใช้ **WSL (Ubuntu) เท่านั้น** ในรอบนี้ — รันทุกคำสั่งใน bash ของ WSL (ไม่ต้อง Git Bash) · Linux/macOS รันได้เลย · คำสั่ง `solocorp evidence` เองไม่ต้องใช้ bash

---

## 9. ถอนการติดตั้ง (ปิดแอปก่อน)

> **กด Ctrl+C ใน terminal ที่รัน `solocorp` ก่อนถอน** — ถ้าถอนตอนแอปรันอยู่จะเหลือ process ค้างถือ port 8766
> ถ้าติดค้าง: ติดตั้งใหม่แล้วขึ้น exit 2 → ข้อความ error จาก guard จะบอก **PID** ที่ถือ port → `kill <PID>` (ไม่ต้องหาเองด้วย ss/lsof)

```bash
# ทาง A (pipx)
pipx uninstall solocorp
# ทาง B (venv)
rm -r ~/.venvs/solocorp
```

> ⚠️ **ลบข้อมูล + key (ไม่บังคับ · อันตราย · กู้คืนไม่ได้)** — ลบเฉพาะเมื่อแน่ใจ:
>
> ```bash
> rm -r ~/.local/share/solocorp
> ```
>
> ลบแล้ว draft/evidence/config/key ทั้งหมดหาย · ถ้าต้องการเก็บหลักฐานไว้ก่อน ให้คัดลอก `my-evidence/` ออกไปก่อน

## 10. AXIS ทำได้วันนี้ / ยังทำไม่ได้

> **สถานะ App: pre-alpha — ยังอยู่ระหว่างพัฒนา ("ตึกของเรายังไม่เสร็จ")**
> ตารางด้านล่างคือสิ่งที่ทดสอบแล้ว (บนเครื่องทีมเรา + CI) และข้อจำกัดที่รู้อยู่ ณ 2026-12-15

### ✅ ทำได้

| เรื่อง | สถานะ |
|:--|:--|
| ติดตั้งเองบนเครื่องตัวเอง | ✅ Linux/macOS · Windows ผ่าน WSL (Ubuntu) เท่านั้น — มี CI smoke ทุก OS แต่รอบนี้ประกาศรองรับแค่นี้ |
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

### ⚠️ ข้อจำกัดที่รู้อยู่ของ App (จาก Owner Walkthrough 2026-12-04 — สถานะ ณ wheel `v0.1.1-rung1`)

| เรื่อง | สิ่งที่คุณอาจเจอ | สถานะ |
|:--|:--|:--|
| ถอนตอนแอปรันอยู่ (F04) | process ค้างถือ port `8766` → ติดตั้งใหม่แล้ว bind ไม่ได้ (exit 2) · ข้อความ error บอก PID ที่ถือ port + วิธีแก้ (`kill <pid>` หรือ `SOLOCORP_APP_PORT`) · วิธีปิดดูข้อ 9 | แก้แล้วใน wheel v0.1.1 (guard ในโค้ด) — ยังควรกด Ctrl+C ก่อนถอน |
| หลักฐานไม่ผูก commit (F10) | evidence bundle ขึ้น `commit: unknown` (wheel ไม่มี git repo) | ยังไม่แก้ |
| gateway เฉพาะ `/responses` (F11) | provider ที่มีแต่ `/responses` ใช้ไม่ได้ (แอปเรียก `/chat/completions` เท่านั้น) | ยังไม่รองรับ |
| ทดสอบ vendor เดียว (F12) | พิสูจน์กับ `maxplus.ai / deepseek-v4-flash` รายเดียว — provider อื่นยังไม่ทดสอบ | ยังไม่เพิ่ม vendor ที่ 2 |
| ชื่อรุ่นพิมพ์อิสระ (F08) | ชื่อรุ่นไม่ตรงตารางราคา → ต้นทุนขึ้น `unknown` (พฤติกรรมถูก — ไม่เดาราคา) | ยังไม่แก้ |

> **แก้แล้วใน wheel v0.1.1 (2026-12-20):** F01–F03, F05 (merged 2026-12-04 หลัง tag เดิม) · F06 ชื่อไฟล์ไทย (`ครั้ง` เก็บอักษรไทยได้) · F07 provider preset (OpenAI / OpenRouter / MAXPLUS — provider อื่นยังพิมพ์ `base_url` เอง) · F04 orphan-port guard · F09 test residue
> รายละเอียดเต็ม: [`FINDINGS-2026-12-04.md`](FINDINGS-2026-12-04.md)
> ภาพรวม: App ผ่านการทดสอบกับ Owner 1 รอบ (12 checkpoints) + vendor จริง 1 ราย — ยังไม่มีคนนอกทดสอบ (E1 ยังไม่ปิด)

---

## 11. ถ้าติดปัญหา — บันทึก 5 อย่างนี้

ใช้ [`FEEDBACK-FORM.md`](FEEDBACK-FORM.md) หรือตอบในแชต:

1. ติดที่ขั้นไหน (App: ข้อ 3–9 · OpenCode: O1–O4)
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
3. **ไม่เก็บข้อมูลของคุณ** — ไม่มีเซิร์ฟเวอร์ให้เก็บ
4. **ไม่บอกว่า "เสร็จ" ถ้าไม่มีไฟล์** — task จะ `failed` ไม่ใช่ `completed`
5. **ไม่ใช้คำว่า audited / bank / insured**

---

*CEO · 2026-12-04 · ปรับปรุง 2026-12-20: ทดสอบจาก wheel `solocorp-0.1.1` (sha256 `ed213f9f…`) บน venv สะอาด — App-path smoke: ติดตั้ง · `solocorp --help` · `/modules` (ล็อก 3 ตัวหลัก + disabled) · `solocorp draft` (ไม่ใช้ key) → ไฟล์ + sha256 · exit 1 + ข้อความ disabled · `solocorp evidence` + `verify.sh` exit 0 · tamper exit 1*
*ปรับปรุง 2026-12-15 (Owner direction): เพิ่ม «เริ่มตรงไหนก่อน — 2 ทาง» · เอกสารคู่ `AGENT-BRIEF.md` · ข้อจำกัด App pre-alpha — ทาง OpenCode ยังไม่ได้ทดสอบบนเครื่องนอก*
*ปรับปรุง 2027-01-02: แก้ตาม newcomer desk-check — แหล่งดาวน์โหลด + `sha256sum -c` · PATH/`activate` · terminal ที่ 2 · ตัวอย่าง provider/model จริง · ถอนทาง B · O1–O4 · MCP counts ชุดเดียว (ยังไม่ได้ทดสอบใหม่ทั้งรอบ)*

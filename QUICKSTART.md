# QUICKSTART — ติดตั้ง AXIS บนเครื่องของคุณเอง (Rung 1)

> **สถานะของเอกสารนี้:** ทุกคำสั่งถูก **รันจริงบน venv สะอาด** (`/tmp/rung1-venv`)
> เมื่อ 2026-12-01/02 — หลักฐานอยู่ใน `bus/evidence/2026-12-01/rung1-packaging/`
> สิ่งที่ยังไม่ผ่านเขียนไว้ใน §6 ตรง ๆ ไม่มีการกลบ

เป้าหมายของ Rung 1: **คนที่ไม่ใช่ Owner ติดตั้งเอง ใส่ key เอง สั่งงาน 1 งาน
และได้ไฟล์จริง** โดยเราไม่ต้องแตะเครื่องเขา

---

## 0. สิ่งที่ต้องมีก่อน

| ต้องมี | ค่า |
|:--|:--|
| Python | **3.10 ขึ้นไป** (ทดสอบบน 3.12) |
| ตัวติดตั้ง | `pipx` (แนะนำ) หรือ `pip` ใน venv |
| อย่างอื่น | ไม่ต้องมี Docker · ไม่ต้องมี GPU · ไม่ต้องมี account · ไม่ต้องมี key ของเรา |

```bash
python3 --version        # ต้อง >= 3.10
pipx --version || python3 -m pip --version
```

---

## 1. ติดตั้ง (คำสั่งที่ 1)

เลือกทางใดทางหนึ่ง:

```bash
# ทาง A — pipx (แนะนำ: ถอนง่าย, ไม่ปนกับ system python)
git clone <repo-url> Lab-solocorp-os2.4 && cd Lab-solocorp-os2.4
pipx install .
```

```bash
# ทาง B — venv ส่วนตัว (ไม่ต้องมี pipx)
python3 -m venv ~/.venvs/solocorp
~/.venvs/solocorp/bin/pip install /path/to/Lab-solocorp-os2.4
```

สิ่งที่ได้: คำสั่ง `solocorp` ตัวเดียว

---

## 2. รันแอป (คำสั่งที่ 2)

```bash
solocorp
# SoloCorp App on http://127.0.0.1:8766  (loopback only)
```

เปิด `http://127.0.0.1:8766`

- bind **loopback เท่านั้น** (`127.0.0.1`, `localhost`, `::1`) — host อื่นถูกปฏิเสธ ไม่ใช่แค่เตือน
- พอร์ตไม่ว่าง → exit code **2** พร้อมข้อความ (ไม่เปลี่ยนพอร์ตเองเงียบ ๆ)
- สั่ง bind host ที่ไม่ใช่ loopback → exit code **3** `refusing to bind`
- เปลี่ยนพอร์ต: `solocorp --port 8767` หรือ `SOLOCORP_APP_PORT=8767`

ตรวจเร็ว ๆ:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8766/          # 200
curl -s http://127.0.0.1:8766/api/modules | head -c 300                  # JSON
```

---

## 3. ใส่ key ของตัวเอง (คำสั่งที่ 3)

เปิด `http://127.0.0.1:8766/settings` แล้วกรอก:

| ช่อง | ตัวอย่าง |
|:--|:--|
| Provider | `openai` · `anthropic` · `openrouter` · `opencode` (หรือชื่อของคุณเอง) |
| Model | model id จริงของผู้ให้บริการ |
| Base URL | ไม่บังคับ (สำหรับ provider ที่มี base URL เอง) |
| API key | key ของคุณ |

- key ถูกเขียนที่ `<data dir>/config/provider.credentials.json` โหมด **0600**
  (ไม่ได้อยู่ใน git, ไม่ได้อยู่ใน site-packages)
- env var ที่ชื่อเดียวกับ `api_key_ref` (ค่าเริ่มต้น `SOLOCORP_PROVIDER_API_KEY`)
  **ชนะไฟล์** — ใช้เมื่อไม่อยากให้ key ลงดิสก์
- หน้า Settings แสดงแค่ 4 ตัวท้ายของ key (ไม่เคยแสดง key เต็ม)
- สถานะจะเปลี่ยนเป็น `configured`

> **ตอนนี้ key ถูกใช้จริงแล้ว:** ทุก turn ของ CEO Chat จะเรียก
> `<base_url>/chat/completions` (OpenAI-compatible) ด้วย key ของคุณ
> → ข้อความที่โมเดลตอบจะแสดงในหน้าแชต · ถ้าไม่ตั้ง key งานยังสร้างไฟล์ draft ได้
> แต่จะขึ้นสถานะ `unconfigured` และไม่มีข้อความจากโมเดล
> · `http://` ใช้ได้เฉพาะ loopback (กัน key หลุดแบบ plain text)

---

## 4. งานแรกที่ได้ "ไฟล์จริง" — Content draft

### เปิด Content Creator ก่อน (1 คลิก)

การติดตั้งใหม่เปิดโมดูลไว้แค่ `solocorp`, `central-bus`, `cto` (ล็อกไว้) —
**`content-creator` ปิดอยู่**

1. เปิด `http://127.0.0.1:8766/modules` (หน้า **MCP hub**)
2. การ์ด **Content Creator** จะขึ้นสถานะ `disabled` → กดสวิตช์เปิด
3. ต้องเห็นสถานะเปลี่ยนเป็น `connecting` (แล้วเป็น `connected` เมื่อเชื่อมต่อได้ · `enabled` = เปิดในตั้งค่า)

> ยังไม่เปิดแล้วสั่ง `solocorp draft` → จบด้วย **exit 1** พร้อม hint ให้ไปเปิดที่
> MCP hub (`/modules`) — นี่คือพฤติกรรมที่ถูกต้อง ไม่ใช่บั๊ก

### สั่งงาน

```bash
solocorp draft \
  --title "สรุปบริการของเรา 1 หน้า" \
  --topic "ลูกค้าควรเลือกเราอย่างไร" \
  --audience "เจ้าของธุรกิจขนาดเล็ก"
```

ผลลัพธ์ (JSON):

```json
{
  "status": "completed",
  "task_id": "task-1a2b3c4d5e6f",
  "module": "content-creator",
  "filename": "สรุปบริการของเรา-1-หน้า_20261201T170153360344Z.md",
  "bytes": 2344,
  "data_root": "/home/<you>/.local/share/solocorp",
  "human_review_required": true,
  "artifact": "/home/<you>/.local/share/solocorp/central_bus/content/<filename>.md",
  "sha256": "b8f6a66e…",
  "provider": {"state": "unconfigured", "provider": null, "model": null, "usage": null}
}
```

- ไฟล์จริงอยู่ใต้ data dir ของคุณ พร้อม SHA-256 ให้ตรวจซ้ำได้
- **มี task record จริง** (`central_bus/content/tasks/<task_id>.json`) — CLI เดิน
  เส้นเดียวกับ `POST /chat` (route → provider → Content MCP → ตรวจไฟล์ → task)
- `completed` ได้เฉพาะเมื่อไฟล์มีอยู่จริงบนดิสก์; ถ้า tool ไม่คืนไฟล์ task จะเป็น
  `failed` พร้อม code `NO_ARTIFACT` (ไม่มีการรายงานเท็จ)
- ไม่เผยแพร่ · ไฟล์เป็น scaffold + provenance + brand context และติดธง
  `human_review_required`
- `--type social_post` หรือ `--type newsletter` ได้ด้วย

### ดูต้นทุนโดยประมาณก่อนรัน (E7)

```bash
solocorp draft --title "…" --topic "…" --audience "…" --estimate
# ≈ $0.000640 (in ~100 / out ~800 tokens) · openai/gpt-4o-mini
# (ประมาณการเท่านั้น — ไม่ได้รันงาน ไม่ได้เรียก provider)
```

- ราคาอยู่ใน `config/model-prices.json` (ต่อ 1M tokens, USD) — model ที่ไม่อยู่ในตาราง
  จะขึ้น **`unknown`** ไม่เดาตัวเลข
- input tokens ≈ จำนวนตัวอักษร / 4, output ≈ 800 tokens (heuristic ที่ประกาศไว้)
- ไม่ตั้ง provider → `unconfigured` (ไม่ crash, ยังสร้าง draft ได้)
- ไม่ใส่ `--estimate` ก็ได้: CLI พิมพ์บรรทัดประมาณการก่อนรัน (stderr) ให้เห็นก่อนจ่าย
- หลังรัน: ถ้า provider คืน usage จะบันทึกที่ `central_bus/content/llm-usage.jsonl`
  พร้อม estimate เพื่อเทียบกันได้

### เก็บหลักฐานที่คนอื่นตรวจซ้ำได้ (E6)

```bash
solocorp evidence --task task-1a2b3c4d5e6f --out ./evidence-task-1a2b3c4d5e6f
cd ./evidence-task-1a2b3c4d5e6f && bash verify.sh    # exit 0 = ครบ/ตรง
```

ได้ `MANIFEST.md` (commit + provider + base_url/provider_mode + วิธี replay),
`task.json` (record ดิบ), `artifact/<ไฟล์>` (สำเนา), `usage.json` (estimate vs actual),
`SHA256SUMS`, `verify.sh`
— `verify.sh` ตรวจไฟล์ครบ/ตรง **และปฏิเสธไฟล์เกิน** (`UNEXPECTED_FILE`) ·
task ที่ไม่มีไฟล์จริงจะถูกปฏิเสธ (`EVIDENCE_NO_ARTIFACT`) ไม่สร้าง bundle หลอก ·
ถ้าใช้ local stub จะมีบรรทัดเตือน `LOCAL STUB provider (no real inference)` ใน MANIFEST

### งานแรกผ่านหน้าแชต (ทางเลือก)

เปิด `http://127.0.0.1:8766/chat` พิมพ์ brief เช่น
"เขียนโพสต์ LinkedIn เรื่อง Rung 1 packaging 3 ประโยค" แล้วกด Send
→ ได้ task record + ไฟล์ draft + (ถ้าตั้ง provider) ข้อความจากโมเดลในแชต
โดยข้อความจากโมเดล **แสดงอย่างเดียว ยังไม่ถูกบันทึกเป็น artifact**

**สิ่งที่คำสั่งนี้พิสูจน์:** registry → module host → spawn โมดูลด้วย Python
ของ environment ที่ติดตั้ง → เรียก tool ของ Content MCP → เขียนไฟล์ใต้ data dir
(ไม่ใช่ `.venv/bin/python3` ของ repo และไม่ใช่ site-packages)

---

## 5. ดูว่าโมดูลใช้ Python ตัวไหน

```bash
# ระหว่างที่แอปรันอยู่ หรือระหว่าง solocorp draft ทำงาน
ps -eo pid,args | grep "axis_mcp.departments.content_mcp" | grep -v grep
```

จะเห็น interpreter เป็นของ environment ที่ติดตั้ง (เช่น
`/tmp/rung1-venv/bin/python3` หรือ `~/.local/pipx/venvs/solocorp/bin/python3`)
ไม่ใช่ `<repo>/.venv/bin/python3`

ใน UI: `Modules → content-creator → Enable` จะเห็นสถานะ `connected`

---

## 6. ข้อจำกัดที่ยังไม่จริง (อ่านก่อนคาดหวัง)

| # | ข้อจำกัด | ความหมาย |
|:-:|:--|:--|
| 1 | **loopback only, ไม่มี login** | เปิดให้เครื่องอื่นใน network ไม่ได้ และไม่ควรทำ |
| 2 | **ข้อความจากโมเดลไม่ถูกเก็บเป็นไฟล์** | โมเดลตอบในแชต แต่ draft artifact เป็น scaffold (โครง + brand context) ไม่ใช่ข้อความที่โมเดลเขียน — ต้องมีคนเติม/รีวิวก่อนใช้ |
| 3 | **estimate เป็น heuristic ไม่ใช่ใบเสร็จ** | input ≈ ตัวอักษร/4, output ≈ 800 tokens; ราคา list price จาก `config/model-prices.json` (อาจ stale) — model ที่ไม่รู้จักขึ้น `unknown`; ตัวเลขจริงดูจาก usage ที่ provider คืน |
| 4 | **โมดูลที่ต้องใช้ข้อมูลองค์กร** | `product` · `legal` · `cfo` · `sales` · `cmo` · `web3` · `departments` อ่านโฟลเดอร์ `profiles/`, `finance/`, `sales/`, `web3/`, `legal_vault/`, `docs/` ของ repo — ติดตั้งแบบ wheel จะไม่พบข้อมูลเหล่านี้และรายงาน missing data (ไม่เดาตัวเลข) |
| 5 | **ไม่มี render วิดีโอ/เสียง** | ไม่มี Piper/FFmpeg/Concat ใน Rung 1 · `generate_image` / `generate_voiceover` ต้องมี key ของ provider ปลายทางและยังไม่ถูกทดสอบบนเครื่องสะอาด |
| 6 | **web3 อ่านอย่างเดียว** | ตรวจ address/approval แบบ offline ไม่ sign ไม่ broadcast ไม่มี seed phrase |
| 7 | **ไม่มี account / ไม่มี telemetry** | ไม่มี phone-home, ไม่มี license server ในรอบนี้ |
| 8 | **ภาษาไทยในชื่อไฟล์** | ไฟล์จัดเก็บตามชื่อที่ slug แล้ว (ภาษาไทยได้) — บน filesystem ที่ normalize ต่างกัน ชื่ออาจเพี้ยน ให้ยึด `sha256` เป็นตัวอ้างอิง |
| 9 | **Windows/macOS: ผ่าน smoke แล้ว แต่ยังไม่ครบทุกเส้น** | CI `app-smoke` รัน 3 OS (ubuntu/windows/macos) ทุก push: venv → `pip install .` → `solocorp` → `/api/modules` (3 โมดูลหลัก enabled + โมดูลอื่น disabled) → estimate → draft → evidence → tamper (2026-12-03 ผ่านทั้ง 3) · ข้อจำกัด Windows: `verify.sh` ต้องมี **bash** (Git for Windows) — smoke จะ fail พร้อมคำแนะนำถ้าไม่มี · ยังไม่มี independent human run บน Windows/macOS (E1) |

---

## 7. ข้อมูลอยู่ที่ไหน (data dir)

ติดตั้งแบบ package → **ไม่เขียนอะไรลง site-packages และไม่เขียนลง repo**:

```
~/.local/share/solocorp/                 # หรือ $XDG_DATA_HOME/solocorp
├── config/
│   ├── module-registry.json             # โมดูลที่เปิด/ปิด (command[0] = "self")
│   ├── provider.json                    # provider/model ที่เลือก (ไม่มีความลับ)
│   └── provider.credentials.json        # key (0600, ไม่มีใน git)
├── secret/
│   └── admin.key                        # admin key ของ installation นี้ (0600, สร้างอัตโนมัติ)
├── central_bus/
│   ├── content/                         # artifact ทุกชิ้น + task record
│   ├── content/llm-usage.jsonl          # token/cost ที่ provider คืนมา (best effort)
│   └── module-registry.state.json       # สถานะ connected/error (derived)
└── bus/
    └── queue/                           # คิวงาน (ถ้ามี)
```

**โหมดพัฒนา (repo checkout) ไม่เปลี่ยน:** ถ้ารันจาก repo โดยไม่ตั้ง env
ข้อมูลยังอยู่ที่ `bus/`, `central_bus/`, `config/` ของ repo เหมือนเดิม
(ตรวจจับอัตโนมัติจาก `pyproject.toml` + `axis_mcp/module_registry.py` ที่อยู่ข้างกัน)

| env | ผล |
|:--|:--|
| `SOLOCORP_DATA_DIR` | ย้าย data root ทั้งก้อน (เก็บถาวร/ย้ายเครื่อง/ทดสอบ) |
| `SOLOCORP_BUS_DIR` | เปลี่ยนเฉพาะ queue root (เดิมมีอยู่แล้ว) |
| `SOLOCORP_BUS_ROOT` | เปลี่ยนเฉพาะ artifact root (เดิมมีอยู่แล้ว) |
| `SOLOCORP_CONFIG_DIR` | เปลี่ยนเฉพาะ config root |
| `SOLOCORP_ADMIN_KEY` / `SOLOCORP_API_KEY` | admin key ของ bus (ไม่ต้องมีก็ได้ — ถ้าไม่ตั้ง ระบบ generate ให้ที่ `secret/admin.key`) |
| `XDG_DATA_HOME` | เปลี่ยนฐานของ default data dir |
| `SOLOCORP_APP_PORT` / `SOLOCORP_APP_HOST` | พอร์ต/host ของแอป (host ยังถูกจำกัดที่ loopback) |

---

## 8. ถอนการติดตั้ง

> **ปิดแอป (Ctrl+C ใน terminal ที่รัน `solocorp`) ก่อน `pipx uninstall`**
> ถ้าถอนตอนแอปรันอยู่ จะเหลือ process ค้างถือ port 8766 — ต้องหา PID มาปิดเอง
> (`ss -ltnp | grep 8766` หรือ `lsof -nP -iTCP:8766`)

```bash
pipx uninstall solocorp              # ทาง A
# หรือ
~/.venvs/solocorp/bin/pip uninstall solocorp   # ทาง B
```

ข้อมูลและ key **ไม่ถูกลบ** โดย `uninstall` (ตั้งใจ) — ลบเองเมื่อแน่ใจ:

```bash
rm -r ~/.local/share/solocorp
```

---

## 9. แก้ปัญหาที่พบบ่อย

| อาการ | สาเหตุ/ทางแก้ |
|:--|:--|
| `cannot bind 127.0.0.1:8766` | พอร์ตถูกใช้ → `solocorp --port 8767` |
| `refusing to bind 0.0.0.0` | ตั้ง host นอก loopback — ไม่อนุญาตโดยดีไซน์ |
| `solocorp: command not found` | `pipx ensurepath` แล้วเปิด shell ใหม่ |
| `solocorp draft failed: module content-creator is disabled` | เปิดใน `Modules` หรือแก้ `module-registry.json` (`"status": "enabled"`) |
| Windows: `bash: command not found` ตอน `verify.sh` | ติดตั้ง **Git for Windows** (มาพร้อม bash) หรือใช้ PowerShell + `git bash -lc 'bash verify.sh'`; `solocorp evidence` เองไม่ต้องใช้ bash |
| `No module named axis_mcp` ตอน spawn | รันผ่าน `solocorp` (console script) ไม่ใช่ `python -c` จาก cwd อื่น |
| อยากเห็น log | `SOLOCORP_APP_LOG_LEVEL=debug solocorp` |

---

## 10. สำหรับนักพัฒนา (ไม่ใช่ผู้ใช้ปลายทาง)

```bash
source .venv/bin/activate && export PYTHONPATH=.
python -m solocorp_app --port 8766          # ยังทำงานเหมือนเดิม
python -m pytest tests/ central_bus/tests/ --tb=short \
  --cov-report=json:.coverage.json --no-header -q
```

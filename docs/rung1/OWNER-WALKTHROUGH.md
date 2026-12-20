# OWNER WALKTHROUGH — ติดตั้ง AXIS ด้วยตัวเองจนเข้าใจ 75–80%

> **เวอร์ชันอ่านง่าย (HTML):** [`OWNER-WALKTHROUGH.html`](OWNER-WALKTHROUGH.html) — เปิดในเบราว์เซอร์ มี progress bar และปุ่มคัดลอกคำสั่ง
>
> **เอกสารนี้ไม่ใช่ E1** — พี่เป็น Owner จึงติดสิทธิ์ตาม D1 ใน [`E1-OUTSIDER-CRITERIA.md`](E1-OUTSIDER-CRITERIA.md)
> เป้าหมายคือ: **เข้าใจจริงว่าอะไรเกิดขึ้นตอนติดตั้ง** เพื่อจะตัดสินได้ว่าคนนอกจะเจออะไร
> เวลาที่ใช้: **35–45 นาที** · ทำบนเครื่องตัวเอง

---

## 0. หกคำที่ต้องเข้าใจก่อน (2 นาที)

| คำ | คืออะไร | ทำไมสำคัญ |
|:--|:--|:--|
| **wheel** (`.whl`) | ไฟล์ซิปที่บรรจุโค้ด Python ที่ build แล้ว — **ไฟล์เดียวจบ** ไม่ต้องมี repo | นี่คือสิ่งที่ส่งให้คนนอก |
| **pipx** | ติดตั้งแอป Python ลง venv แยก + สร้างคำสั่ง `solocorp` ใน PATH | ทำให้ถอนสะอาด ไม่ปน Python ของระบบ |
| **app** | เซิร์ฟเวอร์ FastAPI ที่ bind `127.0.0.1` เท่านั้น | ไม่มี cloud ไม่มี account — เปิดในเบราว์เซอร์ |
| **module** | MCP server (stdio) ที่แอป spawn เป็น **process ลูก** | "แผนก" (โมดูล) แต่ละตัวคือ process ที่แอปสร้าง ไม่ใช่ของ OpenCode |
| **data dir** | `~/.local/share/solocorp/` — ไฟล์งาน task และ config runtime | ข้อมูลอยู่ที่นี่ ไม่ใช่ใน repo/ที่ติดตั้ง |
| **provider vs credential** | `provider.json` = เลือกอะไร (track ได้) · `provider.credentials.json` = key (0600, ไม่ track) | แยก "การตั้งค่า" ออกจาก "ความลับ" |

---

## 1. แผนที่ระบบ (อ่านครั้งเดียว)

```
คุณ                 เบราว์เซอร์ http://127.0.0.1:8766
                          │
                    [solocorp app]  ← ติดตั้งจาก wheel, รันใน pipx venv
                          │ spawn ด้วย sys.executable ของ venv นั้น
        ┌─────────────────┼─────────────────┐
   content_mcp       cfo_mcp           legal_mcp …  (โมดูลของแต่ละแผนก)
        │
        └─ เขียนไฟล์ → ~/.local/share/solocorp/central_bus/content/
                          │
                    [llm.py] ── HTTP ──> ผู้ให้บริการโมเดล (key ของคุณ)
```

**ไม่มี OpenCode ในเส้นทางนี้** · OpenCode ถูกใช้เฉพาะหน้า `/live` (อ่าน session) ซึ่งไม่บังคับ

---

## 2. Checkpoints — ทำตามลำดับ ตรวจทุกจุด

> ทุก checkpoint มี: **คำสั่ง** → **สิ่งที่ควรเห็น** → **มันพิสูจน์อะไร**
> ถ้าไม่เห็นตามนั้น **หยุด** แล้วจดไว้ (นั่นคือ finding)

### C1 — Python พร้อม
```bash
python3 --version
```
✅ ควรเห็น `Python 3.10` ขึ้นไป
**พิสูจน์:** เวอร์ชันขั้นต่ำ

---

### C2 — ตรวจไฟล์ก่อนติดตั้ง
```bash
sha256sum solocorp-0.1.1-py3-none-any.whl
```
✅ ต้องได้ `ed213f9fecd42fc1e06ee8f1f2a3a9152ad671793ac7bc5041775a639b30a106`
**พิสูจน์:** ไฟล์ไม่ถูกแก้ระหว่างทาง — **ขั้นนี้คือ trust boundary แรก**

---

### C3 — ติดตั้ง
> ⚠️ **ห้ามแตกไฟล์ `.whl`** — ส่งไฟล์ให้ `pipx` ตรง ๆ (แตกเอง = ไม่มี deps, ไม่มีคำสั่ง `solocorp`)
> ต้องมีอินเทอร์เน็ตตอนติดตั้ง (pip ดึง dependencies จาก PyPI)

```bash
pipx install ./solocorp-0.1.1-py3-none-any.whl
which solocorp
```
✅ `~/.local/bin/solocorp` (หรือ pipx bin ของคุณ)
**พิสูจน์:** ได้คำสั่งเดียว ไม่ต้อง activate venv

**อยากเห็นข้างใน?**
```bash
pipx list | grep -A3 solocorp          # venv ที่ pipx สร้างให้
ls ~/.local/share/pipx/venvs/solocorp/bin/   # python + solocorp
```

---

### C4 — เปิดแอป
```bash
solocorp
```
✅ `SoloCorp App on http://127.0.0.1:8766  (loopback only)`
**พิสูจน์:** bind loopback เท่านั้น (ไม่ใช่ 0.0.0.0)

**ทดสอบว่าไม่เปิดกว้างจริง** (terminal ที่ 2):
```bash
ss -ltn | grep 8766          # ต้องเห็น 127.0.0.1:8766
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8766/      # 200
```

---

### C5 — เห็นโมดูลหลัก 3 ตัว enabled + ดูว่าเป็น process ลูกของแอป
```
http://127.0.0.1:8766/modules
```
✅ เห็นโมดูลหลัก 3 ตัว (`solocorp`, `central-bus`, `cto`) สถานะ **enabled** + ป้าย **ล็อก** · โมดูลอื่นขึ้น `disabled`
**พิสูจน์:** module host ทำงาน — spawn process ลูกได้ (แบบ lazy: ต่อเมื่อมีการเรียกใช้)

> จำนวนรวมของโมดูลอาจต่างกันตามเวอร์ชันที่ติดตั้ง — ให้ยึด **สถานะ** ไม่ใช่จำนวน

> ⚠️ **ถ้าเครื่องนี้ติดตั้ง OpenCode อยู่** — `opencode.jsonc` ก็สั่งรัน `axis_mcp` modules
> อยู่แล้ว `ps | grep axis_mcp` จะเห็น process ที่ parent เป็น `opencode-cli`
> ซึ่ง **ไม่ใช่ของแอปนี้** ให้เริ่มจาก PID ของแอป (จาก port 8766) แล้วดูเฉพาะ `--ppid`

**ดูของจริงใน process list** (terminal ที่ 2 — ใช้เชลล์เดียวกันตลอด):

```bash
# 1) หา PID ของแอปจาก port (ไม่เดา)
APP=$(ss -ltnp 2>/dev/null | grep ':8766' | grep -oP 'pid=\K[0-9]+' | head -1)
# macOS: APP=$(lsof -nP -iTCP:8766 -sTCP:LISTEN -t | head -1)
echo "APP=$APP"

# 2) ลูกของแอปเท่านั้น — "ว่าง" คือปกติ (lazy spawn: ยังไม่มีใครเรียกโมดูล)
ps --ppid "$APP" -o pid,args

# 3) ไปที่ /modules แล้วกด "Check" (หรือ Check all) เพื่อให้แอปต่อโมดูล แล้วรันซ้ำ
ps --ppid "$APP" -o pid,args
```

✅ หลังกด Check: ต้องเห็น interpreter เป็น **venv ของ pipx** เช่น
`~/.local/share/pipx/venvs/solocorp/bin/python`
❌ ถ้าเห็น `<repo>/.venv/bin/python3` → ผิด (นี่คือ bug ที่เราแก้ไปแล้ว)
❌ ถ้า `ps --ppid` ว่างแม้กด Check แล้ว → ไปดู `last_error` ในหน้า Modules

> ⚠️ ตัวแปร `APP=` อยู่เฉพาะเชลล์ที่ตั้ง — เปิด terminal ใหม่ต้องตั้งใหม่
> (คัดลอกบรรทัด `APP=...` ไปวางในเชลล์เดียวกันก่อนใช้ `$APP`)

---

### C6 — ไฟล์งานแรก (ไม่ต้องใช้ key)

**C6.0 — เปิด Content Creator ก่อน (1 คลิก)**

1. เปิด `http://127.0.0.1:8766/modules` (หน้า **MCP hub**)
2. การ์ด **Content Creator** (`content-creator`) ขึ้นสถานะ `disabled` → กดสวิตช์เปิด
3. ✅ ต้องเห็นสถานะเปลี่ยนเป็น `connecting` (แล้วเป็น `connected` เมื่อเชื่อมต่อได้ · `enabled` = เปิดในตั้งค่า)

> ⚠️ ยังไม่เปิดแล้วสั่ง `solocorp draft` → จบด้วย **exit 1** + hint ให้ไปเปิดที่ MCP hub
> — **นี่คือพฤติกรรมที่ถูกต้อง ไม่ใช่บั๊ก**

**C6.1 — สั่งงาน**

```bash
solocorp draft --title "ทดสอบ" --topic "ทำไมทีมเล็กต้องมีระบบ" --audience "เจ้าของธุรกิจ"
```
✅ JSON มี:
```json
{"status":"completed","task_id":"task-xxxxxxxxxxxx",
 "artifact":"/home/<you>/.local/share/solocorp/central_bus/content/…md",
 "sha256":"…"}
```
**พิสูจน์:** path ครบ brief → task → module tool → **ไฟล์จริง**

**ตรวจด้วยมือ:**
```bash
cat "<artifact path>" | head -10
sha256sum "<artifact path>"      # ต้องตรงกับ sha256 ใน JSON
```

---

### C7 — ดู data dir
```bash
tree -L 3 ~/.local/share/solocorp/ 2>/dev/null || find ~/.local/share/solocorp -maxdepth 3 -type f | head
```
✅ เห็น `central_bus/content/…md` และ `central_bus/content/tasks/task-….json`
**พิสูจน์:** ข้อมูลอยู่ที่ data dir **ไม่ใช่ใน repo** (สำคัญตอนถอน/uninstall)

---

### C8 — ต้นทุนก่อนรัน
```bash
solocorp draft --title x --topic y --audience z --estimate
```
✅ `≈ $0.0006 …` (ถ้าตั้ง provider แล้ว) หรือ `≈ unconfigured` (ถ้ายังไม่ตั้ง)
**พิสูจน์:** บอกต้นทุนก่อนใช้เงิน และ **ไม่เรียก provider**

> ถ้าใช้รุ่นที่ไม่อยู่ในตาราง → ต้องขึ้น `unknown` **ไม่ใช่เดาตัวเลข**

---

### C9 — ใส่ key ของตัวเอง
```
http://127.0.0.1:8766/settings
```
- provider / model / API key → Save
- เปิดหน้าแชต พิมพ์บรีฟสั้น ๆ → ต้องได้คำตอบ
**พิสูจน์:** key ของคุณอยู่ในเครื่องคุณ ไม่ผ่านเรา

**ตรวจว่าเก็บถูกที่:** (Linux/macOS)
```bash
ls -l ~/.local/share/solocorp/config/
```
✅ `provider.json` (ไม่มีความลับ) · `provider.credentials.json` **`-rw-------` (0600)**
❌ ถ้า `provider.credentials.json` อ่านได้โดยคนอื่น → หยุด รายงาน

---

### C10 — หลักฐานที่ตรวจซ้ำได้
```bash
solocorp evidence --task task-xxxxxxxxxxxx --out ./my-evidence
ls -la ./my-evidence
bash ./my-evidence/verify.sh; echo "exit=$?"
```
✅ 6 ไฟล์ + `exit=0`
**พิสูจน์:** hash ของทุกอย่างสอดคล้องกัน

**ทดลองแก้เอง 1 byte** แล้ว verify ใหม่:
```bash
printf 'x' >> ./my-evidence/artifact/*.md
bash ./my-evidence/verify.sh; echo "exit=$?"     # ต้องเป็น 1
```
**พิสูจน์:** หลักฐานถูกแก้แล้วรู้ — นี่คือสิ่งที่คำว่า "ตรวจซ้ำได้" หมายถึง

---

### C11 — ถอนการติดตั้ง
```bash
pipx uninstall solocorp
which solocorp || echo "ถอนแล้ว"
```
✅ คำสั่งหายไป
**แต่:** data dir `~/.local/share/solocorp/` **ยังอยู่** (โดยดีไซน์ — ข้อมูลคุณไม่ถูกลบโดยไม่ถาม)
```bash
du -sh ~/.local/share/solocorp/     # ดูขนาดก่อนตัดสินใจลบเอง
```

---

### C12 — ติดตั้งซ้ำ (ถ้าอยากลองเส้นทางคนนอกจริง ๆ)
```bash
rm -rf ~/.local/share/solocorp      # ลบข้อมูลที่ทดสอบ (ระวัง: งานเก่าหาย)
pipx install ./solocorp-0.1.1-py3-none-any.whl
solocorp
```
**พิสูจน์:** เครื่องสะอาด → ใช้งานได้ภายใน 2 นาที

---

## 3. ตารางสรุป — ขั้นไหนพิสูจน์อะไร

| Checkpoint | พิสูจน์ | ถ้าพัง = อะไรเสีย |
|:--|:--|:--|
| C1 | Python พร้อม | prerequisite |
| C2 | ไฟล์ไม่ถูกแก้ | trust boundary |
| C3 | ติดตั้งได้ | packaging |
| C4 | loopback only | security |
| C5 | module host | runtime/relocation |
| C6 | ไฟล์จริง | **product core** |
| C7 | data dir | isolation |
| C8 | ต้นทุน | E7 |
| C9 | key ของผู้ใช้ | E2 |
| C10 | หลักฐาน | E6 |
| C11 | ถอนสะอาด | ops |
| C12 | ทำซ้ำได้ | reproducibility |

---

## 4. ห้าคำถามทดสอบความเข้าใจ (ตอบได้ 4/5 = 75–80%)

1. `solocorp` ใช้ Python ตัวไหน — ของระบบ หรือของ pipx venv?
2. ถ้าลบ `~/.local/share/solocorp/` จะเกิดอะไรกับงานที่ทำไว้?
3. `provider.json` กับ `provider.credentials.json` ต่างกันอย่างไร และทำไมตัวหลังต้อง 0600?
4. `verify.sh` จับอะไรได้ และ**จับอะไรไม่ได้** (ตอบ: จับการแก้ไฟล์/ไฟล์เกิน · ไม่จับคนที่เขียนทุกไฟล์ใหม่ให้สอดคล้องกัน เพราะ bundle ยัง unsigned)
5. ถ้าไม่อยากให้แอปเห็นไฟล์ทั้งเครื่อง ต้องไปดูตรงไหน? (ตอบ: permission ของ module — ยังไม่มี sandbox ใน Rung 1)

---

## 5. ถ้าอยากรู้ลึกต่อ — อ่านไฟล์เหล่านี้

| เรื่อง | ไฟล์ |
|:--|:--|
| path/data root | `axis_mcp/paths.py` |
| module spawn | `axis_mcp/module_host.py` |
| provider/credential | `solocorp_app/provider.py` |
| เรียก LLM | `solocorp_app/llm.py` |
| ต้นทุน | `solocorp_app/cost.py` + `config/model-prices.json` |
| หลักฐาน | `solocorp_app/evidence.py` |
| CLI | `solocorp_app/cli.py` |
| ข้อจำกัดที่ยอมรับ | `QUICKSTART.md` §6 |

---

## 6. หลังทำเสร็จ — สิ่งที่ควรได้

- [ ] เห็นไฟล์จริง 1 ไฟล์ที่เกิดจากคำสั่งของคุณเอง
- [ ] รู้ว่า data อยู่ไหน และถอนแล้วอะไรหาย/ไม่หาย
- [ ] รู้ว่า key เก็บที่ไหนและทำไมปลอดภัย
- [ ] เห็นด้วยตาว่า module เป็น process ลูกของแอป ไม่ใช่ของ OpenCode
- [ ] รู้ว่า `verify.sh` รับประกันอะไร และไม่รับประกันอะไร

> ถ้าครบ 5 ข้อนี้ = พี่พร้อมตัดสินใจได้ว่าคนนอกจะเจออะไร — และจะรู้ทันทีว่าเขาพูดถึงปัญหาส่วนไหน

---

*CEO · 2026-12-04 · ปรับปรุง 2026-12-20: อัปเดตเป็น wheel `solocorp-0.1.1` (sha256 `ed213f9f…`) · ทดสอบซ้ำจาก wheel ใหม่บน venv สะอาด (App-path smoke: ติดตั้ง · `/modules` locks + disabled · `solocorp draft` ไม่ใช้ key → ไฟล์ + sha256 · exit 1 + ข้อความ disabled · `solocorp evidence` + `verify.sh` exit 0 / tamper exit 1)*

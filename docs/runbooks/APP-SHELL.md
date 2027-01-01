# APP-SHELL.md — Runbook: ติดตั้ง → เปิด → ส่งงาน 1 งาน → ตรวจผล (rev1)

> **ขอบเขต:** packaged SoloCorp App shell (`solocorp_app`) รุ่น **0.1.1** · Python **3.12** (ทดสอบจริง 3.12.3)
> **วันที่ปรับปรุงล่าสุด:** 2027-01-01 · **Owner ของเอกสาร:** CTO (เวคเตอร์) · D4 evidence: `bus/evidence/2027-01-01/d4-app-shell/`
> **ผู้อ่าน:** คนหรือ agent ที่ไม่เคยเห็น repo นี้มาก่อน และไม่มี context ลับจากทีม
> **สัญญาของ runbook นี้:** ทุกขั้นตอนมีคำสั่งจริง + ผลที่ควรเห็น (exit code / output) · ไม่มีขั้นตอนที่ต้อง "ถามคนในทีม"
> **ความสัมพันธ์กับ runbook อื่น:** `docs/runbooks/SOLOCORP-APP-SHELL.md` อธิบายหน้า UI (Phase 1) และ provider settings ละเอียด · เอกสารนี้คือเส้นทาง "ติดตั้ง → งานแรก → ตรวจหลักฐาน" ที่ replay ได้บนเครื่องสะอาด

## ระดับที่รับรองต่อ OS (อ่านก่อนเชื่อ)

| OS | รันอะไรในรอบนี้ | ระดับที่รับรอง |
|:--|:--|:--|
| **Linux** | runbook นี้ด้วยมือครบทุกขั้น (install → launch → draft → verify → evidence) + `scripts/rung1_smoke.py` | **เต็ม** ตามขั้นตอนในเอกสารนี้ |
| **Windows** | CI job `app-smoke` (`windows-latest`) รัน `python scripts/rung1_smoke.py` | **smoke**: install → server → estimate → draft → evidence → verify → restart (ไม่ใช่ UI/เบราว์เซอร์ manual) |
| **macOS** | CI job `app-smoke` (`macos-latest`) รัน `python scripts/rung1_smoke.py` | **smoke**: เหมือน Windows |

Owner ยืนยันรับรองครบ 3 OS จากหลักฐานนี้ · **สิ่งที่ยังไม่ครอบคลุมบน Windows/macOS:** การคลิก UI ในเบราว์เซอร์ด้วยมือ, SSE `/live/events`, และเคส security 24 เคสของ D3 (`docs/certification/D3-app-shell-2027-01-01.md`) — อย่าอ่าน smoke ว่าเป็น full suite

---

## 0. เตรียมตัว

ต้องมี:

- Python **3.12** (`python3 --version`) — CI ใช้ 3.12
- source checkout ของ repo นี้ (ไม่มี wheel ใน repo; ติดตั้งจาก source หรือ Releases เท่านั้น)
- bash (ใช้กับ `verify.sh` ของ evidence bundle) — Windows ใช้ Git for Windows
- port loopback ว่าง 1 port

**ข้อควรรู้ก่อนเริ่ม (จริงจาก code):** ถ้าไม่ตั้ง `SOLOCORP_DATA_DIR` และรันจาก source checkout ข้อมูล runtime จะไปอยู่ที่ **repo root** (`bus/`, `central_bus/`, `config/`) ไม่ใช่ home directory · runbook นี้ตั้ง `SOLOCORP_DATA_DIR` ชัดเจนเพื่อให้รันสะอาดและไม่ปนกับข้อมูลจริง

คำสั่งทั้งหมดรันจาก repo root:

```bash
cd /path/to/Lab-solocorp-os2.4
export DATA="$(mktemp -d /tmp/solocorp-d4.XXXXXX)/data"   # data root แยก ไม่แตะข้อมูลจริง
echo "$DATA"
# exit 0
```

---

## 1. Install จาก source

### 1a. ทางหลัก (pipx)

```bash
pipx install .
# exit 0
# expected: installed package solocorp 0.1.1
#           These apps are now globally available: - solocorp
```

ตรวจ:

```bash
solocorp --help
# exit 0 · argparse แสดง usage ของ app server (--host/--port/--bind/--tls)
pipx list | grep solocorp
# package solocorp 0.1.1, installed using Python 3.12.3
```

> ถ้าเจอ `'solocorp' already seems to be installed` → ใช้ `pipx upgrade solocorp` หรือ `pipx reinstall solocorp`
> ถ้า `solocorp: command not found` หลังติดตั้ง → `pipx ensurepath` แล้วเปิด shell ใหม่

### 1b. ทางสำรอง (venv)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install .
solocorp --help                    # exit 0
pip show solocorp | grep -E '^(Name|Version):'   # Name: solocorp · Version: 0.1.1
```

### 1c. ทางที่รันจริงใน evidence รอบนี้ (isolated pipx)

เพื่อไม่แตะ pipx ของเครื่องจริง:

```bash
export PIPX_HOME=/tmp/d4-pipx PIPX_BIN_DIR=/tmp/d4-pipx/bin
pipx install .
# exit 0 · log: bus/evidence/2027-01-01/d4-app-shell/pipx-install-linux.log
```

---

## 2. Launch

### 2a. เปิด server

```bash
export SOLOCORP_DATA_DIR="$DATA"
solocorp
# stdout: SoloCorp App on http://127.0.0.1:8766
# (รันค้างจน Ctrl+C)
```

- **default port 8766** · เปลี่ยนได้ด้วย `--port 18766` หรือ `SOLOCORP_APP_PORT=18766`
- **ถ้า 8766 ถูกใช้อยู่** จะปฏิเสธทันที (ไม่หนีไป port อื่นเงียบ ๆ):

```bash
solocorp --port 8766
# exit 2
# stderr: SoloCorp App cannot start: cannot bind 127.0.0.1:8766 (Address already in use).
#         Port 8766 is held by PID <pid> — ... Stop it (kill <pid>) or set SOLOCORP_APP_PORT to a free port.
```

> บนเครื่องทดสอบนี้ port 8766 มี service จริงรันอยู่ — **ห้าม kill** · รอบนี้จึงใช้ port ว่างที่เลือกจาก OS แทน

### 2b. ตรวจว่า server มีชีวิต (terminal ที่ 2)

```bash
BASE="http://127.0.0.1:8766"      # หรือ port ที่ใช้จริง
curl -s -o /dev/null -w '%{http_code}\n' "$BASE/"
# 200
curl -s "$BASE/healthz"
# {"status":"ok","app_version":"0.1.1","provider_state":"unconfigured",
#  "registry_valid":true,"modules":{"total":13,"enabled":3,"disabled":10,"connected":0,"error":0}, ...}
# exit 0
curl -s "$BASE/api/modules" | python3 -c 'import json,sys; print(json.load(sys.stdin)["counts"])'
# {'total': 13, 'enabled': 3, 'disabled': 10, 'connected': 0, 'error': 0}
```

ครั้งแรกที่เปิด server มันจะสร้าง admin key ให้เอง (mode 0600) — เห็นใน log:

```
solocorp: generated a local admin key at <data>/secret/admin.key (mode 0600). Set SOLOCORP_ADMIN_KEY to override it.
```

**ห้าม commit ไฟล์นี้** · ห้ามวาง key ใน tracked file

### 2c. Provider config (ไม่บังคับสำหรับ draft — draft ไม่เรียก model)

- ผ่าน UI: `$BASE/settings` → Provider
- ผ่านไฟล์ (data root): `$DATA/config/provider.json` = provider/model/base_url/api_key_ref ( **ไม่มีความลับ** )
  `$DATA/config/provider.credentials.json` = ความลับจริง (gitignored, 0600)
- `api_key_ref` คือ **ชื่อ env var / slot** ที่เก็บ key — ตัว key ไม่ถูกเขียนลง `provider.json`
- ถ้ายังไม่ตั้ง provider: `solocorp draft` ยังทำงานได้ (scaffold local) และพิมพ์ `estimate: ≈ unconfigured (no provider configured)` ที่ stderr — **ไม่ใช่ error** ไม่มี task ไหนถูกเรียก model

### 2d. หยุด server

- `Ctrl+C` → exit 0
- `kill <pid>` (SIGTERM) → exit 143 (ปกติของ SIGTERM ไม่ใช่ crash)

---

## 3. ส่ง 1 task

### 3a. ครั้งแรกบนเครื่องใหม่: content-creator ยัง disabled (fail อย่างซื่อสัตย์)

```bash
solocorp draft --title "Runbook smoke" --topic "installing AXIS on a clean machine" --audience "a business owner"
# exit 1
# stdout: (ว่าง)
# stderr:
# estimate: ≈ unconfigured (no provider configured) (ประมาณการก่อนรัน)
# solocorp draft failed: content-creator is disabled (it starts disabled in the default module set).
# hint: run `solocorp`, open Modules (MCP hub), enable content-creator, then run `solocorp draft` again.
```

ไม่มี artifact และไม่มี task record ถูกสร้างในขั้นนี้

### 3b. เปิด content-creator (หนึ่งครั้ง)

- ผ่าน UI: เปิด `$BASE/modules` → content-creator → Enable (Rung 1 "one click")
- แบบ headless (ใช้เมื่อไม่มีเบราว์เซอร์ — เทียบเท่าการกด toggle):

```bash
python3 - "$SOLOCORP_DATA_DIR/config/module-registry.json" <<'PY'
import json, sys
path = sys.argv[1]
data = json.load(open(path, encoding="utf-8"))
data["content-creator"]["status"] = "enabled"
with open(path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
    fh.write("\n")
print("content-creator:", data["content-creator"]["status"])
PY
# exit 0 · prints: content-creator: enabled
```

> registry ถูก seed ครั้งแรกที่ server เริ่มทำงาน (ถ้ายังไม่มีไฟล์ ให้เปิด server หนึ่งรอบแล้วหยุดก่อน)
> module อื่นยัง disabled ตาม default: `solocorp`, `central-bus`, `cto` เท่านั้นที่ enabled

### 3c. รันจริง

```bash
solocorp draft --title "Runbook smoke" --topic "installing AXIS on a clean machine" --audience "a business owner"
# exit 0
```

stdout (JSON จริงจากรอบทดสอบ — ค่าที่เปลี่ยนทุกครั้งคือ task_id/เวลา/hash):

```json
{
  "status": "completed",
  "task_id": "task-bdec4311a259",
  "tool": "create_content_draft",
  "module": "content-creator",
  "filename": "runbook-smoke_20270101T120312224817Z.md",
  "bytes": 2287,
  "data_root": "<DATA>",
  "human_review_required": true,
  "artifact": "<DATA>/central_bus/content/runbook-smoke_20270101T120312224817Z.md",
  "sha256": "c4de189e0fb4c8a6f5bca578df69515428d224aa35f7e8f09606eda868e306e4",
  "provider": {"state": "unconfigured", "provider": null, "model": null, "usage": null, "estimate": {...}}
}
```

stderr: `estimate: ≈ unconfigured (no provider configured) (ประมาณการก่อนรัน)`

**รูปแบบที่ต้องตรง (pattern):**

| field | pattern |
|:--|:--|
| `task_id` | `^task-[0-9a-f]{12}$` |
| `filename` | `<slug-from-title>_<YYYYMMDDTHHMMSSffffffZ>.md` |
| `sha256` | `^[0-9a-f]{64}$` (hex lowercase 64 ตัว) |
| `status` | `completed` |
| `human_review_required` | `true` เสมอ (draft ไม่ publish) |
| artifact path | อยู่ใต้ `$DATA/central_bus/content/` |

> **ข้อควรรู้:** `provider.state` เป็น `unconfigured` ได้และยัง `completed` — เพราะ `create_content_draft` สร้าง scaffold จาก Content MCP โดยไม่เรียก model · ถ้า brief ถูก route ไปแผนกอื่นซึ่งต้องใช้ model และ provider ว่าง จะได้ error `PROVIDER_UNCONFIGURED` แทน

---

## 4. ตรวจผลด้วยตัวเอง (ไม่เชื่อคำรายงาน)

### 4a. hash ของไฟล์ = hash ที่รายงาน

```bash
# เก็บผล draft ไว้ในไฟล์ก่อน (ถ้ารอบก่อนยังไม่ได้ redirect)
DRAFT=/tmp/draft.json
solocorp draft --title "Runbook smoke" --topic "installing AXIS on a clean machine" \
  --audience "a business owner" > "$DRAFT" 2> /tmp/draft.err
TASK=$(python3 -c "import json;print(json.load(open('$DRAFT'))['task_id'])")
ART=$(python3 -c "import json;print(json.load(open('$DRAFT'))['artifact'])")
SHA=$(python3 -c "import json;print(json.load(open('$DRAFT'))['sha256'])")
sha256sum "$ART"
# <SHA>  <ART>   ← ต้องเท่ากับ $SHA ทุกตัวอักษร · exit 0
stat -c %s "$ART"   # macOS: stat -f %z "$ART"  → ต้องเท่ากับ "bytes"
```

### 4b. task record ตรงกับ artifact จริง

```bash
TASKFILE="$SOLOCORP_DATA_DIR/central_bus/content/tasks/$TASK.json"
python3 - "$TASKFILE" "$SHA" <<'PY'
import json, sys
rec = json.load(open(sys.argv[1]))
print("status:", rec["status"])                       # completed
print("module:", rec["module"])                       # content-creator
print("sha256 matches:", rec["artifacts"][0]["sha256"] == sys.argv[2])   # True
print("artifact exists:", __import__("pathlib").Path(rec["artifacts"][0]["path"]).is_file())  # True
PY
# exit 0
```

### 4c. เนื้อหา artifact เป็นงานที่สั่งจริง

```bash
head -8 "$ART"
# # Runbook smoke
# > **Content type:** article
# > **Topic:** installing AXIS on a clean machine
# > **Target audience:** a business owner
```

### 4d. evidence bundle + tamper check

```bash
BUNDLE="$(mktemp -d /tmp/solocorp-bundle.XXXXXX)/bundle"
solocorp evidence --task "$TASK" --out "$BUNDLE"
# exit 0 · JSON มี files: MANIFEST.md, SHA256SUMS, task.json, usage.json, verify.sh, artifact/<file>

cd "$BUNDLE" && bash verify.sh
# ... ทุกไฟล์ OK ...
# OK: bundle intact (4 listed files)
# exit 0

# ทดสอบว่า verify จับการแก้ไขได้ (ทำใน bundle ชั่วคราวเท่านั้น):
printf '!' >> "$(find artifact -maxdepth 1 -type f | head -1)"
bash verify.sh
# artifact/<file>: FAILED
# sha256sum: WARNING: 1 computed checksum did NOT match
# exit 1   ← ถูกต้อง: จับ tamper ได้
```

> `verify.sh` ต้องมี bash · Windows: ใช้ Git for Windows · ถ้าไม่มี bash ให้รายงานเป็น blocker ไม่ใช่ skip เงียบ

### 4e. Publish gate

Runbook นี้ **ไม่ publish อะไร** — `draft` สร้าง artifact + task record เท่านั้น · การ publish/approval เป็น workflow แยก (ต้องมี campaign + human approval record) และไม่ถูกครอบคลุมโดย D4 รอบนี้

---

## 5. ตารางสรุป exit code ที่ควรเห็น

| ขั้น | คำสั่ง | exit |
|:--|:--|:--:|
| 1 | `pipx install .` | 0 |
| 1 | `solocorp --help` | 0 |
| 2 | `solocorp` (Ctrl+C) | 0 (SIGTERM = 143) |
| 2 | `solocorp --port <busy>` | **2** |
| 2 | `curl /` | 0 · HTTP 200 |
| 3 | `solocorp draft` (content disabled) | **1** |
| 3 | `solocorp draft` (enabled) | 0 |
| 4 | `sha256sum "$ART"` | 0 |
| 4 | `solocorp evidence ...` | 0 |
| 4 | `bash verify.sh` (intact) | 0 |
| 4 | `bash verify.sh` (tampered) | **1** |

---

## 6. OS matrix

### Linux (รันในรอบนี้)

ทำครบทุกขั้นในเอกสารนี้ด้วยมือ บน fresh `SOLOCORP_DATA_DIR` (ดู `bus/evidence/2027-01-01/d4-app-shell/manual-walk-linux.log`) และรัน `python scripts/rung1_smoke.py` ซ้ำได้ exit 0 (`rung1-smoke-linux.log`)

### Windows / macOS (ผ่าน CI)

CI job `app-smoke` ใน `.github/workflows/ci.yml` รันบน `ubuntu-latest`, `windows-latest`, `macos-latest`:

```bash
python scripts/rung1_smoke.py
# exit 0 = ผ่านทุก check
```

Smoke ทำจริงบนเครื่องสะอาด (ไม่ใช้ repo venv): สร้าง venv ใหม่ → `pip install` repo → เปิด `solocorp` บน free port → ตรวจ `/`, `/settings`, `/tools`, `/api/tools`, `/api/modules` → ตรวจ price table + `--estimate` → ตรวจ disabled path → enable content-creator → `solocorp draft` จริง → `solocorp evidence` → `verify.sh` exit 0 → แก้ 1 byte แล้ว verify ต้อง exit 1 → restart server บน data dir เดิม → หยุดสะอาด

`smoke` เป็นระดับที่รับรองสำหรับ Windows/macOS · ไม่ได้แปลว่า UI ทุกหน้า/ทุกเคส D3 ผ่านบน OS นั้น

> สคริปต์รายงานเครื่องมือที่ขาดเป็น **failure พร้อมข้อความ** เสมอ ไม่ skip เงียบ (เช่น Windows ไม่มี bash → บอกให้ติดตั้ง Git for Windows)

---

## 7. Troubleshooting (จากปัญหาจริง)

### 7.1 เปิด app ไม่ได้: port ไม่ว่าง (exit 2)

**อาการ:** `SoloCorp App cannot start: cannot bind 127.0.0.1:8766 (Address already in use). Port 8766 is held by PID 1233 ...`
**สาเหตุ:** มี process อื่นถือ port อยู่ (เช่น instance เก่ายังรัน)
**แก้:** ใช้ instance เดิม (เปิด URL นั้น) หรือ `solocorp --port <free>` / `SOLOCORP_APP_PORT=<free>` · **อย่า kill service ที่ไม่ใช่ของตัวเอง** (บนเครื่อง dev ของทีม 8766/8099 เป็น service จริง)

### 7.2 `DEPARTMENT_UNAVAILABLE — เปิดแผนก sales ไม่สำเร็จ: module sales not found in registry` (exit 1)

**อาการจริง (reproduce ได้):**

```bash
solocorp draft --title "Pipeline review" --topic "sales pipeline and QA reviewer" --audience "operators"
# exit 1
# stderr: solocorp draft failed: DEPARTMENT_UNAVAILABLE — เปิดแผนก sales ไม่สำเร็จ: module sales not found in registry
#         hint: เปิดเองได้ที่หน้า MCP (/modules) ที่ sales แล้วลองใหม่
```

**สาเหตุ:** keyword router (`solocorp_app/dept_router.py`) เห็นคำ `pipeline`/`deal`/`sales`/`forecast`/`ลูกค้า` แล้วเลือกแผนก sales ก่อนจะถึง content · แต่ default registry ไม่มี module `sales` → runtime พยายาม "เปิดให้" แล้วล้มเหลว · เป็น **routing bug ที่รู้แล้ว** (D3 finding) ไม่ใช่ปัญหา installation
**แก้:** หลีกเลี่ยงคำเหล่านั้นใน title/topic/audience แล้วรันใหม่ เช่น topic `installing AXIS on a clean machine` · ถ้าต้องใช้ brief เดิมจริง ๆ ให้เปิด module sales ก่อน (ถ้ามีในเครื่อง) หรือรายงาน bug นี้ต่อ CTO
**หมายเหตุ:** ความพยายามที่ล้มเหลวนี้จะทิ้ง task record สถานะ `failed` ไว้ที่ `$DATA/central_bus/content/tasks/` (ปกติ ไม่ใช่ data corruption)

### 7.3 `content-creator is disabled` (exit 1)

แก้ตาม hint: เปิด Modules → content-creator หรือแก้ registry ตาม §3b · ถ้ายัง error ให้ตรวจ `$DATA/config/module-registry.json` ว่า `"status": "enabled"` จริง

### 7.4 `estimate: ≈ unconfigured (no provider configured)` แต่ draft ผ่าน

ไม่ใช่ error — ไม่มี provider ตั้งไว้ และ draft local ไม่ต้องใช้ model · ถ้าต้องการราคาประมาณ: `/settings` → Provider หรือ `solocorp draft ... --estimate`

### 7.5 `/healthz` แสดง `network.port: 8766` ทั้งที่เปิดด้วย `--port อื่น`

เป็นค่าที่รายงานจาก config/default ไม่ใช่ port ที่ bind จริง (observed 2027-01-01) · **เชื่อ startup line** `SoloCorp App on http://127.0.0.1:<port>` และ URL ที่ curl จริง

### 7.6 หลัง restart เห็น task ค้าง `running` กลายเป็น `failed` + `error.code: INTERRUPTED`

ถูกต้องตามออกแบบ (D3 fix round 1): task ที่ค้างจาก process ก่อนหน้าถูก reconcile ตอน `start()` ไม่ใช่ data loss · `pending` ไม่ถูกแตะ

### 7.7 Windows: `verify.sh` รันไม่ได้

ติดตั้ง Git for Windows (มี bash) หรือรายงานเป็น blocker · macOS/Linux มี bash อยู่แล้ว

### 7.8 MCP ตอบด้วยโค้ดเก่าหลังแก้ไฟล์

MCP โหลดโค้ดครั้งเดียวตอนเริ่ม · ตรวจ `runtime.restart_required` จาก `*_department_info()` หรือ restart host ก่อนสรุปผล

---

## 8. หลักฐานและข้อจำกัด

- **Evidence รอบนี้:** `bus/evidence/2027-01-01/d4-app-shell/` (README.md มีคำสั่ง + exit code + sha256 ทุกไฟล์)
- **D1:** `docs/certification/D1-app-shell.md` · **D3:** `docs/certification/D3-app-shell-2027-01-01.md`
- **ยังไม่ครอบคลุม:** vendor E2E จริง (ไม่มีเครดิต — SKIP-NA ใน D3), publish gate + approval record, การคลิก UI ด้วยมือบน Windows/macOS, SSE, multi-user/LAN mode
- Runbook นี้อาจมีคนอื่นเดินตาม: ถ้าคำสั่งไหนให้ผลต่างจากที่เขียนไว้ ให้รายงานเป็น finding พร้อม output จริง ไม่ใช่ปรับเอกสารให้เข้ากับผลของตัวเอง

# CTO MCP — Runbook (D4)

> **เป้าหมาย:** ให้คน/agent อีกคน reproduce CTO MCP (`axis_mcp.cto.server`) ได้จาก repo
> โดยไม่ต้องเดา และได้ตัวเลขเดิม: **pytest 15 passed · D2 15/15 · D3 33 PASS**
> **สถานะ:** D4 = เอกสารนี้ + ผลรันของผู้ตรวจอิสระ (ดู §9)
> **อ่านคู่กับ:** `docs/certification/D1-cto-mcp.md` · `docs/certification/D3-cto-2026-11-30.md`
> **Revision:** rev2 (2026-11-30) — แก้ลำดับ §3 ตาม D4 finding F1 (replay ต้องมาก่อน fresh eval)

## 1. Purpose + scope

CTO MCP เป็น Data Layer ของสาย CTO ผ่าน stdio (ไม่มี port):

| namespace | ทำอะไรจริง | ไม่ทำ |
|:--|:--|:--|
| `architect_*` | จัดเส้นทางงาน · เก็บ pipeline definition ลงดิสก์ (อ่านกลับได้) | ไม่ออกแบบระบบแทนคน |
| `engineering_*` | ลงทะเบียน artifact ที่มีจริง + sha256 | **ไม่ build / ไม่ review โค้ด** (คืน `not_implemented`) |
| `qa_*` | รัน pytest จาก allowlist + เขียน evidence + sha256 + แถว DB | ไม่รับ path อิสระจากผู้เรียก |
| `unified_*` | health ที่วัดจริง (DB/cache/modules) · pipeline status จากข้อมูลจริง | ไม่ approve / ไม่ deploy |

ทุก tool ถูกห่อ `recorded()` → เขียน `cto.db:tool_calls` 1 แถว/ครั้ง (module, tool, trace,
input/output summary, status, error, เวลา)

## 2. Prerequisites

- Python 3.12 + repo `.venv` · รันทุกคำสั่งจาก **repo root**
- `PYTHONPATH=.` ทุกคำสั่ง
- **ถ้ารันจาก worktree** ที่ไม่มี `.venv` ให้ symlink ก่อน (ไม่ใช่ขั้นตอนลับ แต่ต้องทำ):
  ```bash
  ln -s /data/projects/Lab-solocorp-os2.4/.venv .venv
  ```
  ถ้าไม่มี venv เลย: `python3.12 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`
- ไม่ต้องมี API key / ไม่ต้องเปิด busd / ไม่ต้องเปิด port ใด ๆ (stdio เท่านั้น)
- การรันจะเขียนไฟล์ runtime (gitignored): `central_bus/cto.db`,
  `central_bus/cto-pipelines.json`, `central_bus/content/qa_results/qa-*-cto-*.json`
- D3 eval จะเขียนทับ **ไฟล์ tracked** (evidence + doc) — ถ้าไม่ต้องการให้ worktree สกปรก
  ให้รันในสำเนา/ worktree แล้ว `git checkout --` คืน (§6)

## 3. Install / verify (4 commands)

```bash
cd <repo-root>          # repo หรือ worktree root ของคุณ (ไม่ใช่ path ตายตัว)
source .venv/bin/activate && export PYTHONPATH=.

# 1) unit/integration tests ของ server เอง
python -m pytest tests/test_cto_real.py -q -p no:cacheprovider --no-cov

# 2) D2 harness — ยิง MCP จริง 15 checks
python scripts/verify-runtime-proof.py --cto

# 3) replay เทียบกับ baseline ที่ commit ไว้ — "ดึงจาก git" ไม่ใช่ไฟล์ที่เพิ่งเขียน
git show HEAD:bus/evidence/2026-11-30/d3-cto/eval.json > /tmp/cto-d3-baseline.json
python scripts/d3_cto_eval.py --verify-against /tmp/cto-d3-baseline.json

# 4) fresh D3 eval — 33 เคส expected vs actual (ใช้เวลา ~20–40s)
#    หมายเหตุ: ขั้นนี้เขียนทับ evidence + doc ที่ tracked (ต้อง restore ตาม §6)
python scripts/d3_cto_eval.py
```

> ⚠️ **ลำดับสำคัญ (D4 finding F1, 30 พ.ย. 2569):** ต้อง replay (ข้อ 3) **ก่อน** fresh eval (ข้อ 4)
> ถ้าสลับกัน ข้อ 3 จะเทียบกับไฟล์ที่ข้อ 4 เพิ่งเขียนทับเอง → drift detector ไม่มีทางทำงาน
> baseline ต้องมาจาก `git show HEAD:…` เท่านั้น

| # | Command | Expected | Exit |
|:-:|:--|:--|:--:|
| 1 | pytest | `15 passed` | 0 |
| 2 | D2 harness | `cto: 15/15 checks passed` + `result: PASS` | 0 |
| 3 | replay vs committed baseline | `VERIFY PASSED — 33 cases reproduced` (11 of 12 files compared) | 0 |
| 4 | fresh D3 eval | `cases=33 pass=33 fail=0 skip=0` + `result: PASS` | 0 |

> ตัวเลขต้องตรงตามนี้ ถ้าไม่ตรง **อย่าเดาว่าผ่าน** — ไป §6 แล้วรายงานส่วนต่างพร้อม output

## 4. MCP client (stdio)

`opencode.jsonc` มี server นี้อยู่แล้ว (`mcp.servers.cto`) — ไม่ต้องเพิ่ม:

```jsonc
"cto": {
  "type": "local",
  "command": ["<repo>/.venv/bin/python3", "-m", "axis_mcp.cto.server"],
  "cwd": "<repo>", "disabled": false
}
```

Manual stdio (newline-delimited JSON-RPC; ต้อง `initialize` → `notifications/initialized` → `tools/call`):

```bash
PYTHONPATH=. .venv/bin/python3 - <<'PY'
import json, subprocess
p = subprocess.Popen([".venv/bin/python3", "-m", "axis_mcp.cto.server"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    text=True, bufsize=1)
def send(o):
    p.stdin.write(json.dumps(o, separators=(",", ":")) + "\n"); p.stdin.flush()
send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
      "protocolVersion":"2024-11-05","capabilities":{},
      "clientInfo":{"name":"cto-runbook","version":"1.0"}}})
json.loads(p.stdout.readline())
send({"jsonrpc":"2.0","method":"notifications/initialized"})
send({"jsonrpc":"2.0","id":2,"method":"tools/call",
      "params":{"name":"unified_technical_health","arguments":{}}})
r = json.loads(p.stdout.readline())["result"]
d = json.loads(r["content"][0]["text"])
print(d["status"], d["checks"], d["usage"])
p.stdin.close(); p.wait(timeout=10)
PY
```

ต้องเห็น `healthy {'db': True, 'cache': True, 'modules': True} {...}`

## 5. Reading the output

**`unified_technical_health`**

| Field | Meaning |
|:--|:--|
| `status` | `healthy` เฉพาะเมื่อ db+cache+modules ผ่านทั้งหมด; ไม่ผ่าน = `degraded` |
| `checks` | `{db, cache, modules}` — ค่าที่วัดจริง ไม่ใช่ค่าคงที่ |
| `usage` | จำนวนแถวใน `tool_calls` / `build_artifacts` / `qa_evidence` |
| `database_error` | สาเหตุเมื่อ `db=false` |

**`qa_run_test`** — `status: "ok"` = call ทำงานจบ; **คำตัดสินอยู่ที่ `result`** (`passed|failed|error`)
พร้อม `exit_code` จริง, `evidence_path`, `sha256`, `output_tail`

**`qa_record_evidence`** — บันทึก verdict ที่ผู้เรียกส่งมา (ไม่คิดเอง) + ไฟล์ + sha256

**`architect_pipeline_define/get`** — เก็บที่ `central_bus/cto-pipelines.json` (atomic write)

**`engineering_register_artifact`** — ต้องเป็นไฟล์จริงใน repo; คืน sha256 ที่คำนวณจากไบต์จริง

## 6. Troubleshooting (symptom → cause → action)

| อาการ | สาเหตุ | ทำอะไร |
|:--|:--|:--|
| `FileNotFoundError: '.venv/bin/python3'` | รันจาก worktree ที่ไม่มี `.venv` | `ln -s <main>/.venv .venv` (§2) |
| `mcp connected` แล้วค้าง / `MCP server process exited` หลัง restart | host ไม่ reconnect หลัง kill process | `opencode api post "/api/experimental/mcp/cto/connect?location[directory]=$PWD"` |
| `unknown_suite` + `valid_suites` | suite ไม่อยู่ใน `config/cto-qa-suites.json` | เพิ่มตาม §7 หรือใช้ suite ที่มี |
| `suite_path_missing` | test file ถูกย้าย/ลบ | แก้ path ใน allowlist + เพิ่มเทสต์ |
| `artifact_missing` / `path_out_of_bounds` | path ไม่มีจริง / หลอกออกนอก repo | ใช้ path สัมพัทธ์ใน repo |
| `database: error` | `central_bus/cto.db` เขียนไม่ได้ / lock | ตรวจสิทธิ์ + ว่าไม่มี process ค้าง |
| `cache: stopped` | ถูกเรียกนอกรอบ lifespan (เช่น import ตรง) | ใช้ MCP ปกติ หรือ `cache.start()` ใน harness |
| pytest exit `5` | ไม่มีเทสต์ถูกเก็บ (path ผิด) | ตรวจ path ใน allowlist |
| `--verify-against` ไม่ผ่าน | มีคนแก้ product/harness หลัง run ที่บันทึกไว้ | ถ้าเป็นการแก้ที่ตั้งใจ: รัน eval ใหม่แล้ว commit หลักฐานใหม่; ถ้าไม่ตั้งใจ: หาสาเหตุทันที |

**คืน worktree ให้สะอาดหลัง replay:**

```bash
git status --short
git checkout -- bus/evidence/2026-11-30/d3-cto docs/certification/D3-cto-2026-11-30.md
```

(ห้าม commit ไฟล์ replay ทับหลักฐานที่ผู้ตรวจเซ็นแล้ว เว้นแต่ตั้งใจออก evidence ใหม่)

## 7. Adding a QA suite (ทำอย่างปลอดภัย)

1. เพิ่มใน `config/cto-qa-suites.json`:
   ```json
   "my-suite": {"paths": ["tests/test_my_thing.py"], "timeout_seconds": 240,
                "description": "..."}
   ```
2. path ต้องอยู่ใน repo และมีจริง — เคส **Q10** ของ D3 จะ fail ถ้า path ตาย
3. รัน `python scripts/d3_cto_eval.py` อีกครั้ง (Q1–Q5 ยังต้องผ่าน)
4. ห้ามรับ path จากผู้เรียกที่ runtime — allowlist คือขอบเขตความปลอดภัย

## 8. Non-goals — สิ่งที่ runbook นี้ **ไม่** รับรอง

- `engineering_build_backend/frontend`, `engineering_code_review` **ไม่ implement**
  (คืน `not_implemented`) — ต้องใช้ coding agent แล้ว `engineering_register_artifact`
- **Declared not used (OQ-P4-4 B, 2026-12-15):** `engineering_code_review` is **not used**
  by decision — it stays `not_implemented` on purpose. Structured `review-record` v1
  (`docs/templates/loop/review-record.md`) is the main path for verifier verdicts (SDLC Phase 4.0).
- ไม่รับรอง concurrency/ordering (เคสวิ่งทีละตัว)
- ไม่ใช่ gate อนุมัติ/deploy — เป็นข้อมูล + audit trail เท่านั้น
- D4 นี้รับรองเฉพาะ **CTO MCP** ไม่ครอบ Content/Legal/Product/Departments

## 9. Replay evidence (D4)

| สิ่ง | ที่อยู่ |
|:--|:--|
| D2 (15/15) | `bus/evidence/runtime-proof-20261130T063545Z.json` |
| D3 (33 cases) | `bus/evidence/2026-11-30/d3-cto/{eval.json,eval.log,env.txt,sha256.txt,table.md}` |
| D3 ผู้ตรวจ 3 รอบ | `bus/evidence/2026-11-30/d3-cto/checker-report-final.md` |
| D4 ผลรันของผู้ตรวจ | `bus/evidence/2026-11-30/d4-cto/` — verifier report (รอบ 1 + final) + logs (8 `.log` + `committed-eval.json`) อยู่ใน commit เดียวกับ runbook นี้ |

## 10. Sign-off (ผู้ตรวจ ≠ ผู้ทำ)

| Field | Value |
|:--|:--|
| Verifier | `Reality Checker` subagent — independent session, did not build the MCP |
| Commit ที่ตรวจ | `9806835` (rev2) · branch `cert/cto-d4` |
| คำสั่งที่รัน + exit code | `15 passed` (0) · D2 `15/15` (0) · replay vs `git show HEAD:…` baseline (0) · mutated baseline `A1 PASS→FAIL` (**1**, expected) · fresh D3 `33/33` (0) |
| Environment | Ubuntu 24.04.5 LTS · Python 3.12.3 · worktree `.venv` → repo `.venv` (runbook §2) |
| Verdict | **PASS** — `Reality Checker subagent · 9806835 · 4/4 commands exit 0 · rev2 · PASS` |
| Findings | F1 (replay after overwrite) + F2 (evidence dir missing) + F3 (`cd` fixed path) — ทั้งสามปิดใน rev2 |
| หมายเหตุ | หลังเซ็น แก้เฉพาะ §9/§10 (metadata) — ไม่มีการเปลี่ยนคำสั่งหรือตัวเลขใน §3 |

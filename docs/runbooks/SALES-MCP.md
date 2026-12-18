# Sales MCP — Runbook (D4)

> **ARCHIVED 2026-12-18 — Phase 5 wave 5.4.** Legacy `sales` MCP retired (config block → registry → harnesses/tests → source removed). Historical evidence only — do not run. Current: standalone `sales-new` MCP (`docs/axis-on-opencode/03-mcp-wiring.md`) · sales department = planned, MCP-less per `config/departments.json` (ADR-041).

> **เป้าหมาย:** ให้คน/agent อีกคน reproduce Sales MCP ได้จาก repo และได้ตัวเลขเดิม:
> **pytest 19 passed · D2 16/16 · D3 31/31**
> **สถานะ:** D4 = เอกสารนี้ + ผลรันของผู้ตรวจอิสระ (§10)
> **อ่านคู่กับ:** `docs/certification/D1-sales-mcp.md` · `docs/certification/D3-sales-2026-11-30.md` · `sales/README.md`

## 1. Purpose + scope

Sales MCP (เซลส์) ตอบเรื่อง pipeline จาก **ไฟล์จริง** ตาม contract ใน `sales/`:

| Tool | ทำอะไร | เขียน |
|:--|:--|:--|
| `sales_department_info` | head + specialist 3 คน + ขอบเขต | — |
| `sales_pipeline_summary` | count/value/weighted · by stage/owner/email_status | — |
| `sales_deal_health` | อายุ · next step · risk flags | — |
| `sales_stale_deals` | ดีลเปิดที่ไม่ขยับเกิน N วัน | — |
| `sales_forecast` | weighted open vs target | — |
| `sales_pre_send_check` | deterministic gate (advisory) | — |
| `sales_signals` | signal catalog ที่ Owner ยืนยัน | — |
| `sales_log_activity` | บันทึกกิจกรรม | `activities.jsonl` (append-only) |

**ไม่ทำ:** ส่งอีเมล/ข้อความ · แตะ CRM ภายนอก · อนุมัติราคา/สัญญา · แก้ประวัติ activity

## 2. Prerequisites

- Python 3.12 + repo `.venv` · รันจาก **repo root** · `PYTHONPATH=.`
- **ถ้ารันจาก worktree** ที่ไม่มี `.venv`: `ln -s /data/projects/Lab-solocorp-os2.4/.venv .venv`
- **ไม่ต้องมี service ใด ๆ** — อ่านไฟล์เท่านั้น
- ข้อมูล: `sales/pipeline.json` · `sales/targets.json` · `sales/signals.json` (tracked) · `sales/activities.jsonl` (ไม่บังคับ)
- `SOLOCORP_SALES_NOW` เป็น **test knob** ของ harness — **ห้ามตั้งใน production**

## 3. Install / verify (4 commands)

```bash
cd <repo-root>
source .venv/bin/activate && export PYTHONPATH=.

# 1) unit tests
python -m pytest tests/test_sales_mcp.py -q -p no:cacheprovider --no-cov

# 2) D2 harness — temp sales dir + pinned clock
python scripts/verify-sales.py

# 3) replay เทียบ baseline ที่ commit ไว้ — ดึงจาก git ก่อน
git show HEAD:bus/evidence/2026-11-30/d3-sales/eval.json > /tmp/sales-d3-baseline.json
python scripts/d3_sales_eval.py --verify-against /tmp/sales-d3-baseline.json

# 4) fresh D3 — 31 เคส (เขียนทับ evidence + doc ที่ tracked → restore §6)
python scripts/d3_sales_eval.py
```

| # | Command | Expected | Exit |
|:-:|:--|:--|:--:|
| 1 | pytest | `19 passed` | 0 |
| 2 | D2 harness | `16/16 checks passed` + `result: PASS` | 0 |
| 3 | replay vs committed baseline | `VERIFY PASSED — 31 cases reproduced` (7 files; harness excluded) | 0 |
| 4 | fresh D3 | `cases=31 pass=31 fail=0` + `result:   PASS` (ช่องว่างตามจริง) | 0 |

> ⚠️ **ลำดับสำคัญ:** replay (ข้อ 3) **ก่อน** fresh eval (ข้อ 4) — มิฉะนั้นจะเทียบกับไฟล์ที่เพิ่งเขียนทับเอง
> baseline ต้องมาจาก `git show HEAD:…` เท่านั้น
> หมายเหตุ: ข้อ 2 และ 4 เขียนทับ evidence ที่ tracked — §6 คืนให้ก่อน commit

## 4. MCP client (stdio)

wiring แล้วใน `opencode.jsonc` (PR #93) — fragment อ้างอิงสำหรับ client อื่น:

```jsonc
"sales": {
  "type": "local",
  "command": ["<repo>/.venv/bin/python3", "-m", "axis_mcp.departments.sales_mcp"],
  "cwd": "<repo>",
  "disabled": false
}
```

Manual stdio:

```bash
PYTHONPATH=. .venv/bin/python3 - <<'PY'
import json, subprocess
p = subprocess.Popen([".venv/bin/python3", "-m", "axis_mcp.departments.sales_mcp"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    text=True, bufsize=1)
def send(o):
    p.stdin.write(json.dumps(o, separators=(",", ":")) + "\n"); p.stdin.flush()
send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
      "protocolVersion":"2024-11-05","capabilities":{},
      "clientInfo":{"name":"sales-runbook","version":"1.0"}}})
json.loads(p.stdout.readline())
send({"jsonrpc":"2.0","method":"notifications/initialized"})
send({"jsonrpc":"2.0","id":2,"method":"tools/call",
      "params":{"name":"sales_pipeline_summary","arguments":{}}})
r = json.loads(p.stdout.readline())["result"]
payload = json.loads(r["content"][0]["text"])
print(payload.get("status"), payload.get("deals"), payload.get("error"))
p.stdin.close(); p.wait(timeout=10)
PY
```

ต้องได้ `ok 0 None` บน pipeline ว่าง (หรือ `error missing_data` ถ้าไม่มีไฟล์ — ถูกต้อง)

## 5. Reading the output

| `error` | ความหมาย | ทำอะไร |
|:--|:--|:--|
| `missing_data` | ไฟล์ใน contract ไม่มี | สร้าง/ตรวจ `sales/pipeline.json` |
| `invalid_data` | ไฟล์เสีย/รูปผิด | `python -m json.tool sales/pipeline.json` |
| `invalid_stage` | stage นอกลิสต์ | lead/qualified/proposal/negotiation/won/lost |
| `duplicate_deal_id` | id ซ้ำ | แก้ id |
| `invalid_amount` | amount ติดลบ | แก้จำนวน |
| `invalid_email_status` | สถานะอีเมลผิด | verified/risky/guess/invalid/unknown |
| `deal_not_found` | ไม่มีดีลนั้น | ตรวจ id |
| `invalid_kind` / `missing_note` / `note_too_long` | กิจกรรมผิดรูปแบบ | note 1–500 ตัวอักษร |

`sales_pre_send_check` — **เมื่อสำเร็จ** คืน `ok` + `issues[]` + `checks[]` + **`send:false` เสมอ**
· **เมื่อไม่พบดีล** คืน `status:error` + `error:deal_not_found` โดย **ไม่มี** `ok/issues/send`
→ client ต้องเช็ก `status` ก่อนอ่าน field ตัดสินใจ (อย่าอ่าน `payload["send"]` ตรง ๆ)
· `status:"ok"` = call ทำงานจบ · `ok` = **ผลของ gate** (true=ผ่าน) — คนละความหมายกัน
issues ที่พบบ่อย: `email_verified` · `merge_tags_filled` · `no_banned_phrases` · `links_bounded` · `opt_out_present`
· `checks[].detail` เป็นเหตุผลของกฎนั้น อ่านร่วมกับ `ok` (ข้อความอาจเป็นเชิงลบแม้กฎผ่าน)

## 6. Troubleshooting (symptom → cause → action)

| อาการ | สาเหตุ | ทำอะไร |
|:--|:--|:--|
| `missing_data` ทั้งที่ไฟล์อยู่ | ชี้ `SOLOCORP_SALES_DIR` ผิด | ใช้ repo root หรือตรวจ env |
| stale ไม่ขึ้นทั้งที่ควร | ดีลปิด (won/lost) ถูกตัดโดยออกแบบ | ดูเฉพาะ open stages |
| stale ไม่ลดหลัง log | log ผิดดีล | ตรวจ `deal_id` |
| pre-send ผ่านแต่ไม่ควร | ตรวจ `issues` ไม่ครบ | อ่าน `checks[]` ทุกตัว |
| D3 ตัวเลขเปลี่ยนข้ามวัน | ปกติไม่เกิด (pin clock) — ถ้าเกิด env หลุด | ตรวจ `SOLOCORP_SALES_NOW` ใน harness |
| `No such file or directory` ตอน source | worktree ไม่มี `.venv` | symlink (§2) |

**คืน worktree หลัง replay:**

```bash
git status --short
git checkout -- bus/evidence/2026-11-30/d2-sales bus/evidence/2026-11-30/d3-sales docs/certification/D3-sales-2026-11-30.md
```

## 7. Adding data (ทำอย่างปลอดภัย)

1. **ดีล:** เพิ่มใน `sales/pipeline.json` (stage/amount/owner/next_step/email_status) — id ห้ามซ้ำ
2. **เป้า:** `sales/targets.json` → `monthly_target_usd` (Owner)
3. **สัญญาณ:** `sales/signals.json` — Owner/CMO ตั้ง `confirmed: true` เฉพาะที่ใช้จริง
4. **กิจกรรม:** ใช้ `sales_log_activity` (append-only) — ห้ามแก้ไฟล์ตรง
5. รัน `pytest tests/test_sales_mcp.py` + `scripts/verify-sales.py`

## 8. Non-goals — สิ่งที่ runbook นี้ **ไม่** รับรอง

- **ไม่มีการส่งอีเมล/ข้อความ** — pre-send gate เป็น advisory
- ไม่แตะ CRM ภายนอก ไม่เก็บ credential
- ไม่อนุมัติราคา/ส่วนลด/สัญญา (CFO/Legal)
- concurrency ไม่ได้ทดสอบ
- Sales **wiring แล้ว** (registry + opencode, PR #93) — D4 รับรองการรัน/ตรวจ

## 9. Replay evidence

| สิ่ง | ที่อยู่ |
|:--|:--|
| D2 (16/16) | `bus/evidence/2026-11-30/d2-sales/` |
| D3 (31 cases) | `bus/evidence/2026-11-30/d3-sales/{eval.json,eval.log,sha256.txt,table.md}` |
| D3 ผู้ตรวจ 2 รอบ | `bus/evidence/2026-11-30/d3-sales/checker-report.md` |
| D4 ผลรันของผู้ตรวจ | `bus/evidence/2026-11-30/d4-sales/` — ผู้ตรวจสร้างตอนรัน; มาพร้อม commit ที่เซ็น ไม่ใช่ commit ของ runbook |

## 10. Sign-off (ผู้ตรวจ ≠ ผู้ทำ)

| Field | Value |
|:--|:--|
| Verifier | `Reality Checker` subagent — independent session, 2 rounds |
| Commit ที่ตรวจ | `95c4daf` (runbook rev2) |
| คำสั่งที่รัน + exit code | pytest `19 passed` (0) · D2 `16/16` (0) · replay vs `git show HEAD` baseline `VERIFY PASSED 31` (0) · fresh D3 `31/31` (0) |
| §4 snippet | `ok 0 None` (pipeline ว่าง) — ไม่มี traceback |
| §8 check | `D-missing` → `deal_not_found` (ไม่มี decision fields) · hash 3 ไฟล์ไม่เปลี่ยน |
| Restore | §6 → `git status` ว่าง |
| Findings | รอบ 1 PASS + F1 (§5 สัญญา field ที่ไม่มีบน error path) + F3/F4/F6 (เอกสาร) · รอบ 2 ปิดครบ + ยืนยัน 4/4 |
| Post-sign | เพิ่ม 1 ประโยค: `status:"ok"` = call จบ · `ok` = ผล gate (residual จากผู้ตรวจ) — ไม่กระทบคำสั่ง/ตัวเลข |
| Verdict | `Reality Checker subagent · 95c4daf · 4/4 commands exit 0 · PASS` |

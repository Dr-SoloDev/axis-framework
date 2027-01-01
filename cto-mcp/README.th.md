# cto-workflow-mcp — เซิร์ฟเวอร์ MCP สำหรับ workflow ของ CTO (standalone)

[English](README.md) · **ไทย** · [中文](README.zh.md)

> โครงสร้าง > โมเดล · **ไม่มีหลักฐาน ไม่ deploy** · fail-closed

MCP server (stdio) ขนาดเล็ก ที่มอบ workflow ของ CTO ให้กับ agent ด้านโค้ด/เทคนิคใดก็ได้:
สัญญา handoff → การยืนยัน → หลักฐาน → gate ไม่มีการเรียก LLM, ไม่มีเครือข่าย,
ไม่มี telemetry ใช้ dependency เดียว (`mcp`) + Python stdlib

**สถานะ:** โครง P1 (ออกแบบ D1: `docs/plans/CTO-MCP-STANDALONE-v0.1.md` ใน source repo)

## เริ่มต้นอย่างรวดเร็ว

```bash
# 1) config (จำเป็น — ไม่มีค่าเริ่มต้นเงียบ)
cp cto.config.example.json cto.config.json   # แก้ suites / gates ให้ตรงกับ repo ของคุณ
export CTO_MCP_CONFIG=$PWD/cto.config.json

# 2) รัน (stdio)
python -m cto_mcp.server
```

ตัวอย่างรายการ MCP client:

```json
{
  "mcpServers": {
    "cto-mcp": {
      "command": "python",
      "args": ["-m", "cto_mcp.server"],
      "env": {"CTO_MCP_CONFIG": "/path/to/cto.config.json"}
    }
  }
}
```

## Tools

| Tool | หน้าที่ |
|:--|:--|
| `handoff_validate(handoff)` | ตรวจสัญญา handoff (ฟิลด์บังคับ, acceptance criteria, deadline, priority) — ไม่เขียน state ถ้าไม่ผ่าน |
| `handoff_confirm(handoff_id, status, by, note?)` | `acknowledged` \| `need_clarify` \| `rejected` — เฉพาะ handoff ที่ validated แล้ว |
| `handoff_get(task_id)` | ไทม์ไลน์จาก ledger ของ handoff/task |
| `evidence_record(task_id, status, suite_id?, note?, artifact_paths?)` | บันทึกหลักฐาน; hash artifact; ไฟล์ evidence เป็น content-addressed |
| `artifact_register(path, project_id?)` | hash + index ไฟล์จริงที่อยู่ใน root |
| `test_run(suite_id, project_id?, task_id?)` | รัน pytest suite จาก allowlist (exit code จริง + evidence) |
| `gate_check(task_id)` | ประเมินกฎจาก ledger + hash ของ evidence → `PASS` \| `BLOCKED` |
| `cto_playbook(kind)` | คืนข้อความ playbook (`cto_soul`, `routing_matrix`, `checklist_review`, `checklist_release`, `team/<slug>`) |
| `cto_health()` | สุขภาพที่วัดจริง: config, storage เขียนได้, ledger chain, suites |

## Workflow

```
handoff_validate ──ok──▶ handoff_confirm(acknowledged) ──▶ evidence_record / test_run / artifact_register
        │ no (violations)                                   │
        └─▶ violations only (no state)                      ▼
                                                     gate_check ── PASS ─▶ done
                                                          └─ BLOCKED ─▶ fix → new evidence → gate_check again
```

- `BLOCKED` เป็นสถานะสุดท้ายจนกว่าจะมี evidence ใหม่ — **ไม่มี tool override**
- ทุกการเรียก tool จะเพิ่ม 1 แถว `tool_call` ลง `<storage>/ledger.jsonl`
  (hash-chained: `prev` = sha ของแถวก่อน; `sha` = sha ของแถวนั้น)

## ความปลอดภัย

- **Path confinement** — ทุก path ต้อง resolve อยู่ใน `root` (ปฏิเสธ `..`, absolute, symlink escape)
- **Suite allowlist** — `test_run` รับเฉพาะ suite id จาก config; ไม่รับ path อิสระ
- **No shell** — subprocess แบบ argv, มี timeout, จำกัด output
- **Fail-closed** — config เสีย/หาย, suite ไม่รู้จัก, status ไม่ถูกต้อง, ไฟล์หาย → error ชัดเจน ไม่ใช่ "ผ่าน"
- **No network / no LLM / no telemetry** ในตัว server

## โครงสร้าง

```
cto_mcp/
  config.py      # ตัวโหลด cto.config.json (fail-closed)
  paths.py       # path confinement
  ledger.py      # append-only hash-chained JSONL
  context.py     # Ctx = config + storage + ledger
  recorder.py    # 1 แถว tool_call ต่อการเรียก
  tools/         # handoff.py · evidence.py · testrunner.py · gate.py · playbook.py
  prompts/       # 5-layer SOUL, routing matrix, checklists, 8 team roles (generic)
  server.py      # MCPServer (9 tools)
```

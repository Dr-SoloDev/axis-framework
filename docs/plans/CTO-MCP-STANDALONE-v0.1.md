# CTO-MCP (Standalone) — D1 Design Note v0.1

| Field | Value |
|:--|:--|
| **วันที่** | 2026-12-23 |
| **สถานะ** | **D1 Proposal** — Owner สั่งให้ทำ D1 (2026-12-23, ผ่าน CEO) · ยังไม่เริ่ม implement |
| **เสนอโดย** | CEO (เทอโบ) — สังเคราะห์จาก CTO analysis 2026-12-23 (cto.db · axis_mcp/cto/** · profiles/cto/**) |
| **ผู้ตัดสินใจ** | Owner (L5) |
| **เป้าหมายผลิตภัณฑ์** | standalone MCP server + playbook kit: ยก "CTO system" (persona + workflow + gates + evidence) ออกจาก SoloCorp ให้คนอื่นใช้ได้ |
| **หลักการ** | "โครงสร้าง > โมเดล" · "No evidence, no deploy" · fail-closed · ใช้ resource น้อยที่สุด |

---

## 1. ทำไม (Problem & Opportunity)

**ปัญหา**: ผู้ใช้ coding/tech agent ทั่วไปทำงานแบบ "โมเดลเปลือย" — ไม่มี process, no gate, no evidence, verdict ไม่สม่ำเสมอ, override ได้, ไม่มีการแยก maker ≠ checker

**สิ่งที่เรามีและพิสูจน์แล้วใน SoloCorp (foundation ของ produk นี้)**
- 5-layer SOUL (CTO) — priority ranking (Security > Compliance > Quality > Speed), pushback criteria, veto, scope boundaries
- Routing matrix — owner-per-domain, allow/deny matrix, handoff chain, escalation L1–L5, veto path, budget gate
- Handoff contract (SOP-03) — `acceptance_criteria` + deadline + priority + confirmation (`acknowledged / need_clarify / rejected`)
- Evidence discipline — exit code + sha256 + append-only
- CTO MCP server — 12 tools (architect/engineering/qa/unified) + `tool_calls` ledger (sqlite)

**ข้อเท็จจริงจากข้อมูล 2026-12-23 (ต้องยอมรับก่อนออกแบบ)**
- tool_calls **355** ใน 23 วัน · **350 (98.6%)** อยู่ที่วัน certify (30 พ.ย.) · หลัง certify **5 calls** (เป็น `unified_*` health/pipeline status ทั้งหมด)
- 10/12 tools ไม่มี call หลัง certify · 8 team specialists **0 งาน** · codegen sandbox **0 calls**
- คุณค่าจริงของ CTO ในงานประจำวันคือ **ตัวละคร agent** (reviewer/checker: verdict + conditions) ไม่ใช่ tool surface
- ดังนั้น produk นี้ต้องเริ่มจาก **ส่วนที่พิสูจน์แล้ว** (persona + handoff + evidence + gate + allowlist test) ไม่ใช่ทั้ง 12 tools

---

## 2. เป้าหมาย produk (วัดได้)

| Code | เป้าหมาย | ตัววัด |
|:--|:--|:--|
| G1 | ระบบ workflow ชัดเจน | state machine §5 + payload schema มี test ครบ |
| G2 | น่าเชื่อถือ | ทุก verdict อ้าง evidence (sha256, exit code) · ledger ตรวจสอบย้อนหลังได้ (hash chain) |
| G3 | ปลอดภัย | path confinement · suite allowlist · ไม่มี shell=True · ไม่มี network/LLM ใน server · secret ไม่เข้า ledger |
| G4 | ประหยัด | dep เดียว (`mcp`) + stdlib · 1 process stdio · storage เป็นไฟล์ JSONL เล็ก |
| G5 | ผู้อื่นใช้ได้จริง | quickstart 3 คำสั่ง + D4-style runbook คนอื่นรันตามได้ |
| G6 | ดีกว่า bare model | 20-task A/B: defect catch rate ↑ / false-pass ↓ / verdict consistency ↑ (report ตัวเลขจริง) |

---

## 3. ขอบเขต

**In scope (v0.1 MVP)**
1. MCP server (stdio) — 8 tools + playbook resources
2. Workflow contract: handoff validate → confirm → evidence → gate → report
3. Playbook kit: generic 5-layer CTO persona template · routing-matrix template · 8 team-role prompts · review/gate checklists (ไม่มีชื่อ/ภาษา/นโยบายเฉพาะ SoloCorp)
4. Config-driven: root, suites allowlist, gate rules, storage path (ไม่มี hardcode path)
5. Append-only ledger (hash chain) + evidence files (content-addressed)
6. Benchmark harness (20 tasks) + D2/D3 evidence

**Out of scope (v0.1) — และเหตุผล**
| ตัดออก | เหตุผล |
|:--|:--|
| `engineering_build_*` LLM codegen sandbox | 0 calls หลังทำเสร็จ · ต้อง LLM/credential — ขัด "resource น้อย/standalone" |
| `architect_route` | hardcode `["engineering","qa"]` — ไม่มี signal |
| Central Bus / busd / dispatch / SOP เฉพาะองค์กร | ผูก SoloCorp — ใช้ handoff JSON + ledger แทน |
| Deploy / CI integration | อยู่นอก MCP server — เป็น integration ภายหลัง |
| CFO Allocation Code / policy เฉพาะองค์กร | กลายเป็น config (optional rule) |

---

## 4. สถาปัตยกรรม

```
cto-mcp/                          # git repo ใหม่ (standalone)
├── pyproject.toml                # name "cto-mcp" · deps: mcp>=2.4 (เดียว)
├── cto_mcp/
│   ├── __init__.py
│   ├── server.py                 # MCPServer("cto") → tools + resources
│   ├── config.py                 # load cto.config.json · fail-closed ถ้าไฟล์เสีย
│   ├── paths.py                  # path confinement (realpath ต้องอยู่ใน root)
│   ├── ledger.py                 # append-only JSONL + hash chain (prev_sha)
│   ├── recorder.py               # recorded() — ทุก tool call เข้า ledger 1 แถว
│   ├── tools/
│   │   ├── handoff.py            # handoff_validate · handoff_confirm · handoff_get
│   │   ├── evidence.py           # evidence_record · artifact_register
│   │   ├── testrunner.py         # test_run (pytest allowlist · timeout · exit code)
│   │   ├── gate.py               # gate_check
│   │   └── playbook.py           # cto_playbook · cto_health
│   └── prompts/
│       ├── cto_soul.template.md  # 5-layer SOUL (generic)
│       ├── routing_matrix.template.md
│       ├── team/*.md             # 8 roles (generic)
│       └── checklists/*.md       # review · release-gate
├── cto.config.example.json
├── tests/                        # unit + integration (D2/D3)
├── evals/                        # 20-task benchmark harness
└── docs/                         # README · QUICKSTART · SECURITY · WORKFLOW · CERTIFICATION
```

**Data flow (สรุป)**: 1 process stdio · ไม่มี port · ไม่มี network · ไม่เรียก LLM · storage default `<root>/.cto-mcp/` (git-ignored)

```
<root>/
├── cto.config.json
└── .cto-mcp/
    ├── ledger.jsonl            # append-only (hash chain)
    └── evidence/<sha256>.json  # content-addressed payload
```

---

## 5. Workflow spec (state machine)

```
DRAFT ──handoff_validate──▶ VALIDATED ──handoff_confirm(acknowledged)──▶ ACKNOWLEDGED
  ▲                             │                                             │
  │                             └─(violations)──▶ REJECTED                    ▼
  └──────────── (revise)                                         IN_PROGRESS
                                     handoff_confirm(need_clarify)      │ evidence_record / test_run / artifact_register
                                              │                          ▼
                                              ▼                       EVIDENCED
                                           DRAFT                          │ gate_check
                                                                          ▼
                                                        ┌──────────── PASS ──▶ REPORTED
                                                        └──────────── BLOCKED ─▶ (fixed → EVIDENCED ใหม่ · ห้าม override)
```

**Rules (บังคับ)**
- **R1 Intake** — handoff ต้องมี: `id` · `from` · `to` · `title` · `acceptance_criteria[]` (≥1 ข้อ วัดได้) · `deadline` (ISO 8601) · `priority ∈ {P0,P1,P2,P3}` · `context` — ขาดข้อใด = invalid
- **R2 Validate** — `handoff_validate` คืน `{ok:false, violations:[…]}` **ไม่เขียน state** ถ้าไม่ผ่าน
- **R3 Confirm** — `handoff_confirm` รับเฉพาะ 3 สถานะ: `acknowledged` · `need_clarify` · `rejected` · record ลง ledger ทันที
- **R4 Evidence** — `evidence_record` ต้องมี `task_id` + `status ∈ {passed, failed, skipped, error}` · ไฟล์ต้องมีจริง + hash ได้ · ไม่มี "pass เพราะไม่มีข้อมูล"
- **R5 Gate** — `gate_check` ตัดสินจาก config rules (default: มี evidence ≥1 · ไม่มี `failed` · ทุก evidence hash ตรงไฟล์ · ไม่มี veto ค้าง) → `{verdict: "PASS"|"BLOCKED", checks[]}` fail-closed
- **R6 Veto** — `BLOCKED` เป็น terminal จนกว่าจะมี evidence ใหม่ · **ไม่มี tool override** ให้ (ออกแบบให้ override ไม่ได้)
- **R7 Report** — `handoff_get(task_id)` คืน timeline ทั้งหมดจาก ledger; ledger แก้ไม่ได้ (hash chain ตรวจได้)

---

## 6. Tools (8 tools · 1 resource namespace)

| # | Tool | Input | Output (ย่อ) | Fail-closed rule |
|:-:|:--|:--|:--|:--|
| 1 | `handoff_validate` | handoff object | `{ok, violations[], normalized?}` | ขาด required = `ok:false` ไม่เขียน |
| 2 | `handoff_confirm` | id, `status ∈ 3`, by, note | `{confirmation_id, recorded_at}` | status นอก enum = error · id ไม่มี = error |
| 3 | `handoff_get` | task_id | ledger timeline | ไม่มี task = empty list + `found:false` |
| 4 | `evidence_record` | task_id, suite?, status, note, artifact_paths[]? | `{evidence_id, sha256, path}` | status นอก enum = error · path นอก root = error |
| 5 | `artifact_register` | path, project_id? | `{artifact_id, sha256}` | ไม่มีไฟล์ = error · นอก root = error |
| 6 | `test_run` | suite_id, project_id?, task_id? | `{exit_code, result: passed|failed, evidence}` | suite ไม่อยู่ allowlist = error (ไม่รับ path อิสระ) · timeout = error |
| 7 | `gate_check` | task_id | `{verdict: PASS|BLOCKED, checks[]}` | rule ใดประเมินไม่ได้ = BLOCKED |
| 8 | `cto_health` | — | `{status, config_ok, storage_writable, suites[], last_row}` | วัดจริง · ถ้าไม่ผ่าน = degraded + reasons |

**Resource**: `cto://playbook/{kind}` — `cto_soul` · `routing_matrix` · `team/{slug}` · `checklist/review` · `checklist/release` (อ่าน static มี versioned)
**`cto_playbook(kind)` tool** (ทางเข้าเดียวกับ resource) — ส่งข้อความ playbook กลับให้ agent ใช้เป็น prompt

**ออกแบบและข้อจำกัด (honest)**
- server ไม่ตัดสิน "คุณภาพโค้ด" เอง — verdict มาจาก caller evidence + gate rules
- `evidence_record` บันทึกตามที่ผู้เรียกบอก (ตรวจไม่ได้ว่าจริง) — ความน่าเชื่อถือมาจาก `test_run` (exit จริง) + hash + maker≠checker (คนละ process/session)
- ไม่มี network · ไม่มี LLM · ไม่มี telemetry

---

## 7. Config (`cto.config.json`) — draft schema

```json
{
  "schema": "cto-mcp.config/1",
  "root": ".",
  "storage": ".cto-mcp",
  "safety": {
    "max_output_chars": 4000,
    "timeout_seconds": 300,
    "deny_outside_root": true
  },
  "test_run": {
    "runner": ["python", "-m", "pytest"],
    "suites": {
      "smoke":       {"paths": ["tests/smoke"], "timeout_seconds": 180},
      "config-lint": {"paths": ["tests/lint"],  "timeout_seconds": 240}
    }
  },
  "gates": {
    "default": {
      "require_evidence": true,
      "min_evidence": 1,
      "forbid_failed": true,
      "require_hash_match": true
    }
  },
  "veto": { "blocking_statuses": ["failed", "blocked"] }
}
```
- config หาย/พิการ → **error ชัดเจน** (ไม่ใช่ default เงียบ) · suite path ต้องอยู่ใต้ root

---

## 8. ความปลอดภัย & ความน่าเชื่อถือ (บังคับ)

1. **Path confinement** — ทุก path ที่รับ: `Path.resolve()` ต้องอยู่ใต้ `root` (กัน `..`, absolute, symlink escape)
2. **Allowlist only** — `test_run` รับ suite id → path จาก config เท่านั้น (ไม่มี free-form path)
3. **No shell** — subprocess ใช้ argv list, `shell=False`, timeout, capture; ไม่ `eval/exec`
4. **No secret in ledger** — recorder เก็บ summary จำกัดความยาว, ไม่เก็บ env; pattern ปิด (key/token) → redact
5. **Append-only + tamper-evident** — `ledger.jsonl`: แต่ละแถวมี `prev_sha` ของแถวก่อน → ตรวจ chain ได้ (`ledger_verify` ใน health/gate)
6. **Fail-closed** — error ทุกกรณี = error ชัดเจน, ไม่มี "pass เพราะไม่มีข้อมูล"
7. **No network / no LLM / no telemetry** — server stateless ต่ออินเทอร์เน็ต
8. **No override tool** — veto ผ่านไม่ได้โดย design
9. **Determinism** — output ไม่มี timestamp ในสัญญา ที่ต้อง deterministic (มี ts ใน ledger ได้ — เป็น log)

---

## 9. ใช้ resource น้อยที่สุด (ตัวเลข)

| รายการ | ค่าเป้าหมาย |
|:--|:--|
| dependency | `mcp` เท่านั้น (+ stdlib: json/sqlite/hashlib/subprocess/pathlib) |
| process | 1 (stdio) · no port · no daemon |
| storage | ไฟล์ JSONL + evidence · โตตามการใช้งานจริง |
| tool count | 8 (+1 resource) — ไม่เพิ่มถ้า benchmark ไม่ใช้ |
| LOC เป้าหมาย | server+tools ≤ ~800 บรรทัด (ของเดิม cto module 1,641) |
| startup | < 1s · วัดด้วย `cto_health` |

---

## 10. Benchmark & certification (ต้องมีก่อนเปิดใช้กับคนอื่น)

**A/B 20 งาน** — `bare model` vs `CTO workflow (playbook + handoff + evidence + gate)` บนงานเดียวกัน:
| Metric | วิธีวัด |
|:--|:--|
| Defect catch rate | seeded issues ต่อ task — จับได้กี่ % |
| False-pass rate | งานมี defect แต่ verdict PASS — กี่ % |
| Verdict consistency | รันซ้ำ 2 ครั้ง — verdict ตรงกันกี่ % |
| Evidence completeness | % ของ verdict ที่มี sha256 + exit code |

**Certification ladder (rules/06-certification)**
- **D1** = เอกสารนี้ (ผ่าน Owner/CEO review)
- **D2** = server รันจริง 8 tools ผ่าน stdio + output/exit code (≤150 บรรทัด core? ปรับตาม produk — ใช้หลัก "รันจริงได้")
- **D3** = ≥20-task eval table (expected vs actual + root cause) + benchmark result
- **D4** = คนอื่น (fresh agent/มนุษย์) รันตาม runbook ได้ผลเหมือนเดิม + sign-off
- **ผู้ทำ ≠ ผู้ตรวจ** ทุกด่าน

---

## 11. เฟส & ประมาณการ

| Phase | ทำอะไร | ผลลัพธ์ |
|:--|:--|:--|
| **P0 (D1)** | เอกสารนี้ + Owner review | ✅ current |
| **P1 (D2)** | scaffold repo · config · ledger · 8 tools (ยก pattern จาก `qa_module` allowlist + recorder + path checks) · tests | server รันได้ + exit code |
| **P2** | playbook kit (generic persona/routing/team/checklists) + docs (README/QUICKSTART/SECURITY) | ผู้อื่นใช้ได้ |
| **P3 (D3)** | 20-task benchmark + D3 table + fix | ตัวเลข A/B |
| **P4 (D4) + publish** | fresh agent runbook replay · v0.1.0 | publish (Owner เคาะ) |
| Effort ประมาณ | ~3–5 focused days | — |

*(ไม่แตะ runtime/config ของ SoloCorp ระหว่าง baseline window — build ใน repo/worktree แยก)*

---

## 12. Open-core boundary (ตาม ADR-030 / ADR-043 pattern)

| เปิด (MIT repo) | เก็บส่วนตัว (SoloCorp) |
|:--|:--|
| tools, config schema, ledger | นโยบายภายใน (CFO code, SOP เฉพาะ) |
| playbook templates (generic) | เอกสาร ADR/STATUS ของเรา |
| benchmark harness + 20 tasks | ข้อมูลจริง/evidence ขององค์กร |

---

## 13. ความเสี่ยง & มาตรการ

| ความเสี่ยง | มาตรการ |
|:--|:--|
| ยังไม่มีตัวเลขพิสูจน์ว่า "ดีกว่า bare model" | P3 benchmark ก่อน publish · ถ้าไม่ดี → แก้ playbook/gate ก่อน |
| tool surface บวมเหมือนของเดิม | MVP 8 tools · benchmark-driven cut (ถ้า tool ไม่ถูกใช้ = ตัด) |
| คนใช้โกง ledger/evidence | hash chain + test_run exit จริง + maker≠checker · ไม่อ้าง "กันโกง 100%" |
| persona ภาษาอังกฤษ/ไทยปน | template อังกฤษ default + Thai variant (Owner เคาะ) |
| ผูก path/ชื่อกับ SoloCorp | review checklist: grep หา "central_bus\|solocorp\|SoloCorp" ใน repo ต้อง 0 hit |
| รัน test ใช้ CPU มาก | timeout + allowlist + max output |

---

## 14. คำถามที่รอ Owner — ✅ ตอบครบแล้ว (Owner 2026-12-23)

1. ชื่อ repo: **`cto-workflow-mcp`** (Owner เลือก 2026-12-23 จาก 3 ตัวเลือก + สำรอง)
2. License: **MIT** (ยืนยัน; ไฟล์ `LICENSE` = `Copyright (c) 2026 SoloCorp Organization (Dr-SoloDev)`)
3. เผยแพร่: **private ก่อน** → เปิด public เมื่อพร้อม
4. ภาษา: **English (primary) + ไทย + 中文** — language switcher 3 ทางบน README หน้าแรก (`README.md` / `README.th.md` / `README.zh.md`)

---

## 15. D1 Acceptance Criteria (เช็กลิสต์)

- [x] เป้าหมายคุณภาพผลิตภัณฑ์ วัดได้ (G1–G6 §2)
- [x] Scope in/out ชัด (§3)
- [x] สถาปัตยกรรม + repo layout (§4)
- [x] Workflow state machine + rules (§5)
- [x] Tool contracts + fail-closed rules (§6)
- [x] Config schema (§7)
- [x] Security requirements (§8)
- [x] Resource targets (§9)
- [x] Benchmark + certification plan (§10)
- [x] Phases + effort (§11)
- [x] Open-core boundary (§12)
- [x] Risks (§13)
- [ ] Owner review/approve → เริ่ม P1

---

*D1 · CEO (เทอโบ) · 2026-12-23 · ที่มา: CTO analysis 2026-12-23 (cto.db 355 calls · 12 tools · profiles/cto 5-layer SOUL · SOP-03 handoff · ADR-030/043)*

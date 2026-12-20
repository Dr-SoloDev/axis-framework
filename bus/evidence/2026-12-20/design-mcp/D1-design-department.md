# D1 — Design Department MCP (`axis_mcp.departments.design_mcp`)

> **Status:** D1 — scope + boundary (no implementation claim beyond the Phase 1 skeleton)
> **Maker:** CEO delegation → Architect subagent · **Checker:** independent agent / Owner (≠ maker)
> **Date:** 2026-12-20 · **Branch:** `feat/design-mcp` (worktree `/tmp/opencode/design-mcp`, base `origin/main` @ `a1a9d19`)
> **อ่านคู่กับ:** `profiles/08-design/SOUL.md` · `profiles/09-ui-designer/SOUL.md` · ADR-041 · ADR-042 · `rules/06-certification.md`
> **Owner approval (L5, 2026-12-20):** 1 แผนก "Design" (UX + UI ใน MCP เดียว) · Head = ครีเอท · `09-ui-designer` เป็น function profile · แยกจาก CTO

## 1. งานคืออะไร

Design MCP = แผนกออกแบบ (L2) ที่ทำงาน **design-only**: รับบรีฟ → วาง UX flow / IA → กำหนด
design-system tokens → เขียน screen spec → ตรวจ WCAG 2.2 AA → critique → ทำ handoff manifest ส่งต่อ CTO/Engineering

**ผลลัพธ์ที่วัดได้ (Phase 1):** MCP skeleton 8 tools + tests ที่พิสูจน์ว่า
(ก) artifact ถูกเขียนใต้ `central_bus/design/` เท่านั้น
(ข) ทุก output มี `review_required: true`
(ค) ไม่มี tool ที่เขียนโค้ด / deploy / publish / approve / เรียก LLM / แตะ credentials

**ไม่ใช่:** นักเขียนโค้ด · ผู้ deploy · ผู้ publish · ผู้อนุมัติ · ผู้เรียก LLM · ผู้ถือ credential · ผู้รัน runtime/evaluator

## 2. ทำไมต้อง agent + MCP (ไม่ใช่ script ธรรมดา)

- งานออกแบบต้อง **ตีความบรีฟ** แล้วผลิตชิ้นงานหลายชนิดที่ต่อเนื่องและอ้างอิงกันด้วย artifact id + sha256
  (brief → flow → tokens → screen → review → handoff) — script ธรรมดาไม่ตัดสินใจแทนได้
- ต้องมี **identity + ขอบเขต** (Head ครีเอท, function 09-ui-designer) และ **แยกจาก CTO** ตาม Owner สั่ง —
  MCP = ขอบเขตแผนกตาม ADR-041 (1 MCP = 1 แผนก)
- ต้อง **ปฏิเสธ** สิ่งนอกขอบเขตแบบ fail-closed: missing field, missing evidence, missing artifact,
  wrong-type reference, path escape — เป็น policy ไม่ใช่แค่การเขียนไฟล์
- ต้องแยก **Control / Data** (ADR-002): artifact อยู่บน Data layer (`central_bus/design/`) — Head เห็นแค่ manifest

## 3. ใช้ agent ตัวไหน + เครื่องมือ

| ส่วน | รายละเอียด |
|:--|:--|
| Head (L2) | ครีเอท (Kreet) — `profiles/08-design/SOUL.md` |
| Function profile | `09-ui-designer` (ยูไอดี) — `profiles/09-ui-designer/SOUL.md` |
| Specialists (6) | nak-wijai-ux · sathapanig-ux · nak-aukbaep-ui · ui-designer · ux-architect · ux-researcher |
| MCP server | `axis_mcp/departments/design_mcp.py` (MCPServer, stdio, tool prefix `design_`) |
| Tools (8) | `design_department_info` · `design_create_brief` · `design_ux_flow_spec` · `design_design_system_spec` · `design_ui_screen_spec` · `design_accessibility_review` · `design_critique` · `design_handoff_pack` |
| Data | `central_bus/design/{briefs,flows,system,screens,reviews,handoffs}/` (override: `SOLOCORP_DESIGN_DIR`) |
| Tests | `tests/test_design_mcp.py` |

## 4. ขอบเขตสิทธิ (read / write scope)

**อ่าน:** ไม่มี contract file ภายนอก — อ่านเฉพาะ artifact ของตัวเองใต้ `central_bus/design/`
เพื่อ resolve artifact id → path + sha256 (สำหรับ reference และ handoff manifest)

**เขียน:** เฉพาะไฟล์ `.md` **ใหม่** ใต้ `central_bus/design/` เท่านั้น
(briefs · flows · system · screens · reviews · handoffs) — ทุกไฟล์มี `**Artifact ID:**`,
`Status: ... review required (not approved)` และคืน sha256 ในผลลัพธ์

**ห้าม (hard stops):**

- เขียน/แก้โค้ดทุกภาษา หรือแก้ repo source
- deploy · publish · ส่งข้อความ · แตะ external service / network
- อนุมัติ (ทุก output `review_required: true`, `approved: false`; handoff `published: false`)
- เรียก LLM · เรียก runtime / evaluator / loop_runner / busd
- แตะ credentials / secrets / provider env
- แตะ `config/departments.json`, `config/module-registry.json`, `opencode.jsonc`, `profiles/*`,
  `docs/STATUS.md`, `config/sdlc-loop.json`, `config/ops-monitor.json` — **registration เลื่อนไปหลัง baseline window (2026-12-28)**
- เขียนนอก `central_bus/design/` (path escape → `invalid_path`)

## 5. เส้นชัยของงาน (Phase 1 — D1 + skeleton)

| ด่าน | เส้นชัย | หลักฐาน |
|:--|:--|:--|
| D1 | เอกสารนี้ครบ 5 ข้อ + ขอบเขตชัด | ไฟล์นี้ |
| D1b (Phase 1 skeleton) | 8 tools ทำงานครบ · artifact ใต้ `central_bus/design/` · `review_required: true` ทุก output · ไม่มี side effect นอกนั้น | `tests/test_design_mcp.py` เขียว + commit บน `feat/design-mcp` |
| D2 (ถัดไป) | harness เรียกทุก tool ผ่าน stdio จริง + exit 0 | `scripts/verify-design.py` (ยังไม่ทำ) |
| D3 (ถัดไป) | ≥20 เคส: missing field · newline injection · duplicate token · missing default state · invalid severity · missing evidence · missing artifact · path traversal | ตาราง D3 (ยังไม่ทำ) |
| D4 (ถัดไป) | runbook + ผู้ตรวจอิสระรันซ้ำได้ | `docs/runbooks/DESIGN-MCP.md` (ยังไม่ทำ) |

**Phase 1 ผ่านเมื่อ:** `pytest tests/test_design_mcp.py` เขียว + guard tests เดิมไม่พัง + commit hash บน `feat/design-mcp`

## 6. สิ่งที่ D1 นี้ **ไม่** รับรอง

- ยังไม่ operational: ยังไม่ register ใน `config/departments.json` / `config/module-registry.json` (baseline window)
- ยังไม่มี ADR เฉพาะ design — ต้องมี ADR ใหม่แก้ ADR-041 D2 เฉพาะ design (Owner/CEO หลัง 2026-12-28)
- ไม่มี D2–D4, ไม่มี stdio harness, ไม่มี runbook
- ไม่ได้ตรวจ accessibility จริง — advisory checklist เท่านั้น ไม่มี automated check; `no_findings_recorded` ไม่ใช่ "ผ่าน"
- ไม่ได้แก้ `profiles/` หรือ `docs/STATUS.md`; ไม่ได้ push / merge

---

**ผู้ตรวจ:** ____________________ | **สถานะ:** ☐ ผ่าน ☐ ส่งคืน
**เหตุผล/ข้อแก้:** (เฉพาะเจาะจง — ไม่ใช่ "ไม่ผ่าน" ลอย ๆ)

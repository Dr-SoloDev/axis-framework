# ADR-049: Design Department — แผนก Design (UX/UI) เป็น operational department (แก้ ADR-041 D2 เฉพาะ design)

**วันที่:** 2026-12-28
**สถานะ:** **Accepted** — Owner อนุมัติ L5 (2026-12-20) และลงทะเบียนหลัง baseline window
**Maker:** CEO เทอโบ + Architect (พี่ทรงศักดิ์) · **Checker:** Reality Checker (independent, D1–D4) + CTO (PR review)
**เกี่ยวกับ:** ADR-041 (D2 — CTO คือบ้านเดียวของสายเทค · แก้เฉพาะ design) · ADR-042 (pattern แผนกใหม่) · ADR-036 (CTO รวมสายเทค)

---

## บริบท

Owner สั่งสร้าง "MCP แผนก UI Designer / UX Designer ที่ทำเฉพาะงานดีไซน์" (2026-12-20)
และยืนยันแนวทาง: **1 แผนก Design (UX + UI) · Head = ครีเอท · แยกออกจาก CTO · 1 MCP = 1 แผนก**

ก่อนหน้านี้ `08-design` และ `09-ui-designer` ถูกนับเป็น **function profiles ของ CTO**
ตาม ADR-041 D2 และ CTO MCP มีเฉพาะ tool ด้าน architect/engineering/QA — ไม่มีเครื่องมือดีไซน์ใด ๆ
ทีมดีไซเนอร์จึงเป็นเพียงบทบาทในเอกสาร ไม่มีทางทำงานผ่าน MCP

งานสร้าง MCP (Phase 1) ทำเสร็จและผ่านการรับรองระหว่าง Phase 5 baseline window
บน branch `feat/design-mcp` และ **registration ถูกเลื่อน** จนพ้น window (`2026-12-28T00:00Z`)

## การตัดสินใจ

### D1 — แผนก Design เป็น operational department ที่ 10

- **MCP:** `design` → `axis_mcp/departments/design_mcp.py` (stdio, prefix `design_`)
- **Head profile:** `profiles/08-design/SOUL.md` (ครีเอท — Head of Design, Chief Creative Director)
- **Function profile:** `profiles/09-ui-designer/SOUL.md` (ยูไอดี — UI Designer)
- **Specialists (6):** `nak-wijai-ux` · `sathapanig-ux` · `nak-aukbaep-ui` · `ui-designer` · `ux-architect` · `ux-researcher`
- **Scope:** design-only — design briefs, UX flows/IA, design-system tokens, UI screen specs,
  WCAG 2.2 AA review, design critique, handoff pack to CTO
- **Artifacts:** `central_bus/design/{briefs,flows,system,screens,reviews,handoffs}/` เท่านั้น
- **Hard stops:** ไม่เขียน/แก้โค้ด · ไม่ deploy · ไม่ publish · ไม่อนุมัติ · ไม่เรียก LLM/network ·
  ไม่แตะ credentials · ไม่เรียก runtime/evaluator · handoff ไปได้เฉพาะ `cto`
- **ทุก output** มี `review_required: true` · success มี `approved: false` · handoff มี `published: false`
- **verdict:** `block` (มี critical/high) · `revise` (medium/low) · `no_findings_recorded` (**ไม่ใช่ "ผ่าน"** — fail-closed)

### D2 — แก้ ADR-041 D2 เฉพาะ design

ADR-041 D2 ("CTO คือบ้านเดียวของสายเทค") ยังใช้กับสายเทคอื่นทั้งหมด
แต่ **design/UI ย้ายออกมาเป็นแผนก Design**
`cto.function_profiles` เหลือ 5 profile:

| เดิม (ADR-041 D2) | ใหม่ (ADR-049) |
|:--|:--|
| `05-architect` · `07-engineering` · `08-design` · `09-ui-designer` · `10-qa` · `16-neteng` · `17-cybersec` | `05-architect` · `07-engineering` · `10-qa` · `16-neteng` · `17-cybersec` |

Guard test: `tests/test_departments_map.py`
— `test_cto_is_the_single_tech_department` (expected set 5)
— `test_design_department_owns_ux_and_ui` (เพิ่มใหม่: design mcp `design`, head `08-design`, functions `[09-ui-designer]`, cto ไม่มี 2 profile นี้)

> หมายเหตุเลข ADR: 045–048 ถูกใช้โดย outreach (045–047) และ project isolation (048)
> บนสาย develop ที่ยังไม่ push — ADR นี้จึงใช้เลข 049

### D3 — Module registry + opencode config

- `config/departments.json`: เพิ่ม `design` ใน `operational[]`
  (mcp `design`, head_profile `08-design`, function_profiles `["09-ui-designer"]`, certification `D1–D4 (2026-12-20, independent checker)`)
- `config/module-registry.json` + `axis_mcp/module_registry.py` (`DEFAULT_MODULES`):
  module `design` → `["self", "-m", "axis_mcp.departments.design_mcp"]`, **`status: "disabled"`**
  (แบบเดียวกับ department module อื่น ๆ; default enabled ยังคง 3 = `solocorp` · `central-bus` · `cto`)
  · `_meta.total_modules` 13 → 14
- `opencode.jsonc` → `mcp.servers.design` (local, stdio, `disabled: false`,
  pattern เดียวกับ cfo/cmo/web3)
- `axis_mcp/departments/profile_data.py` → `DEDICATED_MODULES`:
  `08-design` → `design`, `09-ui-designer` → `design`
- `profiles/INDEX.md` + `docs/STATUS.md` + count tests อัปเดตตามตัวเลขจริง

### D4 — `design_department_info.registration` อ่านจาก config จริง

ไม่ใช่ snapshot ที่ hardcode:
`_registration()` อ่าน `paths.config_dir()/departments.json` + `paths.config_dir()/module-registry.json`
ทุกครั้งที่เรียก
— คืน `registered` (ต้องมีทั้ง department entry ที่ `mcp == "design"` และ module entry `design`),
`department_entry`, `module_entry`, `module_status`
— config อ่านไม่ได้ → degrade เป็น `registered: false` ไม่ crash

### D5 — หลักฐาน D1–D4 (maker ≠ checker)

| ด่าน | หลักฐาน |
|:--|:--|
| D1 | `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` |
| D2 | `scripts/verify-design.py` → `bus/evidence/2026-12-20/design-mcp/D2-eval.{json,log}` (19/19) |
| D3 | `scripts/d3_design_eval.py` → `bus/evidence/2026-12-20/design-mcp/D3-design-mcp.md` (29 cases: 15 success + 14 refusal) · `D3-eval.json` · `D3-table.md` · `D3-mutation.json` (7/7) |
| D4 | `docs/runbooks/DESIGN-MCP.md` · `bus/evidence/2026-12-20/design-mcp/D4-verification.md` |
| Checker | `bus/evidence/2026-12-20/design-mcp/CHECKER-REPORT-design-mcp.md` — **PASS (D1–D4)**, findings F1–F6 CLOSED |
| Tests | `tests/test_design_mcp.py` (37 tests) |
| หลัง register | `bus/evidence/2026-12-28/design-mcp/` (D2/D3 re-recorded หลัง registration — module_status disabled, registered true) |

### D6 — Rollback

Revert PR นี้:
`config/departments.json` (ลบ design, คืน 08-design + 09-ui-designer ให้ cto),
`config/module-registry.json` (ลบ design, `total_modules` 14 → 13),
`axis_mcp/module_registry.py` (ลบ design จาก `DEFAULT_MODULES`),
`opencode.jsonc` (ลบ `mcp.servers.design`),
`axis_mcp/departments/profile_data.py` (คืน mapping เป็น `cto`),
`profiles/INDEX.md` + `docs/STATUS.md` + tests
— โค้ด `design_mcp.py` ยังอยู่ที่ branch `feat/design-mcp` ไม่ลบ

## ผลกระทบ

| ตัวชี้วัด | ก่อน | หลัง |
|:--|:--:|:--:|
| Operational departments | 9 | **10** |
| Registry modules | 13 | **14** (10 dept + 3 platform/bridge + 1 shared service `outreach`) |
| MCP servers ใน `opencode.jsonc` | 13 (11 enabled) | **14 (12 enabled)** |
| CTO function profiles | 7 | **5** |
| Default enabled modules | 3 | 3 (ไม่เปลี่ยน) |

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- ไม่แก้ ADR-041 ข้อ D1, D3, D4, D5 — ยังใช้ตามเดิม
- ไม่ย้ายโฟลเดอร์ profile (`profiles/08-design`, `profiles/09-ui-designer` อยู่ที่เดิม)
- ไม่เปลี่ยนการ retire ของ `engineering`/`qa` (ADR-036)
- ไม่เปิด `design` เป็น default enabled (เปิดจาก MCP hub เมื่อต้องการ)
- ไม่แก้ Phase 5 baseline / runtime / evaluator

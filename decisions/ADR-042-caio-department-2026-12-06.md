# ADR-042: CAIO — แผนกใหม่ Phase 1 (Register & Identity)

**วันที่:** 2026-12-06
**สถานะ:** **Accepted** — Owner อนุมัติที่ประชุม L5 (2026-12-06)
**Maker:** CEO เทอโบ · **Checker:** Owner (L5)
**เกี่ยวกับ:** ADR-041 (1 MCP = 1 แผนก) · ADR-036 (CTO รวมสายเทค) · ADR-037 (C-Suite + AI-Native OS)

---

## บริบท

AXIS ใช้โมเดลหลายตัวพร้อมกัน (OpenRouter, NVIDIA NIM, รุ่นฟรีและเสียเงิน) และเครื่อง
ผู้ใช้ไม่มี GPU ทำให้งาน LLM มีปัญหาสามด้านที่กระทบทั้งระบบ:

- **Routing:** งานแบบไหนควรไปโมเดลไหน เมื่อไหร่ต้อง fallback และ fallback ไปที่ใด
- **Context/quota:** context window, rate limit, token ต่อวัน และการยิงซ้ำที่ทำให้เสียโควตา
- **Quality:** eval, hallucination, มาตรฐาน prompt ของ sub-agent

ถ้าแต่ละแผนกตัดสินใจเอง ระบบจะมี policy หลายชุดที่ขัดกันเอง ต้นทุนบานปลาย และ debug
ไม่ได้ว่าโมเดลไหนถูกใช้เพราะอะไร

## การตัดสินใจ

### D1 — สถานะแผนก

CAIO เป็น **Planned Department (Phase 1)** — มี identity และแผนงาน แต่ **ไม่มี MCP**
ในเฟสนี้ จึงยังไม่นับเป็น operational department ตาม ADR-041

> แผนก = มี MCP ของตัวเอง + มี Head + มีช่องทาง Bus + ผ่าน D1–D4

CAIO จะเป็น operational ได้เมื่อมี `axis_mcp/caio/` และผ่านบันได D1–D4 เท่านั้น

### D2 — ขอบเขตเทียบ CTO / CFO / COO

| ด้าน | CAIO | แผนกที่เกี่ยวข้อง |
|:--|:--|:--|
| Model routing | policy + fallback chain + model selection | CTO: ท่อเทคนิค โครงสร้าง และ runtime |
| Quota & Token | context window, rate limit, กันยิงซ้ำ | CFO: งบภาพรวม ROI และบิล |
| AI Ops / Quality | eval, hallucination, มาตรฐาน prompt/sub-agent | COO: คิวงานและการอนุมัติ L1–L3 |

CAIO **ไม่ใช่เจ้าของ** โค้ด, บัญชี, หรืองานคิว — เป็นเจ้าของ policy และหลักฐานว่า
policy ทำงานจริง

### D3 — โครงสร้าง

- **Head (L2):** คิว (Q) — Chief AI Officer รายงาน CEO
- **Specialists (L1):**
  - Model Router & Fallback
  - Quota & Context Optimizer
  - Prompt & Eval Auditor

Phase 1 เก็บเฉพาะ identity/แผน — specialist profiles จะเกิดใน Phase 2 พร้อม MCP

### D4 — MCP ที่จะสร้าง (Phase 2)

`axis_mcp/caio/` พร้อม tools เป้าหมาย:

- `check_model_quota` — quota ที่เหลือต่อ provider/model
- `test_provider_health` — latency/error/availability
- `route_optimal_model` — เลือกโมเดลตามงาน งบ และ health
- `audit_token_usage` — token/cost ต่อ agent/model

Phase 1 **ห้ามสร้าง MCP นี้** — planned department ต้อง `mcp: null`

**Amendment 2026-12-06 (Phase 2 implementation, PR `feat/caio-phase2-mcp`):**
delivered tools carry the `caio_` prefix and add one identity tool:

- `caio_department_info` — identity/phase/source availability
- `caio_route_optimal_model` — policy recommendation, `applied: false` (never switches)
- `caio_model_quota` — merged ledger + app usage, quota lock, limits only when configured
- `caio_audit_token_usage` — token/cost by model/agent; unknown price → `null`
- `caio_provider_health` — config/credential state; network only on explicit `probe=true`

Module registration and promotion from `planned` stay deferred until D1–D4
evidence exists; `mcp: null` and the planned flags remain unchanged in Phase 2.

**Amendment 2 — Phase 2B, owner-approved 2026-12-06:** CAIO may now *apply* a
guarded model override for `workers` / loop-runner only
(`<bus>/system/model-override.json`, atomic 0600, TTL 1–180 min). Guards:
routing-policy model names only, quota lock 429/402 (or explicit forced reason),
max 3 applies per 60 minutes, no replacement while an override is active. The
app provider config (`config/provider.json`) and `opencode.jsonc` stay untouched,
and `caio` remains `planned` (`mcp: null`) — no module registration.

### D5 — Phased rollout + acceptance

| Phase | สิ่งที่ทำ | Acceptance |
|:--|:--|:--|
| **1 — Register & Identity (this ADR)** | SOUL 5-layer · `departments.json` planned · INDEX/CERT/STATUS · rollout plan | validator ผ่าน · planned 2 (Support, CAIO) · ไม่มี MCP · CI เขียว |
| **2 — MCP & Tools** | `axis_mcp/caio/` 5 tools · tests · provider/model price/health integration | D1–D2 ผ่าน · tools ทำงานกับ provider จริง/stub · ไม่มี secret |
| **3 — Bus & Daily Ops** | COO daily-ops integration · handoff contracts · quota alerts | D3–D4 ผ่าน · COO ใช้งานได้ · rollback plan |

## ผลกระทบ

- Planned departments: **2** — Support · CAIO
- Operational departments: **9** — ไม่เปลี่ยน
- Module registry: **ไม่เปลี่ยน** (12 modules; ไม่มี `caio`)
- Profile directories: +1 (`profiles/20-caio/`) — ไม่มี `HEAD.md` เพื่อกัน identity drift
- Owner ยังสามารถเปลี่ยนชื่อ "คิว (Q)" ได้ก่อน Phase 2

## สิ่งที่ ADR นี้ไม่ครอบคลุม

- การสร้าง MCP หรือ tool ใด ๆ (Phase 2)
- การเชื่อม Bus/COO daily-ops (Phase 3)
- การรับรอง D1–D4 ของ CAIO (ยัง D0)
- การเปลี่ยน routing ของระบบปัจจุบัน — Phase 2 เป็นต้นไป

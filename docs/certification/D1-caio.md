# D1 — CAIO MCP (AI operations)

> **สถานะ:** รอ sign-off · ผู้ทำ CEO/Engineering · ผู้ตรวจ Reality Checker (D1–D3 อิสระ) · Owner (D4 + promotion)
> **วันที่:** 2026-12-06 · **Code:** `axis_mcp/caio/` (tools.py · override.py · server.py)

## 1. งานคืออะไร

ดูแลการใช้ LLM ของทั้งองค์กร: เลือกโมเดลตามงาน, คุมโควตา/context, ตรวจคุณภาพ,
และสลับ fallback แบบมี guard เมื่อ provider ติดลิมิต. ข้อมูลมาจากไฟล์บนเครื่อง
(bus/system, central_bus/content, config/) ไม่ใช่จาก cloud.

## 2. ทำไมต้องใช้ agent (ไม่ใช่ script ธรรมดา)

- ต้อง **ตัดสินใจ** จากข้อมูลหลายแหล่งที่อาจไม่ครบ (ledger + app usage + lock + override)
  และต้องตอบ "ไม่รู้" เมื่อพิสูจน์ไม่ได้ (ไม่เดาตัวเลข).
- ต้อง **ทำงานข้ามเครื่องมือ** ผ่าน MCP: อ่านไฟล์, เรียก bus API, เขียน override
  ที่ workers อ่านต่อ.
- ต้องมี **identity + ขอบเขต**: D1 นี้, SOUL, ADR-042.

## 3. ใช้ตัวไหน + เครื่องมืออะไร

| ส่วน | รายละเอียด |
|:--|:--|
| MCP server | `axis_mcp/caio/server.py` (stdio) — tools 9 ตัว |
| Routing policy | `config/model-routing.json` (4 routes) |
| Quota/usage | `<data>/bus/system/llm_quota.json` · `token-ledger.jsonl` · `central_bus/content/llm-usage.jsonl` |
| Override | `<data>/bus/system/model-override.json` (0600) + `bus/evidence/caio/route-switches.jsonl` |
| Health handoff | `POST /v1/facts` key `ai.health.snapshot` → COO digest |

## 4. ขอบเขตสิทธิ

**ทำได้:** อ่านไฟล์ usage/quota/routing · เขียน override สำหรับ workers/loop_runner (guarded, TTL, logged) · เขียน fact `ai.health.snapshot`.
**ห้าม:** แตะ `config/provider.json` หรือ `provider.credentials.json` ของแอป · แตะ `opencode.jsonc` · เดาราคา/เพดาน · ลงนาม/โอนเงิน/เผยแพร่ · รับงาน execution แทนแผนกอื่น.

## 5. เส้นชัยของงานนี้

- D2: harness เรียกทุก tool ผ่าน stdio จริง, exit 0 เมื่อครบ.
- D3: ตาราง ≥20 งาน (คาด/ได้จริง/root cause) ไม่มี FAIL ที่ไม่มีเหตุผล.
- D4: runbook ที่คนอื่นรันซ้ำได้.

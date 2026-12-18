# D1 — Sales MCP (`axis_mcp.departments.sales_mcp`)

> **ARCHIVED 2026-12-18 — Phase 5 wave 5.4.** Legacy `sales` MCP retired (config block → registry → harnesses/tests → source removed). Historical evidence only — do not run. Current: standalone `sales-new` MCP (`docs/axis-on-opencode/03-mcp-wiring.md`) · sales department = planned, MCP-less per `config/departments.json` (ADR-041).

> **Status:** scope + boundary (D1). No implementation claim.
> **Maker:** CEO · **Checker:** independent agent/Owner (≠ maker)
> **Date:** 2026-11-30 · **Queue:** Owner — Sales แยกแผนก (catalog) → สร้าง MCP จริง
> **อ่านคู่กับ:** `profiles/11-sales/SOUL.md` · `docs/showcase/SALES-DEPARTMENT-CATALOG.md` · ADR-041

## 1. งานคืออะไร

Sales MCP = แผนกขาย (L2) ที่ตอบเรื่อง **pipeline** ด้วยข้อมูลจากไฟล์จริง:

- **Pipeline summary** — จำนวนดีล, มูลค่ารวม/ถ่วงน้ำหนัก, แยกตาม stage/owner
- **Deal health** — อายุ, next step, risk flags (ไม่มี next step / ค้างนาน)
- **Stale deals** — ดีลที่ไม่มีความเคลื่อนไหวเกิน N วัน
- **Forecast** — weighted pipeline เทียบ target เดือน
- **Activity log** — บันทึก note/call/email/meeting/proposal (append-only)
- **Department info** — head + specialist 3 คน + ขอบเขต

ไม่ใช่: ระบบส่งอีเมล/ข้อความ · CRM ภายนอก · ผู้อนุมัติราคา · ผู้เซ็นสัญญา

## 2. ทำไมต้องเป็น MCP

- Pipeline ต้องถูกถามซ้ำ ๆ (CEO/COO/CMO) ผ่าน transport เดียว และได้ตัวเลขเดียวกัน
- **Stale/next-step** ต้องเป็น gate ที่ตรวจได้ ไม่ใช่ความจำของคน
- Activity log ต้องมีร่องรอยว่าใครแตะดีลอะไร เมื่อไร

## 3. Data contract (สร้างใน D2)

| ไฟล์ | tracked? | เนื้อหา |
|:--|:--:|:--|
| `sales/pipeline.json` | ✅ git | `deals[]`: `{deal_id, account, stage, amount_usd, owner, next_step, updated_at}` |
| `sales/targets.json` | ✅ git | `monthly_target_usd` (ค่าเริ่มต้น 0 — Owner เติม) |
| `sales/activities.jsonl` | ❌ gitignored | append-only `{ts, deal_id, kind, note}` |

**กฎ:** tool ห้ามเดาตัวเลข · ไฟล์หาย = `missing_data` · stage นอกลิสต์ = `invalid_stage`

## 4. เครื่องมือ (6)

| Tool | ทำอะไร | เขียน |
|:--|:--|:--|
| `sales_department_info()` | head/specialists/scope | — |
| `sales_pipeline_summary()` | count/value/weighted/by stage/by owner | — |
| `sales_deal_health(deal_id)` | อายุ/next step/risk flags | — |
| `sales_stale_deals(days=14)` | ดีลที่ไม่ขยับ (ใช้ activity ล่าสุดถ้ามี) | — |
| `sales_forecast(month)` | weighted vs target | — |
| `sales_log_activity(deal_id, kind, note)` | บันทึกกิจกรรม | `activities.jsonl` (append) |

## 4b. เพิ่มเติมจาก benchmark (D2.5, เขียนเองทั้งหมด)

หลังวิเคราะห์ Sellbird (AGPL — ดู `docs/plans/SELLBIRD-ANALYSIS-v0.1.md`) เรา borrow **แนวคิด** ไม่ใช่โค้ด:

| เพิ่ม | ทำอะไร | ขอบเขต |
|:--|:--|:--|
| `email_status` ในดีล | verified/risky/guess/invalid/unknown | read-only field |
| `sales_pre_send_check` | ตรวจ merge tag ค้าง · คำต้องห้าม · ความยาว · link · opt-out · อีเมลต้อง verified | **advisory เท่านั้น · `send: false` เสมอ** |
| `sales_signals` | อ่าน signal catalog ที่ Owner/CMO ยืนยัน (`sales/signals.json`) | read-only |

> ไม่มีการส่งอีเมลใน AXIS — checker นี้มีไว้เตือนก่อนที่มนุษย์จะส่งเอง

## 5. ขอบเขตสิทธิ (hard stop)

- **ห้าม** ส่งอีเมล/ข้อความ/โพสต์ หรือเชื่อม CRM ภายนอก
- **ห้าม** อนุมัติราคา/ส่วนลด (CFO/CEO) · **ห้าม** เซ็นสัญญา (Legal)
- **ห้าม** แก้/ลบ `pipeline.json` หรือ activity เก่า — `log_activity` เป็น append-only
- เขียนได้เฉพาะ `sales/activities.jsonl` (path ตายตัว)
- ไม่มี credential ใด ๆ

## 6. เส้นชัยของแต่ละด่าน

| ด่าน | เส้นชัย | หลักฐาน |
|:--|:--|:--|
| D1 | เอกสารนี้ | ไฟล์นี้ |
| D2 | temp pipeline: summary ตรง · stale ถูก · forecast weighted ตรง · log append · missing_data · exit 0 | `scripts/verify-sales.py` + tests |
| D3 | ≥20 เคส: stage ผิด · amount ติดลบ/ศูนย์ · deal ซ้ำ · activity kind ผิด · JSONL เสีย · stale ขอบเขตวัน | `scripts/d3_sales_eval.py` |
| D4 | runbook + ผู้ตรวจอิสระ | `docs/runbooks/SALES-MCP.md` |

## 7. สิ่งที่ D1 นี้ **ไม่** รับรอง

- ไม่มีดีลจริง/ลูกค้าจริง/รายได้ — pipeline ว่างจนกว่า Owner จะใส่
- ไม่ได้ส่งข้อความหรือแตะ CRM ใด ๆ
- operational แล้ว (D4 + wiring 2026-11-30)

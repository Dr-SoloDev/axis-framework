# Sales — Department Catalog Entry

> **ARCHIVED 2026-12-18 — Phase 5 wave 5.4.** Legacy `sales` MCP retired (config block → registry → harnesses/tests → source removed). Historical evidence only — do not run. Current: standalone `sales-new` MCP (`docs/axis-on-opencode/03-mcp-wiring.md`) · sales department = planned, MCP-less per `config/departments.json` (ADR-041).

> **Status:** **Operational** (2026-11-30) — MCP `sales` ผ่าน D1–D4 · pipeline อ่านจาก `sales/`
> **Owner decision (2026-11-30):** Sales **แยกเป็นแผนกของตัวเอง** ไม่ยุบรวมกับ CMO
> — ชื่อ "Sales" มีคุณค่าเชิงแบรนด์ ใช้สร้างกระแสและทำคอนเทนต์ได้ด้วยตัวเอง
> **ที่มา:** `profiles/11-sales/SOUL.md` · specialist 3 คนภายใต้หัวหน้า

## 1. Catalog card

| Field | Value |
|:--|:--|
| Name | **Sales** (เซลส์) |
| Category | Revenue |
| Head | เซลส์ — Sales Manager, 10+ ปี B2B SaaS |
| Specialists | Deal Strategist · Pipeline Analyst · Outbound Strategist |
| Status | **Operational** — MCP `sales`, D1–D4 |
| MCP | `axis_mcp.departments.sales_mcp` (read-only pipeline) |
| Reports to | CEO (เทอโบ) |
| Motto | *"Deals are won before you pitch"* |

## 2. One-liner (ใช้บนเวที/คลิป/หน้าปก)

> **"Sales — แผนกที่ทำให้ลูกค้าตัดสินใจก่อนเราพูดจบ"**

สำรอง:
- "ทุกดีลชนะตั้งแต่ก่อน pitching"
- "ไม่ขายของ — ทำให้ลูกค้าเห็นทางออกของตัวเอง"
- "Pipeline ที่วัดได้ ไม่ใช่ความรู้สึก"

## 3. ขอบเขต (เมื่อเป็น operational)

| ทำ | ไม่ทำ |
|:--|:--|
| qualification (MEDDPICC), deal strategy | กำหนดราคาเอง (CFO/CEO) |
| pipeline health, velocity, forecast | สัญญา/กฎหมาย (Legal) |
| outbound sequences + ICP | ผลิตสื่อ (Content) |
| proposal narrative + win themes | ส่งมอบสินค้า (แผนกเจ้าของงาน) |

> CMO สร้าง **demand** · Sales แปลงเป็น **ดีล** · Content ผลิต **หลักฐาน/เรื่องเล่า**

## 4. ทำไมชื่อนี้มีค่า (เหตุผลของ Owner)

- "Sales" เป็นคำที่ตลาดเข้าใจทันที ไม่ต้องอธิบาย
- ใช้เป็น hook ของคลิป/แคมเปญได้โดยไม่ต้องมี product พร้อม
- เป็นหมุดในแคตตาล็อกที่ทำให้องค์กรดู "ครบวงจร" (demand → deal → deliver)
- สามารถเป็นแบรนด์ย่อย (sub-brand) ได้ในอนาคต

## 5. Clip hooks (สำหรับอนาคต — ยังไม่ผลิต)

1. "บริษัท AI ที่มีแผนกขาย แต่ไม่มีคนขาย"
2. "ดีลแรกขององค์กร AI จะเป็นอย่างไร"
3. "Sales ที่ไม่ต้องใช้เสียง — ใช้ข้อมูล"
4. "ทำไมเราต้องมี Sales แยกจาก Marketing"
5. "Pipeline ของ AI วัดเป็น token หรือเป็นดีล"
6. "ถ้าแผนกขายเป็น AI — คุณจะกล้าซื้อไหม"

## 6. สิ่งที่ยังไม่เกิดขึ้น (ห้ามเขียนอวด)

- MCP มีแล้ว (read-only) แต่ **ไม่มีข้อมูลลูกค้า/ดีลจริง** และไม่มีรายได้
- ไม่มีการส่งอีเมล — pre-send gate เป็น advisory
- เมื่อจะสร้างจริง: D1 (scope) → D2 (harness) → D3 (≥20 เคส) → D4 (runbook)
  แล้วค่อยย้าย `planned` → `operational` ใน `config/departments.json`

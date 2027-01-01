# 04 — Features: แผนที่ฟีเจอร์→MCP tool เรียกถูกตัวตั้งแต่ครั้งแรก

> D1 — โน้ต 1 หน้า · ผู้ทำ: @product-produck · สถานะ: รอ checker ตรวจ (ยังไม่ลง registry)

## 1. งานคืออะไร

บทนี้คือ **แผนที่ฟีเจอร์→MCP tool อย่างเดียว** ของชุด `docs/axis-on-opencode/` — คนใหม่เห็นตารางเดียวแล้วรู้ว่า "อยากทำ X → เปิด `TOOLS.md` ดูชื่อ tool จริงของ MCP ตัวไหน → งานตกแผนกไหน" ไม่ใช่คู่มือใช้งานแต่ละฟีเจอร์ และไม่ใช่ที่เรียก tool จริง

| อยากทำอะไร | เปิด `TOOLS.md` ดู MCP ตัวไหน | งานตกแผนกไหน |
|:-----------|:------------------------------|:--------------|
| วางแผนฟีเจอร์ / PRD / roadmap | MCP กลุ่ม Product | Product (@product-produck) |
| เช็กงบ / ค่าใช้จ่าย / โควตา | MCP กลุ่ม CFO | Finance (@cfo-meetoo) |
| เขียน brief / คอนเทนต์ / แคมเปญ | MCP กลุ่ม Content | Content (@content-creator-sek) |
| ตรวจสัญญา / compliance | MCP กลุ่ม Legal | Legal (@legal-tulya) |
| ดู pipeline ขาย / ดีล | MCP กลุ่ม Sales | Sales (@sales) |
| งานข้ามแผนก / คิว / สุขภาพระบบ | MCP กลุ่ม Bus + CTO | Architect/CTO (@architect-songsak / @cto) |

## 2. ทำไมต้องมีบทนี้

เรียกผิดตัว = เสีย 2 ต่อ: **เสียโควตา** (ยิง LLM/tool ผิดตัวแล้วต้องทำใหม่) กับ **ผิด dept** (งาน Legal ไปตก Sales, งาน Product ไปตก Engineering, specialist คุยข้ามแผนกตรงๆ ผิดกติกาส่งผ่าน Bus) บทนี้จึงต้องมีเพื่อล็อก "เรียกตัวไหนก่อนลงมือ" ถ้าไม่มี คนใหม่จะเดาเอา เรียกมั่ว แล้วถามซ้ำเรื่องเดิม

## 3. ใช้ตัวไหน + เครื่องมืออะไร

- **เจ้าของ:** Product (@product-produck) — ดูแลความถูกของแผนที่ + ลำดับฟีเจอร์ ส่วนชื่อ tool จริงของแต่ละ MCP ให้ head เจ้าของแผนกยืนยัน (CFO, Content, Legal, Sales, Architect/CTO)
- **เครื่องมือ:** อ่าน `TOOLS.md` (ชื่อ tool จริงของแต่ละ MCP) + `profiles/INDEX.md` (roster แผนกจริง) + `opencode.jsonc` (ดูว่าต่อ MCP ตัวไหนอยู่ แค่อ่านห้ามแก้) ไม่ต้องใช้เครื่องมือพิเศษอื่น และห้ามเรียก tool จริงในบทนี้

## 4. ขอบเขตสิทธิ

- **ทำได้:** อ่าน + เขียนเฉพาะไฟล์นี้ (`docs/axis-on-opencode/04-features.md`) ไฟล์เดียว + ลิงก์ไป `TOOLS.md` ได้
- **ห้ามแตะ:** เรียก MCP tool จริงทุกตัว, แก้ `TOOLS.md` เอง, แก้ config ใดๆ (`opencode.jsonc`, `config/`), busd / Central Bus, และโค้ดใน `central_bus/` / `solocorp_app/` — เจอชื่อ tool ไม่ตรงกับงานจริงให้ส่งต่อ head เจ้าของแผนก ไม่แก้เองในบทนี้

## 5. เส้นชัยของบทนี้

ผ่านเมื่อ **คนใหม่เปิดตารางในบทนี้แล้วชี้ถูกว่า "งานนี้เรียก MCP ตัวไหน + ตกแผนกไหน" ครบ 3 งานตัวอย่างโดยไม่ต้องถามเพิ่ม** — วัดโดยให้ checker ชี้ 3 งาน (เช่น เช็กงบ, ตรวจสัญญา, เขียน brief) แล้วคนใหม่ตอบถูกทั้ง MCP และแผนกโดยเปิดแค่บทนี้กับ `TOOLS.md`

---

## 6. OpenCode Integration (8 Phases — 2026-12-24)

AXIS now integrates with OpenCode via HTTP API, plugins, and governance:

| Feature | Tool/Service | แผนก |
|:--------|:-------------|:-----|
| HTTP API calls | `workers/opencode_http_client.py` | CTO |
| Real-time events | `workers/opencode_event_bridge.py` | CTO |
| AXIS Plugin (5 tools) | `axis-opencode-plugin/` | CTO |
| Embed Service | `opencode-embed-service/` | CTO |
| Model Service (38 providers) | `opencode-model-service/` | CTO |
| Remote MCP + OAuth | `axis_remote_mcp.py` | CTO |
| Governance (permissions, cert) | `axis_governance.py` | Legal/CTO |
| Unified Memory | `axis_unified_memory.py` | CTO |

Evidence: `bus/evidence/phase{0-8}-*/`

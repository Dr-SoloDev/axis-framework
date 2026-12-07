# SELLBIRD-ANALYSIS v0.1 — ตรวจแหล่งต้นทาง · จุดร่วมกับ Sales/CMO · ใช้ของเขาหรือสร้างเอง

> **Authority:** Owner request (2026-12-07): วิเคราะห์ลึก ตรวจข้อเท็จจริงจากแหล่งต้นทาง แล้วประเมินว่าจะนำมาใช้กับทีม Sales/CMO อย่างไร พร้อมแผนงานและทดลองกับ AXIS
> **Sources:** repo clone `ethanplusai/sellbird` @ `6b118c6` (v0.5.0, depth 1), GitHub REST API (metadata), เอกสารใน repo, และ MCP ของเรา (`axis_mcp/departments/`)
> **กติกา:** ข้อความจากสไลด์ไม่ถือเป็นข้อเท็จจริงจนกว่าจะตรงกับแหล่งต้นทาง

---

## 1. บทสรุปผู้บริหาร (PREP)

**P:** ใช้ Sellbird เป็น **เครื่องมือ discovery/export ผ่าน MCP** (ใช้ของเขาตรง ๆ) และ **ยืมแนวคิด** (ไม่ใช่โค้ด) มาอัปเกรด Sales/CMO MCP ของเรา
**R:** เพราะ AGPL-3.0 ห้ามนำโค้ดไปรวมกับ repo MIT ของเรา แต่การรันเป็น process แยกผ่าน MCP เปิดช่องให้ใช้ได้ถูกกฎหมาย ขณะที่คุณค่าที่แท้จริงของเราอยู่ที่ความรู้ไทย+หลักฐาน ซึ่ง Sellbird ก็ไม่มี
**E:** แหล่งต้นทางยืนยัน AGPL-3.0, v0.5.0, 56 MCP tools ที่ runtime และการทดลองของ AXIS เชื่อมต่อสำเร็จ (รายละเอียด §6)
**P:** อนุมัติ Phase 2 (เพิ่ม config ใน `opencode.jsonc`) หรือไม่ก็ได้; ขั้นต่อไปคือปรับ pre-send gate ของ Sales ด้วยแนวคิดที่ลอกได้อย่างปลอดภัย

---

## 2. ข้อเท็จจริงจากแหล่งต้นทาง (ตรวจ 2026-12-07)

| # | ข้อ | ผล | วิธีตรวจ |
|:-:|:--|:--|:--|
| 1 | License | **AGPL-3.0-only** | `LICENSE`, `pyproject.toml` |
| 2 | ชื่อ | Sellbird (เดิม Harvey) | README + `harvey/` package |
| 3 | เวอร์ชัน | **0.5.0 (beta)** | `pyproject.toml` |
| 4 | Python | `>=3.11` | `pyproject.toml` |
| 5 | ขนาด/ทดสอบ | ~25 MB · 235 ไฟล์ .py · **2,254 tests** | `du`, `find`, `grep -rn "def test_"` |
| 6 | MCP tools | **56 advertised ที่ runtime** (51 `@server.tool()` + workspace variants) | `tools/list` จาก AXIS client (สไลด์บอก ~40) |
| 7 | Skills/ความรู้ | **18 ไฟล์ Markdown** ใน `skills/` + mapping skill→agent | `skills/README.md` |
| 8 | Prompts | 4 (`scout`, `writer`, `handler`, `system`) | `prompts/` |
| 9 | Stars/Forks | **8,856 / 1,870** (สไลด์บอก 8.9k/1.9k ≈ ถูก) | GitHub API |
| 10 | Open issues | 136 | GitHub API |
| 11 | Extension point | entry point `sellbird.extensions` (route/tick/cli/send-rule/headers) โดยไม่ fork | `sellbird/extensions.py`, `docs/extensions.md` |
| 12 | สถาปัตยกรรม | MCP (stdio) → dashboard loopback ด้วย agent-token · `agent_policy.py` allowlist ฝั่ง server | `mcp_server.py`, `agent_policy.py` |
| 13 | หลักการเขียนเอเจนต์ | "ถ้าใช้โค้ดล้วนตัดสินได้ อย่าเปลือง model" — gate/dedupe/queue เป็น deterministic | README + `gate.py` |

**ข้อที่สไลด์กล่าวแต่ยังยืนยันจาก clone ไม่ได้:** จำนวน commits, สถานะ license ของเวอร์ชัน ≤0.3 (ต้องดู history/tags จึงยืนยันได้) — บันทึกว่า "ยังไม่ยืนยัน" ไม่ใช่ "จริง"

---

## 3. จุดร่วมกับ Sales และ CMO ของเรา

| แนวคิด | Sellbird | ของเรา (Sales/CMO MCP) | ช่องว่างที่ควรปิด |
|:--|:--|:--|:--|
| **Pre-send gate** | 529 บรรทัด: DNC matching, NFKC + invisible chars, merge tags หลายรูปแบบ, banned phrases, links ≤1, body ≤220 words | `sales_pre_send_check`: email verified, subject/body present, ≤80/≤1200 chars, merge tags, banned phrases, links ≤2, opt-out | DNC, unicode normalization, merge-tag variants, links ≤1, word cap |
| **Signals** | ~30 signal codes จากเว็บ (HIRING_ROLE, RUNNING_GOOGLE_ADS, NO_ONLINE_BOOKING, …) + playbook | `sales_signals()` อ่าน catalog ที่ Owner ยืนยัน (`sales/signals.json`) | schema observation (code, value, observed_at, source URL) |
| **ICP fit score** | 0–100 ถ่วงน้ำหนัก (sector 20 · decision maker 30 · reachable 25 · buying signal 25) | `sales_deal_health` ต่อดีล | company-fit score ที่อธิบายเหตุผลได้ |
| **Discovery** | collectors (OpenStreetMap ฟรี, อ่านเว็บฟรี) | ไม่มี | ใช้ Sellbird ผ่าน MCP ก่อน |
| **Pipeline/CRM** | companies · prospects · conversations · outbox | `sales/pipeline.json` + append-only activity | map เข้ากันเมื่อใช้จริง |
| **Approval/HITL** | outbox + agent token + allowlist (approve/send = คนเท่านั้น) | handoff governance + human approval + COO inbox | แนวคิดเดียวกันแล้ว |
| **Skills ความรู้** | 18 md แยกตาม agent | `skills/@axis` + profiles 22 | mapping แผนก→skill ที่ประกาศชัด |
| **CMO/Social** | `posting_to_social`, `social.py`, mentions | `cmo_brand_guide`, `cmo_campaign_plan`, `cmo_channel_health`, `cmo_seo_checklist`, `cmo_experiment_log` | reply/inbound taxonomy, social playbook, offer strategy |
| **Loop/heartbeat** | heartbeat 15 นาที: budget → decide → act → log | `loop_runner` 4 loops | pattern เดียวกัน |

**สรุปจุดร่วม:** สถาปัตยกรรมความคิดเหมือนกัน (agent ห่อเครื่องมือ, deterministic ก่อน LLM, คนอนุมัติสุดท้าย) ต่างกันที่ Sellbird เน้น *outreach execution* ส่วนเราเน้น *องค์กร + หลักฐาน + ภาษาไทย*

---

## 4. ใช้ของเขา หรือ สร้างเอง

เกณฑ์: License · Maintenance · Thai fit · Control · Time to value

| องค์ประกอบ | ใช้ของเขา | สร้างเอง/ยืมแนวคิด | เหตุผล |
|:--|:--:|:--:|:--|
| Discovery/export รายชื่อ | ✅ | | ฟรี OSM + อ่านเว็บ, ไม่ต้อง copy โค้ด, AGPL อยู่ที่ process ของเขา |
| Dashboard/cards | ▲ | | ใช้ในแอปของเขาได้ แต่ดูผ่าน MCP ใน OpenCode ได้ |
| Sending/reply handling | ▲ | | ใช้ได้เมื่อ Owner ตั้งใจส่งอีเมลจริง (ต้องมี mailbox + verifier) มิฉะนั้นไม่จำเป็น |
| Pre-send gate | | ✅ | ของเรามี D1–D4 แล้ว; เพิ่ม DNC/unicode/variants จากแนวคิด |
| Signals + ICP fit | | ✅ | ต้องเป็น signal ไทย (LINE, Shopee ranking, TikTok Shop) ที่เขาไม่มี |
| Skills ความรู้ไทย | | ✅ | นี่คือ moat (Thai sales/CMO/marketing) |
| Extension สำหรับตลาดไทย | ▲ | | เขามีจุดต่อขยาย; แต่ extension เป็น trusted code ใน process เดียวกัน → ต้องทบทวนสิทธิ์ AGPL ก่อนแจก |
| Brain provider (Phase 3 ของสไลด์) | ❌ | | ซับซ้อน บำรุงยาก ไม่ต้องทำตอนนี้ |

**คำตอบ:** ใช้ของเขาที่ **discovery + dashboard** · สร้างเองที่ **knowledge, signals, gate** · ยังไม่ทำ fork หรือ brain provider

---

## 5. แผนงาน

| Phase | งาน | เส้นชัย | สถานะ |
|:--|:--|:--|:--|
| **0** | ตรวจแหล่งต้นทาง + เปรียบเทียบ + ทดลอง | เอกสารนี้ | ✅ 2026-12-07 |
| **1** | Trial แบบไม่ผูกมัด: venv แยก + dashboard + MCP stdio ด้วย client ของเรา (ไม่แตะ `opencode.jsonc`) | tools/list และ tool อ่านได้ตอบจริง | ✅ 2026-12-07 (§6) |
| **2** | เพิ่ม MCP config เพื่อใช้ใน session จริง | ใช้งานประจำได้ | ✅ 2026-12-07 (Owner อนุมัติ; ใส่ใน global config ไม่ใช่ repo — ดู `docs/runbooks/SELLBIRD-MCP.md`) |
| **3** | ปรับของเรา: Sales gate (DNC, unicode, variants, links), signals schema, CMO reply taxonomy | test ผ่าน + D3 evidence | ⏳ แนะนำทำต่อ |
| **4** | Thai extension ของ Sellbird | ผ่านการทบทวน AGPL | ✅ 2026-12-07 v0.1 (send rule + thai-check; ใช้ภายในเท่านั้น) — `docs/plans/SELLBIRD-THAI-EXTENSION-v0.1.md` |

---

## 6. ผลการทดสอบกับ AXIS (2026-12-07)

| ขั้น | คำสั่ง | ผล |
|:--|:--|:--|
| ติดตั้ง | `python3 -m venv .venv && pip install -e .` | สำเร็จ (`import sellbird` ok) |
| รัน dashboard | `SELLBIRD_HOME=/tmp/opencode/sellbird-home sellbird dashboard --port 5599` | HTTP 200 ภายในไม่กี่วินาที |
| ต่อ MCP ด้วยโค้ดของเรา | `MCPStdioClient([.../python, "-P", "-m", "sellbird", "mcp"])` | **เชื่อมต่อสำเร็จ · 56 tools** |
| เรียก tool อ่านข้อมูล | `setup_status`, `today` | ตอบ JSON จริงจาก dashboard (checks, signals waiting) |
| ปิด | `pkill` dashboard | port 5599 ปิดแล้ว ไม่มี process ค้าง |

**ไม่ได้ทดสอบ:** การส่งอีเมล, approval flow, MCP cards บน UI, การใช้ token ของผู้ใช้
**สรุป:** integration point ใช้งานได้จริงโดยไม่ต้องแก้โค้ดของเขาเลย และไม่ต้องมี mailbox

---

## 7. ข้อควรระวัง

1. **AGPL-3.0** — ใช้เป็น process แยกได้; ห้าม copy โค้ดเข้า repo เรา; ถ้า distribute/ให้บริการ hosted ต้องเปิดส่วนที่แก้
2. **Deliverability** — cold email ไทยต้องมีโดเมน+warmup+verifier; เราไม่ควรลงทุนจนกว่าจะมีเหตุผล
3. **LinkedIn automation** เสี่ยง ToS ของ LinkedIn
4. **Beta** v0.5.0 เคลื่อนเร็ว; fork ต้องตาม upstream
5. **Extension = trusted code ใน process** ของ Sellbird; ถ้าแจกต้องตรวจผลของ AGPL

---

## 8. ขั้นต่อไปที่แนะนำ

1. Owner อนุมัติ **Phase 2** (config) หรือไม่ก็ข้ามไปทำ **Phase 3** (ปรับ gate/signals ของเรา)
2. Phase 3 ข้อแรก: อัปเกรด `sales_pre_send_check` ด้วย DNC + unicode normalization + merge-tag variants + links ≤1 + word cap (แนวคิดเท่านั้น) พร้อม tests
3. ข้อสอง: signals observation schema (`code`, `value_text`, `value_num`, `observed_at`, `source_url`) + Thai signal catalog
4. ใช้ `/pdca` วัดว่า Phase 3 ลด rework / เพิ่ม gate ที่จับของจริงได้กี่เคส

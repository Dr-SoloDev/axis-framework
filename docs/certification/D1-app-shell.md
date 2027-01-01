# D1 — SoloCorp App Shell (`solocorp_app/`)

> **Status:** scope + boundary document (D1). No implementation claim here.
> **Maker:** CEO (เทอโบ) · **Checker:** independent agent/Owner — never the maker.
> **Date:** 2027-01-01 · Roadmap: `docs/plans/SOLOCORP-APP-SHELL-ROADMAP-v1.0.md`

## 1. งานคืออะไร

Application shell แบบ local-first ที่ผู้ใช้เปิดจากเบราว์เซอร์ (`http://127.0.0.1:8766`) แล้วบริหารองค์กร AI จากที่เดียว:

- Home / C-Suite summary — Strategic Insight สั้นกระชับ
- Chat กับ CEO (`runtime.py::run_ceo_turn`)
- Module Registry — เห็น health, เปิด/ปิดแผนก
- Provider Settings · Task Queue · Live events (SSE)
- ต่อยอด Phase 2–4: Department MCP Hub, Approval Gate, Bus Dashboard

ไม่ใช่: cloud service, multi-user SaaS, หรือช่องทางส่งข้อความออกภายนอก

## 2. ทำไมต้องเป็น agent/app shell ไม่ใช่ script

- ผู้ใช้ต้อง **เห็นสถานะแล้วตัดสินใจ** (เปิด/ปิด module, อนุมัติ draft) — script ตอบไม่ได้
- ต้องมี **จุดเดียวที่บังคับ policy**: approval ก่อน dispatch, การซ่อนรายละเอียดลง Data Layer, audit ทุก action ของมนุษย์
- ต้อง **ปฏิเสธได้**: ไม่เปิด module ที่ไม่ healthy, ไม่ส่งออกนอกเครื่องใน v1, ไม่เขียนนอก `~/.local/share/solocorp/`

## 3. ตัวไหน + เครื่องมืออะไร

| ส่วน | ไฟล์ |
|:--|:--|
| Entrypoint | `solocorp_app/__main__.py` → `cli.py` |
| HTTP app | `solocorp_app/app.py`, templates ใน `solocorp_app/templates/` |
| CEO loop | `solocorp_app/runtime.py`, `ceo_loop.py` |
| Registry | `/api/modules` + `config/module-registry.json` |
| Provider | `solocorp_app/provider.py`, `config/provider.json` (+ secret ภายนอก git) |
| Live | `solocorp_app/live_events.py` |
| Cost | `solocorp_app/cost.py` |
| Security | `solocorp_app/auth.py`, `security.py`, `token*.py` |

## 4. ขอบเขตสิทธิ (hard stop)

- **อ่าน:** repo, `config/`, MCP ที่เปิดใช้
- **เขียน:** `~/.local/share/solocorp/` (ข้อมูลผู้ใช้) + repo เฉพาะผ่าน MCP tools ที่มี guard
- **ห้าม:** ส่งข้อความ/อีเมล/คำสั่งซื้อขายจริง · telemetry/cloud sync · เขียน secret ลง tracked file · ทำงานแทน MCP ที่ approve/send
- Phase 3 v1: ปุ่ม "Approve" = บันทึกอนุมัติเท่านั้น (Owner ยืนยัน 2027-01-01)

## 5. เส้นชัยของงานนี้

| ด่าน | ผ่านเมื่อ |
|:--|:--|
| D2 | app shell รันได้จริง: เปิด UI → สั่งงาน 1 งานผ่าน CEO turn → ได้ artefact; มี test ที่รันซ้ำได้ (pytest) exit 0 |
| D3 | ตาราง ≥20 งานจริง (expected ก่อนรัน, actual, root cause ทุก failure) ครอบ home/chat/registry/provider/tasks/error/restart/boundary/refusal · ไม่ cherry-pick · ผู้ตรวจอิสระเซ็น |
| D4 | runbook ติดตั้ง→ใช้งาน→ตรวจผล รับรองครบ **3 OS: Linux, Windows, macOS**; ผู้ตรวจอิสระเดินตามแล้วได้ผลเดิม |
| Real E2E | Content Module กับ vendor จริง (Owner อนุญาตใช้ credit) → ไฟล์จริง + SHA256/ffprobe + publish gate + approval record |

**สถานะ default ของทุกด่าน = ยังไม่ผ่าน** จนกว่าจะมีหลักฐาน attach ใน `bus/evidence/`

# CCP-01 — ไทม์ไลน์ G0–G3 (6 สัปดาห์)

**โครงการ:** Content Companion Pilot · **เริ่ม:** 1 ธ.ค. 2026 · **จบ:** 9 ม.ค. 2027

| Gate | วันที่ | สิ่งที่ต้องส่ง | ผ่านเมื่อ |
|:--|:--|:--|:--|
| **G0** | **5 ธ.ค. 2026** | Charter, ADR, tool allowlist, student spec, questionnaire, user scenarios, QA template, CLA/redaction | เอกสารครบ · CLA เริ่ม · **ยังไม่เขียนโค้ด** |
| **G1** | **19 ธ.ค. 2026** | MCP handshake + `create_video_script` + `save_human_edited_artifact` + `design_visual_prompt` demo | Demo รันได้ · artifact อยู่ใน Vault · test table เริ่ม · ไม่มี finance |
| **G2** | **2 ม.ค. 2027** | Gate panel + task tracking + P1 security fixes + assert tests + CI + runbook | Gate ตรงกับ direct call · **0 publish** · CI เขียว · 0 P1 |
| **G3** | **9 ม.ค. 2027** | User test 3 คน + decision memo | 3/3 ผ่าน · หลักฐานครบ · ตัดสิน A/B/C |

## ตารางรายสัปดาห์

| สัปดาห์ | วันที่ | งานหลัก |
|:--:|:--|:--|
| 0 | 1–5 ธ.ค. | G0: เอกสาร, CLA, spec, questionnaire |
| 1–2 | 8–19 ธ.ค. | MCP client + script + visual prompt |
| 3–4 | 22 ธ.ค.–2 ม.ค. | Gate panel + task + security/CI (มี buffer ปีใหม่) |
| 5 | 5–9 ม.ค. | User test + decision memo |

## จังหวะการทำงาน

- **จันทร์ 30 นาที:** standup — สัปดาห์ก่อน / สัปดาห์นี้ / blockers
- **ศุกร์ 15 นาที:** demo + evidence update
- **ศุกร์:** dashboard 5 บรรทัดถึง CEO
- **ทุก gate:** written memo + หลักฐาน

## หมายเหตุ

- **G0 เลื่อนได้** หากต้องรอผู้ปกครอง/CLA — ไม่กระทบแผนหลัก
- ทำงานบน branch `pilot/content-companion` · **ไม่ merge เข้า main**
- หลักฐานเก็บที่ `bus/evidence/pilot-content-companion/`

# D3 — axis-on-opencode (2026-12-15)

> ผู้ทำ: @engineering-changful · loop สุดท้ายก่อนพัก · Owner อนุมัติลุย D3 แล้ว
> วิธี: รันจริงทุกงาน ไม่ cherry-pick · สถานะ default = NOT PASSED จนกว่ามีหลักฐาน
> uncommitted (CEO รวม commit+push ท้ายทีเดียว)

- Branch: `tmp/sync-e19c313` · HEAD `18318ad`
- busd: `http://127.0.0.1:8099` · version `0.6.2` · uptime 16557s ตอนวัด

## ตาราง 20 งาน

| # | งาน | คาดว่าได้อะไร | ได้จริงอะไร | ผล | พังเพราะอะไร (root cause) |
|:-:|-----|-------------|-------------|:--:|--------------------------|
| 1 | ไฟล์ `00-INDEX.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (ประตูบานเดียว 7 บท) | ✅ | — |
| 2 | ไฟล์ `01-install.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (จุดติดตั้งอย่างเดียว) | ✅ | — |
| 3 | ไฟล์ `02-bus.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (จุดเปิด busd พอร์ต 8099) | ✅ | — |
| 4 | ไฟล์ `03-mcp-wiring.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (side-by-side เก่า+ใหม่) | ✅ | — |
| 5 | ไฟล์ `04-features.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 34 บรรทัด · ## 1–5 ครบ + ตารางแผนที่ฟีเจอร์→MCP | ✅ | — |
| 6 | ไฟล์ `05-daily-ops.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (เริ่ม→ส่ง→ปิด) | ✅ | — |
| 7 | ไฟล์ `06-restart-troubleshoot.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (3 อาการ→คำสั่ง→exit) | ✅ | — |
| 8 | ไฟล์ `07-faq.md` มีครบ + 5 ข้อครบ | ไฟล์มี + หัวข้อ ## 1–5 ครบ | 25 บรรทัด · ## 1–5 ครบ (ตอบสั้น+ชี้กลับบทหลัก) | ✅ | — |
| 9 | D2 mini-agent 97 บรรทัดรัน 6/6 | `scripts/verify-axis-on-opencode-d2.py` 6/6 exit 0 | `6/6 checks passed` exit 0 (files-complete, d1-sections, index-links, no-code-fences, no-code-body, config-ok) · 97 บรรทัดจริง | ✅ | — |
| 10 | validate-opencode-config OK | `scripts/validate-opencode-config.py` result OK exit 0 | `result: OK` exit 0 (8 checks PASS: skills-paths, collisions, manifest, description, agents-coverage, permission-lint, permission-actions, deploy-qa-gate) | ✅ | — |
| 11 | catalog legal-new connected | `opencode.jsonc` มี `legal-new` พร้อมใช้ | มี `legal-new` type local · cmd `axis-legal-mcp/.venv/bin/python3 mcp_server.py` · `disabled: false` | ✅ | — |
| 12 | catalog sales-new connected | `opencode.jsonc` มี `sales-new` พร้อมใช้ | มี `sales-new` type local · cmd `axis-sales-mcp/.venv/bin/python3 mcp_server.py` · `disabled: false` | ✅ | — |
| 13 | smoke legal_department_info ok | เรียก `legal_department_info()` ได้ status ok | `{"status": "ok", "department": "legal", ... "restart_required": false}` exit 0 | ✅ | — |
| 14 | smoke sales_department_info ok | เรียก `sales_department_info()` ได้ผลกลับ | JSON กลับ (`department: sales`, control_rule + requires_human_review) exit 0 | ✅ | — |
| 15 | sales เก่า disabled:true | MCP `sales` เก่าถูกปิด (phase4) | `"sales": { ... "disabled": true }` ยืนยันใน `opencode.jsonc` | ✅ | — |
| 16 | busd /v1/health ok | `curl /v1/health` ตอบ status ok | `{"status":"ok",... "version":"0.6.2"}` exit 0 | ✅ | — |
| 17 | queue 0/0 | pending 0 + failed 0 | `pending: 0 failed: 0` (จาก health `queue_pending: 0, queue_failed: 0, queue_dead: 0`) | ✅ | — |
| 18 | registry D1 8/8 ลงแล้ว | `profiles/CERTIFICATION-REGISTRY.md` มีแถว axis-on-opencode 00–07 ครบ 8 | `grep -c axis-on-opencode` = 9 (แถว D1 8 แถว 00–07 + แถว D2 1 แถว) | ✅ | — |
| 19 | git log chain ครบ (e19c313→…→18318ad) | e19c313 เป็น ancestor ของ HEAD สายตรง | ❌ `merge-base --is-ancestor e19c313 HEAD` = NOT ancestor · worktree นี้มี commit เนื้อหาเดียวกันเป็น `94889e2` (message เดียวกับ e19c313) แล้วต่อสาย `0abf4e4→2b93330→…→18318ad` ครบ 11 commits | ❌ | worktree `tmp/sync-e19c313` ถูก sync แบบสร้าง commit เทียบเท่า (`94889e2` = เนื้อเดียวกับ `e19c313`) ไม่ใช่สายตรงจาก `e19c313` — chain เนื้อหาครบ แต่ hash สายตรงไม่ต่อ (CEO ตัดสินใจตอนรวม commit ว่าจะ rebase/merge อย่างไร) |
| 20 | no-code D1 ทุกไฟล์ | 8 ไฟล์ D1 ไม่มี code block / ไม่มีโค้ดจริง | `grep -l '```' docs/axis-on-opencode/*.md` = ไม่เจอ (D2 check `no-code-fences` + `no-code-body` PASS) | ✅ | — |

**สรุป: 19/20 PASS · 1 FAIL (ข้อ 19 สาย hash ไม่ต่อตรง แต่เนื้อหา chain ครบทดแทนด้วย 94889e2) — ไม่ cherry-pick ข้อที่พังออก บันทึกตรงนี้**

## คำสั่งรันซ้ำ (replay)

```bash
wc -l docs/axis-on-opencode/*.md
python3 scripts/verify-axis-on-opencode-d2.py; echo "EXIT:$?"
python3 scripts/validate-opencode-config.py; echo "EXIT:$?"
grep -A8 '"legal-new"\|"sales-new"' opencode.jsonc
timeout 30 /home/drsolodev/axis-legal-mcp/.venv/bin/python3 -c "import sys; sys.path.insert(0,'/home/drsolodev/axis-legal-mcp'); import mcp_server; print(mcp_server.legal_department_info()[:200])"
timeout 30 /home/drsolodev/axis-sales-mcp/.venv/bin/python3 -c "import sys; sys.path.insert(0,'/home/drsolodev/axis-sales-mcp'); import mcp_server; print(mcp_server.sales_department_info()[:200])"
curl -s -m 5 http://127.0.0.1:8099/v1/health
git log --oneline 94889e2..18318ad
grep -c "axis-on-opencode" profiles/CERTIFICATION-REGISTRY.md
grep -l '```' docs/axis-on-opencode/*.md || echo "no fences - GOOD"
```

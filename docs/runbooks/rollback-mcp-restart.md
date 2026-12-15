# Rollback Runbook — Path B: MCP Restart + Reconnect

> **SDLC ref:** `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §3.4 (EX-9 / EX-10)
> **Owner:** DevOps lead (config/MCP) — CTO รับผิดชอบรวม · Incident Commander ประสานเมื่อเกิดเหตุ (Q11, 2026-12-08)
> **Emergency authority:** ตาม Q2 (Owner 2026-12-08) — MCP reconnect/restart เป็นเส้นทางที่ไม่ทำลายข้อมูล; CEO on-call สั่งได้เองหลัง rehearsal แล้วแจ้ง Owner ทันที พร้อมหลักฐานก่อน/หลังและผู้สั่ง
> **Rehearsal:** 2026-12-08 — PASS (isolated generation ผ่าน `ModuleHost`). หลักฐาน `bus/evidence/2026-12-08/rollback-rehearsal/path-b/`

---

## 1. When to use

- MCP ตอบจากโค้ดเก่าหลังแก้โค้ด (`runtime.restart_required = true` / `runtime.status = "stale"`)
- MCP process ตาย / host mark failed และไม่ reconnect เอง
- หลัง rollback config/โค้ดแล้ว MCP ยังถือ generation เก่าอยู่
- หลักการ: MCP โหลดโค้ดครั้งเดียวตอน startup — แก้ไฟล์แล้ว process เดิมไม่เห็น

## 2. Prerequisites

1. **รู้รายชื่อ server ที่ต้อง reconnect** (ตรวจตาม directory ที่กำลังทำงาน):
   ```bash
   D=$PWD
   opencode api get "/api/mcp?location[directory]=$D"
   ```
   ตัวอย่าง server: `cto` · `departments` · `axis-status` · `central-bus` · `content-creator` (ดูของจริงจากคำสั่งข้างบน)
2. **dry run ก่อนเสมอ** — `scripts/restart-mcp.sh` (default = report only ไม่อ่าน/ไม่ฆ่า)
3. **ไม่มี tool call ค้าง / งาน MCP กำลังทำงาน** — generation เป็นของกลางกับ session อื่น
4. **เข้าใจผลของ option** (`scripts/restart-mcp.sh --help`):
   - `--stale-only` = เฉพาะ process ที่ 코드เก่ากว่า source ใน cwd ของตัวเอง
   - `--kill-pids 123,456` = ฆ่าเฉพาะ pid ที่ระบุ (targeted)
   - `--kill-dupe-sets` = server เดียวกันรันซ้ำใน realpath เดียวกัน → ฆ่าตัวเก่า เก็บตัวใหม่
   - `--yes` = ฆ่า **ทุก** axis_mcp process (รวม session อื่น)
5. **หลัง kill host ไม่ reconnect เอง** — ต้อง connect ทีละ server (ดู §3 ขั้น 3)

## 3. Steps

```bash
D=$PWD

# 1. dry run + บันทึกผล (read-only)
scripts/restart-mcp.sh | tee /tmp/rb-b-dryrun.txt

# 2. kill generation เก่า — เลือกแบบที่แคบที่สุดก่อน
scripts/restart-mcp.sh --yes --stale-only
#   หรือ scripts/restart-mcp.sh --kill-pids <pid,pid>
#   หรือ scripts/restart-mcp.sh --yes   (ทุก generation — ระวัง session อื่น)

# 3. reconnect ทุก server ที่ถูก kill (host ไม่ reconnect เอง)
for s in cto departments axis-status central-bus content-creator; do
  opencode api post "/api/experimental/mcp/$s/connect?location[directory]=$D"
done
opencode api get "/api/mcp?location[directory]=$D"

# 4. verify runtime freshness — เรียก *_department_info() ของ server นั้น
#    ต้องได้ runtime.restart_required = false และ runtime.status = "current"
#    (กลไก: axis_mcp/runtime_freshness.py)

# 5. tool call จริง 1 ครั้งต่อ server — ห้ามเชื่อแค่ process เริ่มใหม่
```

## 4. Verification (เกณฑ์สำเร็จ)

- [ ] ทุก server ที่ต้องใช้ = `connected` (ไม่ใช่ `failed`)
- [ ] `runtime.restart_required = false` / `status = "current"` (per-location)
- [ ] tool call จริงตอบผลถูกต้องอย่างน้อย 1 ครั้ง/server
- [ ] ไม่มี generation เก่าค้าง (`scripts/restart-mcp.sh` อีกรอบ = ไม่มี STALE / duplicate)
- [ ] busd ไม่ถูกแตะ (`scripts/restart-mcp.sh` ไม่แตะ busd)
- [ ] บันทึก **RTO ที่วัดจริง** + pid before/after + ผู้สั่งใน audit trail/evidence

**RTO อ้างอิงจาก rehearsal 2026-12-08 (isolated generation):** kill→tool ใช้งานได้ **1448.7 ms** (kill→reconnect→tool call สำเร็จ; `restart_required=false`; pid เปลี่ยน; process เก่าหาย) · **rehearsal 2026-12-15 (host real):** kill 1768 + connect 1445 = **3213 ms** (sum of kill+connect — ไม่ใช่ end-to-end RTO; tool call จริง PASS — ดู §8)

## 5. If it goes wrong (rollback จุดพลาด)

- **connect แล้วยัง `failed`** → ตรวจ log ของ server/process, ลอง connect ซ้ำทีละตัว; อย่าใช้ `--yes` ซ้ำระหว่างมีงานค้าง
- **host ยังคืน tool เก่า** → ตรวจ `scripts/restart-mcp.sh` ว่ามี generation เก่าใน location เดียวกันอีกไหม (ดู DUPLICATE/location) แล้ว `--kill-dupe-sets` หรือ `--kill-pids` แบบ targeted
- **kill ผิด/กระทบ session อื่น** → หยุด, แจ้ง CEO/IC, reconnect server ที่ 관련, บันทึก incident (SOP-05)
- **MCP ยังพังหลัง restart** → ตรวจ code rollback (path A) หรือรายงาน blocked พร้อม log; อย่าแก้โค้ด/ลบ process แบบกว้าง
- **ห้าม** ถือว่า process ใหม่ = สุขภาพดี — ต้องมี tool call จริง

## 6. Evidence ที่ต้องเก็บ

- dry-run output (`/tmp/rb-b-dryrun.txt` หรือ copy ใต้ `bus/evidence/<date>/`)
- pid ที่ถูก kill + pid ใหม่ (before/after)
- HTTP response ของ connect ทุกตัว + `/api/mcp` output หลัง reconnect
- tool call output 1 ครั้ง/server + `runtime` payload (`restart_required`, `status`)
- RTO (ms) · ผู้สั่ง/ผู้รัน · เวลา

## 7. What NOT to do

- ❌ ห้ามถือว่า kill แล้วจบ — host mark failed และ **ไม่ reconnect เอง** (`docs/STATUS.md`: incident 2026-11-30)
- ❌ อย่า kill busd — `scripts/restart-mcp.sh` ไม่แตะ busd อยู่แล้ว และห้ามขยายผลไป kill busd
- ❌ อย่ารัน `--yes` ระหว่างมีงานสำคัญของ session อื่นค้าง
- ❌ อย่าเชื่อ "process เริ่มใหม่" เป็นหลักฐานสุขภาพ — ต้องมี tool call จริง
- ❌ อย่าแตะ `.env`, secret, DB WAL/SHM

## 8. Rehearsal status / limits (ซื่อสัตย์)

- ✅ ซ้อมแล้ว 2026-12-08: isolated MCP generation (cfo_mcp ผ่าน `axis_mcp.module_host.ModuleHost` — lifecycle เดียวกับ app) → tool ทำงาน → kill → dead generation ไม่ตอบ → disconnect/connect generation ใหม่ → tool ทำงาน, `restart_required=false`, pid เปลี่ยน, cleanup ไม่มี process ค้าง — PASS, RTO 1448.7 ms
- ✅ **ซ้อมแล้ว 2026-12-15 — host-level reconnect จริง (`opencode api post .../connect`) บน host จริง โดยไม่แตะ session เดิม:** ใช้ location ชั่วคราว (worktree `/tmp/opencode/ex10-mcp-loc` จาก `origin/main` + session API) → host spawn MCP 10 ตัวของ location นั้น → `scripts/restart-mcp.sh --kill-pids 197095` (axis-status, 1768 ms, rc 0) → `/api/mcp` แสดง `failed` (host ไม่ reconnect เอง) → `opencode api post "/api/experimental/mcp/axis-status/connect?location[directory]=<temp>"` **1445 ms** rc 0 → new pid **198701** `connected` (old pid หาย) → **tool call จริงผ่าน host session** (`opencode run --session … --agent plan` เรียก `tools["axis-status"].axis_status(force=true)` → `axis.status/1` ok) — **PASS** · **sum of kill+connect durations = 3213 ms** (kill 1768 + connect 1445) — wall-clock ระหว่าง `t_kill0`→`t_reconnect1` = ~11.1 s เพราะมี gap ตรวจ `/api/mcp` ระหว่างนั้น; **ไม่ใช่ end-to-end RTO** (tool-call agent turn 18.4 s รวมเวลาโมเดล) · cleanup: session delete, kill 10 pids ของ temp, ลบ worktree/branch → procs กลับ 29 (`/data 10 · stellar-comet 10 · witty-otter 9`) หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/path-b/`
- ❌ ยังไม่ได้ซ้อม: kill generation ของ session ที่ Owner เปิดอยู่จริง (เลี่ยงโดยออกแบบ — ใช้ location ชั่วคราวแทน; กลไก pid/connect/tool เดียวกัน) · reconnect ครบ 10 servers พร้อมกัน (ซ้อมเฉพาะ axis-status)
- ℹ️ host ยังมี runtime location entry `/tmp/opencode/ex10-mcp-loc` ค้าง (API 200, ไม่มี procs/axis servers) — เป็น runtime state ของ host ไม่มีผลต่อ function (ไม่ได้แก้ `opencode.db` ด้วยมือ)
- หลักฐาน: `bus/evidence/2026-12-08/rollback-rehearsal/README.md` + `path-b/` (script `scripts/path_b.py`, `path-b-summary.json`, `restart-mcp-dryrun.txt`) · `bus/evidence/2026-12-15/rollback-rehearsal/README.md` + `path-b/`

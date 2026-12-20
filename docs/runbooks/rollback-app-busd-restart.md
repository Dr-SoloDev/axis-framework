# Rollback Runbook — Path C: App / busd Restart

> **SDLC ref:** `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §3.5 (EX-9 / EX-10)
> **Owner:** SRE lead (app/busd) — CTO รับผิดชอบรวม · Incident Commander ประสานเมื่อเกิดเหตุ (Q11, 2026-12-08)
> **Emergency authority:** ตาม Q2 (Owner 2026-12-08) — restart ที่ไม่ทำลายข้อมูล CEO on-call สั่งได้เองหลัง rehearsal แล้วแจ้ง Owner ทันที; rollback ที่กระทบข้อมูล/migration/การลบ ต้องรอ Owner อนุมัติ
> **Rehearsal:** 2026-12-08 — PASS (isolated plain processes; `bus/evidence/2026-12-08/rollback-rehearsal/path-c/`) · 2026-12-15 — PASS busd real process (`solocorp-bus.service`, RTO 1825 ms; `bus/evidence/2026-12-15/rollback-rehearsal/path-c/`) · **2026-12-20 — PASS app `:8766` real process (EX-10 closed, RTO 1044 ms; `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/`)**

---

## 1. When to use

- busd/app ต้องโหลด config/โค้ดที่ rollback แล้ว หรือ process ตาย/ค้าง
- app `:8766` หรือ busd `:8099` ไม่ตอบ health
- หลังแก้ config ที่ต้อง restart process (MCP/server อ่าน code ตอน start)
- **ไม่ใช่** วิธีแก้ข้อมูลเสียหาย/DB corrupt — ดู `docs/runbooks/registry-schema-rollback.md` และ SOP-05

## 2. Prerequisites

1. **ระบุ supervisor ปัจจุบันก่อนทุกครั้ง** — ห้ามเดา:
   ```bash
   systemctl --user show solocorp-bus.service -p MainPID -p ActiveState
   ps -eo pid=,args= | grep -E "central_bus\.main:app|solocorp_app" | grep -v grep
   ```
   MainPID ตรงกับ process จริง = อยู่ใต้ systemd; ถ้าไม่ตรง = nohup (`scripts/start-services.sh`) — ใช้วิธีเดียว ห้ามผสม
2. **บันทึก health ก่อน**: `curl -s http://127.0.0.1:8099/v1/health` (busd มีเฉพาะ route นี้ — **ไม่ใช่ `/health`**) และ app `http://127.0.0.1:8766/`
3. **ไม่มีงาน queue กำลังรัน** — `pipeline_executor` อาจใช้เวลาเป็นนาที; ตรวจ `queue_pending` / log
4. **รู้คำสั่งสตาร์ทจริง**: app = `python -m solocorp_app --port 8766`; busd = `.venv/bin/python -m uvicorn central_bus.main:app --host 127.0.0.1 --port 8099` หรือ `solocorp-bus.service`
5. **`scripts/restart-solocorp.sh` ใช้ได้ (B5 fixed `6994dac`, 2026-12-08):** restart busd ผ่าน systemd user unit `solocorp-bus` ก่อน → fallback nohup; `pkill` เฉพาะเมื่อส่ง `--yes` (ไม่ใส่ = exit 3 ไม่ฆ่า); wait `/v1/health` ≤30s และคืน exit code จริง; govctl/docker = status only · **ข้อจำกัด:** script แตะเฉพาะ busd (ไม่ restart app `:8766`) และ default repo `/data/projects/Lab-solocorp-os2.4` (override ได้ด้วย `SOLOCORP_REPO_DIR`) — ยังต้องเก็บ health/MainPID/RTO evidence เอง

## 3. Steps — กรณี busd อยู่ใต้ systemd

```bash
# 0. before
curl -s http://127.0.0.1:8099/v1/health | tee /tmp/rb-c-busd-health-before.json
systemctl --user show solocorp-bus.service -p MainPID -p ActiveState | tee /tmp/rb-c-busd-state-before.txt

# 1. graceful stop
systemctl --user stop solocorp-bus.service
curl -s -m 2 http://127.0.0.1:8099/v1/health || echo "stopped as expected"

# 2. start
systemctl --user start solocorp-bus.service

# 3. poll health ≤30s (precedent: ready ~2s)
for i in $(seq 1 30); do curl -sf http://127.0.0.1:8099/v1/health && break; sleep 1; done

# 4. verify
systemctl --user show solocorp-bus.service -p MainPID        # ต้อง ≠ before
curl -s http://127.0.0.1:8099/v1/health                     # status ok, version, rules_in_sync
```

### App (ถ้าต้อง restart ด้วย)

```bash
# 0. before
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8766/
# 1. stop process ตามที่ตรวจพบ (graceful TERM ก่อน)
# 2. start ด้วยคำสั่งจริง
python -m solocorp_app --port 8766 &
# 3. poll + verify
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8766/   # ต้อง 200
curl -s http://127.0.0.1:8766/healthz | tee /tmp/rb-c-app-health-after.json
```

### กรณี busd เป็น nohup (ไม่ใช่ systemd)

```bash
kill -TERM <pid>          # graceful ก่อน — ห้าม kill -9 เป็นทางแรก
bash scripts/start-services.sh
curl -sf http://127.0.0.1:8099/v1/health
```

### ทางเลือกแบบ script (busd เท่านั้น — B5 fixed `6994dac`)

`scripts/restart-solocorp.sh` ทำขั้น 0–4 ของ busd ให้อัตโนมัติ (systemd unit ก่อน → fallback nohup; `pkill` เฉพาะเมื่อ `--yes`; wait `/v1/health` ≤30s + exit code จริง) — ถ้าใช้ script นี้ **ยังต้องบันทึก health before/after, MainPID, RTO และ verify เอง**; script ไม่ restart app `:8766` และไม่แตะ MCP

## 4. Verification (เกณฑ์สำเร็จ)

- [ ] busd health `ok` ภายใน 30s · MainPID เปลี่ยน (≠ before) · `version` ถูกต้อง · `queue_pending` ไม่หายผิดปกติ
- [ ] app `:8766` ตอบ 200 (ถ้า restart) และ `registry_valid: true` / module counts ตรงก่อน restart
- [ ] state ใน DB ยังอยู่ (ถ้าเกี่ยวกับ fact/queue: อ่านค่าทดสอบซ้ำได้ค่าเดิม) — rehearsal ใช้ `POST /v1/facts` แล้วอ่านก่อน/หลัง restart = ค่าเดิม version เท่าเดิม
- [ ] ไม่มี traceback ใหม่ใน busd/app log (`journalctl --user -u solocorp-bus` หรือ `/tmp/central_bus.log`)
- [ ] บันทึก **RTO ที่วัดจริง** + MainPID before/after + ผู้สั่งใน audit trail/evidence

**RTO อ้างอิงจาก rehearsal 2026-12-08 (isolated plain processes):** busd restart **1049 ms** · app restart **1058 ms** · **rehearsal 2026-12-15 (systemd unit `solocorp-bus.service` จริง):** busd restart **1825 ms** (RTO health OK · exit 0 · MainPID 1191→201684 — ดู §8) · **rehearsal 2026-12-20 (app `:8766` real process):** app restart **1044 ms** (kill -TERM → `/healthz` ok · exit 0 · PIDs 1189888→1190741 — ดู §8)

## 5. If it goes wrong (rollback จุดพลาด)

- **health ไม่ขึ้นหลัง start** → ดู log tail (`journalctl --user -u solocorp-bus -n 50` / `/tmp/central_bus.log`), ตรวจว่ามี process ซ้อน (systemd + nohup) ยึด port อยู่ไหม → หยุดตัวซ้อน, start วิธีเดียว
- **MainPID เท่าเดิม / คำสั่ง stop ไม่มีผล** → ตรวจ supervisor ผิดอีกครั้ง; อย่า `kill -9` เป็นทางแรก (WAL กำลังเขียน = เสี่ยงข้อมูลเสีย)
- **app module state ไม่ตรงหลัง restart** → ตรวจ config (path A) + `ModuleRegistry().validate()`, อย่าแก้ registry state file มือ
- **ข้อมูลหาย/queue_pending ผิดปกติ** → หยุดทันที, escalate IC/CEO/Owner, เก็บ evidence, ตาม SOP-05 (incident post-mortem)

## 6. Evidence ที่ต้องเก็บ

- health-before / health-after JSON (busd + app)
- MainPID / pid before-after · supervisor state
- exit code ของ stop/start · log tail
- state persistence check (fact/module counts before-after)
- RTO (ms) · ผู้สั่ง/ผู้รัน · เวลา

## 7. What NOT to do

- ⚠️ `scripts/restart-solocorp.sh` ผ่าน B5 fix แล้ว (`6994dac`) — ใช้เป็นวิธี restart busd ได้ แต่ **ไม่ใช่หลักฐานสุขภาพเดี่ยว**: ต้องมี health JSON หลัง restart, MainPID, RTO; ห้ามใช้กับ app `:8766` (script แตะเฉพาะ busd) และระวัง `SOLOCORP_REPO_DIR` default ชี้ `/data/projects/Lab-solocorp-os2.4`
- ❌ ห้ามลบ/คัดลอก/แก้ `*.db-wal`, `*.db-shm` ด้วยมือ
- ❌ ห้าม `kill -9` เป็นทางแรก
- ❌ ห้าม restart ระหว่าง `pipeline_executor` กำลังประมวลผล task
- ❌ ห้าม start ซ้ำสองวิธีพร้อมกัน (systemd + nohup) → แย่ง port 8099
- ❌ อย่าแตะ `.env`, secret, MCP generations (คนละเส้น — ดู `rollback-mcp-restart.md`)

## 8. Rehearsal status / limits (ซื่อสัตย์)

- ✅ ซ้อมแล้ว 2026-12-08: busd 8793 + app 8791 บน isolated data root (`SOLOCORP_DATA_DIR`) — health ok → เขียน fact ผ่าน service → stop (graceful) → start → health ok, pid เปลี่ยน, fact ยังอยู่ค่า/version เดิม → app module counts เท่าเดิม — PASS, RTO busd 1049 ms / app 1058 ms
- ✅ **ซ้อมแล้ว 2026-12-15 — `solocorp-bus.service` systemd user unit จริง + real busd (`central_bus/bus.db`):** `bash scripts/restart-solocorp.sh --yes` (unit อยู่ใต้ systemd) → exit **0** · MainPID **1191 → 201684** (pid เปลี่ยน detected 227 ms, old pid หาย) · `/v1/health` ok หลัง restart **1825 ms** (RTO) · health before/after: `status ok`, `facts_count 255`, `queue_pending 0`, `version 0.6.2`, `rules_in_sync true` (uptime reset เป็น 1 ตามคาด) · journal: graceful stop → startup complete → uvicorn running, ไม่มี traceback/error · เงื่อนไขก่อนซ้อม: `queue_pending=0`, `loops_active=0`, ไม่มี loop_runner/executor รัน · หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/path-c/` (script `scripts/path_c.sh`)
- ✅ **ซ้อมแล้ว 2026-12-20 — app `:8766` real-process (EX-10 closed):** `nohup .venv/bin/python -m solocorp_app --port 8766` (production checkout, nohup plain process — no app systemd unit) → start → `/healthz` ok → graceful `kill -TERM` (rc **0**) → restart → health poll → restore stopped. **RTO = 1044 ms** (definition: T0 `kill -TERM` issued → `GET /healthz` returns JSON with `status`): stop **194 ms** + idle gap 62 ms + restart-launch→health ok **788 ms**; PIDs **1189888 → 1190741**; cold first start 1193 ms. State returns (before/after): `/healthz` `status ok` / `app_version 0.1.0` / `provider_state unconfigured` / `registry_valid true` / modules `{total:13, enabled:3, disabled:10, connected:0, error:0}` equal · `/api/modules` counts+registry+enabled-map equal (13) · `GET /` 200 · `GET /chat` 302 · pid changed · 0 log error/traceback lines. Pre-state app not running (`GET /` → 000), restored to stopped (`kill -TERM` rc 0, `:8766` closed); busd `:8099` untouched (MainPID 1205, `/v1/health` equal except uptime), `git status --short` 0 lines. Attempt 1 invalid timing (probe bug `C="000\n000"`; RTO 13532 ms invalid) kept under `attempt1-invalid-timing/`; only attempt 2's 1044 ms quoted. Limits: idle state only (`queue_pending 0`), read-only probes (`/`, `/chat`, `/healthz`, `/api/modules`), provider `unconfigured`, no in-flight task/DB-WAL scenario. Evidence `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/` (`rehearsal.md` sha256 `1ac80251e8e9a7c9e41b456bfee84c6ac03a15382eb3a70cbb4a339bbc8636c9` + `SHA256SUMS.txt`)
- ❌ ยังไม่ได้ซ้อม/ไม่ครอบคลุม: restart ระหว่างมี queue task (ห้าม), DB/WAL recovery scenario, provider-configured state (app rehearsal 2026-12-20 เป็น idle state + read-only probes; app `:8766` real-process ✅ ปิดแล้ว 2026-12-20)
- หลักฐาน: `bus/evidence/2026-12-08/rollback-rehearsal/README.md` + `path-c/` (script `scripts/path_c.sh`) · `bus/evidence/2026-12-15/rollback-rehearsal/README.md` + `path-c/` · `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/` (`rehearsal.md` + `SHA256SUMS.txt`)

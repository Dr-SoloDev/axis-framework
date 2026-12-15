# Rollback Runbook — Path A: Config Deploy

> **SDLC ref:** `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §3.3 (EX-9 / EX-10)
> **Owner:** DevOps lead (config/MCP) — CTO รับผิดชอบรวม · Incident Commander ประสานเมื่อเกิดเหตุ (Q11, 2026-12-08)
> **Emergency authority:** ตาม Q2 (Owner 2026-12-08) — CEO on-call สั่งได้เองเฉพาะเส้นทางที่ซ้อมแล้วและไม่ทำลายข้อมูล แล้วแจ้ง Owner ทันที · ถ้ากระทบข้อมูล/schema/migration หรือย้อนไม่ได้ → **รอ Owner อนุมัติเสมอ**
> **Rehearsal:** 2026-12-08 — PASS (isolated env). หลักฐาน `bus/evidence/2026-12-08/rollback-rehearsal/path-a/`

---

## 1. When to use

- profiles/config ใหม่ทำให้ agent/app โหลดไม่ได้ หรือ validation fail หลัง deploy
- แอปอ่านค่า config ใหม่แล้วทำงานผิด (เช่น `module-registry.json` เปิด/ปิด module ผิด)
- `docs/runbooks/registry-schema-rollback.md` ครอบ schema downgrade (`error_kind: downgrade`) — ใช้ runbook นั้นก่อน/ควบคู่
- **ไม่ใช้** กับ: การแก้ข้อมูลใน DB, migration ที่ไม่ reversible, หรือการลบ config (ดู §7)

## 2. Prerequisites

1. **รู้ commit ดี (baseline) และ commit ที่ deploy** — `git rev-parse HEAD`, `git log --oneline -5 -- <config-path>`
2. **working tree ปลอดภัย** — ถ้า dirty หลายไฟล์จากคนอื่น ต้องแยก/รอก่อน ห้าม revert ข้าม diff ของผู้อื่น (ดู STOPPED precedent `bus/evidence/2026-11-23/deploy-wave1/STOPPED-report.md`)
3. **backup ของ config** — `cp <config> <config>.rollback-bak` หรือ `.bak` ที่มีอยู่ก่อน config write (`docs/runbooks/registry-schema-rollback.md`)
4. **รู้ว่า config อยู่ที่ไหนจริง** — repo `config/...` vs data root (`SOLOCORP_DATA_DIR` / `~/.solocorp/...`) — แก้ผิดที่ = ไม่มีผล
5. **เครื่องมือ validate** — `python3 scripts/validate-soul-profiles.py` (profiles) · `python3 scripts/validate-opencode-config.py` (opencode config) · `ModuleRegistry().validate()` (registry) — หมายเหตุ: `export-codex-agents.py` ถูก archive ตั้งแต่ 2026-11-22 (`archive/multi-client/`; รันจาก repo root ไม่ได้เพราะ `ROOT` ชี้เข้า `archive/` และไม่มี `dist/codex`/`.codex`) → **ไม่ใช้ใน rollback นี้**

## 3. Steps

```bash
# 0. before — บันทึกหลักฐานก่อนแตะ (read-only)
git rev-parse HEAD | tee /tmp/rb-a-head-before.txt
git status --short
sha256sum <config-path> | tee /tmp/rb-a-config-before.sha256
cp <config-path> <config-path>.rollback-bak
curl -s http://127.0.0.1:8099/v1/health | tee /tmp/rb-a-health-before.json   # ถ้าเกี่ยวกับ bus

# 1. หา commit/การเปลี่ยนแปลงต้นเหตุ
git log --oneline -5 -- <config-path>

# 2. rollback — เลือกทางที่ตรงกับชนิด config
# 2a. repo config ที่ deploy ด้วย commit: revert แบบ targeted (ไม่ใช่ HEAD ตรง ๆ)
git revert --no-edit <bad-sha>
# 2b. config ใน data root (เช่น module-registry.json): restore จาก backup
#     cp <config-path>.rollback-bak <config-path>
#     (rehearsal 2026-12-08 ทดสอบทาง 2b: restore ไฟล์ใน isolated SOLOCORP_DATA_DIR)

# 3. validate ซ้ำ
python3 scripts/validate-soul-profiles.py
python3 scripts/validate-opencode-config.py
# (export-codex-agents.py ถูก archive 2026-11-22 — archive/multi-client/ ใช้จาก root ไม่ได้)
# ถ้าเป็น registry:
python -c "from axis_mcp.module_registry import ModuleRegistry as R; print(R().validate())"

# 4. ถ้า service/MCP อ่าน config ตอนเริ่ม — restart ตามเส้นทางที่เกี่ยวข้อง
#    ดู docs/runbooks/rollback-mcp-restart.md หรือ rollback-app-busd-restart.md
#    ( rehearsal A: app re-read registry ต่อ request — ไม่ต้อง restart; ห้ามถือว่าทุก config เป็นแบบนั้น )

# 5. verify
sha256sum <config-path>
git diff <baseline-sha> -- <config-path>        # ต้องว่างสำหรับ 2a
git status --short                              # ต้องเหมือนก่อนเริ่ม
curl -s http://127.0.0.1:8099/v1/health         # status ok (ถ้า bus เกี่ยวข้อง)
```

## 4. Verification (เกณฑ์สำเร็จ)

- [ ] validate ผ่าน (exit 0) และ config กลับเท่า baseline (sha256 ตรง / diff ว่าง)
- [ ] service/app health ok (bus: `/v1/health` — **ไม่ใช่** `/health`)
- [ ] `git status` เหมือนก่อนเริ่ม — ไม่มีไฟล์อื่นถูกแตะ
- [ ] ไม่มี traceback ใหม่ใน log ของ service ที่เกี่ยวข้อง
- [ ] บันทึก **RTO ที่วัดจริง** + ผู้สั่งใน audit trail/evidence

**RTO อ้างอิงจาก rehearsal 2026-12-08 (isolated env):** rollback-only **654 ms** · change→verified **1341 ms** (ตัวเลขนี้เป็นหลักฐานการซ้อม ไม่ใช่ SLA จนกว่า CTO/Owner จะกำหนด RTO ขั้นต่ำ — OQ4 ยังเปิด) · **rehearsal 2026-12-15 (real git tree):** revert-only **17 ms** (exit 0 · diff กลับเป็น baseline — ดู §8)

## 5. If it goes wrong (rollback จุดพลาด)

- **revert ผิด commit / revert แล้วพังเพิ่ม** → หยุดทันที, `git revert` commit ที่ revert ไปเพื่อกลับสู่สภาพก่อน rollback (เทียบ sha256/commit hash ที่บันทึกไว้), validate ซ้ำ; ถ้ายังไม่ชัด **escalate CEO/CTO** อย่าเดา
- **config อ่านไม่ได้หลัง restore** → restore จาก `.rollback-bak`/`.bak` ที่บันทึกไว้, ตรวจ `ModuleRegistry().validate()` เป็น `error_kind` อะไร แล้วไป `docs/runbooks/registry-schema-rollback.md`
- **service ไม่รับ config ใหม่** → ตรวจว่าอยู่ใต้ supervisor ใดก่อน (systemd vs nohup) แล้ว restart ตาม `rollback-app-busd-restart.md` หรือ `rollback-mcp-restart.md`; อย่า start ซ้ำสองวิธี
- **validation script เองพัง** → รายงาน blocked พร้อม stderr/exit code, อย่าข้าม validation

## 6. Evidence ที่ต้องเก็บ

- HEAD before/after (`git rev-parse HEAD`) · commit ที่ revert
- sha256 ของ config: before / after-change / after-rollback
- validate output + exit code · health JSON (before/after)
- RTO (ms) · ผู้สั่ง/ผู้รัน · เวลา · ลิงก์ evidence dir ใต้ `bus/evidence/<date>/`

## 7. What NOT to do

- ❌ `git checkout -- .` หรือ `git reset --hard` — ล้าง diff ของคนอื่น (`docs/runbooks/registry-schema-rollback.md`)
- ❌ ลบ config เพื่อ "reset" — ค่าเดิมของผู้ใช้หาย
- ❌ แก้ `_meta.schema_version` ด้วยมือให้เงียบ warning
- ❌ revert ขณะ tree dirty โดยไม่แยกของผู้อื่น
- ❌ ใช้ `git revert HEAD` แบบไม่ระบุ commit (SOP-04 เดิมเสี่ยง revert ผิด commit)
- ❌ แตะ `.env`, secret, DB WAL/SHM

## 8. Rehearsal status / limits (ซื่อสัตย์)

- ✅ ซ้อมแล้ว 2026-12-08: restore config ใน isolated data root + app เห็นค่าเดิม + health ok — PASS, RTO 654 ms
- ✅ **ซ้อมแล้ว 2026-12-15 — `git revert` บน git tree จริง:** worktree/branch ชั่วคราว (`rehearsal/git-revert-20261215` จาก `origin/main` `b98222f`, ไม่ใช่ `main`) → dummy change commit `8f3eed7` (เพิ่ม comment ใน `opencode.jsonc`) → `git revert --no-edit 8f3eed7` → commit `160970c` — **PASS**: exit code **0**, revert **17 ms**, sha256 `opencode.jsonc` กลับเท่า baseline (`a20aaae2…`), `git diff b98222f HEAD` ว่าง, `git status --short` ว่าง, `validate-opencode-config.py` exit 0 ก่อน/หลัง; ลบ worktree+branch หลังซ้อม · หลักฐาน `bus/evidence/2026-12-15/rollback-rehearsal/path-a/`
- ❌ ยังไม่ได้ซ้อม: revert บน working tree ที่ **dirty** (มี diff ของผู้อื่น), real deploy commit ที่มีผลกับ service, schema downgrade จริง (`registry-schema-rollback.md`)
- หลักฐาน: `bus/evidence/2026-12-08/rollback-rehearsal/README.md` + `path-a/` (scripts `scripts/path_a.sh`) · `bus/evidence/2026-12-15/rollback-rehearsal/README.md` + `path-a/`

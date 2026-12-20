# Rollback Rehearsal Policy (P4-5) — re-rehearsal & hash pinning

> **SDLC ref:** `PHASE4-PLAN-v0.2` §1.5 · `INT-20261215-02` spec v0.2 (AC-19..21) · FOUNDATION §7
> **Co-owners:** CTO + COO (policy) · implement: Engineering · SRE/DevOps (Q11)
> **Manifest:** `docs/runbooks/rehearsal-manifest.json` · **Validator:** `python3 scripts/validate-rehearsal-freshness.py`
> **Status:** active (2026-12-15)

## 1. Trigger — เมื่อไร rehearsal evidence เก่า (stale) ทันที

**แก้ runbook หรือ script หรือ config/gate/writer ที่ runbook เรียก → rehearsal evidence ของเส้นนั้น stale ทันทีทุกเส้นที่เกี่ยวข้อง**

- แก้ `docs/runbooks/rollback-config-deploy.md` · `rollback-mcp-restart.md` · `rollback-app-busd-restart.md`
- แก้ script ที่ runbook เรียก: `scripts/restart-mcp.sh` · `scripts/restart-solocorp.sh` · `scripts/start-services.sh` · `scripts/validate-soul-profiles.py` · `scripts/validate-opencode-config.py`
- แก้ **automation** ที่ผูกกับลูป: `scripts/sdlc-transition.py` · `scripts/validate-pr-intent.py` · `scripts/validate-security-veto-label.py` · `scripts/validate-rehearsal-freshness.py` (และในอนาคต `scripts/sdlc-gate.py` + `config/sdlc-loop.json`)
- external ref ที่ hash ไม่ได้ (systemd user unit `solocorp-bus.service`) → ตรวจตอน rehearsal และบันทึกใน evidence

## 2. Rule — ก่อนใช้จริงต้อง re-rehearse

- ก่อนใช้กับ automation หรือ CEO on-call rollback (Q2) ต้อง **re-rehearse บนงานทดลอง/ที่ชั่วคราว** (FOUNDATION §7.2 #4 — ห้ามแตะ production "เพื่อลอง")
- บันทึก **output · exit code · RTO (ms) · sha256** ของทุกไฟล์ที่ pin
- แก้ automation script (gate/writer) → ต้องมี **hook test red→green ใหม่ + dry-run ใหม่ + pinned sha self-check** ที่ gate + **COO sign-off ใหม่ก่อน re-enable** (N เดิม, signoff version ใหม่)
- อัปเดต `docs/runbooks/rehearsal-manifest.json` (`runbook_sha256`, `scripts[].sha256`, `automation[].sha256`, `rehearsal_date`, `evidence_dir`, `rto_ms`, `unrehearsed[]`) ใน commit เดียวกันหรือก่อน commit ที่แก้ไฟล์นั้น

## 3. Fail-closed — hash ไม่ตรง = stale = ห้ามใช้

- `python3 scripts/validate-rehearsal-freshness.py` → exit **0** fresh (พิมพ์ `unrehearsed` warnings) · exit **1** stale (hash mismatch / pinned file หาย) · exit **2** manifest หาย/อ่านไม่ได้/JSON เสีย/schema ผิด/usage
- hash ปัจจุบัน ≠ hash ที่ pin → **ห้ามใช้** rollback path นั้นจนกว่าจะ re-rehearse + อัปเดต manifest
- revert script → ต้องอัปเดต manifest ตาม (rehearsal rule) — validator จับ stale โดยเจตนา

## 4. Coverage — ครอบ automation เอง

- `automation` entries ใน manifest pin Phase 4 scripts ทั้ง 4 + `evidence_ref` (hook red→green อยู่ที่ `bus/evidence/sdlc-loop/phase4/<component>/hook-tests/`)
- N=1 gate (`scripts/sdlc-gate.py`) ต้องตรวจ pinned sha ของ gate+writer เทียบ manifest ก่อนทำงาน — ไม่ตรง = exit 2 (I2 — deferred to N=1, contract อยู่ใน `docs/runbooks/SDLC-PHASE4-FOUNDATIONS.md`)
- `config/sdlc-loop.json` `gates.<G>.enabled` default `false` — disable ทำได้ทันที (safe direction) และต้องบันทึก register note

## 5. Unrehearsed debt

- **app `:8766` real-process restart (EX-10) — CLOSED 2026-12-20:** rehearsal **PASS**, RTO **1044 ms** (kill -TERM → `/healthz` ok; PIDs 1189888→1190741; evidence `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/`); removed from manifest `unrehearsed[]` + route `rollback-app-busd-restart.md` (previously "หนี้ก่อน Phase 5" · OQ-P4-8 closed)
- ห้ามลบ `unrehearsed` entry โดยไม่มี rehearsal evidence ใหม่ที่ปิดหนี้จริง

## 6. ผู้ทบทวน / ผู้อนุมัติ

| บทบาท | หน้าที่ |
|:------|:--------|
| CTO + COO | co-owner ของ policy · COO independent verification ก่อนเปิด N |
| Engineering | implement + อัปเดต manifest + validator |
| SRE/DevOps | rehearsal ตาม Q11 (SRE = app/busd · DevOps = config/MCP) |

## 7. หลักฐาน

- rehearsal evidence อยู่ที่ `bus/evidence/<date>/rollback-rehearsal/` (Central Bus, gitignored — Q4) · manifest ชี้ `evidence_dir`
- หลักฐาน automation hooks: `bus/evidence/sdlc-loop/phase4/<component>/hook-tests/` + `SHA256SUMS.txt`
- retention: 90 วันชุดเดียวกับ audit trail (Q12)

*Phase 4.0 — INT-20261215-02 · spec v0.2 (approved 2026-12-15)*

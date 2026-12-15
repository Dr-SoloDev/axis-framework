# NEXT — ค้างอยู่ตรงไหน เริ่มต่อตรงไหน

> อัปเดตทุกครั้งก่อนเลิกงาน อ่านทุกครั้งตอนเริ่มงาน (`/bootstrap` แล้วเปิดไฟล์นี้)
> กฎ: สั้น ตรงจุด มี commit hash + คำสั่งรันต่อเสมอ

## 🪪 RESUME CARD — 2026-12-15 (session: Phase 2 → 3 → 4.0)

| | |
|:--|:--|
| `origin/main` | **`9f8a63a`** (Merge PR #230 — Phase 4.0 foundations) — tree clean |
| Gate state | **Phase 2 (EX-1..EX-12) ✅ ปิดครบ** · **Phase 3 manual loop `INT-20261215-01` ✅ G0→G8 closed** · **Phase 4.0 foundations `INT-20261215-02` ✅ G0→G8 closed** |
| Next big step | **N=1 — automate G5 gate** (`scripts/sdlc-gate.py g5` · hook tests red→green · M1 gate-side · I2 pinned sha self-check · I6 facts binding · I3 required-check equality · I4 register+COO sign-off) |
| Gate config | `config/sdlc-loop.json` — **ทุก `gates.*.enabled=false`** (ยังไม่เปิด automate จน N=1 ผ่าน COO sign-off) |
| Register | `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=0 merged; N=1 รอ |
| Evidence (Central Bus, gitignored) | `bus/evidence/sdlc-loop/INT-20261215-01/` (9 transitions + logs + SHA256SUMS) · `bus/evidence/sdlc-loop/INT-20261215-02/` (9 transitions G0–G8 · validate exit 0 · logs · records) · `bus/evidence/sdlc-loop/phase4/` (plan v0.1/v0.2 · COO review · CEO decision · REGISTER) |
| Test trust | Policy ACTIVE · 7 locked tests · baseline `bus/evidence/2026-12-15/qa-baseline-2c966bd.json` (point-in-time — refresh ก่อนอ้าง "วันนี้") |

**คำสั่งเริ่มงาน:**
```bash
bash scripts/worktree-setup.sh --fix-only      # worktree ใหม่ยังไม่มี .venv → symlink เข้า project .venv
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/ central_bus/tests/ --tb=short --no-header -q   # baseline main 9f8a63a (CI 9/9 pass)
python3 scripts/sdlc-transition.py validate --intent-dir /data/projects/Lab-solocorp-os2.4/bus/evidence/sdlc-loop/INT-20261215-02
```
**Ops:** หลังแก้ `opencode.jsonc` → `bash scripts/restart-mcp.sh --yes` แล้ว host ไม่ reconnect เอง → `opencode api post "/api/experimental/mcp/<s>/connect?location[directory]=$PWD"` · worktree ต้องมี `.venv` symlink

## ✅ ปิดแล้ว 2026-12-15 (session นี้ — PRs merged)

| งาน | PR / commit |
|:--|:--|
| preflight false positive (absolute foreign venv) | #224 `db32287` |
| E1 kit dual-track (มนุษย์ + AI ผู้ช่วย) + OpenCode/App paths + CEO ruling Q1–Q3 | #225 `07451ec` |
| EX-3 B1 regression tests (red→green evidence) | #226 `36581b1` |
| SDLC PHASE2 doc sync — B1–B4 fixed, EX-1/2/3 ปิด, OQ2/OQ3 resolved | #227 `35a06d9` |
| EX-8 red→green บังคับใน plan.md + ตัวอย่าง retrospective | #228 `6cf03ef` |
| Test hygiene — `TestJsonlBackwardCompat` hermetic | #229 `9f445a1` |
| Phase 4.0 foundations (writer/validator · review-record · veto hook · PR intent check · re-rehearsal) | #230 `9f8a63a` |

**SDLC loop evidence:** `INT-20261215-01` (Phase 3) และ `INT-20261215-02` (Phase 4.0) — G0→G8 ครบทั้งคู่ · transitions validate exit 0 · bootstrap normalize + backups อยู่ใน `logs/`

## 🔴 ค้างจริง / ต่อไป

### Phase 4 — N=1..N=5 (transition automation)
- **N=1 = G5 (test→review)** — intent ถัดไป (เช่น `INT-20261215-03`): `scripts/sdlc-gate.py g5` + hook tests red→green + M1 gate-side forced-attempt + I2 pinned sha self-check (exit 2) + I6 facts binding + I3 required-check equality vs branch protection + I4 register/COO-SIGNOFF → เปิด `gates.G5.enabled=true`
- N ลำดับถัดไป: **G5 → G4 → G6 → G3 → G2** (ห้าม G7/G8 — human gate/deploy ยัง manual)
- อ่าน `bus/evidence/sdlc-loop/phase4/PHASE4-PLAN-v0.2-2026-12-15.md` §3 (G5 design) + §4 (done checklist) ก่อนเริ่ม

### Follow-ups (จดไว้ ไม่ block N=1)
- **Hermeticity finding:** full suite ยังทิ้ง `bus/queue/{high,normal}.jsonl` จาก **tests อื่น** (ไม่ใช่ TestJsonlBackwardCompat) — ตรวจ/แก้ (QA/Engineering)
- เอกสารที่ pin sha ต้อง **snapshot ณ เวลาอนุมัติ** (lesson: plan v0.3→v0.5 / intent closed ทำให้ SHA mismatch) — เขียนใน runbook/register แล้ว
- EX-7 lock-diff gate = PR-only (push to main ไม่ผ่าน label gate) · EX-6 baseline point-in-time · EX-10 path A/B ไม่มี script แยก
- OQ4 RTO ขั้นต่ำ (CTO เสนอ) · OQ5 coverage scope/target (Owner) · app `:8766` real-process rehearsal ก่อน Phase 5
- Q12 นโยบายลบจริง/การเข้าถึง · Q7 automation ทบทวน `Axis.md` · Q4 สำเนา git ของ evidence
- Product: E1 outsider test (ยังไม่มีคนนอก) · app-shell D3/D4 · Concat render proof · provider coverage 1 vendor

## 📁 ที่เก็บของจริง
- Current state SSOT: `docs/STATUS.md`
- SDLC plans: `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` · `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` · `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`
- Phase 4 plan: `bus/evidence/sdlc-loop/phase4/PHASE4-PLAN-v0.2-2026-12-15.md`
- Phase 4 register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md`
- Test trust: `docs/plans/TEST-TRUST-POLICY-v1.0.md` · `tests/locked-tests.txt`
- Rollback runbooks: `docs/runbooks/rollback-{config-deploy,mcp-restart,app-busd-restart}.md` · `ROLLBACK-REHEARSAL-POLICY.md` · `rehearsal-manifest.json`
- Loop tooling: `scripts/sdlc-transition.py` · `config/sdlc-loop.json` · `config/sdlc-identities.json` · `docs/templates/loop/review-record.*`
- Rung 1: `docs/rung1/OUTSIDER-KIT.md` · `AGENT-BRIEF.md` · `E1-OUTSIDER-CRITERIA.md` (§9 approved)

# NEXT — ค้างอยู่ตรงไหน เริ่มต่อตรงไหน

> อัปเดตทุกครั้งก่อนเลิกงาน อ่านทุกครั้งตอนเริ่มงาน (`/bootstrap` แล้วเปิดไฟล์นี้)
> กฎ: สั้น ตรงจุด มี commit hash + คำสั่งรันต่อเสมอ

## 🪪 RESUME CARD — 2026-12-20 (session: N=3 G6 gate → ENABLED + dogfood closed)

| | |
|:--|:--|
| `origin/main` | **`28e9fd7`** (Merge PR #241 — N=3 G6 dogfood closure; brain PR เพิ่มตามหลัง) — tree clean |
| Gate state | **N=1 G5 ✅ · N=2 G4 ✅ · N=3 G6 ✅ enabled (PR #240 `b9c859b`, enabling `b38ed57`) + dogfood `INT-20261219-02` G0→G8 closed** (9 transitions · validate exit 0 · cursor closed) |
| Gate config | `gates.G4.enabled=true` · `gates.G5.enabled=true` · `gates.G6.enabled=true` (min_reviewers 1 · required_checks 4 · required_evidence 7) · `G7/G8=false` (human gates) |
| Next big step | **N=4 = G3 (plan → build)** — structural only: assessment ต้องระบุ "structural only — judgment ยังเป็นของ Product/CTO/CyberSec" · gate ห้ามสร้าง/ตีความ verdict · accepted-risk P4-3 evaluate ใหม่ · COO sign-off |
| Register | `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=3 ENABLED/MERGED + COO-SIGNOFF (`ea024ba8…`) + dogfood closed |
| Evidence (Central Bus, gitignored) | `bus/evidence/sdlc-loop/INT-20261219-02/` (9 transitions · records · logs · SHA256SUMS) · `phase4/G6/` (`hook-tests/` · `coo-review-2026-12-19.md` `ea024ba8…` · snapshots) |

**คำสั่งเริ่มงาน:**
```bash
bash scripts/worktree-setup.sh --fix-only
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/ central_bus/tests/ --tb=short --no-header -q
python3 scripts/sdlc-transition.py validate --intent-dir /data/projects/Lab-solocorp-os2.4/bus/evidence/sdlc-loop/INT-20261219-02
```

## ✅ ปิดแล้ว 2026-12-19/20 (session นี้)
| งาน | commit / PR |
|:--|:--|
| N=3 G6 gate implement (red→green→docs) | PR #240 · red `85ccb07` → green `3f264b6` → docs `f31fd1e` |
| COO sign-off N=3 + enabling | review `ea024ba8…` · enabling `b38ed57` (G4+G5+G6=true) · align `0d13dcb` · merge `b9c859b` |
| Dogfood `INT-20261219-02` G0→G8 | PR #241 merge `28e9fd7` (head `561cd35`) · G4 `6e3c7463…` · G5 `dd3447c3…` · **G6 gate `642e975c…`** |
| Audit-log rule (G5 lesson) ใน FOUNDATIONS | PR #241 (docs sync + rule) |
| Brain | commit + PR นี้ (NEXT/session-log/ceo-memory) |

## 🔴 ค้างจริง / ต่อไป
- **N=4 = G3 (plan → build)** — remaining order: **G3 → G2** · ห้าม automate G7/G8 · N ทีละ 1
- **N=4 preconditions to check:** (a) assessment report ต้องระบุ **"structural only — judgment ยังเป็นของ Product/CTO/CyberSec"** + gate ห้ามสร้าง/ตีความ verdict (PHASE4-PLAN §2.3); (b) accepted-risk P4-3 evaluate ใหม่ (N=3 only จบแล้ว); (c) change control: แก้ scripts/sdlc-gate.py → gate flags G4/G5/G6 กลับ false ระหว่าง implement + re-rehearse/re-pin/COO sign-off ใหม่
- **Follow-ups:**
  - local `tests/test_mcp_diagnose.py::test_cli_json_exits_zero` แดงเมื่อ host มี duplicate axis_mcp processes (env-only; GitHub CI เขียว) → cleanup / hermetic test
  - reviewer capacity: role-reviewer identity มี 1 (`minimal-change-engineer`) → `risk: high` / min_reviewers≥2 fail-closed จนขยาย registry (Owner/CTO) — N=3 ใช้ declared-risk `standard` scope exception (COO O2)
  - F1–F8 residuals (facts freshness/TTL · workflow check-name spoof · app_id 15368 hardcode fail-closed · role-level identity)
  - เดิม: hermeticity `bus/queue` residue · EX-7 push-to-main gate · EX-6 baseline refresh · EX-10 path A/B scripts · OQ4 RTO · OQ5 coverage (Owner) · app `:8766` rehearsal ก่อน Phase 5 · Q12/Q7/Q4
  - Product: E1 outsider test · app-shell D3/D4 · Concat render proof · provider coverage 1 vendor
  - `docs/STATUS.md` ยังล้า — sync คราวหน้า

## 📁 ที่เก็บของจริง
- Current state SSOT: `docs/STATUS.md` (ล้า — ต้อง sync)
- SDLC plans: `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` · `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` · `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`
- Phase 4 register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` · plan v0.2 `/ `PHASE4-N3-CEO-DECISION-2026-12-19.md` · N=2 `/ `PHASE4-N2-CEO-DECISION-2026-12-19.md`
- Runbooks: `docs/runbooks/sdlc-gate-g6.md` (reviewer flow · veto hook · audit-log rule) · `sdlc-gate-g5.md` · `sdlc-gate-g4.md`
- Test trust: `docs/plans/TEST-TRUST-POLICY-v1.0.md` · `tests/locked-tests.txt`
- Rung 1: `docs/rung1/OUTSIDER-KIT.md` · `AGENT-BRIEF.md` · `E1-OUTSIDER-CRITERIA.md`

# NEXT — ค้างอยู่ตรงไหน เริ่มต่อตรงไหน

> อัปเดตทุกครั้งก่อนเลิกงาน อ่านทุกครั้งตอนเริ่มงาน (`/bootstrap` แล้วเปิดไฟล์นี้)
> กฎ: สั้น ตรงจุด มี commit hash + คำสั่งรันต่อเสมอ

## 🪪 RESUME CARD — 2026-12-20 (session: N=4 G3 gate → ENABLED + dogfood closed)

| | |
|:--|:--|
| `origin/main` | **`1a3d66e`** (Merge PR #244 — N=4 G3 dogfood closure; brain PR เพิ่มตามหลัง) — tree clean |
| Gate state | **N=1 G5 ✅ · N=2 G4 ✅ · N=3 G6 ✅ · N=4 G3 ✅ enabled (PR #243 `feb2b5a`, enabling `7f0fe3bf`) + dogfood `INT-20261220-01` G0→G8 closed** (9 transitions · validate exit 0 · cursor closed) |
| Gate config | `gates.G3.enabled=true` (structural-only) · `G4=true` · `G5=true` · `G6=true` · `G7/G8=false` (human gates) |
| Next big step | **N=5 = G2 (spec → plan)** — last in order `G5→G4→G6→G3→G2` · **structural only** (assessment ต้องระบุ "structural only — judgment ยังเป็นของ Product/CTO/CyberSec" + gate ห้ามสร้าง/ตีความ verdict) · checker = CTO + CyberSec (+CEO เมื่อขัดกัน) · maker = Product · accepted-risk P4-3 evaluate ใหม่ · COO sign-off |
| Register | `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=4 ENABLED/MERGED + COO-SIGNOFF (`f561a2a3…`) + dogfood closed |
| Evidence (gitignored) | `bus/evidence/sdlc-loop/INT-20261220-01/` (9 transitions · records · logs · SHA256SUMS) · `phase4/G3/` (`hook-tests/` · `coo-review-2026-12-20.md` `f561a2a3…` · snapshots) |

**คำสั่งเริ่มงาน:**
```bash
bash scripts/worktree-setup.sh --fix-only
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/ central_bus/tests/ --tb=short --no-header -q
python3 scripts/sdlc-transition.py validate --intent-dir /data/projects/Lab-solocorp-os2.4/bus/evidence/sdlc-loop/INT-20261220-01
```

## ✅ ปิดแล้ว 2026-12-20 (session นี้)
| งาน | commit / PR |
|:--|:--|
| N=4 G3 gate implement (red→green→docs→fix) | PR #243 · red `cd3a833` → green `c4f7e42` → docs `2f35570` → fix `618f167` |
| COO sign-off N=4 + enabling | review `f561a2a3…` · enabling `7f0fe3bf` (G3+G4+G5+G6=true) · align `79c701fb` · merge `feb2b5a` |
| Dogfood `INT-20261220-01` G0→G8 | PR #244 merge `1a3d66e` (head `a657bbf`) · G4 `707403f6…` · G5 `845238db…` · G6 `4db60eed…` |
| Fix: legacy manual G3 refs.head tolerance (automated-only) | `618f167` · D3 CTO approved |
| Brain | commit + PR นี้ (NEXT/session-log/ceo-memory) |

## 🔴 ค้างจริง / ต่อไป
- **N=5 = G2 (spec → plan)** — last in order · structural only · accepted-risk re-evaluate · change control: flags G3/G4/G5/G6 กลับ false ระหว่างแก้ `sdlc-gate.py` → re-rehearse + re-pin + COO sign-off ใหม่ → enabling เดียว (G2+G3+G4+G5+G6)
- **Follow-ups:**
  - local `tests/test_mcp_diagnose.py::test_cli_json_exits_zero` แดงเมื่อ host มี duplicate axis_mcp processes (env-only; GitHub CI เขียว) → cleanup / hermetic
  - reviewer capacity: role-reviewer identity มี 1 → `risk: high` / min_reviewers≥2 fail-closed (Owner/CTO expand registry)
  - F1–F8 residuals (facts freshness/TTL · workflow check-name spoof · app_id 15368 hardcode fail-closed · role-level identity)
  - เดิม: hermeticity `bus/queue` residue · EX-7 push-to-main gate · EX-6 baseline refresh · EX-10 path A/B scripts · OQ4 RTO · OQ5 coverage (Owner) · app `:8766` rehearsal ก่อน Phase 5 · Q12/Q7/Q4
  - Product: E1 outsider test · app-shell D3/D4 · Concat render proof · provider coverage 1 vendor
  - `docs/STATUS.md` ยังล้า — sync คราวหน้า

## 📁 ที่เก็บของจริง
- Current state SSOT: `docs/STATUS.md` (ล้า — ต้อง sync)
- SDLC plans: `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` · `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` · `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`
- Phase 4 register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` · `PHASE4-N4-CEO-DECISION-2026-12-20.md` · `PHASE4-N3-CEO-DECISION-2026-12-19.md` · `PHASE4-N2-CEO-DECISION-2026-12-19.md`
- Runbooks: `docs/runbooks/sdlc-gate-g3.md` (structural-only) · `g6` · `g5` · `g4`
- Test trust: `docs/plans/TEST-TRUST-POLICY-v1.0.md` · `tests/locked-tests.txt`
- Rung 1: `docs/rung1/OUTSIDER-KIT.md` · `AGENT-BRIEF.md` · `E1-OUTSIDER-CRITERIA.md`

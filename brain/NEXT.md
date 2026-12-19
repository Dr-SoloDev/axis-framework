# NEXT — ค้างอยู่ตรงไหน เริ่มต่อตรงไหน

> อัปเดตทุกครั้งก่อนเลิกงาน อ่านทุกครั้งตอนเริ่มงาน (`/bootstrap` แล้วเปิดไฟล์นี้)
> กฎ: สั้น ตรงจุด มี commit hash + คำสั่งรันต่อเสมอ

## 🪪 RESUME CARD — 2026-12-19 (session: N=2 G4 gate → ENABLED + dogfood closed)

| | |
|:--|:--|
| `origin/main` | **`ea1f56f`** (Merge PR #237 — N=2 G4 dogfood closure) — tree clean |
| Gate state | **N=1 / G5 ✅ closed** · **N=2 / G4 = ENABLED + MERGED (PR #236 `b3bb864`) + dogfood `INT-20261219-01` G0→G8 closed** (9 transitions · validate exit 0 · cursor closed) |
| Gate config | `gates.G4.enabled=true` · `gates.G5.enabled=true` · `G6..G8=false` (G7/G8 human/manual by design) |
| Next big step | **N=3 = G6 (review → deploy)** — ต้องมี reviewer flow เต็ม + veto hook บังคับได้ + ประเมิน accepted-risk P4-3 ใหม่ (ใช้เฉพาะ N=2) + intent ใหม่ + COO sign-off |
| Register | `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` — N=2 ENABLED/MERGED + COO-SIGNOFF + dogfood closed + COO recovery ack |
| Evidence (Central Bus, gitignored) | `bus/evidence/sdlc-loop/INT-20261219-01/` (9 transitions · records · logs · SHA256SUMS) · `phase4/G4/` (`hook-tests/` · `coo-review-2026-12-19.md` `a8fd6bd7…` · `coo-recovery-ack-2026-12-19.md` `cfb9520f…` · snapshots) |

**คำสั่งเริ่มงาน:**
```bash
bash scripts/worktree-setup.sh --fix-only      # worktree ใหม่ยังไม่มี .venv → symlink
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/ central_bus/tests/ --tb=short --no-header -q
python3 scripts/sdlc-transition.py validate --intent-dir /data/projects/Lab-solocorp-os2.4/bus/evidence/sdlc-loop/INT-20261219-01
```

## ✅ ปิดแล้ว 2026-12-19 (session นี้)
| งาน | commit / PR |
|:--|:--|
| N=2 G4 gate implement (red→green→docs) | PR #236 · red `a079c43` → green `c984033` → docs `90eba2d` |
| COO sign-off N=2 + enabling commit | review `a8fd6bd7…` · enabling `fa720403` (G4=true, G5=true) · test-align `8703a839` · merge `b3bb864` |
| Dogfood `INT-20261219-01` G0→G8 | PR #237 merge `ea1f56f` (head `c8df83be`) · G4 entry `66491471…` · G5 entry `b9d34fa2…` |
| Secret-scan false positive fix + runbook command | `d455fd3` (KNOWN_FAKE) · `c8df83b` |
| G5 recovery incident + COO ack | record artifact = mutable `transitions.jsonl` → self-invalidating → backup + truncate + reissue `aca1bf23…` · ack `cfb9520f…` |

## 🔴 ค้างจริง / ต่อไป
- **N=3 = G6 (review → deploy)** — ลำดับ N: G5 ✅ → G4 ✅ → **G6** → G3 → G2 · ห้าม automate G7/G8 · N เพิ่มทีละ 1
- **Lesson follow-up:** runbook/foundation rule — review-record `artifacts[]` ห้ามใส่ mutable audit logs (`transitions.jsonl`, `gate-attempts.jsonl`) + reviewer checklist (next docs PR)
- Follow-ups เดิม: hermeticity ของ tests อื่น (`bus/queue` residue) · EX-7 push-to-main gate · EX-6 baseline refresh · EX-10 path A/B scripts · OQ4 RTO · OQ5 coverage (Owner) · app `:8766` real-process rehearsal ก่อน Phase 5 · Q12 delete policy/access · Q7 Axis.md monthly automation · Q4 evidence git copy
- Product: E1 outsider test (ยังไม่มี outsider) · app-shell D3/D4 · Concat render proof · provider coverage 1 vendor
- `docs/STATUS.md` ยังล้า (snapshot ก่อน N=2) — sync คราวหน้า

## 📁 ที่เก็บของจริง
- Current state SSOT: `docs/STATUS.md` (ล้า — ต้อง sync)
- SDLC plans: `docs/plans/SDLC-LOOP-FOUNDATION-v0.1.md` · `SDLC-LOOP-WORKFLOW-MAP-v0.1.md` · `SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`
- Phase 4 register: `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` · plan v0.2 `PHASE4-PLAN-v0.2-2026-12-15.md` · `PHASE4-N2-CEO-DECISION-2026-12-19.md`
- G4 runbook: `docs/runbooks/sdlc-gate-g4.md` · G5 runbook: `docs/runbooks/sdlc-gate-g5.md`
- Test trust: `docs/plans/TEST-TRUST-POLICY-v1.0.md` · `tests/locked-tests.txt`
- Rollback runbooks: `docs/runbooks/rollback-{config-deploy,mcp-restart,app-busd-restart}.md`
- Rung 1: `docs/rung1/OUTSIDER-KIT.md` · `AGENT-BRIEF.md` · `E1-OUTSIDER-CRITERIA.md`

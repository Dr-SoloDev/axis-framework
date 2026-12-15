# NEXT — ค้างอยู่ตรงไหน เริ่มต่อตรงไหน

> อัปเดตทุกครั้งก่อนเลิกงาน อ่านทุกครั้งตอนเริ่มงาน (`/bootstrap` แล้วเปิดไฟล์นี้)
> กฎ: สั้น ตรงจุด มี commit hash + คำสั่งรันต่อเสมอ
> เนื้อหาเก่า (RESUME CARD `c6ec8ac` 2026-12-01 + บันทึก 2026-11-30/19) ถูกแทนที่เพราะล้าสมัย — ดูย้อนหลังได้ที่ `git log -p -- brain/NEXT.md`

## 🪪 RESUME CARD — 2026-12-15 (อ่าน 30 วินาทีนี้พอ)

| | |
|:--|:--|
| `origin/main` | **`af9aefc`** (Merge PR #221 chore/status-sync, 2026-12-15) — tree clean |
| Operational (10) | CTO · Content · Product · Legal · COO · CFO · Sales · CMO · Web3 · **CAIO** |
| Planned (1) | Support |
| Registry / servers | 13 modules (default enabled 3 = `solocorp` · `central-bus` · `cto`) · 13 opencode servers (12 enabled, `stealth-browser` disabled) |
| กติกาเหล็ก | 1 MCP = 1 แผนก (ADR-041) · Test Trust Policy ACTIVE (`docs/plans/TEST-TRUST-POLICY-v1.0.md` · 7 locked tests) · test knob (`*_NOW`) ห้ามใช้ prod · Sales/pre-send = advisory ไม่ส่ง · evidence gitignored (Q4) |
| CI / suite | CI `49429063260` บน `4f003fd` success (2595 passed · 7 skipped · 3 deselected) · local `4f003fd` 2600 passed · 2 skipped · 3 deselected |
| ปิดแล้ว 2026-12-15 | A: red-18 = no-op (suite เขียวที่ `4f003fd`) · C: `docs/STATUS.md` + ไฟล์นี้ sync · B: `feat/sellbird-thai-dashboard` merged (#183/#184) |
| ปิดแล้ว 2026-12-15 (รอบ 2) | **EX-6/7/9/10 CTO/QA ตรวจรับ PASS** · evidence 2026-12-15 ย้ายถาวรที่ `/data/projects/Lab-solocorp-os2.4/bus/evidence/2026-12-15/` (63/63 OK) · branches 73 → 18 |
| ถัดไป | EX-1 / EX-2 / EX-3 / EX-8 ยังเปิด · Q12 follow-up (นโยบายลบจริง) · Q7 · Q4 · follow-up จาก QA: push-to-main lock-diff gate · baseline refresh |

**คำสั่งเริ่มงาน:**
```bash
bash scripts/worktree-setup.sh --fix-only      # worktree ใหม่ยังไม่มี .venv → symlink เข้า project .venv
source .venv/bin/activate && export PYTHONPATH=.
python -m pytest tests/ central_bus/tests/ --tb=short --no-header -q   # baseline 4f003fd: 2600 passed, 2 skipped, 3 deselected
python3 scripts/validate-opencode-config.py                             # result: OK
python3 scripts/report-doc-counts.py                                    # inventory ที่ docs/STATUS.md §2 อ้าง
```
**Ops ที่ต้องจำ:** หลังแก้ `opencode.jsonc` → `bash scripts/restart-mcp.sh --yes` แล้ว host **ไม่ reconnect เอง** → `opencode api post "/api/experimental/mcp/<s>/connect?location[directory]=$PWD"` · worktree ต้องมี `.venv` (symlink) ไม่งั้น MCP spawn พัง (`docs/runbooks/WORKTREE-MCP-CONTRACT.md`)

## ✅ CURRENT STATE — 2026-12-15 (base `af9aefc`)

- `origin/main` = **`af9aefc`** (PR #221 merged) · CI success ทุก check (Tests · Config Lint · App smoke 3 OS · CodeQL)
- **CTO/QA ตรวจรับ EX-6/7/9/10 PASS (2026-12-15)** — independent QA checker (maker=Engineering) · sign-off `bus/evidence/2026-12-15/cto-qa-signoff-EX-6-7-9-10-2026-12-15.md` · SDLC doc v0.8
- **Evidence 2026-12-15 ย้ายถาวร** → `/data/projects/Lab-solocorp-os2.4/bus/evidence/2026-12-15/` (`SHA256SUMS.txt` 63/63 OK · rollback `sha256sums.txt` 56/56 OK · `PROVENANCE.md`) — ไม่พึ่ง `/tmp` แล้ว
- **Local branches เคลียร์**: 73 → 18 (merged 52 → ลบ · unique 8 → `archive/<name>` tag push origin + ลบ · 7 ahead ที่ checked-out ใน worktree อื่น เว้นไว้ · worktree prune 5 records)
- Governance: **ADR-029 Accepted** (X1–X12) · **EX-7 Test Trust Policy ACTIVE** + 7 locked tests บังคับใน CI · **Q12** evidence retention (report-only, ไม่ลบ)
- **EX-10 rehearsal ครบ 3 เส้นบนของจริง (2026-12-15):** `git revert` (17 ms) · host reconnect (`opencode api …/connect`, sum 3213 ms) · `solocorp-bus.service` (RTO 1825 ms) — `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` v0.7
- **Pool audit:** `"pool": true` = **NO-GO** สำหรับ 10 local `axis_mcp` servers (PR #212)
- PR ล่าสุด: #212 pool-audit · #213 ADR-029 closure · #214 ex-test-trust · #215 governance-ceo-decisions · #216 governance-wave2 · #217 evidence-retention dategate test · #218 status sync · #219 EX-10 rehearsal · #220 EX-10 wording fix

### ปิดแล้ว 2026-12-15 (งาน session นี้)

| งาน | หลักฐาน |
|:--|:--|
| **A** red-18 suite | local `4f003fd` → 2600 passed · 2 skipped · 3 deselected · exit 0 (306.37s) · CI `49429063260` success |
| **C** STATUS/NEXT sync | `docs/STATUS.md` snapshot `4f003fd` (CI 2595 passed) + §7 delta #217–#220 · ไฟล์นี้ |
| **B** `feat/sellbird-thai-dashboard` | merged #183 + #184 (`43459b0` ancestor of HEAD) · archive tag `archive/sellbird-thai-dashboard` ไม่มี commit นำหน้า · ไม่มี branch ชื่อนี้เหลือ |

## 🔴 ค้างจริง (ณ `4f003fd`)

### SDLC phase 2 — เกณฑ์ออกจากระยะ (`docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §5)
- **EX-1** 🟡 เอกสาร 3 ฉบับผ่านการอ่าน CEO/CTO
- **EX-2** 🟡 CTO ตรวจทะเบียน B1–B5
- **EX-3** ❓ B1 regression test (fail ก่อนแก้)
- **EX-8** ❓ red→green บังคับใน `plan.md` + ตัวอย่างจริง 1 ครั้ง
- **EX-6 / EX-7 / EX-9 / EX-10** ✅ **CTO/QA ตรวจรับ PASS 2026-12-15** · EX-10 ยังเหลือ app `:8766` restart บน process จริง · minor follow-ups: EX-7 lock-diff gate = PR-only (push to main ไม่ผ่าน label gate) · EX-6 baseline point-in-time (refresh ก่อนอ้าง 79.0% เป็นวันนี้) · EX-10 path A/B ไม่มี script แยก
- **Q12 follow-up:** นโยบายลบจริง/การเข้าถึง · Q7 automation ทบทวน `Axis.md` รายเดือน · Q4 สำเนา git ของ evidence

### Product (ไม่ใช่ blocker ของ SDLC)
- **E1 outsider test** — ยังไม่มีมนุษย์ภายนอกทดสอบ (`docs/rung1/OUTSIDER-KIT.md`)
- Independent app-shell D3/D4 — ยังไม่ผ่าน
- Concat render proof — `render_campaign_with_concat` ไม่เคยรันบน host นี้
- Degraded publication — NO-GO (รอ D1 waiver + degraded render จริง)
- Provider coverage — ทดสอบ 1 vendor (`maxplus.ai`), gateway ที่มีแต่ `/responses` ใช้ไม่ได้

### หนี้เชิงปฏิบัติการ
- ✅ 2026-12-15 evidence ย้ายถาวรแล้วที่ `/data/projects/Lab-solocorp-os2.4/bus/evidence/2026-12-15/` (gitignored Q4 · 63/63 OK)
- **branches ที่เหลือ 18** = checked-out ทั้งหมด: 7 ahead ใน worktree อื่น (dirty — เว้นไว้: `feat/axis-green-100` · `feat/content-growth-phase1` · `fix/restore-sek-crea` · `spike/p3-remotion-20261201` · `docs/outsider-audit-sync-20261213` · `fix/source-doc-conflicts` · `tmp/sync-e19c313`) · 6 merged/checked-out (`docs/ex10-wording-fix` `docs/pool-audit` `docs/status-ff97023` `docs/status-b98222f` `feat/gate72-2to0-r2` `feat/i18n-round2`) · 5 active (`main` `work/wave4-1` `brain/auto` `fix/mcp-location-identity-pr` + branch ของ session)
- EX-10 host runtime location entry `/tmp/opencode/ex10-mcp-loc` ค้างใน host state (API 200, ไม่มี procs)

## 📁 ที่เก็บของจริง
- Current state SSOT: `docs/STATUS.md`
- SDLC plan + EX table: `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md`
- Test trust: `docs/plans/TEST-TRUST-POLICY-v1.0.md` · `tests/locked-tests.txt`
- Rollback runbooks: `docs/runbooks/rollback-{config-deploy,mcp-restart,app-busd-restart}.md`
- Evidence retention: `docs/runbooks/EVIDENCE-RETENTION.md`
- MCP freshness/restart: `docs/runbooks/WORKTREE-MCP-CONTRACT.md`
- Rung 1: `docs/rung1/OUTSIDER-KIT.md` · `docs/rung1/E1-OUTSIDER-CRITERIA.md`

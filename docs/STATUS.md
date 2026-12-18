# SoloCorp OS — Current State (2026-12-15)

**Scope:** single source of truth for the facts that README, ARCHITECTURE, AGENTS and the PRD link to.
**Snapshot:** `origin/main` at `4f003fd` (Merge PR #220 docs/ex10-wording-fix, 2026-12-15T07:26:28+07:00); verified 2026-12-15.
**Previous snapshot:** `b98222f` (PR #216 feat/governance-wave2, 2026-12-15T06:57:33+07:00).
**Runtime ops:** see §5 (brain loop pin, model-health cadence, retired worker cron).
**Regenerate inventory:** `python3 scripts/report-doc-counts.py`

---

## 1. What is implemented

| Area | Status | Evidence |
|:--|:--|:--|
| Local app shell / home UI | **Implemented** | `solocorp_app/`; `/`, `/chat`, `/modules`, `/tasks`, `/settings`, `/live` |
| Provider configuration | **Implemented** | `solocorp_app/provider.py`, `/settings/provider`; `tests/test_solocorp_app_provider.py` |
| Module registry UI (health, enable/disable) | **Implemented** | `/modules`, `/api/modules`; `tests/test_solocorp_app_runtime.py` |
| Tracked CEO task path | **Implemented at app level** | `solocorp_app/runtime.py::run_ceo_turn`; `tests/test_solocorp_app_ceo_loop.py` (fake MCP client) |
| Home UI Phase 1–3 | **Implemented** | `docs/design/AXIS-HOME-DESIGN-v0.md`, `solocorp_app/templates/home.html` |
| PC UI shell (2026-12-05) | **Implemented** | light theme default + dark toggle · sidebar on all 7 routes (280↔72) · flat feature nav · MCP card `connected/enabled` · history 3 groups · breadcrumb — `docs/checkpoints/2026-12-05-pc-ui.md` |
| Mobile shell (M1/M2) | **Implemented, parked** | bottom tab bar ≤720 + home header/summary · `docs/design/AXIS-HOME-DESIGN-v1.md` (parked) |
| Read-only status terminal / local page launcher / live refresh | **Implemented** | `/api/home/summary`, `/api/home/terminal`; `home.js` |
| Real Content module end-to-end run | **Verified (app path + CLI, 1 real vendor)** | real Content MCP tool (`create_content_draft`) + real provider `maxplus.ai / deepseek-v4-flash`; UI task `task-aa841b18c04a` → artifact + sha256 + 174 tokens · evidence `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md` |
| Installable package (Rung 1) | **Implemented** | `pyproject.toml` + `solocorp` console script; clean-venv `pip install .` verified; `QUICKSTART.md` |
| Cost estimate before running (E7) | **Implemented** | `solocorp_app/cost.py`, `config/model-prices.json`; unknown model = `unknown`, no HTTP call |
| Evidence bundle + verify (E6) | **Implemented** | `solocorp evidence --task <id>` → MANIFEST/task/artifact/SHA256SUMS/usage/`verify.sh`; tamper 7 ways → exit 1 |
| Rung 1 external-user test (E1) | **Not passed** | no outside user yet; kit in `docs/rung1/OUTSIDER-KIT.md` |
| Independent app-shell certification | **Not passed** | department certifications are tracked separately in `profiles/CERTIFICATION-REGISTRY.md` |

> “Tracked task path implemented at app level” means: brief → route → task record → module tool call → terminal status. It does **not** mean the Content Creator module has been certified end-to-end on this host.

## 2. Inventory (tracked tree + `opencode.jsonc`)

| Item | Count |
|:--|:--:|
| Profile directories | **22** (incl. `02-coo`, `cto`, `20-caio`) |
| Canonical skills (`skills/@axis/**/SKILL.md`) | **34** |
| OpenCode agent files (`.opencode/agents/*.md`) | **95** |
| Config agents (`opencode.jsonc` → `agents`) | **24** (3 primary: `axis-ceo`, `ceo-turbo`, `coo-kit`) |
| MCP servers (`opencode.jsonc` → `mcp.servers`) | **12** (11 enabled, `stealth-browser` disabled) |
| Registry modules (`config/module-registry.json`) | **12** entries (9 department + 3 platform/bridge; `engineering`/`qa` retired — ADR-041) · **Default enabled: 3** (`solocorp` · `central-bus` · `cto`, re-verified 2026-12-15); the other 9 start disabled and are enabled from the MCP hub |
| **Operational departments** (own MCP, per ADR-041) | **9** — CTO · Content · Product · Legal · COO · CFO · CMO · Web3 · CAIO |
| Planned departments (profile only, no MCP) | **2** — Sales · Support |
| Profile classification | **22/22** in `config/departments.json` (operational / function / planned / support) |
| Pipeline commands (`opencode.jsonc` → `commands`) | **13** |

**Org model source of truth:** [`config/departments.json`](../config/departments.json) + [`ADR-041`](../decisions/ADR-041-one-mcp-one-department.md).
A "department" means it owns an MCP; profiles without one are functions, planned work, or support layers.
`profiles/INDEX.md` describes this map — it must not define a second count.

Canonical config is **`opencode.jsonc` only**. `opencode.json` is retired; historical ADRs may still mention it.

## 3. Certification snapshot

- `content-creator-sek` — D1 + D2 + D3
- `product-produck` — D1 + D2 + D3
- `legal-tulya` — D1 + D2 + D3
- `cto` MCP — D1–D4 (D3 `scripts/d3_cto_eval.py` **33 PASS / 0 FAIL**, 2026-11-30;
  D4 runbook `docs/runbooks/CTO-MCP.md` replayed by `Reality Checker` 4/4 exit 0;
  `engineering_build_*` / `code_review` intentionally `not_implemented`).
- `departments` MCP — D2 (2026-11-30: 21/21 departments answered over stdio via
  `scripts/verify-runtime-proof.py --departments`). D3 not claimed.
- `coo` MCP — D1–D4 (2026-11-30: 27/27 D3, runbook replayed by `Reality Checker`;
  rules enforced by busd, 13/13 D2).
- `cfo` MCP — D1–D4 (2026-11-30: 25/25 D3, runbook replayed by `Reality Checker`;
  read-only finance contract, 12/12 D2).
- `sales` MCP — D1–D4 (2026-11-30: 31/31 D3, runbook replayed by `Reality Checker`;
  advisory pre-send gate, append-only activity, 16/16 D2).
- `cmo` MCP — D1–D4 (2026-11-30: 52/52 D3, 8/8 mutation, runbook replayed by
  `Reality Checker` 10/10; marketing contract, never produces media or sends).
- `web3` MCP — D1–D4 (2026-11-30: 55/55 D3, 15/15 mutation, six checker rounds,
  runbook replayed by `Reality Checker` 9/10 + 1 designed refusal; offline review,
  never signs or broadcasts).
- `axis-status MCP` — D1–D4
- `caio` MCP — D1–D4 (2026-12-06: 46/46 D3, 30/30 D2, D4 runbook replay by
  `Reality Checker` (independent); never touches the app provider config, never
  guesses a price/limit, guarded reversible worker override only).
- App shell — D3 not passed (operational runs, not independent D3/D4)

Source: [`profiles/CERTIFICATION-REGISTRY.md`](../profiles/CERTIFICATION-REGISTRY.md). Do not describe a department as D3/D4 unless the registry says so.

## 4. Explicitly NOT done

- Provider coverage beyond the one tested vendor (`maxplus.ai`); gateways that only expose `/responses` are unsupported (the app calls `/chat/completions`).
- Independent D3/D4 certification of the real-vendor app path (operational run only).
- CTO MCP **build** tools (`engineering_build_backend/frontend`, `engineering_code_review`)
  do not build or review anything: they return `not_implemented` with the real route.
  Only `engineering_register_artifact` (hashes an existing file) and `qa_*` are real.
  `engineering_code_review` is declared **not used** (OQ-P4-4 B, 2026-12-15) and stays
  `not_implemented` by decision; structured `review-record` v1
  (`docs/templates/loop/review-record.md`) is the main path for verifier verdicts.
- Independent app-shell D3/D4 certification.
- Concat render proof (`render_campaign_with_concat` has never run on this host).
- Degraded publication (NO-GO pending a D1 waiver + real degraded render).
- Full MVP delivery; hosted multi-user service, billing, all departments, full autonomous worker pool.

## 5. Runtime ops (2026-11-30)

| Ops | State | Where |
|:--|:--|:--|
| Brain loop target | dedicated worktree `~/.opencode/worktrees/brain-auto`, branch `brain/auto` | crontab `SOLOCORP_REPO` + `SOLOCORP_BRAIN_BRANCH=brain/auto` |
| Brain → main | automated by `brain_merge` (2h, L4); conflict / rejected push / drift = FAIL | `loop_runner/loops/brain_merge.py` |
| Model health (names) | every 5 min via watchdog; "cannot check" = FAIL (not OK) | `scripts/_watchdog_run.py` → `audit_models` |
| Model health (real) | monthly real verification (5 LLM calls) | cron `0 9 1 * *` → `logs/model-health-verify.log` |
| Handoff contract | enforced by `busd` (`/v1/handoff`) — restart the user unit after changing `central_bus/handoffs.py` | `systemctl --user restart solocorp-bus` |
| Handoff auth | dept keys scoped: send as self · read own mailbox · ack only as recipient · SLA control/admin | `scripts/generate-dept-keys.py` · `central_bus/tests/test_handoff_auth.py` |
| Agent worker cron | **disabled** (4,429 runs with 0 tasks vs 1 run with work); queue is served by `pipeline_executor` | re-enable by uncommenting the crontab line (backup: `~/.opencode/crontab-before-levelbc-20261130.txt`) |
| Restarting MCPs | `scripts/restart-mcp.sh --yes` kills generations, but the **host marks them failed and does not reconnect by itself**; reconnect each server via `opencode api post "/api/experimental/mcp/<server>/connect?location[directory]=$PWD"` | 2026-11-30: after a kill, `axis-status`/`cto`/`departments`/`central-bus`/`content-creator` all showed `failed: MCP server process exited` until reconnected |
| MCP freshness / restart (PR #210) | per-location freshness (each process measured against its own `cwd`) · location-aware restart · protocol pin in `opencode.jsonc` | `ff97023` (2026-12-14) · `axis_mcp/runtime_freshness.py` · `axis_mcp/status/sources.py` · `scripts/restart-mcp.sh` · `docs/runbooks/WORKTREE-MCP-CONTRACT.md` |
| Evidence retention (Q12, 2026-12-15) | 90-day retention · report-only warn 7d/1d · **no deletes without Owner batch approval** (Q12a/e Owner · b/c/d CEO) · daily loop notifies `__human__` only on warnings | `scripts/evidence-retention.py` · `loop_runner/loops/evidence_retention.py` · `docs/runbooks/EVIDENCE-RETENTION.md` |
| MCP pooling (`"pool": true`) | **NO-GO** for the 10 local `axis_mcp` servers (10/10 location-bound; pool key includes resolved cwd) — PR #212 | `docs/plans/POOL-AUDIT-D1.md` · `scripts/pool-audit-evidence.py` |

## 6. Verify

```bash
python3 scripts/report-doc-counts.py
python -m pytest tests/test_solocorp_app_runtime.py tests/test_solocorp_app_boundary.py tests/test_solocorp_app_ceo_loop.py -q
python3 scripts/check-model-health.py              # name check (fast)
python3 scripts/check-model-health.py --verify-all # real inference (5 calls)
python -m solocorp_app --port 8766   # open http://127.0.0.1:8766/
```

**Last full run — CI run `49429063260` on `4f003fd` (2026-12-15): success — Tests + Coverage Gate 2595 passed, 7 skipped, 3 deselected · Config Lint ✓ · App smoke ubuntu/windows/macos ✓ · CodeQL Analyze (actions) ✓ (job `152149111378`).**
(Previous CI run `49424468580` on `b98222f`: 2589 passed, 7 skipped, 3 deselected. Local run 2026-12-15 at `4f003fd`: 2600 passed, 2 skipped, 3 deselected, exit 0, 306.37s.)
The red-18 at `75a3d98` is closed as no-op at this HEAD.

## 7. Delta re-verified 2026-12-15 (at `4f003fd`, `origin/main`, tree clean)

✅ **Phase 5 — legacy `sales` MCP retired (Owner decision A, 2026-12-18):** complete across 4 waves — 1 config block `2cdd37e` · 2 registry `3e8a77d` · 3 harnesses/tests + sales→planned `e52b0e6` · 4 source + docs archive (this commit). Counts: operational **9** · planned **2** (`sales` · `support`); standalone `sales-new` MCP stands (`docs/axis-on-opencode/03-mcp-wiring.md`).

✅ Governance + QA wave since `ff97023` (PRs #212–#216, 2026-12-15):
- **ADR-029 Accepted** — X1–X12 closed with authority rank + addendum 2026-12-15 (#213 · #215).
- **X1** COO L3 gatekeeper recorded in `rules/01-receive.md`; rules/SOP synced X2/X3/X6–X12 (#215 · #216).
- **EX-6** baseline recorded · **EX-9** 3 rollback runbooks · **EX-7** Test Trust Policy **ACTIVE** + 7 locked tests enforced in CI (manifest↔marker guard + PR diff gate requires label `test-change`) (#214 · #216 F-1).
- **Q12** evidence retention: waivers (Q12c) + daily report-only loop (Q12d, no deletes) (#213 · #216).
- **Pool audit** (`"pool": true`): **NO-GO** for the 10 local `axis_mcp` servers (#212).
- Inventory §2 reflects **12** MCP servers (11 enabled; `legal-new` + `sales-new` side-by-side; legacy `sales` config block removed in phase5 wave1) (#214 `7166a12`; old `sales` disabled in main `735b7da`).

✅ Since `b98222f` (PRs #217–#220, 2026-12-15):
- **#217** `test(loop)` — `evidence_retention.should_run` date-gate covered (`tests/test_evidence_retention_loop.py`).
- **#218** docs(status) sync snapshot to `b98222f`.
- **#219 / #220** **EX-10 rehearsal complete on real paths** — `docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` v0.7 + 3 rollback runbooks §8: (A) `git revert` on a real temp worktree/branch (17 ms, exit 0) · (B) host-level reconnect via `opencode api …/connect` on a temp location (kill 1768 ms + connect 1445 ms = 3213 ms; real `axis_status` tool call PASS) · (C) systemd unit `solocorp-bus.service` via `scripts/restart-solocorp.sh --yes` (MainPID 1191→201684, RTO health 1825 ms, exit 0). #220 corrects Path-B RTO wording (sum of kill+connect, not wall clock) + host runtime location note (QA N1/N2).

✅ Re-verified (measured, not claimed):
- `feat/sellbird-thai-dashboard` fully merged — `43459b0` (merge #184) is an ancestor of HEAD; archive tag `archive/sellbird-thai-dashboard` has 0 commits ahead of HEAD; no local/remote branch by that name remains.
- Registry enabled 3 = `solocorp` · `central-bus` · `cto` (matches DEFAULT; other 9 disabled).
- Inventory counts via `scripts/report-doc-counts.py`: profiles 22 · skills 34 · agent files 95 · config agents 24 · mcp servers 12 (11 enabled, `stealth-browser` disabled) · commands 13.
- `scripts/validate-opencode-config.py` → `result: OK` (permission-lint 7 grants · 136 permission rules · deploy-qa-gate threshold 9).
- Local full suite 2026-12-15 at `4f003fd`: 2600 passed, 2 skipped, 3 deselected (306.37s, exit 0; `tests/ central_bus/tests/`).
- busd process up — `/v1/health` 200; no-key `/v1/facts` returns 401 `UNAUTHORIZED`; `bus/queue/` backends present (`high.jsonl` 2 lines, `normal.jsonl` 4 lines — runtime, gitignored).

🔴 Still pending / not verifiable in this worktree:
- SDLC phase-2 gates still open (`docs/plans/SDLC-PHASE2-TEST-ROLLBACK-TRUST-v0.1.md` §5): **EX-1** (CEO/CTO read 3 docs) · **EX-2** (CTO signs B1–B5 registry) · **EX-3** (B1 regression test) · **EX-8** (red→green example in `plan.md` + 1 real PR). **EX-6/7/9/10 = ✅ CTO/QA ตรวจรับ PASS 2026-12-15** (independent QA checker; `bus/evidence/2026-12-15/cto-qa-signoff-EX-6-7-9-10-2026-12-15.md`); EX-10 still leaves real-process `:8766` app restart unrehearsed. Minor follow-ups from that check: EX-7 lock-diff gate is PR-only (push to main not gated) · EX-6 baseline is point-in-time (refresh before quoting 79.0% as "today") · EX-10 paths A/B have no standalone scripts.
- Q12 follow-ups still open (per SDLC doc): actual-delete policy/access · monthly `Axis.md` review automation (Q7) · git copy of evidence (Q4).
- 2026-12-15 evidence (`qa-baseline-2c966bd.*`, `rollback-rehearsal/`, `SHA256SUMS.txt`, `PROVENANCE.md`, CTO/QA sign-off) is **gitignored (Q4)** — stored durably at `/data/projects/Lab-solocorp-os2.4/bus/evidence/2026-12-15/` (moved out of `/tmp/opencode` 2026-12-15; `SHA256SUMS.txt` 63/63 OK · `rollback-rehearsal/sha256sums.txt` 56/56 OK).
- Phase-1 v5 approval record **present on `main`** — restored in `40cf3ca`: `central_bus/content/campaign-campaign_synth_phase1_20261107-approval-v5_20261107T031906146707Z.json` (`gate_passed=false`, 7 overrides; records approval only, does NOT publish).
- Frozen-hash artifacts **absent** — `central_bus/content/local_media/` and `concat_renders/` do not exist here, so the Phase 1–3 SHAs in docs cannot be re-verified on this host.
- Real-vendor E2E evidence `bus/evidence/2026-12-04/real-vendor-e2e/` **absent** here — the §1 "Verified (app path + CLI, 1 real vendor)" row is not re-verifiable in this worktree.
- MCP freshness: `runtime.restart_required` must be checked via `scripts/restart-mcp.sh` before trusting a running MCP's answers (edits after MCP startup are invisible to the running process).

## 8. Related

- Product direction / MVP scope: [`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`](prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md)
- Home design: [`docs/design/AXIS-HOME-DESIGN-v0.md`](design/AXIS-HOME-DESIGN-v0.md)
- Runtime plan: [`docs/plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md`](plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md)
- Certification registry: [`profiles/CERTIFICATION-REGISTRY.md`](../profiles/CERTIFICATION-REGISTRY.md)

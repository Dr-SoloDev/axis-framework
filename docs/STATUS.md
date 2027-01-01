# SoloCorp OS — Current State (2026-12-20)

**Scope:** single source of truth for the facts that README, ARCHITECTURE, AGENTS and the PRD link to.
**Snapshot:** working tree `work/phase5-baseline-v2` at `1582897` (feat(mobile): un-park v1); head-of-line commit on this branch `ccb81e1` (feat(prompts): prompt registry); verified 2026-12-26 (refreshed by UI wiring + mobile un-park + production-prompt hardening).
**Previous snapshot:** `8429526` (Merge PR #254 feat/phase5-baseline-report, 2026-12-20T07:25:24Z).
**Runtime ops:** see §5 (brain loop pin, model-health cadence, retired worker cron, Phase 5 monitor / baseline pin).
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
| Mobile shell (M1/M2) | **Implemented — un-parked 2026-12-26** | bottom tab bar ≤720 + home header/summary · MCP catalog ใช้การ์ด v2 expandable บนมือถือ (toggle 48px + tap targets ≥44px, search sticky) · chat มี baseline จาก fixture conversation + task audit line · Playwright 51 passed/9 skipped บน fixture data root (copy-to-temp ต่อรอบรัน กัน state drift) — `docs/design/AXIS-HOME-DESIGN-v1.md`, evidence `bus/evidence/ui-wiring/` |
| UI redesign — OpenCode-inspired (2026-12-25/26) | **Implemented (components + tests); wiring partial** | `solocorp_app/static/opencode.css` design tokens · onboarding · empty/loading/error partials wired into tasks/home (status badges, empty state) · a11y.js (focus trap, Escape, Cmd+K) · Playwright visual 37 passed/3 skipped + axe 0 violations + Lighthouse (perf 100 / a11y 100, 3 pages) — `tests/ui/`, evidence `bus/evidence/ui-redesign/` · baselines use deterministic fixture data root (`tests/ui/fixtures/`, `SOLOCORP_DATA_DIR`) so CI/other machines reproduce · mobile chat thread component removed as duplicate of canonical home thread; full-page rollout pending |
| Read-only status terminal / local page launcher / live refresh | **Implemented** | `/api/home/summary`, `/api/home/terminal`; `home.js` |
| Real Content module end-to-end run | **Verified (app path + CLI, 1 real vendor)** | real Content MCP tool (`create_content_draft`) + real provider `maxplus.ai / deepseek-v4-flash`; UI task `task-aa841b18c04a` → artifact + sha256 + 174 tokens · evidence `bus/evidence/2026-12-04/real-vendor-e2e/EVIDENCE.md` |
| Installable package (Rung 1) | **Implemented** | `pyproject.toml` + `solocorp` console script; clean-venv `pip install .` verified; `QUICKSTART.md` |
| Cost estimate before running (E7) | **Implemented** | `solocorp_app/cost.py`, `config/model-prices.json`; unknown model = `unknown`, no HTTP call |
| Evidence bundle + verify (E6) | **Implemented** | `solocorp evidence --task <id>` → MANIFEST/task/artifact/SHA256SUMS/usage/`verify.sh`; tamper 7 ways → exit 1 |
| SDLC transition automation (Phase 4) | **Implemented — ORDER COMPLETE** | gates G2–G6 `enabled:true` (`config/sdlc-loop.json`; G0/G1/G7/G8 manual/human) · dogfood N=1..N=5 closed · `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` · PRs #233–#247 |
| Production monitoring 5.1+5.2 | **Implemented — 5.2 opened under CEO waiver §10.5 (2027-01-01)** | `scripts/ops-monitor.py` (collect / evaluate / blind-check / ack / resolve), `loop_runner/loops/ops_monitor.py` (daily ≥06:00), `config/ops-monitor.json` v1-draft, alert event model + delivery, retention `bus/monitor/`, `scripts/validate-incident-intent.py`, `docs/runbooks/PRODUCTION-MONITORING.md` · PR #250 `680ae31` |
| Baseline report generator (5.2 prep) | **Implemented — artifact run pending window** | `scripts/baseline-report.py` + `tests/test_baseline_report.py` (31 tests) · CTO review PASS (C1–C4 closed) · fail-closed smoke only — artifact run after 2026-12-28 · PR #254 `8429526` |
| Rung 1 external-user test (E1) | **Not passed** | no outside user yet; kit in `docs/rung1/OUTSIDER-KIT.md` |
| Independent app-shell certification | **D3 + D4 passed (checker-signed 2027-01-01)** | registry `app-shell` D1–D4 ✅ in `profiles/CERTIFICATION-REGISTRY.md` · D3 `docs/certification/D3-app-shell-2027-01-01.md` (24 cases: 23 PASS / 0 FAIL / 1 SKIP-NA case 24 vendor no credit) · D4 `docs/runbooks/APP-SHELL.md` rev1 + independent replay PASS (`bus/evidence/2027-01-01/d4-app-shell/verifier-report.md`); Linux full, Windows/macOS smoke via CI |

> “Tracked task path implemented at app level” means: brief → route → task record → module tool call → terminal status. It does **not** mean the Content Creator module has been certified end-to-end on this host.

## 1b. OpenCode Integration (8 Phases — 2026-12-24)

| Area | Status | Evidence |
|:--|:--|:--|
| Config cleanup (mcp.codegraph, agent/agents) | **Done** | `~/.config/opencode/opencode.json` |
| HTTP API client (replaces subprocess) | **Done** | `workers/opencode_http_client.py` |
| Event bridge (SSE → Central Bus) | **Done** | `workers/opencode_event_bridge.py` |
| SoloCorp App live events (SSE) | **Done** | `solocorp_app/live_events.py` |
| AXIS OpenCode Plugin (tools, hooks, agents) | **Done** | `axis-opencode-plugin/src/` |
| OpenCode Embed Service (@opencode/sdk) | **Done** | `opencode-embed-service/src/index.ts` |
| OpenCode Model Service (@opencode/ai) | **Done** | `opencode-model-service/src/index.ts` |
| Remote MCP Server (Streamable HTTP + OAuth) | **Done** | `axis_remote_mcp.py` |
| Governance (permissions, policies, cert gate) | **Done** | `axis_governance.py` |
| Unified Memory (brain ↔ session) | **Done** | `axis_unified_memory.py` |
| Python clients (embed, model) | **Done** | `solocorp_app/opencode_embed_client.py`, `opencode_model_client.py` |

> **8 phases complete.** All evidence in `bus/evidence/phase{0-8}-*/`.


## 2. Inventory (tracked tree + `opencode.jsonc`)

| Item | Count |
|:--|:--:|
| Profile directories | **23** (incl. `02-coo`, `cto`, `20-caio`, `ceo` (compact production prompt)) |
| Canonical skills (`skills/@axis/**/SKILL.md`) | **34** |
| OpenCode agent files (`.opencode/agents/*.md`) | **95** |
| UI test fixtures (`tests/ui/fixtures/data/`) | **3** task records (completed/cancelled/failed) + provider/config freeze |
| Config agents (`opencode.jsonc` → `agents`) | **24** (3 primary: `axis-ceo`, `ceo-turbo`, `coo-kit`) |
| MCP servers (`opencode.jsonc` → `mcp.servers`) | **14** (12 enabled, `stealth-browser` + `outreach` disabled) |
| Registry modules (`config/module-registry.json`) | **13** modules + `_meta` (9 department + 3 platform/bridge + 1 shared service `outreach`; `engineering`/`qa` retired — ADR-041) · **Default enabled: 3** (`solocorp` · `central-bus` · `cto`); the other 10 start disabled and are enabled from the MCP hub |
| **Operational departments** (own MCP, per ADR-041) | **9** — CTO · Content · Product · Legal · COO · CFO · CMO · Web3 · CAIO |
| Planned departments (profile only, no MCP) | **2** — Sales · Support |
| Profile classification | **23/23** in `config/departments.json` (operational / function / planned / support) |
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
- `axis-ceo` (compact prompt) — Production Prompt Hardening 6/6 tasks (binary path, compact prompt 86% smaller, cache ttl=30m, retry backoff, monitoring, versioning/A-B). Evidence: `bus/evidence/production-prompt/`
- `axis-on-opencode` (docs track) — D1 8/8 (`docs/axis-on-opencode/00-INDEX…07-faq`, no-code) +
  D2 (`scripts/verify-axis-on-opencode-d2.py` 6/6) + D3 19/20 VALID
  (`docs/certification/D3-axis-on-opencode-2026-12-15.md`; 1 honest FAIL — hash chain not
  direct, content equivalent), 2026-12-15.
- App shell — D3 not passed (operational runs, not independent D3/D4)

Source: [`profiles/CERTIFICATION-REGISTRY.md`](../profiles/CERTIFICATION-REGISTRY.md). Do not describe a department as D3/D4 unless the registry says so.

## 4. Explicitly NOT done

- **Phase 5 production loop NOT open** — exit criteria E1–E4 pending + Owner+CEO approval
  (plan v0.2 §11); monitor stays report-only. (Phase 5 exit criterion `E1` = 7-day baseline
  artifact — **not** the Rung 1 external-user test `E1`.)
- **Alert evaluation RUNNING (5.2, report-only under waiver)** — `*/5 evaluate` cron
  installed 2027-01-01 after CEO waiver §10.5 Option B. `config/ops-monitor.json`
  promoted `v1-draft` → `v1` (frozen thresholds per §4.2/§4.3); `baselines: {}`
  retained with `baseline_waiver` (active, approved_by ceo). Evaluator exits 0
  (report-only) — `monitor.no_baseline` alert emitted informational, not blocking.
  I-11 still unavailable; K1/K2/K3 recorded.
- **Baseline window v2 CLOSED (invalid)** — 2026-12-24 → 2026-12-31 ended 2027-01-01
  with `repo_head_sha_mismatch_pin` (46 commits after pin `0789fa6`). CEO chose
  **Option B — CEO Waiver §10.5** (accept drift, open Phase 5.2 with conditions)
  over re-pin v3. Waiver recorded: `bus/evidence/2027-01-01/phase5-waiver/`.
  Fresh baseline window can start when repo stabilizes (7+ days no commits).
- **`sec.auth_failures` / `health.error_rate` unavailable** — I-11 findings (no structured
  source; "ตรวจไม่ได้" ≠ pass; recorded unavailable in the baseline artifact, needs CEO
  waiver/fix before 5.2).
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

## 5. Runtime ops (2026-12-20)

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
| Evidence retention (Q12, 2026-12-15; extended 2026-12-20) | 90-day retention · report-only warn 7d/1d · **no deletes without Owner batch approval** (Q12a/e Owner · b/c/d CEO) · daily loop notifies `__human__` only on warnings · roots now `bus/evidence` + `bus/monitor` (B0-7, 7 monitor entries; expired 57 reported, none deleted) | `scripts/evidence-retention.py` · `loop_runner/loops/evidence_retention.py` · `docs/runbooks/EVIDENCE-RETENTION.md` |
| MCP pooling (`"pool": true`) | **NO-GO** for the 10 local `axis_mcp` servers (10/10 location-bound; pool key includes resolved cwd) — PR #212 | `docs/plans/POOL-AUDIT-D1.md` · `scripts/pool-audit-evidence.py` |
| Phase 5 monitor (2026-12-20) | crontab `*/5 collect` + `*/5 blind-check` **only** (evaluator NOT installed — 5.2) · `SOLOCORP_RUNTIME_ROOT` pinned `/data/projects/Lab-solocorp-os2.4` · logs `bus/monitor/logs/` · daily aggregator loop `ops_monitor` (loop_runner `*/30`, date-gate ≥06:00) → `bus/monitor/daily/<date>.json` | crontab · `scripts/ops-monitor.py` · `loop_runner/loops/ops_monitor.py` |
| systemd user services (2026-12-20) | `solocorp-bus.service` + `solocorp-app.service` **enabled/active** · app `:8766/healthz` ok (F-7a app as service with supervision) | `systemctl --user status solocorp-bus solocorp-app` |
| Baseline pin (Day 1) | runtime `bus/evidence/2026-12-20/phase5/b0-12-day1-pin.json` sha `240993f3…` · **window v2 CLOSED invalid** (2026-12-24 → 2026-12-31, `repo_head_sha_mismatch_pin`) · CEO waiver §10.5 Option B accepted 2027-01-01 · Phase 5.2 may proceed with incomplete baseline · fresh window when repo stabilizes | `bus/evidence/2027-01-01/phase5-waiver/CEO-WAIVER-BASELINE-v2-DRIFT.md` |
| Day-1 known conditions (B0-9, accepted) | K1 watchdog LLM-health FAIL · K2 duplicate host `axis_mcp` sets (3×9) · K3 stale expired quota lock (inert) · `ALERT-20261220-01` (`monitor.no_baseline`) active by design until baselines accepted · blind live negative **861 s** (14m21s ≤ 15m) resolved | `PHASE5-B0-9-KNOWN-FAIL-DISPOSITIONS-2026-12-20.md` (`ded88264…`) · `bus/evidence/2026-12-20/phase5/` |

## 6. Verify

```bash
python3 scripts/report-doc-counts.py
python -m pytest tests/test_solocorp_app_runtime.py tests/test_solocorp_app_boundary.py tests/test_solocorp_app_ceo_loop.py -q
python3 scripts/check-model-health.py              # name check (fast)
python3 scripts/check-model-health.py --verify-all # real inference (5 calls)
python -m solocorp_app --port 8766   # open http://127.0.0.1:8766/
# Phase 5 sanity (read-only)
curl -s http://127.0.0.1:8099/v1/health
curl -s http://127.0.0.1:8766/healthz
crontab -l | grep ops-monitor
python -m pytest tests/test_ops_monitor.py tests/test_ops_monitor_loop.py tests/test_baseline_report.py -q
```

**Last verified CI — PR #254 run `50595188094` on `cd7b497` (2026-12-20): 9/9 pass — Tests + Coverage Gate (11m55s) · Config Lint ✓ · App smoke ubuntu/windows/macos ✓ · CodeQL ✓ · Analyze (actions) ✓ · PR Intent / Spec Check ✓ · Security Veto Label Check ✓; merged `8429526` 2026-12-20T07:25:24Z (push run `50596298759` in progress at snapshot).**
Phase 5 sanity measured 2026-12-20 at `8429526`: `pytest tests/test_ops_monitor.py tests/test_ops_monitor_loop.py tests/test_baseline_report.py -q` → **69 passed** (27.51s).
(Historical — CI run `49429063260` on `4f003fd` (2026-12-15): Tests + Coverage Gate 2595 passed, 7 skipped, 3 deselected · Config Lint ✓ · App smoke ubuntu/windows/macos ✓ · CodeQL Analyze (actions) ✓; earlier CI `49424468580` on `b98222f`: 2589 passed, 7 skipped, 3 deselected; local full suite 2026-12-15 at `4f003fd`: 2600 passed, 2 skipped, 3 deselected, 306.37s; the red-18 at `75a3d98` was closed as no-op at `4f003fd`.)

## 7. Delta re-verified 2026-12-20 (at `8429526`, `origin/main`, tree clean)

✅ **Phase 4 — SDLC transition automation ORDER COMPLETE (2026-12-19/20):** gates G2–G6 enabled (`config/sdlc-loop.json`), G7/G8 manual/human; dogfood N=1..N=5 closed (G5→G4→G6→G3→G2) — PR series #233–#247 · register `bus/evidence/sdlc-loop/phase4/PHASE4-REGISTER.md` · no N=6.

✅ **EX-10 app `:8766` rehearsal (2026-12-20):** real-process restart **RTO 1,044 ms** (kill TERM → `/healthz` ok · PIDs 1189888→1190741; stop 194 + gap 62 + startup 788), CTO accept — PR #249 `f106e04` · `bus/evidence/2026-12-20/rollback-rehearsal/path-c-app/` (56/56) · manifest `unrehearsed[]` cleared + F-1 targets (PR #251 `60ecb1d`).

✅ **Phase 5 kickoff → plan v0.2 (2026-12-20):** CEO kickoff · plan v0.2 closes COO M1–M11 (`a670d119…`) → CEO APPROVED (`018f04c6…`) · Owner decisions: F-1 RTO targets (A revert-only ≤2s · change→verified ≤5s · B ≤10s end-to-end · C ≤10s/service) · F-2 (9% floor only) · F-5 (Central Bus only) · F-7a (app as service + supervision) · CEO F-3/F-4/F-6/F-8.

✅ **Phase 5.1 ops-monitor — PR #250 `680ae31`** (red `6859b158…` → green `c45eda36…` → C1/C2 fix `fa2f09cd…`): collector / evaluator / blind-check, event-sourced alert model, delivery, retention `bus/monitor/`, `validate-incident-intent.py`, runbook `PRODUCTION-MONITORING.md`; COO review PASS WITH CONDITIONS → C1 (dedupe `monitor.no_baseline`) + C2 (atomic alert_id) fixed.

✅ **B0 host ops → B0 GATE PASS (2026-12-20):** `solocorp-app.service` enabled/active · cron `*/5 collect` + `*/5 blind-check` only (evaluator NOT installed — 5.2) · delivery dry-run `ALERT-20261220-01` → `__human__`/`ceo`/`architect` (`msg-…641/642/643`) · blind live negative **861 s** (14m21s ≤ 15m) resolved · retention report rc 0 · B0-9 known conditions K1/K2/K3 (`ded88264…`) · `PHASE5-B0-GATE-CEO-DECISION-2026-12-20.md` (`a7a7b930…`) → **baseline window 2026-12-21T00:00Z → 2026-12-28T00:00Z** (7 UTC days) · Day-1 pin `b0-12-day1-pin.json` (`240993f3…`; runtime/runner `412f4ab`; config shas `e6f916c9…` / `b1148026…` / `089fddd4…`; refreshed pre-window after brain PR #253).

✅ **Also since `4f003fd`:** legacy `sales` MCP retired across 4 waves (`2cdd37e`→`8b0ba12`, 2026-12-18/19; modules 13→12; `sales-new` stands) · PRs #221–#232 (STATUS sync #221 · CTO/QA sign-off EX-6/7/9/10 durable #222 · preflight absolute-venv #224 · Rung 1 E1 kit dual-track #225 · B1 verdict fail-open regression tests #226 · PHASE2 doc sync #227 · EX-8 red→green #228 · test hermeticity #229 · Phase 4 foundations #230) · `axis-on-opencode` docs certification D1 8/8 + D2 6/6 + D3 19/20 (`docs/certification/D3-axis-on-opencode-2026-12-15.md`).

✅ **PR #252 `18c48ae`** `.gitignore bus/monitor/` (B0 finding 1) · **PR #253 `412f4ab`** brain session (docs only; pin refreshed pre-window) · **PR #254 `8429526`** baseline report generator `scripts/baseline-report.py` + 31 tests + runbook §15 (CTO review PASS, C1–C4 closed; artifact run after window).

✅ Re-verified (measured, 2026-12-20 at `8429526`):
- `scripts/report-doc-counts.py`: profiles 22 · skills 34 · agent files 95 · config agents 24 · mcp servers 13 (11 enabled, `stealth-browser` + `outreach` disabled) · commands 13.
- `config/sdlc-loop.json` gates: G2–G6 `enabled:true` · G7/G8 `false` (G0/G1 `false`).
- `config/ops-monitor.json`: `version: v1-draft` / `status: draft-defaults` · `baselines: {}` · posture app `service`, mcp `group`.
- `config/module-registry.json`: enabled 3 = `solocorp` · `central-bus` · `cto` (13 modules + `_meta`; `outreach` shared service disabled by default).
- `scripts/validate-opencode-config.py` → `result: OK` (permission-lint 7 grants · 136 permission rules · deploy-qa-gate threshold 9).
- Pinned runtime `412f4ab` (pin `240993f3…`); `origin/main` `8429526` is **source-only** until after the window (§10.2).
- Phase 5 sanity tests: `pytest tests/test_ops_monitor.py tests/test_ops_monitor_loop.py tests/test_baseline_report.py -q` → 69 passed (27.51s).

🔴 Still pending / not verifiable in this worktree:
- **Phase 5 exit criteria E1–E4** — E1 baseline artifact (after 2026-12-28: `bus/evidence/sdlc-loop/phase5/baseline-7d-2026-12-21--2026-12-27.{json,md}` + SHA256SUMS, maker SRE ≠ checker CTO, CEO accept) · E2 real alert · E3 incident → new intent (`validate-incident-intent.py` exit 0) · E4 Owner+CEO approve opening the production loop · 5.2 thresholds v1 freeze (`config/ops-monitor.json` v1) + enabling `*/5 evaluate` + delivery.
- **Baseline window running** (2026-12-21 → 27 UTC) — no artifact yet; `phase5-b0-checklist.json` must exist in the runtime root (or be passed via `--b0-checklist`) before the artifact run (CTO review N4); blind/invalid day → §10.5 (CEO waiver or extend); K1/K2/K3 recorded in the artifact header (B0-9); `ALERT-20261220-01` (`monitor.no_baseline`) active by design until baselines accepted.
- **I-11 unavailable metrics** — `sec.auth_failures` + `health.error_rate` ("ตรวจไม่ได้" ≠ pass; needs parser/waiver before 5.2).
- **Follow-ups:** I-7 monthly `Axis.md` review automation · reviewer capacity / registry expansion · facts freshness / TTL · OQ-P4-3 Owner branch-protection tightening · K2 host cleanup post-baseline · Rung 1 external-user test E1 (no outsider yet) · independent app-shell D3/D4 · Concat render proof (`render_campaign_with_concat` never run here) · provider coverage beyond `maxplus.ai` · full MVP delivery.
- **Runtime host evidence is gitignored** — `bus/monitor/`, `bus/evidence/2026-12-20/phase5/`, `bus/evidence/sdlc-loop/phase5/` live only at runtime root `/data/projects/Lab-solocorp-os2.4` (not verifiable here); frozen-hash artifacts (`central_bus/content/local_media/`, `concat_renders/`) and real-vendor E2E evidence (`bus/evidence/2026-12-04/real-vendor-e2e/`) remain absent in this worktree.
- **MCP freshness:** check `runtime.restart_required` via `scripts/restart-mcp.sh` before trusting a running MCP's answers.
- **Q12 retention:** report-only; no real delete without Owner batch approval. **Q4 / F-5:** evidence stays Central Bus only (no git copy) throughout Phase 5.

## 8. Related

- Product direction / MVP scope: [`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`](prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md)
- Home design: [`docs/design/AXIS-HOME-DESIGN-v0.md`](design/AXIS-HOME-DESIGN-v0.md)
- Runtime plan: [`docs/plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md`](plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md)
- Certification registry: [`profiles/CERTIFICATION-REGISTRY.md`](../profiles/CERTIFICATION-REGISTRY.md)

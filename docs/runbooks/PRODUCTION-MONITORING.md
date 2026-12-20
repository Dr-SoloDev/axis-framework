# Production Monitoring — Phase 5 Runbook (report-only)

> **Authority:** `bus/evidence/sdlc-loop/phase5/PHASE5-PLAN-v0.2-2026-12-20.md` (sha256 `a670d119…`) · CEO decision `PHASE5-CEO-DECISION-2026-12-20.md` (sha256 `018f04c6…`) · COO review M1–M11 · FOUNDATION §8/§10 · WORKFLOW-MAP §7
> **Intent:** Phase 5.0/5.1 (governed by PHASE5 plan + CEO decision — **not** an SDLC intent; PR label `no-intent`)
> **Scope:** local-first production surface on this machine only — no external monitoring SaaS, no external network probes (`gh` removed — M7), no LLM
> **Status:** Phase 5.1 tooling implemented — **production loop NOT open** · evaluator/report-only · thresholds draft (calibrate after 7-day baseline in 5.2) · **cron entries NOT installed in this PR (I-9 = B0 step)**

## 1. Components

| Component | Artifact / invocation | Cadence + lock | Trust | Exit codes |
|:----------|:----------------------|:---------------|:-----:|:-----------|
| Collector | `scripts/ops-monitor.py collect` | cron `*/5` (B0) · `bus/monitor/.collect.lock` | L1 | 0 samples ok · 1 probe failure (error sample written) · 2 root/config · 3 write |
| Alert evaluator | `scripts/ops-monitor.py evaluate` | cron `*/5` **at 5.2 after baseline accepted + thresholds v1 frozen (NOT at B0 — see §12 B0-11/C1)** · `bus/monitor/.eval.lock` | L1 report-only | 0 evaluated · 1 evaluation error (+ event) · 2 config/baseline missing/invalid (+ deduped critical event) · 3 delivery failed |
| Independent blind-check | `scripts/ops-monitor.py blind-check` | cron `*/5` separate line (B0) · `bus/monitor/.blind.lock` | L1 | 0 ok · 1 blind found (alert written) · 2 root/config · 3 write/deliver |
| Aggregator loop | `loop_runner/loops/ops_monitor.py` (`ops_monitor` in `ALL_LOOPS`) | daily date-gate ≥06:00 (existing `*/30` loop_runner) | L1 | loop result ✅ valid / ❌ invalid |
| Delivery | `scripts/inbox.py send` strict mode (`SOLOCORP_RUNTIME_ROOT` + `SOLOCORP_INBOX_STRICT=1`) | per event | — | 0 ok · 3 fail-closed (queues/routes assertion) |
| Ack / resolve | `scripts/ops-monitor.py ack|resolve <ALERT-ID> --role … --note …` | manual | — | 0 ok · 2 invalid role/alert/note |
| Threshold config | `config/ops-monitor.json` (schema v1) | freeze in 5.2 after baseline | — | missing/invalid → evaluator exit 2 |
| Threshold change log | `scripts/ops-monitor.py record-threshold-change …` | per change after freeze | — | 2 bad approvers/args · 3 write |
| Incident validator | `scripts/validate-incident-intent.py <INC-ID>` | before closing an incident | — | 0 pass · 1 validation fail · 2 usage/IO |
| Retention | `scripts/evidence-retention.py` (roots `bus/evidence` + `bus/monitor` by default) | daily loop `evidence_retention` | L1 report-only | 0 report · 2 usage/waiver |

**Guarantees:** stdlib only · deterministic · no LLM in collector/evaluator/blind-check/aggregator · loopback probes only (`127.0.0.1`/`localhost`/`::1`) · report-only (no auto-remediation/restart/rollback/merge/deploy) · no secrets in samples/events (error strings scrubbed; derived fields only).

## 2. Runtime root + store layout (M6)

- **Runtime root pin:** `--runtime-root` or `SOLOCORP_RUNTIME_ROOT`, default `/data/projects/Lab-solocorp-os2.4`. Must be a git repo containing `bus/`; otherwise **exit 2 fail-closed**. Paths are absolute under the root.
- **Config default:** `<runtime-root>/config/ops-monitor.json` (or `--config`). Missing/unreadable/invalid JSON/schema → exit 2.
- **Store:**

```
bus/monitor/
  samples/<YYYY-MM-DD>.jsonl      # append-only (fsync); 1 line = 1 sample per service
  collector-heartbeat.json        # {ts,last_ok_ts,consecutive_errors,last_exit}
  blindcheck-heartbeat.json       # {ts,last_check_ts,last_result,reasons,stale_minutes}
  alerts.jsonl                    # event-sourced (append-only) — single source of truth
  alert-state.json                # derived cache (rebuildable from alerts.jsonl; not authority)
  oncall.json / oncall.jsonl      # on-call map + handoff log (source: config/oncall)
  daily/<YYYY-MM-DD>.json         # daily aggregate + coverage + blind + validity
bus/evidence/sdlc-loop/phase5/
  alerts/<ALERT-ID>.json (+ .sha256)
  threshold-changes.jsonl
  baseline-7d-<start>--<end>.json (+ .md + SHA256SUMS.txt)   # 5.2
```

**Sample schema:** `{schema_version:1, ts, service, probe_ok, latency_ms, metrics, collector:"ops-monitor", collector_version}` (+ optional scrubbed `error`). Services: `busd`, `app`, `mcp`, `loop_runner`, `repo`, `cost`.

### 2.1 Probes (what is actually measured — truthful)

- **busd:** `GET http://127.0.0.1:8099/v1/health` (timeout 2s) → status, `db.queue_pending/failed/dead`, facts/rules counts, `rules_in_sync`, `oldest_routed_age_seconds` (null allowed), `uptime_seconds`, version; process count/RSS/CPU ticks via `/proc`. **`loops_active` is a placeholder (always 0) and is NOT emitted/used.**
- **app:** `GET http://127.0.0.1:8766/healthz` (timeout 2s) → status/app_version/provider_state/registry_valid/modules counts; process count/RSS/CPU ticks.
- **mcp:** `/proc` process scan for `axis_mcp` → process count, groups (ppid,cwd), duplicate count. **Partial coverage note:** `axis_status(force=true)` tool-call probe is **not** implemented in 5.1; sample records `probe_scope` accordingly.
- **loop_runner:** `loop_runner/state.db` (`__scheduler__` last_run age, loop failures total, count), `bus/verdicts/<day>.jsonl` FAIL/NOT_DUE counts (`NOT_DUE` = heartbeat, not fail), recent `[FAIL]` lines in `logs/watchdog_cron.log`.
- **repo (local-only, M7):** `git rev-parse HEAD`, `git status --porcelain` count, disk free %, `validate-rehearsal-freshness.py` exit code (when present), recorded CI evidence only (`ci_evidence_mode=recorded-local-only`; **no `gh`/network**).
- **cost/quota:** `bus/system/token-ledger.jsonl` today UTC sums (requests, output tokens, cost USD, failed calls); `bus/system/llm_quota.json` compared **`locked_until_ms` vs now** (stale file with past lock is reported `quota_stale_file=true`, `quota_locked=false` — R12).

## 3. Config — `config/ops-monitor.json` schema v1

Sections: `services` · `posture` (`app`: service/on_demand, `mcp`: group) · `collection` (5m interval, 30m window, renotify 30m, blind stale intervals 2, blind error runs 3, blindcheck stale 15m, coverage min 90%) · `probes` (loopback URLs + timeouts — external URL rejected exit 2) · `files` · `thresholds` (deviation bands 30/50, sustain per metric, hard signals, cost caps, repo expected head/clean) · `baselines` (**empty in 5.1 — populated from 7-day baseline in 5.2**) · `recipients` (§4 matrix) · `ack_sla_seconds` · `escalation` · `oncall` · `change_control`.

- `baselines` empty/missing → evaluator **exit 2** + critical event `monitor.no_baseline` (+ escalate). Never guess baseline numbers. **C1:** system alerts (`monitor.no_baseline`, `monitor.config_invalid`, `monitor.eval_error`) are **idempotent/deduped through the alert event model** — one active alert per `(monitor, metric)`, renotify at most once per `renotify_minutes` (30m), auto-resolved when the condition clears (e.g. baselines present) — never a new `opened`/delivery every run. Even so, per plan §10.7/§10.8 the evaluator cron is installed at **5.2**, not B0.
- Cost caps default = temporary caps (requests 400, warn 200, output_tokens 2,000,000, cost_usd 1.0/day) — real caps deferred to 5.2 (F-6, cap ≥ baseline p95×1.5, warn = 50% cap).

### 3.1 Threshold change control (§10.9 / M11)

- After freeze (5.2): every change to `config/ops-monitor.json` requires **PR + CI green + approval by CTO (`architect`) AND CEO (`ceo`)** (notify `coo` + Owner). No agent/automation edits.
- Record each change append-only to `bus/evidence/sdlc-loop/phase5/threshold-changes.jsonl` via:
  ```bash
  python3 scripts/ops-monitor.py record-threshold-change \
    --old-sha256 <64-hex> --new-sha256 <64-hex> --changed-keys <k1,k2> \
    --reason "..." --approvers architect,ceo --pr <n> --baseline-impact "<re-baseline|none|note>"
  ```
  Missing `architect`/`ceo` → exit 2 fail-closed.
- Evaluator fails closed: missing/invalid/parse-error config → exit 2 + critical `monitor.config_invalid` event + escalate.

## 4. D1 decision table (single source) + recipients

**Levels / SOP-05:** `minor` LOW · `needs_fix` MED · `major` HIGH · `crisis` CRIT · `critical` CRIT.
**Window W = 30 min (6 samples)** · `D% = (V − B)/B × 100` · default sustain **2W** · hard signals bypass sustain.
**Precedence:** (1) metric absolute/hard triggers → immediate level; (2) cost cap bands (≥50% warn minor · ≥80% needs_fix · 100% critical); (3) baseline-relative D% bands.

| Row | Condition (band × sustain) | level | SOP-05 | Recipients (real queues only) | Ack SLA |
|:---:|:---------------------------|:------|:------:|:------------------------------|:-------:|
| D1-0 | below threshold / single probe fail / cost <80% warn note (≥50% cap) | `minor` | LOW | — (daily digest / journal only) | 24h log |
| D1-1 | 30% ≤ D% < 50% (window 1 / not sustained) · absolute mid (disk <20%, failed increase 2 samples, single restart, cap ≥80%) | `needs_fix` | MED | `architect` + `ceo` | 2h (no-ack → +`coo`) |
| D1-2 | 30% ≤ D% < 50% sustained 2W · absolute major (oldest routed >24h, loop failures ≥2, queue not draining 1h) | `major` | HIGH | `architect` + `ceo` + `coo` | 30m (no-ack → +`__human__`) |
| D1-3 | D% ≥ 50% (single W immediate) | `crisis` | CRIT | `__human__` + `ceo` + `architect` (+`cybersec` if security) | 5m + Owner immediately |
| D1-4 | Hard: service down ≥2 probes · dead ≥1 · disk <10% · restart loop ≥3/10m · oldest >7d · scheduler heartbeat >60m · secret hit · cap 100% · rollback pin mismatch · security incident / suspected auth breach | `critical` | CRIT | `__human__` + `ceo` + `architect` (+`cybersec` if security) | 5m + Owner immediately |

**No overlap:** 30–50% is D1-1 (not sustained) OR D1-2 (sustained), never both. ≥50% = D1-3 immediately. Escalation = `escalated` event on the same alert (no new alert).
**Implemented hard/specific rules in evaluator:** availability consecutive probe failures · queue dead / failed increase · oldest routed age thresholds · disk free % · repo state drift / pin freshness · loop scheduler age / failures · cost cap bands + baseline relative · `sec.secret_scan` / `sec.security_incident` / `sec.auth_failures` (when sample provides it) · `monitor.blindcheck_dead` (M1 liveness). Metrics without real data are **not** guessed (see §9 I-11).

## 5. Alert event model (M3 — event-sourced `alerts.jsonl`)

Events: `opened` · `renotified` · `acked` · `resolved` · `escalated` · `delivery_failed`.
Fields: `schema_version, ts, event, alert_id (ALERT-YYYYMMDD-NN), service, metric, level, sop05, actor_role, snapshot? , delivered_to[], message_id, message_ids[], incident_ref, note, error?`.
- **No mutable status** — state = fold over events; `alert-state.json` is a rebuildable derived cache (not authority).
- **Atomic alert_id allocation (C2):** `ALERT-YYYYMMDD-NN` max+1 allocation AND the `opened` append happen atomically under one shared `.alerts.lock` (cross-process flock + cross-thread RLock, reentrant) used by evaluate, blind-check, ack/resolve and system alerts — concurrent crons can never allocate the same id or overwrite an `opened` event.
- **System alerts** (`monitor.no_baseline`, `monitor.config_invalid`, `monitor.eval_error`) use this same event model: deduped one active per `(monitor, metric)`, renotify ≥30m, resolved automatically when condition clears (C1).
- **Dedupe:** one active alert per `(service, metric)`; repeated condition → no new `opened`; `renotified` at most once / 30 min while unacked; level increase → `escalated {from_level,to_level,reason}` same alert_id.
- **Auto-resolve:** condition back in-band → `resolved` by evaluator; new occurrence opens a new alert — **flapping guard:** re-trigger within 30 min of resolve re-attaches the same alert via `escalated {reason:"flapping-reattach"}` (no alert storm).
- **Ack/resolve CLI:** role allowlist `{architect, ceo, coo, cybersec, __human__}`; resolve requires `--note`; no auto-ack; invalid role/alert → exit 2.
  ```bash
  python3 scripts/ops-monitor.py ack ALERT-20261220-01 --role architect --note "investigating"
  python3 scripts/ops-monitor.py resolve ALERT-20261220-01 --role architect --note "back in band; root cause fixed"
  ```
- **No-ack escalation:** evaluator appends `escalated {reason:"no-ack-sla"}` and notifies next tier when SLA passes (not acked).
- **Delivery failure:** append `delivery_failed`; retry every evaluation round (success → `renotified` with `retry:true` + `message_id`); repeated failure → escalate `ceo`; evaluator exit **3** fail-closed.
- **Evidence snapshot:** `bus/evidence/sdlc-loop/phase5/alerts/<ALERT-ID>.json` (+ `.sha256`) written per active alert.

## 6. Delivery layer + recipient matrix (M5/M6)

- Allowed inbox queues (runtime root verified): `architect` (CTO — SRE/DevOps function), `ceo`, `coo`, `cybersec`, `__human__` (Owner). **Never** target `sre` / `devops` (queues do not exist).
- **Assertion before every send** (no auto-create, no `ensure_dirs` in send path):
  1. `<runtime-root>/bus/inbox/queues/` exists
  2. `<runtime-root>/bus/inbox/config/routes.json` parses and sender route allows target
  3. target ∈ allowed real queues / valid profiles
  Any failure → **no send**, `delivery_failed` event, evaluator exit **3** (fail-closed; retried next round). `scripts/inbox.py` runs with `SOLOCORP_RUNTIME_ROOT=<root>` and `SOLOCORP_INBOX_STRICT=1` (strict mode never creates inbox dirs/files).
- Recipients matrix: see D1 §4. `message_id` (`msg-YYYYMMDD-NNNNN`) recorded in event + evidence snapshot.

## 7. Independent blind-check + monitor liveness (M1)

- `scripts/ops-monitor.py blind-check` is a **separate invocation/cron** from collector. It reads the latest sample ts per service + `collector-heartbeat.json` (consecutive error count) and writes `blindcheck-heartbeat.json`.
- Blind conditions: latest sample per service older than **2 intervals (10 min)** · collector heartbeat missing/stale (default 10 min) · collector consecutive errors ≥ **3 runs**.
- Blind → alert `metric=monitor.blind`, `level=critical`, SOP-05 CRIT, D1-4; delivered to `__human__`+`ceo`+`architect` (Owner+CEO escalation per F-8); **exit 1** (3 on delivery failure).
- Evaluator each round checks `blindcheck-heartbeat.json`: stale > **15 min** or missing → critical event `metric=monitor.blindcheck_dead`.
- **Negative test (B0-5):** stop collector → blind alert within **≤10–15 min** (test clock `--now`; see `tests/test_ops_monitor.py`).
- **Validity rule:** any blind event (`opened`) in a UTC day ⇒ that day is **invalid** unless a CEO waiver is recorded in a baseline artifact `waivers[]` (`{date, reason, approved_by:"ceo", evidence}`).

## 8. Daily aggregate loop (`ops_monitor`, I-2)

- Registered in `loop_runner.loops.ALL_LOOPS`; trust L1; no LLM; date-gate ≥06:00 once/day (aggregates previous UTC day by default, or explicit `day`/`now` for harness).
- Writes `bus/monitor/daily/<YYYY-MM-DD>.json`: per-service sample count, expected denominator (288/day for service posture; `app` N/A when posture on-demand), coverage %, `coverage_ok` (≥90%), probe failures, metric stats (n/min/median/p95/max), blind events, blind waiver, blindcheck heartbeat check, `valid`/`day_valid`, `invalid_reasons`.
- Invalid day conditions (fail-closed): any service coverage < 90% · blind event without CEO waiver · blindcheck heartbeat missing/stale/error · malformed sample lines.
- Invalid day → loop result starts `❌` (FAIL verdict; no silent pass). Coverage/blind gaps are reported, never filled with zeros.

## 9. Retention (I-8 / M8 B0 mandatory)

- `scripts/evidence-retention.py` default report roots: **`bus/evidence/` + `bus/monitor/`** (90 days, warn 7d/1d, report-only, no silent delete; Owner batch approval required to delete; `--delete` requires explicit single `--root` too).
- `bus/evidence/incidents/` and `bus/evidence/sdlc-loop/phase5/` are under `bus/evidence/` already.
- See `docs/runbooks/EVIDENCE-RETENTION.md`.

## 10. Incident → new intent path (M10 / I-5 / I-17)

- Layout: `bus/evidence/incidents/<INC-ID>/` — `incident.json` (schema v1), `timeline.jsonl` (append-only, ts non-decreasing), `postmortem.md`.
- Template: `docs/templates/loop/incident.md`.
- **Binding line in new intent** `bus/evidence/sdlc-loop/<INT>/intent.md` — exactly one line:
  `- **Incident ref:** INC-YYYYMMDD-NN`
- **INC-ID allocation:** `INC-YYYYMMDD-NN` UTC date of open + max+1; atomic `os.makedirs(exist_ok=False)` retry; never reuse.
- **Closure routes:**
  - **(A) converted + resolved:** `intent_ref` set · intent dir exists + exact `Incident ref` line · linked intent closed-loop (`sdlc-transition.py validate` exit 0, cursor `closed`, last gate `G8`) · `postmortem.md` exists (all severities) · `closed_at` set.
  - **(B) not a problem:** `intent_ref: null` · non-empty `close_reason` · `decided_by ∈ {ceo, coo, owner}` · `closed_at` set.
  - CRIT ⇒ `postmortem.md` required on any closed incident.
  - `previous_intent`: linked old intent dir exists and != `intent_ref`; if null + `detected_by=alert` ⇒ `previous_intent_note` non-empty.
  - `alert_ref` two-way with `alerts.jsonl` (`opened` event exists; latest event `incident_ref` == INC-ID; any alert event referencing the incident matches `alert_ref`).
- **Before setting `status=closed`:** run `python3 scripts/validate-incident-intent.py <INC-ID>` exit 0 and append timeline record (`action` contains `validate`, `evidence_ref` non-empty) **before** close; validator exit ≠ 0 → cannot close.
- **Validator:** exit 0 pass · 1 validation fail · 2 usage/IO. Does not modify Phase 4 gate/writer/config.

## 11. On-call / escalation (M5)

- Primary on-call: `architect` (CTO — SRE/DevOps function under Q11); backup/escalation: `ceo`; security primary: `cybersec`; Owner: `__human__` for crisis/critical (and major no-ack).
- Source of truth: `bus/monitor/oncall.json` + append-only `bus/monitor/oncall.jsonl` handoff log (`{ts, from_role, to_role, note}`); default in config `oncall` (primary architect/backup ceo/security cybersec/owner __human__/rotation weekly). If no on-call resolvable → alert must reach `ceo` + `__human__` directly.
- **Q2 reaffirm:** CEO on-call may order rollback only for rehearsed non-destructive paths (config deploy, app/busd restart, MCP reconnect) and must notify Owner immediately; otherwise wait for Owner. Agents never touch production themselves.

## 12. Boundaries / non-goals

- Report-only: **no auto-remediation**, no auto-merge/deploy, no auto-approve. G7/G8 stay human gates. G0/G1/G7/G8 manual/human. Phase 4 machinery (gates/writer/config/manifest pins) untouched.
- No external network probes (`gh` removed — M7); no external monitoring SaaS; no LLM calls in collector/evaluator/blind-check/aggregator; no secrets in samples/events/evidence.
- No agent may edit `config/ops-monitor.json` after freeze (human-approved PR + CTO+CEO only).
- **Cron entries NOT installed in 5.1 (I-9):** host crontab untouched in this PR. **B0-11 install guidance (C1):** at B0 install **`*/5 collect` + `*/5 blind-check` only**; install **`*/5 evaluate` at 5.2** after baseline accepted (E1) + thresholds v1 frozen (aligns with plan §10.7 "ห้ามเปิด alert evaluation ระหว่าง baseline" / §10.8 "เปิด evaluator + delivery หลัง baseline + freeze") — record in B0 evidence. If CEO insists on evaluate at Day 1: C1 dedupe must be active (one `monitor.no_baseline` alert, renotify ≥30m, no storm) and ensure blind-check has run once first (N10).
- Phase 5 remains **PLANNING/pre-open** until E1–E4 + B0 complete and Owner+CEO approve opening the production loop.

## 13. Known limitations / I-11 findings (truthful — "ตรวจไม่ได้" ≠ pass)

- **`sec.auth_failures`: ตรวจไม่ได้ (no structured durable source in 5.1).** Inspected `logs/central_bus.log` (last write 2026-07-27; contains 2 old `401 Unauthorized` lines for `GET /health`) and `logs/busd.log` (last write 2026-10-21; 0 auth matches) — stale rotating files. Live busd access logs exist only in journald (`solocorp-bus.service`) and are not parsed by collector in 5.1. No counter exists → recorded as unavailable; **do not count as pass**; propose journal access-log parser/audit counter in 5.2.
- **`health.error_rate`: ตรวจไม่ได้ (no structured service error-rate metric in 5.1).** Probe failure ratio is only an availability proxy; watchdog `[FAIL]` lines are LLM model-health watchdog, not service error rate. Samples may carry `error_lines_window` only if a future parser supplies it; evaluator will only use it when present.
- **MCP:** process-count/group probe only; `axis_status(force=true)` tool-call coverage partial (`probe_scope` recorded in samples; baseline artifact must note coverage gap).
- **app posture:** F-7 default (a) service posture; coverage denominator 288/day when app runs as service; if posture switches to `on_demand`, app availability/coverage is N/A (config `posture.app`) and must be recorded in baseline artifact.
- **Samples per service:** one sample file per UTC day (`bus/monitor/samples/<date>.jsonl`), append + fsync; one sample per service (6 lines) per collect run.
- **N5 no-source security signals:** evaluator has D1-4 branches for `secret_scan_hits` / `security_incident_count` / `auth_breach_suspected`, but **no 5.1 probe produces these metrics** — treat as `ตรวจไม่ได้`/no source unless CI or manual recorded evidence supplies them; baseline artifact must list them; never count as pass.
- **Baseline:** `baselines` empty in 5.1 → evaluator exits 2 with deduped `monitor.no_baseline`; D1 relative bands become active only after 5.2 baseline freeze.
- **Q7 Axis.md:** created 2026-12-20 with first monthly review notes (CTO+CEO); next review 2027-01-20. Monthly reminder automation hook is **deferred** (adding cron/loop automation is a B0/CEO approval step per I-9; initial review recorded manually in `Axis.md`).

## 14. Evidence / tests

- `tests/test_ops_monitor.py` (collector/evaluator/blind-check/delivery/events/ack/resolve/change-control/secret scan/config fail-closed/queue assertion)
- `tests/test_ops_monitor_loop.py` (daily aggregate/coverage/blind/waiver/heartbeat validity/should_run)
- `tests/test_validate_incident_intent.py` (M10 validator positives + negatives)
- `tests/test_evidence_retention_monitor.py` (bus/monitor retention root report-only, no silent delete)
- `scripts/validate-rehearsal-freshness.py` exit 0 (manifest untouched in 5.1; pinned gate/writer untouched)

## 15. Baseline report generator (5.2 prep — E1 artifact tooling)

> **Tool:** `scripts/baseline-report.py` · **Tests:** `tests/test_baseline_report.py` · **Plan refs:** §10.2 (restart trigger) · §10.4 (B rules) · §10.5 (validity) · §10.6 (artifact)
> **When:** **after** the 7-day UTC window ends (`2026-12-21T00:00:00Z` → `2026-12-28T00:00:00Z`) — before Day 1 it must fail-closed (daily files do not exist yet).

```bash
# run from the runtime root after the window closes (defaults read <runtime-root>)
python3 scripts/baseline-report.py --start-date 2026-12-21 --end-date 2026-12-27
# inputs: --runtime-root PATH · --out-dir DIR · --pin FILE
#         --b0-checklist FILE (REQUIRED; default <runtime-root>/bus/evidence/sdlc-loop/phase5/phase5-b0-checklist.json)
#         --waivers FILE · --notes FILE · --now ISO · --maker NAME
```

- **Read-only on inputs; writes only the artifact** (after all validations pass): `baseline-7d-<start>--<end>.json` + `.md` + `SHA256SUMS.txt` in `--out-dir` (default `<runtime-root>/bus/evidence/sdlc-loop/phase5`). ``sha256sum -c SHA256SUMS.txt`` verifies both files. No LLM/network; deterministic with a fixed `--now`.
- **Exit codes:** `0` artifact written · `1` validation failure (fail-closed — findings printed as JSON, **no artifact files written**, out-dir untouched) · `2` usage error · `3` write error. Never a partial artifact.
- **Validations (fail-closed):** window = exactly 7 consecutive UTC dates and must match the pin (`window_start`/`window_end_exclusive`); pin present/schema (`phase5-b0-12-day1-pin/1`) + runtime_root match; `config/ops-monitor.json` parseable and its sha256 must equal the pin `config_ops_monitor_sha256`; per day: `samples/<date>.jsonl` + `daily/<date>.json` present, samples well-formed and inside the day, daily `day_valid == true`, `invalid_reasons` empty (except `blind_event:N` covered by a CEO waiver), `coverage_ok` and coverage ≥ `coverage_min_pct` (90%) for every configured service, daily `samples` count matches the samples file.
- **B0 checklist (required — §10.6 "B0 checklist ครบ"):** `--b0-checklist FILE` — JSON list of 12 items `{id: "B0-1".."B0-12", item, status, evidence}` (default `<runtime-root>/bus/evidence/sdlc-loop/phase5/phase5-b0-checklist.json`); missing/malformed/incomplete/non-pass (e.g. `pending`) or empty evidence → exit 1. Recorded in artifact `b0_checklist` (`path`, `sha256`, `count`, `all_pass`, `items`).
- **Blind events + top-level `waivers[]` (plan §10.5 #2 contract):** `daily.blind_events > 0` ⇒ day invalid unless `--waivers` supplies a matching `{date, reason, approved_by: "ceo", evidence}` entry; a non-CEO approver fails. Applied waivers are written to **top-level `"waivers": [...]`** (same records) — the shape `loop_runner/loops/ops_monitor.py::_load_ceo_waivers` reads from `baseline-7d-*.json` for the daily aggregate — and mirrored in `blind.waivers_applied`.
- **Runtime commit vs pin (§10.2 restart trigger):** every observed `repo.head_sha` in `repo` samples must equal `pin.runtime_commit`; any mismatch = `repo_head_sha_mismatch_pin` → **exit 1 fail-closed** (no artifact). No note-only path.
- **Statistics (plan §10.4):** level/counter metrics → B = 7-day median (p95 nearest-rank, same formula as ops-monitor); `perf.latency_p95.<svc>` → B = 7-day p95 of probe `latency_ms`; zero-baseline metrics (`queue.dead`, `queue.failed`, `app.modules_error`, `repo.dirty_count`, `repo.freshness_exit`) → B = non-zero occurrence count; `cost.*` daily values → last sample per UTC day, B = median of the 7 daily totals; availability → probe success ratio + downtime estimate `(expected − probe_ok) × interval`. `cost.*` primary ids are **evaluator-aligned** (`cost.usd_daily`, `cost.failed_calls`, `cost.requests_daily`, `cost.output_tokens_daily`; `source_key` keeps the sample field).
- **Baseline keys whitelist (`baseline_keys`) — for 5.2 `config.baselines`:** only `safe_to_copy` ids (`queue.pending`, `perf.latency_p95.<svc>`, `cost.requests_daily`, `cost.output_tokens_daily`, `cost.usd_daily`, `cost.failed_calls`) are resolved by the evaluator's `relative_cond`/`baseline_for`; all other rows are in `excluded_from_baselines` (absolute/hard-trigger context only — copying them into `config.baselines` can hit the generic alias fallback and misattribute `svc="busd"`). `composite_mapping` documents `queue.failed_dead` (`queue.failed`+`queue.dead`), `work.loop_health` (`work.*`), `health.availability.<svc>` (`coverage.availability[svc]`), `sec.auth_failures` (unavailable).
- **Unavailable ≠ pass:** metrics with no observations (`sec.auth_failures`, `health.error_rate`, `sec.secret_scan`, `sec.security_incident`, `res.cpu_pct`, `res.restart_count`, null-only `oldest_routed_age_seconds`, non-HTTP latency probes, absent catalog keys) are listed under `unavailable` with `counted_as_pass: false` — never filled with 0 (plan §10.5 #4/#5). Non-numeric sample fields (strings / null-only like `version`, `head_sha`, `probe_scope`) are kept out of `unavailable` in `non_numeric_fields`. `mcp_coverage_note` surfaces the observed `probe_scope`: the 5.1 MCP probe is process-count/group only (no `axis_status(force=true)` tool-call probe) — partial coverage limited to the axis-status MCP server scope (§10.6 "MCP coverage note").
- **Proposal only:** `proposed_thresholds_v1` (cap = ceil(p95 × 1.5), warn = 50% cap; zero-baseline → absolute triggers) has `status: "proposal_only_not_active"`; thresholds v1 go through §10.9 change control (human PR + CTO + CEO) after E1. Acceptance is a separate CEO record (maker ≠ checker) — the artifact only records `conclusion.acceptance.status = "pending"`.
- **Notes/changes:** `--notes FILE` (plain lines, JSON list, or `{"notes":[...]}`) is copied to `anomalies_notes`; the matching `repo.head_sha` (vs pin) is auto-noted.
- **Extended window (§10.5 #3 "ต่อเวลา" 8–10 days):** the artifact window must match the pin exactly. An invalid day → fix the cause, then **re-pin** (`b0-12-day1-pin.json` window fields refreshed — fresh pin) and re-run with the new start/end dates; an 8–10 day window against the old 7-day pin fails validation.

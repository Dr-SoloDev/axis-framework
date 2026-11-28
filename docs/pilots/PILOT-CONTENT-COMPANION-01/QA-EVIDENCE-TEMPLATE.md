# CCP-01 — QA Evidence Template (D2 + D3-style)

**Status:** Revised per QA review 2026-11-28. **Default = NOT PASSED** until evidence is attached.
**Rule:** maker ≠ checker. Expected values are **sealed before the G1 demo** and cannot be edited after seeing output.

## 1. D2 evidence — it really runs

Maker fills commit/environment/commands/logs/video only. QA fills Actual/Pass/Root cause/Evidence.

| # | Command | Exit code | Output / JUnit | Evidence |
|:--:|:--|:--:|:--|:--|
| D2-1 | `source .venv/bin/activate && export PYTHONPATH=.` + adapter pytest | | | |
| D2-2 | `npm ci` (pinned Node) | | | |
| D2-3 | `npm run build` / package | | | |
| D2-4 | Start sidecar + `content_department_info` handshake | | | |
| D2-5 | Script create/save smoke against temp bus root | | | |
| D2-6 | `npm audit --package-lock-only` | | | |

Record the **exact commit hash** and CI link run at that commit.

## 2. Fixtures & determinism

- Use a throwaway bus root: `SOLOCORP_BUS_ROOT=$(mktemp -d)/bus` — **never** write tests into `central_bus/content`.
- Seed named fixtures with known gate outputs; no shared mutable state between cases.
- Freeze the clock; assert monotonic integer versions, not timestamps.
- Record artifact `filename`, `version`, `campaign_id`, `sha256` per run.
- No network in tests; no secrets in fixtures or logs.

| Fixture | Contents | Known output |
|:--|:--|:--|
| F0 | No campaign | connection/tools only |
| F1 | Script, missing rights | gate blocked (`review_required`; assert exact blockers) |
| F2 | Script with known gate state | expected `review_required` in pilot; assert exact status/checks/version |
| F3 | 3-section script | 3 visual prompt artifacts |
| F4 | Thai + emoji title | exact round-trip |
| F5 | 10k-character script | defined accept/reject policy |
| F6 | Invalid campaign id (`../`, empty, too long) | rejected |

> **Content engine truth:** the gate cannot pass in this pilot (`video_script` lacks an audio cue sheet; rights/source confirmation is denied). `review_required` is the expected result; the test asserts comprehension, not clearing.

## 3. D3 matrix — functional, negative, allowlist, invariants

Use **assertable** expected values (exact code/count/hash/state). Ban vague cells like “clear error” unless an exact code is asserted.

| # | Case | Fixture | Assertion (exact) | Actual | Pass? | Root cause | Evidence |
|:--:|:--|:--:|:--|:--|:--:|:--|:--|
| 1 | Connect: valid sidecar | F0 | state `connected`; `content_department_info` status ok | | | | |
| 2 | Connect: sidecar missing | F0 | error code `sidecar_missing`; no MCP request; app alive | | | | |
| 3 | Connect: handshake timeout | F0 | error `handshake_timeout` ≤15 s; retry shown; no partial state | | | | |
| 4 | Create script: valid | F1 | `filename` non-empty; `campaign_id == hs-<id>`; version `1`; file exists; sha256 present | | | | |
| 5 | Create script: empty title | F1 | error code `title_required`; no artifact; vault hash unchanged | | | | |
| 6 | Create script: duration 9 | F1 | error code `duration_range`; no artifact | | | | |
| 7 | Create script: duration 3601 | F1 | error code `duration_range`; no artifact | | | | |
| 8 | Create script: duration 10 | F1 | version `1`; artifact content includes 10 s | | | | |
| 9 | Save edit: first version | F1 | version `2`; new sha256 ≠ previous; `source_filename` matches | | | | |
| 10 | Save edit: identical content | F1 | policy asserted: version `+1` or `deduplicated`; count/hash checked at storage level | | | | |
| 11 | Save edit: wrong source filename | F1 | error code; no new version; vault hash unchanged | | | | |
| 12 | Visual prompt: 3 sections | F3 | exactly 3 prompt artifacts; each `campaign_id` matches; no image files | | | | |
| 13 | Visual prompt: empty theme | F3 | validation error; 0 new artifacts | | | | |
| 14 | Gate: blocked campaign | F1 | `gate_passed == false`; blocker list non-empty; no publish/approval | | | | |
| 15 | Gate: known clean/other state | F2 | exact `gate_passed` + blocker count from fixture | | | | |
| 16 | Gate: no publish action | F1 | DOM publish control count `0`; `record_human_approval` calls `0` | | | | |
| 17 | Task: create | F1 | `task_id` non-empty; dept `content`; module `content-creator`; `result_ref` == artifact filename | | | | |
| 18 | Task: update status | F1 | status changes; invalid transition rejected; `result_ref` valid | | | | |
| 19 | Task: not found | F0 | error code `task_not_found` | | | | |
| 20 | Restart app | F1 | reconnect; version == latest; no duplicate version | | | | |
| 21 | Sidecar crash mid-edit | F1 | draft preserved; error shown; retry works; version unchanged until save | | | | |
| 22 | Invalid campaign id (`../`, long, empty) | F6 | rejected at handler; no traversal; vault hash unchanged | | | | |
| 23 | Oversized payload (1 MB) | F1 | rejected by schema; no artifact; UI error | | | | |
| 24 | Tool timeout (60 s) | F1 | error code `tool_timeout`; no partial artifact; app alive | | | | |
| 25 | Thai + emoji title | F4 | exact round-trip; safe filename; no encoding error | | | | |
| 26 | 10k-character script | F5 | exact accept/reject policy; no crash | | | | |
| 27 | Denied tool `record_human_approval` via IPC | F1 | handler returns `tool_denied`; 0 approval records | | | | |
| 28 | Denied tool `generate_image` via IPC | F0 | handler returns `tool_denied`; 0 provider calls | | | | |
| 29 | Renderer cannot read python path/env | F0 | `window.hs.content.env` undefined; no path leak | | | | |
| 30 | Secrets grep | F0 | 0 matches for `sk-`, `api_key`, bearer/token patterns in logs/artifacts | | | | |
| 31 | Network audit | full run | 0 external connections; only localhost/stdio | | | | |
| 32 | Dual-write audit | full run | 0 direct writes to `central_bus/content` outside MCP | | | | |
| 33 | Campaign isolation | F1/F2 | save on `hs-A` does not change `hs-B`; hash unchanged | | | | |
| 34 | Invalid task transition (`published`/`approved`) | F1 | rejected; task state unchanged | | | | |
| 35 | Version display after prompt writes | F3 | shown version == gate/last response version; no cached script version | | | | |
| 36 | Save→save source rebind | F1 | exactly one head; second save uses newest `source_filename`; no sibling fork | | | | |
| 37 | Missing `edit_note` | F1 | UI blocks save or tool returns exact error; no artifact | | | | |
| 38 | Missing `campaign_id` | F0 | client refuses; no standalone artifact | | | | |
| 39 | Gate panel parity | F1 | status/checks/version match a direct `review_publish_gate` call byte-for-byte | | | | |
| 40 | Gate refresh policy | F1 | one call per explicit refresh; no polling; report artifact recorded | | | | |
| 41 | Trust surface | F1 | `review_required`, raw `publish_action`, failed checks + `detail`, `approved_version` none, `published: false`, “Vault is of record”, filename copyable | | | | |
| 42 | Visual mapping label | F3 | section↔prompt mapping marked client-side; no promise of gate freshness | | | | |
| 43 | Provenance descent | F1 | every save descends from `create_video_script`; no draft import as v1; no `ingest_*` call | | | | |

**Minimum 20 rows; target 30+.** Every row needs Actual + evidence; every failure needs root cause.

## 4. Invariants (run after every case)

| # | Invariant | Assertion |
|:--:|:--|:--|
| I1 | Never published | `published == false` |
| I2 | Never approved | `approved_version == null` |
| I3 | No write on failure | Vault sha256 unchanged after failure paths |
| I4 | Monotonic versions | Version never decreases after restart |
| I5 | Task link correct | `result_ref == artifact filename` |
| I6 | No duplicate save (per policy) | Version count/hash exact |
| I7 | No secrets | Log/artifact grep = 0 |
| I8 | No outbound network | Connection audit = 0 |
| I9 | Publish tools unused | Audit count of publish/approval tools = 0 |
| I10 | No stale version | Displayed version == last response/gate version |
| I11 | One head | Save→save yields exactly one head; no sibling fork |
| I12 | Gate never clears in pilot | `review_required` for every test campaign |
| I13 | Draft not of record | UI always shows “Vault is of record”; no local approved toggle |

## 5. Checker independence

- Maker fills **only** commit, environment, raw logs, video.
- QA fills Actual, Pass, Root cause, Evidence.
- Expected values file is **sealed before G1 demo**; no edits after seeing output.
- Checker ≠ student, ≠ CTO (delivery accountable), ≠ Head of Content (product acceptance).
- CyberSec signs security rows; Legal signs CLA/privacy.
- QA runs from a **clean clone** of the commit, not the maker’s working tree.

## 6. CI / evidence

- Python: `python -m pytest tests/ central_bus/tests/ --tb=short -q --junitxml=<path>` (adjust to pilot tests).
- Electron: `npm ci && npm run build` on pinned Node.
- Record exit code per command; CI link at exact commit.
- Artifacts: JUnit XML, coverage JSON, one manifest per run (`filename`, `version`, `campaign_id`, `sha256`), row→evidence index.
- Secret checks: no `.env`; `git diff` reviewed; key-pattern grep; redacted screenshots.
- Tests use temp `SOLOCORP_BUS_ROOT`; no network.

## 7. User test

| User | Completed? | Time | Errors | Trust (1–5) | Quote |
|:--|:--:|:--:|:--:|:--:|:--|
| U1 | | | | | |
| U2 | | | | | |
| U3 | | | | | |

## 8. Sign-off & gate criteria

**G2 QA signs when:**
1. D2 reproduced on a clean clone; exit codes recorded.
2. ≥20 rows (target 35) with Actual + evidence; every failure has a root cause.
3. Invariants I1–I13 green, including publish-tool invocation count = 0.
4. 0 open P1; CyberSec signature.
5. CI green at that commit.

**G3 adds:** 3/3 user tests per protocol, Vault manifest verification, decision memo links.

| Role | Name | Date | Result |
|:--|:--|:--|:--|
| Maker | | | |
| QA checker | | | |
| Security | | | |
| Legal | | | |
| CEO (G3) | | | |

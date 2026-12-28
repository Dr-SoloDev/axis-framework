# PR #265 — Independent Checker Report (Design MCP registration · ADR-049)

> **Checker:** TestingRealityChecker / Reality Checker — independent (maker ≠ checker, `rules/06-certification.md`)
> **Delegation:** CEO subagent, 2026-12-28
> **PR:** https://github.com/Dr-SoloDev/axis-framework/pull/265 — `feat/design-mcp` → `main`
> **Commit checked:** `84245beab40ffa11841094debc6b51d646a99f78` (head) · base `origin/main` = `5d3a82dedd2dcb59a73c05848eaaf3394fb1a770`
> **Maker:** @architect-songsak (Architect subagent) · **Checker:** Reality Checker (this report)
> **Where run:** fresh clone `git clone --branch feat/design-mcp https://github.com/Dr-SoloDev/axis-framework.git /tmp/opencode/pr265-check-452752`
> **Python:** `/data/projects/Lab-solocorp-os2.4/.venv/bin/python` (Python 3.12.3) with `PYTHONPATH=.`
> **Constraints respected:** maker files not edited; `/data/projects/Lab-solocorp-os2.4` untouched; no push. Main worktree for this report: `/tmp/opencode/design-mcp` (clean at `84245bea` before this report was added).
> **PR state (`gh pr view 265`):** `state: OPEN` · `mergeable: MERGEABLE` · `mergeStateStatus: BLOCKED` · `changedFiles: 65` · `additions: 9818` · `deletions: 34`

## Overall verdict

**PASS** — every requested check reproduces from a fresh clone of the PR branch. 1 LOW finding (evidence metadata label) and 3 informational notes; none blocks registration or merge.

## Verdict per item

| # | Item | Verdict | One-line evidence |
|:-:|:--|:--:|:--|
| 1 | PR diff integrity (only intended files; no pinned runtime / SOUL.md / locked tests) | **PASS** | 65 files, all intended; forbidden-file grep exit 1 (0 matches); `config/sdlc-loop.json`, `config/ops-monitor.json`, `docs/runbooks/rehearsal-manifest.json`, `tests/locked-tests.txt` UNCHANGED |
| 2 | Registration correctness | **PASS** | `config/departments.json`, `config/module-registry.json`, `module_registry.py`, `profile_data.py`, `opencode.jsonc`, `catalog.py` all match the requested values |
| 3 | `design_department_info.registration` is dynamic | **PASS** | Real stdio + direct calls with missing/empty/partial/full `SOLOCORP_CONFIG_DIR` → `registered` False/False/False/True, full → `module_status: disabled`; `verify-design.py` 19/19 exit 0; `tests/test_design_mcp.py` 37 passed exit 0 |
| 4 | D2/D3 evidence at `2026-12-28` reproduces | **PASS** | `--verify-against` → `VERIFY PASSED — 29 cases reproduced …` exit 0; D3 §2 hashes 4/4 match branch HEAD; 12/12 artifact sha256 match; `D3-mutation.json` 7/7 ok (+ reproduced `--mutate --force` 7/7 `restored=True`) |
| 5 | Tests / counts | **PASS** | Guard set **276 passed** exit 0; `validate-opencode-config.py` → `result: OK` exit 0; `validate-locked-tests.py` → OK exit 0; `generate-specialist-manifest.py --check` → up-to-date exit 0; `test_p2_sandbox` failure confirmed environment-only (systemd user bus) and untouched by PR |
| 6 | Docs honesty | **PASS** | 10 operational depts · 14 registry modules · 14 MCP servers / 12 enabled · CTO 5 function profiles · 3 default enabled — all match config and `scripts/report-doc-counts.py` |
| 7 | Safety | **PASS** | No secrets; no network/LLM/subprocess imports; writes only under `central_bus/design/`; all outputs `review_required: true`; `HANDOFF_TARGETS = {"cto"}`; no `approved: true` / `published: true` |

---

## 1. PR diff integrity — PASS

### Commands + output

```text
$ cd /tmp/opencode/pr265-check-452752
$ git diff origin/main...HEAD --shortstat
 65 files changed, 9818 insertions(+), 34 deletions(-)
# (exit 0)
```

```text
$ git diff origin/main...HEAD --name-only | grep -E 'sdlc-loop|ops-monitor|rehearsal-manifest|SOUL\.md|locked-tests'
FORBIDDEN_GREP_EXIT=1        # grep exit 1 = no matches
```

```text
$ for f in config/sdlc-loop.json config/ops-monitor.json docs/runbooks/rehearsal-manifest.json tests/locked-tests.txt; do git diff --quiet origin/main...HEAD -- "$f" && echo "UNCHANGED $f" || echo "CHANGED $f"; done
UNCHANGED config/sdlc-loop.json
UNCHANGED config/ops-monitor.json
UNCHANGED docs/runbooks/rehearsal-manifest.json
UNCHANGED tests/locked-tests.txt
$ git diff --name-only origin/main...HEAD -- 'profiles/*/SOUL.md' | wc -l
0
```

### Diff file list (all 65 are intended)

- **MCP + registration**: `axis_mcp/departments/design_mcp.py` (A), `axis_mcp/departments/profile_data.py` (M), `axis_mcp/module_registry.py` (M), `config/departments.json` (M), `config/module-registry.json` (M), `opencode.jsonc` (M), `solocorp_app/catalog.py` (M)
- **Docs / ADR**: `decisions/ADR-049-design-department-2026-12-28.md` (A), `decisions/ADR-041-one-mcp-one-department.md` (M), `docs/STATUS.md` (M), `docs/runbooks/DESIGN-MCP.md` (A), `profiles/INDEX.md` (M), `profiles/CERTIFICATION-REGISTRY.md` (M)
- **Harness**: `scripts/verify-design.py` (A), `scripts/d3_design_eval.py` (A)
- **Tests**: `tests/test_design_mcp.py` (A), `tests/test_department_mcp.py`, `tests/test_departments_map.py`, `tests/test_mcp_card.py`, `tests/test_mcp_hub.py`, `tests/test_module_registry.py`, `tests/test_packaging.py`, `tests/test_pool_audit_evidence.py`, `tests/test_rung1_smoke_checks.py` (M — counts/guards only)
- **Evidence + artifacts**: 10 files under `bus/evidence/2026-12-20/design-mcp/`, 7 files under `bus/evidence/2026-12-28/design-mcp/`, 24 files under `central_bus/design/{briefs,flows,system,screens,reviews,handoffs}/`

No `.github/`, no `profiles/*/SOUL.md`, no `tests/locked-tests.txt`, no pinned runtime config, no secrets files (`.env`, `config/provider.credentials.json`).

---

## 2. Registration correctness — PASS

All from the fresh clone (`PYTHONPATH=.`), reading the committed files at `84245bea`.

### `config/departments.json`

```text
counts: {'operational': 10, 'planned': 2, 'support_layers': 5, 'bridges': 1}
design {
 "id": "design",
 "name": "Design",
 "head": "ครีเอท",
 "mcp": "design",
 "head_profile": "08-design",
 "function_profiles": ["09-ui-designer"],
 "certification": "D1–D4 (2026-12-20, independent checker)",
 "scope": "design-only: ... (ADR-049)"
}
cto.function_profiles = ["05-architect", "07-engineering", "10-qa", "16-neteng", "17-cybersec"]
```

### `config/module-registry.json`

```text
registry _meta: {'last_updated': '2026-12-28T00:00:00+00:00', 'total_modules': 14, 'schema_version': 2}
registry modules: ['solocorp', 'central-bus', 'content-creator', 'departments', 'cto', 'product', 'legal', 'coo', 'cfo', 'cmo', 'web3', 'design', 'caio', 'outreach'] count 14
design module: {"status": "disabled", "transport": "stdio", "command": ["self", "-m", "axis_mcp.departments.design_mcp"], "name": "Design", "version": "0.1.0", "capabilities": ["tools"], "dependencies": [], "permissions": ["public"], "entry_repo": "internal", "description": "Design department MCP (design-only): ... Never writes code, deploys, publishes, approves, calls an LLM or touches credentials; every output requires human review.", "updated_at": "2026-12-28T00:00:00+00:00"}
enabled: ['solocorp', 'central-bus', 'cto']
```

### `axis_mcp/module_registry.py` (`DEFAULT_MODULES`)

```text
design: {"status": "disabled", "transport": "stdio", "command": ["self", "-m", "axis_mcp.departments.design_mcp"], "name": "Design", "version": "0.1.0", "capabilities": ["tools"], "dependencies": [], "permissions": ["public"], "entry_repo": "internal", "description": "..."}
statuses: {'solocorp': 'enabled', 'central-bus': 'enabled', 'content-creator': 'disabled', 'product': 'disabled', 'legal': 'disabled', 'cto': 'enabled', 'coo': 'disabled', 'cfo': 'disabled', 'cmo': 'disabled', 'web3': 'disabled', 'design': 'disabled', 'caio': 'disabled', 'outreach': 'disabled', 'departments': 'disabled'}
```

Status matches tracked `config/module-registry.json` for `design` (`disabled`); all 14 `DEFAULT_MODULES` entries have the same key set (no missing fields).

### `axis_mcp/departments/profile_data.py` (`DEDICATED_MODULES`)

```text
DEDICATED_MODULES {"08-design": "design", "09-ui-designer": "design"}
# diff: removed "08-design": "cto", "09-ui-designer": "cto"; added design mapping with ADR-049 comment
```

### `opencode.jsonc`

Parsed with a comment-stripping JSONC reader (and cross-checked by `scripts/validate-opencode-config.py`):

```text
total servers: 14
disabled false: 12
disabled true: ['stealth-browser', 'outreach']
design: {"type": "local", "protocol": "2026-07-28", "command": ["/data/projects/Lab-solocorp-os2.4/.venv/bin/python3", "-m", "axis_mcp.departments.design_mcp"], "cwd": ".", "disabled": false, "timeout": {"startup": 120000, "catalog": 120000, "execution": 120000}, "description": "AXIS Design (ครีเอท) — design-only: ... D1-D4; runbook docs/runbooks/DESIGN-MCP.md"}
all server names: ['stealth-browser', 'central-bus', 'cto', 'content-creator', 'outreach', 'departments', 'cmo', 'web3', 'cfo', 'design', 'coo', 'axis-status', 'legal-new', 'sales-new']
```

### `solocorp_app/catalog.py`

```diff
 MODULE_JOBS:  "design": "engineering",
 _SUMMARIES:    "design": "ออกแบบ UX/UI แบบ design-only: brief, flow, design tokens, screen spec, WCAG 2.2 AA review, critique และ handoff ให้ CTO — ไม่เขียนโค้ด ไม่ deploy ไม่อนุมัติ",
 _SUMMARIES_EN: "design": "Design-only UX/UI: briefs, user flows, design-system tokens, screen specs, WCAG 2.2 AA review, critique and handoff pack to CTO — never writes code, deploys or approves",
 _SUMMARIES_ZH: "design": "仅设计的 UX/UI：设计简报、用户流程、设计系统 token、页面规格、WCAG 2.2 AA 审查、设计评审与交接给 CTO — 不写代码、不部署、不审批",
 _SUITABLE_FOR / _SUITABLE_EN / _SUITABLE_ZH: design entry present
```

th/en/zh-CN copy present + job category (`engineering`) ✓.

---

## 3. `design_department_info.registration` is dynamic — PASS

Source: `axis_mcp/departments/design_mcp.py` `_registration()` (lines 392–435) reads `paths.config_dir()/departments.json` and `paths.config_dir()/module-registry.json` on every call; `registered = department_entry and module_registered`; unreadable config degrades to `registered: False` (no crash). `design_department_info()` embeds it at `"registration"`.

### Direct call with temp `SOLOCORP_CONFIG_DIR` (fresh clone)

```text
MISSING      -> {"registered": false, "department_entry": false, "module_entry": false, "module_status": null, ...}
EMPTY        -> {"registered": false, "department_entry": false, "module_entry": false, "module_status": null, ...}
PARTIAL_DEPTS_ONLY (departments.json only) -> {"registered": false, "department_entry": true, "module_entry": false, "module_status": null, ...}
PARTIAL_MODREG_ONLY (module-registry.json only) -> {"registered": false, "department_entry": false, "module_entry": true, "module_status": "disabled", ...}
PARTIAL_WRONG_MCP (design entry mcp="cto") -> {"registered": false, "department_entry": false, "module_entry": true, "module_status": "disabled", ...}
FULL         -> {"registered": true, "department_entry": true, "module_entry": true, "module_status": "disabled", ...}
FULL_ENABLED (status=enabled) -> {"registered": true, "department_entry": true, "module_entry": true, "module_status": "enabled", ...}
```

### Real MCP stdio (`MCPStdioClient` → `python -m axis_mcp.departments.design_mcp`) with the same temp configs

```text
MISSING           status= ok registration= {"department_entry": false, "module_entry": false, "module_status": null, "registered": false, ...} review_required= True
EMPTY             status= ok registration= {"department_entry": false, "module_entry": false, "module_status": null, "registered": false, ...} review_required= True
PARTIAL_DEPTS_ONLY status= ok registration= {"department_entry": true, "module_entry": false, "module_status": null, "registered": false, ...} review_required= True
FULL              status= ok registration= {"department_entry": true, "module_entry": true, "module_status": "disabled", "registered": true, ...} review_required= True
ALL_EXPECTED_MATCH= True
# exit 0
```

(Also verified the default config dir resolves to `<repo>/config` → `registered: true`, `module_status: "disabled"`.)

### Harness + unit tests

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python scripts/verify-design.py
[ok  ] tools_advertised
... (19 checks) ...
[ok  ] every_output_requires_human_review
[ok  ] no_tool_reports_approval

19/19 checks passed · workdir=/tmp/opencode/design-d2-ucnqkxq5
evidence: bus/evidence/2026-12-28/design-mcp
result: PASS
EXIT=0
```

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python -m pytest tests/test_design_mcp.py --no-cov -q -p no:cacheprovider
37 passed in 1.61s
EXIT=0
```

(`tests/test_design_mcp.py` includes `test_registration_reads_the_real_config_at_call_time`, which covers missing → departments-only → full transitions.)

---

## 4. D2/D3 evidence at 2026-12-28 reproduces — PASS

### D2 harness (fresh clone)

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python scripts/verify-design.py
... 19/19 checks passed ...
result: PASS
EXIT=0
```

Note: this overwrote the tracked `bus/evidence/2026-12-28/design-mcp/D2-eval.{json,log}` in the throwaway clone only (expected per task). Fresh output had `check_count: 19`, `passed: true`, `failed: []`, and the 19 check names identical to the committed `D2-eval.json`; only random artifact ids/workdir/timestamps differ. Committed `D2-eval.json` payload shows post-registration `info.registration = {registered: true, module_status: disabled}`.

### D3 replay against the committed baseline

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-28/design-mcp/D3-eval.json

VERIFY PASSED — 29 cases reproduced with the same verdicts and identical hashes (3 files; harness excluded).
EXIT=0
```

### D3 §2 source hashes vs branch HEAD (`84245bea`)

```text
$ sha256sum axis_mcp/departments/design_mcp.py scripts/d3_design_eval.py scripts/verify-design.py tests/test_design_mcp.py
170cefd16ba1462dd40bd0b74998faf0bcad96da686afdeb05cb4d47dacd254b  axis_mcp/departments/design_mcp.py
b52629c8be7a4eb32c47e080e86ebb701e0330bd642db798201251277b1fc246  scripts/d3_design_eval.py
b22cf72f4640a33c62919ac8cff7701d13d4b8cf7320af37edf12cbe6f0dcbfe  scripts/verify-design.py
0442fc152411b4053befa753e37f1170916015f45c650f8aa94d3833f00deee7  tests/test_design_mcp.py
```

`bus/evidence/2026-12-28/design-mcp/D3-design-mcp.md` §2 lists exactly these 4 hashes → **4/4 match**.

### Artifact hashes in the D3 table vs `central_bus/design/**`

All 12 artifact `path`+`sha256` pairs from `D3-eval.json` were re-hashed on disk: **12/12 exists=True match=True**. Direct spot check (all 4 match the truncated hashes in `D3-table.md`):

```text
$ sha256sum central_bus/design/briefs/design-brief-onboarding-flow-6210d185.md central_bus/design/screens/ui-screen-login-3f4e1735.md central_bus/design/handoffs/handoff-login-screen-96ae3a34.md central_bus/design/system/design-system-axis-core-97864b54.md
b77eee5dc2505bcfed0cf0aeff18745ba6e2f4be2bbc023254550ce5c6761345  central_bus/design/briefs/design-brief-onboarding-flow-6210d185.md
0c27957d1d0c55a0b753240ceef89d344bf19a2848f53dc3c7e8d782a034a6b2  central_bus/design/screens/ui-screen-login-3f4e1735.md
8bdb01c0582d9f21cc41e13a22551a08aaf2efd3e29842d5bc89eaa040a44981  central_bus/design/handoffs/handoff-login-screen-96ae3a34.md
cf29a7dcdcc25493fb6179dca18e6b20233164fc75da9a880a4e620cfd089a82  central_bus/design/system/design-system-axis-core-97864b54.md
```

D3 table hashes: `b77eee5dc2505bcf…` (B1), `0c27957d1d0c55a0…` (U1), `8bdb01c0582d9f21…` (H1), `cf29a7dcdcc25493…` (S1) ✓

### `D3-mutation.json` = 7/7 ok (verified + reproduced)

```text
$ python - <<'EOF' ... json.load('bus/evidence/2026-12-28/design-mcp/D3-mutation.json') ...
source: axis_mcp/departments/design_mcp.py sha256: 170cefd16ba1462dd40bd0b74998faf0bcad96da686afdeb05cb4d47dacd254b
restored: True
count: 7 ok: 7
M1 True flip ['B3'] ratio 0.964 | a missing brief field is accepted
M2 True flip ['B4'] ratio 0.964 | a newline in a field is accepted again
M3 True flip ['A1', 'C2'] ratio 1.0 | a high finding no longer blocks
M4 True flip ['H4'] ratio 0.964 | any handoff target is accepted
M5 True flip ['S2'] ratio 0.964 | duplicate token names are accepted
M6 True flip ['U2'] ratio 0.964 | a screen without a default state is accepted
M7 True flip ['A3'] ratio 0.964 | a finding without evidence is accepted
```

Fresh run + mutation re-run in the clone:

```text
$ ... scripts/d3_design_eval.py
cases=29 pass=29 fail=0 · 1.7s
evidence: not written (a plain run never overwrites recorded evidence)
result:   PASS
FRESH_D3_EXIT=0

$ ... scripts/d3_design_eval.py --mutate
refusing to overwrite bus/evidence/2026-12-28/design-mcp/D3-mutation.json — use --force
MUTATE_NOFORCE_EXIT=1

$ ... scripts/d3_design_eval.py --mutate --force
[ok  ] M1 a missing brief field is accepted: {'B3': 'FAIL'} others_pass=96%
...
[ok  ] M7 a finding without evidence is accepted: {'A3': 'FAIL'} others_pass=96%

mutations=7 ok=7 restored=True
evidence: bus/evidence/2026-12-28/design-mcp/D3-mutation.json
result: PASS
MUTATE_FORCE_EXIT=0
$ sha256sum axis_mcp/departments/design_mcp.py
170cefd16ba1462dd40bd0b74998faf0bcad96da686afdeb05cb4d47dacd254b  axis_mcp/departments/design_mcp.py   # restored
```

D3 evaluated `I2` = `registered=True module_status=disabled runtime=current hard_stops=7` (PASS), `X1` = `new_files=12 inside=True watched_unchanged=True` (PASS).

---

## 5. Tests / counts — PASS

### Targeted guard set (exact command from the task)

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python -m pytest tests/test_design_mcp.py tests/test_departments_map.py tests/test_department_mcp.py tests/test_docs_drift.py tests/test_module_registry.py tests/test_module_registry_c1.py tests/test_module_registry_c2.py tests/test_mcp_card.py tests/test_mcp_hub.py tests/test_packaging.py tests/test_mcp_catalog.py tests/test_mcp_catalog_cards.py tests/test_pool_audit_evidence.py tests/test_rung1_smoke_checks.py tests/test_ops_monitor.py --no-cov -q -p no:cacheprovider
276 passed, 1 warning in 32.23s
EXIT=0
```

### Config / locked-test / manifest validators

```text
$ ... scripts/validate-opencode-config.py
[PASS] skills-paths: ...
[PASS] skill-id-collisions: ...
[PASS] skill-manifest: ...
[PASS] skill-description: ...
[PASS] agents-coverage: ...
[PASS] permission-lint: 7 broad read grants reviewed, 5 allowlisted nodes
[PASS] permission-actions: 136 permission rules checked against V2 action names
[PASS] deploy-qa-gate: /deploy QA gate: wrapper=yes, thresholds=9, stop-on-failure=yes, skip=--skip+--reason
result: OK
VALIDATE_OPENCODE_EXIT=0

$ ... scripts/validate-locked-tests.py
✅ locked-tests OK: 7 manifest entries == 7 @pytest.mark.locked collected
VALIDATE_LOCKED_EXIT=0

$ ... scripts/generate-specialist-manifest.py --check
up-to-date: docs/SPECIALIST-MANIFEST-v1.0.md
heads=20 team_roles=75 team_agent_files=74 head_agent_files=20 agent_files=95 unlisted=2
MANIFEST_CHECK_EXIT=0
```

### Known pre-existing environment failure (confirmed independently, NOT a regression)

```text
$ PYTHONPATH=. /data/projects/Lab-solocorp-os2.4/.venv/bin/python -m pytest tests/test_p2_sandbox.py::test_p2_scope_records_exact_4g_200_limits --no-cov -q -p no:cacheprovider
F                                                                        [100%]
...
E   AssertionError: scope probe failed: Scope command line contains environment variable, ...
E     Failed to connect to bus: No medium found
E     
E   assert 1 == 0
1 failed in 0.19s
EXIT=1
```

Confirmed: failure is `systemd-run --user --scope ...` → `Failed to connect to bus: No medium found` (systemd user bus unavailable in this shell); `tests/test_p2_sandbox.py` is **not** in the PR diff (`git diff --name-only origin/main...HEAD` has no entry for it), so it is a pre-existing environment limitation, not caused by PR #265.

---

## 6. Docs honesty — PASS

All numbers verified against the config in the clone:

| Claim | Where | Reality (measured) | Verdict |
|:--|:--|:--|:--:|
| 10 operational departments | `docs/STATUS.md` L45, `profiles/INDEX.md` L3, ADR-049 | `config/departments.json` `operational` = 10 (`cto, content-creator, product, legal, coo, cfo, cmo, web3, caio, design`) | ✅ |
| 14 registry modules | `docs/STATUS.md` L44, ADR-049 | `config/module-registry.json` = 14 modules + `_meta`, `_meta.total_modules == 14` | ✅ |
| 14 MCP servers / 12 enabled | `docs/STATUS.md` L43, ADR-049 | JSONC parse: 14 servers, 12 `disabled: false`, 2 `disabled: true` (`stealth-browser`, `outreach`) | ✅ |
| CTO 5 function profiles | `profiles/INDEX.md`, ADR-049, `config/departments.json` | `[05-architect, 07-engineering, 10-qa, 16-neteng, 17-cybersec]` | ✅ |
| Default enabled = 3 (`solocorp`, `central-bus`, `cto`) | `docs/STATUS.md` L44, config | registry enabled = exactly those 3 | ✅ |
| `scripts/report-doc-counts.py` line | `docs/STATUS.md` L175 | run: `profiles 22 · skills 34 · agent files 95 · config agents 24 · mcp servers 14 (12 enabled, 2 disabled) · commands 13` — matches verbatim | ✅ |
| D2 19/19 · D3 29/29 (15 success + 14 refusal) · mutation 7/7 · pytest 37 | `docs/STATUS.md`, `profiles/CERTIFICATION-REGISTRY.md`, `docs/runbooks/DESIGN-MCP.md`, ADR-049 | measured in §3/§4/§5 | ✅ |
| Runbook §4 literal snippet in a clone without `.venv` | `docs/runbooks/DESIGN-MCP.md` §4 | `ok 6 True`, `RUNBOOK_S4_EXIT=0` | ✅ |
| ADR-049 impact table 9→10 / 13→14 / 13(11)→14(12) / CTO 7→5 / default 3→3 | `decisions/ADR-049-design-department-2026-12-28.md` | matches config before/after (`git show origin/main:...`) | ✅ |

`profiles/CERTIFICATION-REGISTRY.md` design row states D1–D4 PASS at 2026-12-20 by independent `Reality Checker`, F1–F6 CLOSED, and register 2026-12-28 (ADR-049) — consistent with `bus/evidence/2026-12-20/design-mcp/CHECKER-REPORT-design-mcp.md` (overall PASS, 0 findings open) and the 2026-12-28 re-recorded evidence.

### Informational notes (not blockers)

- `docs/strategy/OWNER-CARDS-v1.md` L47 still says "9 operational: CTO · COO · CFO · Sales · Content · Product · Legal · CMO · Web3" (missing CAIO even before this PR). Confirmed **pre-existing**: `git diff --quiet origin/main...HEAD -- docs/strategy/OWNER-CARDS-v1.md` → unchanged by this PR. Out of PR scope.
- `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` §6 mentions the planned design ADR as "ADR-046"; the actual ADR number is **ADR-049**. This is a 2026-12-20 snapshot file; the PR's registration commits did not edit it (the ADR-049 note explains 045–048 are taken on other branches).
- `docs/runbooks/DESIGN-MCP.md` §10 records the 2026-12-20 Phase 1 sign-off at commit `0e3104a` / report `d35bcae` (including the historical "pytest 36 passed"); the registration-era independent check is this report. The §10 row is explicitly dated/historical, not a current-count claim.

---

## 7. Safety — PASS

### No secrets in the diff

```text
$ git diff origin/main...HEAD | grep -inE 'api[_-]?key|secret|password|passwd|bearer|ghp_|sk-[A-Za-z0-9]{10}|-----BEGIN' | head -30
# only benign matches:
#   - doc lines containing "credentials / secrets" (hard-stop wording)
#   - D3/H4 test fixture:
#     "../../etc/passwd" (expected invalid_artifact_id)
#     "engineering → invalid_handoff_target · ../../etc/passwd → invalid_artifact_id"
#   - tests/test_design_mcp.py: secret-refusal wording ("secret")
```

No credential values; no `.env`, no `config/provider.credentials.json` in the file list.

### Tool surface and imports (`axis_mcp/departments/design_mcp.py`)

- Imports are only: `hashlib`, `json`, `os`, `re`, `unicodedata`, `uuid`, `datetime`, `pathlib`, `typing`, `mcp.server.mcpserver.MCPServer`, `..paths`, `..bus_store.as_json`, `..runtime_freshness.freshness`. **No** `subprocess`, `socket`, `urllib`, `http`, `requests`, `httpx`, `aiohttp`, `openai`, `anthropic` (pinned by `test_module_has_no_network_llm_or_subprocess_imports` and by `grep`).
- Exactly 8 `@mcp.tool()` functions, all `design_*`: `department_info`, `create_brief`, `ux_flow_spec`, `design_system_spec`, `ui_screen_spec`, `accessibility_review`, `critique`, `handoff_pack`.
- All writes go through `_write_artifact(subdir, filename, body)` → `Path.write_text` only, after containment checks (`directory.is_relative_to(root)`, `path.parent == directory`, `path.is_relative_to(root)`) under `_design_root()` = `central_bus/design/` (override `SOLOCORP_DESIGN_DIR`). Refusals tested: path traversal (`invalid_artifact_id`), symlink escape (`invalid_path`), unknown artifacts (`missing_artifact`), wrong-type references (`invalid_reference`).
- No tool writes code, edits repo source, deploys, publishes, approves, calls an LLM/network, or touches credentials. Artifact bodies are markdown reports only; handoff is a manifest.
- `HANDOFF_TARGETS = {"cto"}` and `design_handoff_pack` refuses any other `handoff_to` with `invalid_handoff_target` (D3 case H4).
- Every output carries `review_required: True` (`_error()` helper + every success payload + `department_info`); artifact-writing success payloads have `"approved": False`; handoff has `"published": False`. Grep for `"approved": True`, `"published": True`, `"review_required": False` → **no matches** (exit 1). D2 checks `every_output_requires_human_review` (13/13 True) and `no_tool_reports_approval` pass.
- `no_findings_recorded` is not treated as a pass (accessibility/critique verdicts: 0 findings → `no_findings_recorded`; high/critical → `block`; medium/low → `revise`).

---

## Findings

| Id | Severity | Finding | Evidence | Suggested action |
|:--|:--:|:--|:--|:--|
| **P1** | **LOW** | `bus/evidence/2026-12-28/design-mcp/D2-eval.json` (`repo_head: "143df8ca"`), `D3-eval.json` (`repo_head: "143df8ca"`) and `D3-design-mcp.md` (`Evaluated: 143df8ca`) were recorded while the registration changes were still uncommitted in the working tree (D2 generated 2026-12-28T00:35:50Z, D3 00:36:11Z; registration commit `d94d7ee9` at 00:42:45Z). At `143df8ca` the 4 product files hash differently (`design_mcp.py` = `c4b681b9…` vs recorded `170cefd1…`), while the recorded §2 hashes match branch HEAD `84245bea` exactly and `--verify-against` passes at HEAD. | `sha256sum` at HEAD vs `git show 143df8ca:…`; `git show -s d94d7ee9` author date 2026-12-28T00:42:45Z | Documentation/provenance only. Optional: add a note in the next evidence round (or have the evidence recorder write `repo_head` + `dirty: true`). No code change needed. |
| **P2** | INFO | `docs/strategy/OWNER-CARDS-v1.md` L47 says "9 operational: …" (missing CAIO and Design). Pre-existing on `origin/main`; not touched by this PR. | `git diff --quiet origin/main...HEAD -- docs/strategy/OWNER-CARDS-v1.md` → exit 0 (unchanged) | Out of scope for PR #265; separate docs cleanup if desired. |
| **P3** | INFO | D1 evidence §6 mentions planned design ADR as "ADR-046"; actual ADR is ADR-049. D1 is a 2026-12-20 snapshot; not edited by this PR. | `grep "ADR-046" bus/evidence/2026-12-20/design-mcp/D1-design-department.md` | Optional historical note; do not rewrite evidence history. |
| **P4** | INFO | Runbook §10 sign-off records the 2026-12-20 Phase 1 check (`0e3104a` / `d35bcae`, "pytest 36 passed"), not the 2026-12-28 registration. The registration-era check is this report. | `docs/runbooks/DESIGN-MCP.md` §10 | Optional pointer to this report when convenient. |

No CRITICAL / HIGH / MEDIUM findings.

---

## Limitations of this check

- Only the specified targeted guard set + validators were run; the full repository test suite was **not** run.
- Not tested on Windows/macOS; no GitHub Actions/CI status was evaluated (`mergeStateStatus: BLOCKED` came from GitHub, not investigated).
- Concurrency/performance of the Design MCP is not tested (same as D3 §8).
- The fresh D3 and `--mutate --force` runs were done in the throwaway clone `/tmp/opencode/pr265-check-452752`; that clone now has untracked artifacts under `central_bus/design/` and modified `D2-eval.*` / `D3-mutation.json` from those runs. The `/tmp/opencode/design-mcp` worktree and `/data/projects/Lab-solocorp-os2.4` were not modified (only this report was added to the former).
- No maker files were edited by the checker; no push was done.

---

**Verdict: PASS** — registration is correct and dynamic, D2/D3 evidence reproduces (29/29 PASS, 19/19 D2, 7/7 mutation), tests/validators are green (276 passed), docs counts match config, and the safety boundary holds. One LOW provenance finding (P1) is non-blocking.

**Checker:** TestingRealityChecker (Reality Checker) · **Date:** 2026-12-28 · **Clone:** `/tmp/opencode/pr265-check-452752` · **Branch check:** `feat/design-mcp` @ `84245beab40ffa11841094debc6b51d646a99f78`

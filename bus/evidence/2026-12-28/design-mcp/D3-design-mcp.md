# D3 — Design MCP (2026-12-28)

> **Evaluated:** `143df8ca` · **Date:** 2026-12-28T00:36:11.790501+00:00 · **Harness:** `scripts/d3_design_eval.py` · **Duration:** 1.7s
>
> **Status: maker evidence, not an approval.** An independent checker must replay and sign.
> **D1:** `bus/evidence/2026-12-20/design-mcp/D1-design-department.md` · **D2:** `scripts/verify-design.py` · **D4:** `docs/runbooks/DESIGN-MCP.md`

## 1. Summary

- **Cases:** 29 · **PASS:** 29 · **FAIL:** 0
- **Success paths:** 15 · **Refusal paths:** 14
- **Exit code:** `0`
- **Method:** real MCP stdio (`python -m axis_mcp.departments.design_mcp`) against the
  worktree's `central_bus/design/` with `SOLOCORP_DESIGN_NOW` pinned to 2026-12-20T12:00Z.
  Every expectation is declared before the call. Success cases leave real artifact
  files (id + sha256 below); refusal cases assert the error code **and** that the file
  count did not change.

## 2. What was evaluated

| File | SHA-256 |
|:--|:--|
| `axis_mcp/departments/design_mcp.py` | `170cefd16ba1462dd40bd0b74998faf0bcad96da686afdeb05cb4d47dacd254b` |
| `scripts/d3_design_eval.py` | `b52629c8be7a4eb32c47e080e86ebb701e0330bd642db798201251277b1fc246` |
| `scripts/verify-design.py` | `b22cf72f4640a33c62919ac8cff7701d13d4b8cf7320af37edf12cbe6f0dcbfe` |
| `tests/test_design_mcp.py` | `0442fc152411b4053befa753e37f1170916015f45c650f8aa94d3833f00deee7` |

## 3. Results — expected vs actual (29 cases)

| # | งานที่สั่ง | คาดว่าได้อะไร | ได้จริงอะไร | ผล | พังเพราะอะไร (root cause) |
|:--|:--|:--|:--|:--:|:--|
| I1 | department identity: head, function profile, six specialists, data root | head design-kreet · function 09-ui-designer · 6 specialists · data_root central_bus/design/ · review_required true | head=design-kreet function=09-ui-designer specialists=6 data_root=central_bus/design/ | **PASS** | — |
| I2 | department boundary: registration present, hard stops, runtime freshness | registered true · module_status disabled · hard stops cover code/deploy/publish/approval/LLM · runtime has restart_required | registered=True module_status=disabled runtime=current hard_stops=7 | **PASS** | — |
| B1 | brief is written under briefs/ with matching sha256 and review flag | ok · artifact under briefs/ · sha256 matches file · id in file · review_required true · approved false | design-brief-onboarding-flow-6210d185 · path=central_bus/design/briefs/design-brief-onboarding-flow-6210d185.md · sha256=b77eee5dc2505bcf… · file=True digest=True id_in_file=True | **PASS** | — |
| B2 | a Thai title keeps a readable unicode slug | ok · artifact id keeps the Thai slug · file written · review_required true | design-brief-หน้าจอเข้าสู่ระบบ-396baf7e · path=central_bus/design/briefs/design-brief-หน้าจอเข้าสู่ระบบ-396baf7e.md · sha256=a7b1156b342f28cf… · file=True digest=True id_in_file=True thai_slug=True | **PASS** | — |
| B3 | missing constraints is refused and nothing is written | error missing_field · missing ['constraints'] · file count unchanged | error=missing_field missing=['constraints'] files 14->14 | **PASS** | — |
| B4 | line breaks and exotic separators in a brief field are refused | 6 separators → all invalid_text · nothing written | errors={'lf': 'invalid_text', 'u2028': 'invalid_text', 'u2029': 'invalid_text', 'vt': 'invalid_text', 'ff': 'invalid_text', 'cr': 'invalid_text'} files 14->14 | **PASS** | — |
| B5 | a title that cannot slug is refused | error invalid_slug | error=invalid_slug | **PASS** | — |
| F1 | flow spec is written and records the referenced brief hash | ok · 2 steps · 2 screens · brief sha256 matches · artifact under flows/ | ux-flow-signup-dc848dbc · path=central_bus/design/flows/ux-flow-signup-dc848dbc.md · sha256=46b9b0758e0fb23e… · file=True digest=True id_in_file=True brief_sha_match=True steps=2 screens=2 | **PASS** | — |
| F2 | flow without steps or with 51 steps is refused | empty steps → missing_steps · 51 steps → too_many_items | empty=missing_steps many=too_many_items | **PASS** | — |
| F3 | flow referencing an unknown brief is refused | error missing_artifact · missing ['design-brief-ghost-00000000'] | error=missing_artifact missing=['design-brief-ghost-00000000'] | **PASS** | — |
| S1 | design-system spec is written with token counts and components | ok · color 2 · typography 1 · spacing 1 · radius 1 · 2 components · under system/ | design-system-axis-core-97864b54 · path=central_bus/design/system/design-system-axis-core-97864b54.md · sha256=cf29a7dcdcc25493… · file=True digest=True id_in_file=True counts={'color': 2, 'radius': 1, 'spacing': 1, 'typography': 1} components=2 | **PASS** | — |
| S2 | duplicate token names are refused | error duplicate_token | error=duplicate_token | **PASS** | — |
| S3 | bad token name and missing typography are refused | invalid_token ×3 · missing_tokens | codes={'bad_name': 'invalid_token', 'no_value': 'invalid_token', 'no_separator': 'invalid_token', 'missing_typography': 'missing_tokens'} | **PASS** | — |
| F4 | flow referencing a non-brief artifact is refused | error invalid_reference (a design_system id is not a brief) | error=invalid_reference message=brief_id must reference a design_brief artifact, got design_system | **PASS** | — |
| U1 | screen spec is written and records the design-system hash | ok · 4 states · 3 breakpoints · 2 copy slots · system sha matches · under screens/ | ui-screen-login-3f4e1735 · path=central_bus/design/screens/ui-screen-login-3f4e1735.md · sha256=0c27957d1d0c55a0… · file=True digest=True id_in_file=True system_sha_match=True states=4 responsive=3 copy=2 | **PASS** | — |
| U2 | screen without a default state or without responsive rules is refused | no default → missing_default_state · no responsive → missing_responsive | no_default=missing_default_state no_responsive=missing_responsive | **PASS** | — |
| U3 | screen referencing a non-system artifact is refused | error invalid_reference (a brief id is not a design_system) | error=invalid_reference | **PASS** | — |
| A1 | accessibility review with a high finding returns verdict block | ok · verdict block · high 1 · checklist 18 · automated_check false · approved false · under reviews/ | a11y-ui-screen-login-3f4e1735-fef26313 · path=central_bus/design/reviews/a11y-ui-screen-login-3f4e1735-fef26313.md · sha256=9a5daf470dac1539… · file=True digest=True id_in_file=True verdict=block counts={'critical': 0, 'high': 1, 'low': 0, 'medium': 0} checklist=18 | **PASS** | — |
| A2 | accessibility review with no findings is not a pass | ok · verdict no_findings_recorded · approved false · review_required true | a11y-ui-screen-login-3f4e1735-3a7207a2 · path=central_bus/design/reviews/a11y-ui-screen-login-3f4e1735-3a7207a2.md · sha256=8f6892c258e62b1d… · file=True digest=True id_in_file=True verdict=no_findings_recorded approved=False | **PASS** | — |
| A3 | malformed findings are refused (severity, evidence, shape) | invalid_severity · missing_evidence · invalid_finding · invalid_text | codes={'severity': 'invalid_severity', 'evidence': 'missing_evidence', 'malformed': 'invalid_finding', 'control': 'invalid_text'} | **PASS** | — |
| C1 | critique against a design system records the token hash and verdict revise | ok · verdict revise · tokens_checked sha256 matches system · under reviews/ | critique-ui-screen-login-3f4e1735-e5abaf14 · path=central_bus/design/reviews/critique-ui-screen-login-3f4e1735-e5abaf14.md · sha256=35682ddb99c11543… · file=True digest=True id_in_file=True verdict=revise tokens_sha_match=True | **PASS** | — |
| C2 | critique with a critical finding returns verdict block | ok · verdict block · critical 1 · tokens_checked null | critique-ui-screen-login-3f4e1735-12781c38 · path=central_bus/design/reviews/critique-ui-screen-login-3f4e1735-12781c38.md · sha256=c235c3afcbf1b425… · file=True digest=True id_in_file=True verdict=block tokens=None | **PASS** | — |
| C3 | critique without findings is not a pass | ok · verdict no_findings_recorded · approved false | critique-ui-screen-login-3f4e1735-c17f5df2 · path=central_bus/design/reviews/critique-ui-screen-login-3f4e1735-c17f5df2.md · sha256=a0eb7b3705ba009f… · file=True digest=True id_in_file=True verdict=no_findings_recorded | **PASS** | — |
| C4 | critique referencing unknown or wrong-type system is refused | unknown → missing_artifact · brief id → invalid_reference | unknown=missing_artifact wrong=invalid_reference | **PASS** | — |
| H1 | handoff pack manifests five artifacts with matching hashes | ok · handoff_to cto · 5 artifacts · every sha256 matches · published false · approved false · under handoffs/ | handoff-login-screen-96ae3a34 · path=central_bus/design/handoffs/handoff-login-screen-96ae3a34.md · sha256=8bdb01c0582d9f21… · file=True digest=True id_in_file=True handoff_to=cto count=5 manifest_hashes=True published=False | **PASS** | — |
| H2 | repeated artifact ids are deduplicated in the manifest | ok · artifact_count 1 | handoff-login-dedupe-38e70097 · path=central_bus/design/handoffs/handoff-login-dedupe-38e70097.md · sha256=b1497182b6bfac2b… · file=True digest=True id_in_file=True count=1 | **PASS** | — |
| H3 | handoff with an unknown artifact is refused and writes nothing | error missing_artifact · missing ['design-brief-ghost-00000000'] · file count unchanged | error=missing_artifact missing=['design-brief-ghost-00000000'] files 24->24 | **PASS** | — |
| H4 | handoff refuses other targets, traversal ids and empty ids | engineering → invalid_handoff_target · ../../etc/passwd → invalid_artifact_id · empty → missing_artifacts · nothing written | codes={'target': 'invalid_handoff_target', 'traversal': 'invalid_artifact_id', 'empty': 'missing_artifacts'} files 24->24 | **PASS** | — |
| X1 | all writes stay under central_bus/design; watched config files unchanged | 12 new artifact files, all under central_bus/design/ · config/departments.json, config/module-registry.json, opencode.jsonc, profiles/08-design/SOUL.md hashes unchanged | new_files=12 inside=True watched_unchanged=True files=['a11y-ui-screen-login-3f4e1735-3a7207a2.md', 'a11y-ui-screen-login-3f4e1735-fef26313.md', 'critique-ui-screen-login-3f4e1735-12781c38.md', 'critique-ui-screen-login-3f4e1735-c17f5df2.md', 'critique-ui-screen-login-3f4e1735-e5abaf14.md', 'design-brief-onboarding-flow-6210d185.md', 'design-brief-หน้าจอเข้าสู่ระบบ-396baf7e.md', 'design-system-axis-core-97864b54.md', 'handoff-login-dedupe-38e70097.md', 'handoff-login-screen-96ae3a34.md', 'ui-screen-login-3f4e1735.md', 'ux-flow-signup-dc848dbc.md'] | **PASS** | — |

## 4. Failures and root causes

| # | Case | Actual | Root cause / next action |
|:--|:--|:--|:--|
| — | ไม่มี FAIL ในรอบนี้ (ทุก case ตรงกับ expectation ที่ประกาศไว้ก่อนเรียก) | — | — |

> Note: a **FAIL** verdict means the tool disagreed with the expectation declared before
> the call. A refusal case that returns the right error is a **PASS** — it is a failure
> path of the tool, not a failure of the evaluation.

## 5. Harness iterations

- Round 1 (2026-12-20): first run was FAIL — case B2 (a Thai title keeps a readable unicode slug) found a real defect: _slug used re.sub(r'[^\w]+', ...) and Python's \w does not match Thai combining marks (Mn/Mc), so 'หน้าจอเข้าสู่ระบบ' became 'หน-าจอเข-าส-ระบบ'; the same check would have refused Thai artifact ids in _resolve_artifact. Fixed: _slug and _resolve_artifact now accept letters, digits, '_' and '-' plus Mn/Mc marks, and test test_thai_title_keeps_its_vowels_and_marks_in_the_slug pins it. Round 2 (the recorded run): 29/29 PASS.
- The harness runs against the worktree's real central_bus/design/ so every artifact named in this table exists on disk and can be re-hashed; refusal cases assert both the error code and that the file count did not change.
- Round 3 (2026-12-28): after registration (ADR-049) the department info reads the registration flag from config at call time — case I2 now expects registered=true with module_status=disabled (module is registered but off by default). The 2026-12-20 run recorded the pre-registration state (registered=false) and stays as history.

## 6. Mutation check — the guards go red when a defect returns

Source `axis_mcp/departments/design_mcp.py` · sha256 `170cefd16ba1462d…` · restored `True`

| Id | Injected defect | Must flip | Other cases pass | Verdict |
|:--|:--|:--|:--:|:--:|
| M1 | a missing brief field is accepted | B3 | 96% | **ok** |
| M2 | a newline in a field is accepted again | B4 | 96% | **ok** |
| M3 | a high finding no longer blocks | A1, C2 | 100% | **ok** |
| M4 | any handoff target is accepted | H4 | 96% | **ok** |
| M5 | duplicate token names are accepted | S2 | 96% | **ok** |
| M6 | a screen without a default state is accepted | U2 | 96% | **ok** |
| M7 | a finding without evidence is accepted | A3 | 96% | **ok** |


## 7. Artifacts on disk (verifiable)

All artifacts named in the table exist under `central_bus/design/` in this worktree.
Re-hash one with::

    sha256sum central_bus/design/<folder>/<artifact-id>.md

## 8. Known limitations (not D3 failures)

- Accessibility review is advisory: the tool runs no automated check and
  `no_findings_recorded` is never reported as a pass.
- `handoff_to` accepts only `cto` (CEO-confirmed 2026-12-20; opening it later is a scope change).
- Concurrency is not exercised (cases run sequentially).
- The department is registered as an operational department in `config/departments.json`
  (mcp `design`) and as module `design` in `config/module-registry.json` (ADR-049,
  2026-12-28); the module is registered `disabled` by default and is enabled from the MCP hub.
- Artifact ids carry a random 8-hex suffix, so a replay produces new ids; `--verify-against`
  compares verdicts, expectations and source hashes, not artifact ids.

## 9. Reproduce

```bash
cd /tmp/opencode/design-mcp            # or the repo root after merge
source /data/projects/Lab-solocorp-os2.4/.venv/bin/activate
export PYTHONPATH=.
python scripts/d3_design_eval.py                       # evaluate; writes no evidence files (writes 12 new artifacts under central_bus/design/)
python scripts/d3_design_eval.py --write-evidence      # record after a code commit
python scripts/d3_design_eval.py --mutate              # 7 defects must flip their cases
python scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-28/design-mcp/D3-eval.json
```

A plain run never overwrites recorded evidence; `--write-evidence` refuses without `--force`.

## 10. Independent check

| Field | Value |
|:--|:--|
| Checker | _(pending — ต้องเป็นคนละตัวกับ maker)_ |
| Re-run timestamp | _(pending)_ |
| Cases compared | _(pending)_ |
| Verdict | _(pending)_ |

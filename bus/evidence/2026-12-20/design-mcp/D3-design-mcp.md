# D3 — Design MCP (2026-12-20)

> **Evaluated:** `1f52192` · **Date:** 2026-12-20T15:27:18.630198+00:00 · **Harness:** `scripts/d3_design_eval.py` · **Duration:** 1.7s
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
| `axis_mcp/departments/design_mcp.py` | `c4b681b9faf1a78ca968f47fd08d065ede7fa3d64dea00e7fee7b14d978b053a` |
| `scripts/d3_design_eval.py` | `912d0b890d22398d515e3a3184b23b26daac715121dc6c80c98b90db8ed7f21a` |
| `scripts/verify-design.py` | `5ffc9320378cc80621cfc949b1c29e164d1a046538c2bb1db68d9885c5e544a0` |
| `tests/test_design_mcp.py` | `4657ac949f448485ef73c40e5ea50c8173a5fd275c843fe295a1e30c66af8f05` |

## 3. Results — expected vs actual (29 cases)

| # | งานที่สั่ง | คาดว่าได้อะไร | ได้จริงอะไร | ผล | พังเพราะอะไร (root cause) |
|:--|:--|:--|:--|:--:|:--|
| I1 | department identity: head, function profile, six specialists, data root | head design-kreet · function 09-ui-designer · 6 specialists · data_root central_bus/design/ · review_required true | head=design-kreet function=09-ui-designer specialists=6 data_root=central_bus/design/ | **PASS** | — |
| I2 | department boundary: registration pending, hard stops, runtime freshness | registered false · hard stops cover code/deploy/publish/approval/LLM · runtime has restart_required | registered=False runtime=current hard_stops=7 | **PASS** | — |
| B1 | brief is written under briefs/ with matching sha256 and review flag | ok · artifact under briefs/ · sha256 matches file · id in file · review_required true · approved false | design-brief-onboarding-flow-d22991b1 · path=central_bus/design/briefs/design-brief-onboarding-flow-d22991b1.md · sha256=1e9070d96310dc85… · file=True digest=True id_in_file=True | **PASS** | — |
| B2 | a Thai title keeps a readable unicode slug | ok · artifact id keeps the Thai slug · file written · review_required true | design-brief-หน้าจอเข้าสู่ระบบ-ff897966 · path=central_bus/design/briefs/design-brief-หน้าจอเข้าสู่ระบบ-ff897966.md · sha256=1da99eb289fe127c… · file=True digest=True id_in_file=True thai_slug=True | **PASS** | — |
| B3 | missing constraints is refused and nothing is written | error missing_field · missing ['constraints'] · file count unchanged | error=missing_field missing=['constraints'] files 2->2 | **PASS** | — |
| B4 | line breaks and exotic separators in a brief field are refused | 6 separators → all invalid_text · nothing written | errors={'lf': 'invalid_text', 'u2028': 'invalid_text', 'u2029': 'invalid_text', 'vt': 'invalid_text', 'ff': 'invalid_text', 'cr': 'invalid_text'} files 2->2 | **PASS** | — |
| B5 | a title that cannot slug is refused | error invalid_slug | error=invalid_slug | **PASS** | — |
| F1 | flow spec is written and records the referenced brief hash | ok · 2 steps · 2 screens · brief sha256 matches · artifact under flows/ | ux-flow-signup-99030ddd · path=central_bus/design/flows/ux-flow-signup-99030ddd.md · sha256=cf5469791730bb7e… · file=True digest=True id_in_file=True brief_sha_match=True steps=2 screens=2 | **PASS** | — |
| F2 | flow without steps or with 51 steps is refused | empty steps → missing_steps · 51 steps → too_many_items | empty=missing_steps many=too_many_items | **PASS** | — |
| F3 | flow referencing an unknown brief is refused | error missing_artifact · missing ['design-brief-ghost-00000000'] | error=missing_artifact missing=['design-brief-ghost-00000000'] | **PASS** | — |
| S1 | design-system spec is written with token counts and components | ok · color 2 · typography 1 · spacing 1 · radius 1 · 2 components · under system/ | design-system-axis-core-6955885d · path=central_bus/design/system/design-system-axis-core-6955885d.md · sha256=3b1a4f0539388a03… · file=True digest=True id_in_file=True counts={'color': 2, 'radius': 1, 'spacing': 1, 'typography': 1} components=2 | **PASS** | — |
| S2 | duplicate token names are refused | error duplicate_token | error=duplicate_token | **PASS** | — |
| S3 | bad token name and missing typography are refused | invalid_token ×3 · missing_tokens | codes={'bad_name': 'invalid_token', 'no_value': 'invalid_token', 'no_separator': 'invalid_token', 'missing_typography': 'missing_tokens'} | **PASS** | — |
| F4 | flow referencing a non-brief artifact is refused | error invalid_reference (a design_system id is not a brief) | error=invalid_reference message=brief_id must reference a design_brief artifact, got design_system | **PASS** | — |
| U1 | screen spec is written and records the design-system hash | ok · 4 states · 3 breakpoints · 2 copy slots · system sha matches · under screens/ | ui-screen-login-7602b3fe · path=central_bus/design/screens/ui-screen-login-7602b3fe.md · sha256=0a16648bf7f71aea… · file=True digest=True id_in_file=True system_sha_match=True states=4 responsive=3 copy=2 | **PASS** | — |
| U2 | screen without a default state or without responsive rules is refused | no default → missing_default_state · no responsive → missing_responsive | no_default=missing_default_state no_responsive=missing_responsive | **PASS** | — |
| U3 | screen referencing a non-system artifact is refused | error invalid_reference (a brief id is not a design_system) | error=invalid_reference | **PASS** | — |
| A1 | accessibility review with a high finding returns verdict block | ok · verdict block · high 1 · checklist 18 · automated_check false · approved false · under reviews/ | a11y-ui-screen-login-7602b3fe-8e916329 · path=central_bus/design/reviews/a11y-ui-screen-login-7602b3fe-8e916329.md · sha256=033658675214b795… · file=True digest=True id_in_file=True verdict=block counts={'critical': 0, 'high': 1, 'low': 0, 'medium': 0} checklist=18 | **PASS** | — |
| A2 | accessibility review with no findings is not a pass | ok · verdict no_findings_recorded · approved false · review_required true | a11y-ui-screen-login-7602b3fe-0fb2ebda · path=central_bus/design/reviews/a11y-ui-screen-login-7602b3fe-0fb2ebda.md · sha256=d76518809f61da42… · file=True digest=True id_in_file=True verdict=no_findings_recorded approved=False | **PASS** | — |
| A3 | malformed findings are refused (severity, evidence, shape) | invalid_severity · missing_evidence · invalid_finding · invalid_text | codes={'severity': 'invalid_severity', 'evidence': 'missing_evidence', 'malformed': 'invalid_finding', 'control': 'invalid_text'} | **PASS** | — |
| C1 | critique against a design system records the token hash and verdict revise | ok · verdict revise · tokens_checked sha256 matches system · under reviews/ | critique-ui-screen-login-7602b3fe-2f527be0 · path=central_bus/design/reviews/critique-ui-screen-login-7602b3fe-2f527be0.md · sha256=1c05e7ab35a9867a… · file=True digest=True id_in_file=True verdict=revise tokens_sha_match=True | **PASS** | — |
| C2 | critique with a critical finding returns verdict block | ok · verdict block · critical 1 · tokens_checked null | critique-ui-screen-login-7602b3fe-b7323756 · path=central_bus/design/reviews/critique-ui-screen-login-7602b3fe-b7323756.md · sha256=e664c050cbd68348… · file=True digest=True id_in_file=True verdict=block tokens=None | **PASS** | — |
| C3 | critique without findings is not a pass | ok · verdict no_findings_recorded · approved false | critique-ui-screen-login-7602b3fe-88cfc3ab · path=central_bus/design/reviews/critique-ui-screen-login-7602b3fe-88cfc3ab.md · sha256=97356250924dd4ec… · file=True digest=True id_in_file=True verdict=no_findings_recorded | **PASS** | — |
| C4 | critique referencing unknown or wrong-type system is refused | unknown → missing_artifact · brief id → invalid_reference | unknown=missing_artifact wrong=invalid_reference | **PASS** | — |
| H1 | handoff pack manifests five artifacts with matching hashes | ok · handoff_to cto · 5 artifacts · every sha256 matches · published false · approved false · under handoffs/ | handoff-login-screen-582b2349 · path=central_bus/design/handoffs/handoff-login-screen-582b2349.md · sha256=4777eb28bbbeca6a… · file=True digest=True id_in_file=True handoff_to=cto count=5 manifest_hashes=True published=False | **PASS** | — |
| H2 | repeated artifact ids are deduplicated in the manifest | ok · artifact_count 1 | handoff-login-dedupe-7ca239ac · path=central_bus/design/handoffs/handoff-login-dedupe-7ca239ac.md · sha256=042baf018c83e452… · file=True digest=True id_in_file=True count=1 | **PASS** | — |
| H3 | handoff with an unknown artifact is refused and writes nothing | error missing_artifact · missing ['design-brief-ghost-00000000'] · file count unchanged | error=missing_artifact missing=['design-brief-ghost-00000000'] files 12->12 | **PASS** | — |
| H4 | handoff refuses other targets, traversal ids and empty ids | engineering → invalid_handoff_target · ../../etc/passwd → invalid_artifact_id · empty → missing_artifacts · nothing written | codes={'target': 'invalid_handoff_target', 'traversal': 'invalid_artifact_id', 'empty': 'missing_artifacts'} files 12->12 | **PASS** | — |
| X1 | all writes stay under central_bus/design; watched config files unchanged | 12 new artifact files, all under central_bus/design/ · config/departments.json, config/module-registry.json, opencode.jsonc, profiles/08-design/SOUL.md hashes unchanged | new_files=12 inside=True watched_unchanged=True files=['a11y-ui-screen-login-7602b3fe-0fb2ebda.md', 'a11y-ui-screen-login-7602b3fe-8e916329.md', 'critique-ui-screen-login-7602b3fe-2f527be0.md', 'critique-ui-screen-login-7602b3fe-88cfc3ab.md', 'critique-ui-screen-login-7602b3fe-b7323756.md', 'design-brief-onboarding-flow-d22991b1.md', 'design-brief-หน้าจอเข้าสู่ระบบ-ff897966.md', 'design-system-axis-core-6955885d.md', 'handoff-login-dedupe-7ca239ac.md', 'handoff-login-screen-582b2349.md', 'ui-screen-login-7602b3fe.md', 'ux-flow-signup-99030ddd.md'] | **PASS** | — |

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

## 6. Mutation check — the guards go red when a defect returns

Source `axis_mcp/departments/design_mcp.py` · sha256 `c4b681b9faf1a78c…` · restored `True`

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
- The department is not registered in `config/departments.json` / `config/module-registry.json`
  during the Phase 5 baseline window — registration is deferred until after 2026-12-28.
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
python scripts/d3_design_eval.py --verify-against bus/evidence/2026-12-20/design-mcp/D3-eval.json
```

A plain run never overwrites recorded evidence; `--write-evidence` refuses without `--force`.

> **Post-checker edit (F3, 2026-12-20):** the §9 comment above was corrected from `# evaluate; writes nothing` (checker finding F3 — a plain run writes no *evidence* files but does write 12 new artifact `.md` files under `central_bus/design/`). The same one-line comment fix was applied to the harness `_doc()` generator (`scripts/d3_design_eval.py`). The recorded run used harness sha `912d0b89…7f21a` (see §2); the current harness sha after this comment-only edit is `642b066b…2eee`. The harness is excluded from `--verify-against` hash comparison, so replay still passes; the recorded `D3-eval.json` `product_sha256` remains the record of the run at `1f52192`.

## 10. Independent check

| Field | Value |
|:--|:--|
| Checker | Reality Checker — independent (≠ maker), 2026-12-20T15:31:29Z |
| Re-run timestamp | 2026-12-20T15:31:29Z — clean clone `/tmp/opencode/design-mcp-check-XWURp5` |
| Cases compared | 29/29 reproduced (identical verdicts + hashes) · 12/12 artifact sha256 verified on disk · 36 tests passed · D2 19/19 · mutation 7/7 |
| Verdict | **PASS (D1–D4)** — `CHECKER-REPORT-design-mcp.md` · `D4-verification.md` (checker commit `d35bcae`) |

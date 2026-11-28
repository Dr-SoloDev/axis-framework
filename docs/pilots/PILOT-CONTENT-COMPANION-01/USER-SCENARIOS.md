# CCP-01 — User Scenarios & Acceptance Criteria

> Content Head owns these scenarios. QA uses them for evidence. **No-publish pilot:** the gate is read-only.
> Revised 2026-11-28 per Content review (see [reviews/CONTENT-REVIEW-01.md](reviews/CONTENT-REVIEW-01.md)).

## Engine truths (must be reflected in UI and tests)

1. **Version is campaign-level, not script-level.** Every artifact write (`create_video_script`, each `design_visual_prompt`, each save) bumps the campaign version and clears `review` + `approved_version`. Display the version from the **last call response** or the **gate response** — never a cached script version.
2. **`save_human_edited_artifact` requires an existing `source_filename`.** After every save, rebind `source_filename` to the newest returned filename. Keeping the original `create_video_script` filename forks a sibling edit on save #2.
3. **`edit_note` is mandatory.** The UI must ask for it before saving.
4. **`campaign_id` is hard-required** and must be the raw `hs-<id>`; omitting it creates a standalone artifact and later saves fail “campaign not found”.
5. **The gate cannot pass in this pilot by design.** The script is `video_script`; the audio-cue check fails and `confirm_media_rights` / `confirm_source_verification` are denied. Expect `review_required` and failed checks **always**. Goal = comprehension, never clearing.
6. **Visual prompts are client-mapped to sections.** `design_visual_prompt` has no section id or script dependency; section↔prompt mapping is client-only and may drift. Do not promise gate freshness for visuals.
7. **Provenance is only safe if every save descends from a `create_video_script` in that campaign.** Do not import a draft as v1; `ingest_client_generated_artifact` is denied.
8. **`review_publish_gate` writes a report artifact per call.** Refresh on demand; never poll.
9. **Trust surface must be visible:** gate status verbatim (`review_required` / `gate_passed`), raw `publish_action`, version reviewed, every failed check with `detail`, `approved_version` = none, `published: false`, “draft/cache — Vault is of record”, current filename copyable. No local approve/publish toggle.
10. **Canonical beat shape:** the engine writes Hook / Context / Example / Close. Hook Studio's Hook / Story / Offer is a UI shape; render compatibility is Phase 2, not asserted in the pilot.

## Scenario 1 — First governed script

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open Hook Studio, open Content panel | Shows disconnected state |
| 2 | Connect | `content_department_info` succeeds; status = connected |
| 3 | Create a new script (title, core message, 30–60 s) | `create_video_script` returns `filename` + version `1`; campaign id = raw `hs-<id>` |
| 4 | Edit Hook/Story/Offer sections | Editor works; no save yet |
| 5 | Save to Content — **ask for edit note** | `save_human_edited_artifact` with `edit_note`; returns new filename + version; UI rebinds `source_filename` to the new filename |
| 6 | Open gate panel | `review_publish_gate` shows `review_required` + failed checks; **no publish/approve button** |
| 7 | Create/track task | `task_create` returns task id; `result_ref` = latest artifact filename |

**Acceptance:** artifact in Vault; `source_filename` points to the newest version; version shown from response/gate; 0 publish actions; task linked.

## Scenario 2 — Visual prompt pack

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open a saved script | Shows raw campaign id + version from the last response/gate |
| 2 | For 3 sections, click “Create visual prompt” | 3 `design_visual_prompt` calls; each returns a prompt artifact and bumps campaign version |
| 3 | View prompt list | Shows section label + prompt (client-side mapping); no image generation |
| 4 | View gate | Gate version is the **latest campaign version**, not the script's earlier version |
| 5 | Edit a prompt text | Local edit only until saved; save explicitly |

**Acceptance:** 3 distinct prompt artifacts; no provider spend; no image files; no publish; UI does not show a stale version; section mapping is labeled as client-side.

## Scenario 3 — Recovery & no data loss

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Edit a script, keep it unsaved | Draft marked dirty |
| 2 | Kill/stop the Python sidecar | UI shows “disconnected”; draft remains |
| 3 | Try to save | Clear error; no silent failure; draft preserved |
| 4 | Restart sidecar, click retry | Reconnect; re-read gate/version |
| 5 | Save again | Exactly one head: rebind `source_filename` to newest; no sibling fork |
| 6 | Restart Hook Studio | Reconnect; latest version from gate; no duplicate head |

**Acceptance:** no data loss; no sibling fork; clear error + retry; latest version correct.

## Scenario 4 — Gate blocker comprehension (read-only)

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open gate panel for the campaign | Shows `review_required` + failed checks with `detail` |
| 2 | Expand “What do I do?” | Shows next action (rights/source/audio flow — outside pilot); no approval action |
| 3 | Confirm no publish/approve control exists | Only read-only status; `record_human_approval` not reachable |
| 4 | Confirm trust surface | `approved_version` none, `published: false`, “Vault is of record” |

**Acceptance:** blockers readable; user can explain the next step; **never promises the gate can be cleared in this pilot**; 0 publish/approval actions.

---

## User-test protocol

- 3 users: 1 existing Hook Studio user + 2 Thai creators new to AXIS.
- 30-minute session; think-aloud; no assistance after setup.
- Measure: completion, time-to-first-artifact, errors, trust (1–5), verbatim quotes.
- Evidence: notes + screen recording (consent), stored in `bus/evidence/pilot-content-companion/`.
- No personal data in evidence; use initials/IDs.

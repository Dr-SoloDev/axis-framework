# CCP-01 — User Scenarios & Acceptance Criteria

> Content Head owns these scenarios. QA uses them for evidence. All scenarios are **no-publish**: the gate is read-only.

## Scenario 1 — First governed script

**Goal:** A creator creates a script in Hook Studio and saves it as a Content Vault artifact.

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open Hook Studio, open Content panel | Shows disconnected state |
| 2 | Connect | `content_department_info` succeeds; status = connected |
| 3 | Create a new script (title, core message, 30–60 s) | `create_video_script` returns filename + version; campaign id = `hs-<id>` |
| 4 | Edit Hook/Story/Offer sections | Editor works; no save yet |
| 5 | Save to Content | `save_human_edited_artifact` creates a new version; UI shows version and filename |
| 6 | Open gate panel | `review_publish_gate` shows blockers/status; **no publish button** |
| 7 | Create/track task | `task_create` returns task id; status visible |

**Acceptance:** artifact exists in Content Vault; local draft not presented as approved; 0 publish actions; task linked to artifact filename.

## Scenario 2 — Visual prompt pack

**Goal:** Generate a visual prompt artifact for each script section.

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open a saved script | Shows campaign id + version |
| 2 | For 3 sections, click "Create visual prompt" | 3 `design_visual_prompt` calls; each returns a prompt artifact |
| 3 | View prompt list | Shows section label + prompt; no image generation |
| 4 | Edit a prompt text | Local edit only until saved; save explicitly |

**Acceptance:** 3 prompt artifacts; no provider spend; no image files; no publish.

## Scenario 3 — Recovery & no data loss

**Goal:** The companion handles a sidecar failure without losing work.

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Edit a script, keep it unsaved | Draft marked dirty |
| 2 | Kill/stop the Python sidecar | UI shows "disconnected"; draft remains |
| 3 | Try to save | Clear error; no silent failure; draft preserved |
| 4 | Restart sidecar, click retry | Reconnect; re-read artifact/version |
| 5 | Save again | New version created once; no duplicate versions |
| 6 | Restart Hook Studio | Reconnect; show latest version from Content Vault |

**Acceptance:** no data loss; no duplicate save; clear error + retry; latest version correct.

## Scenario 4 — Gate blocker comprehension (read-only)

**Goal:** The user understands why publishing is blocked.

| Step | Action | Expected |
|:--:|:--|:--|
| 1 | Open gate panel for a campaign with missing rights | Shows blocker list with human-readable labels |
| 2 | Click "What do I do?" | Shows next action (open approval/rights flow — outside pilot) |
| 3 | Confirm no publish button exists | Only read-only status; no approval action |

**Acceptance:** blockers readable; no approval/publish action; user can explain the next step.

---

## User-test protocol

- 3 users: 1 existing Hook Studio user + 2 Thai creators new to AXIS.
- 30-minute session; think-aloud; no assistance after setup.
- Measure: completion, time-to-first-artifact, errors, trust (1–5), verbatim quotes.
- Evidence: notes + screen recording (consent), stored in `bus/evidence/pilot-content-companion/`.
- No personal data in evidence; use initials/IDs.

# CCP-01 — Student 1-Page Integration Spec (Template)

> Fill this in and submit at **G0 (2026-12-05)**. Keep it to one page; attach screenshots/diagrams only if needed. Do not write code before G0 is signed.

## 1. Persona & job

- Who is the user? (creator / content operator)
- What job are they doing in one sentence?
- What does success look like for them?

## 2. User journey (max 3 screens)

| Step | Screen | User action | System response |
|:--:|:--|:--|:--|
| 1 | Connection / status | Connect to Content MCP | Show connected + department info |
| 2 | Script workspace | Create / edit / save script | Create artifact, save version, show filename/version |
| 3 | Review | View gate status + task | Show blockers, task status; no publish |

## 3. Screen & state list

| Screen | Empty | Loading | Error | Success |
|:--|:--|:--|:--|:--|
| Connection | | | | |
| Script editor | | | | |
| Gate panel | | | | |

## 4. MCP calls

| UI action | Tool | Input | Output shown to user | Error shown |
|:--|:--|:--|:--|:--|
| Connect | `content_department_info` | — | department/status | setup hint |
| Create script | `create_video_script` | title, core_message, duration, campaign_id | filename, version | tool error |
| Save edit | `save_human_edited_artifact` | campaign_id, source_filename, edited_content, edit_note | new version | tool error |
| Visual prompts | `design_visual_prompt` | theme, platform, aspect_ratio, campaign_id | prompt artifact | tool error |
| Gate | `review_publish_gate` | campaign_id | gate status/blockers | tool error |
| Task | `task_create` / `task_update_status` | brief / task_id, status, result_ref | task status | tool error |

## 5. Data mapping

| Hook Studio field | Content artifact field | Notes |
|:--|:--|:--|
| `script.id` | `campaign_id = hs-<id>` | stable, no spaces |
| `script.title` | `title` | |
| `script.target` | `duration_seconds` | convert target to seconds |
| `sections[]` | Markdown table | label/sec/text/visual |
| `section.visual` | `design_visual_prompt.theme` | one call per section |
| `contentScriptFilename` | `source_filename` for save | from create response |
| `contentVersion` | displayed version | from save response |
| `contentTaskId` | task id | from task_create |

**Source of truth:** Content Vault. Local data is draft/cache only. No dual-write.

## 6. Security & reliability

- MCP client in main process; **literal tool map**; one IPC channel per tool; no generic call.
- Preload surface = content channels only; remove `ai:*`, `local:*`, `backup:*`, `file:*`, `videos:drag` from the pilot build.
- Pilot build strips Metricool, post buttons, external upload links, and any approve/publish affordance.
- `hs://app` handler uses `path.relative` + `realpath`, rejects traversal/symlinks.
- No secrets in renderer/logs; no plaintext key fallback; no remote CDN/fonts; CSP hardened.
- Sidecar launch command fixed; error state + retry.
- No publish/approval/finance.
- P1 fixes acknowledged: import XSS, `hs://app` path traversal, Electron EOL risk.

## 6.1 Must reflect these engine truths

- `edit_note` is mandatory before save.
- `campaign_id` is hard-required as raw `hs-<id>`; no standalone artifact.
- Rebinding `source_filename` to the newest returned filename after every save; one head, no sibling fork.
- Version comes from the **last call response or gate response**; never a cached script version.
- Gate is expected to be `review_required` throughout the pilot; goal is comprehension, never clearing.
- Visual prompts are client-mapped to sections; no section id/script dependency; no gate-freshness promise.
- `review_publish_gate` is refreshed on demand; never polled.
- Saves must descend from `create_video_script`; no draft import as v1.
- Trust surface: `review_required`, raw `publish_action`, failed checks + `detail`, `approved_version` none, `published: false`, “Vault is of record”, filename copyable; no local approve toggle.

## 7. Test plan (minimum)

- 20 adapter cases: happy path, missing sidecar, timeout, tool error, blocked gate, duplicate save, restart/reconnect, invalid campaign id, empty script, long text.
- Each case has expected/actual/root cause/evidence.
- User test: 3 users, end-to-end, ≤10 min.

## 8. Out of scope (acknowledge)

- Money/invoice/client jobs; Metricool/social scheduling; stats; render/audio/image/voiceover; app-shell embed; multi-user/auth.

## 9. Plan & demo

| Week | Deliverable | Demo |
|:--:|:--|:--|
| 1–2 | MCP handshake + create/save script + visual prompts | live demo |
| 3–4 | Gate panel + task tracking + tests/CI | live demo |
| 5 | User test + fixes | evidence pack |

## 10. Open questions / risks

- Python sidecar on Windows?
- Structured script vs Markdown artifact?
- Campaign id collisions?
- Anything that could bypass the gate?

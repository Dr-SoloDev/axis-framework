# CCP-01 — Tool Allowlist & Integration Contract

> Authoritative for the pilot. Any tool not listed here is **denied**. Adding a tool requires CEO approval + an ADR-041 amendment.

## 1. Allowed Content MCP tools

| Tool | Purpose | Key inputs | Constraints |
|:--|:--|:--|:--|
| `content_department_info` | Handshake / capability check | — | Read-only; used on connect |
| `create_video_script` | Create the initial script artifact | `title`, `core_message`, `duration_seconds`, `campaign_id`, `source_references` | `campaign_id` = `hs-<script-id>`; `duration_seconds` 10–3600 |
| `save_human_edited_artifact` | Save the Hook Studio edited script as a new version | `campaign_id`, `source_filename`, `edited_content`, `edit_note` | Must use the `source_filename` returned by `create_video_script`; `edit_note` required |
| `design_visual_prompt` | Create a visual prompt artifact per script section | `theme`, `platform`, `aspect_ratio`, `campaign_id`, `source_references` | One call per section; no image generation |
| `review_publish_gate` | Display gate status/blockers | `campaign_id` or `filename` | **Read-only**; never approves or publishes |
| `task_create` | Create a Content task | `dept="content"`, `module="content-creator"`, `brief`, `task_type="content"` | Must use exactly these dept/module values |
| `task_get_status` | Read task state | `task_id` | Read-only |
| `task_update_status` | Update task state/result ref | `task_id`, `status`, `result_ref`, `error_detail` | `result_ref` = artifact filename; no publish status |

### Explicitly denied in the pilot

| Tool / feature | Reason |
|:--|:--|
| `record_human_approval` | Approval is a human/gated action; not in a read-only gate pilot |
| `confirm_media_rights`, `confirm_source_verification` | Rights/verification are separate governed flows |
| `generate_image`, `generate_voiceover`, `generate_voice_lipsync_prompt` | Provider spend and asset mutation out of scope |
| `design_audio_experience`, `sound_*` | Audio pipeline out of scope |
| `render_campaign_media_local`, `render_campaign_with_concat` | Render pipeline out of scope |
| `build_ffmpeg_job_manifest`, `build_ff_tracking_manifest`, `record_ffmpeg_job_result` | Render planning/execution out of scope |
| `ingest_client_generated_artifact` | Provenance flow out of scope |
| `remove_campaign_asset` | Destructive asset operation out of scope |
| `create_content_draft` | Not needed for the pilot; keeps surface minimal |
| Metricool / social scheduling | Bypasses the Content publish gate |
| Finance / invoice / client jobs | CFO / Sales scope, not Content |

## 2. IPC contract (Electron)

- MCP client runs in **main process** only.
- Renderer gets **one channel per allowed tool**; no generic `content:callTool`.
- Each handler validates its input schema (types, required fields, length limits).
- The renderer never receives the Python path, environment or raw MCP client object.
- IPC responses are JSON-serializable; errors return a stable `{ code, message, hint }` shape.
- Timeouts: 15 s handshake, 60 s normal tool calls (render excluded).
- No shell execution; spawn only the fixed command.

### Fixed sidecar command

| Platform | Command |
|:--|:--|
| Linux/macOS | `<repo>/.venv/bin/python3 -m axis_mcp.departments.content_mcp` |
| Windows | `<repo>\.venv\Scripts\python.exe -m axis_mcp.departments.content_mcp` |

- `cwd` = repo root; `PYTHONPATH=.`; no user-supplied command or args.
- If the sidecar is missing or fails to start: show a clear error and a runbook link; do not fall back silently.

## 3. Data mapping

| Hook Studio | Content MCP |
|:--|:--|
| `state.scripts[id]` | `campaign_id = hs-<id>` |
| title / target / platform | `create_video_script.title`, `platform`, `duration_seconds` |
| `core_message` | first section text / user-provided message (pilot) |
| `sections[]` | Markdown table in `edited_content` for `save_human_edited_artifact` |
| `sections[i].visual` + text | `design_visual_prompt.theme` per section |
| `contentScriptFilename` | returned `filename` from `create_video_script` |
| `contentVersion` | returned version from `save_human_edited_artifact` |
| `contentTaskId` | returned `task_id` from `task_create` |
| post URL / stats / earnings | **not mapped** — out of scope |

**Lifecycle:**

1. `create_video_script` → initial artifact (scaffold) → store `campaign_id`, `filename`.
2. User edits in Hook Studio → render structured script to Markdown.
3. `save_human_edited_artifact` → new versioned artifact → store version.
4. `design_visual_prompt` per section → prompt artifacts.
5. `review_publish_gate` → display `gate_passed` + blockers (no approval).
6. `task_create` / `task_update_status` → track the work with `result_ref` = artifact filename.

**Source of truth:** Content Vault. Hook Studio local data is a draft/cache and must never be presented as the approved artifact.

## 4. Error handling requirements

| Case | Expected UX |
|:--|:--|
| Sidecar missing | Clear setup message + runbook link |
| Handshake timeout | Retry button; no partial state |
| Tool error | Show stable error code + message; keep draft |
| Gate blocked | Show blockers; no publish button |
| Duplicate save | Warn and offer "save new version" or cancel |
| App restart | Reconnect; re-read artifact/version from Content Vault |

## 5. Security rules

- No publish/approval tool; gate is read-only.
- No secrets in renderer, logs or artifacts.
- No direct writes to `central_bus/content`; only MCP tools.
- No external network calls from the companion beyond the local sidecar.
- Electron P1 fixes (path traversal, import XSS) must be closed before G2.
- Electron EOL risk must be accepted in writing by CyberSec for the pilot, or upgraded before any external distribution.
- Dependency audit: no new high/critical runtime vulnerabilities.

## 6. Change control

- New tool = CEO approval + ADR-041 amendment + test case.
- Removal of a tool = CTO approval, recorded in the tracker.
- Any request to publish, approve, or move money = **rejected**; escalate to CEO.

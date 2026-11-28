# CCP-01 — Tool Allowlist & Integration Contract

> Authoritative for the pilot. Any tool not listed here is **denied**. Adding a tool requires CEO approval + an ADR-041 amendment.

## 1. Allowed Content MCP tools

| Tool | Purpose | Key inputs | Constraints |
|:--|:--|:--|:--|
| `content_department_info` | Handshake / capability check | — | Read-only; used on connect |
| `create_video_script` | Create the initial script artifact | `title`, `core_message`, `duration_seconds`, `campaign_id`, `source_references` | `campaign_id` = `hs-<script-id>`; `duration_seconds` 10–3600 |
| `save_human_edited_artifact` | Save the Hook Studio edited script as a new version | `campaign_id`, `source_filename`, `edited_content`, `edit_note` | Must use the **current head** `source_filename`; rebind after every save; `edit_note` required |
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

### 2.1 Pre-G0 security preconditions (Security review 2026-11-28)

- **Literal tool map** in main: `const TOOLS = { create_video_script, save_human_edited_artifact, ... }`; no string-keyed `callTool(name)`.
- **Preload surface = content channels only**; remove `ai:*`, `local:*`, `backup:*`, `file:*`, `videos:drag` and any generic bridge from the pilot build.
- **Protocol handler:** `hs://app` must use `path.relative(root, fs.realpathSync(file))`, reject `..`/absolute/outside-root, resolve symlinks; 403 otherwise.
- **Pilot build strips** Metricool, “ลงตอนนี้”/post buttons, external upload links, and any approve/publish affordance; M4=0 must be structural, not UX.
- **No plaintext key fallback**; if `safeStorage` is unavailable, hard-fail rather than write UTF-8.
- **No remote CDN/fonts** in the pilot build; CSP `default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; connect-src 'none'`.

## 3. Data mapping

| Hook Studio | Content MCP |
|:--|:--|
| `state.scripts[id]` | `campaign_id = hs-<id>` |
| title / target / platform | `create_video_script.title`, `platform`, `duration_seconds` |
| `core_message` | first section text / user-provided message (pilot) |
| `sections[]` | Markdown table in `edited_content` for `save_human_edited_artifact` |
| `sections[i].visual` + text | `design_visual_prompt.theme` per section |
| `contentScriptFilename` | **current head** `source_filename` for the next save — rebind after every save |
| `contentVersion` | campaign version from the **last call response** or gate — never a cached script version |
| `editNote` | required `edit_note` on every save |
| `contentTaskId` | returned `task_id` from `task_create` |
| post URL / stats / earnings | **not mapped** — out of scope |

**Lifecycle:**

1. `create_video_script` → initial artifact (scaffold) → store raw `campaign_id = hs-<id>` and `filename`; version is campaign version.
2. User edits in Hook Studio → render structured script to Markdown; **ask for `edit_note`**.
3. `save_human_edited_artifact` with the **current head** `source_filename` → new versioned artifact → **rebind `source_filename` to the newest returned filename**.
4. `design_visual_prompt` per section → prompt artifacts; each call bumps the campaign version; mapping is client-only.
5. `review_publish_gate` → display `review_required` + failed checks **read-only**; do not poll; expect a report artifact per call.
6. `task_create` / `task_update_status` → track the work with `result_ref` = latest artifact filename; statuses limited to pending/running/completed/failed/cancelled.

**Source of truth:** Content Vault. Hook Studio local data is a draft/cache and must never be presented as the approved artifact.

## 4. Error handling requirements

| Case | Expected UX |
|:--|:--|
| Sidecar missing | Clear setup message + runbook link |
| Handshake timeout | Retry button; no partial state |
| Tool error | Show stable error code + message; keep draft |
| Gate blocked | Expected `review_required` in pilot; show failed checks + `detail`; no publish button |
| Missing campaign | Map to “campaign not found”; do not silently fall through |
| Stale version | Show gate/last-response version; never a cached script version |
| Source filename mismatch | Rebind to newest head; do not fork a sibling edit |
| Duplicate save | Warn and offer “save new version” or cancel; assert storage-level policy |
| App restart | Reconnect; re-read artifact/version from Content Vault |

## 5. Security rules

- No publish/approval tool; gate is read-only and expected to return `review_required` throughout the pilot.
- No local approve/publish toggle; no Metricool/post buttons in the pilot build.
- Literal tool map in main; no string-keyed `callTool`.
- No secrets in renderer, logs or artifacts; no plaintext key fallback.
- No direct writes to `central_bus/content`; only MCP tools.
- No external network calls from the companion beyond the local sidecar; no remote CDN/fonts.
- `hs://app` handler uses `path.relative` + `realpath` and rejects traversal/symlinks.
- Electron P1 fixes (import XSS, traversal) must be closed before G2.
- Electron EOL risk must be accepted in writing by CyberSec for the pilot, or upgraded before any external distribution (expires 2027-01-02).
- Dependency audit: no new high/critical runtime vulnerabilities.

## 6. Change control

- New tool = CEO approval + ADR-041 amendment + test case.
- Removal of a tool = CTO approval, recorded in the tracker.
- Any request to publish, approve, or move money = **rejected**; escalate to CEO.

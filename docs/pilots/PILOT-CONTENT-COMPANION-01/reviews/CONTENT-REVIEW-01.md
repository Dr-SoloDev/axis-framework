# CCP-01 — Content Review 01

**From:** Sek, Head of Content & Creative Production · **To:** CEO · **Date:** 2026-11-28
**Reviewed:** Charter, USER-SCENARIOS, TOOL-ALLOWLIST, Content MCP tool/service
**Verdict:** **NEEDS WORK** — fixable in docs + client mapping; no engine change required.

## Corrections to the scenarios

1. **Version is campaign-level.** Every artifact write bumps the campaign version and clears `review` + `approved_version`. A “script version” shown after prompts is stale. Rule: version is authoritative only in the last call response / gate response.
2. **`save_human_edited_artifact` does not require the head filename.** It requires an existing `source_filename`; saving from the original after a prior save forks a sibling edit. Client must rebind `source_filename` to the newest returned filename after every save.
3. **The gate can never pass in this pilot by design.** `video_script` fails the audio-cue check, and `confirm_media_rights` / `confirm_source_verification` are denied. Expected status is always `review_required`. Scenario 4 is comprehension, not clearing.
4. **`edit_note` is mandatory** — Scenario 1 failed to ask for it.
5. **`campaign_id` must be hard-required** raw `hs-<id>`; omitting it creates a standalone artifact and later saves fail “campaign not found”.
6. **Visual prompts have no section id/script dependency** — mapping is client-only and may drift; accept as known limitation.
7. **Hook/Story/Offer ≠ engine 4-beat** (Hook/Context/Example/Close) — name canonical shape; render compatibility is Phase 2.
8. **Provenance is only safe if every save descends from `create_video_script`.** Do not import a draft as v1; `ingest_client_generated_artifact` is denied.
9. **`review_publish_gate` writes a report artifact per call** — refresh on demand, never poll; map missing campaign to “campaign not found”.

## Trust surface (must be visible)

Gate status verbatim, raw `publish_action`, version reviewed, every failed check with `detail`, `approved_version` = none, `published: false`, “draft/cache — Vault is of record”, current filename copyable. No local approve toggle; task statuses constrained to pending/running/completed/failed/cancelled.

## Acceptance

- **G1:** artifact in Vault with `hs-` campaign + version + `edit_note`; 3 distinct prompts; 0 publish.
- **G2:** save→save yields exactly one head; stale-version display impossible; gate panel matches a direct `review_publish_gate` call byte-for-byte on status/checks/version; sidecar-kill loses no draft; 0 audit rows of approval/publish tools.

## Scope creep rejected

Calendar/scheduling, stats/earnings, post URLs, finance/invoices, Metricool, “auto-fill from analytics”, any “approve” affordance. A publish-adjacent button makes M4=0 unprovable.

## Resolution

Scenarios and tool allowlist updated on 2026-11-28 to reflect these corrections. Content signs G1/G2 against the revised scenarios.

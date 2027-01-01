# AXIS Outreach — zero-storage engineering note v0.1

**Date:** 2026-12-21 · **Status:** analysis only (no code/config/commit)
**Directive:** Owner — AXIS Outreach must store no personal data and avoid data storage entirely (zero-storage stateless assistive module). Clean-room: repo docs/code only; no Sellbird source read.

## 1. Storage surface to remove or disable

**Merged MVP-0 (#260, `origin/main` / current base):**
- `axis_mcp/outreach/store.py` (1,536 lines) — all JSON/JSONL loaders/validators, append helpers, event/approval/suppression/outbox/company/contact stores, paths/time/hash helpers. **Remove storage half; keep pure text/hash/ID helpers if useful.**
- `axis_mcp/outreach/tools.py` (14 tools: 7 read + 7 write) — imports/drafts/campaigns/approval requests/suppression/signal writes + all list/status/lead views reading stored files. **Replace entirely with compute-only tools.**
- `axis_mcp/outreach/server.py` — registers the 14 tools; rewrite tool list (no read/write/approval/import tools).
- `axis_mcp/outreach/gate.py` — pure rules (normalization, banned phrases, merge tags, links, opt-out, honesty, claims, deterministic output) are reusable; file loaders (`load_*`, `suppression_match` against file, `gate(draft_id)`, `check_approval`) are storage-bound. **Keep pure functions/policy lists; refactor gate to input-in/findings-out.**
- `axis_mcp/outreach/cli.py` — human approval CLI writes `approvals/`, events, evidence bundles, anchor signing. **Delete/disable.**
- `outreach/README.md` (445 lines) — storage data contract (files, schemas, approvals, events, suppression, Phase 2). **Replace with zero-storage contract (no data files/tools).**
- `axis_mcp/paths.py` `WORKSPACE_READMES["outreach"]` — seeds a workspace README/dir; remove or neutralize so no outreach dir is created.
- Tests: `tests/test_outreach_store.py`, `test_outreach_approval.py`, `test_outreach_gate.py`, `test_outreach_module.py` plus `tests/outreach_support.py` — rewrite around pure calls; remove storage/approval fixtures.
- Registry/config: `config/module-registry.json` entry `outreach` (`disabled`), `config/departments.json` `shared_services.mcps=["outreach"]`, `opencode.jsonc` `outreach` block (`disabled: true`), `tests/test_departments_map.py` shared-services guard, docs counts (`STATUS/README`) — keep module id `outreach` if rewritten, or remove all references if deleted; decision needed.

**PR #261 (`feat/axis-outreach-phase2`, commit 7993128, draft/parked):**
- Delete/never land: `anchor.py`, `anchor_cli.py`, `config.py`, `evidence.py`, `fetch.py`, `gates.py`, `mailbox.py`, `mailbox_live.py`, `send.py`, `triage.py`, `scripts/outreach_{approve,anchor,send,fetch,triage}.py`, `tests/test_outreach_{anchor,send,fetch,triage,mailbox,phase2_config}.py`, `sales/reply_intents.json` (unless pure enum used statelessly by input), Phase 2 sections in `outreach/README.md`.
- All of these persist approvals/anchors/sends/replies/triage/mailbox state or read/write credentials/network — direct conflict with directive. **Recommend close PR #261 as superseded** (keep branch/commit as historical reference until zero-storage PR lands; mark closed, not merged).

**Stays for stateless checker (no personal data):**
- Pure text policy functions from `gate.py` (NFKC/ZWSP normalization, banned/brand phrases, merge tags, links ≤1, word/char caps, opt-out/honesty/claims warnings, deterministic reasons/version).
- Rule lists (repo docs/MIT content rules) + optional read-only non-PII config (`marketing/brand.json` voice.avoid) only if explicitly allowed; no contact/lead/email/body persistence.
- A small pure `pre_send_gate`/text-check core, reply classifier rules (input text → enum + injection rule ids), and advisory checklist/scoring functions (input → findings; no state).

## 2. Execution options

- **(a) New branch from `origin/main` (recommended), remove/rewrite in place:** strip MVP-0 storage module + Phase 2 never merge; rewrite `axis_mcp/outreach` as stateless tools, rewrite tests/docs/registry note, keep module `outreach` disabled in registry/opencode until reviewed. Effort: medium (mostly deletion + small pure core; ~1 module + tests/docs). Risk: low; no dormant PII/storage code to accidentally enable; must update docs counts/ADR (new ADR-046 supersedes ADR-044/045).
- **(b) Keep merged MVP-0 dormant + build separate stateless module:** effort low initially, risk high/medium (storage code stays in tree and can be enabled; two truths; tests/docs split; audit confusion). Not recommended for a privacy directive.
- **PR #261:** close as superseded (do not merge). Keep branch archived for reference only.

## 3. Proof of zero-storage in tests

- Guard writes: monkeypatch `builtins.open` (`w/a/x`), `Path.open`, `Path.write_text/write_bytes`, `Path.mkdir/touch/unlink`, `os.open/write/create`, `tempfile`/sqlite to raise for all tool calls; snapshot repo + data/HOME before/after (no new files/dirs, no temp/log state).
- Guard network/LLM/clean-room: AST/reachability scan — no `socket/ssl/http/urllib/smtplib/imaplib/requests/httpx/aiohttp/openai/anthropic/subprocess/webbrowser` and no `sellbird` in MCP import graph; no provider calls.
- Guard logs: root logger handlers unchanged/empty, capture stdout/stderr + exceptions; assert subject/body/reply text never echoed/logged/tracebacked; generic error codes only.
- Purity/determinism: same input twice → identical output/order; no clock/random rules; bounded input size with `input_too_large` (no silent truncation); output excludes raw input echo.
- Tool surface: MCP list only compute-only allowlist (`module_info` + stateless check/classify/checklist tools); no append/import/approve/send/fetch/store/list-* storage tools; no `open`/write imports reachable from `server.py`/`tools.py`.
- DNC/approval truth: without storage, gate output must say `dnc_not_checked`/advisory only — never “passed/approved”.

## 4. Open technical questions (Owner/CEO/Architect)

1. May stateless tools read tracked non-PII policy config (`marketing/brand.json` `voice.avoid`, repo rule lists), or must inputs carry all constraints (strictly input-only)?
2. Gate contract/version: keep `outreach_pre_send_gate` name/signature (subject/body/optional flags → findings) and bump version (`2.0.0`), or new advisory names/version? How to version rule sets?
3. Tool naming/scope: keep `outreach_` prefix + module id `outreach`, or rename to `outreach_check`/advisory? Exact compute-only tool list (e.g. `check_draft`, `classify_reply`, `objection_prep`, `campaign_checklist`) — Sales memo v0.2 names to confirm.
4. Registry/opencode disposition: keep `outreach` disabled entry + `shared_services` layer note, or remove module/infra entries and update counts/tests? `WORKSPACE_READMES["outreach"]`/`.gitignore` exception remove?
5. `outreach/README.md`: replace with zero-storage contract note or delete the `outreach/` directory/contract entirely? What happens to `.gitignore` `outreach/*` exception?
6. DNC/suppression: no memory means no lookup; accept explicit `dnc_not_checked` advisory, or allow caller to pass suppression flag/read `sales/suppressions.json` (tracked legacy) read-only? (Recommend no read + explicit not-checked.)
7. Legacy disposition: follow-up revert PR for merged MVP-0 (#260) and close #261; ADR-044/045 statuses marked Superseded/Parked; docs/plans Phase-2 design/legal gates archived?
8. Audit/evidence expectation: dropping approvals/sends/triage evidence bundles is accepted; AXIS never approves/sends/receives; caller owns mail/CRM records (Owner ack needed).

# ADR-041 — Content Companion Pilot (Hook Studio as standalone Content MCP client)

| Field | Value |
|:--|:--|
| **Status** | Accepted — **pilot only** |
| **Date** | 2026-11-28 |
| **Deciders** | Owner, CEO |
| **Consulted** | CTO, Head of Content, Legal, CyberSec, QA |
| **Pilot ID** | `PILOT-CONTENT-COMPANION-01` (CCP-01) |
| **Charter** | `docs/pilots/PILOT-CONTENT-COMPANION-01/CHARTER.md` |

---

## Context

- The Content department has a mature MCP engine (`axis_mcp.departments.content_mcp`) that produces governed artifacts, visual prompts, audio, render output, publish-gate reviews and human approvals.
- AXIS does **not** yet have a dedicated Content workspace UI, and the app shell's Content end-to-end path is not implemented.
- The PRD requires a **standalone acceptance path**: a department MCP must be usable directly from an external compatible client without the CEO app.
- A student project, **Hook Studio**, provides a polished creator-facing UI (script editor, visual prompts, calendar, video library) but uses its own local data model, its own AI providers, and includes finance/sales/scheduling features outside the Content department's boundary.
- The student proposed developing it further as a Content department UI. A wholesale adoption would import scope, data-model and governance conflicts.

## Decision

Run a **six-week, bounded companion pilot**:

1. Hook Studio acts as a **standalone Content MCP client** (Electron main-process MCP client + fixed Python stdio sidecar).
2. The pilot covers **script creation/editing → artifact save → visual prompts → gate status → task tracking** only.
3. **Content Vault is the single source of truth**; Hook Studio local storage is draft/cache.
4. **Publish gate is read-only**; no `record_human_approval`, no publish, no Metricool scheduling in the pilot.
5. **No finance, invoice, client jobs, stats, render/audio/image generation** in Content scope.
6. Work happens on branch `pilot/content-companion`; **no merge to `main`** during the pilot.
7. The pilot is governed by the charter's gates G0–G3 and the tool allowlist; QA is the independent checker.

**This ADR does not approve:**
- embedding Hook Studio as the Content department's official UI;
- merging Hook Studio code into `main`;
- adopting Hook Studio's finance, sales or publishing features;
- bypassing the Content publish gate or human-approval flow.

Those require a separate decision after G3, with Legal and Owner sign-off.

## Consequences

**Positive**
- Tests the standalone department mode required by the PRD with a real user-facing client.
- Gives Content a usable UI surface sooner without waiting for the full app shell.
- Reuses strong creator UX and produces concrete integration evidence.
- Creates a clear tool/data contract that can later inform the in-app Content workspace.

**Negative / costs**
- Python sidecar packaging and cross-platform launch complexity.
- Structured script data does not map 1:1 to the current Markdown artifact model; Phase 2 needs a structured schema or adapter.
- Security and legal work are prerequisites, not afterthoughts.
- Two clients (companion + app) must not diverge on artifact semantics.

**Neutral**
- The pilot may end as a standalone companion rather than an embedded UI; that is a valid outcome.

## Alternatives considered

| Alternative | Why not now |
|:--|:--|
| **Embed Hook Studio as the Content department UI** | Data-layer and design-system rewrite; imports finance/sales/publishing scope; high risk to MVP |
| **Build a new Content workspace from scratch** | Slower; loses the student's UX work; no standalone-client proof |
| **Keep Hook Studio as a separate creator product only** | Does not prove the standalone Content MCP path or produce an AXIS Content surface |
| **Iframe / micro-frontend embed** | CSP, state duplication and security isolation problems; not a real integration |
| **Reject the proposal** | Misses a useful standalone-client experiment and the student's contribution |

## Follow-up

- 2026-11-28: Legal **GO WITH CONDITIONS**, Security **G0 conditional / G2 NO-GO as-is**, QA and Content **NEEDS WORK**; templates and scenarios revised. See `docs/pilots/PILOT-CONTENT-COMPANION-01/reviews/`.
- G0: charter, tool allowlist, legal/security pre-check, student spec, user scenarios, QA template, CLA/redaction.
- G2: P1 security fixes, assert-based tests, CI, gate panel.
- G3: decision memo — embed (Option B), keep companion (Option A), or stop.
- Any expansion of tool allowlist requires CEO approval and an ADR amendment.

## References

- `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md` — standalone mode and MVP scope.
- `docs/plans/MCP-DEPARTMENT-SERVERS-CONTENT-PILOT.md` — Content MCP pilot history.
- `docs/pilots/PILOT-CONTENT-COMPANION-01/CHARTER.md` — pilot charter.
- `axis_mcp/departments/content_mcp.py` — tool surface.

# PILOT-CONTENT-COMPANION-01 (CCP-01) — Pilot Charter

| Field | Value |
|:--|:--|
| **Pilot ID** | `PILOT-CONTENT-COMPANION-01` (CCP-01) |
| **Status** | **Approved — G0 preparation** (no code before G0). Docs review: **conditional GO**; hard blockers open. |
| **Owner approval** | 2026-11-28 |
| **Sponsor** | CEO (เทอโบ) |
| **Pilot leads** | CTO (technical) + Head of Content (product) |
| **Contributor** | Student / external contributor — name, contact, availability **TBD** |
| **Start** | 2026-12-01 |
| **Gates** | G0 2026-12-05 · G1 2026-12-19 · G2 2027-01-02 · G3 2027-01-09 |
| **Branch** | `pilot/content-companion` — no merge to `main` during pilot |
| **Evidence** | `bus/evidence/pilot-content-companion/` (local-only) — index: [EVIDENCE.md](EVIDENCE.md) |

> **Reviews (2026-11-28):** Legal **GO WITH CONDITIONS** · Security **G0 conditional / G2 NO-GO as-is** · QA **NEEDS WORK (revised)** · Content **NEEDS WORK (revised)**. See [reviews/](reviews/). No code before the G0 conditions clear.

---

## 1. Purpose

Prove that **Hook Studio** can act as a **standalone Content MCP client** for the AXIS Content department — creating, editing and saving governed script artifacts, generating visual prompts, displaying publish-gate status and tracking a Content task — **without** the SoloCorp App and **without** any publish action.

The pilot answers one question:

> “Can a creator-facing client use the Content department engine directly, while the Content Vault remains the single source of truth and the publish gate cannot be bypassed?”

---

## 2. Why this matters now

- AXIS has a capable **Content MCP** (`axis_mcp.departments.content_mcp`) but **no dedicated Content workspace UI** and **no first-party standalone Content client**.
- The PRD MVP requires a **standalone acceptance path** (Must-Have 9): Content MCP must be usable directly from an external compatible client.
- Hook Studio has strong creator UX (script editor, calendar, visual prompts) and can fill that gap faster than building a new UI from zero.
- The proposal is **not** to adopt Hook Studio wholesale as the Content department UI. It is a **bounded companion pilot**.

---

## 3. Hypothesis & success metrics

**Hypothesis:** A user can open Hook Studio, connect to Content MCP, produce a governed script artifact + visual prompts, see gate blockers and track a Content task in **≤10 minutes**, with **zero publish actions** and **one source of truth**.

| # | Metric | Target | Evidence |
|:--:|:--|:--|:--|
| M1 | Users completing the end-to-end flow | 3/3, unaided | user-test notes |
| M2 | Time to first governed script artifact | ≤10 min | screen recording / timestamps |
| M3 | Artifacts in Content Vault with campaign id + version | 100% of test runs | artifact manifests |
| M4 | Publish actions from the companion | **0** | audit/log review |
| M5 | P1 security findings open | **0** at G2 | security checklist |
| M6 | Dual-write / source-of-truth violations | **0** | data audit |
| M7 | Adapter cases with assertions | ≥20 (target 35), CI green | QA evidence |
| M8 | Gate panel parity | status/checks/version match a direct `review_publish_gate` call byte-for-byte | QA evidence |
| M9 | Save→save integrity | exactly one head; no sibling fork | QA evidence |

---

## 4. Scope

| ✅ In scope | ❌ Out of scope |
|:--|:--|
| Connection status, error and reconnect UX | Money, invoices, client jobs |
| `content_department_info` | Metricool / social scheduling |
| `create_video_script` | `record_human_approval` / publish |
| `save_human_edited_artifact` | Stats / analytics |
| `design_visual_prompt` per section | Render / audio / voiceover / image generation |
| `review_publish_gate` — **read-only** | Asset library (Phase 2) |
| `task_create` / `task_get_status` / `task_update_status` | Embedding into `solocorp_app` |
| Runbook, tests, CI, security fixes | Multi-user / auth / billing |

**Scope change rule:** CEO approval required. Any request touching publish, approval or finance is **rejected automatically**.

---

## 5. Architecture & data contract

```text
Hook Studio (Electron)
  ├── main process: MCP client (Node SDK)
  │     └── stdio → .venv/bin/python3 -m axis_mcp.departments.content_mcp
  │           └── Content Vault (central_bus/content) = source of truth
  └── renderer: narrow IPC allowlist only (one channel per tool)
```

**Non-negotiable decisions:**

1. MCP client lives in the **main process**, never the renderer.
2. Renderer gets **one IPC channel per allowed tool** — no generic `callTool`.
3. Sidecar command is fixed; no user-supplied command, no shell.
4. `campaign_id` is **hard-required** as raw `hs-<script-id>`; store `filename`, campaign version, `task_id`.
5. Hook Studio local storage is **draft/cache**; Content Vault is **of record**.
6. `review_publish_gate` is **read-only**. No approval or publish in the pilot; expected status is `review_required` throughout.
7. Scripts are saved as Markdown via `save_human_edited_artifact`; structured script JSON stays local until Phase 2.
8. Tool allowlist is authoritative: see [TOOL-ALLOWLIST.md](TOOL-ALLOWLIST.md).
9. **Rebind `source_filename`** to the newest returned filename after every save; one head, no sibling fork.
10. **Version is campaign-level**; display it from the last call response or gate, never a cached script version.
11. **`edit_note` is mandatory** on every save.
12. **Visual prompts are client-mapped** to sections; no section id/script dependency; no gate-freshness promise.
13. **No polling** of the gate; refresh on demand (each call writes a report artifact).
14. **Provenance descent:** every save must descend from `create_video_script`; no draft import as v1.

---

## 6. RACI

| Workstream | Responsible | Accountable | Consulted | Informed |
|:--|:--|:--|:--|:--|
| Charter / scope | CEO | CEO | Content, CTO | Owner |
| MCP client + IPC | Student | CTO | Architect | CEO |
| Script / artifact mapping | Student | Head of Content | CTO | CEO |
| Gate / governance | Head of Content | Head of Content | Legal | CEO |
| Security review | CyberSec | CTO | Student | CEO |
| QA / evidence | QA | QA | CTO | CEO |
| Legal / CLA | Legal | Legal | Owner | CEO |
| User testing | Head of Content | Head of Content | QA | CEO |
| Go / No-Go | CEO | CEO | Owner | All |

**Pilot leads:** CTO (technical delivery) + Head of Content (product acceptance).
**Maker ≠ checker:** student builds; QA independently verifies and signs evidence.

---

## 7. Gates & timeline

| Gate | Date | Deliverables | Exit criteria |
|:--|:--|:--|:--|
| **G0** | 2026-12-05 | Charter, ADR-041, tool allowlist, student 1-page spec, 3 user scenarios, QA template, legal/security pre-check, private branch | All docs present; CLA/redaction/notices started; security preconditions accepted; no code written |
| **G1** | 2026-12-19 | MCP handshake + `create_video_script` + `save_human_edited_artifact` + `design_visual_prompt` demo | Demo runs; artifacts in Vault; test table started; no finance |
| **G2** | 2027-01-02 | Gate status panel, task tracking, P1 security fixes, assert-based tests, CI, runbook | Gate parity; 0 publish; CI green; 0 P1; CyberSec sign-off |
| **G3** | 2027-01-09 | 3 user tests + decision memo | 3/3 users complete; evidence complete; embed/companion/stop decision |

**Buffer:** holiday period Dec 22 – Jan 2 is planned; a gate may slip only with CEO approval.

---

## 8. Guardrails

1. **No merge to `main`** during the pilot.
2. **No publish or approval** — gate is read-only and expected to return `review_required` throughout the pilot; no local approve toggle.
3. **No finance / invoice / client jobs** in Content scope.
4. **No direct filesystem writes** to `central_bus/content`; MCP tools only.
5. **No secrets in renderer**; keys stay in main/safeStorage; no plaintext fallback.
6. **No telemetry**; no external network beyond the local MCP sidecar; no remote CDN/fonts.
7. **No generic MCP call**; literal tool map + allowlisted IPC only.
8. **Pilot build strips** Metricool, post buttons, external upload links, and `ai:*`/`local:*`/`backup:*`/`file:*` channels; content-only preload.
9. **CLA is a licence grant, not assignment**, with confidentiality in force; public repo redacted/private before fork.
10. **Maker ≠ checker**; QA signs evidence; CyberSec and Legal veto.
11. **One head:** rebind `source_filename` to the newest returned filename after every save; version comes from the last response/gate.
12. **No student public repo as source**; work in a private fork/branch.

---

## 9. Top risks

| Risk | Likelihood | Impact | Mitigation |
|:--|:--:|:--:|:--|
| Python sidecar / Windows path failure | High | High | Fixed launch command + runbook; fallback app bridge later |
| Data-model mismatch (structured vs Markdown) | High | High | Mapping spec; Phase 2 structured artifact; version/source-filename rules |
| Scope creep (finance/scheduling) | High | High | Charter non-goals; CEO change control |
| Publish bypass | Medium | Critical | Remove Metricool/post/approve; literal tool map; security veto |
| Import XSS / `hs://app` traversal | High | High | ID/URL/thumb allowlist; escaping; relative+realpath; P1 fixes before G2 |
| No inbound licence / public personal data | High | High | CLA before code; redaction record; repo private |
| Gate semantics misunderstood | High | Medium | Gate always `review_required` in pilot; parity test; trust surface |

Full register: [TRACKER.md](TRACKER.md).

---

## 10. Decision rights & change control

| Decision | Owner |
|:--|:--|
| Scope change | CEO |
| Architecture / MCP client design | CTO |
| Artifact semantics / gate behavior | Head of Content |
| Security veto | CyberSec |
| Legal / IP veto | Legal |
| Go/No-Go at G3 | CEO |
| Merge / embed / acquire IP | Owner + Legal |

---

## 11. Evidence & reporting

- **Tracker:** [TRACKER.md](TRACKER.md)
- **Evidence:** `bus/evidence/pilot-content-companion/` (local-only; G0–G3 subfolders once created) — index and rules: [EVIDENCE.md](EVIDENCE.md)
- **Weekly dashboard (5 lines):** status / done / next / blockers / next gate — every Friday to CEO
- **Gate memo:** written, with links to evidence, signed by gate owner
- **No cherry-picking:** failures are recorded with root cause

---

## 12. Exit criteria & decision options

**Pilot passes when all are true:**
- 3/3 users complete the flow without assistance
- Artifacts are in the Content Vault with campaign id + version
- 0 publish actions, 0 dual-write, 0 P1 security findings
- ≥20 adapter cases with assertions; CI green
- Legal + Security signed

**Decision at G3:**

| Outcome | Next |
|:--|:--|
| Pass + embed is worth it | **Option B** — Content workspace in `solocorp_app` |
| Pass + embed is too costly | **Option A** — keep as Companion product |
| Fail | **Stop** — keep as portfolio/reference; no merge |

---

## 13. G0 readiness

See [G0-CHECKLIST.md](G0-CHECKLIST.md). **No implementation code may be written before G0 is signed.**

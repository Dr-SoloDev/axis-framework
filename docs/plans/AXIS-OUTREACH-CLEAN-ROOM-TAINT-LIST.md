# AXIS OUTREACH — Clean-Room Taint / Exclusion List

> **Authority:** CEO/Owner approved publishing this clean-room taint/exclusion list for AXIS Outreach (2026-12-20)
> **Status:** ✅ **CEO-approved for publication** — docs only · ไม่ commit (commit เป็นงาน Orchestrator/เจ้าของงาน) · effective once announced/merged
> **Maintainer:** Legal — ตุลย์ (Head of Legal, Compliance & Governance) · **Final removal/changes:** Owner/CEO only
> **Scope:** AXIS Outreach implementation & design (MVP-0, Phase 2 send/receive, tests, prompts, schemas, UI/CLI copy). Not a legal opinion; clean-room process required because Sellbird is AGPL-3.0-only and this repo is MIT.
> **Parents:** `docs/plans/AXIS-OUTREACH-CLEAN-ROOM-AND-COMPLIANCE-v0.1.md` §1.2–§1.3, R1 · `decisions/ADR-044-axis-outreach-module-architecture.md` D6 · `docs/plans/AXIS-OUTREACH-PHASE2-DESIGN-v0.1.md` G4 / OQ-8 · `docs/prds/PRD-AXIS-OUTREACH-v0.1.md` FR-61

---

## 1. What "tainted" means here

**Tainted = walled off from implementation and design of AXIS Outreach code.**

| ✅ Allowed for tainted roles | ❌ Prohibited for tainted roles |
|:--|:--|
| License facts, AGPL boundary review (Legal), high-level advisory | Write/edit AXIS Outreach code, tests, prompts, templates or UI/CLI copy |
| Recorded **observed behaviour** of Sellbird as a black box (tool name, visible result, date) | Design algorithms, data schemas, field names, gate rules, taxonomies, score weights |
| Phase-0 documents as advisory input, reviewed by a non-tainted implementer/checker | Act as Lead, implementer, or checker for AXIS Outreach; sign a clean-room sign-off |

- **Taint is sticky.** A new session, new worktree, or newer model does **not** clear it. It is evaluated per **agent handle** and per **session**: if either read a taint source (§2), it is walled.
- **Uncertain = tainted** until Legal confirms after checking session history.
- **No self-clear.** Only Owner/Legal can amend this list; corrections/appeals go to Legal (§6).

---

## 2. Taint sources

Direct access to any of the following makes the session/agent tainted for AXIS Outreach implementation/design:

1. **Sellbird source** — clone `ethanplusai/sellbird` @ `6b118c6`, `~/.opencode/sellbird/**` (incl. `.venv` / `site-packages`), prompts, skills, test fixtures, banned-phrase lists, or verbatim UI copy.
2. **Internal Sellbird-derived notes** — `docs/plans/SELLBIRD-ANALYSIS-v0.1.md`, `docs/plans/SELLBIRD-THAI-EXTENSION-v0.1.md`.
3. **AGPL extension package** — `integrations/sellbird-thai/**` (source, README, tests) and its test file `tests/test_sellbird_thai_extension.py`.

### 2.1 Git history — commits touching the taint files

Checked 2026-12-20 with `git log --format='%h|%ad|%an|%s' --date=short --` over `docs/plans/SELLBIRD-ANALYSIS-v0.1.md`, `docs/plans/SELLBIRD-THAI-EXTENSION-v0.1.md`, `integrations/sellbird-thai/**`, `tests/test_sellbird_thai_extension.py`. Author **name only** (email omitted; repo is public).

| Commit | Date | Author (name) | Subject | Taint path(s) |
|:--|:--:|:--|:--|:--|
| `1e642bb` | 2026-11-30 | Dr.SoloDev | docs(analysis): Sellbird — AGPL-3.0 (not MIT), and which patterns to borrow | `SELLBIRD-ANALYSIS-v0.1.md` |
| `231fbd9` | 2026-12-07 | Dr.SoloDev | docs(strategy): Sellbird deep analysis v0.1 (verified source, Sales/CMO fit, trial) | `SELLBIRD-ANALYSIS-v0.1.md` |
| `07c993e` | 2026-12-07 | Dr.SoloDev | docs(ops): Sellbird MCP runbook (Phase 2, global config) | `SELLBIRD-ANALYSIS-v0.1.md` |
| `ffdcf0f` | 2026-12-07 | Dr.SoloDev | feat(integrations): Thai extension for Sellbird (AGPL, internal v0.1) | `SELLBIRD-ANALYSIS-v0.1.md`, `SELLBIRD-THAI-EXTENSION-v0.1.md`, `integrations/sellbird-thai/**`, `tests/test_sellbird_thai_extension.py` |
| `a3a8445` | 2026-12-07 | Dr.SoloDev | feat(integrations): Thai dashboard routes for the Sellbird extension | `SELLBIRD-THAI-EXTENSION-v0.1.md`, `integrations/sellbird-thai/**`, `tests/test_sellbird_thai_extension.py` |

> **Attribution note:** all five commits use the Owner's git identity (`Dr.SoloDev`); the original commits carry **no agent co-author/sign-off trailers**. Agent/session attribution below comes from internal OpenCode session logs (quoted by session prefix only, no message contents or secrets).

---

## 3. Wall-off list — tainted handles/roles (exclusion)

| Role / handle | Taint evidence (session prefix · date · access) | Allowed |
|:--|:--|:--|
| **Owner — `Dr.SoloDev`** | Git author of `1e642bb`, `231fbd9`, `07c993e`, `ffdcf0f`, `a3a8445`; requested/approved the Sellbird analysis and extension | L5 decisions & advisory only — **not** implementation/design |
| **CEO (เทอโบ) — `axis-ceo`** | `ses_ddf520329…` (2026-12-07, "AXIS อัปเดท App"): wrote `SELLBIRD-ANALYSIS-v0.1`, `SELLBIRD-THAI-EXTENSION-v0.1`, `axis_sellbird_thai/thai_rules.py` and extension wiring; ran Sellbird venv/tests. Also `ses_dae8a1a2…` (2026-12-08) references analysis/extension | Advisory / license / observed-behaviour only |
| **CEO coordination session (current)** | `ses_d6d009bb6…` (2026-12-20, "คำทักทาย"): during setup diagnostics ran Sellbird dashboard and **read Sellbird source** `~/.opencode/sellbird/sellbird/{dashboard,claude_runtime,brain,config,codex}.py` (17:42–18:15); also read the analysis/runbook. Spawned the Phase 0/1/2 subagents | Advisory / license / observed-behaviour only |
| **Product — `product-produck`** | `ses_d8fd9d36…` (2026-12-13): read `integrations/sellbird-thai/axis_sellbird_thai/{routes,thai_rules}.py` + extension doc/README + Sellbird skill. `ses_d6c94531…` (2026-12-20): read `SELLBIRD-ANALYSIS-v0.1.md` | Advisory only |
| **Legal — `legal-tulya`** | `ses_d6c9452e…` (2026-12-20): read `SELLBIRD-ANALYSIS-v0.1.md`, `SELLBIRD-THAI-EXTENSION-v0.1.md`, `integrations/sellbird-thai/README.md`, `SELLBIRD-MCP.md` | AGPL/license boundary review + advisory only (Legal memo §1.3) |
| **CMO — `cmo-mark`** | `ses_d6c9452d…` (2026-12-20): read `SELLBIRD-ANALYSIS-v0.1.md` and `SELLBIRD-THAI-EXTENSION-v0.1.md` | Advisory only |
| **Sales — `sales`** | `ses_d6c9452e…` (2026-12-20): read `SELLBIRD-ANALYSIS-v0.1.md` §3/§5–8 | Advisory only |
| **Architect — `architect-songsak`** | `ses_d6c9452e…` (2026-12-20): read `SELLBIRD-ANALYSIS-v0.1.md` (lines 1–60) and metadata greps | Advisory only |

**Consequences for existing docs:** Phase-0/Phase-2 documents authored by the handles above (PRD, ADR-044, Legal/requirements memos, Phase-2 design, this list) are **advisory inputs** only. Before code lands, a non-tainted implementer/checker must confirm the implementation contains no Sellbird-derived internal detail (schemas/field names/algorithms/regex/lists/prompts) and must record that review in evidence.

**Catch-all:** any session/agent not named here that read a §2 taint source is tainted on the same terms. Report suspected reads to Legal.

---

## 4. Cleared to implement — provisional (sign-off required)

> Placeholder list; only these handles have session-history evidence of **no Sellbird source/analysis access** on the AXIS Outreach work. Clearing is **not** effective until §5 sign-off is in the first PR description **and** the first commit trailer's author is the same handle, and Owner/Legal has confirmed.

| Handle / role | Scope cleared (provisional) | Session evidence | Status |
|:--|:--|:--|:--|
| `engineering-changful` (Engineering) | AXIS Outreach implementation (MVP-0 + Phase 2) from PRD/ADR/design/legal memos only | `ses_d6c8815d…` (2026-12-20): reads limited to PRD, ADR-044/045, Legal/Sales/CMO memos, Phase-2 design, tests; `sellbird` occurrences only in doc citations and explicit no-coupling verification commands; **no read** of `SELLBIRD-ANALYSIS-v0.1`, extension docs, `integrations/sellbird-thai/**`, or `~/.opencode/sellbird/**` | 🟡 PROVISIONAL — pending signed sign-off (§5) |
| `qa` (QA) | Independent verification (maker ≠ checker) of AXIS Outreach | `ses_d6c7cd4d…` (2026-12-20): `bus/evidence/2026-12/outreach-mvp0-qa/VERDICT.md` states "**did not open `~/.opencode/sellbird/` or `integrations/sellbird-thai/`**"; reads PRD/ADR/memos/tests | 🟡 PROVISIONAL — pending signed sign-off (§5) |
| ⬜ _other implementer/checker_ | — | — | **Empty — add only after Legal/Owner session-history check + signed sign-off** |

- **Lead / implementer / checker must all be non-tainted** (maker ≠ checker).
- A cleared handle who later reads a §2 source becomes tainted immediately — stop work and notify Legal.
- **Not cleared:** every handle in §3, any session without the trailer, and anyone who cannot truthfully sign §5.

---

## 5. Required Clean-Room Sign-off (text + source declaration)

### 5.1 Canonical block (Legal memo §1.2)

```
Clean-Room-Signoff: I have not read or copied Sellbird source code, prompts,
UI copy, or test fixtures for this work.
Clean-Room-Sources: <public URLs / "none (AXIS docs only)">
Clean-Room-At: <YYYY-MM-DD>
Clean-Room-By: <agent-id / person>
```

### 5.2 Phase-2 addendum (mandatory on every AXIS Outreach PR from 2026-12-20)

Because `SELLBIRD-ANALYSIS-v0.1.md`, `SELLBIRD-THAI-EXTENSION-v0.1.md` and `integrations/sellbird-thai/**` are themselves taint sources (§2), the signer must also add:

```
Clean-Room-No-Taint: I have not read the internal SELLBIRD-ANALYSIS-v0.1 /
SELLBIRD-THAI-EXTENSION-v0.1 notes, integrations/sellbird-thai/**, or any
Sellbird source/prompts/skills/fixtures, and will not use them for this work.
```

### 5.3 How to declare sources

- `Clean-Room-Sources:` lists **only** public URLs (e.g. public Sellbird README/licence facts) and the allowed AXIS docs read — e.g. `docs/prds/PRD-AXIS-OUTREACH-v0.1.md`, `decisions/ADR-044`, `decisions/ADR-045`, Phase-2 design, Legal/requirements memos, `outreach/README.md`. If none: `none (AXIS docs only)`.
- **Never** list a Sellbird clone path, `~/.opencode/sellbird/**`, extension files, prompts, or test fixtures as a source.
- **Where recorded:** (1) PR description; (2) **first commit trailer** by the same handle; (3) a copy under `bus/evidence/<date>/` (Maker ≠ Checker). No sign-off → merge blocked; no grandfathering.
- A tainted handle **must not sign** — report to Legal instead.

---

## 6. Review & upkeep

- **Maintainer:** Legal (ตุลย์); **removal/amendment:** Owner/CEO only after evidence; **v0.1 → v0.2** on any change.
- **Review trigger:** before the first AXIS Outreach implementation PR, and whenever a new session/agent is suspected of reading a taint source.
- **Owner/CEO actions:** confirm §3 exclusions and §4 cleared handles (or nominate replacements) before the first PR; direct tainted agents to advisory-only work.
- **Evidence:** this list itself is docs-only and not committed here; no emails, credentials, or session transcript content are included.

*Legal (ตุลย์) — clean-room taint/exclusion list · CEO/Owner approved publication 2026-12-20 · not legal advice*

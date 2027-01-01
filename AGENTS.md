# AXIS 2.4 — Agent Quickstart (Powered by SoloCorp OS Architecture)

SoloCorp OS is an **organizational OS for AI agents and a modular MCP product**. This repo *is* SoloCorp OS (GitHub `Dr-SoloDev/axis-framework`) — do not create product files for other projects (GINVA, client work) here; project isolation is `sop/SOP-08-project-isolation.md` + `decisions/ADR-048-project-isolation.md`. The current repo contains docs-as-code (`profiles/*/SOUL.md`, `rules/`, `sop/`), the Central Bus service, the legacy Core MCP, independent department MCP adapters, and the local-first app shell in `solocorp_app`. The approved product target is a local-first SoloCorp App with one CEO experience, a module registry, and a task queue. The app shell/home UI/registry/provider/app-level tracked task path are implemented; the real Content MCP path is verified with **one real vendor** (2026-12-04); independent app-shell certification and the external-user test (E1) are still pending. Product direction and MVP scope live in [`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`](docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md); current facts live in [`docs/STATUS.md`](docs/STATUS.md). Authoritative roster: `profiles/INDEX.md`. Auto-loaded behavior context: `opencode.jsonc` → `instructions` (`CLAUDE.md` + `rules/INDEX.md`).

## Start here

```
@rules/INDEX.md   ← 30-sec behavior map (6 files: receive, work, session, safety, env, certification)
```

## Rung 1 — current milestone (2026-12-02 →)

**เป้าหมาย:** คนที่ไม่ใช่ Owner ติดตั้งเอง ใส่ key เอง (เปิด Content Creator 1 คลิกก่อนงานแรก) สั่งงาน 1 งาน ได้ไฟล์จริง โดยเราไม่แตะเครื่องเขา

```bash
pipx install .                                      # จาก source (หรือ wheel จาก Releases)
solocorp                                            # → http://127.0.0.1:8766
solocorp draft --title "…" --topic "…" --audience "…"   # ไฟล์จริง + sha256
```

- ไม่มี wheel (`solocorp-*.whl`) เก็บใน repo — เป็น release artifact ติดตั้งจาก source หรือ Releases เท่านั้น (entrypoint: `solocorp_app.__main__:main`; draft parser อยู่ที่ `solocorp_app/cli.py`)

- `solocorp draft` is a real subcommand (base `--help` only shows the app server). It fails if `content-creator` is disabled in `config/module-registry.json` or provider is unconfigured.
- Provider config: `config/provider.json` (tracked choice: provider/model/base_url/api_key_ref) + `config/provider.credentials.json` (gitignored secret). Presets include OpenRouter/MAXPLUS; `base_url` is the API root — app appends `/chat/completions` (do not include `/chat/completions` or `/responses`).

| เอกสาร | ใช้ทำอะไร |
|:--|:--|
| [`docs/rung1/OUTSIDER-KIT.md`](docs/rung1/OUTSIDER-KIT.md) | ชุดส่งมอบให้ผู้ใช้ภายนอก (ไม่มีศัพท์เทคนิค) |
| [`docs/rung1/E1-OUTSIDER-CRITERIA.md`](docs/rung1/E1-OUTSIDER-CRITERIA.md) | เกณฑ์ตัดสิน "คนนอก" (D1–D6 · ชั้น A/B · unaided ≤1) |
| [`docs/rung1/OWNER-WALKTHROUGH.html`](docs/rung1/OWNER-WALKTHROUGH.html) | คู่มือ 12 checkpoints (เปิดในเบราว์เซอร์) |
| [`docs/rung1/FINDINGS-2026-12-04.md`](docs/rung1/FINDINGS-2026-12-04.md) | 13 findings จากการติดตั้งจริงของ Owner |

**สถานะ:** E2–E7 🟢 · **E1 🔴 (ยังไม่มีมนุษย์ภายนอกทดสอบ)** · Windows/macOS ผ่าน CI smoke ทุก push
**ข้อจำกัดที่ยังจริง:** vendor ที่ทดสอบ 1 ราย · gateway ที่มีแต่ `/responses` ใช้ไม่ได้ · evidence bundle ยัง unsigned

## Current Product Direction — Owner-approved (2026-11-01)

- **Source of truth:** `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`. Use it for product target, MVP scope, sequencing, and deferred work.
- **Target:** Local-first SoloCorp App. Its host manages enabled department MCP connections; one CEO agent receives human briefs, routes work, and tracks task state through the registry and Central Bus queue.
- **Runtime companion:** docs/plans/SOLOCORP-APP-LOCAL-RUNTIME-DESIGN-v0.1.md records reversible implementation defaults and the Phase 1 build order.
- **Standalone requirement:** A department MCP remains usable by itself through an external compatible client. It must not require the CEO MCP or SoloCorp App for department-scoped capability.
- **MVP:** Local single-user app, explicit model/provider configuration, module toggles and health state, and one Content Creator end-to-end task path. Hosted multi-user service, billing, all departments, and a full autonomous worker pool are later phases.
- **Current implementation:** The Content Creator MCP pilot, Central Bus, and ModuleHost lifecycle exist. The first-party SoloCorp App shell/home UI, module registry UI, provider settings, and app-level tracked task path are **implemented** in `solocorp_app`; real Content module E2E and independent app-shell certification are **not passed**. Do not describe the app as complete or the Content E2E as verified. See [`docs/STATUS.md`](docs/STATUS.md).
- **Release assurance:** Production audit findings remain visible for pre-release work. They do not replace the MVP roadmap; never describe a known limitation as a passed production guarantee.
- **Content Creator standalone strategy (2026-11-02):** ADR-030 accepts the open-core boundary (MCP adapter open / content engine closed); ADR-031 keeps Sound Designer as a Content Creator specialist and Earshot as an internal dependency. Release remains free-first behind a quality floor, with signal-triggered monetization and 3 weekly metrics reviewed after 90 days (first: 2027-02-02). Split executes at PRD Phase 3, not as parallel work. Full reference: [Content MCP strategy](docs/plans/CONTENT-MCP-STRATEGY-v1.0.md).

Default agent is `axis-ceo` (config `default_agent`); `ceo-turbo` remains available as a primary alias. Owner (Dr.solodev) decides L5 only.


## Hierarchy + escalation (do-not-break)

```
Owner — L5: vision / org / core product ONLY
└── CEO (เทอโบ) — L4: strategy, cross-dept, roadmap
    └── COO (กิจ) — L3 gatekeeper: daily ops, L1–L3
        └── Department Heads — L2 · Loop Runner — L1 (auto)
```

- **Heads never implement** — they delegate to specialists.
- **Specialists never talk cross-department directly** — via Central Bus only (Control = Head-to-Head status/goals/handoffs; Data = code/designs/reports through the Bus).
- If Owner sees L1–L3 work, COO failed.

## Session protocol

- Start: `/bootstrap` (runs `python scripts/session-bootstrap.py` via the `ceo-turbo` agent) — prints health, git state, last brain session, queue depth. The script itself works in any session; the `/bootstrap` command needs a working model for that agent.
- End: `/summary` (or `python scripts/session-summary.py --save`) — appends to `brain/session-log.md` (append-only; never rewrite history).
- Memory files are git-tracked: `brain/ceo-identity.md` (who), `brain/ceo-memory.json` (what), `brain/session-log.md` (history), `brain/learnt.md` (lessons).

## Cross-department workspaces (current manual client workflow)

- `/workspace [dept] [task]` (skill: `skills/@axis/cross-dept/dept-workspace/`) remains the manual OpenCode workflow for work that needs a separate agent session.
- In the SoloCorp App, the app-level tracked task path is implemented; full CEO conversational tool-calling across department MCPs remains a target, not fully implemented.
- Human + visiting-agent manual: `docs/OPENCODE-GUIDE.md` (one file, both audiences).

## Python prep (required before any python work)

```bash
source .venv/bin/activate && export PYTHONPATH=.
```

CI uses **Python 3.12** (the project `.venv` here is 3.12.3). Run repo MCP servers with the project `.venv` and their documented module command. `SOLOCORP_API_KEY` applies to scoped Core MCP / API operations that require it; do not make it a dependency of standalone department MCPs.

## Repo & CI (what an agent gets wrong)

- Default branch is **`main`**; CI triggers on push/PR to `main` (`.github/workflows/ci.yml`). Work lands on feature branches (e.g. `feat/registry-c2`).
- Commit style observed in history, not enforced: conventional commits with Thai descriptions (`feat(registry): …`, `fix(content): …`).
- Campaign artifacts are deliberately gitignored, not source: `campaign-*-manifest_*.json`, `*-publish-gate-*.md`, `*-approval-*.json`, `central_bus/content/local_media/`, `concat_renders/`. To commit an evidence file (precedent: approval records linked from README), `git add -f` with a reason.
- The repo can be dirty from earlier sessions/automation (`brain/*` auto-commits churn) — always `git status` + `git diff` before edits or commits; never clean or overwrite unrelated files.
- `.coverage.json` and `.coverage` are gitignored; every pytest run rewrites them.
- CI also runs a strict config lint (`python3 scripts/validate-opencode-config.py`) over `opencode.jsonc` skills/agents/permissions, and an app smoke on ubuntu/windows/macos (`scripts/rung1_smoke.py`). Broken config fails CI, not just runtime.

## Agent & model config (learned the hard way)

- Repo-local config is **`opencode.jsonc`** (not `opencode.json`): `default_agent: axis-ceo`, `instructions`, MCP servers, permissions, and `commands` that run a named agent (e.g. `/bootstrap` → `ceo-turbo`, `/workspace` → `orchestrator-wut`).
- Agent model assignments live in `.opencode/agents/*.md` frontmatter (`model:`), plus the global `~/.config/opencode/opencode.json` (`agents.{general,explore,build,plan,title}`). Editing the wrong layer silently does nothing.
- **Verify a model exists before assigning it:** `opencode models | grep <provider>/<model>`. A model that is not in the catalog makes every child session die with `Model access is disabled for …` (this is exactly what happened with `opencode/deepseek-v4.1-flash-free`, removed 2026-12-26 and tracked in `DEAD_MODELS` in `workers/llm_provider.py`). Subagents also accept a per-call `model` override.
- Subagent capabilities differ: `explore` and `plan` are read-only and have **no shell** (denied in `opencode.jsonc`) — they cannot run `git`, `pytest`, or `python`. Use `build`/`general` for shell work, or run it in the parent session. A subagent reporting "blocked, no shell tool" is correct behavior, not a failure.
- Project identity (ADR-048 / SOP-08 §2): repo root `.solocorp-project-id` = `solocorp` (source of truth); `SOLOCORP_PROJECT_ID` env must match it. `scripts/session-bootstrap.py::preflight_project_boundary()` fails closed on mismatch (missing file = advisory, default `solocorp`).

## Services (only when bus-dependent work needs them)

| Service | Command | Port |
|:--------|:--------|:----:|
| Central Bus (busd) | `uvicorn central_bus.main:app --host 127.0.0.1 --port 8099` | 8099 |
| govctl API | `python -m govctl_cli api start` | 8765 |
| Loop Runner | `python -m loop_runner.main` | cron 30m |

**MCP servers load their code once at startup.** An edit afterwards is invisible
to the running process — a tool can answer from code that no longer exists.
Before asserting the state of a running MCP (e.g. doc-sync or "verify status" work),
check `runtime.restart_required` in the `*_department_info()` response, or run
`scripts/restart-mcp.sh` (dry run by default, `--yes` to kill stale generations)
and the host respawns a fresh one on the next call.

## Test (CI's exact invocation — copy verbatim)

```bash
python -m pytest tests/ central_bus/tests/ --tb=short --cov-report=json:.coverage.json --no-header -q
python workers/auto_qa_gate.py --threshold=9 --project-id=auto-qa-pipeline --test-path="tests central_bus/tests"
```

- ⚠️ **Never run bare `pytest`** from root — profile-embedded tests abort collection and it misses `central_bus/tests/`. (`pytest.ini` defaults to `tests/` only, `-m "not live"`; CI overrides with both paths.)
- CI also gates: `python3 scripts/validate-locked-tests.py` (manifest ↔ `@pytest.mark.locked` ↔ collection), PR-only locked-test diff (`scripts/validate-locked-diff.py`, needs `test-change` label + manifest reason), and `python3 scripts/generate-specialist-manifest.py --check`. Don't change locked tests without the manifest/label flow.
- `tests/test_web_reader.py::TestLiveRead*` hits the live network and fails without it — pre-existing, unrelated to local changes. Don't "fix" or revert them.
- Coverage baseline is **9** (intentionally low, CI-ready) — do not "fix" by raising it without an ADR.
- Evidence artifacts go to `bus/evidence/` (see SOP-06).

## Deploy / config changes

Full flow lives in the `/deploy` command template in `opencode.jsonc` (validate profiles → QA gate → commit).

```bash
python3 scripts/validate-soul-profiles.py     # validate SOUL.md edits
python3 scripts/validate-opencode-config.py   # strict lint of opencode.jsonc (also in CI)
python3 scripts/deploy-qa-gate.py             # same gate as CI; --skip --reason "…" only when explicitly told
```

- `scripts/build-profiles.py` and `scripts/export-codex-agents.py` no longer exist (multi-client export is archived under `archive/multi-client/`) — do not look for them.

## Safety (hard stops)

- **Never commit `.env`** or `config/provider.credentials.json` (both gitignored). `config/provider.json` is the tracked, no-secret provider choice; credentials go only in env or the gitignored credentials file. Never paste real keys into tracked files/chat artifacts.
- Bus runtime files are local-only — never commit `*.db-shm`, `*.db-wal`, logs, or `bus.db` state.
- `rm -rf`, `sudo`, `chown` are denied; `docker`, `rm`, `chmod` ask first. Outside-repo writes allowed only under `~/.hermes/**`, `~/.claude/**`, `~/.opencode/**`, `~/.config/opencode/**`, `/tmp/**` — anything else asks.
- **Inspect `git status` + `git diff` before every commit.** No destructive git/db ops without explicit confirmation.
- Prefer scoped tests and targeted edits over repo-wide refactors.

## Certification ladder (why "done" needs a checker)

From `rules/06-certification.md` (incident: work reported complete with zero code changed — checkers now mandatory):

- Order: **D1** (1-page why/which-agent/scope) → **D2** (50–150-line agent that really calls tools, with run output + exit code) → **D3** (≥20-task eval table: expected vs actual + root cause, no cherry-picking) → **D4** (someone else reproduces via runbook). Never skip.
- **Maker ≠ checker** every gate; default status is **NOT PASSED** until evidence is attached. Reporting "done" without evidence is the worst failure; reporting "blocked" with evidence is valid work.
- Registry: `profiles/CERTIFICATION-REGISTRY.md` (CEO/checker updates only). Before dispatching execution work, verify the agent is D2+.

## Key paths

| Path | What |
|:-----|:-----|
| `rules/` | Behavior rules — read before acting |
| `sop/` | Standard Operating Procedures (SOP-01–08) |
| `profiles/` | Department identities (`SOUL.md`); roster in `profiles/INDEX.md` |
| `central_bus/` | FastAPI daemon (30+ modules): queue, routing, mirror |
| `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md` | Current product direction and MVP source of truth |
| `docs/STATUS.md` | Current implementation facts, inventory, certification snapshot |
| `solocorp_app/` | Local-first app shell: home, chat, modules, tasks, settings, live |
| `docs/design/` | Approved AXIS Home design spec, mockup, screenshots |
| `axis_mcp/` | Core MCP and independent department MCP adapters |
| `workers/agents/` | Agent workers (`BaseAgent.think()` in `base_agent.py`) |
| `.opencode/agents/` | Agent definitions + model assignments (`model:` frontmatter) |
| `decisions/` | ADRs — check before changing architecture |
| `bus/` | Queue, dispatch records, evidence, proposals |
| `docs/API-KEY-PROTECTION.md` | Secret-handling full guide |


# Triage — dependency PRs + pending task records (2026-12-06)

> Scope: the 8 open dependabot PRs and the 34 `pending` task records.
> Every decision has a reason; nothing was deleted.

## 1. Dependency PRs

One combined branch was tested instead of merging six PRs that touch the
same requirement files (`central_bus/requirements.txt`, `requirements-api.txt`).

| PR | Bump | Decision | Reason |
|:--|:--|:--|:--|
| #49 | `aiosqlite` → `>=0.22.1,<0.23` | ✅ applied here | same major line, CI was green |
| #105 | `tomli-w` → `>=1.2.0` | ✅ applied here | same major line, CI was green |
| #106 | `elevenlabs` → `>=2.80.0` | ✅ applied here | same major line, CI was green |
| #50 | `pydantic` → `>=2.14.4` (legal_vault) | ✅ applied here | same major line, CI was green |
| #104 | `actions/checkout` v4 → v7 | ✅ applied here | CI green on all 3 OS with it |
| #52 | `fastapi` 0.139 → 0.165 | 🅿 parked, PR closed | `central_bus/requirements.txt` pins `starlette==1.3.1` *for fastapi 0.139*; a fastapi jump needs a deliberate stack upgrade, not a drive-by bump |
| #51 | `mcp` 1.28 → 2.3 (root) | 🅿 parked, PR closed | CI fails (App smoke + Tests): the codebase is on the mcp 1.x API |
| #48 | `mcp` → `>=2.3` (legal_vault) | 🅿 parked, PR closed | same mcp 2.x migration; keep both on one version line |

**Follow-up (deliberate, not urgent):** a dependency-stack upgrade for
`fastapi` + `starlette` and `mcp` 2.x. Do it as one measured change with the
full suite, not as two independent bumps.

The individual PRs are closed with a comment pointing here; the applied bumps
land together in the triage PR, so dependabot will not re-open the merged ones.

## 2. Pending task records

`central_bus/content/tasks/` held **42 records: 34 `pending`, 8 `completed`**.
The 34 pending records were created 2026-11-02 … 2026-11-12 (qa 20,
content-creator 14) with test briefs ("QA test result: …", "secret brief
text", "test") and no worker ever picked them up.

Action: each was set to **`cancelled`** through `TaskTracker.update_status`
with `error.code = NEVER_PICKED_UP` and a hint to create a fresh brief.
The records are preserved (no file was deleted); the status now tells the
truth instead of claiming work is waiting.

Result: `34 cancelled · 8 completed · 0 pending`.

## 3. Not done in this pass

- Worktree sprawl (11 worktrees + 2 checkouts) — needs a prune policy, see
  the delegation 5W2H `Where` field.

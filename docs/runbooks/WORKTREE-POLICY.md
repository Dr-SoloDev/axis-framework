# Worktree & branch policy

> 11 worktrees + 2 checkouts of the same repo caused a real confusion
> ("which main is real?", "which busd key?"). This policy keeps that number
> small without deleting anyone's work.

## 1. Classes

| Worktree | Rule |
|:--|:--|
| the current session's worktree | never remove |
| `main` checked out somewhere | never remove |
| `brain/auto` (the brain loop's) | never remove |
| branch **not merged** into main | keep (work in progress) |
| branch merged **and dirty** (uncommitted changes) | keep until committed or discarded by its owner |
| branch merged, clean, no open session | candidate → remove with `git worktree remove <dir>` |
| detached HEAD, merged, clean | candidate → **ask the session owner first** |

A removed worktree can be recreated from its branch (`git worktree add`),
so removal is reversible as long as the branch still exists.

## 2. Audit (read-only)

```bash
git worktree list --porcelain
git fetch origin
for d in $(git worktree list --porcelain | awk '/^worktree /{print $2}'); do
  git -C "$d" status --porcelain | head -1 | sed "s|^|$d: |"
done
```

## 3. Routine cleanup (safe)

```bash
git worktree prune                      # drop entries whose directory is gone
git branch --merged origin/main         # list merged local branches
# delete merged branches that are not checked out anywhere (keep backup-*):
git branch --merged origin/main --format='%(refname:short)' \
  | grep -v '^backup' \
  | xargs -r git branch -d               # -d refuses unmerged/checked-out
```

`git branch -d` is the guard: it refuses anything not fully merged or checked
out in a worktree, so it cannot lose work.

## 4. Cadence

- After each merged wave: run §3.
- Monthly: review the worktree classes in §1 and remove candidates whose
  owner confirms.
- 2026-12-06: 105 merged branches deleted, worktrees left untouched.
- 2026-12-07: 3 detached, merged, clean worktrees with no process using them removed
  (11 → 8); unmerged/dirty worktrees kept.

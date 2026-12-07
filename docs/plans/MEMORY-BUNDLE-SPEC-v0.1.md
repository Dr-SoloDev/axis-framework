# Memory Bundle Spec v0.1 — portable organization memory

> **Authority:** [ADR-043](../decisions/ADR-043-open-core-moat-2026-12-07.md) D3 (portable by design, compounding by value) · [STRATEGY-MOAT v0.1](STRATEGY-MOAT-v0.1.md) gate G2
> **Implementation:** `axis_mcp/memory_bundle.py` · CLI `solocorp memory export|import` · `tests/test_memory_bundle.py`
> **Status:** v0.1 implemented; facts DB / workspace / media are explicitly out of scope.

---

## 1. What a bundle is

A directory that carries the org memory from one install to another with a
verified manifest:

```
memory-bundle/
  manifest.json
  brain/…                      # identity, CEO memory, session log, lessons
  decisions/…                  # ADRs
  central_bus/content/tasks/…  # task records (envelope, status, artifacts refs)
```

It is **data, not configuration**: no `config/`, no `provider.credentials.json`,
no `.env`, no code.

## 2. Manifest schema (schema_version 1)

```json
{
  "schema_version": 1,
  "kind": "solocorp-memory-bundle",
  "created_at": "2026-12-07T10:00:00+00:00",
  "roots": ["brain", "decisions", "central_bus/content/tasks"],
  "file_count": 3,
  "total_bytes": 1234,
  "files": [
    {"path": "brain/ceo-memory.json", "sha256": "…64 hex…", "bytes": 123}
  ],
  "excluded": {"excluded name: provider.credentials.json": 1},
  "notes": ["missing root (skipped): decisions"]
}
```

- `path` is POSIX, relative, and must not contain `..`, be absolute or be
  drive-qualified.
- `excluded` reports **counts only**, never names or content of secret files.
- `notes` reports missing roots instead of failing (an install without
  `decisions/` is valid).

## 3. Included roots and exclusions

| Included (under the memory base) | Excluded (hard) |
|:--|:--|
| `brain/**` | `provider.credentials.json`, `.env*`, `id_rsa*`, `id_ed25519*`, `id_ecdsa*` |
| `decisions/**` | `*.key`, `*.pem`, `*.p12`, `*.db`, `*.db-wal`, `*.db-shm`, `*.pyc` |
| `central_bus/content/tasks/**` | `family-vault/`, `private/`, `stories/` (privacy gate, `rules/07-privacy.md`) |
| | `__pycache__/`, `.git/`, `.pytest_cache/`, `.memory-import-backup/` |
| | symlinks (never followed), files > 5 MB, bundle > 200 MB |

Memory base resolution = `axis_mcp.paths.data_root()` (in a checkout: the repo
root; installed: `~/.local/share/solocorp` or `SOLOCORP_DATA_DIR`).
`--from` / `--into` override it.

## 4. Import contract

1. **Validate everything first** — kind, schema version, safe paths, every
   file exists, every sha256 matches. Any failure aborts before a write
   (exit 2).
2. **Dry run by default** — prints `new / changed / identical` counts.
3. **`--apply` backs up before writing** — each replaced file is copied to
   `<base>/.memory-import-backup/<stamp>/<path>`, then written atomically
   (temp + rename).
4. **Never deletes** — files in the target that the bundle does not contain
   are left untouched.
5. **No merge** — a file is replaced as a whole (identical files are skipped).

## 5. Threat model

| Risk | Control |
|:--|:--|
| Secret leak in an export | name/suffix exclusion + privacy dirs + test asserts the secret string is absent |
| Path traversal on import | `_safe_relative` rejects absolute/`..`/drive paths; target stays under the base |
| Tampered or corrupted bundle | sha256 verified for every file before any write |
| Silent data loss | backup of every replaced file; nothing deleted |
| Symlink escape | symlinks are skipped on export and never followed |

## 6. CLI

```bash
solocorp memory export --out /path/bundle            # memory base = data root
solocorp memory export --from . --out /tmp/bundle    # explicit base
solocorp memory import /tmp/bundle                   # dry run
solocorp memory import /tmp/bundle --apply           # write (backup first)
```

## 7. Out of scope (v0.1) and next steps

- **Facts store (SQLite)** and queue runtime state: needs a JSONL export path.
- **Workspace business data** (`finance/`, `sales/`, …): privacy-sensitive;
  a separate opt-in flag with the privacy gate.
- **Media artifacts**: large; reference them, do not carry them.
- **Merge semantics** for brain JSON (append sessions) instead of whole-file replace.
- **Encryption** of a bundle at rest (passphrase) before it leaves the machine.

# Contributing to AXIS Framework

Thanks for your interest. This project is **pre-release** and evidence-driven.

## Ground rules
- **Evidence beats reports.** "Done" needs verifiable evidence (command output / artifact / link). "Blocked" with evidence is valid.
- **Maker ≠ checker.** A change is not "passed" until a different checker verifies it.
- **No overclaims.** Don't upgrade a known limitation to "done" (see [docs/STATUS.md](docs/STATUS.md)).

## How to contribute
1. **Open an issue first** for non-trivial changes (bug, doc fix, proposal).
2. **Small PRs.** One concern per PR. Include: what changed, why, how to verify.
3. **Verify before you claim.** For doc/count changes run `python3 scripts/report-doc-counts.py` and keep counts in `docs/STATUS.md` (single source). Run `git diff --check`.
4. **Security issues:** do **not** open a public issue — follow [SECURITY.md](SECURITY.md).

## Development (repo workflow)
- Python 3.10+ (3.12 in CI). Setup: `python3 scripts/setup-outside.py` then `source .venv/bin/activate && export PYTHONPATH=.`
- Tests (CI shape): `python -m pytest tests/ central_bus/tests/ --tb=short -q`
- OpenCode agent workflow is optional; see [AGENTS.md](AGENTS.md) and [rules/INDEX.md](rules/INDEX.md).

## License
By contributing you agree your contributions are licensed under the [MIT License](LICENSE).

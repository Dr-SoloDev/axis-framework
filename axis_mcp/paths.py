"""Relocatable runtime paths — one answer for "where does data live?".

Rung 1 (2026-12-01): the app must work when it is *installed* (``pip install``
/ ``pipx``) on a machine that has no source checkout. Before this module every
runtime path was repo-relative, so an installed package would have written
KYC-free state into ``site-packages`` — and on a read-only install it would
have failed instead.

Resolution order, highest first:

1. **Explicit env var** — ``SOLOCORP_DATA_DIR`` (new) or the legacy single
   purpose overrides ``SOLOCORP_BUS_DIR`` / ``SOLOCORP_BUS_ROOT`` /
   ``SOLOCORP_CONFIG_DIR``. Nothing else outranks an explicit answer.
2. **Source checkout** — when ``axis_mcp`` is imported from a checkout (a
   sibling ``pyproject.toml`` and ``axis_mcp/module_registry.py`` exist), the
   repo root is the data root. This keeps every existing developer workflow
   byte-identical: ``bus/``, ``central_bus/`` and ``config/`` behave as before.
3. **Installed package** — XDG data home, default
   ``~/.local/share/solocorp`` (``$XDG_DATA_HOME/solocorp`` when set).

Layout under the data root::

    <data root>/config/module-registry.json      what the operator chose
    <data root>/config/provider.json             provider choice (no secret)
    <data root>/config/provider.credentials.json credential (0600)
    <data root>/central_bus/                     artifacts, task records, db
    <data root>/bus/                             queue + evidence

Every function reads the environment at call time, so a test or a caller can
monkeypatch the environment without reloading modules. Module-level constants
elsewhere are still evaluated once at import; they call these functions, which
is why tests that patch module constants keep working.

This module deliberately imports nothing from ``solocorp_app``: department MCPs
must stay usable standalone (PRD §6.1).
"""

from __future__ import annotations

import os
from pathlib import Path

#: Directory that contains ``axis_mcp`` (``site-packages`` or the checkout).
PACKAGE_ROOT = Path(__file__).resolve().parent

#: Candidate repo root: the parent of the package directory.
CANDIDATE_ROOT = PACKAGE_ROOT.parent

#: New explicit data-root override.
DATA_DIR_ENV = "SOLOCORP_DATA_DIR"

#: Department data workspace (finance/, sales/, marketing/, web3/, legal_vault/).
WORKSPACE_DIR_ENV = "SOLOCORP_WORKSPACE"

#: Legacy overrides, kept because operators and scripts already use them.
BUS_DIR_ENV = "SOLOCORP_BUS_DIR"
CENTRAL_BUS_ROOT_ENV = "SOLOCORP_BUS_ROOT"
CONFIG_DIR_ENV = "SOLOCORP_CONFIG_DIR"

#: Directory name under the XDG data home.
APP_DIRNAME = "solocorp"

#: A directory is treated as a source checkout only when both markers exist.
#: ``pyproject.toml`` alone is not enough — a user's cwd may have one; the
#: package must also live next to the real ``axis_mcp`` tree.
_CHECKOUT_MARKERS = ("pyproject.toml", "axis_mcp/module_registry.py")


def _env_path(name: str) -> Path | None:
    """Read one path env var; empty or blank means "not set".

    Relative values are resolved against the caller's cwd so the parent process
    has one deterministic answer; :func:`child_env` then pins that absolute
    path for spawned modules.
    """

    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (Path.cwd() / path).resolve()


def checkout_root() -> Path | None:
    """Return the source checkout root, or ``None`` for an installed package."""

    for marker in _CHECKOUT_MARKERS:
        if not (CANDIDATE_ROOT / marker).exists():
            return None
    return CANDIDATE_ROOT


def default_data_root() -> Path:
    """XDG data home for an installed package (never the repo)."""

    # Read the variable directly: _env_path() resolves relative values against
    # cwd, but the XDG spec says a relative XDG_DATA_HOME must be ignored.
    raw = os.environ.get("XDG_DATA_HOME", "").strip()
    xdg = Path(raw).expanduser() if raw else None
    base = (
        xdg
        if xdg is not None and xdg.is_absolute()
        else Path.home() / ".local" / "share"
    )
    return base / APP_DIRNAME


def data_root() -> Path:
    """Root of writable runtime data (see the module docstring for ordering)."""

    override = _env_path(DATA_DIR_ENV)
    if override is not None:
        return override
    checkout = checkout_root()
    if checkout is not None:
        return checkout
    return default_data_root()


def bus_dir() -> Path:
    """Queue/evidence root (``SOLOCORP_BUS_DIR`` wins over ``data_root()/bus``)."""

    override = _env_path(BUS_DIR_ENV)
    return override if override is not None else data_root() / "bus"


def central_bus_dir() -> Path:
    """Artifact/state root (``SOLOCORP_BUS_ROOT`` wins, kept for scripts)."""

    override = _env_path(CENTRAL_BUS_ROOT_ENV)
    return override if override is not None else data_root() / "central_bus"


def config_dir() -> Path:
    """Writable config root (registry + provider choice + credential)."""

    override = _env_path(CONFIG_DIR_ENV)
    return override if override is not None else data_root() / "config"


WORKSPACE_READMES: dict[str, str] = {
    "finance": """# Finance workspace

Place the finance data contract files here:

- `budget.json` — cash balance, per-department monthly budget, LLM cap
- `expenses.jsonl` — append-only spend ledger (one JSON object per line)
- `subscriptions.json` — recurring vendors

A missing file is reported as `missing_data` with the expected path.
Set `SOLOCORP_WORKSPACE` to move this workspace.
""",
    "sales": """# Sales workspace

Place the sales data contract files here:

- `pipeline.json` — deals (`deals[]`)
- `targets.json` — monthly target
- `signals.json` — buying signals
- `activities.jsonl` — append-only activity log

A missing file is reported as `missing_data` with the expected path.
Set `SOLOCORP_WORKSPACE` to move this workspace.
""",
    "outreach": """# Outreach workspace

Runtime data written by the AXIS Outreach module (all local, never commit):

- `companies.jsonl`, `contacts.jsonl` — append-only company/contact records
- `signals.json`, `campaigns.json`, `outbox.json` — observations, campaigns, immutable drafts
- `approvals/` — pending requests + append-only human decision records
- `suppressions.json` — canonical do-not-contact list (restrictive-only, fail-closed)
- `events.jsonl` — append-only audit events

The tracked contract lives at `outreach/README.md` in the source repository.
A missing file is reported as `missing_data`; approval decisions are written
only by the human CLI (`scripts/outreach_approve.py`, TTY required).
Set `SOLOCORP_OUTREACH_DIR` to move this workspace.
""",
    "marketing": """# Marketing workspace

Place the marketing data contract files here:

- `brand.json` — positioning, voice, links
- `metrics.json` — channel metrics
- `experiments.jsonl` — append-only experiment log

A missing file is reported as `missing_data` with the expected path.
Set `SOLOCORP_WORKSPACE` to move this workspace.
""",
    "web3": """# Web3 workspace

Place the web3 review data here:

- `config.json` — chains and spender allowlist
- `approvals.json` — approvals to review
- `protocols.json` — protocol risk inputs
- `reviews.jsonl` — append-only review log

This workspace never holds private keys or seed phrases.
Set `SOLOCORP_WORKSPACE` to move this workspace.
""",
    "legal_vault/reviews": """# Legal reviews workspace

Review request markdown files are written here. Every output still requires a
human reviewer; these files are templates, not legal advice.
Set `SOLOCORP_WORKSPACE` to move this workspace.
""",
}


def workspace_dir() -> Path:
    """Department data workspace.

    Resolution order: explicit ``SOLOCORP_WORKSPACE``, explicit
    ``SOLOCORP_DATA_DIR`` (a deliberate operator choice), then source checkout
    (dev behaviour when no data env is set), then ``<data_root>/workspace``.
    """

    override = _env_path(WORKSPACE_DIR_ENV)
    if override is not None:
        return override
    data_override = _env_path(DATA_DIR_ENV)
    if data_override is not None:
        return data_override / "workspace"
    checkout = checkout_root()
    if checkout is not None:
        return checkout
    return data_root() / "workspace"


def ensure_workspace_dir(relative: str) -> Path:
    """Create one workspace subdirectory and seed its README on first use."""

    root = workspace_dir() / Path(relative)
    root.mkdir(parents=True, exist_ok=True)
    readme = WORKSPACE_READMES.get(relative)
    if readme:
        path = root / "README.md"
        if not path.exists():
            path.write_text(readme, encoding="utf-8")
    return root


def missing_data_message(path: Path) -> str:
    """Readable missing-file error: real path + how to fix it."""

    return (
        f"{path.name} does not exist at {path} — "
        f"วางไฟล์ที่ {path} หรือตั้ง SOLOCORP_WORKSPACE"
    )


def child_env() -> dict[str, str]:
    """Environment overrides every spawned module must inherit.

    ``SOLOCORP_DATA_DIR`` is pinned to an absolute path so a relative value (or
    a module spawned from a different cwd) cannot resolve to a different data
    root inside the child process.

    ``SOLOCORP_WORKSPACE`` is pinned too, to this process's resolved
    workspace. Without it, pinning the data dir would silently change the
    workspace: a checkout resolves the workspace to the checkout root
    (``finance/`` next to the code), but the child would see the pinned data
    dir and switch to ``<data>/workspace`` (incident 2026-12-08: CFO looked
    for ``workspace/finance/budget.json`` while the file was at
    ``finance/budget.json``). The child must see exactly what the parent saw.
    """

    env = {
        DATA_DIR_ENV: str(data_root().resolve()),
        WORKSPACE_DIR_ENV: str(workspace_dir().resolve()),
    }
    return env


def bundled_asset(relative: str) -> Path:
    """A read-only asset shipped inside the wheel (``axis_mcp/assets/<path>``)."""

    return PACKAGE_ROOT / "assets" / Path(relative)


def asset_path(relative: str) -> Path:
    """Repo asset when it exists, otherwise the bundled copy.

    Read-only repo material (brand guidelines, department profiles) stays the
    single source of truth in a checkout, so developers always read the file
    they just edited. An installed package has no checkout, so it falls back to
    the copy shipped in the wheel — ``tests/test_bundled_assets.py`` fails if
    the two copies ever drift.
    """

    checkout = checkout_root()
    if checkout is not None:
        candidate = checkout / relative
        if candidate.is_file():
            return candidate
    return bundled_asset(relative)

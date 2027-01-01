"""Runtime context: config + resolved storage + ledger."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .config import Config, ConfigError, load_config
from .ledger import Ledger
from .paths import PathError, resolve_inside


@dataclass
class Ctx:
    config: Config
    storage: Path
    ledger: Ledger


def default_config_path() -> Path:
    env = os.environ.get("CTO_MCP_CONFIG")
    if env:
        return Path(env)
    return Path.cwd() / "cto.config.json"


def load_ctx(config_path: str | Path | None = None) -> Ctx:
    """Load config and build the context. Raises ConfigError (fail-closed)."""

    path = Path(config_path) if config_path else default_config_path()
    cfg = load_config(path)
    try:
        storage = resolve_inside(cfg.root, cfg.storage_rel)
    except PathError as exc:
        raise ConfigError(f"storage escapes root: {exc}") from None
    return Ctx(config=cfg, storage=storage, ledger=Ledger(storage))

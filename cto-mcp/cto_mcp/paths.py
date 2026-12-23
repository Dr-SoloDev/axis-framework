"""Path confinement — every caller-supplied path must resolve inside the root."""

from __future__ import annotations

from pathlib import Path


class PathError(ValueError):
    """A path is absolute, empty, or escapes the project root."""


def resolve_inside(root: Path, rel: str) -> Path:
    """Resolve ``rel`` under ``root`` and refuse anything that escapes it.

    ``Path.resolve()`` follows symlinks, so a symlink pointing outside the
    root resolves outside and is rejected by the ``relative_to`` check.
    """

    if not isinstance(rel, str) or not rel.strip() or "\x00" in rel:
        raise PathError("path must be a non-empty string")
    p = Path(rel)
    if p.is_absolute():
        raise PathError(f"absolute path not allowed: {rel!r}")
    root_r = Path(root).resolve()
    target = (root_r / p).resolve()
    try:
        target.relative_to(root_r)
    except ValueError:
        raise PathError(f"path escapes root: {rel!r}") from None
    return target


def relative_to_root(root: Path, target: Path) -> str:
    """Return ``target`` relative to ``root`` (posix form) or raise PathError."""

    try:
        return Path(target).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        raise PathError(f"path escapes root: {target!r}") from None

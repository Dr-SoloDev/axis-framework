"""Build-time hook: bake the source build anchor into the wheel (F10).

The wheel built from a git checkout carries ``solocorp_app/_build_anchor.json``
with the source commit + dirty flag at build time, so an installed wheel can
report a real commit anchor instead of ``unknown`` (evidence bundle, P0-4).

The wheel's own SHA-256 cannot be baked into itself (self-reference); that
external anchor stays in ``SHA256SUMS`` next to the wheel in the release.

Building from an sdist without ``.git`` yields ``source_commit: "unknown"``
honestly — the reader then falls back to ``unknown`` exactly as before.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py as _build_py

ROOT = Path(__file__).resolve().parent


def _git(*args: str) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(ROOT), *args],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return completed.stdout.strip() if completed.returncode == 0 else ""


class build_py(_build_py):
    def run(self) -> None:
        super().run()
        commit = _git("rev-parse", "HEAD") or "unknown"
        dirty = commit != "unknown" and bool(_git("status", "--porcelain"))
        # Parse (never import) the single version source: importing
        # solocorp_app here could resolve to a previously installed copy.
        version = "unknown"
        try:
            import re

            init_text = (ROOT / "solocorp_app" / "__init__.py").read_text(
                encoding="utf-8"
            )
            match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', init_text, re.M)
            if match:
                version = match.group(1)
        except OSError:
            pass
        anchor = {
            "source_commit": commit,
            "dirty": dirty,
            "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "version": version,
            "placeholder": False,
        }
        target_dir = Path(self.build_lib) / "solocorp_app"
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "_build_anchor.json").write_text(
            json.dumps(anchor, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


setup(cmdclass={"build_py": build_py})

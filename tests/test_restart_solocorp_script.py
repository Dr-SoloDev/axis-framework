"""B5 regression tests for scripts/restart-solocorp.sh.

The script must:
  * check the real health route (/v1/health, not /health)
  * never pkill a running busd without explicit --yes
  * prefer the systemd user unit
  * return the real exit code after waiting for health

Hermetic: systemctl/pgrep/pkill/curl/docker are stubbed on PATH; the repo dir
and python binary are redirected under tmp_path.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "restart-solocorp.sh"


def _stub(bin_dir: Path, name: str, body: str) -> None:
    path = bin_dir / name
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(0o755)


def _env(tmp_path: Path, bin_dir: Path, health_timeout: str = "2") -> dict:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update(
        {
            "PATH": f"{bin_dir}:{env.get('PATH', '')}",
            "SOLOCORP_REPO_DIR": str(repo),
            "SOLOCORP_PYTHON": "/bin/true",
            "SOLOCORP_HEALTH_TIMEOUT": health_timeout,
        }
    )
    return env


def _stubs(
    bin_dir: Path,
    *,
    unit_present: bool = False,
    busd_running: bool = True,
    health_ok: bool = True,
) -> dict:
    """Write stub commands; return log paths."""
    logs = {
        "pkill": bin_dir / "pkill.log",
        "systemctl": bin_dir / "systemctl.log",
    }
    if unit_present:
        _stub(
            bin_dir,
            "systemctl",
            f"""
if [[ "$1" == "--user" && "$2" == "list-unit-files" ]]; then
  echo "solocorp-bus.service enabled enabled"
  exit 0
fi
if [[ "$1" == "--user" && "$2" == "restart" ]]; then
  echo "restart $3" >> "{logs["systemctl"]}"
  exit 0
fi
exit 1
""",
        )
    else:
        _stub(bin_dir, "systemctl", "exit 1\n")
    _stub(bin_dir, "pgrep", f"exit {0 if busd_running else 1}\n")
    _stub(bin_dir, "pkill", f'echo "$@" >> "{logs["pkill"]}"\nexit 0\n')
    _stub(bin_dir, "curl", f"exit {0 if health_ok else 1}\n")
    _stub(bin_dir, "docker", "exit 0\n")
    return logs


def _run(script_args, env):
    return subprocess.run(
        ["bash", str(SCRIPT), *script_args],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_bash_syntax_ok():
    result = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_checks_v1_health_not_health():
    text = SCRIPT.read_text()
    assert "/v1/health" in text
    assert not re.search(r":8099/health\b", text), "wrong /health endpoint"


def test_refuses_pkill_without_yes(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    logs = _stubs(bin_dir, unit_present=False, busd_running=True)

    result = _run([], _env(tmp_path, bin_dir))

    assert result.returncode == 3, result.stdout + result.stderr
    assert not logs["pkill"].exists(), "pkill ran without --yes"
    assert "refusing to pkill" in result.stderr


def test_yes_allows_pkill_fallback(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    logs = _stubs(bin_dir, unit_present=False, busd_running=True, health_ok=True)

    result = _run(["--yes"], _env(tmp_path, bin_dir))

    assert result.returncode == 0, result.stdout + result.stderr
    assert logs["pkill"].exists()
    assert "central_bus.main:app" in logs["pkill"].read_text()


def test_prefers_systemd_unit_and_never_pkills(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    logs = _stubs(bin_dir, unit_present=True, busd_running=True, health_ok=True)

    result = _run(["--yes"], _env(tmp_path, bin_dir))

    assert result.returncode == 0, result.stdout + result.stderr
    assert logs["systemctl"].exists()
    assert "restart solocorp-bus" in logs["systemctl"].read_text()
    assert not logs["pkill"].exists(), "pkill must not run when the unit exists"


def test_unhealthy_after_restart_returns_nonzero(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _stubs(bin_dir, unit_present=True, busd_running=True, health_ok=False)

    result = _run([], _env(tmp_path, bin_dir, health_timeout="1"))

    assert result.returncode == 1, result.stdout + result.stderr
    assert "NOT healthy" in result.stderr

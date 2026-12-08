#!/usr/bin/env python3
"""Cross-platform Rung 1 smoke test: install → run → first task → evidence.

Run on Linux, macOS and Windows (CI matrix). It is deliberately **not** the
full test suite: it proves the packaged product works end to end on a clean
machine with nothing but Python 3.12:

1. create a throwaway venv and ``pip install`` this repo into it
2. start ``solocorp`` on a free loopback port and check ``/``, ``/api/modules``
   (the modules the shipped registry declares) and ``/settings``
3. the installed price table is present; ``solocorp draft --estimate`` returns a
   price for a known model, ``unknown`` for an unlisted one, and runs nothing
4. enable content-creator (one click, per Rung 1) then ``solocorp draft``
   produces a real artifact + sha256 + task record
5. ``solocorp evidence`` builds a bundle and ``verify.sh`` exits 0
6. flip one byte → ``verify.sh`` exits 1
7. stop the server cleanly

Exit 0 only when every check passes. A check that cannot run on this OS is a
**failure with a clear message**, never a silent skip.

No bash-only commands are used by this script. ``verify.sh`` itself is a bash
script (the bundle is portable because bash exists on Linux/macOS and ships
with Git for Windows); when bash is missing the smoke fails and says what to
install rather than skipping.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
IS_WINDOWS = os.name == "nt"

VENV_TIMEOUT_S = 300
PIP_TIMEOUT_S = 900
SERVER_READY_S = 90
SERVER_STOP_S = 15
DRAFT_TIMEOUT_S = 180
EVIDENCE_TIMEOUT_S = 120
VERIFY_TIMEOUT_S = 60

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if IS_WINDOWS else 0


def _expected_module_count() -> int:
    """Modules the shipped registry declares (never a hard-coded roster).

    The smoke checks the running app against the same file it ships with and
    validates that the file's own ``_meta.total_modules`` is honest.
    """

    path = REPO_ROOT / "config" / "module-registry.json"
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 12
    modules = {key: value for key, value in document.items() if key != "_meta"}
    claimed = (document.get("_meta") or {}).get("total_modules")
    if claimed is not None and claimed != len(modules):
        raise SystemExit(
            f"config/module-registry.json: _meta.total_modules={claimed} "
            f"but it lists {len(modules)} modules"
        )
    return len(modules)


#: The registry ships this many modules; the smoke checks the list and the
#: claimed count independently so a lying ``counts.total`` cannot pass.
EXPECTED_MODULE_COUNT = _expected_module_count()
REQUIRED_MODULES = ("content-creator", "cfo", "legal", "cto")
#: A model that must exist in config/model-prices.json (the bundle ships it).
KNOWN_MODEL = "openai/gpt-4o-mini"
KNOWN_MODEL_ID = ("openai", "gpt-4o-mini")
UNKNOWN_MODEL = "mystery-model-9"


def validate_modules_payload(payload: Any) -> list[str]:
    """Return every problem with ``/api/modules``; empty list means valid."""

    if not isinstance(payload, dict):
        return ["/api/modules payload is not an object"]
    listed = payload.get("modules")
    counts = payload.get("counts")
    if not isinstance(listed, list):
        return ["/api/modules 'modules' is not a list"]
    errors: list[str] = []
    if len(listed) != EXPECTED_MODULE_COUNT:
        errors.append(
            f"'modules' has {len(listed)} entries, expected {EXPECTED_MODULE_COUNT}"
        )
    total = counts.get("total") if isinstance(counts, dict) else None
    if total != EXPECTED_MODULE_COUNT:
        errors.append(f"'counts.total' is {total!r}, expected {EXPECTED_MODULE_COUNT}")
    ids = {
        entry.get("id")
        for entry in listed
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
    }
    missing = [module for module in REQUIRED_MODULES if module not in ids]
    if missing:
        errors.append(f"missing required modules: {missing}")
    return errors


def validate_price_table(info: Any) -> list[str]:
    """The wheel must ship the price table with the known model in it."""

    if not isinstance(info, dict):
        return ["price-table probe returned no object"]
    errors: list[str] = []
    if not info.get("exists"):
        errors.append(
            f"price table missing from the installed package: {info.get('path')}"
        )
    if not info.get("has_model"):
        errors.append(f"price table has no entry for {KNOWN_MODEL}")
    models = info.get("models")
    if not isinstance(models, int) or models <= 0:
        errors.append(f"price table has {models!r} models")
    return errors


def validate_known_estimate(text: str) -> list[str]:
    """A known model must produce a price, never ``unknown``."""

    errors: list[str] = []
    if "≈ $" not in text:
        errors.append(f"known model produced no price: {text.strip()!r}")
    if "unknown" in text.lower():
        errors.append(f"known model was reported as unknown: {text.strip()!r}")
    return errors


def validate_unknown_estimate(text: str) -> list[str]:
    """An unlisted model must be reported as ``unknown`` with no price."""

    errors: list[str] = []
    if "unknown" not in text.lower():
        errors.append(f"unlisted model was not reported as unknown: {text.strip()!r}")
    if "≈ $" in text:
        errors.append(f"unlisted model produced a price: {text.strip()!r}")
    return errors


def write_provider(
    config_dir: Path, *, model: str, base_url: str | None = None
) -> Path:
    """Write a provider choice (no credential) and return its path."""

    config_dir.mkdir(parents=True, exist_ok=True)
    path = config_dir / "provider.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "provider": "openai",
                "model": model,
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
                "base_url": base_url or f"http://127.0.0.1:{free_port()}/v1",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def log(step: str, message: str) -> None:
    print(f"[{step}] {message}", flush=True)


def fail(step: str, message: str, detail: str = "") -> None:
    print(f"[FAIL {step}] {message}", file=sys.stderr, flush=True)
    if detail:
        for line in detail.strip().splitlines()[-20:]:
            print(f"    {line}", file=sys.stderr, flush=True)
    raise SystemExit(1)


def run(
    command: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int,
    check: bool = True,
    step: str = "run",
) -> subprocess.CompletedProcess[str]:
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=_NO_WINDOW,
        )
    except FileNotFoundError:
        fail(step, f"command not found: {command[0]}")
    except subprocess.TimeoutExpired:
        fail(step, f"timed out after {timeout}s: {' '.join(command)}")
    if check and completed.returncode != 0:
        fail(
            step,
            f"exit {completed.returncode}: {' '.join(command)}",
            detail=(completed.stdout or "") + "\n" + (completed.stderr or ""),
        )
    return completed


def venv_paths(venv: Path) -> tuple[Path, Path, Path]:
    """Return ``(python, scripts_dir, solocorp_executable)`` for this OS."""

    if IS_WINDOWS:
        python = venv / "Scripts" / "python.exe"
        scripts = venv / "Scripts"
        candidates = [
            scripts / "solocorp.exe",
            scripts / "solocorp.cmd",
            scripts / "solocorp",
        ]
    else:
        python = venv / "bin" / "python"
        scripts = venv / "bin"
        candidates = [scripts / "solocorp"]
    for candidate in candidates:
        if candidate.exists():
            return python, scripts, candidate
    return python, scripts, candidates[0]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def http_status(url: str, timeout: float = 2.0) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:  # a 4xx/5xx is still an answer
        return exc.code, exc.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        return 0, b""


def check_modules_endpoint(base_url: str) -> dict[str, Any]:
    """GET /api/modules and refuse a payload that lies about its own contents."""

    status, body = http_status(base_url + "/api/modules")
    if status != 200:
        fail("2/8", f"GET /api/modules returned {status}")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail("2/8", f"/api/modules is not JSON: {exc}")
    errors = validate_modules_payload(payload)
    if errors:
        fail("2/8", "; ".join(errors))
    return payload


def wait_for_server(
    base_url: str, process: subprocess.Popen[str], timeout_s: int
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stdout, stderr = process.communicate(timeout=5)
            fail(
                "server",
                f"solocorp exited before becoming ready (exit {process.returncode})",
                detail=(stdout or "") + "\n" + (stderr or ""),
            )
        status, _ = http_status(base_url + "/")
        if status == 200:
            return
        time.sleep(0.5)
    stop_process(process)
    fail("server", f"solocorp was not ready within {timeout_s}s at {base_url}")


def stop_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=SERVER_STOP_S)
    except (subprocess.TimeoutExpired, OSError):
        try:
            process.kill()
            process.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass


def child_env(data_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["SOLOCORP_DATA_DIR"] = str(data_dir)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("SOLOCORP_API_KEY", None)
    env.pop("SOLOCORP_ADMIN_KEY", None)
    # The point of the smoke is the *installed* package: never let a repo
    # PYTHONPATH shadow site-packages (this also keeps the probe honest).
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    return env


def main() -> int:
    log(
        "0/8",
        f"platform={sys.platform} python={sys.version.split()[0]} repo={REPO_ROOT}",
    )
    if not (REPO_ROOT / "pyproject.toml").is_file():
        fail("0/8", f"pyproject.toml not found under {REPO_ROOT}")

    workspace = Path(tempfile.mkdtemp(prefix="rung1-smoke-"))
    server: subprocess.Popen[str] | None = None
    try:
        # ── 1. throwaway venv + install ────────────────────────────────────
        venv = workspace / "venv"
        log("1/8", f"creating venv at {venv}")
        run(
            [sys.executable, "-m", "venv", str(venv)],
            timeout=VENV_TIMEOUT_S,
            step="venv",
        )
        python, _scripts, solocorp = venv_paths(venv)
        if not python.exists():
            fail("venv", f"venv python missing: {python}")

        log("1/8", f"pip install {REPO_ROOT} (this is the slow step)")
        run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-input",
                str(REPO_ROOT),
            ],
            timeout=PIP_TIMEOUT_S,
            step="pip",
        )
        if not solocorp.exists():
            fail("pip", f"console script not installed: {solocorp}")
        log("1/8", "installed OK")

        data_dir = workspace / "data"
        env = child_env(data_dir)

        # ── 2. server on a free loopback port ──────────────────────────────
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        log("2/8", f"starting solocorp --port {port}")
        server = subprocess.Popen(
            [str(solocorp), "--port", str(port)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=_NO_WINDOW,
        )
        wait_for_server(base_url, server, SERVER_READY_S)

        status, body = http_status(base_url + "/")
        if status != 200:
            fail("2/8", f"GET / returned {status}")
        check_modules_endpoint(base_url)
        status, _ = http_status(base_url + "/settings")
        if status != 200:
            fail("2/8", f"GET /settings returned {status}")
        status, body = http_status(base_url + "/tools")
        if status != 200:
            fail("2/8", f"GET /tools returned {status}")
        status, body = http_status(base_url + "/api/tools")
        if status != 200:
            fail("2/8", f"GET /api/tools returned {status}")
        try:
            catalog = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            fail("2/8", f"/api/tools is not JSON: {exc}")
        if not isinstance(catalog, dict) or not isinstance(
            catalog.get("modules"), list
        ):
            fail("2/8", "/api/tools has no 'modules' list")
        log(
            "2/8",
            f"server OK · {EXPECTED_MODULE_COUNT} modules · "
            "/ /settings /tools /api/tools 200",
        )

        stop_process(server)
        server = None
        log("2/8", "server stopped cleanly")

        # ── 3. installed price table + estimate dry-runs ───────────────────
        log("3/8", "checking the price table shipped in the wheel")
        probe_code = (
            "import json\n"
            "from solocorp_app.cost import prices_path\n"
            "p = prices_path()\n"
            "d = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}\n"
            "models = d.get('models') or {}\n"
            "print(json.dumps({'path': str(p), 'exists': p.is_file(), "
            "'models': len(models), 'has_model': '" + KNOWN_MODEL + "' in models}))\n"
        )
        probe = run(
            [str(python), "-c", probe_code],
            cwd=workspace,
            env=env,
            timeout=60,
            step="price-table",
        )
        try:
            table_info = json.loads(probe.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError) as exc:
            fail(
                "3/8", f"price-table probe returned no JSON: {exc}", detail=probe.stdout
            )
        table_errors = validate_price_table(table_info)
        if table_errors:
            fail("3/8", "; ".join(table_errors))
        log(
            "3/8", f"price table OK · {table_info.get('models')} models · {KNOWN_MODEL}"
        )

        config = data_dir / "config"
        write_provider(config, model="gpt-4o-mini")
        credentials = config / "provider.credentials.json"
        credentials.write_text(
            json.dumps({"SOLOCORP_PROVIDER_API_KEY": "sk-smoke-placeholder-0001"}),
            encoding="utf-8",
        )

        def estimate_dry_run(label: str) -> str:
            result = run(
                [
                    str(solocorp),
                    "draft",
                    "--title",
                    label,
                    "--topic",
                    "cross-platform estimate",
                    "--audience",
                    "operators",
                    "--estimate",
                ],
                env=env,
                timeout=DRAFT_TIMEOUT_S,
                step="estimate",
            )
            text = result.stdout
            if "did not run" not in text and "ไม่ได้รันงาน" not in text:
                fail(
                    "3/8",
                    f"estimate output does not say the task was skipped: {text!r}",
                )
            return text

        log("3/8", f"draft --estimate with a known model ({KNOWN_MODEL})")
        known_text = estimate_dry_run("Smoke estimate known")
        known_errors = validate_known_estimate(known_text)
        if known_errors:
            fail("3/8", "; ".join(known_errors))
        log("3/8", "known model priced · no task created")

        log("3/8", f"draft --estimate with an unlisted model ({UNKNOWN_MODEL})")
        write_provider(config, model=UNKNOWN_MODEL)
        unknown_text = estimate_dry_run("Smoke estimate unknown")
        unknown_errors = validate_unknown_estimate(unknown_text)
        if unknown_errors:
            fail("3/8", "; ".join(unknown_errors))
        log("3/8", "unknown model reported as unknown · no task created")

        tasks_dir = data_dir / "central_bus" / "content" / "tasks"
        if tasks_dir.exists() and any(tasks_dir.glob("task-*.json")):
            fail("3/8", "estimate dry-run created a task record")

        # Restore the known model, then drop the credential so the real draft
        # below never calls out to a provider.
        write_provider(config, model="gpt-4o-mini")
        credentials.unlink()

        draft_args = [
            "draft",
            "--title",
            "Smoke first task",
            "--topic",
            "install → task → artifact on this OS",
            "--audience",
            "a new operator",
        ]

        # ── 4a. honest disabled check ──────────────────────────────────────
        # On a fresh install content-creator ships disabled. `solocorp draft`
        # BEFORE the operator's one-click enable must fail honestly: exit 1 +
        # actionable hint, and must not create a task or pretend success.
        log("4a", "solocorp draft before enabling Content Creator (must fail honestly)")
        disabled = run(
            [str(solocorp), *draft_args],
            env=env,
            timeout=DRAFT_TIMEOUT_S,
            check=False,
            step="draft-disabled",
        )
        if disabled.returncode == 0:
            fail(
                "4a",
                "draft succeeded while content-creator was disabled",
                detail=(disabled.stdout or "")[:1000],
            )
        disabled_err = disabled.stderr or ""
        if "content-creator is disabled" not in disabled_err:
            fail(
                "4a",
                "disabled-path error message missing 'content-creator is disabled'",
                detail=((disabled.stdout or "") + "\n" + disabled_err)[:1000],
            )
        if "MCP hub" not in disabled_err:
            fail(
                "4a",
                "disabled-path hint does not point at MCP hub",
                detail=((disabled.stdout or "") + "\n" + disabled_err)[:1000],
            )
        if tasks_dir.exists() and any(tasks_dir.glob("task-*.json")):
            fail("4a", "disabled draft created a task record")
        log("4a", "exit 1 + hint, no task created (correct)")

        # Rung 1 contract: content-creator ships disabled; the operator enables
        # it once (Modules → content-creator) before the first task. Simulate
        # that one-click enable so the smoke follows the real outsider path.
        registry_path = config / "module-registry.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        cc = registry.get("content-creator")
        if not isinstance(cc, dict) or cc.get("status") != "disabled":
            fail("4/8", f"expected content-creator to start disabled, got: {cc!r}")
        cc["status"] = "enabled"
        registry_path.write_text(
            json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        log("4/8", "enabled content-creator (simulates Modules one-click enable)")

        # ── 4b. first real task ────────────────────────────────────────────
        log("4b", "solocorp draft after enabling Content Creator (real artifact)")
        draft = run(
            [str(solocorp), *draft_args],
            env=env,
            timeout=DRAFT_TIMEOUT_S,
            step="draft",
        )
        try:
            draft_payload = json.loads(draft.stdout)
        except json.JSONDecodeError as exc:
            fail("4/8", f"draft output is not JSON: {exc}", detail=draft.stdout[:1000])
        if draft_payload.get("status") != "completed":
            fail("4/8", f"draft status is {draft_payload.get('status')!r}")
        task_id = draft_payload.get("task_id")
        artifact = Path(draft_payload.get("artifact", ""))
        if not task_id or not artifact.is_file():
            fail("4/8", f"artifact missing or task id absent: {draft_payload}")
        import hashlib

        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if digest != draft_payload.get("sha256"):
            fail("4/8", "artifact sha256 does not match the CLI output")
        task_file = tasks_dir / f"{task_id}.json"
        if not task_file.is_file():
            fail("4/8", f"task record not written: {task_file}")
        log("4/8", f"task OK · {artifact.name} · sha256 {digest[:16]}…")

        # ── 5. evidence bundle ─────────────────────────────────────────────
        log("5/8", "solocorp evidence --task <id>")
        bundle = workspace / "bundle"
        evidence = run(
            [str(solocorp), "evidence", "--task", task_id, "--out", str(bundle)],
            env=env,
            timeout=EVIDENCE_TIMEOUT_S,
            step="evidence",
        )
        try:
            summary = json.loads(evidence.stdout)
        except json.JSONDecodeError as exc:
            fail(
                "5/8",
                f"evidence output is not JSON: {exc}",
                detail=evidence.stdout[:1000],
            )
        expected = {"MANIFEST.md", "SHA256SUMS", "task.json", "usage.json", "verify.sh"}
        present = {path.name for path in bundle.iterdir()}
        missing = expected - present
        if missing:
            fail("5/8", f"bundle is missing {sorted(missing)}")
        if not any((bundle / "artifact").iterdir()):
            fail("5/8", "bundle has no artifact copy")
        log(
            "5/8", f"bundle OK · {summary.get('files') and len(summary['files'])} files"
        )

        bash = shutil.which("bash")
        if not bash:
            fail(
                "5/8",
                "bash not found — evidence bundle verify.sh needs bash "
                "(install Git for Windows / use macOS or Linux)",
            )
        verify_intact = run(
            [bash, "verify.sh"],
            cwd=bundle,
            timeout=VERIFY_TIMEOUT_S,
            check=False,
            step="verify",
        )
        if verify_intact.returncode != 0:
            fail(
                "5/8",
                f"verify.sh on an intact bundle exited {verify_intact.returncode}",
                detail=verify_intact.stdout + "\n" + verify_intact.stderr,
            )
        log("5/8", "verify.sh OK (exit 0)")

        # ── 6. tamper detection ────────────────────────────────────────────
        log("6/8", "tampering with one artifact byte")
        copied_artifact = next((bundle / "artifact").iterdir())
        with copied_artifact.open("ab") as handle:
            handle.write(b"!")
        verify_tampered = run(
            [bash, "verify.sh"],
            cwd=bundle,
            timeout=VERIFY_TIMEOUT_S,
            check=False,
            step="verify-tampered",
        )
        if verify_tampered.returncode == 0:
            fail("6/8", "verify.sh still exits 0 after one artifact byte changed")
        log("6/8", f"tamper detected (exit {verify_tampered.returncode})")

        # ── 7. server restart on the same data dir ─────────────────────────
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        log("7/8", "restarting solocorp on the same data dir")
        server = subprocess.Popen(
            [str(solocorp), "--port", str(port)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=_NO_WINDOW,
        )
        wait_for_server(base_url, server, SERVER_READY_S)
        status, _ = http_status(base_url + "/")
        if status != 200:
            fail("7/8", f"restarted server GET / returned {status}")
        log("7/8", "restart OK")

        # ── 8. cleanup ─────────────────────────────────────────────────────
        log("8/8", "stopping server")
        stop_process(server)
        server = None
        log("8/8", "all checks passed")
        return 0
    finally:
        if server is not None:
            stop_process(server)
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:  # pragma: no cover - interactive
        print("interrupted", file=sys.stderr)
        raise SystemExit(130)

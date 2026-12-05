#!/usr/bin/env python3
"""D2 harness for the CAIO MCP — real stdio, temp data root, real exit code.

Starts no services: CAIO reads files, so the harness builds a throwaway data
root (routing policy, token ledger, app usage, quota lock, provider config),
points the MCP at it through ``SOLOCORP_DATA_DIR``, and checks the answers
against the numbers it seeded. The bus handoff is checked on both paths:
``dry_run`` (no network) and a dead bus URL (error, never a false success).

Exit 0 only when every check passes. Evidence: bus/evidence/<date>/d2-caio/.

Run::

    PYTHONPATH=. .venv/bin/python3 scripts/verify-caio.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.mcp_stdio import MCPStdioClient, MCPStdioError  # noqa: E402

PYTHON = sys.executable
DEAD_BUS = "http://127.0.0.1:1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _decode(value: Any) -> Any:
    if (
        isinstance(value, dict)
        and set(value) == {"result"}
        and isinstance(value["result"], str)
    ):
        value = value["result"]
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _seed(root: Path) -> dict[str, Path]:
    config = root / "config"
    config.mkdir(parents=True)
    routing = config / "model-routing.json"
    routing.write_text(
        json.dumps(
            {
                "routes": {
                    "coding": {
                        "primary": "prov/alpha",
                        "fallbacks": ["prov/beta"],
                        "reason": "d2 coding",
                    },
                    "reasoning": {
                        "primary": "prov/gamma",
                        "fallbacks": ["prov/alpha"],
                        "reason": "d2 reasoning",
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    provider = config / "provider.json"
    provider.write_text(
        json.dumps(
            {
                "provider": "testprov",
                "model": "test-model",
                "base_url": DEAD_BUS,
                "api_key_ref": "SOLOCORP_PROVIDER_API_KEY",
            }
        ),
        encoding="utf-8",
    )

    bus = root / "bus" / "system"
    bus.mkdir(parents=True)
    stamp = _now()
    ledger = bus / "token-ledger.jsonl"
    ledger.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "ts": stamp,
                        "session_id": "ses_d2_shared",
                        "agent": "coo-kit",
                        "model": "m1",
                        "requests": 1,
                        "input": 100,
                        "output": 50,
                        "cost": 0.5,
                        "ok": True,
                    }
                ),
                json.dumps(
                    {
                        "ts": stamp,
                        "session_id": "ses_d2_second",
                        "agent": "cto",
                        "model": "m2",
                        "requests": 1,
                        "input": 10,
                        "output": 5,
                        "cost": 0.25,
                        "ok": True,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    usage = root / "central_bus" / "content" / "llm-usage.jsonl"
    usage.parent.mkdir(parents=True)
    usage.write_text(
        json.dumps(
            {
                "timestamp": stamp,
                "session_id": "ses_d2_shared",
                "provider": "testprov",
                "model": "m1",
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                "cost_usd": 0.5,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    quota = bus / "llm_quota.json"
    quota.write_text(
        json.dumps(
            {
                "locked_until_ms": int(time.time() * 1000) + 600_000,
                "reason": "429 rate limited",
                "model": "prov/alpha",
            }
        ),
        encoding="utf-8",
    )
    return {
        "routing": routing,
        "provider": provider,
        "ledger": ledger,
        "usage": usage,
        "quota": quota,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    workdir = Path(tempfile.mkdtemp(prefix="caio-d2-", dir="/tmp/opencode"))
    files = _seed(workdir)
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool, detail: Any = None) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    env = {
        "SOLOCORP_DATA_DIR": str(workdir),
        "SOLOCORP_PROVIDER_API_KEY": "d2-test-secret",
        "SOLOCORP_API_KEY": "d2-test-key",
        "SOLOCORP_BUS_URL": DEAD_BUS,
        "SOLOCORP_LLM_DAILY_REQUESTS": "400",
    }
    unset_env = ("SOLOCORP_LLM_DAILY_OUTPUT_TOKENS", "SOLOCORP_LLM_DAILY_COST_USD")

    try:
        with MCPStdioClient(
            [PYTHON, "-m", "axis_mcp.caio.server"],
            cwd=ROOT,
            env=env,
            unset_env=unset_env,
            startup_timeout=60,
        ) as client:

            def call(name: str, arguments: dict[str, Any]) -> Any:
                return _decode(client.call_tool(name, arguments))

            tools = client.request("tools/list", {})
            names = sorted(
                item.get("name", "")
                for item in tools.get("tools", [])
                if isinstance(item, dict)
            )
            check(
                "tools_advertised",
                {
                    "caio_department_info",
                    "caio_route_optimal_model",
                    "caio_model_quota",
                    "caio_audit_token_usage",
                    "caio_provider_health",
                    "caio_apply_route",
                    "caio_revert_route",
                    "caio_route_status",
                    "caio_publish_health",
                }
                <= set(names),
                names,
            )

            info = call("caio_department_info", {})
            check(
                "department_info_identity",
                info.get("department") == "caio"
                and info.get("head") == "คิว (Q)"
                and len(info.get("tools") or []) == 9
                and info.get("applies_scope")
                == "workers/loop_runner only (never app provider.json)",
                {"head": info.get("head"), "phase": info.get("phase")},
            )

            route = call("caio_route_optimal_model", {"task_kind": "coding"})
            check(
                "route_known_kind",
                route.get("primary") == "prov/alpha"
                and route.get("fallbacks") == ["prov/beta"]
                and route.get("applied") is False,
                {"primary": route.get("primary"), "applied": route.get("applied")},
            )

            inferred = call(
                "caio_route_optimal_model", {"brief": "write code for the api"}
            )
            check(
                "route_infers_from_brief",
                inferred.get("task_kind") == "coding"
                and inferred.get("primary") == "prov/alpha",
                inferred.get("task_kind"),
            )

            unknown = call("caio_route_optimal_model", {"task_kind": "marketing"})
            check(
                "route_unknown_kind_refused",
                unknown.get("status") == "unknown"
                and unknown.get("applied") is False
                and unknown.get("supported") == ["coding", "reasoning"],
                unknown.get("status"),
            )

            quota = call("caio_model_quota", {})
            today = (quota.get("usage") or {}).get("today") or {}
            dedupe = (quota.get("dedupe") or {}).get("today") or {}
            check(
                "quota_dedupes_cross_source",
                today.get("requests") == 2
                and today.get("tokens") == 165
                and today.get("total_cost_usd") == 0.75
                and dedupe.get("duplicates_removed") == 1
                and quota.get("overlap_risk") is False,
                {"today": today, "dupes": dedupe.get("duplicates_removed")},
            )
            check(
                "quota_limits_from_env",
                (quota.get("limits") or {}).get("requests") == 400
                and quota.get("limits_source") == "env",
                quota.get("limits"),
            )
            check(
                "quota_lock_detected",
                (quota.get("lock") or {}).get("locked") is True
                and "429" in str((quota.get("lock") or {}).get("reason")),
                quota.get("lock"),
            )

            # an entry without session_id makes overlap unprovable -> null, not a guess
            with files["usage"].open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps(
                        {
                            "timestamp": _now(),
                            "model": "m3",
                            "usage": {"prompt_tokens": 7, "completion_tokens": 3},
                        }
                    )
                    + "\n"
                )
            risky = call("caio_model_quota", {})
            check(
                "quota_overlap_risk_is_null",
                risky.get("overlap_risk") is True
                and (risky.get("usage") or {}).get("today") is None,
                (risky.get("dedupe") or {}).get("today"),
            )
            lines = files["usage"].read_text(encoding="utf-8").splitlines()
            files["usage"].write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")

            audit = call("caio_audit_token_usage", {"days": 7})
            combined = audit.get("combined") or {}
            check(
                "audit_combined_numbers",
                combined.get("requests") == 2
                and combined.get("tokens") == 165
                and combined.get("total_cost_usd") == 0.75
                and audit.get("duplicates_removed") == 1
                and "session_id" in str(audit.get("dedup_rule") or ""),
                {"combined": combined, "reason": audit.get("dedupe_reason")},
            )
            check(
                "audit_by_source_separate",
                (audit.get("by_source") or {}).get("token-ledger", {}).get("entries")
                == 2
                and (audit.get("by_source") or {}).get("app-usage", {}).get("entries")
                == 1,
                {
                    name: (item or {}).get("entries")
                    for name, item in (audit.get("by_source") or {}).items()
                },
            )

            files["usage"].rename(files["usage"].with_suffix(".hidden"))
            files["ledger"].rename(files["ledger"].with_suffix(".hidden"))
            try:
                missing = call("caio_audit_token_usage", {})
            finally:
                files["usage"].with_suffix(".hidden").rename(files["usage"])
                files["ledger"].with_suffix(".hidden").rename(files["ledger"])
            check(
                "audit_missing_data_reported",
                missing.get("error") == "missing_data",
                missing.get("error"),
            )

            provider = call("caio_provider_health", {})
            check(
                "provider_configured_no_network",
                provider.get("status") == "configured"
                and provider.get("credential_present") is True
                and provider.get("credential_source") == "env"
                and provider.get("network_called") is False,
                provider.get("status"),
            )

            files["provider"].rename(files["provider"].with_suffix(".hidden"))
            try:
                unconfigured = call("caio_provider_health", {})
            finally:
                files["provider"].with_suffix(".hidden").rename(files["provider"])
            check(
                "provider_unconfigured_reported",
                unconfigured.get("status") == "unconfigured"
                and unconfigured.get("network_called") is False,
                unconfigured.get("status"),
            )

            mismatch = call("caio_provider_health", {"provider": "other"})
            check(
                "provider_mismatch_refused",
                mismatch.get("status") == "not_configured",
                mismatch.get("status"),
            )

            # no lock -> apply must refuse unless forced with a reason
            files["quota"].rename(files["quota"].with_suffix(".hidden"))
            try:
                no_lock = call("caio_apply_route", {"task_kind": "coding"})
                forced = call(
                    "caio_apply_route", {"task_kind": "coding", "force": True}
                )
            finally:
                files["quota"].with_suffix(".hidden").rename(files["quota"])
            check(
                "apply_requires_lock",
                no_lock.get("error") == "LOCK_REQUIRED",
                no_lock.get("error"),
            )
            check(
                "apply_force_requires_reason",
                forced.get("error") == "FORCE_REASON_REQUIRED",
                forced.get("error"),
            )

            bad_kind = call("caio_apply_route", {"task_kind": "sales"})
            check(
                "apply_unknown_kind_refused",
                bad_kind.get("error") == "UNKNOWN_TASK_KIND",
                bad_kind.get("error"),
            )
            bad_ttl = call(
                "caio_apply_route", {"task_kind": "coding", "ttl_minutes": 0}
            )
            check(
                "apply_invalid_ttl_refused",
                bad_ttl.get("error") == "INVALID_TTL",
                bad_ttl.get("error"),
            )

            provider_hash = _sha256(files["provider"])
            applied = call(
                "caio_apply_route",
                {"task_kind": "coding", "reason": "d2 fallback", "ttl_minutes": 5},
            )
            check(
                "apply_switches_to_fallback",
                applied.get("applied") is True
                and applied.get("model") == "prov/beta"
                and applied.get("task_kind") == "coding",
                {"model": applied.get("model"), "error": applied.get("error")},
            )
            status = call("caio_route_status", {})
            check(
                "status_active_ttl_and_mode",
                status.get("active") is True
                and 0 < int(status.get("remaining_s") or 0) <= 300
                and status.get("mode") == "0o600"
                and (status.get("override") or {}).get("model") == "prov/beta",
                {"active": status.get("active"), "mode": status.get("mode")},
            )
            active_guard = call(
                "caio_apply_route", {"task_kind": "reasoning", "ttl_minutes": 5}
            )
            check(
                "apply_refuses_active_override",
                active_guard.get("error") == "OVERRIDE_ACTIVE",
                active_guard.get("error"),
            )

            # thrash guard: 3 applies per 60 minutes
            for _round in range(2):
                call("caio_revert_route", {"reason": "d2 cycle"})
                call("caio_apply_route", {"task_kind": "coding", "ttl_minutes": 5})
            reverted = call("caio_revert_route", {"reason": "d2 cycle"})
            thrash = call("caio_apply_route", {"task_kind": "coding", "ttl_minutes": 5})
            check(
                "apply_thrash_guard",
                reverted.get("reverted") is True
                and thrash.get("error") == "THRASH_GUARD",
                thrash.get("error"),
            )
            nothing = call("caio_revert_route", {})
            check(
                "revert_without_override_refused",
                nothing.get("error") == "NO_OVERRIDE",
                nothing.get("error"),
            )
            check(
                "provider_config_untouched",
                _sha256(files["provider"]) == provider_hash,
                provider_hash[:12],
            )

            dry = call("caio_publish_health", {"dry_run": True})
            snapshot = dry.get("value") or {}
            check(
                "publish_dry_run_payload",
                dry.get("status") == "ok"
                and dry.get("key") == "ai.health.snapshot"
                and {"provider", "quota", "override"} <= set(snapshot),
                {"key": dry.get("key"), "fields": sorted(snapshot)},
            )
            bad_publish_ttl = call("caio_publish_health", {"ttl_minutes": 0})
            check(
                "publish_invalid_ttl_refused",
                bad_publish_ttl.get("error") == "INVALID_TTL",
                bad_publish_ttl.get("error"),
            )
            dead = call("caio_publish_health", {"ttl_minutes": 5})
            check(
                "publish_dead_bus_is_error",
                dead.get("status") == "error"
                and dead.get("error") == "bus_unavailable",
                dead.get("error"),
            )

            switch_log = workdir / "bus" / "evidence" / "caio" / "route-switches.jsonl"
            entries = (
                [
                    json.loads(line)
                    for line in switch_log.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
                if switch_log.is_file()
                else []
            )
            actions = [row.get("action") for row in entries]
            check(
                "switch_log_audited",
                "apply" in actions
                and "revert" in actions
                and "refuse" in actions
                and all(row.get("actor") == "caio" for row in entries),
                {"entries": len(entries), "actions": sorted(set(actions))},
            )
            check(
                "override_cleaned_up",
                not (workdir / "bus" / "system" / "model-override.json").exists(),
                "model-override.json absent",
            )

    except (MCPStdioError, OSError) as exc:
        check("harness_completed", False, f"{type(exc).__name__}: {exc}")

    failed = [item for item in checks if not item["ok"]]
    report = {
        "schema_version": 1,
        "generated_at": _now(),
        "stamp": stamp,
        "repo_head": _git_head(),
        "workdir": str(workdir),
        "checks": checks,
        "check_count": len(checks),
        "failed": failed,
        "passed": not failed,
    }
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = ROOT / "bus" / "evidence" / day / "d2-caio"
    out.mkdir(parents=True, exist_ok=True)
    body = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    (out / "eval.json").write_text(body, encoding="utf-8")
    (out / "eval.log").write_text(
        "\n".join(
            f"[{'ok' if c['ok'] else 'FAIL':4}] {c['check']}: {c['detail']}"
            for c in checks
        )
        + f"\n\nresult: {'PASS' if not failed else 'FAIL'}\n",
        encoding="utf-8",
    )

    for item in checks:
        print(f"[{'ok' if item['ok'] else 'FAIL':4}] {item['check']}")
    print(
        f"\n{len(checks) - len(failed)}/{len(checks)} checks passed · workdir={workdir}"
    )
    print(f"evidence: {out.relative_to(ROOT)}")
    print(f"result: {'PASS' if not failed else 'FAIL'}")

    if not failed and not args.keep:
        shutil.rmtree(workdir, ignore_errors=True)
    return 0 if not failed else 1


def _git_head() -> str:
    try:
        return (
            subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=10,
            ).stdout.strip()
            or "unknown"
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"


if __name__ == "__main__":
    raise SystemExit(main())

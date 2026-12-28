#!/usr/bin/env python3
"""D2 harness for the Design MCP — real stdio, throwaway design dir, real exit code.

Spawns ``axis_mcp.departments.design_mcp`` over the MCP stdio protocol, calls
all eight tools, and checks both the happy path and the fail-closed refusals
(missing fields, unknown references, path traversal, no approval). The design
root is redirected with ``SOLOCORP_DESIGN_DIR`` so the harness never touches
the repository's ``central_bus/design/``.

Exit 0 only when every check passes. Evidence: bus/evidence/<date>/design-mcp/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from axis_mcp.departments.mcp_stdio import MCPStdioClient, MCPStdioError  # noqa: E402

PYTHON = sys.executable
REFERENCE = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

EXPECTED_TOOLS = {
    "design_department_info",
    "design_create_brief",
    "design_ux_flow_spec",
    "design_design_system_spec",
    "design_ui_screen_spec",
    "design_accessibility_review",
    "design_critique",
    "design_handoff_pack",
}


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


def _resolve(root: Path, raw: str) -> Path:
    path = Path(str(raw or ""))
    return path if path.is_absolute() else (ROOT / path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    workdir = Path(tempfile.mkdtemp(prefix="design-d2-", dir="/tmp/opencode"))
    design = workdir / "central_bus" / "design"
    checks: list[dict[str, Any]] = []
    payloads: dict[str, Any] = {}

    def check(name: str, ok: bool, detail: Any = None) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    def call(client: MCPStdioClient, tool: str, arguments: dict[str, Any]) -> dict:
        try:
            return _decode(client.call_tool(tool, arguments))
        except MCPStdioError as exc:
            return {"error": "tool_raised", "message": str(exc)[:400]}

    def files() -> list[Path]:
        return sorted(p for p in workdir.rglob("*") if p.is_file())

    env = {
        "SOLOCORP_DESIGN_DIR": str(design),
        "SOLOCORP_DESIGN_NOW": REFERENCE.isoformat(),
    }

    try:
        with MCPStdioClient(
            [PYTHON, "-m", "axis_mcp.departments.design_mcp"],
            cwd=ROOT,
            env=env,
            unset_env=("SOLOCORP_BUS_ROOT", "SOLOCORP_DATA_DIR"),
            startup_timeout=60,
        ) as client:
            listed = client.request("tools/list", {})
            names = sorted(
                item.get("name", "")
                for item in listed.get("tools", [])
                if isinstance(item, dict)
            )
            check("tools_advertised", set(names) == EXPECTED_TOOLS, names)

            info = call(client, "design_department_info", {})
            payloads["info"] = info
            specialists = [s.get("id") for s in info.get("specialists") or []]
            check(
                "department_info_identity",
                info.get("status") == "ok"
                and info.get("department") == "design"
                and (info.get("head") or {}).get("id") == "design-kreet"
                and (info.get("head") or {}).get("profile")
                == "profiles/08-design/SOUL.md"
                and (info.get("function_profile") or {}).get("id") == "09-ui-designer"
                and len(specialists) == 6
                and info.get("data_root") == "central_bus/design/",
                {
                    "head": (info.get("head") or {}).get("id"),
                    "specialists": len(specialists),
                    "data_root": info.get("data_root"),
                },
            )
            stops = " ".join(str(item) for item in info.get("hard_stops") or [])
            check(
                "department_info_boundary",
                info.get("review_required") is True
                and info.get("requires_human_review") is True
                and (info.get("registration") or {}).get("registered") is True
                and "no code" in stops
                and "no deployment" in stops
                and "no publishing" in stops
                and "no approval" in stops
                and "restart_required" in (info.get("runtime") or {}),
                {
                    "review_required": info.get("review_required"),
                    "registered": (info.get("registration") or {}).get("registered"),
                    "module_status": (info.get("registration") or {}).get(
                        "module_status"
                    ),
                    "runtime": (info.get("runtime") or {}).get("status"),
                },
            )

            brief = call(
                client,
                "design_create_brief",
                {
                    "title": "Onboarding flow",
                    "problem": "new users drop off before the first task",
                    "users": "solo founders on mobile",
                    "constraints": "mobile-first, no backend change",
                    "success_metric": "activation rate above 40%",
                },
            )
            payloads["brief"] = brief
            brief_path = _resolve(workdir, brief.get("path", ""))
            check(
                "brief_written",
                brief.get("status") == "ok"
                and brief_path.is_file()
                and brief_path.resolve().is_relative_to(design.resolve())
                and hashlib.sha256(brief_path.read_bytes()).hexdigest()
                == brief.get("sha256")
                and brief.get("review_required") is True
                and brief.get("approved") is False,
                {
                    "artifact_id": brief.get("artifact_id"),
                    "path": brief.get("path"),
                    "sha256": brief.get("sha256"),
                },
            )

            before_missing = len(files())
            missing = call(
                client,
                "design_create_brief",
                {
                    "title": "Onboarding",
                    "problem": "problem",
                    "users": "users",
                    "constraints": "",
                    "success_metric": "metric",
                },
            )
            payloads["brief_missing"] = missing
            check(
                "brief_missing_field_refused",
                missing.get("status") == "error"
                and missing.get("error") == "missing_field"
                and missing.get("missing") == ["constraints"]
                and missing.get("review_required") is True
                and len(files()) == before_missing,
                {"error": missing.get("error"), "missing": missing.get("missing")},
            )

            flow = call(
                client,
                "design_ux_flow_spec",
                {
                    "title": "Signup",
                    "steps": "User opens the app\nUser creates an account",
                    "screens": "Welcome, Home",
                    "brief_id": brief.get("artifact_id", ""),
                },
            )
            payloads["flow"] = flow
            flow_path = _resolve(workdir, flow.get("path", ""))
            check(
                "flow_written_and_resolves_brief",
                flow.get("status") == "ok"
                and flow.get("step_count") == 2
                and flow.get("screen_count") == 2
                and (flow.get("brief") or {}).get("artifact_id")
                == brief.get("artifact_id")
                and (flow.get("brief") or {}).get("sha256") == brief.get("sha256")
                and flow_path.is_file()
                and flow.get("review_required") is True,
                {"artifact_id": flow.get("artifact_id"), "path": flow.get("path")},
            )

            unknown = call(
                client,
                "design_ux_flow_spec",
                {
                    "title": "Signup",
                    "steps": "one step",
                    "brief_id": "design-brief-ghost-00000000",
                },
            )
            payloads["flow_unknown"] = unknown
            check(
                "flow_unknown_brief_refused",
                unknown.get("status") == "error"
                and unknown.get("error") == "missing_artifact"
                and unknown.get("missing") == ["design-brief-ghost-00000000"],
                {"error": unknown.get("error"), "missing": unknown.get("missing")},
            )

            system = call(
                client,
                "design_design_system_spec",
                {
                    "name": "Axis Core",
                    "color_tokens": "bg=#0b0f14\nfg=#f5f7fa",
                    "typography_tokens": "font-sans=Inter",
                    "spacing_tokens": "sm=4px",
                    "radius_tokens": "md=8px",
                    "components": "Button, Input",
                },
            )
            payloads["system"] = system
            system_path = _resolve(workdir, system.get("path", ""))
            check(
                "design_system_written",
                system.get("status") == "ok"
                and system.get("token_counts")
                == {"color": 2, "typography": 1, "spacing": 1, "radius": 1}
                and system.get("component_count") == 2
                and system_path.is_file()
                and system.get("review_required") is True,
                {
                    "artifact_id": system.get("artifact_id"),
                    "counts": system.get("token_counts"),
                },
            )

            screen = call(
                client,
                "design_ui_screen_spec",
                {
                    "screen_name": "Login",
                    "layout": "centered card",
                    "states": "default, loading, empty, error",
                    "responsive": "mobile=360\ntablet=768\ndesktop=1280",
                    "copy_slots": "headline, cta",
                    "system_id": system.get("artifact_id", ""),
                },
            )
            payloads["screen"] = screen
            screen_path = _resolve(workdir, screen.get("path", ""))
            check(
                "screen_written_and_resolves_system",
                screen.get("status") == "ok"
                and screen.get("state_count") == 4
                and screen.get("responsive_count") == 3
                and screen.get("copy_slot_count") == 2
                and (screen.get("system") or {}).get("artifact_id")
                == system.get("artifact_id")
                and (screen.get("system") or {}).get("sha256") == system.get("sha256")
                and screen_path.is_file()
                and screen.get("review_required") is True,
                {"artifact_id": screen.get("artifact_id"), "path": screen.get("path")},
            )

            a11y = call(
                client,
                "design_accessibility_review",
                {
                    "target": screen.get("artifact_id", ""),
                    "findings": "1.4.3|high|contrast 2.9:1 on body text|CTA button",
                },
            )
            payloads["a11y"] = a11y
            a11y_path = _resolve(workdir, a11y.get("path", ""))
            check(
                "accessibility_review_blocks_high",
                a11y.get("status") == "ok"
                and a11y.get("verdict") == "block"
                and a11y.get("severity_counts", {}).get("high") == 1
                and a11y.get("checklist_size") == 18
                and a11y.get("automated_check") is False
                and a11y.get("approved") is False
                and a11y_path.is_file(),
                {
                    "artifact_id": a11y.get("artifact_id"),
                    "verdict": a11y.get("verdict"),
                },
            )

            a11y_empty = call(
                client,
                "design_accessibility_review",
                {"target": screen.get("artifact_id", ""), "findings": ""},
            )
            payloads["a11y_empty"] = a11y_empty
            check(
                "accessibility_no_findings_is_not_a_pass",
                a11y_empty.get("status") == "ok"
                and a11y_empty.get("verdict") == "no_findings_recorded"
                and a11y_empty.get("approved") is False
                and a11y_empty.get("review_required") is True,
                {"verdict": a11y_empty.get("verdict")},
            )

            critique = call(
                client,
                "design_critique",
                {
                    "target": screen.get("artifact_id", ""),
                    "findings": "spacing|medium|off-grid 5px|suggest 8px",
                    "system_id": system.get("artifact_id", ""),
                },
            )
            payloads["critique"] = critique
            critique_path = _resolve(workdir, critique.get("path", ""))
            check(
                "critique_checks_against_design_system",
                critique.get("status") == "ok"
                and critique.get("verdict") == "revise"
                and (critique.get("tokens_checked") or {}).get("sha256")
                == system.get("sha256")
                and critique_path.is_file()
                and critique.get("approved") is False
                and critique.get("review_required") is True,
                {
                    "artifact_id": critique.get("artifact_id"),
                    "verdict": critique.get("verdict"),
                },
            )

            handoff = call(
                client,
                "design_handoff_pack",
                {
                    "work_id": "login-screen",
                    "summary": "Login screen ready for build",
                    "artifact_ids": ",".join(
                        [
                            brief.get("artifact_id", ""),
                            system.get("artifact_id", ""),
                            screen.get("artifact_id", ""),
                            a11y.get("artifact_id", ""),
                            critique.get("artifact_id", ""),
                        ]
                    ),
                },
            )
            payloads["handoff"] = handoff
            handoff_path = _resolve(workdir, handoff.get("path", ""))
            manifest = {
                item.get("artifact_id"): item for item in handoff.get("artifacts") or []
            }
            manifest_hashes_ok = bool(manifest) and all(
                hashlib.sha256(
                    _resolve(workdir, item.get("path", "")).read_bytes()
                ).hexdigest()
                == item.get("sha256")
                for item in manifest.values()
                if _resolve(workdir, item.get("path", "")).is_file()
            )
            check(
                "handoff_written_with_manifest",
                handoff.get("status") == "ok"
                and handoff.get("handoff_to") == "cto"
                and handoff.get("artifact_count") == 5
                and handoff.get("approved") is False
                and handoff.get("published") is False
                and handoff.get("review_required") is True
                and handoff_path.is_file()
                and manifest_hashes_ok
                and set(manifest)
                == {
                    brief.get("artifact_id"),
                    system.get("artifact_id"),
                    screen.get("artifact_id"),
                    a11y.get("artifact_id"),
                    critique.get("artifact_id"),
                },
                {
                    "artifact_id": handoff.get("artifact_id"),
                    "count": handoff.get("artifact_count"),
                    "hashes_ok": manifest_hashes_ok,
                },
            )

            before_handoff_fail = len(files())
            handoff_missing = call(
                client,
                "design_handoff_pack",
                {
                    "work_id": "login-screen",
                    "summary": "missing",
                    "artifact_ids": f"{brief.get('artifact_id')}\ndesign-brief-ghost-00000000",
                },
            )
            payloads["handoff_missing"] = handoff_missing
            check(
                "handoff_missing_artifact_refused",
                handoff_missing.get("status") == "error"
                and handoff_missing.get("error") == "missing_artifact"
                and handoff_missing.get("missing") == ["design-brief-ghost-00000000"]
                and len(files()) == before_handoff_fail,
                {
                    "error": handoff_missing.get("error"),
                    "missing": handoff_missing.get("missing"),
                },
            )

            traversal = call(
                client,
                "design_handoff_pack",
                {
                    "work_id": "login-screen",
                    "summary": "traversal",
                    "artifact_ids": "../../etc/passwd",
                },
            )
            payloads["handoff_traversal"] = traversal
            check(
                "handoff_traversal_refused",
                traversal.get("status") == "error"
                and traversal.get("error") == "invalid_artifact_id"
                and len(files()) == before_handoff_fail,
                {"error": traversal.get("error")},
            )

            final_files = files()
            inside = all(
                path.resolve().is_relative_to(design.resolve()) for path in final_files
            )
            stray = sorted(
                str(path.relative_to(workdir))
                for path in workdir.rglob("*")
                if path.is_file()
                and not path.resolve().is_relative_to(design.resolve())
            )
            check(
                "writes_confined_to_design_root",
                inside and not stray and len(final_files) == 8,
                {
                    "files": len(final_files),
                    "stray": stray,
                    "all_inside": inside,
                },
            )

            reviews = [p for p in final_files if p.name.startswith("a11y-")]
            check(
                "accessibility_files_written_for_both_reviews",
                len(reviews) == 2,
                [p.name for p in reviews],
            )

            every_payload = [
                info,
                brief,
                missing,
                flow,
                unknown,
                system,
                screen,
                a11y,
                a11y_empty,
                critique,
                handoff,
                handoff_missing,
                traversal,
            ]
            check(
                "every_output_requires_human_review",
                all(item.get("review_required") is True for item in every_payload),
                [item.get("review_required") for item in every_payload],
            )
            check(
                "no_tool_reports_approval",
                all(item.get("approved") is not True for item in every_payload),
                [item.get("approved") for item in every_payload],
            )

    except (MCPStdioError, OSError) as exc:
        check("harness_completed", False, f"{type(exc).__name__}: {exc}")

    failed = [item for item in checks if not item["ok"]]
    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stamp": stamp,
        "repo_head": _git_head(),
        "workdir": str(workdir),
        "checks": checks,
        "check_count": len(checks),
        "failed": failed,
        "passed": not failed,
        "payloads": payloads,
    }
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = ROOT / "bus" / "evidence" / day / "design-mcp"
    out.mkdir(parents=True, exist_ok=True)
    body = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    (out / "D2-eval.json").write_text(body, encoding="utf-8")
    (out / "D2-eval.log").write_text(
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


if __name__ == "__main__":
    raise SystemExit(main())

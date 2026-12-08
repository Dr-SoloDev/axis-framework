"""``solocorp`` command line — one server, one tracked first task.

``solocorp`` with no subcommand runs the app server (unchanged). The ``draft``
subcommand exists for Rung 1: a person who just installed the package needs one
task that finishes with a real file on disk, without learning MCP or Python.

It runs the **same** path the app runs — registry → module host → stdio
subprocess → Content MCP tool → verified artifact — and writes a task record
(dept/module/brief/route_reason/artifact path/sha256) exactly like ``POST
/chat``. A CLI success is therefore the same evidence as an app success.

The default module set enables only ``solocorp``, ``central-bus`` and ``cto``;
``content-creator`` starts disabled. ``draft`` therefore reports that clearly
and points at the MCP hub instead of pretending the task ran.

It never publishes and never calls a model unless a provider is configured
(and even then the reply is only displayed/logged, never published).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Sequence

DRAFT_TIMEOUT_S = 120.0
DRAFT_TOOL = "create_content_draft"
CONTENT_MODULE = "content-creator"


def _draft_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solocorp draft",
        description=(
            "Create one Content draft artifact through the Content MCP module "
            "(writes a real file and a task record; never publishes)."
        ),
    )
    parser.add_argument("--title", required=True, help="draft title")
    parser.add_argument("--topic", required=True, help="what the draft is about")
    parser.add_argument(
        "--audience", required=True, help="who the draft is written for"
    )
    parser.add_argument(
        "--type",
        default="article",
        choices=("article", "social_post", "newsletter"),
        help="content type (default: article)",
    )
    parser.add_argument(
        "--campaign",
        default="",
        help="optional campaign id to group versions under",
    )
    parser.add_argument(
        "--estimate",
        action="store_true",
        help="print the pre-run cost estimate and exit without running",
    )
    return parser


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _brief(args: argparse.Namespace) -> str:
    return f"{args.title}\n\n{args.topic}\n\nกลุ่มเป้าหมาย: {args.audience}"


def draft_command(argv: Sequence[str] | None = None) -> int:
    """Run one tracked Content draft; return a process exit code."""

    args = _draft_parser().parse_args(list(argv) if argv is not None else None)

    from axis_mcp import paths
    from axis_mcp.module_host import ModuleHost
    from axis_mcp.module_registry import ModuleRegistry
    from axis_mcp.task_tracking import TaskTracker

    from .cost import estimate_from_store
    from .provider import ProviderStore
    from .runtime import AppRuntime

    brief = _brief(args)

    if args.estimate:
        estimate = estimate_from_store(ProviderStore(), brief)
        print(estimate.get("formatted", "≈ unknown"))
        print("(ประมาณการเท่านั้น — ไม่ได้รันงาน ไม่ได้เรียก provider)")
        return 0

    registry = ModuleRegistry()
    try:
        content = registry.module_config(CONTENT_MODULE)
    except Exception as exc:  # noqa: BLE001 - one clear message, not a traceback
        print(
            f"solocorp draft failed: cannot read module registry: {exc}",
            file=sys.stderr,
        )
        return 1
    status = (content or {}).get("status")
    if status != "enabled":
        print(
            f"solocorp draft failed: {CONTENT_MODULE} is {status or 'missing'} "
            "(it starts disabled in the default module set).",
            file=sys.stderr,
        )
        print(
            "hint: run `solocorp`, open Modules (MCP hub), enable "
            f"{CONTENT_MODULE}, then run `solocorp draft` again.",
            file=sys.stderr,
        )
        return 1
    runtime = AppRuntime(
        registry=registry,
        host=ModuleHost(registry),
        provider=ProviderStore(),
        tracker=TaskTracker(),
    )
    draft_args = {
        "title": args.title,
        "topic": args.topic,
        "target_audience": args.audience,
        "content_type": args.type,
        "campaign_id": args.campaign,
    }
    try:
        pre_estimate = estimate_from_store(runtime.provider, brief)
        print(
            f"estimate: {pre_estimate.get('formatted', '≈ unknown')} "
            "(ประมาณการก่อนรัน)",
            file=sys.stderr,
        )
        turn = runtime.run_ceo_turn(brief, draft_args=draft_args)
    except ValueError as exc:
        print(f"solocorp draft failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - one clear message, not a traceback
        detail = f"{type(exc).__name__}: {exc}"[:800]
        print(f"solocorp draft failed: {detail}", file=sys.stderr)
        print(
            "hint: run `solocorp` and check Modules → content-creator (it starts "
            "disabled in the default module set), or set SOLOCORP_DATA_DIR to a "
            "writable directory.",
            file=sys.stderr,
        )
        return 1
    finally:
        runtime.close()

    task = turn.get("task") or {}
    artifacts = turn.get("artifacts") or []
    provider = turn.get("provider") or {}

    if task.get("status") != "completed" or not artifacts:
        error = turn.get("error") or task.get("error") or {}
        print(
            "solocorp draft failed: "
            f"{error.get('code', 'NO_ARTIFACT')} — {error.get('message', 'no artifact')}",
            file=sys.stderr,
        )
        if error.get("hint"):
            print(f"hint: {error['hint']}", file=sys.stderr)
        return 1

    artifact = Path(artifacts[0]["path"])
    summary: dict[str, Any] = {
        "status": task.get("status"),
        "task_id": task.get("task_id"),
        "tool": DRAFT_TOOL,
        "module": CONTENT_MODULE,
        "filename": artifact.name,
        "bytes": artifacts[0].get("bytes"),
        "data_root": str(paths.data_root()),
        "human_review_required": True,
        "artifact": str(artifact),
        "sha256": artifacts[0].get("sha256") or _sha256(artifact),
        "provider": {
            "state": provider.get("state"),
            "provider": provider.get("provider"),
            "model": provider.get("model"),
            "usage": provider.get("usage"),
            "estimate": provider.get("estimate"),
        },
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _workspace_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solocorp workspace",
        description="Manage the local department data workspace.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser(
        "init",
        help="copy example data files into the workspace (never overwrites by default)",
    )
    init.add_argument(
        "--force",
        action="store_true",
        help="overwrite existing workspace files (warning: replaces your data)",
    )
    return parser


def workspace_command(argv: Sequence[str] | None = None) -> int:
    """Copy package workspace examples; return a process exit code."""

    args = _workspace_parser().parse_args(list(argv) if argv is not None else None)
    if args.command != "init":
        return 2

    from axis_mcp import paths

    source_root = paths.bundled_asset("workspace")
    target_root = paths.workspace_dir()
    if not source_root.is_dir():
        print(
            f"solocorp workspace init failed: templates not found at {source_root}",
            file=sys.stderr,
        )
        return 2
    checkout = paths.checkout_root()
    try:
        cwd_in_repo = bool(checkout) and Path.cwd().resolve().is_relative_to(
            checkout.resolve()
        )
        workspace_is_repo = bool(checkout) and target_root.resolve() == checkout.resolve()
    except OSError:
        cwd_in_repo = workspace_is_repo = False
    if workspace_is_repo and cwd_in_repo:
        print(
            "warning: using the source checkout as the workspace "
            f"({target_root}); set SOLOCORP_DATA_DIR or SOLOCORP_WORKSPACE "
            "to keep data out of the repo",
            file=sys.stderr,
        )
    if args.force:
        print(
            "warning: --force overwrites existing workspace files",
            file=sys.stderr,
        )

    created = 0
    skipped = 0
    overwritten = 0
    sources = sorted(
        path
        for path in source_root.rglob("*")
        if path.is_file()
        and (path.name == "README.md" or ".example." in path.name)
    )
    for source in sources:
        relative = source.relative_to(source_root)
        target = target_root / relative.parent / source.name.replace(".example", "")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            exists = target.exists()
            if exists and not args.force:
                skipped += 1
                print(f"skip  {target}")
                continue
            target.write_bytes(source.read_bytes())
        except OSError as exc:
            print(
                f"solocorp workspace init failed: {target}: {exc}",
                file=sys.stderr,
            )
            return 2
        if exists:
            overwritten += 1
            print(f"force {target}")
        else:
            created += 1
            print(f"create {target}")

    print(
        f"workspace: {target_root}\n"
        f"created={created} skipped={skipped} overwritten={overwritten}"
    )
    return 0


def _evidence_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solocorp evidence",
        description=(
            "Build a reproducible evidence bundle for one completed task "
            "(manifest, task record, artifact copy, hashes, verify.sh)."
        ),
    )
    parser.add_argument("--task", required=True, help="task id (task-<12 hex>)")
    parser.add_argument("--out", required=True, help="output directory for the bundle")
    return parser


def evidence_command(argv: Sequence[str] | None = None) -> int:
    """Create an evidence bundle; return a process exit code."""

    args = _evidence_parser().parse_args(list(argv) if argv is not None else None)

    from .evidence import EvidenceError, build_bundle

    try:
        summary = build_bundle(args.task, args.out)
    except EvidenceError as exc:
        print(f"solocorp evidence failed: {exc.code} — {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"solocorp evidence failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _memory_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solocorp memory",
        description=(
            "Export or import the organization memory (brain, decisions, task "
            "records) as a verified portable bundle. Secrets and private dirs "
            "are never included; an import backs up before it writes."
        ),
    )
    actions = parser.add_subparsers(dest="action", required=True)
    export = actions.add_parser("export", help="write a bundle")
    export.add_argument("--out", required=True, help="output directory (must be empty)")
    export.add_argument("--from", dest="base", help="memory base (default: the data root)")
    importer = actions.add_parser("import", help="restore a bundle")
    importer.add_argument("bundle", help="bundle directory with manifest.json")
    importer.add_argument("--into", dest="base", help="target base (default: the data root)")
    importer.add_argument(
        "--apply",
        action="store_true",
        help="write the files (default is a dry run)",
    )
    return parser


def memory_command(argv: Sequence[str] | None = None) -> int:
    """Export/import the memory bundle; return a process exit code."""

    args = _memory_parser().parse_args(list(argv) if argv is not None else None)

    from axis_mcp import memory_bundle, paths

    base = Path(args.base) if args.base else memory_bundle.memory_base()
    if args.action == "export":
        try:
            manifest = memory_bundle.export_bundle(base, Path(args.out))
        except (ValueError, OSError, RuntimeError) as exc:
            print(f"solocorp memory export failed: {exc}", file=sys.stderr)
            return 1
        print(
            f"exported {manifest['file_count']} files "
            f"({manifest['total_bytes']} bytes) → {args.out}"
        )
        if manifest["excluded"]:
            print("excluded (count): " + json.dumps(manifest["excluded"], ensure_ascii=False))
        for note in manifest["notes"]:
            print(f"note: {note}")
        return 0

    try:
        plan = memory_bundle.plan_import(Path(args.bundle), base)
    except (ValueError, OSError) as exc:
        print(f"solocorp memory import failed: {exc}", file=sys.stderr)
        return 2
    counts = plan["counts"]
    print(
        f"plan: new={counts['new']} changed={counts['changed']} "
        f"identical={counts['identical']} → {base}"
    )
    for action in plan["actions"][:20]:
        print(f"  {action['action']:9} {action['path']}")
    if len(plan["actions"]) > 20:
        print(f"  … {len(plan['actions']) - 20} more")
    if not args.apply:
        print("dry run — pass --apply to write (changed files are backed up first)")
        return 0
    try:
        result = memory_bundle.apply_import(Path(args.bundle), base)
    except (ValueError, OSError) as exc:
        print(f"solocorp memory import failed: {exc}", file=sys.stderr)
        return 2
    print(
        f"applied: written={result['written']} backed_up={result['backed_up']} "
        f"backup={result['backup_dir']}"
    )
    return 0

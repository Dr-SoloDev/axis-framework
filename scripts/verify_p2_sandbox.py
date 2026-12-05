#!/usr/bin/env python3
"""P2 sandbox evidence: 3x sandboxed renders, zero egress, limits verified.

Real-engine runs (Piper + Chromium + FFmpeg) through the P2 launcher chain
``systemd-run MemoryMax=4G CPUQuota=200% + bwrap --unshare-net``. NEVER touches
the production bus: forces SOLOCORP_BUS_ROOT to an isolated directory
(``P2_SANDBOX_ROOT`` or a fresh ``/tmp/opencode/axis-p2-sandbox-<ts>``).

Per run asserts (inside the render audit, measured not claimed):
  1. ``sandbox.launcher_sandbox`` is True (came through the wrapper)
  2. ``sandbox.netns_isolated`` is True (empty /proc/net/* in the netns)
  3. ``sandbox.limits_verified`` is True (cgroup memory.max=4G, cpu.max=200%)
  4. ``egress.egress_peers_outside_loopback == 0`` (zero egress)
  5. run wall time <= 200 s under the limits (CEO P2 option A:
     keep CPUQuota 200%, relax per-run budget 180s -> 200s)
Plus P1 carries: video sha256 identical across 3 runs, per-scene PSNR >= 40 dB
vs golden run 1, every job manifest verified.

Writes ``p2-sandbox-evidence.json`` + ``p2-sandbox-evidence.md`` into the
isolated root. Exit 0 only when every check passes 3/3.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
# The main-checkout .venv ships .pth entries pointing at OTHER checkouts.
# Evict every competing repo root so this harness always tests THIS worktree.
for _entry in list(sys.path):
    try:
        if (
            _entry
            and Path(_entry).resolve() != REPO_ROOT.resolve()
            and (
                Path(_entry, "axis_mcp").is_dir()
                or Path(_entry, "central_bus").is_dir()
            )
        ):
            sys.path.remove(_entry)
    except OSError:
        pass
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_THRESHOLD_DB = 40.0
REPRO_RUNS = 3
PER_RUN_BUDGET_SECONDS = 200.0


def _script_rows() -> str:
    scenes = [
        ("0", "15", "Hook ภาระงานของผู้สร้าง", "คุณเคยรู้สึกไหมว่าต้องแบกงานหลายอย่างไว้คนเดียว?"),
        (
            "15",
            "30",
            "Architecture Control กับ Bus",
            "โซโลคอร์ปโอเอสแยกชั้นสั่งการออกจากชั้นส่งผ่านข้อมูลจริง",
        ),
        (
            "30",
            "45",
            "Departments ทีมงานเสมือน",
            "เปลี่ยนเอไอตัวเดียวให้กลายเป็นทีมงานเสมือนที่มีเจ้าของงานชัดเจน",
        ),
        (
            "45",
            "60",
            "Local Engine ประมวลผลในเครื่อง",
            "สร้างเสียงและภาพด้วยเครื่องมือท้องถิ่นโดยไม่พึ่งคลาวด์",
        ),
        ("60", "75", "Publish Gate มนุษย์ตัดสินใจ", "คุณยังเป็นผู้ตัดสินใจขั้นสุดท้ายก่อนเผยแพร่เสมอ"),
        (
            "75",
            "90",
            "Power of One ก้าวถัดไป",
            "โซโลคอร์ปโอเอสพร้อมให้ผู้สร้างเริ่มต้นจากสิ่งที่สำคัญกับตัวเอง",
        ),
    ]
    rows = [
        f'| {start}-{end}s | {visual} | VO: "{voice}" BGM: local synthetic bed. |'
        for start, end, visual, voice in scenes
    ]
    return "# P2 sandbox\n\n**Duration:** 90 seconds\n\n" + "\n".join(rows) + "\n"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    started = time.time()

    bus_root = Path(
        os.environ.get("P2_SANDBOX_ROOT", "")
        or f"/tmp/opencode/axis-p2-sandbox-{int(time.time())}"
    )
    if bus_root.resolve() == (REPO_ROOT / "central_bus").resolve():
        print("refusing to repro against the production bus", file=sys.stderr)
        return 2
    # F09: pin the whole data root before importing axis_mcp. Forcing only
    # BUS_ROOT left config/evidence able to fall back to a real user dir.
    os.environ["SOLOCORP_DATA_DIR"] = str(bus_root)
    os.environ["SOLOCORP_BUS_ROOT"] = str(bus_root)

    from axis_mcp import bus_store
    from axis_mcp.departments import content_service

    assert (
        Path(content_service.__file__).resolve().is_relative_to(REPO_ROOT.resolve())
    ), f"wrong checkout loaded: {content_service.__file__}"

    tools = content_service._sandbox_tools_available()
    if not (tools["systemd-run"] and tools["bwrap"]):
        print("P2 sandbox tools missing (need systemd-run + bwrap)", file=sys.stderr)
        return 2

    bus_store.BUS_ROOT = bus_root

    campaign_id = "p2-sandbox-6x15"
    content_service.ingest_client_generated_artifact(
        campaign_id,
        "video_script",
        _script_rows(),
        {"client": "p2-harness", "provider": "local", "model": "sandbox"},
    )

    runs: list[dict] = []
    golden_video: str | None = None
    for index in range(1, REPRO_RUNS + 1):
        run_started = time.time()
        result = content_service.render_campaign_media_local(
            campaign_id,
            golden_video=golden_video,
            psnr_threshold_db=DEFAULT_THRESHOLD_DB,
        )
        run_elapsed = round(time.time() - run_started, 1)
        if result["execution_status"] != "completed":
            print(f"run {index} FAILED: {result.get('error')}", file=sys.stderr)
            print(json.dumps(result.get("steps", {}), ensure_ascii=False)[:2000])
            return 1
        sandbox = result.get("sandbox") or {}
        egress = result.get("egress") or {}
        video_path = Path(result["render"]["video"]["path"])
        sha = _sha256(video_path)
        checks = {
            "launcher_sandbox": bool(sandbox.get("launcher_sandbox")),
            "netns_isolated": bool(sandbox.get("netns_isolated")),
            "limits_verified": bool(sandbox.get("limits_verified")),
            "zero_egress": int(egress.get("egress_peers_outside_loopback", -1)) == 0,
            "within_200s": run_elapsed <= PER_RUN_BUDGET_SECONDS,
        }
        runs.append(
            {
                "run": index,
                "job_id": result["job_id"],
                "video_path": str(video_path),
                "video_sha256": sha,
                "video_bytes": video_path.stat().st_size,
                "elapsed_seconds": run_elapsed,
                "memory_max": sandbox.get("memory_max"),
                "cpu_max": sandbox.get("cpu_max"),
                "egress_peers": egress.get("egress_peers_outside_loopback"),
                "psnr_report": result.get("psnr_report", []),
                "manifest_sha256": (result.get("manifest") or {}).get(
                    "manifest_sha256"
                ),
                "manifest_files": len((result.get("manifest") or {}).get("files", [])),
                "sandbox_checks": checks,
                "sandbox_ok": all(checks.values()),
            }
        )
        print(
            f"run {index}: job={result['job_id']} sha={sha[:16]}… "
            f"elapsed={run_elapsed}s sandbox_ok={runs[-1]['sandbox_ok']} {checks}",
            flush=True,
        )
        if golden_video is None:
            golden_video = str(video_path)

    sha_values = {run["video_sha256"] for run in runs}
    sha_match = len(sha_values) == 1
    psnr_ok = all(
        (scene.get("pass") is True)
        and (
            scene.get("psnr_db") == "inf"
            or scene.get("psnr_db", 0) >= DEFAULT_THRESHOLD_DB
        )
        for run in runs[1:]
        for scene in run["psnr_report"]
    ) and all(len(run["psnr_report"]) == 6 for run in runs[1:])
    manifest_ok = all(
        run["manifest_sha256"] and run["manifest_files"] > 0 for run in runs
    )
    sandbox_ok = all(run["sandbox_ok"] for run in runs)
    verdict = (
        "PASS" if (sha_match and psnr_ok and manifest_ok and sandbox_ok) else "FAIL"
    )

    evidence = {
        "schema_version": 1,
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "bus_root": str(bus_root),
        "campaign_id": campaign_id,
        "threshold_db": DEFAULT_THRESHOLD_DB,
        "per_run_budget_seconds": PER_RUN_BUDGET_SECONDS,
        "video_sha256_match_3_3": sha_match,
        "psnr_ge_40db_all_scenes": psnr_ok,
        "manifest_verified_3_3": manifest_ok,
        "sandbox_3_3": sandbox_ok,
        "verdict": verdict,
        "elapsed_seconds": round(time.time() - started, 1),
        "runs": runs,
    }
    (bus_root / "p2-sandbox-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        f"# P2 sandbox evidence — {verdict}",
        "",
        f"- bus_root: `{bus_root}` (isolated, never production)",
        f"- launcher: systemd-run MemoryMax=4G CPUQuota=200% + bwrap --unshare-net",
        f"- sandbox 3/3 (launcher + netns_isolated + limits_verified): **{sandbox_ok}**",
        f"- zero egress 3/3 (peers outside 127.0.0.1 = 0): **{all(r['egress_peers'] == 0 for r in runs)}**",
        f"- video sha 3/3 match: **{sha_match}** (`{next(iter(sha_values))[:16]}…`, n={len(sha_values)})",
        f"- PSNR ≥ {DEFAULT_THRESHOLD_DB:g} dB every scene (runs 2-3 vs golden run 1): **{psnr_ok}**",
        f"- manifest verified 3/3: **{manifest_ok}**",
        f"- per-run ≤ {PER_RUN_BUDGET_SECONDS:g}s under limits: **{all(r['elapsed_seconds'] <= PER_RUN_BUDGET_SECONDS for r in runs)}**",
        f"- total elapsed: {evidence['elapsed_seconds']}s",
        "",
        "| run | job_id | sha16 | elapsed | mem.max | cpu.max | egress | sandbox | psnr |",
        "|:--|:--|:--|:--|:--|:--|:--|:--|:--|",
    ]
    for run in runs:
        scenes = (
            ",".join(str(scene.get("psnr_db", "?")) for scene in run["psnr_report"])
            or "golden-maker"
        )
        lines.append(
            f"| {run['run']} | `{run['job_id']}` | `{run['video_sha256'][:16]}` "
            f"| {run['elapsed_seconds']}s | {run['memory_max']} | `{run['cpu_max']}` "
            f"| {run['egress_peers']} | {run['sandbox_ok']} | {scenes} |"
        )
    (bus_root / "p2-sandbox-evidence.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    print(
        f"verdict: {verdict} (sha={sha_match} psnr={psnr_ok} manifest={manifest_ok} sandbox={sandbox_ok})"
    )
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

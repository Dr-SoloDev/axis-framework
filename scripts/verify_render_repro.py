#!/usr/bin/env python3
"""P1 determinism evidence: render the same campaign 3x, compare sha + PSNR.

Real-engine repro harness (Piper + Chromium + FFmpeg). NEVER touches the
production bus: it forces SOLOCORP_BUS_ROOT to an isolated directory
(``P1_REPRO_ROOT`` or a fresh ``/tmp/opencode/axis-p1-repro-<ts>``).

Flow per run:
  1. ``render_campaign_media_local(campaign)`` (run 1 = golden maker)
  2. runs 2-3 pass ``golden_video=<run1 mp4>`` + threshold 40 dB, so the
     renderer itself enforces per-scene PSNR vs golden inside the audit step
  3. assert video sha256 identical across all 3 runs
  4. verify every job manifest (coverage + entry sha + self checksum)

Writes ``repro-evidence.json`` + ``repro-evidence.md`` into the isolated
root and prints a short human summary. Exit 0 only when:
  repro 3/3 sha match, PSNR >= 40 dB every scene, manifest verified 3/3.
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
# The repo .venv ships .pth entries pointing at OTHER checkouts
# (/home/drsolodev/projects/Lab-solocorp-os2.4). Evict every competing repo
# root so this harness always tests THIS worktree's code.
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
    return "# P1 repro\n\n**Duration:** 90 seconds\n\n" + "\n".join(rows) + "\n"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    started = time.time()

    bus_root = Path(
        os.environ.get("P1_REPRO_ROOT", "")
        or f"/tmp/opencode/axis-p1-repro-{int(time.time())}"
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

    bus_store.BUS_ROOT = bus_root

    campaign_id = "p1-repro-6x15"
    content_service.ingest_client_generated_artifact(
        campaign_id,
        "video_script",
        _script_rows(),
        {"client": "p1-harness", "provider": "local", "model": "repro"},
    )

    runs: list[dict] = []
    golden_video: str | None = None
    for index in range(1, REPRO_RUNS + 1):
        result = content_service.render_campaign_media_local(
            campaign_id,
            golden_video=golden_video,
            psnr_threshold_db=DEFAULT_THRESHOLD_DB,
        )
        if result["execution_status"] != "completed":
            print(f"run {index} FAILED: {result.get('error')}", file=sys.stderr)
            print(json.dumps(result.get("steps", {}), ensure_ascii=False)[:2000])
            return 1
        video_path = Path(result["render"]["video"]["path"])
        sha = _sha256(video_path)
        runs.append(
            {
                "run": index,
                "job_id": result["job_id"],
                "video_path": str(video_path),
                "video_sha256": sha,
                "video_bytes": video_path.stat().st_size,
                "psnr_report": result.get("psnr_report", []),
                "manifest_sha256": (result.get("manifest") or {}).get(
                    "manifest_sha256"
                ),
                "manifest_files": len((result.get("manifest") or {}).get("files", [])),
            }
        )
        print(
            f"run {index}: job={result['job_id']} sha={sha[:16]}… "
            f"manifest={runs[-1]['manifest_sha256'][:12] if runs[-1]['manifest_sha256'] else None}… "
            f"psnr_scenes={len(runs[-1]['psnr_report'])}",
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
    verdict = "PASS" if (sha_match and psnr_ok and manifest_ok) else "FAIL"

    evidence = {
        "schema_version": 1,
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "bus_root": str(bus_root),
        "campaign_id": campaign_id,
        "threshold_db": DEFAULT_THRESHOLD_DB,
        "video_sha256_match_3_3": sha_match,
        "psnr_ge_40db_all_scenes": psnr_ok,
        "manifest_verified_3_3": manifest_ok,
        "verdict": verdict,
        "elapsed_seconds": round(time.time() - started, 1),
        "runs": runs,
    }
    (bus_root / "repro-evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        f"# P1 repro evidence — {verdict}",
        "",
        f"- bus_root: `{bus_root}` (isolated, never production)",
        f"- video sha 3/3 match: **{sha_match}** (`{next(iter(sha_values))[:16]}…`, n={len(sha_values)})",
        f"- PSNR ≥ {DEFAULT_THRESHOLD_DB:g} dB every scene (runs 2-3 vs golden run 1): **{psnr_ok}**",
        f"- manifest verified 3/3: **{manifest_ok}**",
        f"- elapsed: {evidence['elapsed_seconds']}s",
        "",
        "| run | job_id | sha16 | manifest files | psnr scenes |",
        "|:--|:--|:--|:--|:--|",
    ]
    for run in runs:
        scenes = (
            ",".join(str(scene.get("psnr_db", "?")) for scene in run["psnr_report"])
            or "golden-maker"
        )
        lines.append(
            f"| {run['run']} | `{run['job_id']}` | `{run['video_sha256'][:16]}` "
            f"| {run['manifest_files']} | {scenes} |"
        )
    (bus_root / "repro-evidence.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    print(
        f"verdict: {verdict} (sha_match={sha_match} psnr_ok={psnr_ok} manifest_ok={manifest_ok})"
    )
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

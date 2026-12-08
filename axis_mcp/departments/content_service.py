"""Content Creator domain logic shared by MCP adapters and future clients."""

from __future__ import annotations

import base64
import binascii
import errno
import os
import shutil
import tempfile
import time
import hashlib
import json
import logging
import math
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4

try:
    import fcntl
except ImportError:  # pragma: no cover - exercised on Windows
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - exercised on POSIX
    msvcrt = None  # type: ignore[assignment]

from dotenv import load_dotenv
from axis_mcp.bus_store import (
    MAX_PAYLOAD_BYTES,
    as_json,
    fetch_from_bus,
    list_department_bus,
    submit_bytes_to_bus,
    submit_to_bus,
)
from axis_mcp import bus_store
from axis_mcp import paths
from solocorp_skills.redact import gate_report_md, publish_gate, redact

ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)
# Read-only repo material. A checkout reads the live file; an installed package
# reads the copy shipped in the wheel (axis_mcp/assets) — see axis_mcp.paths.
PROFILE_PATH = paths.asset_path("profiles/15-content-creator/SOUL.md")
BRAND_GUIDELINES_PATH = paths.asset_path("docs/brand/BRAND-GUIDELINES-v1.md")
DEPARTMENT = "content"
CONTENT_TYPES = {"article", "social_post", "newsletter"}
CLIENT_GENERATED_ARTIFACT_TYPES = {
    "article",
    "draft",
    "social_post",
    "newsletter",
    "video_script",
    "visual_prompt",
    "voiceover_transcript",
    "audio_cue_sheet",
}
PRIMARY_CONTENT_ARTIFACT_TYPES = {
    "draft",
    "article",
    "social_post",
    "newsletter",
    "video_script",
    "voiceover_transcript",
}
VOICEOVER_MODELS = {"eleven_v4"}
MAX_VOICEOVER_CHARACTERS = 2_000
SPECIALISTS = (
    {
        "id": "copywriter-kawee",
        "name": "กวี",
        "role": "Copywriter & Narrative Architect",
    },
    {
        "id": "scriptwriter-film",
        "name": "ฟิล์ม",
        "role": "Video Script & Storyboard Director",
    },
    {
        "id": "visual-designer-art",
        "name": "อาร์ต",
        "role": "Visual Concept & Prompt Architect",
    },
    {
        "id": "audio-designer-sound",
        "name": "ซาวด์",
        "role": "Sound Design, SFX & Lip-Sync Architect",
    },
    {
        "id": "content-analyst-ink",
        "name": "อิงค์",
        "role": "Content Strategist & Publish Gate Manager",
    },
)
LIFECYCLE_STATES = {
    "scaffold",
    "client_generated",
    "llm_generated",
    "human_edited",
    "review_required",
    "approved",
}
# Round-2 rights/source flows (ADR-style: design, not copy).
# - rights_origin: synthetic_internal = fully synthetic local pipeline
#   (Piper TTS + FFmpeg synthetic visuals, no external image/music/footage).
#   External/mixed MUST supply license_proof + human confirmed_by.
# - source verification = auto-check (URL+quote / repo_path exists+mention)
#   AND human confirm flag pinned to the exact campaign version.
RIGHTS_ORIGINS = {"synthetic_internal", "external", "mixed"}
RIGHTS_AUTO_ELIGIBLE_TYPES = {
    "video_script",
    "visual_prompt",
    "audio_cue_sheet",
    "voice_lipsync_config",
    "local_media_render_job",
    "local_media_render_result",
    "draft",
    "article",
    "social_post",
    "newsletter",
    "voiceover_transcript",
}
RIGHTS_EXTERNAL_ONLY_TYPES = {"voiceover_audio"}
FFMPEG_SCHEMA_VERSION = "2.17.1"
FFMPEG_MAX_OPERATIONS = 12
FFMPEG_MAX_RESULT_BYTES = 64 * 1024
FF_TRACKING_REPOSITORY = "https://github.com/mrsarac/ff-tracking"
FF_TRACKING_FPS = 30
FF_TRACKING_SCENE_FRAMES = 15
FF_TRACKING_MAX_SCENES = 120
FF_TRACKING_PALETTES = {"Paper", "Thermal", "Mono", "Phosphor", "Amber", "Navy", "Neon"}
FF_TRACKING_KINDS = {"Cursor", "Typing", "Collapse", "Done"}
FF_TRACKING_CAMERA_DEFAULTS: dict[str, float] = {
    "tilt_x": 0.25,
    "tilt_y": -0.2,
    "roll": 0.0,
    "zoom_start": 2.0,
    "zoom_end": 2.2,
    "pan_x": 0.0,
    "pan_y": 0.0,
    "blur": 1.0,
    "shake": 0.0,
}
LOCAL_SCENE_ROW = re.compile(
    r'^\|\s*(\d+)\s*-\s*(\d+)s\s*\|\s*([^|]+?)\s*\|\s*VO:\s*"([^"]+)"',
    re.MULTILINE,
)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "black-forest-labs/flux-3-image-klein"
OPENROUTER_COST_USD = 0.008
OPENROUTER_TIMEOUT_SECONDS = 90
OPENROUTER_DOWNLOAD_TIMEOUT_SECONDS = 60
IMAGE_MAX_PROMPT_CHARS = 2_000
IMAGE_MAX_RESPONSE_BYTES = 32 * 1024 * 1024
IMAGE_FORMATS = {"jpeg", "png", "webp"}
IMAGE_RESOLUTIONS = {"1K", "2K", "4K"}
_IMAGE_EXT_BY_FORMAT = {"jpeg": "jpg", "png": "png", "webp": "webp"}
_IMAGE_MIME_BY_FORMAT = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}

# NVIDIA NIM (default provider for generate_image).
# Live-verified by CEO dispatch (see task brief): HTTP 200, finishReason SUCCESS,
# returned bytes are always JPEG (header ffd8ffe0) regardless of requested flag.
NVIDIA_NIM_URL = (
    "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux-3-image-klein"
)
NVIDIA_NIM_MODEL = "black-forest-labs/flux-3-image-klein"
NVIDIA_NIM_TIMEOUT_SECONDS = 110  # single attempt, no retries (cost safety)
NVIDIA_NIM_STEPS_DEFAULT = 16  # vendor parameter default
NVIDIA_NIM_MAX_REFERENCE_IMAGES = 10
NVIDIA_ASPECT_TO_WIDTH_HEIGHT = {
    # aspect_ratio -> closest supported (width, height) on the NIM endpoint
    "1:1": (1024, 1024),
    "4:3": (1360, 1024),
    "3:4": (1024, 1360),
    "3:2": (1536, 1024),
    "2:3": (1024, 1536),
    "16:9": (1820, 1024),
    "9:16": (1024, 1820),
}
NVIDIA_LICENSE_NOTE = (
    "FLUX.3 Klein non-commercial default (FLUX Kommunity v1.0); "
    "commercial use allowed for Qualifying Users under USD 5M annual revenue"
)

# Pinned subset of the installed ffmpeg-skill 2.17.1 tools/list schema.
# Raw argv and arbitrary tool arguments are intentionally not accepted.
_FFMPEG_ARGUMENTS: dict[str, dict[str, Any]] = {
    "probe": {
        "inputs": "paths",
        "analyze": "boolean",
        "compact": "boolean",
        "field": "string",
        "json_brief": "boolean",
    },
    "check": {
        "input": "path",
        "aspect": "string",
        "content": "boolean",
        "dry_run": "boolean",
        "fast": "boolean",
        "json_brief": "boolean",
        "lufs": "number",
        "max_duration": "number",
        "max_mb": "number",
        "no_loudness": "boolean",
        "platform": "platform",
        "tp": "number",
    },
    "cut": {
        "input": "path",
        "output": "path",
        "start": "string",
        "end": "string",
        "duration": "string",
        "accurate": "boolean",
        "dry_run": "boolean",
        "fast": "boolean",
        "overwrite": "boolean",
        "codec": "codec",
        "preset": "preset",
        "quality": "integer",
    },
    "silence": {
        "input": "path",
        "output": "path",
        "threshold": "number",
        "min_silence": "number",
        "min_keep": "number",
        "margin": "number",
        "max_cuts": "integer",
        "dry_run": "boolean",
        "fast": "boolean",
        "overwrite": "boolean",
        "quality": "integer",
    },
    "loudness": {
        "input": "path",
        "output": "path",
        "lufs": "number",
        "tp": "number",
        "lra": "number",
        "measure_only": "boolean",
        "dry_run": "boolean",
        "fast": "boolean",
        "overwrite": "boolean",
    },
    "fit": {
        "input": "path",
        "output": "path",
        "aspect": "string",
        "fit": "fit",
        "width": "integer",
        "height": "integer",
        "crop_x": "number",
        "crop_y": "number",
        "dry_run": "boolean",
        "fast": "boolean",
        "overwrite": "boolean",
        "codec": "codec",
        "quality": "integer",
    },
    "caption": {
        "input": "path",
        "output": "path",
        "language": "string",
        "platform": "platform",
        "mode": "caption_mode",
        "position": "position",
        "size": "integer",
        "bold": "boolean",
        "box": "boolean",
        "karaoke": "boolean",
        "dry_run": "boolean",
        "overwrite": "boolean",
    },
    "look": {
        "input": "path",
        "output": "path",
        "tiles": "string",
        "width": "integer",
        "at": "strings",
        "no_timecode": "boolean",
        "ink": "boolean",
        "dry_run": "boolean",
        "overwrite": "boolean",
    },
}
_FFMPEG_REQUIRED_ARGUMENTS = {
    "probe": {"inputs"},
    "check": {"input"},
    "cut": {"input", "output"},
    "silence": {"input", "output"},
    "loudness": {"input"},
    "fit": {"input", "output"},
    "caption": {"input", "output"},
    "look": {"input", "output"},
}
_FFMPEG_ENUMS = {
    "codec": {"h264", "hevc", "av1", "prores"},
    "preset": {
        "ultrafast",
        "superfast",
        "veryfast",
        "faster",
        "fast",
        "medium",
        "slow",
        "slower",
        "veryslow",
        "placebo",
    },
    "fit": {"pad", "crop", "blur"},
    "caption_mode": {"burn", "mux"},
    "position": {
        "bottom",
        "bottom-left",
        "bottom-right",
        "center",
        "top",
        "top-left",
        "top-right",
    },
    "platform": {
        "broadcast",
        "custom",
        "facebook",
        "fb",
        "ig",
        "instagram",
        "linkedin",
        "podcast",
        "reels",
        "shorts",
        "tiktok",
        "twitter",
        "x",
        "youtube",
        "youtube-shorts",
        "yt",
        "yt-shorts",
    },
}


class ContentServiceError(ValueError):
    """A user-correctable content request error."""


def _required(value: str, label: str) -> str:
    value = str(value or "").strip()
    if not value:
        raise ContentServiceError(f"{label} is required")
    if len(value) > 2_000:
        raise ContentServiceError(f"{label} is too long (maximum 2,000 characters)")
    return value


#: Longest artifact-slug we generate. Filenames add a timestamp and extension.
SLUG_MAX_LENGTH = 60


def _legacy_slugify(value: str, fallback: str = "content") -> str:
    """The pre-2026-12-05 slug, kept for persisted campaign identity keys.

    Campaign keys are embedded in manifest filenames and JSON. They are stable
    identifiers, not display names: changing this function would orphan every
    campaign whose id contains Thai combining marks, so ``_campaign_identity``
    keeps calling this exact implementation.
    """

    value = unicodedata.normalize("NFKC", str(value or "").strip().lower())
    value = re.sub(r"[^\w\-]+", "-", value, flags=re.UNICODE)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value[:64] or fallback


def _is_slug_char(ch: str) -> bool:
    """Characters allowed verbatim in a new artifact slug.

    Thai block (letters **and** combining marks), digits, ``-``/``_`` and Latin
    letters survive; everything else becomes a separator.
    """

    if ch in "-_" or ch.isdigit():
        return True
    if "\u0e00" <= ch <= "\u0e7f":  # Thai block, including Mn marks
        return True
    return ch.isalpha() and unicodedata.name(ch, "").startswith("LATIN")


def _truncate_slug(value: str, limit: int) -> str:
    """Truncate by character count without splitting a combining-mark cluster."""

    if len(value) <= limit:
        return value
    clusters: list[str] = []
    for ch in value:
        if clusters and unicodedata.category(ch).startswith("M"):
            clusters[-1] += ch
        else:
            clusters.append(ch)
    kept: list[str] = []
    length = 0
    for cluster in clusters:
        if length + len(cluster) > limit:
            break
        kept.append(cluster)
        length += len(cluster)
    return "".join(kept)


def slugify(
    value: str, fallback: str = "content", *, limit: int = SLUG_MAX_LENGTH
) -> str:
    """Create a filename-safe slug that retains Thai sara and tone marks.

    Rule (2026-12-05): normalize NFC, keep Thai characters, digits, Latin
    letters plus ``-``/``_``, and collapse every other run to one ``-``.
    Truncation is cluster-aware so ``ั``/``้`` never lose their base character.
    Callers that need ``task-<id>`` on empty input pass ``fallback=""`` and add
    their own deterministic id (see :func:`_asset_task_id`).
    """

    text = unicodedata.normalize("NFC", str(value or "").strip().lower())
    normalized = "".join(ch if _is_slug_char(ch) else "-" for ch in text)
    result = re.sub(r"-{2,}", "-", normalized).strip("-_")
    # A title that starts with a Thai mark renders as an invisible filename;
    # treat marks without a base character as empty and use the fallback.
    while result and unicodedata.category(result[0]).startswith("M"):
        result = result[1:]
    result = _truncate_slug(result, limit).strip("-_")
    return result or fallback


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _campaign_identity(campaign_id: str) -> tuple[str, str]:
    original = _required(campaign_id, "campaign_id")
    # Legacy slug on purpose: persisted campaign keys must not move when the
    # display-filename slug learns Thai combining marks.
    normalized = _legacy_slugify(original)
    if len(normalized) > 42:
        suffix = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:8]
        normalized = f"{normalized[:33]}-{suffix}"
    return normalized, original


@contextmanager
def _campaign_lock(campaign_key: str) -> Iterator[None]:
    directory = bus_store.BUS_ROOT / DEPARTMENT
    directory.mkdir(parents=True, exist_ok=True)
    lock_path = directory / f".{campaign_key}.lock"
    with lock_path.open("a+b") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            lock_backend = "fcntl"
        elif msvcrt is not None:
            # msvcrt locks work on an empty file (region may extend past EOF);
            # never write before acquiring — byte-range locks are mandatory on
            # Windows, so a pre-lock write would fail while a peer holds it.
            while True:
                handle.seek(0)
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    lock_backend = "msvcrt"
                    break
                except OSError as exc:
                    if exc.errno not in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}:
                        raise
                    time.sleep(0.05)
        else:
            raise ContentServiceError(
                "cross-process campaign locking is unsupported on this platform"
            )
        try:
            yield
        finally:
            if lock_backend == "fcntl":
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            else:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


LOCAL_RENDER_LOCK_NAME = ".local_render.lock"
LOCAL_RENDER_QUEUE_DIRNAME = ".local_render_queue"
LOCAL_RENDER_QUEUE_TIMEOUT_SECONDS = 3600.0


def _mutex_acquire_nb(handle) -> bool:
    if fcntl is not None:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}:
                return False
            raise
        return True
    if msvcrt is not None:  # pragma: no cover - exercised on Windows
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            if exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}:
                return False
            raise
        return True
    raise ContentServiceError("local render locking is unsupported on this platform")


def _mutex_release(handle) -> None:
    if fcntl is not None:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    elif msvcrt is not None:  # pragma: no cover - exercised on Windows
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def _ticket_owner_alive(ticket: Path) -> bool:
    try:
        info = json.loads(ticket.read_text(encoding="utf-8"))
        pid = int(info.get("pid", -1))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return True  # unreadable ticket: never reap, wait it out (timeout bounds it)
    if pid <= 0:
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


@contextmanager
def _local_render_queue_lock(
    timeout_seconds: float = LOCAL_RENDER_QUEUE_TIMEOUT_SECONDS,
) -> Iterator[None]:
    """FIFO queue: concurrent local renders serialize in ticket order (P1).

    P0 failed fast with "another local render in progress" — a second caller
    lost its work. P1 hands each caller a sequenced ticket and runs them one
    at a time in ticket order, so N concurrent jobs all complete and none
    sees the fail-fast error. Only the ticket holder at the head of the
    queue attempts the mutex; everyone else sleeps. A caller that cannot
    start within ``timeout_seconds`` raises instead of waiting forever, and
    tickets from dead processes are reaped so a crash cannot wedge the queue.
    """

    try:
        timeout = float(timeout_seconds)
    except (TypeError, ValueError):
        raise ContentServiceError(
            "queue_timeout_seconds must be a number of seconds"
        ) from None
    if not math.isfinite(timeout) or timeout <= 0:
        raise ContentServiceError("queue_timeout_seconds must be positive")
    directory = bus_store.BUS_ROOT / DEPARTMENT
    directory.mkdir(parents=True, exist_ok=True)
    queue_dir = directory / LOCAL_RENDER_QUEUE_DIRNAME
    queue_dir.mkdir(parents=True, exist_ok=True)
    lock_path = directory / LOCAL_RENDER_LOCK_NAME
    deadline = time.monotonic() + timeout
    # Take a sequenced ticket under the mutex (short critical section).
    # Non-blocking retries so even this step respects the timeout when an
    # external holder (or a stale lock) pins the mutex.
    seq: int | None = None
    while seq is None:
        with lock_path.open("a+b") as mutex:
            if _mutex_acquire_nb(mutex):
                try:
                    counter_path = queue_dir / "counter"
                    try:
                        seq = int(
                            counter_path.read_text(encoding="utf-8").strip() or "0"
                        )
                    except (OSError, ValueError):
                        seq = 0
                    seq += 1
                    counter_path.write_text(str(seq), encoding="utf-8")
                finally:
                    _mutex_release(mutex)
            elif time.monotonic() >= deadline:
                raise ContentServiceError(
                    f"local render queue wait timed out after {timeout:g}s; "
                    "another render is still holding the worker"
                )
            else:
                time.sleep(0.05)
    ticket = queue_dir / f"{seq:010d}-{uuid4().hex[:8]}-{os.getpid()}.ticket"
    ticket.write_text(
        json.dumps({"pid": os.getpid(), "seq": seq, "created_at": _now()}),
        encoding="utf-8",
    )
    try:
        while True:
            # Queue order is the zero-padded sequence prefix in the ticket
            # name (assigned under the mutex), so plain name sort is FIFO.
            tickets = sorted(queue_dir.glob("*.ticket"), key=lambda item: item.name)
            for other in tickets:
                if other == ticket:
                    continue
                try:
                    age = time.time() - other.stat().st_mtime
                except OSError:
                    continue
                if age > 5.0 and not _ticket_owner_alive(other):
                    try:
                        other.unlink()
                    except OSError:
                        pass
            tickets = sorted(queue_dir.glob("*.ticket"), key=lambda item: item.name)
            if tickets and tickets[0] == ticket:
                with lock_path.open("a+b") as mutex:
                    if _mutex_acquire_nb(mutex):
                        try:
                            yield
                        finally:
                            _mutex_release(mutex)
                        return
            if time.monotonic() >= deadline:
                raise ContentServiceError(
                    f"local render queue wait timed out after {timeout:g}s; "
                    "another render is still holding the worker"
                )
            time.sleep(0.1)
    finally:
        try:
            ticket.unlink()
        except OSError:
            pass


def _validated_fallback(value: str | None, *, allowed: set[str], label: str) -> str:
    if value is None or value == "abort":
        return "abort"
    if value in allowed:
        return value
    raise ContentServiceError(
        f"{label} must be one of: abort, {', '.join(sorted(allowed))}"
    )


def _load_campaign(campaign_key: str) -> dict[str, Any] | None:
    prefix = f"campaign-{campaign_key}-manifest_"
    snapshots: list[dict[str, Any]] = []
    for item in list_department_bus(DEPARTMENT)["files"]:
        filename = item["filename"]
        if not filename.startswith(prefix) or not filename.endswith(".json"):
            continue
        raw = fetch_from_bus(DEPARTMENT, filename)["content"]
        try:
            snapshot = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ContentServiceError("campaign manifest is not valid JSON") from exc
        if snapshot.get("campaign_key") == campaign_key:
            snapshots.append(snapshot)
    if not snapshots:
        return None
    return max(
        snapshots,
        key=lambda item: (int(item.get("revision", 0)), item.get("updated_at", "")),
    )


def _save_campaign(campaign: dict[str, Any]) -> dict[str, Any]:
    campaign["revision"] = int(campaign.get("revision", 0)) + 1
    campaign["updated_at"] = _now()
    task_id = f"campaign-{campaign['campaign_key']}-manifest"
    result = submit_to_bus(
        DEPARTMENT,
        task_id[:64],
        json.dumps(campaign, ensure_ascii=False, sort_keys=True, indent=2),
        "json",
    )
    return {"filename": result["filename"], "path": result["path"]}


def _validated_source_references(
    source_references: list[str] | None,
) -> list[str] | None:
    if source_references is None:
        return None
    if not isinstance(source_references, list) or len(source_references) > 30:
        raise ContentServiceError(
            "source_references must be a list of at most 30 strings"
        )
    references: list[str] = []
    for reference in source_references:
        if not isinstance(reference, str):
            raise ContentServiceError("each source reference must be text")
        value = reference.strip()
        if not value or len(value) > 500:
            raise ContentServiceError("source references must contain 1-500 characters")
        if value not in references:
            references.append(value)
    return references


def _validated_provenance(provenance: Any) -> dict[str, str | None]:
    if not isinstance(provenance, dict):
        raise ContentServiceError("provenance must be an object")
    allowed = {"client", "provider", "model"}
    unknown = set(provenance) - allowed
    if unknown:
        raise ContentServiceError(
            f"unsupported provenance fields: {', '.join(sorted(map(str, unknown)))}"
        )

    secret_pattern = re.compile(
        r"(?i)(?:\b(?:sk|ccsk|ghp|xox[baprs])-[-A-Za-z0-9_]{12,}|\bbearer\s+\S+)"
    )
    result: dict[str, str | None] = {}
    for field, max_length in (("client", 80), ("provider", 80), ("model", 120)):
        raw = provenance.get(field)
        if raw is None and field != "client":
            result[field] = None
            continue
        if not isinstance(raw, str):
            raise ContentServiceError(f"provenance.{field} must be text")
        value = _required(raw, f"provenance.{field}")
        if len(value) > max_length or "\n" in value or "\r" in value:
            raise ContentServiceError(
                f"provenance.{field} must be a single-line identifier of at most {max_length} characters"
            )
        if secret_pattern.search(value):
            raise ContentServiceError(
                f"provenance.{field} looks like a credential; credentials must not be sent to MCP"
            )
        result[field] = value
    return result


def _merge_references(*groups: list[str]) -> list[str]:
    merged: list[str] = []
    for group in groups:
        for reference in group:
            if reference not in merged:
                merged.append(reference)
    return merged


def _asset_task_id(campaign_id: str | None, artifact_type: str, label: str) -> str:
    slug = slugify(label, fallback="")
    if not slug:
        digest = hashlib.sha256(str(label or "").encode("utf-8")).hexdigest()[:12]
        slug = f"task-{digest}"
    if not campaign_id:
        return slug
    campaign_key, _ = _campaign_identity(campaign_id)
    prefix = f"campaign-{campaign_key}-{artifact_type}-"
    budget = max(1, 64 - len(prefix))
    return f"{prefix}{_truncate_slug(slug, budget).rstrip('-')}"[:64].rstrip("-")


def _source_reference_section(source_references: list[str] | None) -> str:
    references = source_references or []
    if references:
        lines = ["## Source References", ""]
        lines.extend(f"- {reference}" for reference in references)
        lines.extend(["", "> User-supplied references; independently unverified."])
    else:
        lines = [
            "## Source References",
            "",
            "- None supplied; factual claims remain unverified.",
        ]
    return "\n".join(lines) + "\n"


def _brand_guidelines_context() -> str:
    try:
        source = BRAND_GUIDELINES_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        raise ContentServiceError(
            f"approved brand guidelines could not be read: {BRAND_GUIDELINES_PATH}"
        ) from exc

    sections: list[str] = []
    for title in ("Brand Foundation", "Voice & Tone"):
        heading = re.search(rf"(?m)^## \d+\. {re.escape(title)}\s*$", source)
        if heading is None:
            raise ContentServiceError(
                f"brand guidelines are missing the {title} section"
            )
        following = re.search(r"(?m)^## \d+\. ", source[heading.end() :])
        end = heading.end() + following.start() if following else len(source)
        sections.append(source[heading.start() : end].strip())
    return "Source: docs/brand/BRAND-GUIDELINES-v1.md\n\n" + "\n\n".join(sections)


def _store_assets(
    campaign_id: str | None,
    assets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Write artifact payloads and append one versioned campaign snapshot."""

    if not campaign_id:
        results = []
        for asset in assets:
            if asset["lifecycle_state"] not in LIFECYCLE_STATES:
                raise ContentServiceError("unsupported artifact lifecycle state")
            writer = submit_bytes_to_bus if asset.get("binary") else submit_to_bus
            result = writer(
                DEPARTMENT, asset["task_id"], asset["content"], asset["extension"]
            )
            results.append(
                {
                    **result,
                    "status": "created",
                    "type": asset["type"],
                    "lifecycle_state": asset["lifecycle_state"],
                    "operation_status": "created",
                    "source_references": asset.get("source_references") or [],
                    "dependencies": asset.get("dependencies", []),
                    "human_review_required": True,
                }
            )
        return results

    campaign_key, canonical_id = _campaign_identity(campaign_id)
    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None:
            campaign = {
                "schema_version": 1,
                "campaign_id": canonical_id,
                "campaign_key": campaign_key,
                "version_number": 0,
                "version": "v0",
                "revision": 0,
                "status": "scaffold",
                "created_at": _now(),
                "updated_at": _now(),
                "source_references": [],
                "assets": [],
                "review": None,
                "approval_records": [],
            }
        elif campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(
                "campaign_id conflicts with an existing campaign key"
            )

        expected_version = assets[0].get("expected_campaign_version")
        if expected_version is not None and campaign.get("version") != expected_version:
            raise ContentServiceError(
                "campaign changed before the artifact batch was stored; retry with current assets"
            )

        version_number = int(campaign.get("version_number", 0)) + 1
        version = f"v{version_number}"
        inherited = campaign.get("source_references", [])
        stored: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        for asset in assets:
            if asset["lifecycle_state"] not in LIFECYCLE_STATES:
                raise ContentServiceError("unsupported artifact lifecycle state")
            supplied = asset.get("source_references")
            references = _merge_references(
                inherited,
                supplied if supplied is not None else [],
            )
            writer = submit_bytes_to_bus if asset.get("binary") else submit_to_bus
            result = writer(
                DEPARTMENT, asset["task_id"], asset["content"], asset["extension"]
            )
            record = {
                "filename": result["filename"],
                "path": result["path"],
                "type": asset["type"],
                "version": version,
                "status": asset["lifecycle_state"],
                "source_references": references,
                "source_reference_status": (
                    "user_supplied_unverified" if references else "none_provided"
                ),
                "media_rights_status": asset.get(
                    "media_rights_status", "human_confirmation_required"
                ),
                "dependencies": asset.get("dependencies", []),
                "created_at": result["created_at"],
                **asset.get("metadata", {}),
            }
            stored.append(record)
            outputs.append(
                {
                    **result,
                    "campaign_id": canonical_id,
                    "version": version,
                    "type": asset["type"],
                    "status": asset["lifecycle_state"],
                    "lifecycle_state": asset["lifecycle_state"],
                    "operation_status": "created",
                    "source_references": references,
                    "source_reference_status": record["source_reference_status"],
                    "dependencies": record["dependencies"],
                    "human_review_required": True,
                    **asset.get("metadata", {}),
                }
            )

        campaign["version_number"] = version_number
        campaign["version"] = version
        campaign["status"] = assets[-1]["lifecycle_state"]
        campaign["source_references"] = _merge_references(
            inherited,
            *(asset.get("source_references") or [] for asset in assets),
        )
        campaign["assets"].extend(stored)
        campaign["review"] = None
        campaign["approved_version"] = None
        manifest_file = _save_campaign(campaign)
        for output in outputs:
            output["campaign_manifest"] = manifest_file
        return outputs


def department_info() -> dict[str, Any]:
    return {
        "status": "ok",
        "department": "content-creator",
        "head": {
            "id": "content-creator-sek",
            "name": "เสก (Sek)",
            "role": "Head of Content Creation",
            "profile": "profiles/15-content-creator/SOUL.md",
        },
        "specialists": list(SPECIALISTS),
        "control_rule": "Client ส่งงานผ่านหัวหน้า; specialist เป็น implementation ภายในแผนก",
        "data_root": "central_bus/content/",
    }


def _manifest(result: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {
        **result,
        "status": result.get("status", "created"),
        "department": "content-creator",
        "lifecycle_state": result.get("lifecycle_state", "scaffold"),
        **extra,
    }


def create_content_draft(
    title: str,
    topic: str,
    target_audience: str,
    content_type: str = "article",
    campaign_id: str | None = None,
    source_references: list[str] | None = None,
) -> dict[str, Any]:
    title = _required(title, "title")
    topic = _required(topic, "topic")
    audience = _required(target_audience, "target_audience")
    references = _validated_source_references(source_references)
    kind = str(content_type or "article").strip().lower()
    if kind not in CONTENT_TYPES:
        raise ContentServiceError(
            f"content_type must be one of: {', '.join(sorted(CONTENT_TYPES))}"
        )
    brand_context = _brand_guidelines_context()

    if kind == "social_post":
        sections = (
            "## Hook\n\n[ประโยคเปิดที่หยุดการเลื่อนดู]\n\n"
            "## Body\n\n[ประเด็นหลักและตัวอย่างที่เป็นประโยชน์]\n\n"
            "## CTA\n\n[คำถามเปิดเพื่อชวนสนทนา]\n\n"
            "## Hashtags\n\n[แฮชแท็กที่เกี่ยวข้อง]"
        )
    elif kind == "newsletter":
        sections = (
            "## Subject\n\n[หัวข้ออีเมล]\n\n"
            "## Opening\n\n[บริบทสั้น ๆ สำหรับผู้อ่าน]\n\n"
            "## Main Story\n\n[เนื้อหาหลักและสิ่งที่นำไปใช้ได้]\n\n"
            "## Next Step\n\n[คำถามหรือขั้นตอนถัดไป]"
        )
    else:
        sections = (
            "## Hook\n\n[ประโยคเปิดที่บอกคุณค่าของบทความ]\n\n"
            "## Outline\n\n1. [ปัญหาของผู้อ่าน]\n2. [หลักคิดหรือวิธีแก้]\n3. [ตัวอย่างและขั้นตอน]\n\n"
            "## Draft\n\n[เขียนเนื้อหาจริงในส่วนนี้]\n\n"
            "## Review Notes\n\n[หลักฐาน แหล่งอ้างอิง และสิ่งที่ยังต้องตรวจ]"
        )

    content = (
        f"# {title}\n\n"
        f"> **Content type:** {kind}\n"
        f"> **Topic:** {topic}\n"
        f"> **Target audience:** {audience}\n"
        f"> **Created at:** {_now()}\n\n"
        "## Brief\n\n"
        f"ชิ้นงานนี้มีเป้าหมายเพื่อช่วย **{audience}** เข้าใจเรื่อง **{topic}** "
        "ด้วยภาษาที่ชัดเจนและเหมาะกับแพลตฟอร์ม ก่อนเผยแพร่ต้องผ่าน Publish Gate\n\n"
        "## Brand Context\n\n"
        f"{brand_context}\n\n"
        f"{sections}\n"
        f"\n{_source_reference_section(references)}"
    )
    result = _store_assets(
        campaign_id,
        [
            {
                "task_id": _asset_task_id(campaign_id, "draft", title),
                "content": content,
                "extension": "md",
                "type": "draft",
                "lifecycle_state": "scaffold",
                "source_references": references,
            }
        ],
    )[0]
    return {
        **result,
        "department": "content-creator",
        "title": title,
        "content_type": kind,
        "lifecycle_state": "scaffold",
    }


def create_video_script(
    title: str,
    core_message: str,
    duration_seconds: int = 60,
    campaign_id: str | None = None,
    source_references: list[str] | None = None,
) -> dict[str, Any]:
    title = _required(title, "title")
    message = _required(core_message, "core_message")
    references = _validated_source_references(source_references)
    if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, int):
        raise ContentServiceError("duration_seconds must be an integer")
    if duration_seconds < 10 or duration_seconds > 3_600:
        raise ContentServiceError("duration_seconds must be between 10 and 3,600")

    if duration_seconds == 10:
        hook_end, body_end, example_end = 2, 7, 9
    else:
        hook_end = max(3, round(duration_seconds * 0.08))
        body_end = max(hook_end + 1, round(duration_seconds * 0.62))
        example_end = max(body_end + 1, round(duration_seconds * 0.86))
    script = (
        f"# Video Script — {title}\n\n"
        f"> **Duration:** {duration_seconds} seconds\n"
        f"> **Core message:** {message}\n\n"
        "| เวลา | Visual scene | Voiceover / Audio |\n"
        "|:--|:--|:--|\n"
        f"| 0–{hook_end}s | Hook: ภาพที่ทำให้หยุดดู | เปิดด้วยปัญหาหรือคำถามที่เกี่ยวกับ {message} |\n"
        f"| {hook_end}–{body_end}s | Context: ภาพสถานการณ์จริง | อธิบายปัญหาและเหตุผลที่เรื่องนี้สำคัญ |\n"
        f"| {body_end}–{example_end}s | Example: สาธิตหรือหลักฐาน | แสดงวิธีคิด ตัวอย่าง หรือขั้นตอนที่ทำตามได้ |\n"
        f"| {example_end}–{duration_seconds}s | Close: ภาพสรุป | สรุปหนึ่งประโยคและปิดด้วยคำถามเปิด |\n\n"
        "## Production Notes\n\n"
        "- ตรวจสิทธิ์ของภาพ เพลง ฟอนต์ และ footage ใน origin log\n"
        "- ใส่ซับไตเติลที่อ่านได้บนมือถือ\n"
        "- ห้ามเผยแพร่จนกว่ามนุษย์จะตรวจ Publish Gate\n"
        f"\n{_source_reference_section(references)}"
    )
    result = _store_assets(
        campaign_id,
        [
            {
                "task_id": _asset_task_id(campaign_id, "script", title),
                "content": script,
                "extension": "md",
                "type": "video_script",
                "lifecycle_state": "scaffold",
                "source_references": references,
            }
        ],
    )[0]
    return {
        **result,
        "department": "content-creator",
        "title": title,
        "duration_seconds": duration_seconds,
        "lifecycle_state": "scaffold",
    }


def design_visual_prompt(
    theme: str,
    platform: str,
    aspect_ratio: str = "16:9",
    campaign_id: str | None = None,
    source_references: list[str] | None = None,
) -> dict[str, Any]:
    theme = _required(theme, "theme")
    platform = _required(platform, "platform")
    references = _validated_source_references(source_references)
    if not re.fullmatch(r"\d{1,4}:\d{1,4}", str(aspect_ratio or "")):
        raise ContentServiceError(
            "aspect_ratio must use the form WIDTH:HEIGHT, e.g. 16:9"
        )

    prompt = (
        f"# Visual Prompt — {slugify(theme)}\n\n"
        f"- **Theme:** {theme}\n- **Platform:** {platform}\n"
        f"- **Aspect ratio:** {aspect_ratio}\n\n"
        "## Prompt\n\n"
        f"Create a clear, platform-native visual about {theme}. Use a human, honest, "
        "practical editorial style with strong subject hierarchy, readable negative space, "
        "and a single focal point. Keep the visual consistent with SoloCorp's brand voice: "
        "clear, sincere, and hands-on. Do not invent logos, personal data, or claims.\n\n"
        "## Negative Prompt\n\n"
        "No watermark, no fake text, no unlicensed logos, no exaggerated success claims, "
        "no identifiable private information.\n\n"
        "## Asset Origin\n\n"
        "Record the generator, source assets, license, and human approval in origin.md before publish.\n"
        f"\n{_source_reference_section(references)}"
    )
    result = _store_assets(
        campaign_id,
        [
            {
                "task_id": _asset_task_id(campaign_id, "visual", theme),
                "content": prompt,
                "extension": "md",
                "type": "visual_prompt",
                "lifecycle_state": "scaffold",
                "source_references": references,
            }
        ],
    )[0]
    return {
        **result,
        "department": "content-creator",
        "theme": theme,
        "platform": platform,
        "aspect_ratio": aspect_ratio,
        "lifecycle_state": "scaffold",
    }


def _campaign_script(
    campaign_id: str, script_filename: str
) -> tuple[dict[str, Any], str]:
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")
    filename = str(script_filename or "").strip()
    script_asset = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("filename") == filename and asset.get("type") == "video_script"
        ),
        None,
    )
    if script_asset is None:
        raise ContentServiceError(
            "script_filename must identify a video script in this campaign"
        )
    script = fetch_from_bus(DEPARTMENT, filename)["content"]
    return script_asset, script


def _campaign_ffmpeg_sources(
    campaign_id: str,
    script_filename: str,
    audio_cue_filename: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")

    script_asset, _ = _campaign_script(canonical_id, script_filename)
    latest_script = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("type") == "video_script"
        ),
        None,
    )
    if latest_script is None or latest_script.get("filename") != script_asset.get(
        "filename"
    ):
        raise ContentServiceError(
            "script_filename must identify the latest campaign video script"
        )

    cue_filename = str(audio_cue_filename or "").strip()
    cue_asset = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("filename") == cue_filename
            and asset.get("type") == "audio_cue_sheet"
            and script_asset["filename"] in asset.get("dependencies", [])
        ),
        None,
    )
    if cue_asset is None:
        raise ContentServiceError(
            "audio_cue_filename must identify a cue sheet for the latest campaign script"
        )
    latest_cue = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("type") == "audio_cue_sheet"
            and script_asset["filename"] in asset.get("dependencies", [])
        ),
        None,
    )
    if latest_cue is None or latest_cue.get("filename") != cue_filename:
        raise ContentServiceError(
            "audio_cue_filename must identify the latest cue sheet for this script"
        )
    return campaign, script_asset, cue_asset


def _ffmpeg_bus_path(
    value: Any,
    label: str,
    *,
    produced_paths: set[str],
    output: bool = False,
) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 2_000:
        raise ContentServiceError(f"{label} must be an absolute local path")
    raw_path = Path(value)
    if not raw_path.is_absolute() or ".." in raw_path.parts:
        raise ContentServiceError(
            f"{label} must be an absolute path inside central_bus/content"
        )
    if any(ord(ch) < 32 for ch in value):
        raise ContentServiceError(f"{label} contains a control character")

    root = (bus_store.BUS_ROOT / DEPARTMENT).resolve()
    resolved = raw_path.resolve(strict=False)
    if not resolved.is_relative_to(root) or resolved == root:
        raise ContentServiceError(f"{label} must be inside central_bus/content")

    cursor = raw_path
    while cursor != root and cursor != cursor.parent:
        if cursor.is_symlink():
            raise ContentServiceError(f"{label} cannot use symlinks")
        cursor = cursor.parent
    if cursor != root:
        raise ContentServiceError(f"{label} must be inside central_bus/content")

    normalized = str(resolved)
    exists = resolved.exists()
    if output:
        if exists:
            raise ContentServiceError(
                f"{label} already exists; overwrite is not allowed"
            )
        if not resolved.parent.is_dir():
            raise ContentServiceError(f"{label} parent directory must already exist")
    elif exists:
        if not resolved.is_file():
            raise ContentServiceError(f"{label} must point to a regular file")
    elif normalized not in produced_paths:
        raise ContentServiceError(
            f"{label} must exist or be produced by an earlier operation"
        )
    return normalized


def _validate_ffmpeg_operations(operations: Any) -> list[dict[str, Any]]:
    if (
        not isinstance(operations, list)
        or not operations
        or len(operations) > FFMPEG_MAX_OPERATIONS
    ):
        raise ContentServiceError(
            f"operations must be a list of 1-{FFMPEG_MAX_OPERATIONS} supported ffmpeg-skill calls"
        )

    normalized: list[dict[str, Any]] = []
    produced_paths: set[str] = set()
    for index, operation in enumerate(operations):
        if not isinstance(operation, dict) or set(operation) != {"tool", "arguments"}:
            raise ContentServiceError(
                f"operations[{index}] must contain only tool and arguments"
            )
        tool = operation.get("tool")
        if not isinstance(tool, str) or tool not in _FFMPEG_ARGUMENTS:
            raise ContentServiceError(
                f"operations[{index}] uses an unsupported ffmpeg-skill tool"
            )
        arguments = operation.get("arguments")
        if not isinstance(arguments, dict):
            raise ContentServiceError(
                f"operations[{index}].arguments must be an object"
            )
        allowed = _FFMPEG_ARGUMENTS[tool]
        unknown = set(arguments) - set(allowed)
        if unknown:
            raise ContentServiceError(
                f"operations[{index}] has unsupported {tool} arguments: {', '.join(sorted(unknown))}"
            )
        missing = _FFMPEG_REQUIRED_ARGUMENTS[tool] - set(arguments)
        if missing:
            raise ContentServiceError(
                f"operations[{index}] is missing required {tool} arguments: {', '.join(sorted(missing))}"
            )

        clean_args: dict[str, Any] = {}
        input_paths: list[str] = []
        output_paths: list[str] = []
        for name, value in arguments.items():
            kind = allowed[name]
            if kind == "path":
                if name == "output":
                    path = _ffmpeg_bus_path(
                        value,
                        f"operations[{index}].arguments.{name}",
                        produced_paths=produced_paths,
                        output=True,
                    )
                    output_paths.append(path)
                else:
                    path = _ffmpeg_bus_path(
                        value,
                        f"operations[{index}].arguments.{name}",
                        produced_paths=produced_paths,
                    )
                    input_paths.append(path)
                clean_args[name] = path
            elif kind == "paths":
                if not isinstance(value, list) or not value or len(value) > 8:
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be a list of 1-8 paths"
                    )
                paths = [
                    _ffmpeg_bus_path(
                        item,
                        f"operations[{index}].arguments.{name}[{item_index}]",
                        produced_paths=produced_paths,
                    )
                    for item_index, item in enumerate(value)
                ]
                input_paths.extend(paths)
                clean_args[name] = paths
            elif kind == "strings":
                if (
                    not isinstance(value, list)
                    or len(value) > 32
                    or any(
                        not isinstance(item, str) or len(item) > 200 for item in value
                    )
                ):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be a list of short strings"
                    )
                clean_args[name] = value
            elif kind in _FFMPEG_ENUMS:
                if not isinstance(value, str) or value not in _FFMPEG_ENUMS[kind]:
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} has an unsupported value"
                    )
                clean_args[name] = value
            elif kind == "boolean":
                if not isinstance(value, bool):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be boolean"
                    )
                if name == "overwrite" and value:
                    raise ContentServiceError(
                        "FFmpeg job manifests cannot enable overwrite"
                    )
                clean_args[name] = value
            elif kind == "integer":
                if isinstance(value, bool) or not isinstance(value, int):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be an integer"
                    )
                if (
                    name in {"width", "height", "quality", "max_cuts", "size"}
                    and value <= 0
                ):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be positive"
                    )
                clean_args[name] = value
            elif kind == "number":
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                ):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be a finite number"
                    )
                clean_args[name] = value
            elif kind == "string":
                if (
                    not isinstance(value, str)
                    or not value
                    or len(value) > 1_000
                    or any(ord(ch) < 32 for ch in value)
                ):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be short text"
                    )
                if name in {"start", "end", "duration"} and not re.fullmatch(
                    r"\d{1,3}(?::\d{1,2}){0,2}(?:\.\d{1,3})?", value
                ):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.{name} must be a numeric time"
                    )
                if name == "aspect" and not re.fullmatch(r"\d{1,5}:\d{1,5}", value):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.aspect must use WIDTH:HEIGHT"
                    )
                if name == "tiles" and not re.fullmatch(r"\d{1,2}x\d{1,2}", value):
                    raise ContentServiceError(
                        f"operations[{index}].arguments.tiles must use COLUMNSxROWS"
                    )
                if name == "field" and not re.fullmatch(r"[\w.,:_+-]{1,100}", value):
                    raise ContentServiceError(
                        "probe field contains unsupported characters"
                    )
                clean_args[name] = value
            else:
                raise ContentServiceError("unsupported ffmpeg-skill contract type")

        if tool != "probe" and not input_paths:
            raise ContentServiceError(f"operations[{index}] must include an input path")
        if (
            tool == "loudness"
            and not clean_args.get("measure_only")
            and "output" not in clean_args
        ):
            raise ContentServiceError(
                "loudness requires output unless measure_only is true"
            )
        for path in output_paths:
            if path in produced_paths:
                raise ContentServiceError(f"operations[{index}] repeats an output path")
            produced_paths.add(path)
        normalized.append({"tool": tool, "arguments": clean_args})
    return normalized


def build_ffmpeg_job_manifest(
    campaign_id: str,
    script_filename: str,
    audio_cue_filename: str,
    operations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Store a versioned ffmpeg-skill call plan; never execute the plan."""

    canonical_id = _required(campaign_id, "campaign_id")
    script_filename = _required(script_filename, "script_filename")
    audio_cue_filename = _required(audio_cue_filename, "audio_cue_filename")
    campaign, script_asset, cue_asset = _campaign_ffmpeg_sources(
        canonical_id, script_filename, audio_cue_filename
    )
    normalized_operations = _validate_ffmpeg_operations(operations)
    job_id = f"ffmpeg-{uuid4().hex}"
    job_manifest = {
        "schema_version": 1,
        "job_id": job_id,
        "campaign_id": canonical_id,
        "provider": "ffmpeg-skill",
        "provider_contract_version": FFMPEG_SCHEMA_VERSION,
        "script_filename": script_asset["filename"],
        "script_version": script_asset["version"],
        "audio_cue_filename": cue_asset["filename"],
        "audio_cue_version": cue_asset["version"],
        "operations": normalized_operations,
        "execution": {
            "status": "not_started",
            "automatic_execution": False,
            "runtime_gate": "blocked_pending_independent_runtime_verification",
        },
        "lifecycle_state": "scaffold",
    }
    result = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "ffmpeg-job", job_id),
                "content": json.dumps(
                    job_manifest, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "ffmpeg_job_manifest",
                "lifecycle_state": "scaffold",
                "dependencies": [script_filename, audio_cue_filename],
                "metadata": {
                    "job_id": job_id,
                    "provider": "ffmpeg-skill",
                    "provider_contract_version": FFMPEG_SCHEMA_VERSION,
                    "execution_status": "not_started",
                },
                "expected_campaign_version": campaign.get("version"),
            }
        ],
    )[0]
    return _manifest(
        result,
        job_id=job_id,
        campaign_version=result.get("version"),
        script_filename=script_filename,
        audio_cue_filename=audio_cue_filename,
        provider="ffmpeg-skill",
        provider_contract_version=FFMPEG_SCHEMA_VERSION,
        execution_status="not_started",
        automatic_execution=False,
        runtime_gate="blocked_pending_independent_runtime_verification",
    )


def _ff_tracking_camera(
    value: Any, defaults: dict[str, float], label: str
) -> dict[str, Any]:
    if value is None:
        overrides: dict[str, Any] = {}
    elif isinstance(value, dict):
        overrides = value
    else:
        raise ContentServiceError(f"{label} must be an object")

    unknown = set(overrides) - set(defaults)
    if unknown:
        raise ContentServiceError(
            f"{label} has unsupported camera keys: {', '.join(sorted(unknown))}"
        )
    clean = {**defaults, **overrides}
    bounds = {
        "tilt_x": (-1.2, 1.2),
        "tilt_y": (-1.2, 1.2),
        "roll": (-0.5, 0.5),
        "zoom_start": (1.0, 5.0),
        "zoom_end": (1.0, 5.0),
        "pan_x": (-900.0, 900.0),
        "pan_y": (-500.0, 500.0),
        "blur": (0.0, 3.0),
        "shake": (0.0, 12.0),
    }
    normalized: dict[str, float] = {}
    for key, (minimum, maximum) in bounds.items():
        number = clean[key]
        if (
            isinstance(number, bool)
            or not isinstance(number, (int, float))
            or not math.isfinite(number)
        ):
            raise ContentServiceError(f"{label}.{key} must be a finite number")
        if not minimum <= number <= maximum:
            raise ContentServiceError(
                f"{label}.{key} must be between {minimum} and {maximum}"
            )
        normalized[key] = float(number)
    return {
        "tilt_x": normalized["tilt_x"],
        "tilt_y": normalized["tilt_y"],
        "roll": normalized["roll"],
        "zoom": [normalized["zoom_start"], normalized["zoom_end"]],
        "pan": [normalized["pan_x"], normalized["pan_y"]],
        "blur": normalized["blur"],
        "shake": normalized["shake"],
    }


def _validate_ff_tracking_scenes(
    scene_definitions: Any,
    camera_params: Any,
) -> list[dict[str, Any]]:
    if (
        not isinstance(scene_definitions, list)
        or not 1 <= len(scene_definitions) <= FF_TRACKING_MAX_SCENES
    ):
        raise ContentServiceError(
            f"scene_definitions must be a list of 1-{FF_TRACKING_MAX_SCENES} scenes"
        )
    base_camera = _ff_tracking_camera(
        camera_params, FF_TRACKING_CAMERA_DEFAULTS, "camera_params"
    )
    # Convert the normalized camera shape back to input keys for per-scene merging.
    base_values = {
        "tilt_x": base_camera["tilt_x"],
        "tilt_y": base_camera["tilt_y"],
        "roll": base_camera["roll"],
        "zoom_start": base_camera["zoom"][0],
        "zoom_end": base_camera["zoom"][1],
        "pan_x": base_camera["pan"][0],
        "pan_y": base_camera["pan"][1],
        "blur": base_camera["blur"],
        "shake": base_camera["shake"],
    }
    allowed_keys = {
        "scene_id",
        "episode_id",
        "kind",
        "text",
        "palette",
        "camera",
        "hero",
        "size",
    }
    scenes: list[dict[str, Any]] = []
    scene_ids: set[str] = set()
    for index, raw in enumerate(scene_definitions, start=1):
        if not isinstance(raw, dict):
            raise ContentServiceError(
                f"scene_definitions[{index - 1}] must be an object"
            )
        unknown = set(raw) - allowed_keys
        if unknown:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}] has unsupported keys: {', '.join(sorted(unknown))}"
            )
        scene_id = raw.get("scene_id", f"scene-{index:02d}")
        if not isinstance(scene_id, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", scene_id
        ):
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].scene_id must be a short ASCII id"
            )
        if scene_id in scene_ids:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].scene_id is duplicated"
            )
        scene_ids.add(scene_id)
        episode_id = raw.get("episode_id")
        if episode_id is not None and (
            not isinstance(episode_id, str) or not re.fullmatch(r"EP\d{2}", episode_id)
        ):
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].episode_id must use EPnn format"
            )
        kind = raw.get("kind", "Typing")
        if not isinstance(kind, str) or kind not in FF_TRACKING_KINDS:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].kind is unsupported"
            )
        text = raw.get("text", "")
        if (
            not isinstance(text, str)
            or len(text) > 80
            or not text.isascii()
            or any(ord(character) < 32 or ord(character) > 126 for character in text)
        ):
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].text must be at most 80 printable ASCII characters"
            )
        if kind in {"Typing", "Cursor"} and not text.strip():
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].text is required for {kind}"
            )
        redaction = redact(text)
        if not redaction.ok:
            labels = sorted(
                {
                    finding["label"]
                    for finding in redaction.blocked
                    + redaction.flagged
                    + redaction.banned
                }
            )
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].text failed redaction checks ({', '.join(labels)}); "
                "no manifest was stored"
            )
        palette = raw.get("palette", "Thermal")
        if not isinstance(palette, str) or palette not in FF_TRACKING_PALETTES:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].palette is unsupported"
            )
        scene_camera = _ff_tracking_camera(
            raw.get("camera"), base_values, f"scene_definitions[{index - 1}].camera"
        )
        hero = raw.get("hero", [300.0, 540.0])
        if not isinstance(hero, (list, tuple)) or len(hero) != 2:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].hero must contain x and y"
            )
        hero_values: list[float] = []
        for axis, value, maximum in (("x", hero[0], 1860.0), ("y", hero[1], 1040.0)):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ContentServiceError(
                    f"scene_definitions[{index - 1}].hero.{axis} must be finite"
                )
            if not 60.0 <= value <= maximum:
                raise ContentServiceError(
                    f"scene_definitions[{index - 1}].hero.{axis} is outside the render canvas"
                )
            hero_values.append(float(value))
        size = raw.get("size", 72.0)
        if (
            isinstance(size, bool)
            or not isinstance(size, (int, float))
            or not math.isfinite(size)
        ):
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].size must be finite"
            )
        if not 24.0 <= size <= 160.0:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].size must be between 24 and 160"
            )
        if hero_values[0] + len(text) * float(size) * 0.6 > 1860.0:
            raise ContentServiceError(
                f"scene_definitions[{index - 1}].text does not fit the render canvas"
            )
        scenes.append(
            {
                "scene_id": scene_id,
                "episode_id": episode_id,
                "kind": kind,
                "text": text,
                "palette": palette,
                "cam": scene_camera,
                "hero": hero_values,
                "size": float(size),
            }
        )
    return scenes


def build_ff_tracking_manifest(
    campaign_id: str,
    scene_definitions: list[dict[str, Any]],
    camera_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Store a validated ff-tracking scene plan without running its renderer."""

    campaign_key, canonical_id = _campaign_identity(
        _required(campaign_id, "campaign_id")
    )
    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")
    script_asset = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("type") == "video_script"
        ),
        None,
    )
    if script_asset is None:
        raise ContentServiceError("campaign has no video script for ff-tracking")

    scenes = _validate_ff_tracking_scenes(scene_definitions, camera_params)
    job_id = f"ff-tracking-{uuid4().hex}"
    planned_duration = len(scenes) * FF_TRACKING_SCENE_FRAMES / FF_TRACKING_FPS
    job_manifest = {
        "schema_version": 1,
        "job_id": job_id,
        "campaign_id": canonical_id,
        "provider": "ff-tracking",
        "provider_repository": FF_TRACKING_REPOSITORY,
        "provider_license": "MIT",
        "script_filename": script_asset["filename"],
        "script_version": script_asset.get("version"),
        "scene_count": len(scenes),
        "fps": FF_TRACKING_FPS,
        "frames_per_scene": FF_TRACKING_SCENE_FRAMES,
        "planned_duration_seconds": planned_duration,
        "target_dimensions": {"width": 1920, "height": 1080},
        "scene_definitions": scenes,
        "storytelling_mode": "scripted_workflow_visualization",
        "exposes_model_chain_of_thought": False,
        "upstream_contract": {
            "scene_source": "hud/src/lib.rs::SCENE_LIST",
            "stock_scene_count": 12,
            "stock_frames_per_scene": 15,
            "stock_fps": 30,
            "stock_duration_seconds": 6.0,
            "stock_output_dimensions": {"width": 1920, "height": 1080},
            "json_manifest_consumed_by_stock_renderer": False,
        },
        "render_ready": False,
        "render_blocker": "a local adapter must materialize this JSON into Rust SCENE_LIST before stock tools/render.sh can use it",
        "execution": {
            "status": "not_started",
            "automatic_execution": False,
            "runtime_gate": "blocked_pending_scene_materializer_and_local_engine_verification",
        },
        "publication": {
            "status": "review_required",
            "approval_required": True,
            "published": False,
        },
        "lifecycle_state": "scaffold",
    }
    result = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "ff-tracking-job", job_id),
                "content": json.dumps(
                    job_manifest, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "ff_tracking_job_manifest",
                "lifecycle_state": "scaffold",
                "dependencies": [script_asset["filename"]],
                "source_references": script_asset.get("source_references", []),
                "metadata": {
                    "job_id": job_id,
                    "provider": "ff-tracking",
                    "execution_status": "not_started",
                    "render_ready": False,
                    "approval_required": True,
                },
                "expected_campaign_version": campaign.get("version"),
            }
        ],
    )[0]
    return _manifest(
        result,
        job_id=job_id,
        provider="ff-tracking",
        scene_count=len(scenes),
        planned_duration_seconds=planned_duration,
        render_ready=False,
        execution_status="not_started",
        approval_required=True,
        published=False,
    )


def _validated_ffmpeg_result(
    response: Any,
) -> tuple[dict[str, Any], str, str | None, int | None]:
    if not isinstance(response, dict):
        raise ContentServiceError("execution_result must be an MCP result object")
    if set(response) - {"isError", "content", "structuredContent", "_meta"}:
        raise ContentServiceError(
            "execution_result contains unsupported MCP result fields"
        )
    if "isError" in response and not isinstance(response["isError"], bool):
        raise ContentServiceError("execution_result.isError must be boolean")

    content = response.get("content", [])
    if not isinstance(content, list) or len(content) > 16:
        raise ContentServiceError(
            "execution_result.content must be a list of at most 16 text blocks"
        )
    for index, block in enumerate(content):
        if (
            not isinstance(block, dict)
            or block.get("type") != "text"
            or not isinstance(block.get("text"), str)
            or len(block["text"]) > 16_000
        ):
            raise ContentServiceError(
                f"execution_result.content[{index}] must be a bounded text block; media is not stored"
            )

    structured = response.get("structuredContent")
    if structured is not None and not isinstance(structured, dict):
        raise ContentServiceError(
            "execution_result.structuredContent must be an object"
        )
    if not content and structured is None:
        raise ContentServiceError(
            "execution_result must include content or structuredContent"
        )
    if "_meta" in response and not isinstance(response["_meta"], dict):
        raise ContentServiceError("execution_result._meta must be an object")

    try:
        encoded = json.dumps(response, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ContentServiceError(
            "execution_result must contain JSON-compatible values"
        ) from exc
    if len(encoded.encode("utf-8")) > FFMPEG_MAX_RESULT_BYTES:
        raise ContentServiceError(
            f"execution_result exceeds the {FFMPEG_MAX_RESULT_BYTES}-byte result limit"
        )

    provider_status = structured.get("status") if structured else None
    if provider_status is not None and not isinstance(provider_status, str):
        raise ContentServiceError(
            "execution_result.structuredContent.status must be text"
        )
    exit_code = structured.get("exit_code") if structured else None
    if exit_code is not None and (
        isinstance(exit_code, bool) or not isinstance(exit_code, int)
    ):
        raise ContentServiceError(
            "execution_result.structuredContent.exit_code must be an integer"
        )

    if (
        response.get("isError") is True
        or provider_status == "failed"
        or (exit_code is not None and exit_code != 0)
    ):
        execution_status = "reported_failure"
    elif provider_status == "completed" and exit_code == 0:
        execution_status = "reported_completed"
    else:
        execution_status = "unclassified"
    return response, execution_status, provider_status, exit_code


def record_ffmpeg_job_result(
    campaign_id: str,
    job_id: str,
    job_version: str,
    operation_index: int,
    execution_result: dict[str, Any],
) -> dict[str, Any]:
    """Record the actual MCP response for a stored job without approving it."""

    campaign_key, canonical_id = _campaign_identity(campaign_id)
    normalized_job_id = _required(job_id, "job_id")
    normalized_version = _required(job_version, "job_version")
    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")
    job_asset = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("type") == "ffmpeg_job_manifest"
            and asset.get("job_id") == normalized_job_id
        ),
        None,
    )
    if job_asset is None:
        raise ContentServiceError(
            "job_id must identify an FFmpeg job manifest in this campaign"
        )
    if job_asset.get("version") != normalized_version:
        raise ContentServiceError(
            f"job version mismatch; the manifest is {job_asset.get('version')}"
        )
    if isinstance(operation_index, bool) or not isinstance(operation_index, int):
        raise ContentServiceError("operation_index must be an integer")
    try:
        job_manifest = json.loads(
            fetch_from_bus(DEPARTMENT, job_asset["filename"])["content"]
        )
    except (json.JSONDecodeError, KeyError) as exc:
        raise ContentServiceError(
            "stored FFmpeg job manifest is not valid JSON"
        ) from exc
    if (
        job_manifest.get("job_id") != normalized_job_id
        or job_manifest.get("campaign_id") != canonical_id
        or job_manifest.get("provider") != "ffmpeg-skill"
        or job_manifest.get("provider_contract_version")
        != job_asset.get("provider_contract_version", FFMPEG_SCHEMA_VERSION)
    ):
        raise ContentServiceError(
            "job_id does not match the stored FFmpeg job manifest"
        )
    planned_operations = job_manifest.get("operations")
    if (
        not isinstance(planned_operations, list)
        or operation_index < 0
        or operation_index >= len(planned_operations)
        or not isinstance(planned_operations[operation_index], dict)
    ):
        raise ContentServiceError(
            "operation_index must identify a call in the stored job manifest"
        )
    operation_tool = planned_operations[operation_index].get("tool")

    response, execution_status, provider_status, exit_code = _validated_ffmpeg_result(
        execution_result
    )
    result_id = f"ffmpeg-result-{uuid4().hex}"
    record = {
        "schema_version": 1,
        "result_id": result_id,
        "job_id": normalized_job_id,
        "job_filename": job_asset["filename"],
        "job_version": normalized_version,
        "operation_index": operation_index,
        "operation_tool": operation_tool,
        "campaign_id": canonical_id,
        "provider": "ffmpeg-skill",
        "provider_contract_version": job_asset.get(
            "provider_contract_version", FFMPEG_SCHEMA_VERSION
        ),
        "execution_status": execution_status,
        "provider_status": provider_status,
        "provider_exit_code": exit_code,
        "mcp_is_error": response.get("isError"),
        "mcp_result": response,
        "lifecycle_state": "scaffold",
        "approval_effect": "none",
    }
    result = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "ffmpeg-result", result_id),
                "content": json.dumps(
                    record, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "ffmpeg_execution_result",
                "lifecycle_state": "scaffold",
                "dependencies": [job_asset["filename"]],
                "metadata": {
                    "result_id": result_id,
                    "job_id": normalized_job_id,
                    "job_version": normalized_version,
                    "operation_index": operation_index,
                    "operation_tool": operation_tool,
                    "execution_status": execution_status,
                    "provider_status": provider_status,
                    "provider_exit_code": exit_code,
                    "mcp_is_error": response.get("isError"),
                    "approval_effect": "none",
                },
            }
        ],
    )[0]
    return _manifest(
        result,
        result_id=result_id,
        job_id=normalized_job_id,
        job_version=normalized_version,
        operation_index=operation_index,
        operation_tool=operation_tool,
        execution_status=execution_status,
        provider_status=provider_status,
        provider_exit_code=exit_code,
        approval_effect="none",
        campaign_status="scaffold",
    )


def _local_media_scenes(script: str) -> list[dict[str, Any]]:
    scenes = []
    for match in LOCAL_SCENE_ROW.finditer(script):
        start, end = int(match.group(1)), int(match.group(2))
        description = match.group(3).strip()
        voiceover = match.group(4).strip()
        scene_seconds = end - start
        expected_start = len(scenes) * scene_seconds
        if scene_seconds not in {10, 15} or start != expected_start:
            raise ContentServiceError(
                "local scenes must be contiguous 10- or 15-second segments"
            )
        if (
            scenes
            and scene_seconds != scenes[0]["end_seconds"] - scenes[0]["start_seconds"]
        ):
            raise ContentServiceError(
                "all local render scenes must use the same duration"
            )
        if not description or not voiceover:
            raise ContentServiceError(
                "every render scene requires a visual and voiceover"
            )
        title, separator, visual_description = description.partition(" — ")
        title = title.strip() or f"Scene {len(scenes) + 1:02d}"
        scenes.append(
            {
                "start_seconds": start,
                "end_seconds": end,
                "kicker": f"SCENE {len(scenes) + 1:02d}",
                "title": title[:90],
                "description": (visual_description if separator else description)[:420],
                "voiceover": voiceover,
            }
        )
    if not scenes:
        raise ContentServiceError("local render found no timed scenes with VO text")
    scene_seconds = scenes[0]["end_seconds"] - scenes[0]["start_seconds"]
    if (len(scenes), scene_seconds) not in {(6, 15), (10, 10)}:
        raise ContentServiceError(
            "local render supports six 15-second scenes or ten 10-second episodes"
        )
    return scenes


# P2 sandbox: net isolation + resource limits for the local render worker.
# Raw `unshare -n` needs privilege (EPERM/Operation not permitted on this host
# without a user namespace), so the launcher uses bwrap's CLONE_NEWNET
# (`bwrap --unshare-net`, verified working unprivileged with loopback up) under
# `systemd-run --user --scope` with MemoryMax=4G + CPUQuota=200%.
SANDBOX_MEMORY_MAX = os.environ.get("SOLOCORP_SANDBOX_MEMORY_MAX", "4G")
SANDBOX_CPU_QUOTA = os.environ.get("SOLOCORP_SANDBOX_CPU_QUOTA", "200%")


def _sandbox_tools_available() -> dict[str, bool]:
    return {
        "systemd-run": shutil.which("systemd-run") is not None,
        "bwrap": shutil.which("bwrap") is not None,
        "unshare": shutil.which("unshare") is not None,
    }


def _sandbox_mode() -> str:
    mode = (os.environ.get("SOLOCORP_SANDBOX_MODE") or "auto").strip().lower()
    if mode not in ("auto", "force", "disable"):
        raise ContentServiceError(
            "SOLOCORP_SANDBOX_MODE must be auto, force, or disable"
        )
    return mode


def _sandbox_descriptor() -> dict[str, str]:
    return {
        "launcher": "systemd-run --user --scope + bwrap --unshare-net",
        "memory_max": SANDBOX_MEMORY_MAX,
        "cpu_quota": SANDBOX_CPU_QUOTA,
        "net": "bwrap --unshare-net (CLONE_NEWNET; raw `unshare -n` alone is EPERM here)",
        "chromium": "userns sandbox, no --no-sandbox (P0 kept)",
        "root_guard": "kept (P0: refuse root without userns)",
    }


def _build_sandbox_command(
    base_cmd: list[str], *, mode: str | None = None
) -> tuple[list[str], dict[str, str] | None]:
    """Wrap the render command in resource limits + net isolation (P2).

    Returns (command, descriptor-or-None). ``disable`` returns the base
    command unchanged (the render audit then records sandbox_active=False).
    Missing tools raise fail-closed unless explicitly disabled.
    """

    active_mode = mode or _sandbox_mode()
    if active_mode == "disable":
        return list(base_cmd), None
    tools = _sandbox_tools_available()
    if not (tools["systemd-run"] and tools["bwrap"]):
        missing = sorted(name for name in ("systemd-run", "bwrap") if not tools[name])
        raise ContentServiceError(
            "P2 sandbox requires systemd-run + bwrap "
            f"(missing: {', '.join(missing)}); set SOLOCORP_SANDBOX_MODE=disable "
            "to bypass (the audit will record sandbox_active=False)"
        )
    return [
        "systemd-run",
        "--user",
        "--scope",
        "-p",
        f"MemoryMax={SANDBOX_MEMORY_MAX}",
        "-p",
        f"CPUQuota={SANDBOX_CPU_QUOTA}",
        "bwrap",
        "--unshare-net",
        "--bind",
        "/",
        "/",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--bind",
        "/tmp",
        "/tmp",
        "--",
        *base_cmd,
    ], _sandbox_descriptor()


def _execute_local_media_pipeline(payload: dict[str, Any]) -> dict[str, Any]:
    venv_python = (
        ROOT / ".venv" / "Scripts" / "python.exe"
        if os.name == "nt"
        else ROOT / ".venv" / "bin" / "python"
    )
    command = [
        str(venv_python),
        str(ROOT / "scripts" / "render_campaign_media_local.py"),
    ]
    if not Path(command[0]).is_file():
        command[0] = os.environ.get("PYTHON") or sys.executable
    environment = os.environ.copy()
    environment["SOLOCORP_BUS_ROOT"] = str(bus_store.BUS_ROOT)
    # P2: wrap the worker in systemd-run limits + bwrap net isolation.
    # The render script re-verifies from inside (cgroup files, /proc/net)
    # and records the audit; the launcher never self-certifies.
    sandbox_desc: dict[str, str] | None = None
    if _sandbox_mode() != "disable":
        command, sandbox_desc = _build_sandbox_command(command)
    environment["SOLOCORP_SANDBOX_ACTIVE"] = "1" if sandbox_desc else "0"
    if sandbox_desc:
        environment["SOLOCORP_SANDBOX_DESC"] = json.dumps(
            sandbox_desc, ensure_ascii=False, sort_keys=True
        )
    try:
        completed = subprocess.run(
            command,
            input=json.dumps(payload, ensure_ascii=False),
            text=True,
            capture_output=True,
            timeout=3600,
            cwd=ROOT,
            env=environment,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ContentServiceError(
            "local media render exceeded the 60-minute limit"
        ) from exc
    if completed.returncode != 0:
        detail = completed.stderr[-1600:].strip() or completed.stdout[-1600:].strip()
        error = ContentServiceError(
            f"local media render failed: {detail or completed.returncode}"
        )
        # The renderer CLI prints one JSON line (with per-step status) to
        # stderr on failure; surface its steps on the exception so the
        # failed result record can persist them.
        try:
            last_line = (
                completed.stderr.strip().splitlines()[-1]
                if completed.stderr.strip()
                else ""
            )
            parsed = json.loads(last_line)
            if isinstance(parsed, dict) and isinstance(parsed.get("steps"), dict):
                error.steps = parsed["steps"]  # type: ignore[attr-defined]
        except (json.JSONDecodeError, AttributeError, IndexError):
            pass
        raise error
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ContentServiceError("local media renderer returned invalid JSON") from exc
    if not isinstance(result, dict) or result.get("status") != "completed":
        raise ContentServiceError(
            "local media renderer did not report completed status"
        )
    return result


def render_campaign_media_local(
    campaign_id: str,
    script_filename: str | None = None,
    tts_fallback: str | None = None,
    visual_fallback: str | None = None,
    golden_video: str | None = None,
    psnr_threshold_db: float = 40.0,
    queue_timeout_seconds: float = LOCAL_RENDER_QUEUE_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Render script-derived synthetic media locally and leave the campaign gated.

    ``tts_fallback`` / ``visual_fallback`` are opt-in degraded-water
    fallbacks (default ``None``/``abort`` = fail fast, unchanged behavior):
    ``tts_fallback="silence"`` substitutes a silent buffer per failed Piper
    scene; ``visual_fallback="static_card"`` substitutes a solid 1080x1920
    card per failed Three.js scene. Any fallback use marks the render
    degraded and visible in the gate; it is never presented as a clean pass.

    ``golden_video`` (P1) points at a reference MP4: after the audit the
    renderer compares every scene's mid-frame against it and fails the job
    when any scene scores below ``psnr_threshold_db`` (default 40.0 dB).

    Renders are serialized through a FIFO queue — concurrent callers wait
    their turn in ticket order instead of failing with "another render in
    progress". ``queue_timeout_seconds`` bounds the wait.
    """

    tts_mode = _validated_fallback(
        tts_fallback, allowed={"silence"}, label="tts_fallback"
    )
    visual_mode = _validated_fallback(
        visual_fallback, allowed={"static_card"}, label="visual_fallback"
    )
    try:
        threshold = float(psnr_threshold_db)
    except (TypeError, ValueError):
        raise ContentServiceError("psnr_threshold_db must be a number") from None
    if not math.isfinite(threshold) or not 0 < threshold <= 100:
        raise ContentServiceError("psnr_threshold_db must be within (0, 100]")
    golden_abs: str | None = None
    if golden_video not in (None, ""):
        candidate = Path(str(golden_video)).expanduser()
        if not candidate.is_file():
            raise ContentServiceError(f"golden_video not found: {golden_video}")
        golden_abs = str(candidate.resolve())
    with _local_render_queue_lock(timeout_seconds=queue_timeout_seconds):
        return _render_campaign_media_local_locked(
            campaign_id,
            script_filename,
            tts_mode,
            visual_mode,
            golden_abs,
            threshold,
        )


def _render_campaign_media_local_locked(
    campaign_id: str,
    script_filename: str | None,
    tts_mode: str,
    visual_mode: str,
    golden_abs: str | None = None,
    psnr_threshold: float = 40.0,
) -> dict[str, Any]:
    """Render script-derived synthetic media locally and leave the campaign gated.

    When ``script_filename`` is omitted (``None`` or empty), the latest
    campaign ``video_script`` asset is selected (existing default behavior).
    When provided, that exact asset is selected; it must exist in this
    campaign, have type ``video_script``, and parse to a supported layout
    (six 15-second scenes or ten 10-second episodes). Selection and layout
    validation run before any job manifest is stored, so a bad filename
    never starts the pipeline or leaves an MP4 behind.
    """

    campaign_key, canonical_id = _campaign_identity(campaign_id)
    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")
    script_asset: dict[str, Any] | None = None
    if script_filename is None:
        script_asset = next(
            (
                asset
                for asset in reversed(campaign.get("assets", []))
                if asset.get("type") == "video_script"
            ),
            None,
        )
        if script_asset is None:
            raise ContentServiceError("campaign has no video script to render")
    else:
        if not isinstance(script_filename, str):
            raise ContentServiceError(
                "script_filename must be text; omit it to render the latest script"
            )
        filename = script_filename.strip()
        if not filename:
            script_asset = next(
                (
                    asset
                    for asset in reversed(campaign.get("assets", []))
                    if asset.get("type") == "video_script"
                ),
                None,
            )
            if script_asset is None:
                raise ContentServiceError("campaign has no video script to render")
        else:
            match = next(
                (
                    asset
                    for asset in reversed(campaign.get("assets", []))
                    if asset.get("filename") == filename
                ),
                None,
            )
            if match is not None:
                if match.get("type") != "video_script":
                    raise ContentServiceError(
                        f"script_filename must identify a video_script in this campaign; {filename} is type {match.get('type')!r}"
                    )
                script_asset = match
            else:
                try:
                    fetch_from_bus(DEPARTMENT, filename)
                    exists_elsewhere = True
                except FileNotFoundError:
                    exists_elsewhere = False
                except ValueError:
                    # BusStoreError (unsafe name) means it cannot be a script
                    # in this campaign; report it as not found, not a crash.
                    exists_elsewhere = False
                if exists_elsewhere:
                    raise ContentServiceError(
                        f"script_filename does not belong to campaign {canonical_id}: {filename}"
                    )
                raise ContentServiceError(
                    f"script_filename not found in campaign {canonical_id}: {filename}"
                )
    script = fetch_from_bus(DEPARTMENT, script_asset["filename"])["content"]
    scenes = _local_media_scenes(script)
    scene_seconds = scenes[0]["end_seconds"] - scenes[0]["start_seconds"]
    duration_seconds = scenes[-1]["end_seconds"]

    rights_file = ROOT / "tools" / "piper" / "model-rights.json"
    try:
        model_rights = json.loads(rights_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContentServiceError(
            "local Piper model rights record is missing or invalid"
        ) from exc
    model_license = _required(str(model_rights.get("license", "")), "model license")
    commercial_use = model_rights.get("commercial_use")
    if not isinstance(commercial_use, bool):
        raise ContentServiceError(
            "local Piper voice model must have an explicit commercial_use boolean"
        )
    voice_rights_status = (
        "commercial_permitted_pending_human_confirmation"
        if commercial_use
        else "noncommercial_only_human_confirmation_required"
    )

    job_id = f"local-media-{uuid4().hex}"
    content_root = (bus_store.BUS_ROOT / "content").resolve()
    output_dir = content_root / "local_media" / campaign_key / job_id
    if not output_dir.resolve().is_relative_to(content_root):
        raise ContentServiceError("local media output path escapes central_bus/content")
    job_manifest = {
        "schema_version": 1,
        "job_id": job_id,
        "campaign_id": canonical_id,
        "provider": "ffmpeg-cli",
        "tts_provider": "piper-local",
        "visual_provider": "three.js-pdoom-local",
        "script_filename": script_asset["filename"],
        "script_version": script_asset.get("version"),
        "execution": {
            "status": "in_progress",
            "automatic_execution": False,
            "requested_by": "content-creator MCP tool call",
            "runtime_gate": "synthetic_inputs_only_pending_independent_ffmpeg_verification",
        },
        "scope": "generated voice, original synthetic 3D scenes, scene-level captions, local FFmpeg CLI",
        "scene_count": len(scenes),
        "scene_seconds": scene_seconds,
        "duration_seconds": duration_seconds,
        "voice_model_license": model_license,
        "voice_model_rights_status": voice_rights_status,
        "tts_fallback": tts_mode,
        "visual_fallback": visual_mode,
        "fallback_requested": bool(tts_mode != "abort" or visual_mode != "abort"),
        "golden_video": golden_abs,
        "psnr_threshold_db": psnr_threshold if golden_abs is not None else None,
        "publication_status": "blocked_pending_human_approval_and_rights_review",
        "output_directory": output_dir.relative_to(
            bus_store.BUS_ROOT.resolve()
        ).as_posix(),
        "lifecycle_state": "scaffold",
    }
    job_asset = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "local-media-job", job_id),
                "content": json.dumps(
                    job_manifest, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "local_media_render_job",
                "lifecycle_state": "scaffold",
                "dependencies": [script_asset["filename"]],
                "metadata": {
                    "job_id": job_id,
                    "provider": "ffmpeg-cli",
                    "execution_status": "in_progress",
                    "media_rights_status": "human_confirmation_required",
                },
                "expected_campaign_version": campaign.get("version"),
            }
        ],
    )[0]

    payload = {
        "campaign_id": campaign_key,
        "output_dir": str(output_dir),
        "model_license": model_license,
        "scene_seconds": scene_seconds,
        "duration_seconds": duration_seconds,
        "scenes": scenes,
        "tts_fallback": tts_mode,
        "visual_fallback": visual_mode,
        "golden_video": golden_abs,
        "psnr_threshold_db": psnr_threshold,
    }
    try:
        render = _execute_local_media_pipeline(payload)
        video = render.get("video", {})
        video_path = Path(str(video.get("path", ""))).resolve(strict=True)
        if (
            not video_path.is_relative_to(output_dir.resolve())
            or not video_path.is_file()
        ):
            raise ContentServiceError(
                "local renderer output must be a file inside its isolated job directory"
            )
        if not isinstance(video.get("sha256"), str) or len(video["sha256"]) != 64:
            raise ContentServiceError(
                "local renderer did not return a valid output SHA-256"
            )
        execution_status = "completed"
        degraded = bool(render.get("degraded"))
        result_record = {
            "schema_version": 1,
            "job_id": job_id,
            "campaign_id": canonical_id,
            "provider": "ffmpeg-cli",
            "execution_status": execution_status,
            "execution_mode": render.get("execution_mode"),
            "render": render,
            "steps": render.get("steps"),
            "degraded": degraded,
            "fallbacks": render.get("fallbacks"),
            "sync_report": render.get("sync_report"),
            "psnr_report": render.get("psnr_report", []),
            "psnr_threshold_db": (
                render.get("psnr_threshold_db") if golden_abs is not None else None
            ),
            "golden_video": golden_abs,
            "manifest": render.get("manifest"),
            "manifest_check": render.get("manifest_check"),
            "sandbox": render.get("sandbox"),
            "egress": render.get("egress"),
            "egress_warning": render.get("egress_warning"),
            "tts_fallback": tts_mode,
            "visual_fallback": visual_mode,
            "lifecycle_state": "scaffold",
            "approval_effect": "none",
        }
    except (ContentServiceError, OSError, ValueError, TypeError, KeyError) as exc:
        execution_status = "failed"
        degraded = False
        # A failed job must not leave a viewable MP4 behind: drop any partial
        # output inside this job's isolated directory (best effort).
        try:
            if output_dir.is_dir():
                for mp4 in output_dir.glob("*.mp4"):
                    mp4.unlink()
        except OSError:
            pass
        result_record = {
            "schema_version": 1,
            "job_id": job_id,
            "campaign_id": canonical_id,
            "provider": "ffmpeg-cli",
            "execution_status": execution_status,
            "error": type(exc).__name__,
            "message": str(exc)[:1600],
            "steps": getattr(exc, "steps", None) or {},
            "degraded": False,
            "fallbacks": None,
            "sync_report": [],
            "sandbox": None,
            "egress": None,
            "egress_warning": None,
            "tts_fallback": tts_mode,
            "visual_fallback": visual_mode,
            "lifecycle_state": "scaffold",
            "approval_effect": "none",
        }

    result_asset = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "local-media-result", job_id),
                "content": json.dumps(
                    result_record, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "local_media_render_result",
                "lifecycle_state": "scaffold",
                "dependencies": [job_asset["filename"], script_asset["filename"]],
                "metadata": {
                    "job_id": job_id,
                    "provider": "ffmpeg-cli",
                    "execution_status": execution_status,
                    "media_rights_status": "human_confirmation_required",
                    "degraded": degraded,
                    "tts_fallback": tts_mode,
                    "visual_fallback": visual_mode,
                    "manifest_sha256": (result_record.get("manifest") or {}).get(
                        "manifest_sha256"
                    ),
                    "manifest_files": len(
                        (result_record.get("manifest") or {}).get("files", [])
                    ),
                    "psnr_threshold_db": result_record.get("psnr_threshold_db"),
                    "golden_video": golden_abs,
                    "sandbox_active": bool(
                        (result_record.get("sandbox") or {}).get("launcher_sandbox")
                    ),
                    "netns_isolated": bool(
                        (result_record.get("sandbox") or {}).get("netns_isolated")
                    ),
                    "limits_verified": bool(
                        (result_record.get("sandbox") or {}).get("limits_verified")
                    ),
                    "egress_peers_outside_loopback": int(
                        (result_record.get("egress") or {}).get(
                            "egress_peers_outside_loopback", 0
                        )
                    ),
                },
            }
        ],
    )[0]
    review = _review_campaign(canonical_id)
    failed = execution_status == "failed"
    sandbox_info = result_record.get("sandbox") or {}
    egress_info = result_record.get("egress") or {}
    return {
        "campaign_id": canonical_id,
        "job_id": job_id,
        "script_filename": script_asset["filename"],
        "script_version": script_asset.get("version"),
        "execution_status": execution_status,
        "execution_mode": "local_ffmpeg_cli",
        "job_manifest": {"filename": job_asset["filename"], "path": job_asset["path"]},
        "result_record": {
            "filename": result_asset["filename"],
            "path": result_asset["path"],
        },
        "render": result_record.get("render"),
        "steps": result_record.get("steps"),
        "degraded": degraded,
        "fallbacks": result_record.get("fallbacks"),
        "sync_report": result_record.get("sync_report"),
        "psnr_report": result_record.get("psnr_report", []),
        "psnr_threshold_db": result_record.get("psnr_threshold_db"),
        "manifest": result_record.get("manifest"),
        "sandbox": result_record.get("sandbox"),
        "egress": result_record.get("egress"),
        "sandbox_active": bool(sandbox_info.get("launcher_sandbox")),
        "netns_isolated": bool(sandbox_info.get("netns_isolated")),
        "limits_verified": bool(sandbox_info.get("limits_verified")),
        "egress_peers_outside_loopback": int(
            egress_info.get("egress_peers_outside_loopback", 0)
        ),
        "tts_fallback": tts_mode,
        "visual_fallback": visual_mode,
        "error": result_record.get("message") if failed else None,
        "publish_gate": review,
        "status": "failed" if failed else "review_required",
        "approval_required": not failed,
        "published": False,
    }


def design_audio_experience(
    campaign_id: str,
    script_filename: str,
) -> dict[str, Any]:
    """Create a rule-based audio cue sheet from a stored campaign script."""

    campaign_id = _required(campaign_id, "campaign_id")
    script_filename = _required(script_filename, "script_filename")
    script_asset, script = _campaign_script(campaign_id, script_filename)
    duration_match = re.search(r"\*\*Duration:\*\*\s*(\d+)\s*seconds", script)
    duration_seconds = int(duration_match.group(1)) if duration_match else None
    scenes: list[tuple[str, str, str]] = []
    for line in script.splitlines():
        if not line.strip().startswith("|"):
            continue
        columns = [column.strip() for column in line.strip().strip("|").split("|")]
        if len(columns) >= 3 and re.match(
            r"^\d+\s*(?:[–-]\s*\d+)?\s*s$", columns[0], re.I
        ):
            scenes.append((columns[0], columns[1], columns[2]))
    if not scenes:
        raise ContentServiceError("video script has no timestamped scenes to analyze")

    cue_rows = [
        "| Timestamp | Scene | Voice / emphasis | BGM and SFX proposal |",
        "|:--|:--|:--|:--|",
    ]
    for timestamp, scene, voiceover in scenes:
        cue_rows.append(
            f"| {timestamp} | {scene} | Clear, conversational delivery; "
            f"pause briefly before the key point. Source line: {voiceover} | "
            "Keep a restrained instrumental bed; use a soft transition cue only if needed. |"
        )
    content = (
        f"# Audio Cue Sheet — {campaign_id}\n\n"
        f"> **Source script:** {script_filename}\n"
        f"> **Total duration:** {duration_seconds if duration_seconds is not None else 'confirm with editor'} seconds\n"
        "> **Status:** proposal; human confirmation required\n\n"
        "## Mix Direction\n\n"
        "- **BGM mood:** restrained, focused, warm instrumental; confirm against the campaign brief.\n"
        "- **Voice emotion:** natural and clear; avoid overstating claims.\n"
        "- **SFX:** minimal transition accents only; no unlicensed samples.\n"
        "- **Pause / emphasis:** leave a short pause before each key message; tune to the final performance.\n\n"
        "## Cues\n\n" + "\n".join(cue_rows) + "\n\n## Rights and Consent\n\n"
        "Confirm BGM/SFX license and voice-clone consent before any provider use or publication.\n"
    )
    result = _store_assets(
        campaign_id,
        [
            {
                "task_id": _asset_task_id(campaign_id, "audio-cue", script_filename),
                "content": content,
                "extension": "md",
                "type": "audio_cue_sheet",
                "lifecycle_state": "scaffold",
                "source_references": script_asset.get("source_references"),
                "dependencies": [script_filename],
            }
        ],
    )[0]
    return {
        **result,
        "lifecycle_state": "scaffold",
        "duration_seconds": duration_seconds,
    }


def generate_voice_lipsync_prompt(
    campaign_id: str,
    script_filename: str,
    voice_profile: str,
) -> dict[str, Any]:
    """Store a voice/lip-sync configuration without calling any provider."""

    campaign_id = _required(campaign_id, "campaign_id")
    script_filename = _required(script_filename, "script_filename")
    profile = _required(voice_profile, "voice_profile")
    script_asset, script = _campaign_script(campaign_id, script_filename)
    script_text = script[:2_000]
    config = {
        "campaign_id": campaign_id,
        "source_script": script_filename,
        "voice_profile": profile,
        "voice_direction": "Natural, clear, conversational; preserve the script's wording.",
        "lip_sync_model": "Hedra",
        "input_text_source": "stored_video_script",
        "script_excerpt": script_text[:2_000],
        "provider_api_called": False,
        "voice_clone_consent": {
            "required_before_provider_use": True,
            "confirmed": False,
            "confirmation_source": None,
        },
        "media_rights": {
            "music_and_sfx_license_confirmation_required": True,
            "status": "human_confirmation_required",
        },
        "source_references": script_asset.get("source_references", []),
        "source_reference_status": script_asset.get(
            "source_reference_status", "none_provided"
        ),
        "lifecycle_state": "scaffold",
    }
    result = _store_assets(
        campaign_id,
        [
            {
                "task_id": _asset_task_id(campaign_id, "voice-config", script_filename),
                "content": json.dumps(
                    config, ensure_ascii=False, sort_keys=True, indent=2
                ),
                "extension": "json",
                "type": "voice_lipsync_config",
                "lifecycle_state": "scaffold",
                "source_references": script_asset.get("source_references"),
                "dependencies": [script_filename],
            }
        ],
    )[0]
    return {
        **result,
        "lifecycle_state": "scaffold",
        "provider_api_called": False,
        "voice_clone_consent_required": True,
    }


def save_human_edited_artifact(
    campaign_id: str,
    source_filename: str,
    edited_content: str,
    edit_note: str,
) -> dict[str, Any]:
    """Store a human-edited text artifact as a new campaign version."""

    campaign_key, canonical_id = _campaign_identity(campaign_id)
    filename = _required(source_filename, "source_filename")
    note = _required(edit_note, "edit_note")
    if not isinstance(edited_content, str) or not edited_content.strip():
        raise ContentServiceError("edited_content is required")
    if len(edited_content.encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise ContentServiceError(f"edited_content exceeds {MAX_PAYLOAD_BYTES} bytes")
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in {"md", "txt", "json"}:
        raise ContentServiceError("only text artifacts can be human-edited")

    campaign = _load_campaign(campaign_key)
    if campaign is None or campaign.get("campaign_id") != canonical_id:
        raise ContentServiceError(f"campaign not found: {canonical_id}")
    source_asset = next(
        (
            asset
            for asset in reversed(campaign.get("assets", []))
            if asset.get("filename") == filename
        ),
        None,
    )
    if source_asset is None:
        raise ContentServiceError(
            "source_filename must identify an artifact in this campaign"
        )
    if source_asset.get("type") in {"voiceover_audio"}:
        raise ContentServiceError(
            "binary audio artifacts cannot be human-edited as text"
        )
    _required(source_asset.get("type"), "source artifact type")

    result = _store_assets(
        canonical_id,
        [
            {
                "task_id": _asset_task_id(canonical_id, "human-edit", filename),
                "content": edited_content,
                "extension": extension,
                "type": source_asset["type"],
                "lifecycle_state": "human_edited",
                "source_references": source_asset.get("source_references"),
                "dependencies": source_asset.get("dependencies", []),
                "metadata": {
                    "supersedes": filename,
                    "edit_note": note,
                },
            }
        ],
    )[0]
    return {**result, "lifecycle_state": "human_edited"}


def ingest_client_generated_artifact(
    campaign_id: str,
    artifact_type: str,
    content: str,
    provenance: dict[str, str],
    source_references: list[str] | None = None,
) -> dict[str, Any]:
    """Store client-authored content without mislabeling its origin."""

    canonical_id = _campaign_identity(campaign_id)[1]
    kind = _required(artifact_type, "artifact_type").lower()
    if kind not in CLIENT_GENERATED_ARTIFACT_TYPES:
        raise ContentServiceError(
            f"artifact_type must be one of: {', '.join(sorted(CLIENT_GENERATED_ARTIFACT_TYPES))}"
        )
    if not isinstance(content, str) or not content.strip():
        raise ContentServiceError("content is required")
    if len(content.encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise ContentServiceError(f"content exceeds {MAX_PAYLOAD_BYTES} bytes")

    references = _validated_source_references(source_references)
    validated_provenance = _validated_provenance(provenance)
    task_id = _asset_task_id(canonical_id, "client-generated", f"{kind}-{uuid4().hex}")
    return _store_assets(
        canonical_id,
        [
            {
                "task_id": task_id,
                "content": content,
                "extension": "md",
                "type": kind,
                "lifecycle_state": "client_generated",
                "source_references": references,
                "metadata": {
                    "provenance": validated_provenance,
                    "provenance_status": "client_supplied_unverified",
                },
            }
        ],
    )[0]


def generate_voiceover(
    title: str,
    text: str,
    voice_id: str,
    model_id: str = "eleven_v4",
    language_code: str = "th",
    campaign_id: str | None = None,
) -> dict[str, Any]:
    """Generate one ElevenLabs voiceover explicitly requested by the caller."""

    title = _required(title, "title")
    text = _required(text, "text")
    voice_id = _required(voice_id, "voice_id")
    if len(voice_id) > 128 or any(ord(ch) < 33 for ch in voice_id):
        raise ContentServiceError(
            "voice_id must be a single ID of at most 128 characters"
        )
    if len(text) > MAX_VOICEOVER_CHARACTERS:
        raise ContentServiceError(
            f"text exceeds the {MAX_VOICEOVER_CHARACTERS}-character voice-generation limit"
        )
    model = str(model_id or "").strip()
    if model not in VOICEOVER_MODELS:
        raise ContentServiceError(
            f"model_id must be one of: {', '.join(sorted(VOICEOVER_MODELS))}"
        )
    language = str(language_code or "").strip().lower()
    if not re.fullmatch(r"[a-z]{2,3}", language):
        raise ContentServiceError(
            "language_code must be a 2- or 3-letter language code"
        )

    load_dotenv(dotenv_path=ROOT / ".env", override=False)
    if not os.environ.get("ELEVENLABS_API_KEY"):
        raise ContentServiceError(
            "ELEVENLABS_API_KEY is not available from the project .env file"
        )

    try:
        from elevenlabs.client import ElevenLabs

        client = ElevenLabs()
        chunks = client.text_to_speech.convert(
            voice_id=voice_id,
            text=text,
            model_id=model,
            language_code=language,
            output_format="mp3_44100_128",
        )
        audio = b"".join(chunks)
    except Exception as exc:
        # SDK exception text may contain request details; keep credentials and
        # user input out of the MCP error response.
        status_code = getattr(exc, "status_code", None)
        body = getattr(exc, "body", None)
        detail = body.get("detail") if isinstance(body, dict) else None
        api_message = detail.get("message") if isinstance(detail, dict) else None
        if status_code == 401 and isinstance(api_message, str):
            secret = os.environ.get("ELEVENLABS_API_KEY", "")
            if secret:
                api_message = api_message.replace(secret, "[redacted]")
            raise ContentServiceError(
                f"ElevenLabs authorization failed (HTTP 401): {api_message[:240]}"
            ) from exc
        raise ContentServiceError(
            f"ElevenLabs request failed (HTTP {status_code or 'unknown'})"
        ) from exc
    if not audio:
        raise ContentServiceError("ElevenLabs returned an empty audio response")

    slug = slugify(title)
    transcript = (
        f"# Voiceover Draft — {title}\n\n"
        f"> **Model:** {model}\n"
        f"> **Language:** {language}\n"
        f"> **Characters:** {len(text)}\n"
        "> **Audio:** stored alongside this script in the Content bus\n\n"
        "## Script\n\n"
        f"{text}\n\n"
        "## Review\n\n"
        "Human review is required before publication.\n"
    )
    stored = _store_assets(
        campaign_id,
        [
            {
                "task_id": (
                    _asset_task_id(campaign_id, "voiceover", title)
                    if campaign_id
                    else f"voiceover-{slug[:50]}"
                ),
                "content": audio,
                "extension": "mp3",
                "binary": True,
                "type": "voiceover_audio",
                "lifecycle_state": "llm_generated",
            },
            {
                "task_id": (
                    _asset_task_id(campaign_id, "voice-script", title)
                    if campaign_id
                    else f"voiceover-script-{slug[:43]}"
                ),
                "content": transcript,
                "extension": "md",
                "type": "voiceover_transcript",
                "lifecycle_state": "llm_generated",
            },
        ],
    )
    audio_result, transcript_result = stored
    return _manifest(
        audio_result,
        title=title,
        model_id=model,
        language_code=language,
        output_format="mp3_44100_128",
        characters=len(text),
        transcript={
            "filename": transcript_result["filename"],
            "path": transcript_result["path"],
        },
        human_review_required=True,
        publish_action="blocked_until_human_approval",
        lifecycle_state="llm_generated",
    )


def _campaign_manifest_summary(campaign: dict[str, Any]) -> dict[str, Any]:
    return {
        "campaign_id": campaign["campaign_id"],
        "version": campaign["version"],
        "status": campaign["status"],
        "source_references": campaign.get("source_references", []),
        "assets": [
            {
                "filename": asset["filename"],
                "version": asset["version"],
                "type": asset["type"],
                "status": asset["status"],
                "source_references": asset.get("source_references", []),
                "provenance": asset.get("provenance"),
                "provenance_status": asset.get("provenance_status"),
            }
            for asset in campaign.get("assets", [])
        ],
        "review": campaign.get("review"),
        "approved_version": campaign.get("approved_version"),
        "removed_assets": [
            record.get("filename") for record in campaign.get("removal_records", [])
        ],
    }


def _campaign_check(
    check: str,
    ok: bool,
    detail: str,
) -> dict[str, Any]:
    return {"check": check, "ok": bool(ok), "detail": detail}


def _classify_source_reference(reference: str) -> str:
    value = str(reference or "").strip()
    if re.match(r"^https?://", value, re.IGNORECASE):
        return "url"
    if (
        "/" in value
        or value.endswith(".md")
        or value.startswith("decisions/")
        or value.startswith("docs/")
    ):
        return "repo_path"
    return "citation"


def _auto_verify_source_references(
    source_references: list[str],
    all_text: str,
) -> list[dict[str, Any]]:
    """Auto-check each source reference; never approves, only reports.

    - url: must be syntactically valid AND appear verbatim in campaign text
      (URL+quote match — the claim must quote/cite the URL it lists).
    - repo_path: must stay inside the repo (no .. / absolute), the file must
      exist under ROOT, and the reference string must be mentioned in text.
    - citation: free-text citation must appear verbatim in campaign text.

    Returns per-reference {reference, kind, ok, detail}. Human confirmation
    is a separate flag (confirm_source_verification); gate passes only when
    auto-check passes AND the human flag is pinned to the current version.
    """
    results: list[dict[str, Any]] = []
    haystack = str(all_text or "")
    for reference in source_references or []:
        value = str(reference or "").strip()
        kind = _classify_source_reference(value)
        if not value:
            results.append(
                {"reference": value, "kind": kind, "ok": False, "detail": "ว่างเปล่า"}
            )
            continue
        if kind == "url":
            valid = bool(
                re.match(r"^https?://[^\s/$.?#].[^\s]*$", value, re.IGNORECASE)
            )
            mentioned = value in haystack
            ok = valid and mentioned
            if not valid:
                detail = "URL ไม่ถูกต้องตามรูปแบบ"
            elif not mentioned:
                detail = "URL ไม่อยู่ในเนื้อหา campaign (ต้อง quote/cite URL ที่อ้าง)"
            else:
                detail = "URL ถูกต้องและพบ quote ตรงในเนื้อหา"
            results.append(
                {"reference": value, "kind": kind, "ok": ok, "detail": detail}
            )
            continue
        if kind == "repo_path":
            candidate = Path(value)
            if value.startswith("/") or ".." in candidate.parts:
                results.append(
                    {
                        "reference": value,
                        "kind": kind,
                        "ok": False,
                        "detail": "path ต้องอยู่ภายใน repo (ห้าม .. / absolute)",
                    }
                )
                continue
            target = (ROOT / value).resolve(strict=False)
            try:
                inside = target.is_relative_to(ROOT.resolve())
            except (OSError, ValueError):
                inside = False
            exists = inside and target.is_file()
            mentioned = value in haystack
            ok = bool(exists and mentioned)
            if not inside:
                detail = "path อยู่นอก repo"
            elif not exists:
                detail = f"ไม่พบไฟล์ใน repo: {value}"
            elif not mentioned:
                detail = "path ไม่ถูกอ้างถึงในเนื้อหา campaign"
            else:
                detail = f"พบไฟล์ใน repo และถูกอ้างถึง ({target.stat().st_size} bytes)"
            results.append(
                {"reference": value, "kind": kind, "ok": ok, "detail": detail}
            )
            continue
        mentioned = value in haystack
        results.append(
            {
                "reference": value,
                "kind": kind,
                "ok": bool(mentioned),
                "detail": "พบ citation ตรงในเนื้อหา"
                if mentioned
                else "citation ไม่ปรากฏในเนื้อหา campaign",
            }
        )
    return results


def _summarize_rights_status(assets: list[dict[str, Any]]) -> tuple[bool, str]:
    """Evaluate the media-rights gate check under the round-2 flow.

    Passes only when every asset has media_rights_status == "confirmed".
    Statuses are set ONLY via confirm_media_rights:
    - synthetic_internal auto-confirms (system) for eligible types,
      recorded as internal_synthetic non-commercial-only.
    - external/mixed require license_proof + human confirmed_by.
    Legacy assets default to human_confirmation_required, so old campaigns
    (e.g. gate72 v7) stay REVIEW until the flow is explicitly run.
    """
    if not assets:
        return False, "ยังไม่มี asset ให้ยืนยันสิทธิ์"
    pending = [
        str(asset.get("filename"))
        for asset in assets
        if asset.get("media_rights_status") != "confirmed"
    ]
    if pending:
        return (
            False,
            f"ต้องยืนยันลิขสิทธิ์ภาพ/เพลง/เสียงก่อนเผยแพร่ ({len(pending)} ค้าง: "
            + ", ".join(pending[:3])
            + ("" if len(pending) <= 3 else f" +{len(pending) - 3} อื่นๆ")
            + ")",
        )
    auto = sum(
        1 for asset in assets if asset.get("rights_origin") == "synthetic_internal"
    )
    human = len(assets) - auto
    parts = []
    if auto:
        parts.append(f"auto internal_synthetic {auto}")
    if human:
        parts.append(f"human license_proof {human}")
    return True, "ยืนยันสิทธิ์ครบทุก asset (" + ", ".join(parts) + ")"


def _latest_local_render_failed(assets: list[dict[str, Any]]) -> bool:
    failed = False
    for asset in assets:
        if asset.get("type") != "local_media_render_result":
            continue
        status = asset.get("execution_status")
        if status is None:
            try:
                record = json.loads(
                    fetch_from_bus(DEPARTMENT, asset["filename"])["content"]
                )
            except (json.JSONDecodeError, KeyError) as exc:
                raise ContentServiceError(
                    "local media render record is not valid JSON"
                ) from exc
            status = record.get("execution_status")
        if status == "failed":
            failed = True
        elif status == "completed":
            failed = False
    return failed


def _latest_degraded_local_render(
    assets: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Return the record of the latest completed local render if it used a fallback.

    A degraded (fallback) render is completed but must stay visible: the gate
    adds a failing "degraded" check so it is never presented as a clean pass.
    Human approval may still override it explicitly via the existing
    overrides_failed_checks mechanism — degraded alone never blocks approval.
    """

    degraded_record: dict[str, Any] | None = None
    for asset in assets:
        if asset.get("type") != "local_media_render_result":
            continue
        status = asset.get("execution_status")
        record: dict[str, Any] | None = None
        if status is None:
            try:
                record = json.loads(
                    fetch_from_bus(DEPARTMENT, asset["filename"])["content"]
                )
            except (json.JSONDecodeError, KeyError) as exc:
                raise ContentServiceError(
                    "local media render record is not valid JSON"
                ) from exc
            status = record.get("execution_status")
        if status == "failed":
            degraded_record = None
        elif status == "completed":
            if asset.get("degraded") is True:
                degraded_record = record or {
                    "degraded": True,
                    "fallbacks": asset.get("fallbacks"),
                }
            else:
                if record is None:
                    try:
                        record = json.loads(
                            fetch_from_bus(DEPARTMENT, asset["filename"])["content"]
                        )
                    except (json.JSONDecodeError, KeyError) as exc:
                        raise ContentServiceError(
                            "local media render record is not valid JSON"
                        ) from exc
                degraded_record = record if record.get("degraded") else None
    return degraded_record


def _latest_manifest_file(campaign_key: str) -> dict[str, Any] | None:
    prefix = f"campaign-{campaign_key}-manifest_"
    best: dict[str, Any] | None = None
    best_revision = -1
    best_updated = ""
    for item in list_department_bus(DEPARTMENT)["files"]:
        filename = item["filename"]
        if not filename.startswith(prefix) or not filename.endswith(".json"):
            continue
        try:
            snapshot = json.loads(fetch_from_bus(DEPARTMENT, filename)["content"])
        except json.JSONDecodeError as exc:
            raise ContentServiceError("campaign manifest is not valid JSON") from exc
        if snapshot.get("campaign_key") != campaign_key:
            continue
        revision = int(snapshot.get("revision", 0))
        updated = snapshot.get("updated_at", "")
        if revision > best_revision or (
            revision == best_revision and updated > best_updated
        ):
            best_revision = revision
            best_updated = updated
            best = {"filename": filename, "path": item.get("path")}
    return best


def _review_campaign(campaign_id: str) -> dict[str, Any]:
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None or campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(f"campaign not found: {canonical_id}")

        text_assets: list[tuple[dict[str, Any], str]] = []
        for asset in campaign.get("assets", []):
            extension = Path(asset["filename"]).suffix.lower()
            if extension not in {".md", ".txt", ".json"}:
                continue
            text_assets.append(
                (asset, fetch_from_bus(DEPARTMENT, asset["filename"])["content"])
            )

        all_text = "\n\n".join(content for _, content in text_assets)
        primary_text = "\n\n".join(
            content
            for asset, content in text_assets
            if asset.get("type") in PRIMARY_CONTENT_ARTIFACT_TYPES
        )
        redaction = redact(all_text)
        gate = publish_gate(primary_text, redaction=redaction)
        assets = campaign.get("assets", [])
        types = {asset.get("type") for asset in assets}
        latest_script = next(
            (
                asset
                for asset in reversed(assets)
                if asset.get("type") == "video_script"
            ),
            None,
        )
        audio_cue_is_current = latest_script is None or any(
            asset.get("type") == "audio_cue_sheet"
            and latest_script["filename"] in asset.get("dependencies", [])
            for asset in assets
        )
        latest_cue = next(
            (
                asset
                for asset in reversed(assets)
                if latest_script
                and asset.get("type") == "audio_cue_sheet"
                and latest_script["filename"] in asset.get("dependencies", [])
            ),
            None,
        )
        latest_render_asset = next(
            (
                asset
                for asset in reversed(assets)
                if asset.get("type") == "concat_render_result"
            ),
            None,
        )
        media_workflow: dict[str, Any] = {
            "mode": "concat",
            "status": "not_started",
            "render": "not_started",
            "audio_review": "not_started",
            "ready_for_human_review": None,
        }
        if latest_render_asset:
            try:
                render_record = json.loads(
                    fetch_from_bus(DEPARTMENT, latest_render_asset["filename"])[
                        "content"
                    ]
                )
            except json.JSONDecodeError as exc:
                raise ContentServiceError(
                    "latest Concat render record is not valid JSON"
                ) from exc
            render_output = render_record.get("output")
            render_dependencies = set(latest_render_asset.get("dependencies", []))
            sound_delivery_filename = render_record.get("sound_delivery_filename")
            sound_delivery_is_current = True
            if sound_delivery_filename:
                sound_delivery_asset = next(
                    (
                        asset
                        for asset in assets
                        if asset.get("filename") == sound_delivery_filename
                        and asset.get("type") == "sound_delivery"
                    ),
                    None,
                )
                sound_delivery_is_current = bool(
                    sound_delivery_asset
                    and latest_script
                    and latest_cue
                    and latest_script["filename"]
                    in sound_delivery_asset.get("dependencies", [])
                    and latest_cue["filename"]
                    in sound_delivery_asset.get("dependencies", [])
                    and sound_delivery_filename in render_dependencies
                )
            render_is_current = bool(
                render_record.get("execution_status") == "completed"
                and isinstance(render_output, dict)
                and isinstance(render_output.get("path"), str)
                and isinstance(render_output.get("sha256"), str)
                and latest_script
                and latest_cue
                and render_record.get("script_filename") == latest_script["filename"]
                and render_record.get("audio_cue_sheet_filename")
                == latest_cue["filename"]
                and latest_script["filename"] in render_dependencies
                and latest_cue["filename"] in render_dependencies
                and sound_delivery_is_current
            )
            latest_audio_review_asset = next(
                (
                    asset
                    for asset in reversed(assets)
                    if asset.get("type") == "sound_review_report"
                    and latest_render_asset["filename"] in asset.get("dependencies", [])
                ),
                None,
            )
            audio_review_is_current = False
            if latest_audio_review_asset and render_is_current:
                try:
                    audio_review_record = json.loads(
                        fetch_from_bus(
                            DEPARTMENT, latest_audio_review_asset["filename"]
                        )["content"]
                    )
                except json.JSONDecodeError as exc:
                    raise ContentServiceError(
                        "latest Earshot review record is not valid JSON"
                    ) from exc
                audio_report = audio_review_record.get("report")
                audio_review_is_current = bool(
                    isinstance(audio_report, dict)
                    and audio_report.get("render_result_filename")
                    == latest_render_asset["filename"]
                    and audio_report.get("render_output_path")
                    == render_output.get("path")
                    and audio_report.get("render_output_sha256")
                    == render_output.get("sha256")
                )
            media_workflow = {
                "mode": "concat",
                "status": "ready_for_human_review"
                if render_is_current and audio_review_is_current
                else "blocked",
                "render": "complete" if render_is_current else "blocked_or_stale",
                "audio_review": "complete"
                if audio_review_is_current
                else "blocked_or_missing",
                "render_result_filename": latest_render_asset["filename"],
                "audio_review_filename": (
                    latest_audio_review_asset["filename"]
                    if audio_review_is_current
                    else None
                ),
                "ready_for_human_review": render_is_current and audio_review_is_current,
            }
        source_references = campaign.get("source_references", [])
        source_auto = _auto_verify_source_references(source_references, all_text)
        source_human = campaign.get("source_verification") or {}
        source_human_ok = bool(
            source_human.get("verified_by")
            and source_human.get("version") == campaign.get("version")
        )
        source_auto_ok = bool(source_references) and all(
            item.get("ok") for item in source_auto
        )
        source_ok = bool(source_auto_ok and source_human_ok)
        if not source_references:
            source_detail = "ยังไม่มีแหล่งอ้างอิง"
        elif not source_auto_ok:
            bad = [item for item in source_auto if not item.get("ok")]
            source_detail = (
                f"auto-check ไม่ผ่าน {len(bad)}/{len(source_auto)}: "
                + "; ".join(
                    f"{item['reference']} ({item['detail']})" for item in bad[:2]
                )
            )
        elif not source_human_ok:
            source_detail = (
                f"auto-check ผ่าน {len(source_auto)}/{len(source_auto)} "
                "แต่ยังไม่มี human confirm flag สำหรับเวอร์ชันนี้"
            )
        else:
            source_detail = (
                f"auto-check ผ่าน {len(source_auto)}/{len(source_auto)} + "
                f"human confirm โดย {source_human.get('verified_by')} "
                f"({source_human.get('verified_at', '')})"
            )
        rights_ok, rights_detail = _summarize_rights_status(assets)
        checks = [
            _campaign_check(
                "dependencies: primary content",
                bool(types & PRIMARY_CONTENT_ARTIFACT_TYPES),
                "พบ draft/script"
                if types & PRIMARY_CONTENT_ARTIFACT_TYPES
                else "ต้องมี draft หรือ video script",
            ),
            _campaign_check(
                "dependencies: visual prompt",
                "visual_prompt" in types,
                "พบ visual prompt"
                if "visual_prompt" in types
                else "ยังไม่มี visual prompt",
            ),
            _campaign_check(
                "dependencies: audio cue sheet",
                "video_script" not in types or audio_cue_is_current,
                "audio cue อ้างถึงสคริปต์ล่าสุด"
                if audio_cue_is_current
                else "ต้องสร้าง audio cue sheet ใหม่จากสคริปต์ล่าสุด",
            ),
            _campaign_check(
                "claims: source references supplied",
                bool(source_references),
                f"พบ {len(source_references)} รายการ"
                if source_references
                else "ยังไม่มีแหล่งอ้างอิง",
            ),
            _campaign_check(
                "claims: source verification",
                source_ok,
                source_detail,
            ),
            _campaign_check(
                "media rights",
                rights_ok,
                rights_detail,
            ),
            _campaign_check(
                "redaction",
                redaction.ok,
                "ไม่พบรายการค้างตรวจ"
                if redaction.ok
                else "พบข้อมูลที่ต้อง redact หรือให้มนุษย์ตรวจ",
            ),
        ]
        degraded_render = _latest_degraded_local_render(assets)
        local_render_degraded = degraded_render is not None
        if local_render_degraded:
            fallbacks = (degraded_render or {}).get("fallbacks")
            checks.append(
                _campaign_check(
                    "media: local render used fallback (degraded)",
                    False,
                    "latest local render completed with fallback audio/visual "
                    f"(fallbacks={json.dumps(fallbacks, ensure_ascii=False)}); "
                    "human must explicitly acknowledge degraded media before approval",
                )
            )
        if latest_render_asset:
            checks.extend(
                [
                    _campaign_check(
                        "media: latest Concat render is complete and current",
                        media_workflow["render"] == "complete",
                        "render, script, cue sheet, and sound delivery match"
                        if media_workflow["render"] == "complete"
                        else "run or rerun Concat after finalizing the latest script, cue sheet, and SFX delivery",
                    ),
                    _campaign_check(
                        "media: Earshot review matches latest render",
                        media_workflow["audio_review"] == "complete",
                        "final audio QA is linked to the current render checksum"
                        if media_workflow["audio_review"] == "complete"
                        else "review the latest Concat output with sound_review_campaign_audio",
                    ),
                ]
            )
        checks.extend(
            {
                "check": item["rule"],
                "ok": item["ok"],
                "detail": item.get("detail", ""),
            }
            for item in gate.checks
            if item["rule"].startswith("R")
        )
        gate_passed = all(item["ok"] for item in checks)
        failed_checks = [item["check"] for item in checks if not item["ok"]]
        approved_for_version = (
            campaign.get("approved_version") is not None
            and campaign.get("approved_version") == campaign["version"]
        )
        local_render_failed = _latest_local_render_failed(assets)
        if local_render_failed:
            approved_for_version = False
            gate_passed = False
        if local_render_failed:
            decision = (
                "review_required; latest local media render failed; "
                "rerun the local render and review before human approval."
            )
        elif approved_for_version:
            decision = (
                f"approved; human approval for {campaign['version']} overrides "
                f"{len(failed_checks)} failed check(s); not published."
            )
        else:
            decision = "review_required; human approval is still required."
        report_lines = [
            "# Campaign Publish Gate",
            "",
            f"- **Campaign:** {canonical_id}",
            f"- **Version reviewed:** {campaign['version']}",
            f"- **Decision:** {decision}",
            "",
            "## Checks",
        ]
        report_lines.extend(
            f"- {'PASS' if item['ok'] else 'REVIEW'} — {item['check']}: {item['detail']}"
            for item in checks
        )
        client_provenance = [
            asset
            for asset in assets
            if asset.get("provenance_status") == "client_supplied_unverified"
        ]
        if client_provenance:
            report_lines.extend(["", "## Client-supplied provenance"])
            report_lines.extend(
                "- `{}; client={}; provider={}; model={}` (self-reported; not authenticated)".format(
                    asset["filename"],
                    asset["provenance"].get("client", ""),
                    asset["provenance"].get("provider") or "unspecified",
                    asset["provenance"].get("model") or "unspecified",
                )
                for asset in client_provenance
            )
        report_lines.extend(
            ["", "## Redaction and R1–R5 detail", gate_report_md(redaction, gate)]
        )
        if source_auto:
            report_lines.extend(["", "## Source auto-check"])
            report_lines.extend(
                f"- {'PASS' if item.get('ok') else 'REVIEW'} — "
                f"{item.get('reference')} [{item.get('kind')}]: {item.get('detail')}"
                for item in source_auto
            )
            if source_human_ok:
                report_lines.append(
                    f"- human confirm: {source_human.get('verified_by')} "
                    f"at {source_human.get('verified_at', '')} "
                    f"for {source_human.get('version', '')}"
                    + (
                        f" — {source_human.get('note')}"
                        if source_human.get("note")
                        else ""
                    )
                )
            else:
                report_lines.append("- human confirm: ยังไม่มีสำหรับเวอร์ชันนี้")
        rights_lines = [
            f"- `{asset.get('filename')}`: {asset.get('media_rights_status')}"
            + (
                f" ({asset.get('rights_origin')}"
                + (
                    f"; {asset.get('rights_proof')}"
                    if asset.get("rights_proof")
                    else ""
                )
                + ")"
                if asset.get("rights_origin")
                else ""
            )
            for asset in assets
        ]
        if rights_lines:
            report_lines.extend(["", "## Media rights"])
            report_lines.extend(rights_lines)
        report_task = _asset_task_id(canonical_id, "publish-gate", campaign["version"])
        report_result = submit_to_bus(
            DEPARTMENT, report_task, "\n".join(report_lines), "md"
        )
        review = {
            "status": "approved" if approved_for_version else "review_required",
            "version": campaign["version"],
            "gate_passed": gate_passed,
            "degraded": local_render_degraded,
            "approval_required": not approved_for_version,
            "overrides_failed_checks": failed_checks if approved_for_version else [],
            "published": False,
            "checks": checks,
            "source_auto_checks": source_auto,
            "source_verification": source_human if source_human else None,
            "media_workflow": media_workflow,
            "report": {
                "filename": report_result["filename"],
                "path": report_result["path"],
            },
            "reviewed_at": _now(),
        }
        campaign["status"] = "approved" if approved_for_version else "review_required"
        campaign["review"] = review
        manifest_file = _save_campaign(campaign)
        return {
            "campaign_id": canonical_id,
            "version": campaign["version"],
            "status": review["status"],
            "gate_passed": gate_passed,
            "degraded": local_render_degraded,
            "approval_required": review["approval_required"],
            "overrides_failed_checks": review["overrides_failed_checks"],
            "published": False,
            "checks": checks,
            "source_auto_checks": source_auto,
            "source_verification": source_human if source_human else None,
            "media_workflow": media_workflow,
            "manifest": _campaign_manifest_summary(campaign),
            "campaign_manifest": manifest_file,
            "report": review["report"],
            "publish_action": (
                "blocked_render_failed"
                if local_render_failed
                else (
                    "approved_pending_separate_publish_step"
                    if approved_for_version
                    else "blocked_until_human_approval"
                )
            ),
        }


def review_publish_gate(
    filename: str | None = None,
    campaign_id: str | None = None,
) -> dict[str, Any]:
    if campaign_id:
        campaign_key, canonical_id = _campaign_identity(campaign_id)
        if _load_campaign(campaign_key) is not None:
            return _review_campaign(canonical_id)
    if not filename and campaign_id:
        # Backward-compatible positional calls used to pass a filename only.
        filename = campaign_id
    if not filename:
        raise ContentServiceError("campaign_id or filename is required")

    fetched = fetch_from_bus(DEPARTMENT, filename)
    redaction = redact(fetched["content"])
    gate = publish_gate(fetched["content"], redaction=redaction)
    report = gate_report_md(redaction, gate)
    report_stem = _truncate_slug(slugify(Path(filename).stem, "review"), 51).rstrip(
        "-_"
    )
    report_task = f"{report_stem or 'review'}_publish_gate"
    report_result = submit_to_bus(
        DEPARTMENT,
        report_task,
        report,
        "md",
    )
    return {
        "status": "review_required",
        "department": "content-creator",
        "filename": fetched["filename"],
        "gate_passed": gate.passed,
        "approval_required": True,
        "redaction": redaction.summary(),
        "checks": gate.checks,
        "report": {
            "filename": report_result["filename"],
            "path": report_result["path"],
        },
        "publish_action": "blocked_until_human_approval",
    }


def remove_campaign_asset(
    campaign_id: str,
    filename: str,
    reason: str = "",
) -> dict[str, Any]:
    """Remove one asset from a campaign manifest (A1 — asset removal).

    The manifest is the review input: ``_review_campaign`` aggregates text
    from listed assets only, so dropping the entry here is what stops one bad
    asset from failing every future gate run. Payload bytes stay on the bus
    (audit trail + reversible); the campaign version bumps and any review or
    approval is cleared because approval covered the previous asset set.
    """

    campaign_key, canonical_id = _campaign_identity(campaign_id)
    target = str(filename or "").strip()
    if not target:
        raise ContentServiceError("filename is required")
    note = str(reason or "").strip()
    if len(note) > 500:
        raise ContentServiceError("reason must be at most 500 characters")

    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None or campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(f"campaign not found: {canonical_id}")
        assets = campaign.get("assets", [])
        match = next((a for a in assets if a.get("filename") == target), None)
        if match is None:
            raise ContentServiceError(f"asset not found in campaign: {target}")

        remaining = [a for a in assets if a.get("filename") != target]
        dependents = [
            str(a.get("filename"))
            for a in remaining
            if target in (a.get("dependencies") or [])
        ]

        version_number = int(campaign.get("version_number", 0)) + 1
        campaign["version_number"] = version_number
        campaign["version"] = f"v{version_number}"
        campaign["assets"] = remaining
        campaign["status"] = (
            str(remaining[-1].get("status") or "scaffold") if remaining else "scaffold"
        )
        campaign["review"] = None
        campaign["approved_version"] = None
        tombstone = {
            "filename": match.get("filename"),
            "type": match.get("type"),
            "removed_from_version": match.get("version"),
            "removed_at": _now(),
            "reason": note or None,
            "file_retained_on_bus": True,
        }
        campaign.setdefault("removal_records", []).append(tombstone)
        manifest_file = _save_campaign(campaign)

    return {
        "campaign_id": canonical_id,
        "operation_status": "removed",
        "removed": {
            "filename": match.get("filename"),
            "type": match.get("type"),
            "version": match.get("version"),
        },
        "version": campaign["version"],
        "remaining_asset_count": len(remaining),
        "dependent_assets": dependents,
        "review_reset": True,
        "approval_reset": True,
        "file_retained_on_bus": True,
        "removal_record": tombstone,
        "campaign_manifest": manifest_file,
    }


def record_human_approval(
    campaign_id: str,
    version: str,
    approver_note: str,
) -> dict[str, Any]:
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    note = _required(approver_note, "approver_note")
    normalized_version = str(version or "").strip().lower()
    if normalized_version.isdigit():
        normalized_version = f"v{normalized_version}"
    if not re.fullmatch(r"v\d+", normalized_version):
        raise ContentServiceError("version must use vN format, for example v3")

    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None or campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(f"campaign not found: {canonical_id}")
        if normalized_version != campaign.get("version"):
            raise ContentServiceError(
                f"approval version mismatch; current campaign version is {campaign.get('version')}"
            )
        review = campaign.get("review") or {}
        if review.get("version") != normalized_version:
            raise ContentServiceError(
                "run review_publish_gate for this exact campaign version first"
            )
        media_workflow_started = any(
            asset.get("type") == "concat_render_result"
            for asset in campaign.get("assets", [])
        )
        if media_workflow_started and not (
            review.get("media_workflow", {}).get("ready_for_human_review") is True
        ):
            raise ContentServiceError(
                "complete a current Concat render and Earshot review before human approval"
            )
        if _latest_local_render_failed(campaign.get("assets", [])):
            raise ContentServiceError(
                "latest local media render failed; rerun the local render and review before human approval"
            )
        if campaign.get("approved_version") == normalized_version:
            existing_records = [
                record
                for record in campaign.get("approval_records", [])
                if record.get("version") == normalized_version
            ]
            if existing_records:
                existing = existing_records[-1]
                manifest_file = _latest_manifest_file(campaign_key)
                return {
                    "campaign_id": canonical_id,
                    "version": normalized_version,
                    "status": "approved",
                    "approval_required": False,
                    "gate_passed": bool(existing.get("gate_passed")),
                    "overrides_failed_checks": existing.get(
                        "overrides_failed_checks", []
                    ),
                    "published": False,
                    "approval_record": {
                        "filename": existing["filename"],
                        "path": existing["path"],
                    },
                    "campaign_manifest": manifest_file,
                }
        failed_checks = [
            item.get("check", "unknown")
            for item in review.get("checks", [])
            if not item.get("ok")
        ]

        approval = {
            "campaign_id": canonical_id,
            "version": normalized_version,
            "status": "approved",
            "recorded_at": _now(),
            "recorded_by": "human MCP caller; identity is not independently authenticated",
            "approver_note": note,
            "gate_passed": bool(review.get("gate_passed")),
            "overrides_failed_checks": failed_checks,
            "review_report": review.get("report"),
        }
        approval_result = submit_to_bus(
            DEPARTMENT,
            _asset_task_id(canonical_id, "approval", normalized_version),
            json.dumps(approval, ensure_ascii=False, sort_keys=True, indent=2),
            "json",
        )
        approval_record = {
            **approval,
            "filename": approval_result["filename"],
            "path": approval_result["path"],
        }
        campaign.setdefault("approval_records", []).append(approval_record)
        campaign["status"] = "approved"
        campaign["approved_version"] = normalized_version
        manifest_file = _save_campaign(campaign)
        return {
            "campaign_id": canonical_id,
            "version": normalized_version,
            "status": "approved",
            "approval_required": False,
            "gate_passed": bool(review.get("gate_passed")),
            "overrides_failed_checks": failed_checks,
            "published": False,
            "approval_record": {
                "filename": approval_result["filename"],
                "path": approval_result["path"],
            },
            "campaign_manifest": manifest_file,
        }


def confirm_media_rights(
    campaign_id: str,
    filename: str,
    rights_origin: str,
    license_proof: str | None = None,
    confirmed_by: str | None = None,
) -> dict[str, Any]:
    """Confirm media rights for one asset via the round-2 flow.

    - rights_origin="synthetic_internal": auto-confirm for eligible synthetic
      types. No license_proof required; records system auto-confirmation as
      internal_synthetic non-commercial-only (Piper CC-BY-NC-SA-3.0).
      Rejects external-only types (e.g. voiceover_audio from ElevenLabs).
    - rights_origin in {"external", "mixed"}: requires license_proof
      (1-500 chars, e.g. SPDX / license URL / consent record) AND
      confirmed_by (human id, 1-80 chars).

    Bumps the campaign version and resets review/approval because the gate
    input changed. Never publishes; publish still needs record_human_approval
    for the exact version plus a separate publish step.
    """
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    target = str(filename or "").strip()
    if not target:
        raise ContentServiceError("filename is required")
    origin = str(rights_origin or "").strip().lower()
    if origin not in RIGHTS_ORIGINS:
        raise ContentServiceError(
            "rights_origin must be one of: synthetic_internal, external, mixed"
        )
    proof = str(license_proof or "").strip()
    confirmer = str(confirmed_by or "").strip()
    if len(proof) > 500:
        raise ContentServiceError("license_proof must be at most 500 characters")
    if len(confirmer) > 80:
        raise ContentServiceError("confirmed_by must be at most 80 characters")

    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None or campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(f"campaign not found: {canonical_id}")
        asset = next(
            (a for a in campaign.get("assets", []) if a.get("filename") == target),
            None,
        )
        if asset is None:
            raise ContentServiceError(f"asset not found in campaign: {target}")
        asset_type = str(asset.get("type") or "")

        if origin == "synthetic_internal":
            if asset_type in RIGHTS_EXTERNAL_ONLY_TYPES:
                raise ContentServiceError(
                    f"type {asset_type} is external-provider audio and cannot "
                    "auto-confirm as synthetic_internal; use external with license_proof"
                )
            if asset_type not in RIGHTS_AUTO_ELIGIBLE_TYPES:
                raise ContentServiceError(
                    f"type {asset_type} is not eligible for synthetic auto-confirm"
                )
            asset["media_rights_status"] = "confirmed"
            asset["rights_origin"] = "synthetic_internal"
            asset["rights_proof"] = (
                "auto: synthetic internal pipeline only "
                "(Piper TTS + FFmpeg synthetic visuals, no external "
                "image/music/footage); non-commercial-only "
                "(Piper CC-BY-NC-SA-3.0)"
            )
            asset["rights_confirmed_by"] = "system:auto-internal_synthetic"
            asset["rights_confirmed_at"] = _now()
        else:
            if not proof:
                raise ContentServiceError(
                    "license_proof is required for external/mixed "
                    "(SPDX, license URL, or consent record, 1-500 chars)"
                )
            if not confirmer:
                raise ContentServiceError(
                    "confirmed_by (human id) is required for external/mixed"
                )
            asset["media_rights_status"] = "confirmed"
            asset["rights_origin"] = origin
            asset["rights_proof"] = proof
            asset["rights_confirmed_by"] = confirmer
            asset["rights_confirmed_at"] = _now()

        version_number = int(campaign.get("version_number", 0)) + 1
        campaign["version_number"] = version_number
        campaign["version"] = f"v{version_number}"
        campaign["review"] = None
        campaign["approved_version"] = None
        manifest_file = _save_campaign(campaign)
        return {
            "campaign_id": canonical_id,
            "filename": target,
            "type": asset_type,
            "version": campaign["version"],
            "media_rights_status": asset["media_rights_status"],
            "rights_origin": asset["rights_origin"],
            "rights_confirmed_by": asset["rights_confirmed_by"],
            "review_reset": True,
            "approval_reset": True,
            "published": False,
            "campaign_manifest": manifest_file,
        }


def confirm_source_verification(
    campaign_id: str,
    verified_by: str,
    note: str = "",
) -> dict[str, Any]:
    """Record human source-verification for the current campaign version.

    The gate passes "claims: source verification" only when BOTH hold:
    (1) _auto_verify_source_references passes for every reference
        (URL valid + verbatim quote match; repo_path exists + mentioned), and
    (2) this human flag is pinned to the exact current version.

    Recording the flag bumps the campaign version and resets review/approval,
    so the next review_publish_gate evaluates the flag + auto-check together.
    Never publishes.
    """
    campaign_key, canonical_id = _campaign_identity(campaign_id)
    human = str(verified_by or "").strip()
    if not human:
        raise ContentServiceError("verified_by (human id) is required")
    if len(human) > 80:
        raise ContentServiceError("verified_by must be at most 80 characters")
    clean_note = str(note or "").strip()
    if len(clean_note) > 500:
        raise ContentServiceError("note must be at most 500 characters")

    with _campaign_lock(campaign_key):
        campaign = _load_campaign(campaign_key)
        if campaign is None or campaign.get("campaign_id") != canonical_id:
            raise ContentServiceError(f"campaign not found: {canonical_id}")
        if not campaign.get("source_references"):
            raise ContentServiceError("campaign has no source_references to verify")
        record = {
            "verified_by": human,
            "verified_at": _now(),
            "note": clean_note or None,
            "version": campaign.get("version"),
        }
        campaign["source_verification"] = record
        manifest_file = _save_campaign(campaign)
        return {
            "campaign_id": canonical_id,
            "version": campaign.get("version"),
            "source_verification": record,
            "source_references": campaign.get("source_references"),
            "review_reset": False,
            "approval_reset": False,
            "published": False,
            "next_step": "run review_publish_gate for this version",
            "campaign_manifest": manifest_file,
        }


def _image_error(error: str, message: str) -> dict[str, Any]:
    return {"status": "error", "error": error, "message": message}


def _content_write_root() -> Path:
    return (bus_store.BUS_ROOT / DEPARTMENT).resolve()


def _relative_image_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(bus_store.ROOT.resolve()).as_posix()
    except ValueError:
        return resolved.relative_to(bus_store.BUS_ROOT.resolve()).as_posix()


def _generate_image_auto_name(image_format: str) -> str:
    extension = _IMAGE_EXT_BY_FORMAT[image_format]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return f"generated-image-{stamp}-{time.time_ns()}.{extension}"


def _resolve_image_path(
    value: str | None,
    *,
    label: str,
    image_format: str,
    for_output: bool,
) -> tuple[Path | None, dict[str, Any] | None]:
    """Validate that an image input/output path stays inside central_bus/content.

    Returns (path, None) on success or (None, error_dict) for write_out_of_bounds.
    Existing style (ffmpeg / media_service) raises ContentServiceError for other
    validation failures so the MCP adapter can format them with _error.
    """
    content_root = _content_write_root()
    raw = "" if value is None else str(value).strip()
    if for_output:
        if not raw:
            return content_root / _generate_image_auto_name(image_format), None
    else:
        if not raw:
            return None, _image_error(
                "write_out_of_bounds",
                f"{label} is required and must be inside central_bus/content",
            )
    if len(raw) > 2_000:
        return None, _image_error(
            "write_out_of_bounds",
            f"{label} must be a local Central Bus path inside central_bus/content",
        )
    if any(ord(char) < 32 for char in raw):
        return None, _image_error(
            "write_out_of_bounds", f"{label} contains a control character"
        )
    candidate = Path(raw)
    if ".." in candidate.parts:
        return None, _image_error(
            "write_out_of_bounds", f"{label} cannot contain parent-directory segments"
        )
    if candidate.is_absolute():
        resolved_candidate = candidate
    elif raw == "central_bus" or raw.startswith("central_bus/"):
        if raw.startswith("central_bus/content"):
            resolved_candidate = bus_store.ROOT / raw
        else:
            return None, _image_error(
                "write_out_of_bounds", f"{label} must be inside central_bus/content"
            )
    elif raw.startswith("content/"):
        resolved_candidate = bus_store.BUS_ROOT / raw
    elif candidate.parts[:1] and candidate.parts[0] in {
        "profiles",
        "brain",
        "docs",
        "decisions",
        "rules",
        "sop",
        "tests",
        "bus",
        "axis_mcp",
        "central_bus",
    }:
        return None, _image_error(
            "write_out_of_bounds", f"{label} must be inside central_bus/content"
        )
    else:
        resolved_candidate = content_root / raw
    try:
        resolved = resolved_candidate.resolve(strict=False)
    except OSError:
        return None, _image_error(
            "write_out_of_bounds", f"{label} must be inside central_bus/content"
        )
    if resolved == content_root or not resolved.is_relative_to(content_root):
        return None, _image_error(
            "write_out_of_bounds", f"{label} must be inside central_bus/content"
        )
    # Symlink walk on ancestors (same rule as _ffmpeg_bus_path).
    ancestor = resolved.parent
    while ancestor != content_root and ancestor != ancestor.parent:
        if ancestor.is_symlink():
            return None, _image_error(
                "write_out_of_bounds", f"{label} cannot use symlinks"
            )
        ancestor = ancestor.parent
    if ancestor != content_root:
        return None, _image_error(
            "write_out_of_bounds", f"{label} must be inside central_bus/content"
        )
    if for_output:
        expected_ext = _IMAGE_EXT_BY_FORMAT[image_format]
        if resolved.suffix == "":
            resolved = resolved.with_name(resolved.name + f".{expected_ext}")
        elif resolved.suffix.lstrip(".").lower() != expected_ext:
            raise ContentServiceError(
                f"{label} extension must match format {image_format} (.{expected_ext})"
            )
        if resolved.exists():
            raise ContentServiceError(
                f"{label} already exists; overwrite is not allowed"
            )
        return resolved, None
    if not resolved.exists():
        raise ContentServiceError(f"{label} does not exist")
    if not resolved.is_file():
        raise ContentServiceError(f"{label} must point to a regular file")
    return resolved, None


def _image_mime_for_bytes(raw: bytes, suffix: str) -> str | None:
    lowered = suffix.lower()
    if lowered in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if lowered == ".png":
        return "image/png"
    if lowered == ".webp":
        return "image/webp"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def _openrouter_request(payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    """Single POST /chat/completions attempt (no retries: every retry bills again)."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        OPENROUTER_BASE_URL + "/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(
            request, timeout=OPENROUTER_TIMEOUT_SECONDS
        ) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        snippet = ""
        try:
            snippet = exc.read(2000).decode("utf-8", errors="replace")
        except Exception:
            snippet = ""
        if api_key and snippet:
            snippet = snippet.replace(api_key, "[redacted]")
        if exc.code == 401:
            raise ContentServiceError(
                f"OpenRouter authorization failed (HTTP 401): {snippet[:400]}"
            ) from exc
        raise ContentServiceError(
            f"OpenRouter request failed (HTTP {exc.code}): {snippet[:400]}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ContentServiceError(
            "OpenRouter request failed (network/timeout)"
        ) from exc
    if len(raw) > IMAGE_MAX_RESPONSE_BYTES:
        raise ContentServiceError("OpenRouter response exceeded the image size limit")
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ContentServiceError("OpenRouter returned invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ContentServiceError("OpenRouter returned an invalid response")
    return parsed


def _extract_image_url(data: dict[str, Any]) -> str:
    choices = data.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        message = choices[0].get("message")
        if isinstance(message, dict):
            images = message.get("images")
            if isinstance(images, list) and images and isinstance(images[0], dict):
                first = images[0]
                image_url = first.get("image_url")
                if isinstance(image_url, dict) and isinstance(
                    image_url.get("url"), str
                ):
                    return image_url["url"]
                if isinstance(first.get("url"), str):
                    return first["url"]
                if isinstance(first.get("b64_json"), str):
                    return f"data:image/png;base64,{first['b64_json']}"
    for key in ("images", "data"):
        items = data.get(key)
        if isinstance(items, list) and items and isinstance(items[0], dict):
            first = items[0]
            image_url = first.get("image_url")
            if isinstance(image_url, dict) and isinstance(image_url.get("url"), str):
                return image_url["url"]
            if isinstance(first.get("url"), str):
                return first["url"]
            if isinstance(first.get("b64_json"), str):
                return f"data:image/png;base64,{first['b64_json']}"
    raise ContentServiceError(
        "OpenRouter response contained no image (missing choices[].message.images[].image_url.url)"
    )


def _decode_image_url(url: str) -> bytes:
    value = str(url or "").strip()
    if value.startswith("data:"):
        header, separator, encoded = value.partition(",")
        if not separator or ";base64" not in header:
            raise ContentServiceError(
                "OpenRouter returned an unsupported image data URL"
            )
        try:
            return base64.b64decode(encoded.strip(), validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ContentServiceError("OpenRouter returned invalid image data") from exc
    if value.startswith(("http://", "https://")):
        request = urllib.request.Request(value, headers={"Accept": "image/*"})
        try:
            with urllib.request.urlopen(
                request, timeout=OPENROUTER_DOWNLOAD_TIMEOUT_SECONDS
            ) as response:
                raw = response.read(IMAGE_MAX_RESPONSE_BYTES + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ContentServiceError(
                "OpenRouter image download failed (network/timeout)"
            ) from exc
        if len(raw) > IMAGE_MAX_RESPONSE_BYTES:
            raise ContentServiceError("generated image exceeds the size limit")
        return raw
    raise ContentServiceError("OpenRouter returned an unsupported image URL scheme")


def _save_generated_image(image_bytes: bytes, target: Path) -> tuple[str, str, int]:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ContentServiceError(
            "output file already exists; overwrite is not allowed"
        )
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=target.parent, prefix=f".{target.name}.", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(image_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(target)
        temporary = None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass
    sha256 = hashlib.sha256(image_bytes).hexdigest()
    return sha256, _relative_image_path(target), len(image_bytes)


def _generate_image_openrouter(
    prompt: str,
    aspect_ratio: str = "16:9",
    resolution: str = "4K",
    format: str = "jpeg",
    reference_image_path: str | None = None,
    output_filename: str | None = None,
) -> dict[str, Any]:
    """OpenRouter FLUX.3 Image Klein path (legacy; provider="openrouter").

    Transport decision: direct HTTPS to OpenRouter ``POST /api/v1/chat/completions``
    with ``modalities=["image"]`` and ``image_config`` (aspect_ratio / size /
    output_format), because the catalog config in opencode.jsonc only registers the
    model id for OpenCode recognition and cannot execute image generation itself.
    Text-to-image and image-to-image (edit, via a base64 ``image_url`` part) both
    go through this single endpoint.

    Cost & retries: one paid request per call (~USD 0.008/image, 90s timeout).
    The call is intentionally single-shot — automatic retries would bill twice —
    so network/provider failures surface as a ContentServiceError instead.

    The image is written atomically under ``central_bus/content/`` with a SHA-256
    hash and a provenance manifest on the bus. Nothing is published or approved:
    ``gate_passed`` stays False and human review is required, like every other
    Content tool.
    """

    text = _required(prompt, "prompt")
    aspect = str(aspect_ratio or "").strip()
    if not re.fullmatch(r"\d{1,4}:\d{1,4}", aspect):
        raise ContentServiceError(
            "aspect_ratio must use the form WIDTH:HEIGHT, e.g. 16:9"
        )
    level = str(resolution or "").strip().upper()
    if level not in IMAGE_RESOLUTIONS:
        raise ContentServiceError("resolution must be one of: 1K, 2K, 4K")
    image_format = str(format or "").strip().lower()
    if image_format == "jpg":
        image_format = "jpeg"
    if image_format not in IMAGE_FORMATS:
        raise ContentServiceError("format must be one of: jpeg, png, webp")
    mime = _IMAGE_MIME_BY_FORMAT[image_format]

    target, error = _resolve_image_path(
        output_filename,
        label="output_filename",
        image_format=image_format,
        for_output=True,
    )
    if error is not None:
        return error
    if target is None:
        raise ContentServiceError("output_filename could not be resolved")

    reference_rel: str | None = None
    reference_data_url: str | None = None
    reference_raw = (
        "" if reference_image_path is None else str(reference_image_path).strip()
    )
    if reference_raw:
        reference_path, error = _resolve_image_path(
            reference_raw,
            label="reference_image_path",
            image_format=image_format,
            for_output=False,
        )
        if error is not None:
            return error
        if reference_path is None:
            raise ContentServiceError("reference_image_path could not be resolved")
        try:
            reference_bytes = reference_path.read_bytes()
        except OSError as exc:
            raise ContentServiceError("reference_image_path could not be read") from exc
        if not reference_bytes:
            raise ContentServiceError("reference_image_path is empty")
        if len(reference_bytes) > MAX_PAYLOAD_BYTES:
            raise ContentServiceError(
                f"reference_image_path exceeds {MAX_PAYLOAD_BYTES} bytes"
            )
        reference_mime = _image_mime_for_bytes(reference_bytes, reference_path.suffix)
        if reference_mime is None:
            raise ContentServiceError(
                "reference_image_path must be a JPEG, PNG, or WebP image"
            )
        reference_data_url = f"data:{reference_mime};base64,{base64.b64encode(reference_bytes).decode('ascii')}"
        reference_rel = _relative_image_path(reference_path)

    load_dotenv(dotenv_path=ROOT / ".env", override=False)
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key or api_key == "your-openrouter-key-here":
        return _image_error(
            "missing_api_key",
            "OPENROUTER_API_KEY is not available from the environment or project .env file",
        )

    if reference_data_url is not None:
        content: Any = [
            {"type": "text", "text": text},
            {"type": "image_url", "image_url": {"url": reference_data_url}},
        ]
        messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
    else:
        messages = [{"role": "user", "content": text}]
    payload: dict[str, Any] = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "modalities": ["image"],
        "image_config": {
            "aspect_ratio": aspect,
            "size": level,
            "output_format": mime,
        },
    }
    response = _openrouter_request(payload, api_key)
    image_url = _extract_image_url(response)
    image_bytes = _decode_image_url(image_url)
    if not image_bytes:
        raise ContentServiceError("OpenRouter returned an empty image")
    if len(image_bytes) > IMAGE_MAX_RESPONSE_BYTES:
        raise ContentServiceError("generated image exceeds the size limit")

    prompt_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    sha256, image_rel_path, size_bytes = _save_generated_image(image_bytes, target)
    timestamp = _now()
    manifest = {
        "schema_version": 1,
        "image_path": image_rel_path,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "provider": "openrouter",
        "model": OPENROUTER_MODEL,
        "prompt_hash": prompt_hash,
        "prompt_chars": len(text),
        "aspect_ratio": aspect,
        "resolution": level,
        "output_format": mime,
        "reference_image_path": reference_rel,
        "cost_estimate_usd": OPENROUTER_COST_USD,
        "timestamp": timestamp,
        "lifecycle_state": "llm_generated",
        "gate_passed": False,
        "published": False,
        "approval_required": True,
        "media_rights_status": "human_confirmation_required",
    }
    manifest_result = submit_to_bus(
        DEPARTMENT,
        f"generated-image-{prompt_hash[:12]}",
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2),
        "json",
    )
    return {
        "status": "ok",
        "image_path": image_rel_path,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "model": OPENROUTER_MODEL,
        "provider": "openrouter",
        "prompt_hash": prompt_hash,
        "prompt_chars": len(text),
        "aspect_ratio": aspect,
        "resolution": level,
        "format": image_format,
        "reference_image_path": reference_rel,
        "cost_estimate_usd": OPENROUTER_COST_USD,
        "timestamp": timestamp,
        "image_manifest": {
            "filename": manifest_result["filename"],
            "path": manifest_result["path"],
        },
        "gate_passed": False,
        "published": False,
        "approval_required": True,
        "human_review_required": True,
        "lifecycle_state": "llm_generated",
    }


def generate_image(
    prompt: str,
    aspect_ratio: str = "16:9",
    resolution: str = "4K",
    format: str = "jpeg",
    reference_image_path: str | None = None,
    output_filename: str | None = None,
    provider: str = "nvidia",
) -> dict[str, Any]:
    """Generate one image and store it on the Content bus. Never publishes.

    provider="nvidia" (default): direct HTTPS to NVIDIA NIM
    ``POST /v1/genai/black-forest-labs/flux-3-image-klein`` with
    ``{"prompt", "image": [base64, ...], "width", "height", "steps"}``.
    ``aspect_ratio`` maps through ``NVIDIA_ASPECT_TO_WIDTH_HEIGHT`` (unknown
    mapping -> ``unsupported_aspect``). Output is always JPEG (live-proven
    vendor behavior, header ffd8ffe0): a requested png is saved as ``.jpg``
    and noted as ``requested_format``/``actual_format`` in the manifest.

    provider="openrouter": legacy FLUX.3 Klein chat-completions flow,
    preserved unchanged (see ``_generate_image_openrouter``).

    Cost & retries: both providers bill/credit-meter per call, so the call is
    single-shot with no automatic retries (OpenRouter 90s / NIM 110s timeout);
    network/provider failures surface as a ContentServiceError. The image is
    written atomically under ``central_bus/content`` with a SHA-256 hash and a
    provenance manifest (the NIM manifest carries ``license_note`` because
    FLUX.3 Klein defaults to FLUX Kommunity v1.0 non-commercial terms).
    Nothing is published or approved: ``gate_passed`` stays False and human
    review is required, like every other Content tool.
    """
    # Providers bill per call, so the prompt is length-checked before any
    # HTTP is attempted (both nvidia and openrouter paths pass through here).
    if len(str(prompt or "").strip()) > IMAGE_MAX_PROMPT_CHARS:
        raise ContentServiceError(
            f"prompt exceeds the {IMAGE_MAX_PROMPT_CHARS}-character image-generation limit"
        )
    text = _required(prompt, "prompt")
    aspect = str(aspect_ratio or "").strip()
    if not re.fullmatch(r"\d{1,4}:\d{1,4}", aspect):
        raise ContentServiceError(
            "aspect_ratio must use the form WIDTH:HEIGHT, e.g. 16:9"
        )
    normalized = str(provider or "").strip().lower()
    if normalized not in {"nvidia", "openrouter"}:
        raise ContentServiceError("provider must be one of: nvidia, openrouter")
    if normalized == "openrouter":
        return _generate_image_openrouter(
            text, aspect, resolution, format, reference_image_path, output_filename
        )
    return _generate_image_nvidia(
        text, aspect, format, reference_image_path, output_filename
    )


def _nvidia_request(payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    """Single POST to the NVIDIA NIM FLUX.3 Klein endpoint (no retries: they bill again)."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        NVIDIA_NIM_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(
            request, timeout=NVIDIA_NIM_TIMEOUT_SECONDS
        ) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        snippet = ""
        try:
            snippet = exc.read(2000).decode("utf-8", errors="replace")
        except Exception:
            snippet = ""
        if api_key and snippet:
            snippet = snippet.replace(api_key, "[redacted]")
        if exc.code == 401:
            raise ContentServiceError(
                f"NVIDIA NIM authorization failed (HTTP 401): {snippet[:400]}"
            ) from exc
        raise ContentServiceError(
            f"NVIDIA NIM request failed (HTTP {exc.code}): {snippet[:400]}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ContentServiceError(
            "NVIDIA NIM request failed (network/timeout)"
        ) from exc
    if len(raw) > IMAGE_MAX_RESPONSE_BYTES:
        raise ContentServiceError("NVIDIA NIM response exceeded the image size limit")
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ContentServiceError("NVIDIA NIM returned invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ContentServiceError("NVIDIA NIM returned an invalid response")
    return parsed


# --- NVIDIA NIM extract observability (safe structure-only logging) ---
# On extract failure we log ONLY response structure: field names (capped and
# sanitized), artifacts type/length, a sanitized finishReason, and the base64
# status word (missing/null/non-string/empty/present:length). Values of image
# fields, the base64 payload itself, prompts and credentials are never logged.
_NVIDIA_OBS_MAX_FIELDS = 20
_NVIDIA_OBS_FIELD_MAX_LEN = 64
_NVIDIA_OBS_FINISH_MAX_LEN = 64
_NVIDIA_OBS_UNSAFE_FIELD_CHARS = re.compile(r"[^A-Za-z0-9_.\-]")


def _sanitize_nvidia_field_name(name: object) -> str:
    if not isinstance(name, str):
        return f"<{type(name).__name__}>"
    cleaned = _NVIDIA_OBS_UNSAFE_FIELD_CHARS.sub("_", name)[:_NVIDIA_OBS_FIELD_MAX_LEN]
    return cleaned or "<empty>"


def _safe_nvidia_field_names(mapping: Any) -> tuple[list[str], int]:
    if not isinstance(mapping, dict):
        return [], 0
    names: list[str] = []
    truncated = 0
    for key in mapping.keys():
        if len(names) < _NVIDIA_OBS_MAX_FIELDS:
            names.append(_sanitize_nvidia_field_name(key))
        else:
            truncated += 1
    return names, truncated


def _safe_nvidia_finish_reason(value: Any) -> str:
    if not isinstance(value, str):
        return f"<{type(value).__name__}>"
    cleaned = "".join(
        ch if (ch.isprintable() and ch not in "\n\r\t") else "_" for ch in value
    )[:_NVIDIA_OBS_FINISH_MAX_LEN]
    return cleaned or "<empty>"


def _nvidia_base64_status(first_artifact: Any) -> str:
    if not isinstance(first_artifact, dict):
        return "no-artifact-dict"
    if "base64" not in first_artifact:
        return "missing"
    value = first_artifact.get("base64")
    if value is None:
        return "null"
    if not isinstance(value, str):
        return f"non-string:{type(value).__name__}"
    if not value.strip():
        return "empty"
    return f"present:length={len(value.strip())}"


def _log_nvidia_extract_failure(data: Any, reason: str) -> None:
    """Log a structure-only summary of a failed NIM extract. Never raises."""
    try:
        if isinstance(data, dict):
            top_fields, top_truncated = _safe_nvidia_field_names(data)
            artifacts_present = "artifacts" in data
            artifacts = data.get("artifacts")
        else:
            top_fields, top_truncated = [], 0
            artifacts_present = False
            artifacts = None

        if artifacts_present and isinstance(artifacts, list):
            artifacts_desc = f"list:length={len(artifacts)}"
        elif artifacts_present:
            artifacts_desc = type(artifacts).__name__
        else:
            artifacts_desc = "missing"

        first_artifact = (
            artifacts[0] if isinstance(artifacts, list) and artifacts else None
        )
        if isinstance(artifacts, list) and artifacts:
            artifact0_type = type(first_artifact).__name__
        elif isinstance(artifacts, list):
            artifact0_type = "<empty-list>"
        elif artifacts_present:
            artifact0_type = type(artifacts).__name__
        else:
            artifact0_type = "<missing>"

        artifact0_fields: list[str] = []
        artifact0_truncated = 0
        if isinstance(first_artifact, dict):
            artifact0_fields, artifact0_truncated = _safe_nvidia_field_names(
                first_artifact
            )

        if isinstance(first_artifact, dict) and "finishReason" in first_artifact:
            finish_reason = _safe_nvidia_finish_reason(
                first_artifact.get("finishReason")
            )
        else:
            finish_reason = "<missing>"

        logger.warning(
            "nvidia_extract_failed reason=%s top_fields=%s top_truncated=%s "
            "artifacts=%s artifact0_type=%s artifact0_fields=%s "
            "artifact0_truncated=%s finishReason=%s base64_status=%s",
            reason,
            top_fields,
            top_truncated,
            artifacts_desc,
            artifact0_type,
            artifact0_fields,
            artifact0_truncated,
            finish_reason,
            _nvidia_base64_status(first_artifact),
        )
    except Exception:
        # Observability must never change the extract failure behaviour.
        pass


def _extract_nvidia_image(data: dict[str, Any]) -> bytes:
    artifacts = data.get("artifacts")
    if not (
        isinstance(artifacts, list) and artifacts and isinstance(artifacts[0], dict)
    ):
        _log_nvidia_extract_failure(data, "missing_artifacts0")
        raise ContentServiceError(
            "NVIDIA NIM response contained no image (missing artifacts[0])"
        )
    encoded = artifacts[0].get("base64")
    if not isinstance(encoded, str) or not encoded.strip():
        _log_nvidia_extract_failure(data, "missing_base64")
        raise ContentServiceError(
            "NVIDIA NIM response contained no image (missing artifacts[0].base64)"
        )
    try:
        image_bytes = base64.b64decode(encoded.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        _log_nvidia_extract_failure(data, "invalid_image_data")
        raise ContentServiceError("NVIDIA NIM returned invalid image data") from exc
    if not image_bytes:
        _log_nvidia_extract_failure(data, "empty_image")
        raise ContentServiceError("NVIDIA NIM returned an empty image")
    if not image_bytes.startswith(b"\xff\xd8\xff"):
        _log_nvidia_extract_failure(data, "non_jpeg_image")
        raise ContentServiceError("NVIDIA NIM returned image data that is not a JPEG")
    return image_bytes


def _generate_image_nvidia(
    prompt: str,
    aspect_ratio: str = "16:9",
    format: str = "jpeg",
    reference_image_path: str | None = None,
    output_filename: str | None = None,
) -> dict[str, Any]:
    """NVIDIA NIM FLUX.3 Klein path (default; provider="nvidia"). Always JPEG output."""

    requested_format = str(format or "").strip().lower()
    if requested_format == "jpg":
        requested_format = "jpeg"
    if requested_format not in IMAGE_FORMATS:
        raise ContentServiceError("format must be one of: jpeg, png, webp")
    # Vendor behavior (live-proven): the endpoint always returns JPEG. A png
    # request is honored as save-as-.jpg with an actual_format note in provenance.
    image_format = "jpeg"
    forced_jpeg_note = requested_format != "jpeg"

    dimensions = NVIDIA_ASPECT_TO_WIDTH_HEIGHT.get(aspect_ratio)
    if dimensions is None:
        supported = ", ".join(sorted(NVIDIA_ASPECT_TO_WIDTH_HEIGHT))
        return _image_error(
            "unsupported_aspect",
            f"aspect_ratio {aspect_ratio} has no NIM mapping; supported: {supported}",
        )
    width, height = dimensions

    target, error = _resolve_image_path(
        output_filename,
        label="output_filename",
        image_format=image_format,
        for_output=True,
    )
    if error is not None:
        return error
    if target is None:
        raise ContentServiceError("output_filename could not be resolved")

    reference_rel: str | None = None
    reference_images: list[str] = []
    reference_raw = (
        "" if reference_image_path is None else str(reference_image_path).strip()
    )
    if reference_raw:
        reference_path, error = _resolve_image_path(
            reference_raw,
            label="reference_image_path",
            image_format=image_format,
            for_output=False,
        )
        if error is not None:
            return error
        if reference_path is None:
            raise ContentServiceError("reference_image_path could not be resolved")
        try:
            reference_bytes = reference_path.read_bytes()
        except OSError as exc:
            raise ContentServiceError("reference_image_path could not be read") from exc
        if not reference_bytes:
            raise ContentServiceError("reference_image_path is empty")
        if len(reference_bytes) > MAX_PAYLOAD_BYTES:
            raise ContentServiceError(
                f"reference_image_path exceeds {MAX_PAYLOAD_BYTES} bytes"
            )
        if len(reference_images) >= NVIDIA_NIM_MAX_REFERENCE_IMAGES:
            raise ContentServiceError(
                f"reference images exceed the NIM limit of "
                f"{NVIDIA_NIM_MAX_REFERENCE_IMAGES}"
            )
        reference_mime = _image_mime_for_bytes(reference_bytes, reference_path.suffix)
        if reference_mime is None:
            raise ContentServiceError(
                "reference_image_path must be a JPEG, PNG, or WebP image"
            )
        reference_images.append(base64.b64encode(reference_bytes).decode("ascii"))
        reference_rel = _relative_image_path(reference_path)

    load_dotenv(dotenv_path=ROOT / ".env", override=False)
    api_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not api_key or api_key == "your-nvidia-key-here":
        return _image_error(
            "missing_api_key",
            "NVIDIA_API_KEY is not available from the environment or project .env file",
        )

    payload: dict[str, Any] = {
        "prompt": prompt,
        "width": width,
        "height": height,
        "steps": NVIDIA_NIM_STEPS_DEFAULT,
    }
    if reference_images:
        payload["image"] = reference_images
    response = _nvidia_request(payload, api_key)
    image_bytes = _extract_nvidia_image(response)
    if len(image_bytes) > IMAGE_MAX_RESPONSE_BYTES:
        raise ContentServiceError("generated image exceeds the size limit")

    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    sha256, image_rel_path, size_bytes = _save_generated_image(image_bytes, target)
    timestamp = _now()
    manifest = {
        "schema_version": 1,
        "image_path": image_rel_path,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "provider": "nvidia-nim",
        "model": NVIDIA_NIM_MODEL,
        "prompt_hash": prompt_hash,
        "prompt_chars": len(prompt),
        "aspect_ratio": aspect_ratio,
        "width": width,
        "height": height,
        "steps": NVIDIA_NIM_STEPS_DEFAULT,
        "requested_format": requested_format,
        "actual_format": "jpeg",
        "license_note": NVIDIA_LICENSE_NOTE,
        "reference_image_path": reference_rel,
        "timestamp": timestamp,
        "lifecycle_state": "llm_generated",
        "gate_passed": False,
        "published": False,
        "approval_required": True,
        "media_rights_status": "human_confirmation_required",
    }
    manifest_result = submit_to_bus(
        DEPARTMENT,
        f"generated-image-{prompt_hash[:12]}",
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2),
        "json",
    )
    result = {
        "status": "ok",
        "image_path": image_rel_path,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "model": NVIDIA_NIM_MODEL,
        "provider": "nvidia-nim",
        "prompt_hash": prompt_hash,
        "prompt_chars": len(prompt),
        "aspect_ratio": aspect_ratio,
        "width": width,
        "height": height,
        "steps": NVIDIA_NIM_STEPS_DEFAULT,
        "requested_format": requested_format,
        "format": image_format,
        "actual_format": "jpeg",
        "reference_image_path": reference_rel,
        "timestamp": timestamp,
        "image_manifest": {
            "filename": manifest_result["filename"],
            "path": manifest_result["path"],
        },
        "gate_passed": False,
        "published": False,
        "approval_required": True,
        "human_review_required": True,
        "lifecycle_state": "llm_generated",
    }
    if forced_jpeg_note:
        result["format_note"] = (
            f"NVIDIA NIM always returns JPEG; requested {requested_format} "
            "was saved as .jpg (actual_format jpeg)"
        )
    return result


def sop_resource() -> str:
    parts = [
        "# Content Creator SOP\n",
        "หัวหน้าแผนก: เสก (Sek)\n",
        "Specialists: Kawee (copy), Film (script), Art (visual), Sound (audio), Ink (strategy/analytics), Media-Editor (render + publish gate).\n",
        "Lifecycle: scaffold → client_generated → llm_generated → human_edited → review_required → approved; state changes require evidence.\n",
        "Client/provider/model provenance is client-supplied and unverified; API keys must never be sent to MCP.\n",
        "Audio cue and voice/lip-sync tools only create files; they never call external providers.\n",
        "\n## Ordered audio-to-video workflow\n",
        "1. Finalize the campaign video script before creating downstream audio assets.\n",
        "2. Run `design_audio_experience` against that exact script to create the cue sheet. If the script changes, regenerate the cue sheet.\n",
        "3. For SFX, use `sound_list_earshot_sfx` when needed, then `sound_render_campaign_sfx`; retain its `sound_delivery_filename`. A direct user request for an ElevenLabs voiceover authorizes the requested credit use; do not ask for separate approval or generate unrequested variants.\n",
        "4. Run `render_campaign_with_concat` after inputs are ready, passing the sound delivery filename when SFX were rendered. If requested sound cannot be produced, stop and report the error; omit sound only when the brief explicitly accepts a silent/no-SFX result.\n",
        "5. Run `sound_review_campaign_audio` on the final audio/video and inspect the stored report. If levels or cue timing need changes, correct the source mix and render again.\n",
        "6. Run `review_publish_gate` on the final campaign version. Failed checks must be resolved; do not treat a report as approval.\n",
        "7. After a person reviews the exact current version, record `record_human_approval`. Any later asset change requires a new review and approval. This MCP does not publish.\n",
        "`render_campaign_media_local` is a separate synthetic-only path; do not mix its artifacts or steps with the Concat workflow.\n",
        "For the complete internal production skill, read `axis://content/skills/media-production`. Narration should use one continuous full-length voice track; choose the renderer before asset generation.\n",
        "\n## Operating rules\n",
        "1. ทุกชิ้นต้องมีเป้าหมาย กลุ่มเป้าหมาย และแพลตฟอร์ม\n",
        "2. ทุก output เป็น draft จนกว่ามนุษย์จะผ่าน Publish Gate\n",
        "3. ห้ามเผยแพร่ข้อมูลลับ ชื่อลูกค้า พาธภายใน คีย์ หรือ claim ที่ไม่มีหลักฐาน\n",
        "4. เก็บ payload จริงใน `central_bus/content/` และคืน path แบบย่อให้ client\n",
        "5. ElevenLabs เป็นบริการคิดเครดิต; เรียกสร้างเฉพาะ voiceover ที่ผู้ใช้ร้องขอโดยตรง ไม่ต้องขออนุมัติซ้ำ และห้ามสร้างตัวเลือก/เวอร์ชันเพิ่มเอง\n",
    ]
    for label, path in (
        ("Brand voice", BRAND_GUIDELINES_PATH),
        ("Department profile", PROFILE_PATH),
    ):
        if path.is_file():
            text = path.read_text(encoding="utf-8").strip()
            parts.extend([f"\n## {label}\n", text[:6_000]])
    return "\n".join(parts)[:14_000]


def media_production_skill_resource() -> str:
    """Load the internal Content video and audio production skill."""

    path = (
        Path(__file__).resolve().parent
        / "content_skills"
        / "media-production"
        / "SKILL.md"
    )
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ContentServiceError(
            "internal media production skill is unavailable"
        ) from exc


def result_json(value: dict[str, Any]) -> str:
    return as_json(value)

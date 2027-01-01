"""🤖 SoloCorp OS — LLM Provider

เชื่อมต่อ Agent กับ LLM (OpenCode ผ่าน opencode run CLI)

ใช้ opencode run CLI โดยตรง — stable, official, tested.
- ส่ง prompt ผ่าน stdin ป้องกัน shell injection
- ⚠️ ไม่มี --pure ในคำสั่ง — opencode v2.1.4 ไม่รู้จัก flag นี้ (unknown flag =
  ทุกโมเดลล้มทั้ง chain) ใช้เฉพาะ flag ที่ `opencode run --help` ระบุ
- บังคับ `--agent plan` (read-only) — subprocess ไม่มีใครกด "allow" ได้ ถ้าใช้ agent
  ที่มี shell/write โมเดลจะขอ permission แล้วค้าง → ไม่มีคำตอบทั้ง org
  override ได้ด้วย OPENCODE_AGENT
- retry + timeout + semaphore concurrency control
- ทุก call มี session id ของเราเอง (`--session ses_llm…`) → ตามรอย usage ได้
  จาก opencode.db และจาก console request logs (ดู workers/token_ledger.py)
- วัด token จริงต่อ call + เพดานรายวัน + quota lock (ไม่ยิงซ้ำเข้ากำแพง 429)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from workers import token_ledger

try:
    from workers.opencode_http_client import think_http as _think_http

    _HTTP_AVAILABLE = True
except ImportError:
    _HTTP_AVAILABLE = False

log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────

# Fallback chain (2026-10-25 — วัดจริงจาก repo root ทุกตัว
# หลักฐาน: bus/evidence/2026-10-25/model-health/{names,quality,latency}.log):
# 1. DeepSeek V4.1 Flash Free  — ตัวหลัก · 15.1s · ไทย 1078 · ไม่เรียก tool
#    (latency สั้นสุด steadier สุด: 2.62/2.69/2.65s) · เคยเขียน draft ที่ผ่าน D2
# 2. Nemotron 3.5 Lightning    — 13.2s · ไทย 1087 · เร็วสุด/ไทยมากสุด
# 3. Nemotron 3 Ultra          — 19.0s · ไทย 702
# 4. Big Pickle                — 19.8s · ไทย 871
# 5. Mimo 2.6 Flash Free       — 82.9s + พยายามเรียก tool → เก็บไว้ท้ายสุดเท่านั้น
#
# ⚠️ ตายแล้ว upstream (2026-10-25 — "Model unavailable" จาก opencode v2.1.4)
#    → ย้ายเข้า DEAD_MODELS (caller เก่าที่ส่งชื่อนี้มาจะถูก map เข้า chain):
#    minimax-m3.1-flash-free (เคยเป็น DEFAULT_MODEL), longcat-2.5-preview-free
# ⚠️ โมเดลที่ถูกลบออกก่อนหน้า (ไม่มีใน opencode models แล้ว → "Model not found"):
#    muse-spark-1.3-contributor-free, space-bunny-free
# ⚠️ โมเดลที่มีอยู่แต่ใช้ไม่ได้จาก repo root:
#    beam-free (gateway ปฏิเสธ agents_md), glm-5.3-flash-free (unknown_parameter)
DEFAULT_MODEL = "opencode-go/beam-contributor"
# 2026-11-12: เปลี่ยน default เป็น Muse Spark 1.3 Contributor (Opencode Go subscription)
# 200K → 1M context, subscription ไม่ติด free-limit — ยืนยันแล้วว่าใช้ได้จริงจาก repo root (ทดสอบ 2026-11-12)
# ดูวิธีทดสอบ: python scripts/check-model-health.py --verify <model>
MODEL_FALLBACKS = [
    "opencode-go/beam-contributor",  # ตัวหลัก · subscription · 1M context (verified 2026-12-25)
    "opencode-go/deepseek-v4.1-flash",  # fallback 1 · 4.6s · steadier
    "opencode-go/subq-savant-1.4",  # fallback 2 · Owner-picked (agents use it) · verified 2027-01-01
    "opencode-go/deepseek-v4-pro",  # fallback 3 · verified 2027-01-01
]
# Removed (2026-12-26): muse-spark-1.3-contributor (disabled), deepseek-v4.1-flash-free (quota exhausted),
# mimo-v2.6-flash-free (quota exhausted), nemotron-3.5-lightning-free (not in catalog)
# Removed (2027-01-01): opencode-go/nemotron-3.5-lightning, opencode-go/big-pickle — ไม่มีใน
# `opencode models` และ check-model-health --verify-all คืน "model unavailable" → ย้ายเข้า DEAD_MODELS;
# แทนด้วย opencode-go/subq-savant-1.4 + opencode-go/deepseek-v4-pro (--verify = ✅ ใช้ได้)
# 2026-11-13 (W1b): ตัด opencode/nemotron-3-ultra-free ออก — ยืนยันหายจาก
# `opencode models` แล้ว (grep=0) เหลือ chain 5 ตัวที่ verify ว่ามีจริงทั้งหมด
# Dead models — ถ้ามี caller ส่งชื่อเก่ามา ให้ map เข้า fallback chain ทันที
DEAD_MODELS = {
    # ยังไม่มีใน opencode models (Model not found)
    "opencode/x-preview-f-free",
    "opencode/muse-spark-1.3-contributor-free",
    "opencode/space-bunny-free",
    "opencode/deepseek-v4-flash-free",
    "stealth/ox-alpha",
    # หาย upstream 2026-10-25 (Model unavailable) — เดิมอยู่ใน chain
    "opencode/minimax-m3.1-flash-free",
    "opencode/longcat-2.5-preview-free",
    # Disabled 2026-12-26 (verified: model unavailable in org)
    "opencode-go/muse-spark-1.3-contributor",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    # ไม่มีใน catalog + gateway ปฏิเสธ (model unavailable) 2027-01-01 — เดิมอยู่ใน chain
    "opencode-go/nemotron-3.5-lightning",
    "opencode-go/big-pickle",
    # ยืนยันหาย 2026-11-13 (W1b: grep=0 ใน `opencode models`) — เดิม fallback 3
    "opencode/nemotron-3-ultra-free",
    # มีอยู่แต่ gateway free-tier ปฏิเสธ agents_md / unknown_parameter
    "opencode/beam-free",
    "opencode/glm-5.3-flash-free",
}

# ── Model health check (กันโมเดลตายเงียบ) ────────────────────────────
# โมเดลฟรีของ opencode ถูกเปลี่ยนชื่อ/ลบไปเรื่อย ๆ → chain นี้จะตาย
# โดยไม่มี error ชัดเจน (ทุกโมเดลคืน "empty response")
# → ต้องตรวจชื่อเป็นระยะ แล้วเตือนก่อนที่ agent ทั้ง 19 ตัวจะ "ตาบอด"

_MODEL_CACHE_PATH = Path(
    os.environ.get(
        "SOLOCORP_MODEL_HEALTH_CACHE",
        str(Path(__file__).parent.parent / "bus" / "system" / "model_health.json"),
    )
)
_MODEL_CACHE_TTL_HOURS = 6
_MODELS_TIMEOUT = 30


def list_available_models(prefix=("opencode/", "opencode-go/")) -> list[str]:
    """รายชื่อโมเดลที่ opencode มีจริง ณ ตอนนี้ (เรียก CLI)

    2026-11-13 (W1b): chain มีชื่อ `opencode-go/*` (default muse-spark) —
    prefix เดิม `"opencode/"` ไม่ match `"opencode-go/..."` ทำให้ default
    ถูกแจ้ง missing ทุก 5 นาที จึงรับทั้งสอง prefix ( backward-compat:
    ส่ง str ตัวเดียวมาก็ได้)

    Returns:
        list[str]: เช่น ["opencode/deepseek-v4.1-flash-free", ...]
        คืน [] ถ้าเรียกไม่ได้ (ไม่มี opencode / timeout)
    """
    import subprocess

    prefixes = (prefix,) if isinstance(prefix, str) else tuple(prefix)
    try:
        r = subprocess.run(
            [_CMD, "models"],
            capture_output=True,
            text=True,
            timeout=_MODELS_TIMEOUT,
        )
    except Exception:
        return []

    out = []
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if line.startswith(prefixes):
            out.append(line)
    return out


def _read_model_cache() -> dict:
    try:
        if not _MODEL_CACHE_PATH.exists():
            return {}
        data = json.loads(_MODEL_CACHE_PATH.read_text(encoding="utf-8"))
        checked = data.get("checked_at")
        if not checked:
            return {}
        age_h = (
            datetime.now(timezone.utc) - datetime.fromisoformat(checked)
        ).total_seconds() / 3600
        if age_h > _MODEL_CACHE_TTL_HOURS:
            return {}
        return data
    except Exception:
        return {}


def _write_model_cache(models: list[str]) -> None:
    try:
        _MODEL_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _MODEL_CACHE_PATH.write_text(
            json.dumps(
                {
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "available": models,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        pass


def audit_models(use_cache: bool = True) -> dict:
    """เทียบ MODEL_FALLBACKS กับโมเดลที่มีจริง → รายงานสุขภาพ chain

    Returns:
        dict: {
            ok: bool,             # ไม่มีโมเดลใน chain หาย
            chain: [...],         # chain ปัจจุบัน
            available: [...],     # โมเดล opencode/ ที่มีจริง (ทั้งหมด)
            missing: [...],       # ใน chain แต่ไม่มีจริง  ← ต้องแก้
            usable: [...],        # ใน chain ที่มีจริง
            candidates: [...],    # มีจริงแต่ยังไม่อยู่ใน chain (ข้อเสนอ)
            checked_at: str,
            stale: bool,          # ใช้ข้อมูล cache
            error: str | None,
        }
    """
    cached = _read_model_cache() if use_cache else {}
    if cached.get("available"):
        available = list(cached["available"])
        stale = True
        checked_at = cached.get("checked_at", "")
    else:
        available = list_available_models()
        stale = False
        checked_at = datetime.now(timezone.utc).isoformat()
        if available:
            _write_model_cache(available)

    chain = list(MODEL_FALLBACKS)
    if not available:
        # "ตรวจไม่ได้" ต้องไม่ถูกอ่านเป็น "ผ่าน" (Level A, 2026-11-30):
        # เดิมคืน ok=True + usable=chain → watchdog พิมพ์
        # "[OK] LLM chain ปกติ (5/5)" ทั้งที่อ่าน `opencode models` ไม่ได้เลย
        return {
            "ok": False,
            "checked": False,
            "chain": chain,
            "available": [],
            "missing": [],
            "usable": [],
            "candidates": [],
            "checked_at": checked_at,
            "stale": stale,
            "error": "อ่านรายชื่อโมเดลไม่ได้ — ตรวจไม่ได้ ≠ ผ่าน",
        }

    avail_set = set(available)
    missing = [m for m in chain if m not in avail_set]
    usable = [m for m in chain if m in avail_set]
    candidates = [m for m in available if m not in chain]

    return {
        "ok": not missing,
        "checked": True,
        "chain": chain,
        "available": available,
        "missing": missing,
        "usable": usable,
        "candidates": candidates,
        "checked_at": checked_at,
        "stale": stale,
        "error": None,
    }


import shutil as _shutil

_CMD = (
    os.environ.get("OPENCODE_BIN")
    or _shutil.which("opencode")
    or os.path.expanduser("~/.opencode/bin/opencode")
)
# agent สำหรับงาน LLM แบบ one-shot: ต้อง read-only/ไม่มี tool ที่ต้องขออนุญาต
# default agent ของโปรเจกต์ (ceo-turbo) มี shell/write → subprocess ที่ไม่มี TTY
# จะค้างที่ "permission requested: shell" แล้วล้มทั้ง chain
_AGENT = os.environ.get("OPENCODE_AGENT", "plan")
_MAX_CONCURRENT = 3
_LLM_TIMEOUT = 60
_MAX_RETRIES = 3


def _retry_env_float(name: str, default: float) -> float:
    """อ่านค่า float จาก env แบบปลอดภัย (ผิดรูปแบบ/ว่าง → default)"""
    try:
        return float(os.environ.get(name, "") or default)
    except (TypeError, ValueError):
        return default


def _backoff_delay(attempt: int, *, jitter: float | None = None) -> float:
    """Exponential backoff ก่อน retry — ใช้ร่วมทุก branch (timeout + generic)

    attempt = ลำดับครั้งที่เพิ่งล้ม (1-indexed).
    delay = min(cap, base * 2**(attempt-1)) + U(0, jitter_frac * delay)

    Env (อ่านตอนเรียกใช้ ปรับได้โดยไม่ restart logic):
      SOLOCORP_LLM_RETRY_BASE_S  default 1.0
      SOLOCORP_LLM_RETRY_MAX_S   default 30.0
      SOLOCORP_LLM_RETRY_JITTER  default 0.25 (เศษส่วน)
    """
    base = max(0.0, _retry_env_float("SOLOCORP_LLM_RETRY_BASE_S", 1.0))
    cap = max(base, _retry_env_float("SOLOCORP_LLM_RETRY_MAX_S", 30.0))
    frac = (
        _retry_env_float("SOLOCORP_LLM_RETRY_JITTER", 0.25)
        if jitter is None
        else jitter
    )
    delay = min(cap, base * (2 ** max(0, attempt - 1)))
    if frac > 0:
        delay += random.uniform(0.0, frac * delay)
    return delay


_CWD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# จะได้ reuse context ทุกครั้ง (ไม่ต้อง search path ใหม่)
# --agent plan = built-in read-only agent (ไม่มี shell/edit → ไม่มี permission prompt)
# stdout ยังสะอาด: banner "> agent · model" ออกทาง stderr (ยืนยัน 2026-10-25, 3/3 รัน)
_CMD_WITH_FLAGS = [_CMD, "run", "--agent", _AGENT]

# Concurrency control
_semaphore = asyncio.Semaphore(_MAX_CONCURRENT)


# ── Provider Functions ─────────────────────────────────────────────────


def resolve_caio_override(env_model: Optional[str] = None) -> dict | None:
    """CAIO model override for workers (Phase 2B), or ``None``.

    Precedence: ``SOLOCORP_LLM_MODEL`` (operator) wins over the override file.
    A model outside ``MODEL_FALLBACKS`` is accepted only when the routing
    policy names it; anything else is ignored with a warning (never guessed).
    """

    if env_model is None:
        env_model = os.environ.get("SOLOCORP_LLM_MODEL")
    if env_model:
        return None
    try:
        from axis_mcp.caio import override as caio_override

        document = caio_override.active_override()
    except Exception as exc:  # never let CAIO state break an LLM call
        log.warning(f"CAIO override อ่านไม่ได้: {exc}")
        return None
    if not document:
        return None
    model = str(document.get("model") or "").strip()
    if not model:
        return None
    if model in MODEL_FALLBACKS:
        return document
    try:
        if caio_override.model_in_routing(model):
            log.info(
                f"CAIO override: {model} ไม่อยู่ใน MODEL_FALLBACKS "
                "แต่มีใน routing policy — ใช้ตามที่อนุมัติ"
            )
            return document
    except Exception as exc:
        log.warning(f"CAIO routing policy อ่านไม่ได้: {exc}")
        return None
    log.warning(f"CAIO override model ไม่รู้จัก ({model}) — เพิกเฉย")
    return None


async def think(
    prompt: str,
    system_prompt: str = "",
    model: str = DEFAULT_MODEL,
    max_tokens: int = 500,
    temperature: float = 0.7,
    timeout: Optional[int] = None,
    agent: str = "",
    prompt_version: str = "",
) -> str:
    """ให้ LLM คิดและตอบกลับ — ใช้ได้จากทุก Agent

    Args:
        prompt: คำถาม/คำสั่งถึง LLM
        system_prompt: context/brief เพิ่มเติม (เช่น บทบาท agent)
        model: ชื่อ model (default: deepseek-v4.1-flash-free; ตัวอื่นดู MODEL_FALLBACKS)
        max_tokens: ความยาวสูงสุดของคำตอบ
        temperature: (reserved) ไม่ได้ส่งไป opencode run โดยตรง
        timeout: override timeout (วินาที) — prompt ยาว/ภาษาไทยต้องใช้เวลานาน
        agent: ชื่อ agent ที่เรียก (สำหรับ ledger — ใครกินโควตา)

    Returns:
        str: ข้อความตอบกลับจาก LLM (ตัด max_tokens แล้ว)

    หมายเหตุ: ค่าใช้จ่ายจริงของ call นี้ถูกบันทึกใน bus/system/token-ledger.jsonl
    ถ้าโควตาถูกล็อกอยู่ (429/402 ที่เจอมาแล้ว) ฟังก์ชันนี้คืนทันทีโดยไม่ยิง LLM
    """
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
    last_error = ""

    # Model/timeout override (Owner 2026-11-09, Go): SOLOCORP_LLM_MODEL / SOLOCORP_LLM_TIMEOUT
    model = os.environ.get("SOLOCORP_LLM_MODEL") or model
    _env_model = os.environ.get("SOLOCORP_LLM_MODEL")
    # CAIO Phase 2B: env (operator) > CAIO override > default/fallbacks
    _caio_override = resolve_caio_override(_env_model)
    if _caio_override:
        model = str(_caio_override.get("model") or model)
        log.info(
            f"CAIO override ทำงาน: {model} "
            f"(task={_caio_override.get('task_kind')}, "
            f"reason={_caio_override.get('reason')}, "
            f"expires={_caio_override.get('expires_at')})"
        )
    if timeout is None and os.environ.get("SOLOCORP_LLM_TIMEOUT"):
        try:
            timeout = int(os.environ["SOLOCORP_LLM_TIMEOUT"])
        except ValueError:
            pass

    # ── Pre-flight 1: โควตาถูกล็อกอยู่ไหม (ประหยัดเวลา + ไม่ยิงเข้ากำแพง) ──
    quota = token_ledger.quota_status()
    if quota["locked"]:
        mins = quota["remaining_s"] // 60
        log.error(
            f"LLM ข้าม: quota lock ถึง {quota['until']} (~{mins} นาที) — {quota['reason']}"
        )
        return (
            f"⚠️ LLM ไม่พร้อม: โควตาถูกล็อกถึง {quota['until']} "
            f"(~{mins} นาที, {quota['reason']}) — ไม่ยิงซ้ำเพื่อไม่ให้เสียเวลาเปล่า"
        )

    # ── Pre-flight 2: งบรายวัน (requests / output / cost) ──────────────────
    budget = token_ledger.check_budget()
    if not budget["ok"]:
        log.error(f"LLM ข้าม: เกินงบรายวัน — {budget['reason']}")
        return (
            f"⚠️ LLM ไม่พร้อม: เกินงบรายวัน ({budget['reason']}) — "
            "ปรับเพดานที่ SOLOCORP_LLM_DAILY_*"
        )
    if budget["warn"]:
        log.warning(f"LLM ใกล้งบรายวันแล้ว: {token_ledger.format_usage(budget['totals'])}")

    # Build try-list: requested model first, then fallbacks (skip duplicates).
    # Dead models map straight to full chain.
    if _env_model:
        # env เลือกโมเดลชัดเจน (เช่น Go) — ห้าม fallback ไป free chain
        # เพราะ free tier จะล็อก quota ทั้งระบบค้างไว้ (incident D3 2026-11-09)
        try_list = [model]
    elif model in DEAD_MODELS or model == DEFAULT_MODEL or model in MODEL_FALLBACKS:
        try_list = list(MODEL_FALLBACKS)
        # ถ้า caller เจาะจงตัวใน chain ให้เริ่มจากตัวนั้นก่อน
        if model in MODEL_FALLBACKS:
            try_list.remove(model)
            try_list.insert(0, model)
    else:
        try_list = [model] + [m for m in MODEL_FALLBACKS if m != model]

    for model_name in try_list:
        stop_chain = False
        for attempt in range(1, _MAX_RETRIES + 1):
            session_id = token_ledger.new_session_id()
            started = time.monotonic()
            try:
                async with _semaphore:
                    result = await _run_opencode(
                        full_prompt, model_name, timeout=timeout, session_id=session_id
                    )

                duration_ms = int((time.monotonic() - started) * 1000)
                usage = await token_ledger.read_session_usage_async(session_id)
                _record_call(
                    agent,
                    model_name,
                    session_id,
                    usage,
                    duration_ms,
                    ok=True,
                    prompt_chars=len(full_prompt),
                    result_chars=len(result),
                    prompt_version=prompt_version,
                )

                if not result:
                    log.warning(f"LLM เปล่า ({model_name} attempt {attempt})")
                    last_error = f"{model_name}: empty response"
                    break  # เปล่า = เปลี่ยนโมเดลเลย ไม่ retry ตัวเดิมซ้ำ

                if model_name != try_list[0]:
                    log.info(f"LLM fallback สำเร็จด้วย {model_name}")
                return result[:max_tokens]

            except asyncio.TimeoutError:
                duration_ms = int((time.monotonic() - started) * 1000)
                usage = await token_ledger.read_session_usage_async(session_id)
                _record_call(
                    agent,
                    model_name,
                    session_id,
                    usage,
                    duration_ms,
                    ok=False,
                    error=f"timeout ({timeout or _LLM_TIMEOUT}s)",
                    prompt_chars=len(full_prompt),
                    prompt_version=prompt_version,
                )
                log.warning(
                    f"LLM timeout {model_name} attempt {attempt}/{_MAX_RETRIES}"
                )
                last_error = f"{model_name}: timeout ({timeout or _LLM_TIMEOUT}s)"
                if attempt < _MAX_RETRIES:
                    delay = _backoff_delay(attempt)
                    log.info(
                        f"LLM retry in {delay:.1f}s ({model_name} attempt {attempt + 1}/{_MAX_RETRIES})"
                    )
                    await asyncio.sleep(delay)
                continue

            except Exception as e:
                duration_ms = int((time.monotonic() - started) * 1000)
                usage = await token_ledger.read_session_usage_async(session_id)
                _record_call(
                    agent,
                    model_name,
                    session_id,
                    usage,
                    duration_ms,
                    ok=False,
                    error=str(e),
                    prompt_chars=len(full_prompt),
                    prompt_version=prompt_version,
                )
                log.warning(
                    f"LLM error {model_name} attempt {attempt}/{_MAX_RETRIES}: {e}"
                )
                last_error = f"{model_name}: {e}"
                # Model not found / unavailable = ข้ามไปตัวถัดไปทันที ไม่ต้อง retry ซ้ำ
                # (v2.1.4 พูดว่า "Model unavailable" — เช็คทั้งสองคำแบบ case-insensitive)
                if _is_dead_model_error(str(e)):
                    break
                # โควตา/เงินตัน = ทุกโมเดลจะล้มเหมือนกัน (ADR-017)
                # ไม่ต้อง retry ทั้ง chain (5 โมเดล × 3 ครั้ง = เสียเวลาหลายนาทีเปล่า ๆ)
                # → ล็อกจนถึงเวลา reset แล้วบอก root cause ให้ชัด
                if token_ledger.is_quota_error(str(e)):
                    st = token_ledger.lock_from_error(str(e), model=model_name)
                    last_error = (
                        "free-tier/quota หมด: การเรียกผ่าน opencode run ถูกจำกัด (ADR-017) "
                        f"— ล็อกถึง {st['until']} (~{st['remaining_s'] // 60} นาที) "
                        "ไม่ยิงซ้ำจนถึงเวลานั้น"
                    )
                    log.error(
                        f"LLM quota lock → {st['until']} ({st['reason']}) — หยุด chain"
                    )
                    stop_chain = True
                    break
                if attempt < _MAX_RETRIES:
                    delay = _backoff_delay(attempt)
                    log.info(
                        f"LLM retry in {delay:.1f}s ({model_name} attempt {attempt + 1}/{_MAX_RETRIES})"
                    )
                    await asyncio.sleep(delay)
                continue
        if stop_chain:
            break

    log.error(f"LLM หมดโอกาส (ลอง {len(try_list)} โมเดล): {last_error}")
    return f"⚠️ LLM ไม่พร้อม: {last_error}"


def _record_call(
    agent: str,
    model: str,
    session_id: str,
    usage: dict,
    duration_ms: int,
    *,
    ok: bool,
    error: str = "",
    prompt_chars: int = 0,
    result_chars: int = 0,
    prompt_version: str = "",
) -> None:
    """เขียน 1 บรรทัดลง ledger — ห้าม raise (accounting ต้องไม่ฆ่า LLM call)"""
    try:
        entry = {
            "agent": agent or os.environ.get("SOLOCORP_AGENT_NAME", "unknown"),
            "model": model,
            "session_id": session_id,
            "ok": ok,
            "duration_ms": duration_ms,
            "prompt_chars": prompt_chars,
            "result_chars": result_chars,
            "prompt_version": prompt_version or "",
            "error": (error or "")[:300],
        }
        for key in (
            "requests",
            "input",
            "output",
            "reasoning",
            "cache_read",
            "cache_write",
            "cost",
        ):
            entry[key] = usage.get(key, 0)
        token_ledger.record(entry)

        if usage.get("error"):
            log.warning(f"อ่าน usage ไม่ได้ ({session_id}): {usage['error']}")
        elif ok:
            log.info(f"LLM {model} {duration_ms}ms {token_ledger.format_usage(usage)}")
    except Exception as e:  # noqa: BLE001 — accounting ต้องไม่ทำให้ call ล้ม
        log.debug(f"บันทึก usage ไม่สำเร็จ: {e}")


def _is_dead_model_error(message: str) -> bool:
    """error ที่แปลว่า "โมเดลนี้ใช้ไม่ได้" → ข้ามทันที ไม่ต้อง retry ตัวเดิม 3 ครั้ง

    opencode v2.1.4 คืน `Model unavailable: <model>` (ไม่ใช่ "Model not found")
    → ถ้าเช็คแต่คำเดิม จะเสีย ~3s ต่อโมเดลตาย 1 ตัวในทุก think()
    """
    low = message.lower()
    return "model not found" in low or "model unavailable" in low


async def _run_opencode(
    full_prompt: str,
    model: str,
    *,
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> str:
    """เรียก LLM ผ่าน opencode run CLI (core)

    spawn subprocess → ส่ง prompt ผ่าน stdin → อ่าน stdout
    ใช้ --agent (read-only) + --model เท่านั้น (ไม่ส่ง flag ที่ CLI ไม่รู้จัก — ดู _CMD_WITH_FLAGS)
    session_id: ถ้าระบุ จะส่ง `--session <id>` → สร้าง session ใหม่ด้วย id ของเรา
      (ไม่ได้เปลี่ยนพฤติกรรม: ปกติ opencode ก็สร้าง session ใหม่ทุก run)
      ประโยชน์: ตามรอย usage ใน opencode.db + console request logs ได้แบบ 1:1
    """
    cmd = [*_CMD_WITH_FLAGS, "--model", model]
    if session_id:
        cmd += ["--session", session_id]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=_CWD,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=full_prompt.encode("utf-8")),
            timeout=timeout or _LLM_TIMEOUT,
        )
    except asyncio.TimeoutError:
        _safe_kill(proc)
        raise

    exit_code = await _safe_wait(proc)
    result = stdout.decode("utf-8", errors="replace").strip()

    if exit_code and exit_code != 0:
        err = stderr.decode("utf-8", errors="replace")[:200]
        raise RuntimeError(f"opencode run exit {exit_code}: {err}")

    return result


def _safe_kill(proc: asyncio.subprocess.Process) -> None:
    """ฆ่า process + ป้องกัน ProcessLookupError"""
    try:
        proc.kill()
    except ProcessLookupError:
        pass
    except OSError:
        pass


async def _safe_wait(proc: asyncio.subprocess.Process) -> int:
    """รอเก็บ zombie + คืน returncode"""
    try:
        return await proc.wait()
    except ProcessLookupError:
        return proc.returncode or -1
    except OSError:
        return proc.returncode or -1


# ── Utility ────────────────────────────────────────────────────────────


def count_tokens(text: str) -> int:
    """นับจำนวน token โดยประมาณ (ไทย + อังกฤษ)"""
    import re

    thai_chars = len(re.findall(r"[\u0E00-\u0E7F]", text))
    eng_words = len(re.findall(r"[a-zA-Z]+", text))
    return thai_chars + eng_words + len(text.split())


# ── HTTP API Wrapper (Phase 1: Decouple from subprocess) ─────────────────────


async def think_http(
    prompt: str,
    system_prompt: str = "",
    model: str = None,
    max_tokens: int = 500,
    agent: str = "",
    directory: str = "/data/projects/Lab-solocorp-os2.4",
    prompt_version: str = "",
) -> str:
    """ใช้ OpenCode HTTP API แทน subprocess (เร็วกว่า, streaming, token usage built-in).

    Fallback ไป subprocess ถ้า HTTP API ไม่พร้อม.
    """
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

    if _HTTP_AVAILABLE:
        for http_attempt in range(1, 3):
            try:
                result = await _think_http(full_prompt, directory=directory)
                if result and not result.startswith("⚠️"):
                    return result[:max_tokens]
                log.warning(f"HTTP API empty/unavailable (attempt {http_attempt}/2)")
            except Exception as e:
                log.warning(f"HTTP API failed ({e}) attempt {http_attempt}/2")
            if http_attempt < 2:
                await asyncio.sleep(_backoff_delay(http_attempt))
        log.warning("HTTP API failed after 2 attempts, falling back to subprocess")

    # Fallback to subprocess
    return await think(
        prompt=prompt,
        system_prompt=system_prompt,
        model=model or DEFAULT_MODEL,
        max_tokens=max_tokens,
        agent=agent,
        prompt_version=prompt_version,
    )

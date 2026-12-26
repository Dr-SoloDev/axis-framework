"""LLM metrics aggregation — single source for monitoring (Task #5).

อ่าน `bus/system/token-ledger.jsonl` (ทุก call ที่ workers ยิง) แล้วสรุป:
- ภาพรวม: calls, error rate, latency (avg/p50/p95), tokens, cost
- แยกตาม model และ agent: calls, ok-rate, p50/p95, tokens, cost
- Top errors (fail-closed: error rate สูงต้องเห็นชัด ไม่ถูกกลืน)

ใช้ร่วมกันโดย:
- `scripts/llm-monitor.py` (CLI report / HTML dashboard)
- `solocorp_app/live_events.py` (`GET /live/llm-metrics`)

ts ที่อ่านไม่ออก/ไม่มี → นับว่าอยู่ใน window (พิสูจน์ว่าเก่าไม่ได้ ไม่ทิ้งเงียบ)
บรรทัด JSON พัง → ข้าม (ไม่ล้มทั้งรายงาน)
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger(__name__)

DEFAULT_LEDGER = (
    Path(__file__).resolve().parent.parent / "bus" / "system" / "token-ledger.jsonl"
)

_TOKEN_KEYS = ("input", "output", "reasoning", "cache_read", "cache_write")


def load_ledger(path: str | Path = DEFAULT_LEDGER) -> list[dict]:
    """โหลด ledger — ไฟล์ไม่มี/บรรทัดพัง = ข้าม ไม่ raise"""
    p = Path(path)
    if not p.exists():
        log.warning(f"ledger not found: {p}")
        return []
    entries: list[dict] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def _parse_ts(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile; empty → 0.0"""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return float(ordered[idx])


def _aggregate(entries: list[dict]) -> dict:
    calls = len(entries)
    ok_entries = [e for e in entries if e.get("ok")]
    failed = calls - len(ok_entries)
    latencies = [
        float(e.get("duration_ms") or 0)
        for e in ok_entries
        if (e.get("duration_ms") or 0) > 0
    ]
    agg: dict[str, Any] = {
        "calls": calls,
        "ok": len(ok_entries),
        "failed": failed,
        "error_rate": round(failed / calls, 4) if calls else 0.0,
        "latency_ms": {
            "avg": round(sum(latencies) / len(latencies), 1) if latencies else 0.0,
            "p50": round(_percentile(latencies, 50), 1),
            "p95": round(_percentile(latencies, 95), 1),
        },
        "cost_usd": round(sum(float(e.get("cost") or 0) for e in entries), 6),
    }
    for key in _TOKEN_KEYS:
        agg[key] = int(sum(int(e.get(key) or 0) for e in entries))
    return agg


def summarize(
    entries: list[dict],
    *,
    days: int = 7,
    now: Optional[datetime] = None,
) -> dict:
    """สรุป metrics ใน window ย้อนหลัง `days` วัน"""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    windowed: list[dict] = []
    for e in entries:
        ts = _parse_ts(e.get("ts"))
        if ts is None or ts >= cutoff:
            windowed.append(e)

    by_model: dict[str, dict] = {}
    model_groups: dict[str, list[dict]] = {}
    agent_groups: dict[str, list[dict]] = {}
    version_groups: dict[str, list[dict]] = {}
    for e in windowed:
        model_groups.setdefault(str(e.get("model") or "unknown"), []).append(e)
        agent_groups.setdefault(str(e.get("agent") or "unknown"), []).append(e)
        version_groups.setdefault(
            str(e.get("prompt_version") or "unversioned"), []
        ).append(e)
    for model, group in model_groups.items():
        by_model[model] = _aggregate(group)
    by_agent = {agent: _aggregate(group) for agent, group in agent_groups.items()}
    # A/B measurement surface: แยกตาม prompt_version ที่ caller ส่งให้ think()
    by_prompt_version = {
        ver: _aggregate(group) for ver, group in sorted(version_groups.items())
    }

    error_counter: Counter[str] = Counter()
    for e in windowed:
        if not e.get("ok"):
            error_counter[(e.get("error") or "unknown")[:100]] += 1
    top_errors = [
        {"error": err, "count": count} for err, count in error_counter.most_common(5)
    ]

    overall = _aggregate(windowed)
    return {
        "generated_at": now.isoformat(),
        "window_days": days,
        "ledger_entries_total": len(entries),
        "overall": overall,
        "by_model": dict(sorted(by_model.items(), key=lambda kv: -kv[1]["calls"])),
        "by_agent": dict(sorted(by_agent.items(), key=lambda kv: -kv[1]["calls"])),
        "by_prompt_version": by_prompt_version,
        "top_errors": top_errors,
    }


def summarize_ledger(
    path: str | Path = DEFAULT_LEDGER,
    *,
    days: int = 7,
    now: Optional[datetime] = None,
) -> dict:
    return summarize(load_ledger(path), days=days, now=now)


# ── Rendering ────────────────────────────────────────────────


def _fmt_tokens(n: int) -> str:
    if abs(n) >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if abs(n) >= 1000:
        return f"{n / 1000:.1f}k"
    return str(int(n))


def format_text(summary: dict) -> str:
    o = summary["overall"]
    lat = o["latency_ms"]
    lines = [
        f"=== LLM Monitor · last {summary['window_days']}d · generated {summary['generated_at']} ===",
        f"calls={o['calls']} ok={o['ok']} failed={o['failed']} error_rate={o['error_rate']:.1%}",
        f"latency_ms avg={lat['avg']} p50={lat['p50']} p95={lat['p95']}",
        f"tokens in={_fmt_tokens(o['input'])} out={_fmt_tokens(o['output'])} "
        f"cache_read={_fmt_tokens(o['cache_read'])} cost=${o['cost_usd']:.4f}",
        "",
        "--- by model ---",
        f"{'model':<45} {'calls':>6} {'err%':>7} {'p95ms':>8} {'cost$':>9}",
    ]
    for model, m in summary["by_model"].items():
        lines.append(
            f"{model[:44]:<45} {m['calls']:>6} {m['error_rate'] * 100:>6.1f}% "
            f"{m['latency_ms']['p95']:>8.0f} {m['cost_usd']:>9.4f}"
        )
    lines += ["", "--- by agent ---"]
    for agent, a in summary["by_agent"].items():
        lines.append(
            f"{agent[:44]:<45} {a['calls']:>6} {a['error_rate'] * 100:>6.1f}% "
            f"{a['latency_ms']['p95']:>8.0f} {a['cost_usd']:>9.4f}"
        )
    lines += ["", "--- by prompt version (A/B) ---"]
    for ver, v in summary.get("by_prompt_version", {}).items():
        lines.append(
            f"{ver[:44]:<45} {v['calls']:>6} {v['error_rate'] * 100:>6.1f}% "
            f"{v['latency_ms']['p95']:>8.0f} {v['cost_usd']:>9.4f}"
        )
    if summary["top_errors"]:
        lines += ["", "--- top errors ---"]
        for item in summary["top_errors"]:
            lines.append(f"  [{item['count']}x] {item['error']}")
    return "\n".join(lines)


def render_html(summary: dict) -> str:
    o = summary["overall"]
    lat = o["latency_ms"]

    def rows(groups: dict) -> str:
        out = []
        for name, g in groups.items():
            out.append(
                "<tr>"
                f"<td>{name}</td><td>{g['calls']}</td>"
                f"<td>{g['error_rate'] * 100:.1f}%</td>"
                f"<td>{g['latency_ms']['avg']:.0f}</td>"
                f"<td>{g['latency_ms']['p50']:.0f}</td>"
                f"<td>{g['latency_ms']['p95']:.0f}</td>"
                f"<td>{_fmt_tokens(g['cache_read'])}</td>"
                f"<td>${g['cost_usd']:.4f}</td></tr>"
            )
        return "\n".join(out) or '<tr><td colspan="8">no data</td></tr>'

    def errors_html() -> str:
        if not summary["top_errors"]:
            return "<p>no errors</p>"
        items = "".join(
            f"<li>[{i['count']}x] {i['error']}</li>" for i in summary["top_errors"]
        )
        return f"<ul>{items}</ul>"

    err = o["error_rate"]
    err_color = "#ef4444" if err > 0.2 else ("#f59e0b" if err > 0.05 else "#22c55e")
    return f"""<!doctype html>
<html lang="th"><head><meta charset="utf-8">
<title>AXIS LLM Monitor</title>
<style>
body{{background:#0a0a0a;color:#ededed;font-family:Inter,system-ui,sans-serif;margin:32px}}
h1{{font-size:20px}} h2{{font-size:16px;margin-top:32px}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #2a2a2a;padding:8px 12px;text-align:right;font-size:13px}}
th:first-child,td:first-child{{text-align:left}}
th{{background:#141414}} td{{background:#141414}}
.err{{color:{err_color};font-weight:700}} code{{font-family:'JetBrains Mono',monospace}}
</style></head><body>
<h1>AXIS LLM Monitor</h1>
<p>generated {summary["generated_at"]} · window {summary["window_days"]}d ·
calls {o["calls"]} · ok {o["ok"]} · failed {o["failed"]} ·
<span class="err">error_rate {err:.1%}</span></p>
<p>latency_ms avg {lat["avg"]:.0f} · p50 {lat["p50"]:.0f} · p95 {lat["p95"]:.0f} ·
tokens in {_fmt_tokens(o["input"])} · out {_fmt_tokens(o["output"])} ·
cache_read {_fmt_tokens(o["cache_read"])} · cost ${o["cost_usd"]:.4f}</p>
<h2>By model</h2>
<table><tr><th>model</th><th>calls</th><th>err%</th><th>avg ms</th><th>p50 ms</th><th>p95 ms</th><th>cache_read</th><th>cost</th></tr>
{rows(summary["by_model"])}</table>
<h2>By agent</h2>
<table><tr><th>agent</th><th>calls</th><th>err%</th><th>avg ms</th><th>p50 ms</th><th>p95 ms</th><th>cache_read</th><th>cost</th></tr>
{rows(summary["by_agent"])}</table>
<h2>Top errors</h2>
{errors_html()}
</body></html>
"""

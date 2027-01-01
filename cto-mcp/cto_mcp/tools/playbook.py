"""Playbook (prompt/checklist resources) + measured health."""

from __future__ import annotations

from pathlib import Path

from .. import __version__

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

_KINDS = {
    "cto_soul": "cto_soul.template.md",
    "routing_matrix": "routing_matrix.template.md",
    "checklist_review": "checklists/review.md",
    "checklist_release": "checklists/release.md",
}


def playbook(ctx, kind="cto_soul") -> dict:
    if not isinstance(kind, str) or not kind.strip():
        return {"ok": False, "error": "invalid_kind"}
    rel = _KINDS.get(kind)
    if rel is None and kind.startswith("team/"):
        slug = kind.split("/", 1)[1]
        if not slug or not all(ch.isalnum() or ch in "-_" for ch in slug):
            return {"ok": False, "error": "invalid_kind"}
        rel = f"team/{slug}.md"
    if rel is None:
        return {
            "ok": False,
            "error": "unknown_kind",
            "kinds": sorted(_KINDS) + ["team/<slug>"],
        }
    path = PROMPTS_DIR / rel
    if not path.is_file():
        return {"ok": False, "error": "prompt_missing", "kind": kind}
    return {"ok": True, "kind": kind, "content": path.read_text(encoding="utf-8")}


def health(ctx) -> dict:
    """Measured health: storage writable, ledger chain verifies, suites present."""

    checks: dict[str, bool] = {}
    reasons: list[str] = []
    checks["config"] = True

    try:
        ctx.storage.mkdir(parents=True, exist_ok=True)
        probe = ctx.storage / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        checks["storage_writable"] = True
    except OSError as exc:
        checks["storage_writable"] = False
        reasons.append(f"storage: {exc}")

    verify = ctx.ledger.verify()
    checks["ledger"] = bool(verify.get("ok"))
    if not verify.get("ok"):
        reasons.append(f"ledger: {verify.get('error')}")

    suites = sorted(ctx.config.suites)
    checks["suites"] = len(suites) > 0
    if not suites:
        reasons.append("no suites configured")

    status = "healthy" if all(checks.values()) else "degraded"
    return {
        "ok": True,
        "status": status,
        "checks": checks,
        "reasons": reasons,
        "suites": suites,
        "ledger_rows": verify.get("rows"),
        "version": __version__,
    }

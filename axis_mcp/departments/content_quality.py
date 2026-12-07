"""Deterministic Thai content quality gate (no LLM, never rewrites).

One content candidate goes in, a list of findings comes out. The gate is
mechanism: the Pro pack supplies premium profiles, required terms and brand
blocklists through ``content_quality_check``; the checks themselves are open.

Checks are intentionally conservative:

* a **block** finding means "do not ship this as-is" (leftover placeholder in a
  final, a health/financial guarantee, a corrupted character, a secret)
* a **warn** finding is style advice (superlative, hashtag count, length)
* every threshold comes from a named profile or the caller, never from a guess
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

THAI_RE = re.compile(r"[\u0e00-\u0e7f]")
LETTER_RE = re.compile(r"[A-Za-z\u0e00-\u0e7f]")
HASHTAG_RE = re.compile(r"#[\w\u0e00-\u0e7f]+")
URL_RE = re.compile(r"https?://\S+")
SECRET_RES = (
    re.compile(r"sk-[A-Za-z0-9_\-.]{8,}"),
    re.compile(r"bearer\s+[A-Za-z0-9_\-.]{8,}", re.IGNORECASE),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.IGNORECASE),
)
#: Placeholders the content templates leave for a human/model to fill.
PLACEHOLDER_RE = re.compile(
    r"\[[^\]\n]{2,90}\]|\{[a-z][a-z0-9_]{1,40}\}|\b(TODO|TBD)\b"
)

#: Claims that block: health cures, guaranteed outcomes, absolute safety.
BLOCK_CLAIMS = (
    "รักษาโรค",
    "หายขาด",
    "การันตีผล",
    "การันตีหาย",
    "ผลลัพธ์ 100%",
    "ไม่มีผลข้างเคียง",
    "ปลอดภัย 100%",
    "กำไรแน่นอน",
    "รวยแน่นอน",
    "ฟรีดอกเบี้ยตลอดชีพ",
)
#: Superlatives that warn (Thai ad rules may also require evidence).
WARN_CLAIMS = ("ดีที่สุด", "อันดับ 1", "ถูกที่สุด", "เร็วที่สุด", "ดีกว่าใคร", "100%")

#: Default call-to-action markers for commerce content.
CTA_MARKERS = (
    "สั่งซื้อ",
    "สั่งเลย",
    "ทักเลย",
    "ช้อป",
    "ซื้อเลย",
    "กดลิงก์",
    "กดสั่ง",
    "line",
    "dm",
    "inbox",
    "add to cart",
    "shop now",
)

PROFILES: dict[str, dict[str, Any]] = {
    "social_post": {
        "min_chars": 40,
        "max_chars": 2200,
        "require_cta": True,
        "max_hashtags": 10,
        "max_emoji": 12,
    },
    "product_description": {
        "min_chars": 80,
        "max_chars": 5000,
        "require_cta": True,
        "max_hashtags": 5,
        "max_emoji": 8,
    },
    "ad_copy": {
        "min_chars": 20,
        "max_chars": 600,
        "require_cta": True,
        "max_hashtags": 5,
        "max_emoji": 6,
    },
    "article": {
        "min_chars": 300,
        "max_chars": 30000,
        "require_cta": False,
        "max_hashtags": 15,
        "max_emoji": 10,
    },
    "email": {
        "min_chars": 60,
        "max_chars": 10000,
        "require_cta": True,
        "max_hashtags": 3,
        "max_emoji": 6,
    },
}

#: Hard platform caps for the text field (longer is rejected by the platform).
PLATFORM_LIMITS: dict[str, int] = {
    "tiktok_caption": 2200,
    "shopee_title": 120,
    "lazada_title": 255,
    "line_broadcast": 5000,
    "facebook_post": 63206,
    "instagram_caption": 2200,
    "email_subject": 150,
}


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "severity": self.severity, "message": self.message}


@dataclass(frozen=True)
class GateResult:
    ok: bool
    profile: str
    stage: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "profile": self.profile,
            "stage": self.stage,
            "findings": [finding.as_dict() for finding in self.findings],
            "blocking": [f.code for f in self.findings if f.severity == "block"],
            "warnings": [f.code for f in self.findings if f.severity == "warn"],
            "metrics": self.metrics,
        }


def _emoji_count(text: str) -> int:
    count = 0
    for char in text:
        code = ord(char)
        if 0x1F000 <= code <= 0x1FAFF or 0x2600 <= code <= 0x27BF:
            count += 1
    return count


def _thai_ratio(text: str) -> float:
    letters = LETTER_RE.findall(text)
    if not letters:
        return 0.0
    return round(len(THAI_RE.findall(text)) / len(letters), 3)


def metrics_of(text: str) -> dict[str, Any]:
    """Small observable numbers the gate reports (never a score)."""

    hashtags = HASHTAG_RE.findall(text)
    return {
        "chars": len(text),
        "lines": len(text.splitlines()),
        "thai_ratio": _thai_ratio(text),
        "hashtags": len(hashtags),
        "urls": len(URL_RE.findall(text)),
        "emoji": _emoji_count(text),
        "placeholders": len(PLACEHOLDER_RE.findall(text)),
    }


def check_content(
    text: str,
    *,
    profile: str = "social_post",
    platform: str = "",
    required_terms: tuple[str, ...] | list[str] = (),
    forbidden_terms: tuple[str, ...] | list[str] = (),
    stage: str = "final",
) -> GateResult:
    """Run every check for one candidate. ``ok`` means no blocking finding."""

    if not isinstance(text, str):
        text = ""
    profile_name = str(profile or "social_post").strip().lower()
    spec = PROFILES.get(profile_name)
    stage_name = "draft" if str(stage).lower() == "draft" else "final"
    findings: list[Finding] = []

    def add(code: str, severity: str, message: str) -> None:
        findings.append(Finding(code=code, severity=severity, message=message))

    if spec is None:
        add("unknown_profile", "block", f"profile '{profile_name}' is not defined")
        spec = PROFILES["social_post"]
        profile_name = "social_post"

    if not text.strip():
        add("empty", "block", "content is empty")
        return GateResult(False, profile_name, stage_name, findings, metrics_of(text))

    if "\ufffd" in text:
        add("corrupted_chars", "block", "content contains U+FFFD (broken encoding)")
    if _thai_ratio(text) < 0.2:
        add("low_thai_ratio", "warn", "very little Thai text for a Thai content pack")

    chars = len(text)
    if chars < int(spec["min_chars"]):
        add(
            "too_short",
            "block",
            f"{chars} chars < min {spec['min_chars']} ({profile_name})",
        )
    if chars > int(spec["max_chars"]):
        add(
            "too_long",
            "block",
            f"{chars} chars > max {spec['max_chars']} ({profile_name})",
        )

    platform_name = str(platform or "").strip().lower()
    limit = PLATFORM_LIMITS.get(platform_name)
    if platform_name and limit is None:
        add(
            "unknown_platform", "warn", f"platform '{platform_name}' has no known limit"
        )
    elif limit is not None and chars > limit:
        add("platform_limit", "block", f"{chars} chars > {platform_name} limit {limit}")

    placeholders = PLACEHOLDER_RE.findall(text)
    if placeholders and stage_name == "final":
        add(
            "placeholder_left",
            "block",
            f"{len(placeholders)} placeholder(s) left in a final",
        )
    elif placeholders:
        add("placeholder_draft", "warn", f"{len(placeholders)} placeholder(s) (draft)")

    lowered = text.lower()
    for claim in BLOCK_CLAIMS:
        if claim.lower() in lowered:
            add("banned_claim", "block", f"claim needs legal evidence: '{claim}'")
    for claim in WARN_CLAIMS:
        if claim.lower() in lowered:
            add("risky_claim", "warn", f"superlative/absolute claim: '{claim}'")

    hashtags = HASHTAG_RE.findall(text)
    if len(hashtags) > int(spec["max_hashtags"]):
        add(
            "too_many_hashtags",
            "warn",
            f"{len(hashtags)} hashtags > {spec['max_hashtags']}",
        )
    emoji = _emoji_count(text)
    if emoji > int(spec["max_emoji"]):
        add("too_many_emoji", "warn", f"{emoji} emoji > {spec['max_emoji']}")

    if spec.get("require_cta") and not any(marker in lowered for marker in CTA_MARKERS):
        add("missing_cta", "warn", "no call to action found")

    for term in required_terms or ():
        name = str(term).strip()
        if name and name.lower() not in lowered:
            add("missing_required_term", "block", f"required term missing: '{name}'")
    for term in forbidden_terms or ():
        name = str(term).strip()
        if name and name.lower() in lowered:
            add("forbidden_term", "block", f"forbidden term present: '{name}'")

    for pattern in SECRET_RES:
        if pattern.search(text):
            add(
                "possible_secret",
                "block",
                "content looks like it contains a secret/API key",
            )
            break

    ok = not any(finding.severity == "block" for finding in findings)
    return GateResult(ok, profile_name, stage_name, findings, metrics_of(text))


__all__ = [
    "BLOCK_CLAIMS",
    "Finding",
    "GateResult",
    "PLATFORM_LIMITS",
    "PROFILES",
    "WARN_CLAIMS",
    "check_content",
    "metrics_of",
]

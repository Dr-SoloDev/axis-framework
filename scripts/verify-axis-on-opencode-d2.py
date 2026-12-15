#!/usr/bin/env python3
"""D2 mini-agent: ตรวจชุด docs/axis-on-opencode (D1 8 ไฟล์) + config OK.

เจ้าของ: @engineering-changful · Owner อนุมัติ D2 แล้ว · ยังไม่ commit รอ checker.
ใช้เครื่องมือจริง: read (pathlib) + grep (re) + run (subprocess).
Exit 0 = ผ่านทุกข้อ, 1 = มีข้อตก.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "axis-on-opencode"
FILES = [
    "00-INDEX.md",
    "01-install.md",
    "02-bus.md",
    "03-mcp-wiring.md",
    "04-features.md",
    "05-daily-ops.md",
    "06-restart-troubleshoot.md",
    "07-faq.md",
]
SECTIONS = ["## 1.", "## 2.", "## 3.", "## 4.", "## 5."]
SELF_PATH = "docs/axis-on-opencode/"
FENCE = chr(96) * 3  # triple backtick — no code block allowed in D1
LINES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    line = f"{'PASS' if ok else 'FAIL'} {name}"
    if detail and not ok:
        line += f" — {detail}"
    LINES.append(line)
    print(line, flush=True)


def main() -> int:
    missing = [f for f in FILES if not (DOC / f).is_file()]
    check("files-complete: 8 ไฟล์ D1 ครบ", not missing, f"หาย: {missing}")

    bad_sections: list[str] = []
    for f in FILES:
        p = DOC / f
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        for s in SECTIONS:
            if s not in text:
                bad_sections.append(f"{f}:{s}")
    check("d1-sections: ทุกไฟล์มีหัวข้อ ## 1-5", not bad_sections, str(bad_sections))

    index = (DOC / "00-INDEX.md").read_text(encoding="utf-8")
    check("index-links: INDEX อ้าง self-path ถูก", SELF_PATH in index)

    fenced = [f for f in FILES if FENCE in (DOC / f).read_text(encoding="utf-8")]
    check("no-code-fences: D1 ไม่มี code block", not fenced, f"มี fence: {fenced}")

    shebang = [
        f
        for f in FILES
        if re.search(
            r"^#!/|^import |^def ", (DOC / f).read_text(encoding="utf-8"), re.M
        )
    ]
    check("no-code-body: D1 ไม่มีโค้ดจริง", not shebang, f"มีโค้ด: {shebang}")

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate-opencode-config.py")],
        capture_output=True,
        text=True,
        timeout=120,
        cwd=str(ROOT),
    )
    check(
        "config-ok: validate-opencode-config exit 0",
        proc.returncode == 0,
        (proc.stdout + proc.stderr).strip().splitlines()[-1]
        if (proc.stdout + proc.stderr).strip()
        else f"exit={proc.returncode}",
    )

    failed = sum(x.startswith("FAIL") for x in LINES)
    print(f"\n{LEN()}/{len(LINES)} checks passed", flush=True)
    return 1 if failed else 0


def LEN() -> int:
    return len(LINES) - sum(x.startswith("FAIL") for x in LINES)


if __name__ == "__main__":
    raise SystemExit(main())

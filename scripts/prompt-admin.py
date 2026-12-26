#!/usr/bin/env python3
"""🎛 Prompt Admin — registry, verify, activate, A/B assignment probe

ตัวอย่าง
────────
  python scripts/prompt-admin.py list
  python scripts/prompt-admin.py verify
  python scripts/prompt-admin.py register ceo v2 profiles/ceo/SOUL-COMPACT-v2.md --status candidate
  python scripts/prompt-admin.py activate ceo v2
  python scripts/prompt-admin.py assign --experiment ceo-ab-1 --session ses_xxx --variants v1:50,v2:50

หมายเหตุ: activate เปลี่ยนเฉพาะ registry (ฝั่ง workers) —
ฝั่ง OpenCode agents ต้องเปลี่ยน `{file:...}` ใน opencode.jsonc ให้ตรงกัน
(script พิมพ์ path ที่ต้องเปลี่ยนไว้ให้ทุกครั้ง)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workers.prompt_registry import (  # noqa: E402
    RegistryError,
    activate,
    assign_variant,
    load_registry,
    register_version,
    resolve_prompt,
    verify_all,
)


def _parse_variants(spec: str) -> list[dict]:
    variants = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        name, _, weight = part.partition(":")
        variants.append({"version": name.strip(), "weight": int(weight or 0)})
    return variants


def main() -> int:
    ap = argparse.ArgumentParser(description="Prompt registry admin")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="แสดง prompts/versions/active")
    sub.add_parser("verify", help="ตรวจ sha256 ทุก version (fail-closed)")

    p_reg = sub.add_parser(
        "register", help="ลงทะเบียน version ใหม่ (คำนวณ sha จากไฟล์จริง)"
    )
    p_reg.add_argument("prompt_id")
    p_reg.add_argument("version")
    p_reg.add_argument("path")
    p_reg.add_argument("--status", default="candidate")
    p_reg.add_argument("--note", default="")

    p_act = sub.add_parser("activate", help="สลับ active version (verify sha ก่อน)")
    p_act.add_argument("prompt_id")
    p_act.add_argument("version")

    p_asg = sub.add_parser("assign", help="ทดสอบ A/B assignment (deterministic)")
    p_asg.add_argument("--experiment", required=True)
    p_asg.add_argument("--session", required=True)
    p_asg.add_argument(
        "--variants", required=True, help='เช่น "v1:50,v2:50" (รวมต้อง 100)'
    )

    args = ap.parse_args()

    try:
        if args.cmd == "list":
            registry = load_registry()
            print(json.dumps(registry.get("prompts", {}), ensure_ascii=False, indent=2))
        elif args.cmd == "verify":
            problems = verify_all()
            if problems:
                print("VERIFY FAILED:")
                print(json.dumps(problems, ensure_ascii=False, indent=2))
                return 1
            print("VERIFY OK — ทุก version ตรง sha256 ใน registry")
        elif args.cmd == "register":
            meta = register_version(
                args.prompt_id,
                args.version,
                args.path,
                status=args.status,
                note=args.note,
            )
            print(
                f"registered {args.prompt_id}@{args.version}: {json.dumps(meta, ensure_ascii=False)}"
            )
        elif args.cmd == "activate":
            resolved = activate(args.prompt_id, args.version)
            print(f"activated {args.prompt_id}@{args.version}")
            print(f"file: {resolved['path']}")
            print(
                "⚠️ อย่าลืมเปลี่ยนฝั่ง OpenCode: opencode.jsonc agents.*.system "
                f'→ "{{file:{Path(resolved["path"]).relative_to(Path(__file__).resolve().parent.parent)}}}"'
            )
        elif args.cmd == "assign":
            variants = _parse_variants(args.variants)
            chosen = assign_variant(args.experiment, args.session, variants)
            print(chosen)
    except (RegistryError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

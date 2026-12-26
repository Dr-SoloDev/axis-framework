"""Subscription Audit — ตรวจสอบค่าใช้จ่ายรายเดือนซ้ำซ้อน"""

import asyncio
import json
import os
import urllib.request
from datetime import timedelta
from pathlib import Path

from ..runner import Loop

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from workers.llm_provider import think

from solocorp_secrets import admin_key

BUS_URL = os.environ.get("SOLOCORP_BUS_URL", "http://127.0.0.1:8099")
API_KEY = os.environ.get("SOLOCORP_API_KEY") or admin_key()


def _fetch_context() -> dict:
    """ดึง context จาก Central Bus (fail-open — normalize fact shape)"""
    # P1-4: เลิก keys ["*"] — ใช้ explicit allowlist เช่นเดียวกับ daily_brief
    try:
        body = json.dumps({
            "agent_id": "cfo-subscription-audit",
            "keys": ["finance.*", "subscription.*", "agent.status.*"],
        }).encode()
        req = urllib.request.Request(
            f"{BUS_URL}/v1/context",
            data=body,
            headers={"X-API-Key": API_KEY, "Content-Type": "application/json"},
            method="POST",
        )
        resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
        facts = []
        for f in resp.get("facts", []):
            facts.append({
                "id": f.get("key", f.get("id", "?")),
                "content": str(f.get("value", f.get("content", ""))),
            })
        return {"facts": facts, "queue": resp.get("queue", []),
                "queue_pending": resp.get("queue_pending", 0)}
    except Exception as e:
        return {"facts": [], "queue": []}


class SubscriptionAuditLoop(Loop):
    loop_id = "subscription_audit"
    interval = timedelta(days=30)
    trust_level = 4  # L4 — auto-execute
    model_hint = "stealth/ox-alpha"

    def run(self) -> str:
        ctx = _fetch_context()
        facts = ctx.get("facts", [])
        queue = ctx.get("queue", [])
        queue_depth = len(queue)

        facts_text = "\n".join(
            f"- [{f.get('id','?')}] {f.get('content','')[:200]}"
            for f in facts[:20]
        )

        # NOTE: legacy deepseek free model returned EMPTY on long Thai prompts
        # (same bug class as daily_brief — verified 2026-08-04).
        # Prompt uses EN structure + TH output instruction — stable. Fallback retries EN-only.
        prompt = (
            f"You are CFO of SoloCorp OS. Org status:\n{facts_text}\n\n"
            f"Audit subscriptions for duplicates or unnecessary costs. Respond in Thai, max 8 lines:\n"
            f"1. Duplicate subscriptions?\n2. Monthly recurring costs?\n3. Cost reduction recommendations"
        )

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(
                think(prompt, system_prompt="You are CFO meetoo of SoloCorp OS. Output in Thai.", agent="subscription-audit")
            )
            loop.close()

            # Fallback: EN-only short prompt if model returned empty (LLM ไม่พร้อม)
            if result.startswith("⚠️ LLM ไม่พร้อม"):
                result = self._fallback_en(facts_text)
            return f"## CFO Subscription Audit\n\n{result}"
        except Exception as e:
            return f"⚠️ subscription_audit: LLM ไม่พร้อม — {e}"

    @staticmethod
    def _fallback_en(facts_text: str) -> str:
        """Retry with short EN-only prompt (verified working for long input)."""
        prompt = (
            f"SoloCorp OS subscription audit. Status:\n{facts_text[:500]}\n\n"
            f"List duplicate subscriptions, monthly recurring costs, cost reduction ideas. Max 8 lines."
        )
        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(
                think(prompt, system_prompt="You are SoloCorp CFO. Be concise.", max_tokens=300, agent="subscription-audit")
            )
            loop.close()
            return result
        except Exception as e:
            return f"⚠️ subscription_audit: fallback failed — {e}"

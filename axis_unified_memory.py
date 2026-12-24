"""
AXIS Unified Memory — bridges OpenCode session memory with AXIS brain files.

Syncs:
- OpenCode session close → append to brain/session-log.md
- AXIS brain files → inject into OpenCode session context on bootstrap
- Shared memory: brain/ceo-memory.json accessible from both sides

Usage:
    python axis_unified_memory.py --sync          # Sync all pending sessions
    python axis_unified_memory.py --bootstrap     # Bootstrap context from brain files
    python axis_unified_memory.py --status        # Show memory status
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("axis_unified_memory")

BRAIN_DIR = Path("/data/projects/Lab-solocorp-os2.4/brain")
SESSION_LOG = BRAIN_DIR / "session-log.md"
LEARNED = BRAIN_DIR / "learnt.md"
CEO_MEMORY = BRAIN_DIR / "ceo-memory.json"
MISSION = BRAIN_DIR / "mission-solocorp-reason.md"

OPENCODE_URL = os.environ.get("OPENCODE_URL", "http://127.0.0.1:4096")
OPENCODE_PASSWORD = os.environ.get("OPENCODE_SERVER_PASSWORD", "")


# ── Memory Readers ───────────────────────────────────────────

def read_session_log(last_n: int = 5) -> str:
    """Read last N sessions from session-log.md."""
    if not SESSION_LOG.exists():
        return ""
    content = SESSION_LOG.read_text(encoding="utf-8")
    # Split by session headers (## Session:)
    sessions = content.split("\n## Session:")
    if len(sessions) <= 1:
        return content[-2000:]  # last 2000 chars
    # Return last N sessions
    recent = sessions[-last_n:]
    return "\n## Session:".join(recent)


def read_learnt() -> str:
    """Read learnt.md lessons."""
    if not LEARNED.exists():
        return ""
    return LEARNED.read_text(encoding="utf-8")[-3000:]


def read_ceo_memory() -> dict:
    """Read ceo-memory.json."""
    if not CEO_MEMORY.exists():
        return {}
    try:
        return json.loads(CEO_MEMORY.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def read_mission() -> str:
    """Read mission statement."""
    if not MISSION.exists():
        return ""
    return MISSION.read_text(encoding="utf-8")[:2000]


# ── Memory Writers ───────────────────────────────────────────

def append_session_log(entry: str) -> bool:
    """Append an entry to session-log.md."""
    try:
        SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(SESSION_LOG, "a", encoding="utf-8") as f:
            f.write(entry)
            f.write("\n")
        return True
    except Exception as e:
        logger.error(f"Failed to append to session-log: {e}")
        return False


def append_learnt(lesson: str) -> bool:
    """Append a lesson to learnt.md."""
    try:
        LEARNED.parent.mkdir(parents=True, exist_ok=True)
        with open(LEARNED, "a", encoding="utf-8") as f:
            f.write(f"\n### {datetime.now(timezone.utc).strftime('%Y-%m-%d')}\n")
            f.write(lesson)
            f.write("\n")
        return True
    except Exception as e:
        logger.error(f"Failed to append to learnt: {e}")
        return False


def update_ceo_memory(key: str, value: Any) -> bool:
    """Update a key in ceo-memory.json."""
    try:
        memory = read_ceo_memory()
        memory[key] = value
        memory["updated_at"] = datetime.now(timezone.utc).isoformat()
        CEO_MEMORY.parent.mkdir(parents=True, exist_ok=True)
        CEO_MEMORY.write_text(json.dumps(memory, indent=2, ensure_ascii=False), encoding="utf-8")
        return True
    except Exception as e:
        logger.error(f"Failed to update ceo-memory: {e}")
        return False


# ── Bootstrap Context ────────────────────────────────────────

def build_bootstrap_context() -> str:
    """Build context string from brain files for OpenCode session injection."""
    parts = []

    # Mission statement
    mission = read_mission()
    if mission:
        parts.append(f"## Mission\n{mission}")

    # Recent sessions
    recent = read_session_log(last_n=3)
    if recent:
        parts.append(f"## Recent Sessions\n{recent}")

    # Lessons learned
    learnt = read_learnt()
    if learnt:
        parts.append(f"## Lessons Learned\n{learnt}")

    # CEO memory summary
    memory = read_ceo_memory()
    if memory:
        # Extract key fields
        summary = {k: v for k, v in memory.items() if k not in ("updated_at",)}
        if summary:
            parts.append(f"## CEO Memory\n{json.dumps(summary, ensure_ascii=False, indent=2)}")

    return "\n\n".join(parts)


def inject_context_to_session(session_id: str, context: str) -> bool:
    """Inject brain context into an OpenCode session via instructions."""
    import httpx
    try:
        async def _inject():
            auth = ("opencode", OPENCODE_PASSWORD) if OPENCODE_PASSWORD else None
            async with httpx.AsyncClient(auth=auth, base_url=OPENCODE_URL, timeout=10.0) as client:
                # Use the instructions API to add context
                resp = await client.put(
                    f"/api/session/{session_id}/environment",
                    json={"AXIS_BRAIN_CONTEXT": context[:5000]},  # Limit size
                )
                return resp.status_code == 200
        import asyncio
        return asyncio.run(_inject())
    except Exception as e:
        logger.error(f"Failed to inject context: {e}")
        return False


# ── Session Sync ─────────────────────────────────────────────

def sync_session_to_brain(session_id: str, session_data: dict) -> bool:
    """Sync an OpenCode session to AXIS brain files."""
    try:
        agent = session_data.get("agent", "unknown")
        model = session_data.get("model", {})
        model_id = model.get("id", "unknown") if isinstance(model, dict) else str(model)
        messages = session_data.get("messages", [])
        cost = session_data.get("cost", 0)
        tokens = session_data.get("tokens", {})

        # Build session log entry
        entry = f"""
## Session: {session_id}
- **Agent**: {agent}
- **Model**: {model_id}
- **Messages**: {len(messages)}
- **Cost**: ${cost:.4f}
- **Tokens**: input={tokens.get('input', 0)}, output={tokens.get('output', 0)}
- **Closed**: {datetime.now(timezone.utc).isoformat()}
"""
        # Add message summary
        if messages:
            assistant_msgs = [m for m in messages if m.get("type") == "assistant"]
            if assistant_msgs:
                last = assistant_msgs[-1]
                content = last.get("content", [])
                if isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text":
                            text = part.get("text", "")[:200]
                            entry += f"- **Last response**: {text}\n"

        return append_session_log(entry)
    except Exception as e:
        logger.error(f"Failed to sync session: {e}")
        return False


async def sync_all_pending_sessions() -> int:
    """Sync all sessions from OpenCode to AXIS brain."""
    import httpx
    synced = 0
    try:
        auth = ("opencode", OPENCODE_PASSWORD) if OPENCODE_PASSWORD else None
        async with httpx.AsyncClient(auth=auth, base_url=OPENCODE_URL, timeout=30.0) as client:
            resp = await client.get("/api/session")
            if resp.status_code != 200:
                return 0
            data = resp.json()
            sessions = data.get("data", data) if isinstance(data, dict) else data
            if not isinstance(sessions, list):
                sessions = []

            for session in sessions:
                sid = session.get("id") or session.get("sessionID")
                if not sid:
                    continue
                # Get messages
                msgs_resp = await client.get(f"/api/session/{sid}/message")
                messages = []
                if msgs_resp.status_code == 200:
                    msgs_data = msgs_resp.json()
                    messages = msgs_data.get("data", msgs_data) if isinstance(msgs_data, dict) else msgs_data
                    if not isinstance(messages, list):
                        messages = []

                session_data = {
                    "agent": session.get("agent", "unknown"),
                    "model": session.get("model", {}),
                    "messages": messages,
                    "cost": session.get("cost", 0),
                    "tokens": session.get("tokens", {}),
                }
                if sync_session_to_brain(sid, session_data):
                    synced += 1
    except Exception as e:
        logger.error(f"Failed to sync sessions: {e}")
    return synced


# ── OpenCode Plugin Hook (for session close) ─────────────────

OPENCODE_PLUGIN_HOOK = '''
// Add to axis-opencode-plugin/src/index.ts hooks:
ctx.hooks.onSessionClose(async (session) => {
  // Append to AXIS brain/session-log.md
  const entry = `\\n## Session: ${session.id}\\n- Agent: ${session.agent || "unknown"}\\n- Model: ${session.model || "unknown"}\\n- Closed: ${new Date().toISOString()}\\n`;
  await fetch("http://127.0.0.1:8099/api/memory/append", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": process.env.SOLOCORP_API_KEY || "" },
    body: JSON.stringify({ file: "session-log", content: entry }),
  }).catch(e => console.warn("[AXIS] Memory append failed:", e));
});
'''


# ── CLI ──────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AXIS Unified Memory")
    parser.add_argument("--sync", action="store_true", help="Sync all pending sessions to brain")
    parser.add_argument("--bootstrap", action="store_true", help="Build bootstrap context from brain files")
    parser.add_argument("--status", action="store_true", help="Show memory status")
    parser.add_argument("--inject", type=str, help="Inject context to session ID")
    args = parser.parse_args()

    if args.sync:
        import asyncio
        count = asyncio.run(sync_all_pending_sessions())
        print(f"Synced {count} sessions to brain")
    elif args.bootstrap:
        context = build_bootstrap_context()
        print(f"Bootstrap context ({len(context)} chars):")
        print(context[:1000])
        print("..." if len(context) > 1000 else "")
    elif args.status:
        print(json.dumps({
            "session_log_exists": SESSION_LOG.exists(),
            "session_log_size": SESSION_LOG.stat().st_size if SESSION_LOG.exists() else 0,
            "learnt_exists": LEARNED.exists(),
            "learnt_size": LEARNED.stat().st_size if LEARNED.exists() else 0,
            "ceo_memory_exists": CEO_MEMORY.exists(),
            "mission_exists": MISSION.exists(),
        }, indent=2))
    elif args.inject:
        context = build_bootstrap_context()
        success = inject_context_to_session(args.inject, context)
        print(f"Inject to {args.inject}: {'OK' if success else 'FAILED'}")
    else:
        print("Usage: --sync | --bootstrap | --status | --inject <session_id>")


if __name__ == "__main__":
    main()

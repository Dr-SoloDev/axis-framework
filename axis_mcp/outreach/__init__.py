"""AXIS Outreach — shared platform MCP module (MVP-0, MIT).

Local, deterministic outreach engine for Sales and CMO: import → signals →
campaign/outbox → pre-send gate → pending approval request → human-only CLI
decision.  No sending, no network, no LLM calls in MVP-0.
"""

__version__ = "0.1.0"
PHASE = "MVP-0"

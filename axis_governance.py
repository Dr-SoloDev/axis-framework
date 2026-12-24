"""
AXIS Governance Integration — maps AXIS permission levels to OpenCode permissions.

Maps:
- L5 (Owner) → allow all
- L4 (CEO) → allow most, ask destructive
- L3 (COO/Heads) → allow department scope, deny cross-dept
- L2 (Specialists) → allow assigned tools only
- L1 (Auto) → deny interactive tools

Also provides:
- Policy enforcement (ordered rules)
- Certification gate (D1-D4 check before execution)
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("axis_governance")

# ── AXIS Level → OpenCode Permission Mapping ─────────────────

AXIS_LEVEL_PERMISSIONS = {
    "L5": {  # Owner
        "description": "Full access — vision, org structure, core product",
        "rules": [
            {"action": "*", "resource": "*", "effect": "allow"},
        ],
    },
    "L4": {  # CEO
        "description": "Strategic access — cross-dept, budget, roadmap",
        "rules": [
            {"action": "*", "resource": "*", "effect": "allow"},
            {"action": "shell", "resource": "rm *", "effect": "ask"},
            {"action": "shell", "resource": "git push *", "effect": "ask"},
            {"action": "shell", "resource": "docker *", "effect": "ask"},
        ],
    },
    "L3": {  # COO / Department Heads
        "description": "Department scope — daily ops, cross-dept handoff",
        "rules": [
            {"action": "read", "resource": "*", "effect": "allow"},
            {"action": "edit", "resource": "*", "effect": "allow"},
            {"action": "glob", "resource": "*", "effect": "allow"},
            {"action": "grep", "resource": "*", "effect": "allow"},
            {"action": "shell", "resource": "*", "effect": "ask"},
            {"action": "shell", "resource": "rm *", "effect": "deny"},
            {"action": "shell", "resource": "git push *", "effect": "deny"},
            {"action": "subagent", "resource": "*", "effect": "allow"},
            {"action": "external_directory", "resource": "*", "effect": "ask"},
        ],
    },
    "L2": {  # Specialists
        "description": "Assigned tools only — implementation, testing",
        "rules": [
            {"action": "read", "resource": "*", "effect": "allow"},
            {"action": "edit", "resource": "*", "effect": "allow"},
            {"action": "glob", "resource": "*", "effect": "allow"},
            {"action": "grep", "resource": "*", "effect": "allow"},
            {"action": "shell", "resource": "*", "effect": "ask"},
            {"action": "shell", "resource": "rm *", "effect": "deny"},
            {"action": "shell", "resource": "git push *", "effect": "deny"},
            {"action": "subagent", "resource": "*", "effect": "deny"},
            {"action": "external_directory", "resource": "*", "effect": "ask"},
        ],
    },
    "L1": {  # Auto-pilot
        "description": "Automated only — no interactive tools",
        "rules": [
            {"action": "read", "resource": "*", "effect": "allow"},
            {"action": "glob", "resource": "*", "effect": "allow"},
            {"action": "grep", "resource": "*", "effect": "allow"},
            {"action": "edit", "resource": "*", "effect": "deny"},
            {"action": "shell", "resource": "*", "effect": "deny"},
            {"action": "subagent", "resource": "*", "effect": "deny"},
            {"action": "external_directory", "resource": "*", "effect": "deny"},
            {"action": "webfetch", "resource": "*", "effect": "deny"},
            {"action": "websearch", "resource": "*", "effect": "deny"},
        ],
    },
}

# ── Department → AXIS Level Mapping ──────────────────────────

DEPARTMENT_LEVELS = {
    "ceo": "L4",
    "cfo": "L3",
    "cmo": "L3",
    "coo": "L3",
    "cto": "L3",
    "architect": "L3",
    "product": "L3",
    "engineering": "L2",
    "design": "L2",
    "ui-designer": "L2",
    "qa": "L2",
    "sales": "L2",
    "support": "L2",
    "legal": "L3",
    "web3": "L2",
    "content-creator": "L2",
    "neteng": "L2",
    "cybersec": "L2",
    "psychology": "L2",
    "rd-lab": "L2",
    "loop-runner": "L1",
    "pipeline-executor": "L1",
}


def get_permissions_for_department(dept: str) -> list[dict]:
    """Get OpenCode permission rules for a department."""
    level = DEPARTMENT_LEVELS.get(dept, "L2")
    return AXIS_LEVEL_PERMISSIONS[level]["rules"]


def get_permissions_for_level(level: str) -> list[dict]:
    """Get OpenCode permission rules for an AXIS level."""
    return AXIS_LEVEL_PERMISSIONS.get(level, AXIS_LEVEL_PERMISSIONS["L2"])["rules"]


# ── Policy Enforcement ───────────────────────────────────────

AXIS_POLICIES = [
    # Block free models (org policy)
    {"action": "provider.use", "resource": "*", "effect": "deny"},
    {"action": "provider.use", "resource": "opencode-go", "effect": "allow"},
    # Block destructive shell commands
    {"action": "shell", "resource": "rm -rf *", "effect": "deny"},
    {"action": "shell", "resource": "sudo *", "effect": "deny"},
    {"action": "shell", "resource": "chown *", "effect": "deny"},
    {"action": "shell", "resource": "git push --force*", "effect": "deny"},
    {"action": "shell", "resource": "git reset --hard *", "effect": "deny"},
    # Protect sensitive files
    {"action": "read", "resource": "*.env", "effect": "ask"},
    {"action": "read", "resource": "legal_vault/**", "effect": "deny"},
    {"action": "edit", "resource": "opencode.json", "effect": "ask"},
    {"action": "edit", "resource": "opencode.jsonc", "effect": "ask"},
    # Allow safe operations
    {"action": "read", "resource": "*", "effect": "allow"},
    {"action": "glob", "resource": "*", "effect": "allow"},
    {"action": "grep", "resource": "*", "effect": "allow"},
]


def generate_opencode_config(department: str) -> dict:
    """Generate OpenCode config snippet for a department."""
    level = DEPARTMENT_LEVELS.get(department, "L2")
    permissions = get_permissions_for_department(department)
    return {
        "agent": {
            department: {
                "permissions": permissions,
            }
        },
        "policies": AXIS_POLICIES,
    }


# ── Certification Gate ──────────────────────────────────────

CERTIFICATION_REGISTRY = {
    # agent_id: {"level": "D0"|"D1"|"D2"|"D3"|"D4", "certified_by": "...", "date": "..."}
}


def check_certification(agent_id: str, required_level: str = "D2") -> dict:
    """Check if an agent has sufficient certification for execution."""
    cert = CERTIFICATION_REGISTRY.get(agent_id, {"level": "D0"})
    level = cert.get("level", "D0")

    level_order = {"D0": 0, "D1": 1, "D2": 2, "D3": 3, "D4": 4}
    required = level_order.get(required_level, 2)
    actual = level_order.get(level, 0)

    if actual >= required:
        return {"allowed": True, "level": level, "required": required_level}
    else:
        return {
            "allowed": False,
            "level": level,
            "required": required_level,
            "reason": f"Agent {agent_id} is {level}, requires {required_level}+ for execution",
        }


def register_certification(agent_id: str, level: str, certified_by: str) -> dict:
    """Register certification for an agent."""
    CERTIFICATION_REGISTRY[agent_id] = {
        "level": level,
        "certified_by": certified_by,
        "date": datetime.now(timezone.utc).isoformat(),
    }
    return CERTIFICATION_REGISTRY[agent_id]


# ── Governance Report ────────────────────────────────────────

def generate_governance_report() -> dict:
    """Generate a governance report for all departments."""
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "departments": {},
        "policies": len(AXIS_POLICIES),
        "certifications": len(CERTIFICATION_REGISTRY),
    }
    for dept, level in DEPARTMENT_LEVELS.items():
        perms = get_permissions_for_department(dept)
        report["departments"][dept] = {
            "axis_level": level,
            "permission_rules": len(perms),
            "certification": CERTIFICATION_REGISTRY.get(dept, {"level": "D0"}),
        }
    return report


# ── CLI ──────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="AXIS Governance")
    parser.add_argument("--report", action="store_true", help="Generate governance report")
    parser.add_argument("--check", type=str, help="Check certification for agent")
    parser.add_argument("--level", type=str, default="D2", help="Required level")
    parser.add_argument("--dept", type=str, help="Generate config for department")
    args = parser.parse_args()

    if args.report:
        report = generate_governance_report()
        print(json.dumps(report, indent=2))
    elif args.check:
        result = check_certification(args.check, args.level)
        print(json.dumps(result, indent=2))
    elif args.dept:
        config = generate_opencode_config(args.dept)
        print(json.dumps(config, indent=2))
    else:
        print("Usage: --report | --check <agent> | --dept <department>")


if __name__ == "__main__":
    main()

"""Shared helpers for the guard hooks. Standard library only.

Hook contract (Claude Code hooks reference, https://code.claude.com/docs/en/hooks, read 2026-12-01):
- Claude Code sends the event as JSON on stdin (tool_name, tool_input, stop_hook_active, ...).
- PreToolUse: print hookSpecificOutput.permissionDecision = "deny" to block the tool call.
- Stop: print {"decision": "block", "reason": ...} to keep Claude working.
- Exit 0 with no output means no decision; the normal flow applies.
"""
import json
import os
import re
import sys
from pathlib import Path

# Used when .claude/guard.json is missing or broken, so a guard never opens up
# because its config could not be read. Keep in step with .claude/guard.json.
DEFAULTS = {
    "blocked_commands": [
        r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r",
        r"\bgit\s+push\b.*(\s--force\b|\s-f\b)",
        r"\bgit\s+reset\s+--hard\b",
        r"\bdrop\s+(table|database)\b",
        r"\.claude[\\/](settings\.json|guard\.json|hooks)",
        r"tests-passed",
    ],
    "protected_paths": [".env", ".claude/settings.json", ".claude/guard.json", ".claude/hooks/", "migrations/"],
    "source_dirs": ["src"],
    "source_exts": [".py"],
    "tests_marker": ".claude/state/tests-passed",
}


def project_dir() -> Path:
    """The project root. Claude Code sets CLAUDE_PROJECT_DIR for every hook it runs."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def load_config() -> dict:
    """Rules from .claude/guard.json laid over DEFAULTS; a missing or broken file keeps DEFAULTS."""
    config = dict(DEFAULTS)
    path = project_dir() / ".claude" / "guard.json"
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return config
    if isinstance(loaded, dict):
        config.update(loaded)
    return config


def read_event() -> dict:
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except ValueError:
        event = {}
    return event if isinstance(event, dict) else {}


def deny_tool(reason: str) -> None:
    """Block one PreToolUse call. Claude sees the reason and has to change course."""
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)


def block_stop(reason: str) -> None:
    """Keep Claude working instead of ending the turn."""
    print(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)


def first_match(patterns, text: str):
    """The first pattern found in text (case-insensitive), or None."""
    for pattern in patterns:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return pattern
    return None

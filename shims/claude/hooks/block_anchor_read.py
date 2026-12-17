#!/usr/bin/env python3
"""Claude Code PreToolUse hook: deny reads/searches touching human-owned discovery files.

Register under hooks.PreToolUse in Claude Code settings when running evidence-cartographer
against a live repo. Reads tool invocation JSON on stdin; exits 2 with stderr message to block.
"""
from __future__ import annotations

import json
import sys

BLOCKED_SUBSTRINGS = (
    "01-anchor.md",
    "human-frames.md",
    "06-brief.md",
    ".state.json",
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0  # Don't break unrelated tool calls on unexpected input

    tool_input = payload.get("tool_input") or {}
    # Check common file/search fields across Read, Grep, Glob, Bash
    candidates = [
        str(tool_input.get("file_path", "")),
        str(tool_input.get("path", "")),
        str(tool_input.get("pattern", "")),
        str(tool_input.get("glob", "")),
        str(tool_input.get("command", "")),
    ]
    joined = "\n".join(candidates)
    for needle in BLOCKED_SUBSTRINGS:
        if needle in joined:
            sys.stderr.write(
                f"Blocked by problem-discovery isolation hook: access to '{needle}' is forbidden during blind/cartographer stages.\n"
            )
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

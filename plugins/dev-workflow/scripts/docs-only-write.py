#!/usr/bin/env python3
"""PreToolUse guard: let doc-producing agents write only inside <project>/docs/.

Registered plugin-wide in hooks/hooks.json, so it sees every Write/Edit in
the session. It only restricts the investigator, planner, reviewer and
validator agents (identified by the hook payload's `agent_type`), so that
"never edits code" is enforced rather than just requested. The main session
and the implementer are left alone.

(Hooks in plugin agents' own frontmatter don't fire, so the check lives here.)

Reads the hook payload (JSON) on stdin. Exit 0 allows the call; exit 2
blocks it and the stderr message is shown to the agent.
"""
import json
import os
import sys

# Agents that only produce docs. Names come with the plugin prefix.
DOC_AGENTS = {"investigator", "planner", "reviewer", "validator"}
PLUGIN_PREFIX = "dev-workflow:"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        # Fail closed: an unreadable payload must not become a free pass.
        print("docs-only-write: could not parse hook input; blocking.", file=sys.stderr)
        return 2

    agent = payload.get("agent_type") or ""
    if not agent.startswith(PLUGIN_PREFIX) or agent[len(PLUGIN_PREFIX):] not in DOC_AGENTS:
        return 0  # main session, implementer, or an agent from elsewhere

    tool_input = payload.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    cwd = payload.get("cwd") or os.getcwd()
    if not path:
        print("docs-only-write: no file path in tool input; blocking.", file=sys.stderr)
        return 2

    # realpath resolves "..", symlinks and relative paths, so tricks like
    # docs/../src/app.py or a symlink inside docs/ can't escape.
    docs_dir = os.path.realpath(os.path.join(cwd, "docs"))
    target = os.path.realpath(os.path.join(cwd, path))
    if target == docs_dir or target.startswith(docs_dir + os.sep):
        return 0

    print(
        f"Blocked: this agent may only write inside docs/ (tried: {path}). "
        "Report the needed change in your doc instead; the implementer edits code.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())

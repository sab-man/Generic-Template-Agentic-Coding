#!/usr/bin/env python3
"""Claude Code Stop hook — keep a /flow-run session going while the active plan is unfinished.

Allows the stop when: no active plan, the plan is paused (`PAUSED:` first line of learnings.md),
the final gates pass, an approval gate (G1–G3) fails (only the developer can fix it), the gate
output did not change since the last nudge (no progress), or the session was already nudged
MAX_NUDGES times. In every case but success, the human decides what comes next.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_NUDGES = 5


def stop(message: str) -> int:
    """Let the session end, and tell the developer why the plan is not finished."""
    print(json.dumps({"systemMessage": message}))
    return 0


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        event = {}
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
    active_file = root / "docs/plans/.active"
    name = active_file.read_text().strip() if active_file.is_file() else ""
    if not name:
        return 0
    plan = root / "docs/plans" / name
    learnings = plan / "learnings.md"
    if learnings.is_file() and learnings.read_text().lstrip().startswith("PAUSED:"):
        return 0

    result = subprocess.run(
        [sys.executable, str(root / "tools/gate.py"), str(plan), "--stage", "final", "--quiet"],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        return 0

    failures = result.stdout.strip()
    if any(line.startswith(("FAIL G1", "FAIL G2", "FAIL G3")) for line in failures.splitlines()):
        return stop(f"Plan '{name}' needs the developer (approval or plan review):\n{failures}")

    state_file = Path(tempfile.gettempdir()) / f"flow-plan-guard-{event.get('session_id', 'default')}.json"
    state = json.loads(state_file.read_text()) if state_file.is_file() else {"nudges": 0, "last": ""}
    if state["nudges"] >= MAX_NUDGES:
        return stop(f"Plan '{name}': {MAX_NUDGES} continuations without finishing — over to the developer.\n{failures}")
    if state["nudges"] and failures == state["last"]:
        return stop(f"Plan '{name}': no progress since the last continuation — over to the developer.\n{failures}")
    state_file.write_text(json.dumps({"nudges": state["nudges"] + 1, "last": failures}))

    reason = (
        f"Plan '{name}' is not finished:\n{failures}\n"
        "Continue with the next open task as flow-lead. If you are blocked on a developer decision, "
        "write 'PAUSED: <reason>' as the first line of learnings.md and explain."
    )
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

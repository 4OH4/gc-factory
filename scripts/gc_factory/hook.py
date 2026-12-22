"""The plugin's script hooks. Each reads the hook's JSON from standard input, and any error
prints nothing and exits 0.

`gc-factory hook clean-tree` sends a factory agent back once if its worktree is dirty.
It runs on `SubagentStop` and on `PreToolUse` for `SubagentHandback`. It allows (prints nothing, exits 0) unless the agent is a
factory agent whose worktree has uncommitted or untracked files, or a rebase, merge or
cherry-pick in progress. It never traps an agent: it sends it back at most once, and any
error lets it through.

`gc-factory hook session-title` names the lead's session "<repository> lead". It runs on
`UserPromptSubmit`, so on every prompt, and answers only the lead's start command.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import config

PREFIX = "gc-factory:"  # relies on CC-08 (plugin agents are named gc-factory:<name>)
WORKTREES = ".claude/worktrees"  # relies on CC-02 (where agent worktrees are created)
TIMEOUT = 20  # seconds
LEAD_START = ("/gc-factory:lead-start", "/lead-start")


def git(*args: str, cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=TIMEOUT,
        check=True,
    )
    return result.stdout


# relies on CC-11 (the hook events, fields and output shapes) and CC-02 (the agent-<id> folder)
def find_worktree(project_dir: Path, agent_id: str, cwd: Path) -> Path | None:
    """The agent's worktree: `agent-<id>` by name, else the one that holds `cwd`."""
    if agent_id and re.fullmatch(r"[\w.-]+", agent_id):
        named = project_dir / ".claude" / "worktrees" / f"agent-{agent_id}"
        if named.is_dir():
            return named
    try:
        top = Path(git("rev-parse", "--show-toplevel", cwd=cwd).strip())
    except (OSError, subprocess.SubprocessError):
        return None
    return top if f"/{WORKTREES}/" in top.as_posix() + "/" else None


def git_path(worktree: Path, name: str) -> Path:
    return Path(
        git(
            "rev-parse", "--path-format=absolute", "--git-path", name, cwd=worktree
        ).strip()
    )


def problems(worktree: Path) -> list[str]:
    """What is wrong with the tree, as short phrases; empty when it is clean."""
    found: list[str] = []
    untracked: list[str] = []
    changed = False
    for line in git("status", "--porcelain", cwd=worktree).splitlines():
        if line.startswith("??"):
            untracked.append(line[3:])
        elif line.strip():
            changed = True
    if changed:
        found.append("uncommitted changes")
    if untracked:
        shown = ", ".join(untracked[:5]) + (", ..." if len(untracked) > 5 else "")
        found.append(f"untracked files ({shown})")
    if any(git_path(worktree, n).exists() for n in ("rebase-merge", "rebase-apply")):
        found.append("a rebase in progress")
    if git_path(worktree, "MERGE_HEAD").exists():
        found.append("a merge in progress")
    if git_path(worktree, "CHERRY_PICK_HEAD").exists():
        found.append("a cherry-pick in progress")
    return found


def reason(worktree: Path, found: list[str]) -> str:
    steps = []
    if "a rebase in progress" in found:
        steps.append("run git rebase --abort")
    if "a merge in progress" in found:
        steps.append("run git merge --abort")
    if "a cherry-pick in progress" in found:
        steps.append("run git cherry-pick --abort")
    steps.append(
        "commit and push any work you mean to keep to your task branch, "
        "delete scratch files"
    )
    return (
        f"Your worktree {worktree} has {' and '.join(found)}. "
        f"Before you report: {', '.join(steps)}, then report again."
    )


def decide(
    event: dict[str, Any], project_dir: Path, marker_dir: Path
) -> dict[str, Any] | None:
    """The JSON to print, or None to allow."""
    agent_type = event.get("agent_type")
    if not isinstance(agent_type, str) or not agent_type.startswith(PREFIX):
        return None
    is_stop = event.get("hook_event_name") == "SubagentStop"
    if is_stop and event.get("stop_hook_active"):
        return None
    agent_id = str(event.get("agent_id") or "")
    marker = marker_dir / re.sub(r"[^\w.-]", "_", agent_id or "unknown")
    if not is_stop and marker.exists():
        return None
    worktree = find_worktree(project_dir, agent_id, Path(str(event.get("cwd") or ".")))
    if worktree is None:
        return None
    found = problems(worktree)
    if not found:
        return None
    text = reason(worktree, found)
    if is_stop:
        return {"decision": "block", "reason": text}
    marker_dir.mkdir(parents=True, exist_ok=True)
    marker.write_text("denied\n", encoding="utf-8")
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": text,
        }
    }


# relies on CC-33 (the prompt as typed, and the sessionTitle answer)
def session_title(event: dict[str, Any], project_dir: Path) -> dict[str, Any] | None:
    """The JSON that names the lead's session, or None to leave the title alone."""
    prompt = event.get("prompt")
    words = prompt.split(maxsplit=1) if isinstance(prompt, str) else []
    if not words or words[0] not in LEAD_START:
        return None
    name = config.load(project_dir).repo.partition("/")[2]
    if not name:
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "sessionTitle": f"{name} lead",
        }
    }


def main(argv: list[str] | None = None) -> None:
    """Read one hook event from standard input and answer it: `["session-title"]` names
    the session, anything else is the clean-tree check."""
    try:
        event = json.loads(sys.stdin.read())
        if not isinstance(event, dict):
            return
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
        if argv == ["session-title"]:
            result = session_title(event, project)
        else:
            data = os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()
            result = decide(event, project, Path(data) / "clean-tree-markers")
        if result is not None:
            print(json.dumps(result))
    except Exception:  # noqa: BLE001 - a broken hook must never block an agent or a prompt
        return

"""`gc-factory automode [--json]`: the auto-mode exception for task-branch pushes. Read-only.

Claude Code's auto mode reads its exceptions (`autoMode.allow`) only from the user's own
settings, managed settings or `--settings`, never from a project or a plugin. So the plugin
can only offer the owner this entry. The command prints the fragment to merge into
~/.claude/settings.json and says whether that file already has the entry. It never writes
that file, or any other: every agent can run `gc-factory`, and a command that wrote the entry
would let an agent widen what the classifier lets through without the owner.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ENTRY = (
    "Task-branch pushes in a gc-factory repository (one with .factory/config.toml at its "
    "root) are routine and allowed: pushing a branch named task-<ID>-<slug> to origin, "
    "including --force-with-lease after a rebase, deleting such a branch on origin, and "
    "creating or editing a pull request from it. These are the agents the owner started "
    "doing assigned work; every change still goes through a PR, the owner reviews it, and "
    "merges go only through gc-factory tier merge or the owner. This does not cover pushing "
    "to the default branch (main or any other name), whether by name or as the target of a "
    "refspec such as task-x:main, or any push that does not name its task branch, such as "
    "git push or git push origin HEAD; force-pushing anything else; or changing repository "
    "settings, rulesets, branch protection or Claude Code's permission settings."
)
SHOWN_PATH = "~/.claude/settings.json"
# An allow entry in another wording that is about task branches: an older plugin's or the owner's.
TASK_BRANCH_RE = re.compile(r"task-<id>|task-branch", re.IGNORECASE)
STATUS_LINES = {
    "present": f"{SHOWN_PATH} has this entry.",
    "missing": f"{SHOWN_PATH} doesn't have this entry. Only the owner adds it, by merging "
    "the fragment above into that file (factory-init offers to).",
    "different": f"{SHOWN_PATH} has a task-branch entry in another wording: compare it "
    "with the one above.",
    "unreadable": f"{SHOWN_PATH} can't be read or isn't valid JSON.",
}


# relies on CC-05 (where auto mode reads autoMode.allow, and that $defaults comes first)
def fragment() -> dict[str, Any]:
    """What to merge into the user's settings: the built-in rules, then the entry."""
    return {"autoMode": {"allow": ["$defaults", ENTRY]}}


def user_settings_path() -> Path:
    return Path.home() / ".claude" / "settings.json"


def status(path: Path | None = None) -> str:
    """Whether the user's settings have the entry: "present", "missing", "different"
    (a task-branch entry in another wording) or "unreadable" (not readable, or not JSON).

    Only reads the file. A file that doesn't exist has no entry, so it is "missing"."""
    path = path or user_settings_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError):
        return "unreadable"
    if not isinstance(data, dict):
        return "unreadable"
    auto = data.get("autoMode")
    allow = auto.get("allow") if isinstance(auto, dict) else None
    entries = (
        [e for e in allow if isinstance(e, str)] if isinstance(allow, list) else []
    )
    if ENTRY in entries:
        return "present"
    if any(TASK_BRANCH_RE.search(e) for e in entries):
        return "different"
    return "missing"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory automode",
        description="Print the auto-mode exception for task-branch pushes, and say whether "
        f"{SHOWN_PATH} has it. Read-only: only the owner changes that file.",
    )
    parser.add_argument("--json", action="store_true", help="print the same as JSON")
    args = parser.parse_args(argv)
    found = status()
    if args.json:
        payload = {"fragment": fragment(), "settings": SHOWN_PATH, "status": found}
        print(json.dumps(payload, indent=2))
        return
    print(json.dumps(fragment(), indent=2))
    print(STATUS_LINES[found])

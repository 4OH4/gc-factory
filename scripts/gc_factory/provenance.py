"""Whether the running `gc-factory` code sits in a git checkout of the project it acts on.

`tier merge`, `deliver` and the merge check's status post refuse to run from one (decision
record 0059): this repo's control code reaches the factory only through a release the owner
merges, which holds only while nothing merges or posts with code from a checkout. Dry runs,
read-only commands and the tests still run a checkout's code. The installed plugin sits
outside any git work tree, so it never matches. Not a security boundary: it stops the routine
route, a lead or delivery manager reaching for `bin/gc-factory` when the installed copy lags.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# The folder of the running code; tests replace it.
# relies on CC-15 (Claude Code installs a plugin outside any git work tree)
CODE_DIR = Path(__file__).resolve().parent
GIT_TIMEOUT = 30
# Variables that would make git find a repository other than the folder's own.
GIT_LOCATION_VARS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_CEILING_DIRECTORIES",
    "GIT_DISCOVERY_ACROSS_FILESYSTEM",
)
GITHUB_URL_RE = re.compile(
    r"^(?:(?:https?|ssh|git)://(?:[^@/]+@)?github\.com(?::\d+)?/|[^@/:]+@github\.com:)"
    r"(?P<path>.+)$",
    re.IGNORECASE,
)


def _git(folder: Path, *args: str) -> str | None:
    """Git's output in `folder`, or None when git fails or can't run."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}
    try:
        result = subprocess.run(
            ["git", "-C", str(folder), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT,
            check=False,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _common_dir(folder: Path) -> Path | None:
    found = _git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(found).resolve() if found else None


def names_repo(url: str, repo: str) -> bool:
    """True if a remote URL names GitHub's `owner/name`, in any case, with or without
    `.git` and a trailing slash."""
    match = GITHUB_URL_RE.match(url.strip().rstrip("/"))
    if not match or not repo:
        return False
    path = match.group("path").removesuffix(".git").rstrip("/")
    return path.lower() == repo.strip().lower()


def checkout_of_project(code_dir: Path, repo: str, cwd: Path) -> Path | None:
    """The top folder of the git checkout holding `code_dir` when that checkout is the
    project's: it shares its git folder with the current directory's checkout (a worktree
    or the main checkout), or one of its remotes names `repo` (a separate clone). A git
    command that fails counts as no."""
    found = _git(code_dir, "rev-parse", "--show-toplevel")
    if not found:
        return None
    top = Path(found)
    common = _common_dir(top)
    if common is not None and common == _common_dir(cwd):
        return top
    remotes = _git(top, "remote", "-v") or ""
    for line in remotes.splitlines():
        fields = line.split()
        if len(fields) >= 2 and names_repo(fields[1], repo):
            return top
    return None


def refuse_from_checkout(
    action: str, repo: str, code_dir: Path | None = None, cwd: Path | None = None
) -> None:
    """Return if the running code is not in a checkout of `repo`; else print why `action`
    is refused and exit 2."""
    if cwd is None:
        try:
            cwd = Path.cwd()
        except OSError:  # the current folder was removed: only the remotes can tell
            cwd = Path("/")
    top = checkout_of_project(code_dir or CODE_DIR, repo, cwd)
    if top is None:
        return
    print(
        f"gc-factory: not {action}: this gc-factory runs from {top}, a checkout of {repo}. "
        "Merges and status posts run only from the installed plugin (decision record "
        "0059); 'type -a gc-factory' shows which copy comes first on the PATH."
    )
    sys.stdout.flush()
    sys.exit(2)

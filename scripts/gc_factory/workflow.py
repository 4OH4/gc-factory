"""`gc-factory workflow path|release|step`: what the batch workflow's agents run.

A script run by the Workflow tool has no shell, so every check on a worktree is a command
an agent runs. `release` is a build agent's last step: report whether its tree is clean and
pushed, save anything left as a commit, and detach the worktree from its branch so the next
agent can check the branch out. `step` is the mechanical agent's call between stages: a usage
reading, settling worktrees, freeing a branch a dead agent still holds, and delivery of a PR
that the queue says is ready for it. Each prints one JSON object.

These commands touch only a registered worktree under the main checkout's
`.claude/worktrees/`. `settle` and `free` run from outside, after the agent, and leave any
locked worktree alone, since a lock may mean its agent is still running. `release` runs
inside the agent, so it accepts the lock Claude Code holds on the worktree for that agent
(`own_agent_lock`) and refuses any other. They never use `--force` and never change a file
in a worktree: a dirty tree is saved (as a commit under `refs/gc-factory/leftover/`) and
detached, never cleaned.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import config as config_mod
from . import deliver, lead, provenance, tier, usage

TIMEOUT = 120  # seconds
WORKTREES = lead.WORKTREES
LEFTOVER = lead.LEFTOVER
# How the reason starts for the lock Claude Code holds on an agent's worktree (CC-19).
AGENT_LOCK = "claude agent"
READY_STAGES = ("ready-for-delivery-review", "ready-to-merge")
WORKFLOWS = Path(__file__).resolve().parent.parent / "workflows"


def git(
    *args: str,
    cwd: Path,
    env: dict[str, str] | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        sys.exit(f"timed out after {TIMEOUT}s: git {' '.join(args)}")
    if check and result.returncode != 0:
        sys.exit(f"failed: git {' '.join(args)}\n{result.stderr.strip()}")
    return result


class Refused(Exception):
    """The path is not one these commands may touch."""


def root_of(cwd: Path) -> Path:
    """The main checkout: the first entry of `git worktree list`."""
    listing = git("worktree", "list", "--porcelain", cwd=cwd).stdout
    return Path(listing.splitlines()[0].removeprefix("worktree "))


def registered(root: Path) -> list[dict[str, str]]:
    """Each worktree of the repository as its `git worktree list --porcelain` fields."""
    blocks = git("worktree", "list", "--porcelain", cwd=root).stdout.split("\n\n")
    entries = []
    for block in blocks:
        fields = {}
        for line in block.splitlines():
            key, _, value = line.partition(" ")
            fields[key] = value
        if "worktree" in fields:
            entries.append(fields)
    return entries


def locate(path: Path, root: Path) -> dict[str, str] | None:
    """The registered entry for `path`, which must be under the main checkout's
    `.claude/worktrees/`. None if that folder holds no registered worktree there; raises
    `Refused` for any other path (including the main checkout)."""
    resolved = path.resolve()
    folder = (root / WORKTREES).resolve()
    if resolved == root.resolve() or not resolved.is_relative_to(folder):
        raise Refused(f"{path} is not a worktree under {root / WORKTREES}")
    if resolved == folder:
        raise Refused(f"{path} is the worktrees folder itself")
    for entry in registered(root):
        if Path(entry["worktree"]).resolve() == resolved:
            return entry
    return None


def inspect(path: Path) -> dict[str, Any]:
    """The tree's state: branch, head, files left, and commits missing from every remote."""
    status = git(
        "status", "--porcelain", "-z", "--untracked-files=all", cwd=path
    ).stdout
    files: list[str] = []
    entries = iter(status.split("\0"))
    for entry in entries:
        if not entry:
            continue
        files.append(entry[3:])
        if entry[0] in "RC":
            next(entries, None)  # a rename's old name
    unpushed = git("rev-list", "HEAD", "--not", "--remotes", cwd=path).stdout.split()
    branch = git("symbolic-ref", "-q", "--short", "HEAD", cwd=path, check=False)
    return {
        "clean": not files and not unpushed,
        "branch": branch.stdout.strip() or None,
        "head": git("rev-parse", "HEAD", cwd=path).stdout.strip(),
        "files": files,
        "unpushed": [sha[:7] for sha in unpushed],
    }


def save_leftover(path: Path) -> str:
    """Commit the worktree's files as they are, on `HEAD`, through a temporary index (the
    worktree's own index and files are not touched), and point a ref at it."""
    with tempfile.TemporaryDirectory() as folder:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(folder) / "index")}
        git("read-tree", "HEAD", cwd=path, env=env)
        git("add", "-A", cwd=path, env=env)
        tree = git("write-tree", cwd=path, env=env).stdout.strip()
        message = f"leftover from {path.name}"
        commit = git(
            "commit-tree", tree, "-p", "HEAD", "-m", message, cwd=path, env=env
        ).stdout.strip()
    # relies on CC-19 (the worktree's folder name is the run's and agent's)
    git("update-ref", f"{LEFTOVER}/{path.name}", commit, cwd=path)
    return commit


def own_agent_lock(reason: str, folder: str) -> bool:
    """Whether a lock's reason is the one Claude Code sets on the worktree `folder` while
    that worktree's own agent runs: `claude agent <folder>`, then nothing or a space."""
    # relies on CC-19 (the lock's reason is `claude agent <folder name> (pid <n> start <n>)`)
    stripped = reason.strip()
    own = f"{AGENT_LOCK} {folder}"
    return stripped == own or stripped.startswith(f"{own} ")


def release(path: Path) -> dict[str, Any]:
    """Save what is left in the worktree at `path` (if any) and detach it from its branch.
    Raises `Refused` for the main checkout, a path outside `.claude/worktrees/` or a
    worktree locked for any reason but its own agent (`own_agent_lock`). A clean release
    also deletes the worktree's own earlier leftover ref, whose work has since been
    committed, and detaches with the reflog message `lead.RELEASED_REFLOG <branch>`."""
    top = Path(git("rev-parse", "--show-toplevel", cwd=path).stdout.strip())
    entry = locate(top, root_of(top))
    if entry is None:
        raise Refused(f"{top} is not a registered worktree")
    if "locked" in entry and not own_agent_lock(entry["locked"], top.name):
        raise Refused(f"{top} is locked")
    state = inspect(top)
    leftover = None if state["clean"] else save_leftover(top)
    if state["clean"]:
        # an earlier, unclean release saved one; its work has since been committed
        ref = f"{LEFTOVER}/{top.name}"
        if (
            git(
                "rev-parse", "--verify", "--quiet", ref, cwd=top, check=False
            ).returncode
            == 0
        ):
            git("update-ref", "-d", ref, cwd=top)
    env = None
    if state["clean"] and state["branch"]:
        # marks the worktree as a copy of pushed work, for `lead.pushed_copy`
        message = f"{lead.RELEASED_REFLOG} {state['branch']}"
        env = {**os.environ, "GIT_REFLOG_ACTION": message}
    git("switch", "--detach", cwd=top, env=env)
    return {"worktree": str(top), "leftover": leftover, **state}


def settle(path: Path, root: Path) -> dict[str, Any]:
    """Remove the worktree if it is clean, else save it and detach it (never `--force`).
    A worktree with no files that holds only a copy of a pushed branch (`lead.pushed_copy`)
    counts as clean."""
    entry: dict[str, Any] = {
        "worktree": str(path),
        "state": "refused",
        "branch": None,
        "files": [],
        "unpushed": [],
        "leftover": None,
    }
    try:
        found = locate(path, root)
    except Refused as err:
        return {**entry, "note": str(err)}
    if found is None:
        return {**entry, "state": "missing"}
    if "locked" in found:
        return {**entry, "state": "locked"}
    work = Path(found["worktree"])
    try:
        state = inspect(work)
    except SystemExit as err:
        return {**entry, "state": "left", "note": str(err)}
    entry.update(
        branch=state["branch"], files=state["files"], unpushed=state["unpushed"]
    )
    # A copy of a pushed branch loses nothing, even once a rework has rebased the branch
    # so that no remote branch holds the copied commit.
    clean = state["clean"] or (
        not state["files"] and lead.pushed_copy(work) is not None
    )
    try:
        if clean:
            removed = git("worktree", "remove", str(work), cwd=root, check=False)
            if removed.returncode == 0:
                entry["state"] = "removed"
                try:
                    branch_error = drop_placeholder(work.name, root)
                except SystemExit as err:  # a timed-out check reports, never hides, it
                    branch_error = str(err)
                if branch_error:
                    entry["branch_error"] = branch_error
                return entry
            entry["note"] = removed.stderr.strip()
        else:
            entry["leftover"] = save_leftover(work)
        if lead.rebase_branch(work)[0]:
            # the leftover is saved; ending the rebase frees the branch (files stay as they are)
            git("rebase", "--quit", cwd=work)
        git("switch", "--detach", cwd=work)
    except (
        SystemExit
    ) as err:  # a failed git step (for example mid-rebase) never stops delivery
        entry["note"] = f"{entry.get('note', '')} {err}".strip()
    entry["state"] = "left"
    return entry


def drop_placeholder(name: str, root: Path) -> str:
    """Delete the branch the Workflow tool started the worktree on, if that can lose
    nothing. Returns git's error if the deletion failed, else an empty string."""
    branch = (
        f"worktree-{name}"  # relies on CC-19 (the branch is `worktree-<folder name>`)
    )
    default = config_mod.load(root).default_branch
    if lead.is_merged(branch, root, set(), default):
        result = git("branch", "-D", branch, cwd=root, check=False)
        if result.returncode != 0:
            return result.stderr.strip() or f"could not delete {branch}"
    return ""


def free(branch: str, root: Path) -> list[dict[str, Any]]:
    """Settle every worktree under `.claude/worktrees/` that has `branch` checked out."""
    folder = (root / WORKTREES).resolve()
    held = [
        Path(e["worktree"])
        for e in registered(root)
        if Path(e["worktree"]).resolve().is_relative_to(folder)
        and Path(e["worktree"]).exists()
        and (
            e.get("branch") == f"refs/heads/{branch}"
            # git lists a worktree stopped mid-rebase as detached
            or (
                "detached" in e and lead.rebase_branch(Path(e["worktree"]))[1] == branch
            )
        )
    ]
    return [settle(path, root) for path in held]


def usage_reading() -> dict[str, Any]:
    """The reading `gc-factory usage` prints, as fields. Fails open, as `usage` does."""
    limits, _ = usage.gate_limits()
    usage.apply_limits(limits)
    lines = usage.read_limits()
    parallel = usage.UNREADABLE_PARALLEL
    for line in lines:
        if line.startswith("parallel:"):
            parallel = int(line.removeprefix("parallel:").strip())
    pause = next((ln for ln in lines if ln.startswith("pause:")), None)
    return {
        "pause": pause is not None,
        "parallel": parallel,
        "unavailable": any(ln.startswith("usage unavailable") for ln in lines),
        "line": pause or (lines[0] if lines else ""),
    }


@contextlib.contextmanager
def silenced() -> Iterator[None]:
    """Send file descriptors 1 and 2 to a temporary file, so that child processes (the
    lint and test commands) cannot write to the JSON this command prints."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved = [os.dup(1), os.dup(2)]
    with tempfile.TemporaryFile() as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            os.dup2(saved[0], 1)
            os.dup2(saved[1], 2)
            os.close(saved[0])
            os.close(saved[1])


def deliver_when_ready(number: int, mark_ready: bool) -> dict[str, Any]:
    """Run `gc-factory deliver` only when the queue puts the PR at a stage ready for it."""
    result: dict[str, Any] = {
        "ran": False,
        "stage": "unknown",
        "outcome": None,
        "lastLine": "",
        "confirmLater": [],
    }
    try:
        records = tier.records_for([tier.fetch_pr(number)])
    except SystemExit as err:
        return {**result, "lastLine": f"could not read PR #{number}: {err}"}
    stage = next((r["stage"] for r in records if r.get("pr") == number), "unknown")
    result["stage"] = stage
    if stage not in READY_STAGES:
        result["lastLine"] = f"PR #{number} is at {stage}, not ready for delivery"
        return result
    refusal = io.StringIO()
    try:  # as `gc-factory deliver` does, before it labels or posts anything
        with contextlib.redirect_stdout(refusal):
            provenance.refuse_from_checkout(f"merging PR #{number}", tier.cfg().repo)
    except SystemExit:
        return {**result, "outcome": "stopped", "lastLine": refusal.getvalue().strip()}
    lines: list[str] = []
    try:
        with silenced():
            code = deliver.deliver(number, mark_ready=mark_ready, out=lines.append)
    except SystemExit as err:
        code = 1
        lines.append(f"stopped: {err}")
    prefix = "confirm later:"
    confirm = [ln[len(prefix) :].strip() for ln in lines if ln.startswith(prefix)]
    shown = [ln for ln in lines if not ln.startswith(prefix)]
    last = shown[-1] if shown else ""
    outcome = "stopped"
    if code == 0 and last.startswith("merged PR"):
        outcome = "merged"
    elif code == 0 and last.startswith("ready for the owner"):
        outcome = "ready"
    return {
        **result,
        "ran": True,
        "outcome": outcome,
        "lastLine": last or f"exit {code}",
        "confirmLater": confirm,
    }


def path(name: str) -> Path:
    """The workflow script `scripts/workflows/<name>.js`; SystemExit(2) if there is none."""
    script = WORKFLOWS / f"{name}.js"
    if not script.is_file():
        sys.exit(2)
    return script


def emit(value: dict[str, Any]) -> None:
    print(json.dumps(value))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gc-factory workflow", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_path = sub.add_parser("path", help="print where a workflow script is")
    p_path.add_argument("name")
    sub.add_parser("release", help="save what is left in this worktree and detach it")
    p_step = sub.add_parser("step", help="usage, settle, free and deliver")
    p_step.add_argument("--usage", action="store_true")
    p_step.add_argument("--settle", action="append", default=[], metavar="PATH")
    p_step.add_argument("--free", action="append", default=[], metavar="BRANCH")
    p_step.add_argument("--deliver", type=int, metavar="PR")
    p_step.add_argument("--mark-ready", action="store_true")
    try:
        args = parser.parse_args(argv)  # a usage error exits 2
    except SystemExit as err:
        sys.exit(2 if err.code else 0)
    if args.command == "path":
        print(path(args.name))
        sys.exit(0)
    if args.command == "release":
        try:
            emit(release(Path.cwd()))
        except Refused as err:
            print(f"refused: {err}", file=sys.stderr)
            sys.exit(2)
        sys.exit(0)
    if not (args.usage or args.settle or args.free or args.deliver is not None):
        parser.error("give at least one of --usage, --settle, --free, --deliver")
    if args.mark_ready and args.deliver is None:
        parser.error("--mark-ready needs --deliver")
    root = lead.main_checkout() if args.settle or args.free else Path.cwd()
    reading = usage_reading() if args.usage else None
    settled = [settle(Path(p), root) for p in args.settle]
    for branch in args.free:
        settled += free(branch, root)
    delivery = None
    if args.deliver is not None:
        delivery = deliver_when_ready(args.deliver, args.mark_ready)
    emit({"usage": reading, "settled": settled, "deliver": delivery})
    sys.exit(0)

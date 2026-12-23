"""Standard start-up and tidy-up for a lead development session.

  gc-factory lead start     # before starting work
  gc-factory lead finish    # before ending the session
  gc-factory lead sync      # after a merge: fast-forward the main checkout, nothing else

Both commands are safe to re-run. They run from any worktree, but always act on
the main checkout:

* bring the main checkout up to date with the default branch (fast-forward only);
* run [lead] setup_command, if set, as the default branch's .factory/config.toml names
  it (never the working copy's), and warn if the shared pre-commit hook points into an
  agent worktree (it then breaks every commit once that worktree is removed);
* remove agent worktrees under .claude/worktrees/ whose committed work is merged,
  discarding any uncommitted files left in them, and delete local branches that are
  merged or whose PR was merged;
* also remove clean worktrees and local branches whose commit GitHub holds for a PR
  closed without merging (`closed_work`), naming the PR and the commit;
* read the board, which works out each task's status from GitHub;
* print a status summary: open PRs, Ready tasks, and worktrees kept back;
* `start` only: run the doctor's offline checks and print `setup: <check>: <detail>` for
  each that fails (nothing when none does), so a broken setup is seen before any agent;
* `start` only: print a `method:` line, with the `gc-factory steps` topic to run, when the
  project's method is older than the plugin's. It never upgrades anything itself.

Unmerged committed work that no closed PR holds is never deleted, nor is anything with an
operation in progress or a lock; it is listed instead. So is the worktree the command is
run from, even when its work has merged.
`finish` also warns about anything left that would surprise the next session.

Requirements: Python 3.11+ (standard library only), git, gh.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from . import config as config_mod
from . import doctor, gh, nightly

TIMEOUT = 180  # seconds; network calls must never hang a session
# Where `gc-factory workflow` saves what a workflow agent left in a worktree.
LEFTOVER = "refs/gc-factory/leftover"
# relies on CC-19 (a workflow agent's worktree is `.claude/worktrees/wf_<run id>-<n>`)
WORKTREES = Path(".claude") / "worktrees"
# The reflog message `gc-factory workflow release` writes, followed by the branch, when it
# detaches a worktree with nothing unpushed; `pushed_copy` reads it.
RELEASED_REFLOG = "gc-factory release: pushed"
# A HEAD reflog message that leaves the worktree holding a copy of a pushed branch: git's
# own for checking out `origin/<branch>`, or the one `release` writes.
COPIED = re.compile(
    rf"checkout: moving from .+ to origin/(\S+)|{re.escape(RELEASED_REFLOG)} (\S+)"
)
CLI = Path(__file__).resolve().parent.parent / "gc_factory_cli.py"


def run(
    *args: str, cwd: Path | None = None, check: bool = True
) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            list(args),
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        sys.exit(f"timed out after {TIMEOUT}s: {' '.join(args)}")
    if check and result.returncode != 0:
        sys.exit(f"failed: {' '.join(args)}\n{result.stderr.strip()}")
    return result


def out(*args: str, cwd: Path | None = None) -> str:
    return run(*args, cwd=cwd).stdout.strip()


def step(message: str) -> None:
    print(f"\n== {message}")


def main_checkout() -> Path:
    """The first entry of `git worktree list` is always the main working tree."""
    first = out("git", "worktree", "list", "--porcelain").splitlines()[0]
    return Path(first.removeprefix("worktree "))


def behind_suffix(root: Path, default: str) -> str:
    """A suffix such as " (3 commits behind origin/main)" when HEAD is behind, else none."""
    probe = run(
        "git", "rev-list", "--count", f"HEAD..origin/{default}", cwd=root, check=False
    )
    try:
        count = int(probe.stdout.strip())
    except ValueError:
        return ""
    if count <= 0:
        return ""
    noun = "commit" if count == 1 else "commits"
    return f" ({count} {noun} behind origin/{default})"


def update_main(root: Path, default: str) -> list[str]:
    """Fetch, then fast-forward the main checkout's default branch; warn if it can't."""
    warnings: list[str] = []
    run("git", "fetch", "--prune", "origin", cwd=root)
    branch = out("git", "branch", "--show-current", cwd=root)
    dirty = out("git", "status", "--porcelain", "--untracked-files=no", cwd=root)
    if branch != default:
        warnings.append(
            f"main checkout is on '{branch}', not {default}; left as is"
            + behind_suffix(root, default)
        )
    elif dirty:
        warnings.append(
            "main checkout has uncommitted changes; not updated"
            + behind_suffix(root, default)
        )
    else:
        merge = run(
            "git", "merge", "--ff-only", f"origin/{default}", cwd=root, check=False
        )
        if merge.returncode == 0:
            print(f"{default} at {out('git', 'log', '--oneline', '-1', cwd=root)}")
        else:
            # Exit 1: HEAD has commits origin lacks. Any other status: git can't say, so
            # git's own reason is the more useful thing to show.
            ahead = run(
                "git",
                "merge-base",
                "--is-ancestor",
                "HEAD",
                f"origin/{default}",
                cwd=root,
                check=False,
            )
            if ahead.returncode == 1:
                why = f"has commits not on origin/{default}"
            else:
                reason = next(
                    (ln.strip() for ln in merge.stderr.splitlines() if ln.strip()),
                    "git merge --ff-only failed",
                )
                why = f"couldn't fast-forward: {reason}"
            warnings.append(
                f"main checkout's {default} {why}; not updated"
                + behind_suffix(root, default)
            )
    return warnings


def sync() -> None:
    """Fast-forward the main checkout and nothing else: no setup, tidy, board or API call."""
    root = main_checkout()
    config = config_mod.load(root)
    # Config warnings are left to `start` and `finish`: they say nothing about the sync.
    for text in update_main(root, config.default_branch):
        print(f"warning: {text}")


def default_branch_setup_command(root: Path) -> tuple[str, list[str]]:
    """[lead] setup_command as the default branch's config sets it ("" for none), and
    warnings.

    The command runs without a permission prompt, so it is read as the merge gate reads
    its rules (`config.load_for_gate`), never from the main checkout's working copy, which
    can hold uncommitted edits, unpushed commits or another branch. If the default branch
    can't be read, or has no config yet, nothing runs. The working copy is read here, after
    `update_main`, so a checkout that has just been fast-forwarded isn't reported as
    differing.
    """
    try:
        gate = config_mod.load_for_gate(root)
        local = config_mod.load(root).get("lead", "setup_command")
    except (config_mod.ConfigError, SystemExit) as err:  # gh.run exits on a timeout
        reason = " ".join(str(err).split())
        return "", [
            f"setup command skipped: the default branch's config can't be read: {reason}"
        ]
    if not gate.source.startswith("origin/"):
        # Established positively, so any other source fails closed: load_for_gate fell
        # back to the working copy because the default branch has no config yet.
        skipped = (
            f"setup command skipped: the default branch has no {config_mod.CONFIG_PATH} "
            f"yet, and the working copy's ({local}) never runs"
        )
        return "", [skipped] if local else []
    command = gate.get("lead", "setup_command")
    if local == command:
        return command, []
    differs = (
        f"the working copy's [lead] setup_command ({local or 'none'}) differs from the "
        f"default branch's ({command or 'none'}): only the default branch's runs"
    )
    return command, [differs]


def ensure_env_and_hook(root: Path, setup_command: str) -> list[str]:
    """Run the project's setup command in the main checkout, and check the shared hook."""
    warnings: list[str] = []
    if setup_command:
        result = run(*shlex.split(setup_command), cwd=root, check=False)
        if result.returncode == 0:
            print(f"ran: {setup_command}")
        else:
            warnings.append(
                f"setup command failed: {setup_command}: {result.stderr.strip()[:200]}"
            )
    hook = root / ".git" / "hooks" / "pre-commit"
    if hook.exists() and ".claude/worktrees/" in hook.read_text(
        encoding="utf-8", errors="replace"
    ):
        warnings.append(
            "the shared pre-commit hook points into an agent worktree: reinstall it from "
            "the main checkout (worktrees must not run a setup that installs hooks)"
        )
    return warnings


class ClosedPR(NamedTuple):
    number: int
    branch: str
    head: str  # the commit


def pull_requests(repo: str, state: str) -> list[dict]:
    """Every pull request in `state`: all pages are read, so none is left out by age."""
    # relies on GH-07 (the REST pull request fields) and GH-08 (merged head branches stay,
    # and GitHub keeps a closed PR's commits)
    return gh.api(repo, f"pulls?state={state}&per_page=100", paginate=True)


def merged_pr_heads(repo: str) -> set[str]:
    return {
        pr["head"]["ref"] for pr in pull_requests(repo, "closed") if pr["merged_at"]
    }


def closed_prs(repo: str) -> list[ClosedPR]:
    """The PRs closed without merging from a branch of this repository, never a fork's,
    leaving out a branch that an open PR also has."""

    def ours(pr: dict) -> bool:
        source = pr["head"]["repo"]  # null once a fork is deleted
        return bool(source) and source["full_name"].lower() == repo.lower()

    # Closed first: a PR reopened between the two reads is then seen as open.
    closed = pull_requests(repo, "closed")
    still_open = {pr["head"]["ref"] for pr in pull_requests(repo, "open") if ours(pr)}
    return [
        ClosedPR(pr["number"], pr["head"]["ref"], pr["head"]["sha"])
        for pr in closed
        if not pr["merged_at"] and ours(pr) and pr["head"]["ref"] not in still_open
    ]


def anything_to_tidy(root: Path, default: str = "main") -> bool:
    """Whether there is a local branch besides `default`, or an agent worktree, so that
    the closed PRs are worth reading."""
    worktrees = out("git", "worktree", "list", "--porcelain", cwd=root)
    branches = out("git", "branch", "--format=%(refname:short)", cwd=root)
    return ".claude/worktrees/" in worktrees or any(
        branch != default for branch in branches.splitlines()
    )


def closed_work(
    commit: str,
    branch: str,
    root: Path,
    closed: Sequence[ClosedPR],
    default: str = "main",
) -> str:
    """Why removing a copy of `commit` loses nothing, naming the closed PR that holds it
    and the commit; "" when none can be shown to.

    The commit must be a closed PR's head, or an ancestor of it, and not be on the default
    branch: a new branch with no commits of its own is there, and may be about to be used.
    A head that isn't in this repository matches only itself. `branch` must be that PR's
    head branch; "" (a detached worktree) lets the commit alone decide.
    """

    def ancestor(of: str) -> int:
        """0 yes, 1 no, anything else: git can't say."""
        return run(
            "git", "merge-base", "--is-ancestor", commit, of, cwd=root, check=False
        ).returncode

    if not commit or not closed or ancestor(f"origin/{default}") != 1:
        return ""
    for pr in closed:
        if branch in ("", pr.branch) and (commit == pr.head or ancestor(pr.head) == 0):
            return f"PR #{pr.number} was closed unmerged; it was commit {commit}"
    return ""


def commit_of(ref: str, cwd: Path) -> str:
    """The commit `ref` names, or "" when git can't say."""
    probe = run("git", "rev-parse", "--verify", "--quiet", ref, cwd=cwd, check=False)
    return probe.stdout.strip() if probe.returncode == 0 else ""


def is_merged(
    branch: str, root: Path, merged_heads: set[str], default: str = "main"
) -> bool:
    """True only if deleting the branch can't lose work.

    The branch must be fully contained in the remote default branch, and either be the
    head of a merged PR or a placeholder branch created by the agent tooling
    (`worktree-agent-*`, or `worktree-wf_*` from a workflow). A brand-new branch with no commits is also contained in the
    default branch, so containment alone isn't enough: a worker may be about to use it.
    """
    probe = run(
        "git",
        "merge-base",
        "--is-ancestor",
        branch,
        f"origin/{default}",
        cwd=root,
        check=False,
    )
    if probe.returncode != 0:
        return False
    # relies on CC-19 (a workflow agent's branch is `worktree-wf_<run id>-<n>`)
    placeholder = branch.startswith(("worktree-agent-", "worktree-wf_"))
    return branch in merged_heads or placeholder


def rebase_branch(path: Path) -> tuple[bool, str]:
    """Whether a rebase is in progress in the worktree, and the branch it is rebasing."""
    for name in ("rebase-merge", "rebase-apply"):
        probe = run(
            "git",
            "rev-parse",
            "--path-format=absolute",
            "--git-path",
            name,
            cwd=path,
            check=False,
        )
        state = Path(probe.stdout.strip())
        if probe.returncode == 0 and state.is_dir():
            try:
                head = (state / "head-name").read_text(encoding="utf-8").strip()
            except OSError:
                return True, ""
            return True, head.removeprefix("refs/heads/")
    return False, ""


OPERATIONS = (("MERGE_HEAD", "merge"), ("CHERRY_PICK_HEAD", "cherry-pick"))
# Also keep a worktree that would otherwise be removed as closed work.
MORE_OPERATIONS = (("REVERT_HEAD", "revert"), ("BISECT_LOG", "bisect"))


def other_operation(path: Path, operations=OPERATIONS) -> str:
    """One of `operations` in progress in the worktree, as a phrase; "" for none.

    Fails closed: a probe git refuses counts as an operation in progress.
    """
    for name, phrase in operations:
        probe = run(
            "git",
            "rev-parse",
            "--path-format=absolute",
            "--git-path",
            name,
            cwd=path,
            check=False,
        )
        if probe.returncode != 0 or Path(probe.stdout.strip()).exists():
            return f"a {phrase} in progress"
    return ""


def head_is_on_default(path: Path, root: Path, default: str) -> bool:
    probe = run(
        "git",
        "merge-base",
        "--is-ancestor",
        "HEAD",
        f"origin/{default}",
        cwd=path,
        check=False,
    )
    return probe.returncode == 0


def pushed_copy(path: Path) -> str | None:
    """The branch the worktree at `path` holds a copy of, or None.

    A worktree holds only a copy of pushed work when HEAD has not moved since it checked
    out `origin/<branch>` (as a reviewer does) or since `release` detached it with nothing
    unpushed. Read from the worktree's HEAD reflog, newest first, while an entry's commit is
    the current HEAD; None if HEAD moved first, the reflog is empty, or git fails. Unlike a
    check that a branch holds the commit, this still holds once the branch is rebased.
    """
    try:
        head = run("git", "rev-parse", "HEAD", cwd=path, check=False)
        log = run(
            "git",
            "reflog",
            "show",
            "--format=%H%x00%gs",
            "HEAD",
            cwd=path,
            check=False,
        )
    except (SystemExit, OSError):  # a timeout, or no such folder
        return None
    if head.returncode != 0 or log.returncode != 0:
        return None
    current = head.stdout.strip()
    for line in log.stdout.splitlines():
        commit, _, message = line.partition("\0")
        if not current or commit != current:
            return None
        copied = COPIED.fullmatch(message)
        if copied:
            return copied.group(1) or copied.group(2)
    return None


def owner_command(root: Path, safe: list[Path]) -> str:
    """One command the owner can paste to remove these worktrees; "" for none.

    One `--force` per worktree (never two, which would also remove a locked one).
    The script only builds it; the settings refuse `--force` to agents.
    """
    if not safe:
        return ""
    names = " ".join(shlex.quote(p.name) for p in safe)
    main = shlex.quote(str(root))
    folder = shlex.quote(str(root / ".claude" / "worktrees")) + "/"
    count = len(safe)
    plural = "worktree" if count == 1 else "worktrees"
    return (
        f"Owner: to remove {count} merged {plural} that the tidy step could not "
        "remove (see Kept back), run:\n"
        f'  for w in {names}; do git -C {main} worktree remove --force {folder}"$w"; done'
    )


def tidy_worktrees(
    root: Path,
    merged_heads: set[str],
    default: str = "main",
    safe: list[Path] | None = None,
    closed: Sequence[ClosedPR] = (),
) -> list[str]:
    """Remove merged, unlocked worktrees with no operation in progress; report the rest.

    A worktree holding uncommitted or untracked files is removed with one `--force`, which
    discards them (an agent commits its work before it reports) but still refuses a
    locked worktree; a clean one is removed without it. A detached worktree is merged when
    its HEAD is on the remote default branch, or when it holds only a copy of a branch
    (`pushed_copy`) that is a merged PR's head. Worktrees whose removal fails are appended
    to `safe`, for `owner_command`.

    An unmerged worktree is also removed, never with `--force`, when it holds only a
    closed PR's work (`closed_work`) and has no uncommitted or untracked files.

    The worktree that holds the current folder is never removed: it is listed instead.
    """
    kept: list[str] = []
    blocks = out("git", "worktree", "list", "--porcelain", cwd=root).split("\n\n")
    for block in blocks:
        fields = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        path = Path(fields.get("worktree", ""))
        if ".claude/worktrees/" not in path.as_posix():
            continue
        branch = fields.get("branch", "").removeprefix("refs/heads/")
        if not path.exists():
            continue  # pruned below
        label = f"{path.name} ({branch or 'detached'})"
        status = run("git", "status", "--porcelain", cwd=path, check=False)
        # A worktree that can't be inspected is never removed.
        problems: list[str] = []
        inspected = status.returncode == 0
        dirty = inspected and bool(status.stdout.strip())
        if not inspected:
            problems.append(f"git status failed: {status.stderr.strip()}")
        elif dirty:
            problems.append("uncommitted changes")
        rebasing, rebased = rebase_branch(path) if inspected else (False, "")
        if rebasing:
            problems.append("a rebase in progress")
        operation = other_operation(path) if inspected else ""
        if operation:
            problems.append(operation)
        work = branch or rebased
        if work:
            merged = is_merged(work, root, merged_heads, default)
        else:
            # A copy of a pushed branch counts once its PR has merged, even if the branch
            # was rebased since, so that no branch holds the copied commit.
            merged = (
                inspected
                and not rebasing
                and (
                    head_is_on_default(path, root, default)
                    or pushed_copy(path) in merged_heads
                )
            )
        why = ""  # set for closed work that may be removed
        if (
            not merged
            and inspected
            and not (dirty or rebasing or operation)
            # Asked for by name: a `status.showUntrackedFiles=no` setting would hide them.
            and not run(
                "git", "status", "--porcelain", "--untracked-files=all", cwd=path
            ).stdout.strip()
        ):
            operation = other_operation(path, MORE_OPERATIONS)
            if operation:
                problems.append(operation)
            else:
                head = commit_of("HEAD", path)
                why = closed_work(head, branch, root, closed, default)
        if not merged and inspected:
            problems.append("not merged yet")
        # relies on CC-02 (Claude Code keeps an agent's worktree locked while its session lives)
        locked = "locked" in fields or "locked" in block.split()
        if locked:
            reason = fields.get("locked", "").strip()
            lock = "locked" + (f" ({reason})" if reason else "")
            kept.append(f"{label}: {', '.join([lock, *problems])}")
            continue
        if not inspected or not (merged or why) or rebasing or operation:
            kept.append(f"{label}: {', '.join(problems)}")
            continue
        # Removing it would delete the folder under the caller, and every later command
        # there would fail.
        if Path.cwd().resolve().is_relative_to(path.resolve()):
            kept.append(
                f"{label}: this command is running from this worktree; "
                "run it again from the main checkout to remove it"
            )
            continue
        # One --force at most, never two: git still refuses a worktree locked since
        # listing, and that refusal is reported (decision record 0068).
        force = ["--force"] if dirty else []
        result = run(
            "git", "worktree", "remove", *force, str(path), cwd=root, check=False
        )
        if result.returncode == 0:
            note = " (merged; its leftover files were discarded)" if dirty else ""
            print(f"removed worktree {path.name}{f' ({why})' if why else note}")
        else:
            kept.append(f"{label}: {', '.join([*problems, result.stderr.strip()])}")
            if safe is not None and merged:  # the owner's command forces
                safe.append(path)
    run("git", "worktree", "prune", cwd=root)
    return kept


def tidy_branches(
    root: Path,
    merged_heads: set[str],
    default: str = "main",
    closed: Sequence[ClosedPR] = (),
) -> list[str]:
    kept: list[str] = []
    in_use = {
        line.removeprefix("branch refs/heads/")
        for line in out("git", "worktree", "list", "--porcelain", cwd=root).splitlines()
        if line.startswith("branch ")
    }
    for branch in out(
        "git", "branch", "--format=%(refname:short)", cwd=root
    ).splitlines():
        if branch == default or branch in in_use:
            continue
        merged = is_merged(branch, root, merged_heads, default)
        why = ""
        if not merged:
            head = commit_of(f"refs/heads/{branch}", root)
            why = closed_work(head, branch, root, closed, default)
        if merged or why:
            result = run("git", "branch", "-D", branch, cwd=root, check=False)
            if result.returncode == 0:
                print(f"deleted branch {branch}{f' ({why})' if why else ''}")
            else:
                kept.append(f"branch {branch}: {result.stderr.strip()}")
        else:
            kept.append(f"branch {branch}: not merged")
    return kept


def leftover_merged(root: Path, ref: str, default: str) -> bool:
    """True when the leftover's parent is a task branch commit that has merged into
    `origin/<default>`: reachable from it, but not on its first-parent line (a parent on
    that line means the agent committed nothing, so the leftover may be the only copy)."""
    parent = run("git", "rev-parse", f"{ref}^", cwd=root, check=False)
    if parent.returncode != 0:
        return False
    sha = parent.stdout.strip()
    reachable = run(
        "git",
        "merge-base",
        "--is-ancestor",
        sha,
        f"origin/{default}",
        cwd=root,
        check=False,
    )
    line = run(
        "git", "rev-list", "--first-parent", f"origin/{default}", cwd=root, check=False
    )
    return (
        reachable.returncode == 0
        and line.returncode == 0
        and sha not in line.stdout.split()
    )


def tidy_leftover_refs(root: Path, default: str = "main") -> list[str]:
    """Delete each `refs/gc-factory/leftover/<name>` whose worktree folder is gone and
    whose commits are all on a remote branch, or whose parent (the task branch commit it
    was saved on) has merged into the default branch. Returns what was kept, with the
    reason and the commands to inspect and delete it."""
    kept: list[str] = []
    refs = out("git", "for-each-ref", "--format=%(refname)", LEFTOVER, cwd=root)
    for ref in refs.splitlines():
        name = ref.removeprefix(f"{LEFTOVER}/")
        if (root / WORKTREES / name).exists():
            continue
        unpushed = run(
            "git", "rev-list", ref, "--not", "--remotes", cwd=root, check=False
        )
        if (
            unpushed.returncode != 0 or unpushed.stdout.strip()
        ) and not leftover_merged(root, ref, default):
            kept.append(
                f"leftover ref {name}: holds commits no remote branch has, and it "
                f"can't be shown that its branch work has merged; inspect with `git show --stat {ref}`; delete with "
                f"`git update-ref -d {ref}` once nothing in it is needed"
            )
            continue
        sha = out("git", "rev-parse", ref, cwd=root)
        run("git", "update-ref", "-d", ref, cwd=root)
        print(
            f"deleted leftover ref {name} (its worktree is gone; it was commit {sha})"
        )
    return kept


# The exit code of the last failed `board show`, for `status_board(None)` to name.
board_exit_code = 0


def read_board(root: Path) -> list[str] | None:
    """The board listing for `status_board`; its warnings are printed.

    None when `gc-factory board show` exits non-zero, so a failure isn't read as an empty board.
    """
    global board_exit_code
    result = run(sys.executable, str(CLI), "board", "show", cwd=root, check=False)
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode != 0:
        board_exit_code = result.returncode
        return None
    return result.stdout.strip().splitlines()


def summary(repo: str, owner: str) -> None:
    """The owner's open PRs. Others' are counted, never shown: their text is untrusted."""
    prs = json.loads(
        out(
            "gh",
            "pr",
            "list",
            "--repo",
            repo,
            "--state",
            "open",
            "--json",
            "number,title,isDraft,headRefName,author",
        )
    )

    def authored(pr: dict) -> bool:
        return (
            bool(owner)
            and ((pr.get("author") or {}).get("login") or "").lower() == owner.lower()
        )

    mine = [pr for pr in prs if authored(pr)]
    print("Open PRs:" if mine else "Open PRs: none")
    for pr in mine:
        draft = " (draft)" if pr["isDraft"] else ""
        print(f"  #{pr['number']}{draft} {pr['title']}  [{pr['headRefName']}]")
    if len(prs) > len(mine):
        print(f"open PRs from other accounts, not shown: {len(prs) - len(mine)}")


def status_board(lines: list[str] | None) -> None:
    if lines is None:
        print(
            f"Board: couldn't be read (gc-factory board show exited {board_exit_code}); "
            "see the error above"
        )
        return
    shown, current = [], ""
    for line in lines:
        if not line.startswith(" "):
            current = line.rstrip(":")
        if current in ("Ready", "In progress", "Agent review", "Human review"):
            shown.append(line)
    print(
        "\n".join(shown) if shown else "Board: nothing Ready, In progress or in review"
    )


def watched_jobs(root: Path) -> list[str]:
    """One line per recorded long job: expected finish, last state and the watcher's state."""
    from . import watch

    lines: list[str] = []
    for path in sorted(watch.record_dir(root).glob("*.json")):
        if not watch.JOB_NAME.fullmatch(path.stem):
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            expected = watch.describe(watch.parse_time(record["expected"]))
        except (OSError, ValueError, KeyError, SystemExit):
            continue
        if watch.pid_alive(record.get("pid")):
            watcher = "watcher running"
        elif record.get("state") in ("finished", "failed", "stale", "unreachable"):
            watcher = (
                f"no watcher: once acted on, run gc-factory watch done {path.stem}"
            )
        else:
            watcher = f"no watcher: run gc-factory watch plan {path.stem}"
        lines.append(
            f"  {path.stem}: expected finish {expected}, last state "
            f"{record.get('state', 'unknown')}, {watcher}"
        )
    return lines


def setup_failures(root: Path) -> list[str]:
    """`setup: <check>: <detail>` for each FAIL of the doctor's offline checks.

    Offline, so it makes no GitHub call; warnings are left to `/gc-factory:factory-doctor`.
    A check that raises (a `CLAUDE.md` that isn't UTF-8) is one line too, so the session
    still prints the rest of its summary.
    """
    try:
        checks = doctor.run_checks(root, offline=True)
    except Exception as exc:  # noqa: BLE001 - any error is reported, never fatal
        return [f"setup: doctor: {type(exc).__name__}: {exc}"]
    return [f"setup: {c.name}: {c.detail}" for c in checks if c.status == doctor.FAIL]


def method_lines(root: Path, config: config_mod.Config) -> list[str]:
    """The lines saying the project's method is older than the plugin's; none otherwise.

    Not a `setup:` line: it stops nothing, and the lead asks the owner before upgrading.
    A read that fails prints nothing here, because doctor's checks make the same read and
    `setup_failures` reports it.
    """
    try:
        behind = doctor.method_behind(root, config)
    except Exception:  # noqa: BLE001 - never fatal
        return []
    if behind is None:
        return []
    project, plugin = behind
    return [
        f"method: project {project}, plugin {plugin}",
        "  do: gc-factory steps method-upgrade",
    ]


def cmd(kind: str) -> None:
    root = main_checkout()
    default = config_mod.load(root).default_branch

    step("Update main checkout")
    warnings = update_main(root, default)
    # Read after the fast-forward, which may have changed the settings.
    config = config_mod.load(root)
    warnings = list(config.warnings) + warnings

    step("Setup and pre-commit hook")
    setup_command, setup_warnings = default_branch_setup_command(root)
    warnings += setup_warnings
    warnings += ensure_env_and_hook(root, setup_command)

    step("Tidy worktrees and branches")
    merged_heads = merged_pr_heads(config.repo)
    warnings += tidy_leftover_refs(root, default)
    closed: list[ClosedPR] = []
    try:
        if anything_to_tidy(root, default):
            closed = closed_prs(config.repo)
    except (SystemExit, ValueError, KeyError, TypeError) as err:  # gh.api exits
        warnings.append(
            "the closed and open pull requests couldn't be read, so no work from a "
            f"closed PR was removed: {' '.join(str(err).split())}"
        )
    safe: list[Path] = []
    warnings += tidy_worktrees(root, merged_heads, default, safe, closed)
    warnings += tidy_branches(root, merged_heads, default, closed)

    step("Read board")
    board_lines = read_board(root)

    step("Status")
    summary(config.repo, config.owner)
    status_board(board_lines)
    jobs = watched_jobs(root)
    if jobs:
        print("Watched jobs:")
        print("\n".join(jobs))
    if kind == "start":
        result, nightly_text = nightly.line_for(config)
        if nightly_text:
            print(nightly_text)
        if result.kind == "unreadable":
            warnings.append(nightly_text)
        for line in setup_failures(root) + method_lines(root, config):
            print(line)

    if warnings:
        step("Kept back / needs attention")
        for w in warnings:
            print(f"  - {w}")
        if safe:
            print(f"\n{owner_command(root, safe)}")
    if kind == "finish":
        print(
            "\nSession tidy-up complete."
            if not warnings
            else "\nSession tidy-up complete; items above were left in place on purpose."
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory lead",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", choices=["start", "finish", "sync"])
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if args.command == "sync":
        sync()
        return
    cmd(args.command)

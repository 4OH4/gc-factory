"""Show each task's status, worked out from GitHub on every call. Nothing stores it.

  gc-factory board show      # tasks grouped by status

A task's status, first match wins:

  Done          the issue is closed (backlog mode: its Status is `done` or `dropped`, or a
                merge on the default branch closes it)
  Human review  an open PR closes it, and its `gc-factory tier queue` stage is
                `awaiting-owner` or `held`
  Agent review  an open PR closes it, at any other stage
  In progress   a branch `task-<ID>-*` exists on the remote, with no open PR
  Ready         `agent-ready` and not `blocked`, and every dependency is done
  Backlog       anything else

Only the owner's account counts (`[project] owner`): on a public repo anyone can open an
issue, or a PR that says `Closes #12`. So the tasks are the owner's issues, without the
Phase Log issue; an open PR counts only if the owner opened it; and a `Depends on #N` is done
when #N is the owner's closed issue or a merged PR (only an account with write access can
merge). A dependency on another account's issue never counts, and a line on standard error
says so, by number only. A remote branch counts whoever pushed it, and so does a merged PR's
`Closes T<n>` in backlog mode, because both need write access.

It reads over REST only: the issues, the remote's `task-*` branches, and each of the owner's
open PRs as `gc-factory tier queue` reads it. backlog mode reads the tasks from
docs/BACKLOG.md as merged on the default branch, and the branches and PRs from GitHub in the
same way.

Requirements: Python 3.11+ (standard library only); gh, authenticated.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from typing import Any

from . import config as config_mod
from . import gh, phaselog, tier
from .config import Config

STATUSES = ["Backlog", "Ready", "In progress", "Agent review", "Human review", "Done"]
HUMAN_STAGES = frozenset({"awaiting-owner", "held"})
DEPENDS_RE = re.compile(r"^Depends on #(\d+)", re.MULTILINE)
CLOSES_TASK_RE = re.compile(r"^Closes (T\d+)\b", re.MULTILINE | re.IGNORECASE)


@dataclass
class Item:
    """One task, as `show` lists it."""

    id: str  # as branch names and PR bodies write it: "12" (github) or "T12" (backlog)
    ref: str  # as `show` prints it: "#12" or "T12"
    title: str
    closed: bool
    labels: set[str] = field(default_factory=set)
    depends_on: list[str] = field(default_factory=list)
    status: str = "Backlog"


# --- Reading the tasks -----------------------------------------------------------------


@dataclass
class Listing:
    """GitHub's issue listing, open and closed, split by whose it is. It also holds every PR,
    marked with a `pull_request` key."""

    owners: list[dict[str, Any]]  # the owner's issues, the Phase Log issue included
    others: set[str]  # the numbers of other accounts' issues, which never count
    merged: set[str]  # the numbers of merged PRs, whoever opened them

    def items(self) -> list[Item]:
        """The owner's issues as tasks, without the Phase Log issue."""
        return [
            Item(
                id=str(i["number"]),
                ref=f"#{i['number']}",
                title=i.get("title") or "(untitled)",
                closed=i["state"] == "closed",
                labels={label["name"] for label in i.get("labels") or []},
                depends_on=DEPENDS_RE.findall(i.get("body") or ""),
            )
            for i in self.owners
            if not phaselog.is_log_issue(i)
        ]

    def done(self) -> set[str]:
        """What a `Depends on #N` may name and count as done: the owner's closed issues, and
        merged PRs (only an account with write access can merge one). Anyone can close an
        issue they opened, so another account's never counts."""
        return {str(i["number"]) for i in self.owners if i["state"] == "closed"} | self.merged


def read_listing(config: Config) -> Listing:
    issues = gh.api(config.repo, "issues?state=all&per_page=100", paginate=True)
    owners, others, merged = [], set(), set()
    for i in issues:
        if "pull_request" in i:
            if (i["pull_request"] or {}).get("merged_at"):
                merged.add(str(i["number"]))
        elif tier.is_owner(i):
            owners.append(i)
        else:
            others.add(str(i["number"]))
    return Listing(owners, others, merged)


def github_items(config: Config) -> list[Item]:
    """The owner's issues, open or closed: never another account's, a PR or the Phase Log."""
    return read_listing(config).items()


def warn_untrusted_dependencies(items: list[Item], others: set[str]) -> None:
    """One line per open task's dependency on another account's issue, numbers only."""
    for item in items:
        for dep in item.depends_on if not item.closed else []:
            if dep in others:
                print(
                    f"{item.ref} depends on #{dep}, which another account opened: "
                    "it never counts as done",
                    file=sys.stderr,
                )


def backlog_items(config: Config, quiet: bool) -> list[Item]:
    from . import tasks as tasks_mod  # here, so github mode needs no backlog file

    backlog = tasks_mod.load_backlog(config)
    for problem in [] if quiet else backlog.problems:
        print(f"warning: {problem}", file=sys.stderr)
    merged = merged_task_ids(config)
    return [
        Item(
            id=t.id,
            ref=t.id,
            title=t.title,
            closed=t.closed or t.id in merged,
            labels=set(t.labels),
            depends_on=t.depends_on,
        )
        for t in backlog.tasks
    ]


def merged_task_ids(config: Config) -> set[str]:
    """backlog mode: tasks closed by a merge on the default branch.

    Two sources: merge commits that say `Closes T<n>` (which `gc-factory tier merge` writes),
    and the bodies of merged PRs, because a PR the human merges in GitHub gets GitHub's own
    merge message, which leaves out the PR's body. If GitHub can't be read, git alone counts.
    """
    branch = config.default_branch
    config_mod.git("fetch", "--quiet", "origin", branch)
    log = config_mod.git("log", f"origin/{branch}", "--format=%B%x00")
    if log.returncode != 0:
        log = config_mod.git("log", branch, "--format=%B%x00")
    found = {m.upper() for m in CLOSES_TASK_RE.findall(log.stdout)} if log.returncode == 0 else set()
    return found | merged_pr_task_ids(config)


def merged_pr_task_ids(config: Config) -> set[str]:
    """`Closes T<n>` in the bodies of the last 100 closed PRs merged into the default branch."""
    if not config.repo:
        return set()
    path = f"pulls?state=closed&base={config.default_branch}&sort=updated&direction=desc&per_page=100"
    try:
        prs = gh.api(config.repo, path)
    except SystemExit:
        print("warning: can't read merged PRs; Done comes from git alone", file=sys.stderr)
        return set()
    bodies = [pr.get("body") or "" for pr in prs or [] if pr.get("merged_at")]
    return {m.upper() for body in bodies for m in tier.CLOSES_TASK_RE.findall(body)}


# --- Working out the status ------------------------------------------------------------


def task_branches(config: Config) -> list[str]:
    """The remote's branch names that start `task-`."""
    refs = gh.api(config.repo, "git/matching-refs/heads/task-") or []
    return [r["ref"].removeprefix("refs/heads/") for r in refs]


def pr_stages() -> dict[str, set[str]]:
    """Each task ID an open PR closes, with the `tier queue` stages of those PRs."""
    stages: dict[str, set[str]] = {}
    for record in tier.queue_records():
        for task_id in record["tasks"]:
            stages.setdefault(str(task_id).upper(), set()).add(record["stage"])
    return stages


def status_of(item: Item, done: set[str], branches: list[str], stages: dict[str, set[str]]) -> str:
    if item.closed:
        return "Done"
    if item.id.upper() in stages:
        return "Human review" if stages[item.id.upper()] & HUMAN_STAGES else "Agent review"
    prefix = f"task-{item.id}-".lower()
    if any(b.lower().startswith(prefix) for b in branches):
        return "In progress"
    if (
        "agent-ready" in item.labels
        and "blocked" not in item.labels
        and all(d.upper() in done for d in item.depends_on)
    ):
        return "Ready"
    return "Backlog"


def work_out(
    items: list[Item],
    branches: list[str],
    stages: dict[str, set[str]],
    done: set[str] | None = None,
) -> list[Item]:
    """Set each item's status. `done` is what a dependency may name and count as done; by
    default, the closed items."""
    done = {d.upper() for d in done} if done is not None else {i.id.upper() for i in items if i.closed}
    for item in items:
        item.status = status_of(item, done, branches, stages)
    return items


def render_show(items: list[Item]) -> list[str]:
    """The tasks grouped by status, one line per task."""
    lines: list[str] = []
    for status in STATUSES:
        rows = sorted((i for i in items if i.status == status), key=lambda i: int(i.id.lstrip("Tt")))
        if not rows:
            continue
        lines.append(f"{status}:")
        for item in rows:
            kind = "human" if "needs-human" in item.labels else "agent"
            lines.append(f"  {item.ref} [{kind}] {item.title}")
    return lines


# --- Commands --------------------------------------------------------------------------


def cmd_show(config: Config, args: argparse.Namespace) -> None:
    if not config.owner:
        sys.exit("no owner login: set [project] owner in .factory/config.toml")
    done = None
    if config.tracking == "backlog":
        items = backlog_items(config, args.quiet)
    else:
        listing = read_listing(config)
        items, done = listing.items(), listing.done()
        warn_untrusted_dependencies(items, listing.others)
    print("\n".join(render_show(work_out(items, task_branches(config), pr_stages(), done))))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gc-factory board", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common = argparse.ArgumentParser(add_help=False)
    # SUPPRESS so a flag given before the subcommand isn't overwritten by the default
    common.add_argument(
        "--quiet", action="store_true", default=argparse.SUPPRESS,
        help="don't print warnings about the backlog file",
    )
    parser.add_argument("--quiet", action="store_true", help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show", parents=[common], help="list tasks grouped by status").set_defaults(fn=cmd_show)
    return parser


def main(argv: list[str] | None = None, config: Config | None = None) -> None:
    args = build_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args.fn(config or config_mod.load(), args)

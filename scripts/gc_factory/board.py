"""Show each task's status, on the GitHub Project board or from backlog mode's file.

  gc-factory board show                    # tasks grouped by status

Statuses: Backlog, Ready, In progress, Agent review, Human review, Done. Nothing in the
plugin moves a task between them: there is no `set` or `promote`.

github mode: the Project board in [github] of .factory/config.toml, read with one paginated
GraphQL query (~1 point per 50 items). GitHub allows 5,000 GraphQL points per user per hour,
shared by every agent and `gh` itself. The points used and the allowance left are printed to
stderr after each command (silence with --quiet). If the allowance is exhausted the script
says when it resets.

backlog mode: the tasks in docs/BACKLOG.md as merged on the default branch, worked out on
every call and stored nowhere. A task is Done when its Status is `done` or `dropped`, or a
merge commit on the default branch says `Closes T<n>` (which `gc-factory tier merge` writes);
Ready when it is open, `agent-ready`, not `blocked`, and every dependency is Done; Backlog
otherwise.

Requirements: Python 3.11+ (standard library only); gh with the `project` scope (github mode).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

from . import config as config_mod
from .config import Config

STATUSES = ["Backlog", "Ready", "In progress", "Agent review", "Human review", "Done"]
PAGE_SIZE = 50  # roughly the board's size; GraphQL cost scales with `first:`
CLOSES_TASK_RE = re.compile(r"^Closes (T\d+)\b", re.MULTILINE | re.IGNORECASE)
# The same closing words the merge gate accepts in a PR body.
PR_CLOSES_TASK_RE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)[^\S\n]+(T\d+)\b", re.IGNORECASE
)

_RATE = "rateLimit { cost remaining resetAt }"

ITEMS_QUERY = f"""
query($owner: String!, $project: Int!, $after: String) {{
  {_RATE}
  repositoryOwner(login: $owner) {{
    ... on ProjectV2Owner {{
      projectV2(number: $project) {{
        items(first: {PAGE_SIZE}, after: $after) {{
          pageInfo {{ hasNextPage endCursor }}
          nodes {{
            id
            status: fieldValueByName(name: "Status") {{
              ... on ProjectV2ItemFieldSingleSelectValue {{ name }}
            }}
            content {{
              __typename
              ... on Issue {{ number title state body labels(first: 20) {{ nodes {{ name }} }} }}
              ... on PullRequest {{ number title state }}
              ... on DraftIssue {{ title }}
            }}
          }}
        }}
      }}
    }}
  }}
}}"""


class RateLimitError(Exception):
    """GitHub's GraphQL allowance is exhausted; the message says when it resets."""


class Tally:
    """GraphQL points spent and the allowance left, as reported by the responses."""

    def __init__(self) -> None:
        self.cost = 0
        self.remaining: int | None = None

    def record(self, rate: dict[str, Any] | None) -> None:
        if rate:
            self.cost += rate.get("cost", 0)
            self.remaining = rate.get("remaining", self.remaining)

    def line(self) -> str:
        left = "unknown" if self.remaining is None else str(self.remaining)
        return f"GraphQL: {self.cost} point(s) used, {left} remaining this hour"


TALLY = Tally()


def _run_gh(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["gh", *args], capture_output=True, text=True, encoding="utf-8", check=False
    )


def format_reset(reset: str | int | None) -> str:
    """Render an ISO-8601 time or epoch seconds as 'YYYY-MM-DD HH:MM UTC'."""
    if reset is None:
        return "an unknown time"
    if isinstance(reset, int):
        moment = datetime.fromtimestamp(reset, tz=timezone.utc)
    else:
        moment = datetime.fromisoformat(reset.replace("Z", "+00:00")).astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def rate_limit_message(reset_at: str | int | None) -> str:
    if reset_at is None:  # ask the REST API, which has its own allowance
        result = _run_gh("api", "rate_limit")
        try:
            reset_at = json.loads(result.stdout)["resources"]["graphql"]["reset"]
        except (ValueError, KeyError):
            reset_at = None
    return f"GitHub GraphQL rate limit exhausted; resets at {format_reset(reset_at)}"


def graphql(query: str, **variables: str | int | None) -> dict[str, Any]:
    """Run one GraphQL query and return its `data`, tracking the points spent."""
    args = ["api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        if value is not None:
            args += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    result = _run_gh(*args)
    try:
        payload = json.loads(result.stdout)
    except ValueError:
        payload = {}
    errors = payload.get("errors") or []
    data = payload.get("data") or {}
    blob = (result.stderr + json.dumps(errors)).lower()
    if "secondary rate limit" in blob:  # abuse protection, not the hourly allowance
        raise RateLimitError("GitHub secondary rate limit hit; wait a minute and retry")
    if any(e.get("type") in ("RATE_LIMITED", "RATE_LIMIT") for e in errors) or (
        "rate limit" in result.stderr.lower() and not data
    ):
        raise RateLimitError(rate_limit_message((data.get("rateLimit") or {}).get("resetAt")))
    if "unknown owner type" in result.stderr:  # gh's misleading rate-limit symptom
        raise RateLimitError(rate_limit_message(None))
    if result.returncode != 0 or errors:
        detail = json.dumps(errors) if errors else result.stderr.strip()
        sys.exit(f"gh api graphql failed:\n{detail}")
    TALLY.record(data.get("rateLimit"))
    return data


def parse_item(node: dict[str, Any]) -> dict[str, Any]:
    content = node.get("content") or {}
    number = content.get("number")
    return {
        "id": node["id"],
        "ref": f"#{number}" if number is not None else "-",
        "status": (node.get("status") or {}).get("name"),
        "kind": content.get("__typename"),
        "number": number,
        "title": content.get("title") or "(untitled)",
        "state": content.get("state"),
        "body": content.get("body") or "",
        "labels": [label["name"] for label in (content.get("labels") or {}).get("nodes", [])],
    }


def _project(data: dict[str, Any]) -> dict[str, Any]:
    owner = data.get("repositoryOwner") or {}
    project = owner.get("projectV2")
    if not project:
        sys.exit("project not found: check [github] project_owner and project_number")
    return project


class Board:
    """The project's items, with the Status each one has on the board."""

    def __init__(self, items: list[dict[str, Any]]) -> None:
        self.items = items

    @classmethod
    def load(cls, owner: str, number: int) -> Board:
        """Read every item with one paginated query asking only for what's used."""
        items: list[dict[str, Any]] = []
        after: str | None = None
        while True:
            project = _project(graphql(ITEMS_QUERY, owner=owner, project=number, after=after))
            items += [parse_item(n) for n in project["items"]["nodes"]]
            page = project["items"]["pageInfo"]
            if not page["hasNextPage"]:
                break
            after = page["endCursor"]
        return cls(items)


def render_show(board: Board | FileBoard) -> list[str]:
    """The board grouped by status, one line per task."""
    by_status: dict[str, list[dict[str, Any]]] = {}
    for item in board.items:
        by_status.setdefault(item["status"] or "(none)", []).append(item)
    lines: list[str] = []
    for status in [*STATUSES, *sorted(set(by_status) - set(STATUSES))]:
        rows = sorted(by_status.get(status, []), key=sort_key)
        if not rows:
            continue
        lines.append(f"{status}:")
        for item in rows:
            kind = "human" if "needs-human" in item["labels"] else "agent"
            lines.append(f"  {item['ref']} [{kind}] {item['title']}")
    return lines


def sort_key(item: dict[str, Any]) -> int:
    if item.get("number") is not None:
        return int(item["number"])
    ref = str(item.get("ref", ""))
    return int(ref[1:]) if ref[1:].isdigit() else 0


# --- backlog mode: the file board ----------------------------------------------------


def merged_task_ids(config: Config) -> set[str]:
    """Tasks closed by a merge on the default branch.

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
    """`Closes T<n>` in the bodies of the last 200 PRs merged into the default branch."""
    if not config.repo:
        return set()
    result = _run_gh(
        "pr", "list", "--repo", config.repo, "--state", "merged", "--base", config.default_branch,
        "--limit", "200", "--json", "body",
    )
    if result.returncode != 0:
        print("warning: can't read merged PRs; Done comes from git alone", file=sys.stderr)
        return set()
    try:
        bodies = [pr.get("body") or "" for pr in json.loads(result.stdout)]
    except ValueError:
        return set()
    return {m.upper() for body in bodies for m in PR_CLOSES_TASK_RE.findall(body)}


class FileBoard:
    """backlog mode's board: tasks from the file and Done from merges, with Ready worked out."""

    def __init__(self, config: Config, tasks: list[Any], merged: set[str]):
        self.config = config
        done = {t.id for t in tasks if t.closed or t.id in merged}
        self.items: list[dict[str, Any]] = []
        for task in tasks:
            closed = task.id in done
            self.items.append(
                {
                    "id": task.id,
                    "ref": task.id,
                    "number": None,
                    "kind": "Issue",
                    "title": task.title,
                    "state": "CLOSED" if closed else "OPEN",
                    "status": file_status(task, done),
                    "labels": sorted(task.labels),
                    "depends_on": task.depends_on,
                }
            )

    @classmethod
    def load(cls, config: Config) -> FileBoard:
        from . import tasks as tasks_mod

        backlog = tasks_mod.load_backlog(config)
        for problem in backlog.problems:
            print(f"warning: {problem}", file=sys.stderr)
        return cls(config, backlog.tasks, merged_task_ids(config))


def file_status(task: Any, done: set[str]) -> str:
    """Done if closed; Ready if open, `agent-ready`, not `blocked`, every dependency Done."""
    if task.id in done:
        return "Done"
    labels = set(task.labels)
    if "agent-ready" in labels and "blocked" not in labels and set(task.depends_on) <= done:
        return "Ready"
    return "Backlog"


# --- Commands ----------------------------------------------------------------------


def github_target(config: Config) -> tuple[str, str, int]:
    github = config.data["github"]
    owner = github["project_owner"] or config.owner
    number = int(github["project_number"])
    if not owner or not number:
        sys.exit("no board: set [github] project_owner and project_number in .factory/config.toml")
    return config.repo, owner, number


def cmd_show(config: Config, args: argparse.Namespace) -> None:
    if config.tracking == "backlog":
        print("\n".join(render_show(FileBoard.load(config))))
        return
    _, owner, number = github_target(config)
    print("\n".join(render_show(Board.load(owner, number))))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gc-factory board", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    common = argparse.ArgumentParser(add_help=False)
    # SUPPRESS so a flag given before the subcommand isn't overwritten by the default
    common.add_argument(
        "--quiet", action="store_true", default=argparse.SUPPRESS,
        help="don't print the GraphQL allowance",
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
    config = config or config_mod.load()
    try:
        args.fn(config, args)
    except RateLimitError as err:
        sys.exit(str(err))
    if not args.quiet and config.tracking == "github":
        print(TALLY.line(), file=sys.stderr)

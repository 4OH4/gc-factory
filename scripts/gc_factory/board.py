"""Move tasks between status columns, on the GitHub Project board or in backlog mode's file.

  gc-factory board show                    # tasks grouped by status
  gc-factory board set 12 "In progress"    # move task 12 (T12 in backlog mode)
  gc-factory board promote --dry-run       # list Backlog tasks that are now unblocked
  gc-factory board promote                 # ...and move them to Ready
  gc-factory board promote --show          # promote, then print the board

Statuses: Backlog, Ready, In progress, Agent review, Human review, Done. A worker sets
"Agent review" when it opens its PR; the delivery manager sets "Human review" when the PR
waits only for the human.

`promote` first moves closed tasks to Done, then moves open `agent-ready` tasks whose every
dependency is closed to Ready. A `needs-human` task moves only if it also has `agent-ready`
(agents build it, the owner merges it); one without `agent-ready` waits for the owner.

github mode: the Project board in [github] of .factory/config.toml. GitHub allows 5,000
GraphQL points per user per hour, shared by every agent and `gh` itself. `set` costs 2
points; `show` and `promote` read the board with one paginated query (~1 point per 50
items). The points used and the allowance left are printed to stderr after each command
(silence with --quiet). If the allowance is exhausted the script says when it resets.

backlog mode: the tasks in docs/BACKLOG.md as merged on the default branch. A task is Done
when its Status is `done` or `dropped`, or a merge commit on the default branch says
`Closes T<n>` (which `gc-factory tier merge` writes). Ready, In progress and the review
stages are kept in a file in the git directory, shared by every worktree on this machine
and never committed, so no status change needs a commit to the default branch.

Requirements: Python 3.11+ (standard library only); gh with the `project` scope (github mode).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config as config_mod
from .config import Config

STATUSES = ["Backlog", "Ready", "In progress", "Agent review", "Human review", "Done"]
DEPENDS_RE = re.compile(r"^Depends on #(\d+)", re.MULTILINE)
BOARD_MARKER = "--- board ---"  # separates promote's output from `promote --show`'s listing
PAGE_SIZE = 50  # roughly the board's size; GraphQL cost scales with `first:`
CLOSES_TASK_RE = re.compile(r"^Closes (T\d+)\b", re.MULTILINE | re.IGNORECASE)
# The same closing words the merge gate accepts in a PR body.
PR_CLOSES_TASK_RE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)[^\S\n]+(T\d+)\b", re.IGNORECASE
)

_STATUS_FIELD = """field(name: "Status") {
        ... on ProjectV2SingleSelectField { id options { id name } }
      }"""
_RATE = "rateLimit { cost remaining resetAt }"

SET_QUERY = f"""
query($owner: String!, $repo_owner: String!, $repo: String!, $issue: Int!, $project: Int!) {{
  {_RATE}
  repository(owner: $repo_owner, name: $repo) {{
    issue(number: $issue) {{
      projectItems(first: 10) {{
        nodes {{
          id
          project {{ id }}
          status: fieldValueByName(name: "Status") {{
            ... on ProjectV2ItemFieldSingleSelectValue {{ name }}
          }}
        }}
      }}
    }}
  }}
  repositoryOwner(login: $owner) {{
    ... on ProjectV2Owner {{
      projectV2(number: $project) {{
        id
        {_STATUS_FIELD}
      }}
    }}
  }}
}}"""

ITEMS_QUERY = f"""
query($owner: String!, $project: Int!, $after: String) {{
  {_RATE}
  repositoryOwner(login: $owner) {{
    ... on ProjectV2Owner {{
      projectV2(number: $project) {{
        id
        {_STATUS_FIELD}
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

# Mutations can't query `rateLimit`; each costs 1 point (see Tally.record_mutation).
MUTATION = """
mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $project, itemId: $item, fieldId: $field,
    value: {singleSelectOptionId: $option}
  }) { projectV2Item { id } }
}"""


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

    def record_mutation(self) -> None:
        """A mutation costs 1 point but reports no `rateLimit`, so count it here."""
        self.cost += 1
        if self.remaining is not None:
            self.remaining -= 1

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
    """The project's items plus the ids needed to edit their Status field."""

    def __init__(
        self, project_id: str, field_id: str, options: dict[str, str], items: list[dict[str, Any]]
    ) -> None:
        self.project_id = project_id
        self.field_id = field_id
        self.options = options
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
        return cls(
            project["id"],
            project["field"]["id"],
            {o["name"]: o["id"] for o in project["field"]["options"]},
            items,
        )

    def item_for(self, issue: int) -> dict[str, Any]:
        for item in self.items:
            if item["number"] == issue:
                return item
        sys.exit(f"issue #{issue} is not on the project")

    def set_status(self, issue: int, status: str) -> None:
        if status not in self.options:
            sys.exit(f"unknown status {status!r}; expected one of {list(self.options)}")
        item = self.item_for(issue)
        update_status(self.project_id, item["id"], self.field_id, self.options[status])
        print(f"#{issue}: {item['status']} -> {status}")
        item["status"] = status


def update_status(project_id: str, item_id: str, field_id: str, option_id: str) -> None:
    graphql(MUTATION, project=project_id, item=item_id, field=field_id, option=option_id)
    TALLY.record_mutation()


def set_status_directly(repo: str, owner: str, number: int, issue: int, status: str) -> None:
    """Move one card without loading the board: one targeted query, one mutation."""
    if status not in STATUSES:
        sys.exit(f"unknown status {status!r}; expected one of {STATUSES}")
    repo_owner, name = repo.split("/", 1)
    data = graphql(
        SET_QUERY, owner=owner, repo_owner=repo_owner, repo=name, issue=issue, project=number
    )
    project = _project(data)
    options = {o["name"]: o["id"] for o in project["field"]["options"]}
    if status not in options:
        sys.exit(f"unknown status {status!r}; expected one of {list(options)}")
    nodes = ((data["repository"]["issue"] or {}).get("projectItems") or {}).get("nodes", [])
    item = next((n for n in nodes if n["project"]["id"] == project["id"]), None)
    if item is None:
        sys.exit(f"issue #{issue} is not on project {number}")
    update_status(project["id"], item["id"], project["field"]["id"], options[status])
    print(f"#{issue}: {(item.get('status') or {}).get('name')} -> {status}")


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


def promote(board: Board, repo: str, dry_run: bool) -> None:
    """Sync closed -> Done, then move unblocked open agent-ready issues to Ready."""
    issues = [i for i in board.items if i["kind"] == "Issue"]
    state = {i["number"]: i["state"] for i in issues}

    def dep_state(n: int) -> str | None:
        if n not in state:  # a dependency that isn't on the board: ask REST
            result = _run_gh("api", f"repos/{repo}/issues/{n}")
            try:
                state[n] = json.loads(result.stdout)["state"].upper()
            except (ValueError, KeyError):
                # e.g. a 404: treat as not closed so one bad reference can't abort promote
                print(f"warning: can't read dependency #{n}; treating as open", file=sys.stderr)
                state[n] = None
        return state[n]

    # The board's built-in "closed -> Done" workflow may not be enabled, so sync it here.
    for item in issues:
        n = item["number"]
        if item["state"] == "CLOSED" and item["status"] != "Done":
            if dry_run:
                print(f"#{n}: would move {item['status']} -> Done (closed)")
            else:
                board.set_status(n, "Done")

    promoted = 0
    for issue in sorted(issues, key=lambda i: i["number"]):
        n = issue["number"]
        labels = set(issue["labels"])
        if issue["state"] != "OPEN" or "agent-ready" not in labels or "blocked" in labels:
            continue
        if issue["status"] != "Backlog":
            continue
        deps = [int(d) for d in DEPENDS_RE.findall(issue["body"])]
        if any(dep_state(d) != "CLOSED" for d in deps):
            continue
        promoted += 1
        if dry_run:
            print(f"#{n}: would move Backlog -> Ready (deps {deps or 'none'} closed)")
        else:
            board.set_status(n, "Ready")
    if not promoted:
        print("nothing to promote")


# --- backlog mode: the file backend --------------------------------------------------


def state_path() -> Path:
    """The local status file, in the git directory every worktree shares."""
    result = config_mod.git("rev-parse", "--path-format=absolute", "--git-common-dir")
    if result.returncode != 0:
        sys.exit("not in a git repository")
    return Path(result.stdout.strip()) / "gc-factory" / "board.json"


def read_state(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def write_state(path: Path, state: dict[str, str]) -> None:
    """Write atomically, so two agents moving cards at once can't leave a torn file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".board-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(dict(sorted(state.items())), handle, indent=2)
    os.replace(tmp, path)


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
    """backlog mode's board: tasks from the file, Done from git, other stages kept locally."""

    def __init__(self, config: Config, tasks: list[Any], state_file: Path, merged: set[str]):
        self.config = config
        self.state_file = state_file
        self.state = read_state(state_file)
        self.items: list[dict[str, Any]] = []
        for task in tasks:
            closed = task.closed or task.id in merged
            self.items.append(
                {
                    "id": task.id,
                    "ref": task.id,
                    "number": None,
                    "kind": "Issue",
                    "title": task.title,
                    "state": "CLOSED" if closed else "OPEN",
                    "status": self.state.get(task.id, "Backlog"),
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
        return cls(config, backlog.tasks, state_path(), merged_task_ids(config))

    def item_for(self, task_id: str) -> dict[str, Any]:
        for item in self.items:
            if item["id"] == task_id.upper():
                return item
        sys.exit(f"{task_id} is not in {self.config.doc('backlog')} on the default branch")

    def set_status(self, task_id: str, status: str) -> None:
        if status not in STATUSES:
            sys.exit(f"unknown status {status!r}; expected one of {STATUSES}")
        item = self.item_for(task_id)
        old = item["status"]
        item["status"] = status
        self.state[item["id"]] = status
        write_state(self.state_file, self.state)
        print(f"{item['id']}: {old} -> {status}")

    def promote(self, dry_run: bool) -> None:
        """The same rule as github mode, over the file's tasks."""
        closed = {i["id"] for i in self.items if i["state"] == "CLOSED"}
        for item in self.items:
            if item["state"] == "CLOSED" and item["status"] != "Done":
                if dry_run:
                    print(f"{item['id']}: would move {item['status']} -> Done (closed)")
                else:
                    self.set_status(item["id"], "Done")
        promoted = 0
        for item in sorted(self.items, key=sort_key):
            labels = set(item["labels"])
            if item["state"] != "OPEN" or "agent-ready" not in labels or "blocked" in labels:
                continue
            if item["status"] != "Backlog":
                continue
            deps = item["depends_on"]
            if any(d not in closed for d in deps):
                continue
            promoted += 1
            if dry_run:
                print(f"{item['id']}: would move Backlog -> Ready (deps {deps or 'none'} closed)")
            else:
                self.set_status(item["id"], "Ready")
        if not promoted:
            print("nothing to promote")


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


def cmd_set(config: Config, args: argparse.Namespace) -> None:
    if config.tracking == "backlog":
        FileBoard.load(config).set_status(args.task, args.status)
        return
    repo, owner, number = github_target(config)
    set_status_directly(repo, owner, number, int(str(args.task).lstrip("#")), args.status)


def cmd_promote(config: Config, args: argparse.Namespace) -> None:
    board: Board | FileBoard
    if config.tracking == "backlog":
        board = FileBoard.load(config)
        board.promote(args.dry_run)
    else:
        repo, owner, number = github_target(config)
        board = Board.load(owner, number)
        promote(board, repo, args.dry_run)
    if args.show:
        print(BOARD_MARKER)
        print("\n".join(render_show(board)))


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
    p_set = sub.add_parser("set", parents=[common], help="move a task to a status")
    p_set.add_argument("task", help="the issue number (github) or task ID such as T12 (backlog)")
    p_set.add_argument("status", choices=STATUSES, help="one of: %(choices)s")
    p_set.set_defaults(fn=cmd_set)
    p_promote = sub.add_parser("promote", parents=[common], help="move unblocked agent-ready tasks to Ready")
    p_promote.add_argument("--dry-run", action="store_true")
    p_promote.add_argument("--show", action="store_true", help="then print the board")
    p_promote.set_defaults(fn=cmd_promote)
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

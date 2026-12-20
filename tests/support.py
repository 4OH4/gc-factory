"""Helpers shared by the tests: the fixture config, PR bodies, CI results, and temporary git
repos."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from gc_factory import config as config_mod
from gc_factory import tier
from gc_factory.config import Config

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project.toml"
REPO = "example/app"
OWNER = "owner-login"
HEAD = "abc1234def5678" + "f" * 26  # a full head SHA, which a `Checked at` line names

CLEAN_BODY = """Closes #70 · Tier A

## For human review
- Judgement call: kept the old name as an alias. Recommend merging as is.

## Summary
Fixes the thing.
"""
CHECKS_LINE = "Checks done: red confirmed, mutation, test change report, REVIEW.md"


def fixture_config(**changes: Any) -> Config:
    """The fixture config, with `section__key=value` changes applied after validation."""
    config = config_mod.parse(FIXTURE.read_text(encoding="utf-8"), str(FIXTURE))
    for name, value in changes.items():
        section, key = name.split("__", 1)
        config.data[section][key] = value
    return config


def owned(*bodies: str, login: str = OWNER) -> list[dict[str, Any]]:
    """REST issue comments written by `login` (the owner by default)."""
    return [{"body": b, "user": {"login": login}} for b in bodies]


def use_small_project(toml: str = "") -> Config:
    """A project on the defaults, with `toml` added, set as the gate's rules."""
    text = f'[project]\nrepo = "{REPO}"\nowner = "{OWNER}"\n\n{toml}'
    config = config_mod.parse(text, "small-project.toml")
    tier.use_config(config)
    return config


def checkout_refusal(action: str, top: Path, repo: str = REPO) -> str:
    """The line `gc-factory` prints when it refuses to `action` from a checkout of `repo`."""
    return (
        f"gc-factory: not {action}: this gc-factory runs from {top}, a checkout of {repo}. "
        "Merges and status posts run only from the installed plugin (decision record "
        "0059); 'type -a gc-factory' shows which copy comes first on the PATH."
    )


def gate_failures_with(classification: Any, header: str) -> list[str]:
    """The gate's failures for a PR with this header line that is otherwise ready: open,
    clean, reviewed at its head SHA and green in CI."""
    pr = {
        "number": 70,
        "state": "open",
        "draft": False,
        "base": {"ref": "main"},
        "head": {"sha": HEAD, "repo": {"full_name": REPO}},
        "labels": [],
        "mergeable_state": "clean",
        "body": CLEAN_BODY.replace("Closes #70 · Tier A", header),
    }
    reviews = owned(
        f"## Independent review\nChecked at {HEAD}\nNo defects.\n{CHECKS_LINE}",
        f"**Delivery review**\n**Verdict:** merge. Checked at {HEAD[:7]}.",
    )
    return tier.gate_failures(pr, classification, {"ci": "success"}, reviews)


# GitHub's check-runs and combined-status endpoints for one commit: group 1 is the SHA,
# group 2 the endpoint.
CHECKS_PATH_RE = re.compile(r"commits/(\w+)/(check-runs|status)(?:\?|$)")


def check_run(
    name: str,
    conclusion: str | None = "success",
    status: str = "completed",
    started_at: str = "t1",
) -> dict[str, Any]:
    return {
        "name": name,
        "conclusion": conclusion,
        "status": status,
        "started_at": started_at,
    }


def commit_status(
    context: str, state: str, description: str | None = ""
) -> dict[str, Any]:
    """A combined-status entry. GitHub sends `description: null` when none was set."""
    return {"context": context, "state": state, "description": description}


def compared(
    name: str, patch: str | None, status: str = "modified", previous: str | None = None
) -> dict[str, Any]:
    """A file as GitHub lists it in a compare. Its patch starts at the first `@@`, with no
    `---` or `+++` header; None is a file GitHub sends no patch for, such as a binary."""
    lines = (patch or "").splitlines()
    added = sum(ln.startswith("+") for ln in lines)
    removed = sum(ln.startswith("-") for ln in lines)
    entry = {
        "filename": name,
        "status": status,
        "additions": added,
        "deletions": removed,
        "changes": added + removed,
    }
    if patch is not None:
        entry["patch"] = patch
    if previous is not None:
        entry["previous_filename"] = previous
    return entry


def compare_reply(files: list[dict[str, Any]] | None) -> dict[str, Any]:
    """GitHub's answer to a compare that lists `files`; None fails as `gh.api` does."""
    if files is None:
        sys.exit(f"failed: gh api repos/{REPO}/compare/...\nHTTP 502: Bad Gateway")
    return {"status": "ahead", "files": files}


TEST_FILE = "backend/tests/rank/test_x.py"  # matches the fixture's [size] tests
NEW_TEST_PATCH = """@@ -4,3 +4,7 @@ from app.rank import score
 def test_one_item() -> None:
     assert score([1]) == 1
 
+
+def test_no_items() -> None:
+    assert score([]) == 0
+"""
ADDED_TEST = compared(TEST_FILE, NEW_TEST_PATCH)  # a rework that only adds a test


# Local checks (`[checks] where = "local"`): the status `gc-factory checks` posts, whose
# description is the run record `base=<sha> <step>=<result> ...`, and the default branch's
# tip, which GitHub answers at TIP_PATH as {"object": {"sha": ...}}.
LOCAL_STATUS = "gc-factory/checks"
TIP = "c0ffee1" + "2" * 33  # the default branch's current commit
OLDER = "5eed5a1" + "3" * 33  # an earlier commit on it
MOVED = "d1ff3e1" + "4" * 33  # the commit another merge moved it to
TIP_PATH = "git/ref/heads/main"


def run_record(base: str, steps: str = "lint=pass test=pass") -> str:
    return f"base={base} {steps}"


def check_pages(endpoint: str, items: list[dict[str, Any]], paginate: bool) -> Any:
    """Answer a CHECKS_PATH_RE endpoint as `gh.api` does: with `paginate`, the list of page
    objects of up to 100 items each; without, the first page object only."""
    key = {"check-runs": "check_runs", "status": "statuses"}[endpoint]
    pages = [
        {"total_count": len(items), key: items[start : start + 100]}
        for start in range(0, len(items) or 1, 100)
    ]
    if endpoint == "status":  # GitHub's combined state, which no code should read
        states = {item["state"] for item in items}
        if states & {"failure", "error"}:
            combined = "failure"
        elif not items or "pending" in states:
            combined = "pending"
        else:
            combined = "success"
        for page in pages:
            page["state"] = combined
    return pages if paginate else pages[0]


def git(*args: str, cwd: Path) -> str:
    """Run git for a test's own set-up; use with the `git_env` fixture."""
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def make_repo(tmp_path: Path) -> Path:
    """A clone of a local bare origin, with one commit pushed to main."""
    origin = tmp_path / "origin.git"
    git("init", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    root = tmp_path / "main"
    git("clone", "--quiet", str(origin), str(root), cwd=tmp_path)
    (root / "README.md").write_text("hello\n", encoding="utf-8")
    git("add", "README.md", cwd=root)
    git("commit", "--quiet", "-m", "init", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)
    return root


def push_task_branch(root: Path, branch: str) -> None:
    """Push `branch`, one commit on origin/main, from `root`, which stays on main."""
    git("checkout", "--quiet", "-b", branch, "origin/main", cwd=root)
    (root / f"{branch}.txt").write_text("work\n", encoding="utf-8")
    git("add", f"{branch}.txt", cwd=root)
    git("commit", "--quiet", "-m", f"work on {branch}", cwd=root)
    git("push", "--quiet", "origin", branch, cwd=root)
    git("checkout", "--quiet", "main", cwd=root)


def copy_of(root: Path, name: str, rev: str) -> Path:
    """A reviewer's worktree `.claude/worktrees/<name>`, detached by checking out `rev`
    (`origin/<branch>`, or a commit by its ID)."""
    path = root / ".claude" / "worktrees" / name
    git("worktree", "add", "--quiet", "--detach", str(path), "origin/main", cwd=root)
    git("checkout", "--quiet", "--detach", rev, cwd=path)
    return path


def rebase_and_force_push(root: Path, branch: str, merge: bool = False) -> None:
    """Move main on, then rebase `branch` onto it and force-push it, as a rework does, so
    its old commits are on no remote branch. With `merge`, main then takes the rebased
    commits, as GitHub's merge of the PR does."""
    (root / "moved.txt").write_text("main moved on\n", encoding="utf-8")
    git("add", "moved.txt", cwd=root)
    git("commit", "--quiet", "-m", "main moves on", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    git("checkout", "--quiet", branch, cwd=root)
    git("rebase", "--quiet", "main", cwd=root)
    git("push", "--quiet", "--force", "origin", branch, cwd=root)
    if merge:
        git("push", "--quiet", "origin", f"{branch}:main", cwd=root)
    git("checkout", "--quiet", "main", cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)


class FakeActions:
    """A fake `gh.run` for the nightly reads: the workflow, its scheduled runs (newest first)
    and each run's jobs, routed by `api` path. `asked` records every path read."""

    def __init__(
        self, workflow: dict[str, Any] | None, runs: list[dict[str, Any]]
    ) -> None:
        self.workflow = workflow  # None: GitHub has no such workflow (404)
        self.runs = runs
        self.jobs: dict[int, list[dict[str, Any]]] = {}
        self.broken: str | None = None  # a message that the runs endpoint fails with
        self.asked: list[str] = []

    def __call__(self, *args: str, **_: Any) -> subprocess.CompletedProcess[str]:
        assert args[0] == "api", args
        path = args[1].removeprefix(f"repos/{REPO}/")
        self.asked.append(path)
        route, _, query = path.partition("?")
        params = dict(p.split("=", 1) for p in query.split("&") if p)
        if re.fullmatch(r"actions/workflows/[^/]+", route):
            if self.workflow is None:
                return _reply(1, err="gh: Not Found (HTTP 404)")
            return _reply(0, self.workflow)
        if re.fullmatch(r"actions/workflows/[^/]+/runs", route):
            if self.broken:
                return _reply(1, err=self.broken)
            size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
            runs = self.runs[(page - 1) * size : page * size]
            return _reply(0, {"total_count": len(self.runs), "workflow_runs": runs})
        if found := re.fullmatch(r"actions/runs/(\d+)/jobs", route):
            return _reply(0, {"jobs": self.jobs.get(int(found.group(1)), [])})
        raise AssertionError(f"unexpected read: {path}")


def _reply(
    code: int, body: Any = None, err: str = ""
) -> subprocess.CompletedProcess[str]:
    out = json.dumps(body) if body is not None else ""
    return subprocess.CompletedProcess(["gh"], code, out, err)


def workflow(
    created: datetime, state: str = "active", name: str = "ci.yml"
) -> dict[str, Any]:
    return {
        "state": state,
        "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "html_url": f"https://github.com/{REPO}/actions/workflows/{name}",
    }


def scheduled_run(
    run_id: int,
    created: datetime,
    conclusion: str | None = "success",
    sha: str = "abc1234def5678",
    completed: datetime | None = None,
) -> dict[str, Any]:
    """A scheduled run; `conclusion` None means it is still running."""
    done = completed or created
    return {
        "id": run_id,
        "status": "completed" if conclusion else "in_progress",
        "conclusion": conclusion,
        "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at": done.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "head_sha": sha,
        "html_url": f"https://github.com/{REPO}/actions/runs/{run_id}",
    }

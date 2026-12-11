"""Helpers shared by the tests: the fixture config, PR bodies, CI results, and temporary git
repos."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from gc_factory import config as config_mod
from gc_factory import tier
from gc_factory.config import Config

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project.toml"
REPO = "example/app"
OWNER = "owner-login"
HEAD = "abc1234def5678"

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
        f"## Independent review\nNo defects.\n{CHECKS_LINE}",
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

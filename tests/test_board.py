"""Tests for `gc-factory board` in backlog mode: the tasks come from docs/BACKLOG.md, Done also
from merges, and the other statuses from branches and PRs as in github mode (no network)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from gc_factory import backlog, board, gh, tasks, tier
from gc_factory.config import Config
from support import fixture_config, git

BACKLOG = """# Backlog

Intro text, not a task.

## T1: Closed by its status

- **Status:** done
- **Depends on:** none

## T2: Unblocked once T1 is done

- **Status:** agent-ready
- **Depends on:** T1

## T3: Waits for T4

- **Status:** agent-ready
- **Depends on:** T4

## T4: Being built

- **Status:** agent-ready
- **Depends on:** none

## T5: The owner's

- **Status:** needs-human
- **Depends on:** none

## T6: Blocked

- **Status:** agent-ready, blocked
- **Depends on:** none

## T7: Agents build it, the owner merges it

- **Status:** agent-ready, needs-human
- **Depends on:** T8

## T8: Closed by a merge commit

- **Status:** agent-ready
- **Depends on:** none

## T9: Its PR is open

- **Status:** agent-ready
- **Depends on:** none
"""


def backlog_config() -> Config:
    return fixture_config(project__tracking="backlog")


def test_backlog_mode_works_out_each_status(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    config = backlog_config()
    tier.use_config(config)  # PR bodies say `Closes T9` in backlog mode
    text = BACKLOG + "\n## T2: A duplicate\n\n- **Status:** agent-ready\n- **Depends on:** none\n"
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(text))
    monkeypatch.setattr(board, "merged_task_ids", lambda config: {"T8"})
    monkeypatch.setattr(
        board, "task_branches", lambda config: ["task-T4-build", "task-T9-pr", "task-T40-other"]
    )
    monkeypatch.setattr(
        tier, "queue_records", lambda: [{"pr": 5, "tasks": ["T9"], "tier": "A", "stage": "needs-review"}]
    )
    board.main(["show"], config)
    out, err = capsys.readouterr()
    status, found = "", {}
    for line in out.splitlines():
        if not line.startswith(" "):
            status = line.rstrip(":")
        elif m := re.match(r"\s+(T\d+) ", line):
            found[m.group(1)] = status
    assert found == {
        "T1": "Done",  # its Status
        "T2": "Ready",  # its dependency is done
        "T3": "Backlog",  # its dependency is in progress, not done
        "T4": "In progress",  # a branch, no PR (task-T40-other is another task's)
        "T5": "Backlog",  # not agent-ready
        "T6": "Backlog",  # blocked
        "T7": "Ready",  # its dependency was closed by a merge
        "T8": "Done",
        "T9": "Agent review",
    }
    assert "  T5 [human] The owner's" in out
    assert "warning: T2 appears twice" in err


def test_quiet_hides_the_backlog_warnings(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    text = BACKLOG + "\n## T2: A duplicate\n\n- **Status:** agent-ready\n- **Depends on:** none\n"
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(text))
    monkeypatch.setattr(board, "merged_task_ids", lambda config: set())
    monkeypatch.setattr(board, "task_branches", lambda config: [])
    monkeypatch.setattr(tier, "queue_records", lambda: [])
    board.main(["show", "--quiet"], backlog_config())
    assert capsys.readouterr().err == ""


def test_merge_commits_that_close_tasks_mark_them_done(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_env: None
) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    git("init", "--quiet", "-b", "main", str(root), cwd=tmp_path)
    for message in (
        "Merge pull request #5\n\nCloses T2\ncloses t3",
        "docs: say that a PR Closes T9 in prose",  # not at the start of a line
        "fix: x (#6)\n\nCloses T12x",
    ):
        git("commit", "--quiet", "--allow-empty", "-m", message, cwd=root)
    monkeypatch.chdir(root)
    monkeypatch.setattr(board, "merged_pr_task_ids", lambda config: set())
    # No origin here, so it falls back to the local default branch.
    assert board.merged_task_ids(backlog_config()) == {"T2", "T3"}


def test_human_merged_pr_bodies_close_tasks(monkeypatch: pytest.MonkeyPatch) -> None:
    """A PR the human merges in GitHub gets GitHub's merge message, without the PR body,
    so the board also reads merged PRs' bodies, over REST."""
    asked: list[str] = []

    def fake(repo: str, path: str, *extra: str, paginate: bool = False) -> Any:
        asked.append(path)
        return [
            {"body": "Closes T7 · **Tier** C", "merged_at": "t"},
            {"body": "Fixes t9", "merged_at": "t"},
            {"body": None, "merged_at": "t"},
            {"body": "Closes T11", "merged_at": None},  # closed without merging
        ]

    monkeypatch.setattr(gh, "api", fake)
    assert board.merged_pr_task_ids(backlog_config()) == {"T7", "T9"}
    assert asked and asked[0].startswith("pulls?state=closed&base=main")


def test_unreadable_merged_prs_fall_back_to_git(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def failing(*args: Any, **kwargs: Any) -> Any:
        raise SystemExit("failed: gh api ...")

    monkeypatch.setattr(gh, "api", failing)
    assert board.merged_pr_task_ids(backlog_config()) == set()
    assert "Done comes from git alone" in capsys.readouterr().err

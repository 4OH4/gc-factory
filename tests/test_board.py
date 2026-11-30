"""Tests for gc_factory.board: reading the GitHub Project board with canned `gh` responses,
and backlog mode's file board (no network)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from gc_factory import backlog, board, lead, tasks
from gc_factory.config import Config
from support import fixture_config, git

RATE = {"cost": 1, "remaining": 4990, "resetAt": "2026-10-12T15:00:00Z"}


def done(stdout: Any = "", stderr: str = "", code: int = 0) -> subprocess.CompletedProcess[str]:
    text = stdout if isinstance(stdout, str) else json.dumps(stdout)
    return subprocess.CompletedProcess(["gh"], code, text, stderr)


def issue_node(
    n: int, status: str, state: str = "OPEN", labels: tuple[str, ...] = (), body: str = ""
) -> dict[str, Any]:
    return {
        "id": f"item-{n}",
        "status": {"name": status},
        "content": {
            "__typename": "Issue",
            "number": n,
            "title": f"Issue {n}",
            "state": state,
            "body": body,
            "labels": {"nodes": [{"name": label} for label in labels]},
        },
    }


def page(nodes: list[dict[str, Any]], more: bool = False) -> dict[str, Any]:
    items = {"pageInfo": {"hasNextPage": more, "endCursor": "c1"}, "nodes": nodes}
    project = {"items": items}
    return {"data": {"rateLimit": RATE, "repositoryOwner": {"projectV2": project}}}


@pytest.fixture(autouse=True)
def fresh_tally(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(board, "TALLY", board.Tally())


def script_gh(monkeypatch: pytest.MonkeyPatch, replies: list[Any]) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []

    def fake(*args: str) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return replies.pop(0)

    monkeypatch.setattr(board, "_run_gh", fake)
    return calls


BOARD_NODES = [
    issue_node(1, "Backlog", "CLOSED", ("agent-ready",)),
    issue_node(2, "Backlog", "OPEN", ("agent-ready",), "Depends on #1"),
    issue_node(3, "Backlog", "OPEN", ("agent-ready",), "Depends on #4"),
    issue_node(4, "In progress", "OPEN", ("agent-ready",)),
    issue_node(5, "Backlog", "OPEN", ("needs-human",)),
    issue_node(6, "Backlog", "OPEN", ("agent-ready", "blocked")),
]


def test_load_paginates_one_query_per_page(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = [done(page(BOARD_NODES[:3], more=True)), done(page(BOARD_NODES[3:]))]
    calls = script_gh(monkeypatch, replies)
    loaded = board.Board.load("o", 1)
    assert [i["number"] for i in loaded.items] == [1, 2, 3, 4, 5, 6]
    assert len(calls) == 2
    assert "after=c1" in calls[1]
    assert board.TALLY.cost == 2


def test_show_groups_by_status(monkeypatch: pytest.MonkeyPatch) -> None:
    script_gh(monkeypatch, [done(page(BOARD_NODES))])
    lines = board.render_show(board.Board.load("o", 1))
    assert lines[0] == "Backlog:"
    assert "  #5 [human] Issue 5" in lines
    assert "  #4 [agent] Issue 4" in lines
    assert lines.index("In progress:") > lines.index("Backlog:")


def test_rate_limited_response_reports_reset_time(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    limited = {
        "data": {"rateLimit": {"cost": 0, "remaining": 0, "resetAt": "2026-10-12T15:30:00Z"}},
        "errors": [{"type": "RATE_LIMIT", "message": "API rate limit exceeded"}],
    }
    script_gh(monkeypatch, [done(limited, code=1)])
    with pytest.raises(SystemExit) as exc:
        board.main(["show"], project_config)
    assert exc.value.code == "GitHub GraphQL rate limit exhausted; resets at 2026-10-12 15:30 UTC"


def test_unknown_owner_type_is_treated_as_rate_limit(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    reset = {"resources": {"graphql": {"reset": 1791815400}}}  # 2026-10-12 14:30 UTC
    script_gh(monkeypatch, [done("", "unknown owner type", 1), done(reset)])
    with pytest.raises(SystemExit) as exc:
        board.main(["show"], project_config)
    assert exc.value.code == "GitHub GraphQL rate limit exhausted; resets at 2026-10-12 14:30 UTC"


def test_main_prints_allowance_unless_quiet(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    script_gh(monkeypatch, [done(page(BOARD_NODES)), done(page(BOARD_NODES))])
    board.main(["show"], project_config)
    assert "4990 remaining" in capsys.readouterr().err
    board.main(["--quiet", "show"], project_config)
    assert capsys.readouterr().err == ""


def test_main_reads_the_board_named_in_the_config(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    calls = script_gh(monkeypatch, [done(page(BOARD_NODES))])
    board.main(["--quiet", "show"], project_config)
    # [github] project_owner defaults to [project] owner.
    assert "owner=owner-login" in calls[0] and "project=1" in calls[0]


def test_main_without_a_board_number_says_what_to_set(monkeypatch: pytest.MonkeyPatch) -> None:
    script_gh(monkeypatch, [])
    with pytest.raises(SystemExit, match="project_number"):
        board.main(["show"], fixture_config(github__project_number=0))


def test_lead_reads_the_board_with_show(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[str, ...]] = []

    def fake_run(*args: str, **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        out = "Ready:\n  #2 [agent] Issue 2\nDone:\n  #1 [agent] x\n"
        return subprocess.CompletedProcess(list(args), 0, out, "GraphQL: 1 point(s) used")

    monkeypatch.setattr(lead, "run", fake_run)
    lead.status_board(lead.read_board(Path(".")))
    shown = capsys.readouterr().out
    assert len(calls) == 1
    assert calls[0][0] == sys.executable
    assert Path(calls[0][1]) == lead.CLI and lead.CLI.name == "gc_factory_cli.py"
    assert lead.CLI.exists()
    assert calls[0][2:] == ("board", "show")
    assert "GraphQL: 1 point(s) used" in shown
    assert "#2 [agent] Issue 2" in shown and "#1" not in shown


@pytest.mark.parametrize("kind", ["RATE_LIMITED", "RATE_LIMIT"])
def test_both_rate_limit_error_types(
    monkeypatch: pytest.MonkeyPatch, kind: str, project_config: Config
) -> None:
    limited = {
        "data": {"rateLimit": {"cost": 0, "remaining": 0, "resetAt": "2026-10-12T15:30:00Z"}},
        "errors": [{"type": kind, "message": "API rate limit exceeded"}],
    }
    script_gh(monkeypatch, [done(limited, code=1)])
    with pytest.raises(SystemExit, match="resets at 2026-10-12 15:30 UTC"):
        board.main(["show"], project_config)


def test_secondary_rate_limit_has_its_own_message(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    stderr = "gh: You have exceeded a secondary rate limit (HTTP 403)"
    script_gh(monkeypatch, [done("", stderr, 1)])
    with pytest.raises(SystemExit, match="secondary rate limit hit; wait a minute"):
        board.main(["show"], project_config)


def test_quiet_after_subcommand(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    script_gh(monkeypatch, [done(page(BOARD_NODES))])
    board.main(["show", "--quiet"], project_config)
    assert capsys.readouterr().err == ""


def test_draft_items_keep_their_title() -> None:
    node = {"id": "d", "status": None, "content": {"__typename": "DraftIssue", "title": "Idea"}}
    assert board.parse_item(node)["title"] == "Idea"


# --- backlog mode: the file board ---------------------------------------------------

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

## T4: In progress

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
"""


def backlog_config() -> Config:
    return fixture_config(project__tracking="backlog")


def file_board() -> board.FileBoard:
    return board.FileBoard(backlog_config(), backlog.parse(BACKLOG).tasks, merged={"T8"})


def test_file_board_works_out_done_and_ready() -> None:
    statuses = {i["id"]: i["status"] for i in file_board().items}
    assert statuses == {
        "T1": "Done",  # its Status is done
        "T2": "Ready",  # its dependency is done
        "T3": "Backlog",  # waits for T4, which is open
        "T4": "Ready",
        "T5": "Backlog",  # needs-human without agent-ready waits for the owner
        "T6": "Backlog",  # blocked
        "T7": "Ready",  # agents build it; its dependency was closed by a merge
        "T8": "Done",  # closed by a merge
    }


def test_file_board_shows_task_ids() -> None:
    lines = board.render_show(file_board())
    assert lines[0] == "Backlog:"
    assert lines[1:4] == ["  T3 [agent] Waits for T4", "  T5 [human] The owner's", "  T6 [agent] Blocked"]
    assert lines[lines.index("Ready:") + 1] == "  T2 [agent] Unblocked once T1 is done"
    assert "  T7 [human] Agents build it, the owner merges it" in lines


def test_file_board_load_uses_the_backlog_and_git(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    text = BACKLOG + "\n## T2: A duplicate\n\n- **Status:** agent-ready\n- **Depends on:** none\n"
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(text))
    monkeypatch.setattr(board, "merged_task_ids", lambda config: {"T4"})
    by_id = {i["id"]: i for i in board.FileBoard.load(backlog_config()).items}
    assert by_id["T4"]["state"] == "CLOSED" and by_id["T4"]["status"] == "Done"
    assert by_id["T3"]["status"] == "Ready"  # T4 is closed now
    assert "warning: T2 appears twice" in capsys.readouterr().err


def test_board_main_in_backlog_mode_needs_no_github(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(BACKLOG))
    monkeypatch.setattr(board, "merged_task_ids", lambda config: set())

    def no_gh(*args: str) -> Any:
        raise AssertionError("backlog mode must not call gh")

    monkeypatch.setattr(board, "_run_gh", no_gh)
    board.main(["show"], backlog_config())
    out, err = capsys.readouterr()
    assert "Ready:" in out and "  T2 [agent] Unblocked once T1 is done" in out
    assert "GraphQL" not in err  # no allowance line in backlog mode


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
    # No origin here, so it falls back to the local default branch.
    assert board.merged_task_ids(backlog_config()) == {"T2", "T3"}


def test_human_merged_pr_bodies_close_tasks(monkeypatch: pytest.MonkeyPatch) -> None:
    """A PR the human merges in GitHub gets GitHub's merge message, without the PR body,
    so the board also reads merged PRs' bodies."""

    def fake(*args: str) -> subprocess.CompletedProcess[str]:
        assert args[:2] == ("pr", "list")
        body = json.dumps([{"body": "Closes T7 · **Tier** C"}, {"body": "Fixes t9"}, {"body": None}])
        return subprocess.CompletedProcess(args, 0, body, "")

    monkeypatch.setattr(board, "_run_gh", fake)
    assert board.merged_pr_task_ids(backlog_config()) == {"T7", "T9"}


def test_unreadable_merged_prs_fall_back_to_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        board, "_run_gh", lambda *a: subprocess.CompletedProcess(a, 1, "", "no network")
    )
    assert board.merged_pr_task_ids(backlog_config()) == set()

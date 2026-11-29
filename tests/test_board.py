"""Tests for gc_factory.board: the GitHub Project board with canned `gh` responses, and
backlog mode's file board (no network)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from gc_factory import backlog, board, lead, tasks
from gc_factory.config import Config
from support import fixture_config, git, make_repo

OPTIONS = [{"id": f"opt-{s}", "name": s} for s in board.STATUSES]
FIELD = {"id": "field-1", "options": OPTIONS}
RATE = {"cost": 1, "remaining": 4990, "resetAt": "2026-10-12T15:00:00Z"}
MUTATION_OK = {"data": {"updateProjectV2ItemFieldValue": {}}}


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
    project = {"id": "proj-1", "field": FIELD, "items": items}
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


def test_promote_rules(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    script_gh(monkeypatch, [done(page(BOARD_NODES))])
    board.promote(board.Board.load("o", 1), "o/r", dry_run=True)
    out = capsys.readouterr().out
    assert "#1: would move Backlog -> Done (closed)" in out
    assert "#2: would move Backlog -> Ready" in out
    for n in (3, 5, 6):  # open dependency / needs-human / blocked
        assert f"#{n}:" not in out


def test_promote_asks_rest_for_dependencies_off_the_board(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    nodes = [issue_node(7, "Backlog", "OPEN", ("agent-ready",), "Depends on #99")]
    replies = [done(page(nodes)), done({"state": "closed"}), done(MUTATION_OK)]
    calls = script_gh(monkeypatch, replies)
    loaded = board.Board.load("o", 1)
    board.promote(loaded, "o/r", dry_run=False)
    assert calls[1] == ("api", "repos/o/r/issues/99")
    assert loaded.items[0]["status"] == "Ready"


def test_show_groups_by_status(monkeypatch: pytest.MonkeyPatch) -> None:
    script_gh(monkeypatch, [done(page(BOARD_NODES))])
    lines = board.render_show(board.Board.load("o", 1))
    assert lines[0] == "Backlog:"
    assert "  #5 [human] Issue 5" in lines
    assert "  #4 [agent] Issue 4" in lines
    assert lines.index("In progress:") > lines.index("Backlog:")


def set_query_reply(status: str = "Ready") -> dict[str, Any]:
    nodes = [
        {"id": "other", "project": {"id": "proj-x"}, "status": None},
        {"id": "item-9", "project": {"id": "proj-1"}, "status": {"name": status}},
    ]
    return {
        "data": {
            "rateLimit": RATE,
            "repository": {"issue": {"projectItems": {"nodes": nodes}}},
            "repositoryOwner": {"projectV2": {"id": "proj-1", "field": FIELD}},
        }
    }


def test_set_uses_one_query_and_one_mutation(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = script_gh(monkeypatch, [done(set_query_reply()), done(MUTATION_OK)])
    board.set_status_directly("o/r", "o", 1, 9, "In progress")
    assert len(calls) == 2
    assert "item=item-9" in calls[1] and "option=opt-In progress" in calls[1]
    assert "#9: Ready -> In progress" in capsys.readouterr().out
    assert board.TALLY.cost == 2


def test_set_rejects_unknown_status(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = script_gh(monkeypatch, [])
    with pytest.raises(SystemExit, match="unknown status"):
        board.set_status_directly("o/r", "o", 1, 9, "Nope")
    assert calls == []


def test_set_fails_when_issue_not_on_project(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = set_query_reply()
    reply["data"]["repository"]["issue"]["projectItems"]["nodes"] = []
    script_gh(monkeypatch, [done(reply)])
    with pytest.raises(SystemExit, match="not on project"):
        board.set_status_directly("o/r", "o", 1, 9, "Ready")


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


def test_lead_loads_the_board_once(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[str, ...]] = []

    def fake_run(*args: str, **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        out = (
            f"nothing to promote\n{lead.BOARD_MARKER}\n"
            "Ready:\n  #2 [agent] Issue 2\nDone:\n  #1 [agent] x\n"
        )
        return subprocess.CompletedProcess(list(args), 0, out, "GraphQL: 1 point(s) used")

    monkeypatch.setattr(lead, "run", fake_run)
    lead.status_board(lead.sync_board(Path(".")))
    shown = capsys.readouterr().out
    assert len(calls) == 1
    assert calls[0][0] == sys.executable
    assert Path(calls[0][1]) == lead.CLI and lead.CLI.name == "gc_factory_cli.py"
    assert lead.CLI.exists()
    assert calls[0][2:] == ("board", "promote", "--show")
    assert "GraphQL: 1 point(s) used" in shown
    assert "#2 [agent] Issue 2" in shown and "#1" not in shown


def test_missing_dependency_is_treated_as_open(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    nodes = [
        issue_node(7, "Backlog", "OPEN", ("agent-ready",), "Depends on #999"),
        issue_node(8, "Backlog", "OPEN", ("agent-ready",)),
    ]
    not_found = done('{"message": "Not Found", "status": "404"}', "gh: Not Found (HTTP 404)", 1)
    script_gh(monkeypatch, [done(page(nodes)), not_found, done(MUTATION_OK)])
    loaded = board.Board.load("o", 1)
    board.promote(loaded, "o/r", dry_run=False)
    assert [i["status"] for i in loaded.items] == ["Backlog", "Ready"]
    assert "#999" in capsys.readouterr().err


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


def file_board(tmp_path: Path, state: dict[str, str] | None = None) -> board.FileBoard:
    state_file = tmp_path / "gc-factory" / "board.json"
    if state is not None:
        board.write_state(state_file, state)
    found = backlog.parse(BACKLOG)
    return board.FileBoard(backlog_config(), found.tasks, state_file, merged={"T8"})


def test_file_board_promotes_by_the_same_rule_as_github_mode(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fb = file_board(tmp_path, {"T4": "In progress"})
    fb.promote(dry_run=True)
    out = capsys.readouterr().out
    assert "T1: would move Backlog -> Done (closed)" in out
    assert "T8: would move Backlog -> Done (closed)" in out
    assert "T2: would move Backlog -> Ready (deps ['T1'] closed)" in out
    assert "T7: would move Backlog -> Ready (deps ['T8'] closed)" in out
    for task in ("T3", "T4", "T5", "T6"):  # open dependency / not in Backlog / human / blocked
        assert f"{task}:" not in out
    assert board.read_state(fb.state_file) == {"T4": "In progress"}  # a dry run writes nothing


def test_file_board_promote_writes_the_local_state(tmp_path: Path) -> None:
    fb = file_board(tmp_path, {"T4": "In progress"})
    fb.promote(dry_run=False)
    saved = board.read_state(fb.state_file)
    assert saved == {
        "T1": "Done",
        "T2": "Ready",
        "T4": "In progress",
        "T7": "Ready",
        "T8": "Done",
    }
    # A fresh load sees the same statuses.
    again = file_board(tmp_path)
    assert {i["id"]: i["status"] for i in again.items}["T2"] == "Ready"


def test_file_board_set_moves_one_task(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fb = file_board(tmp_path)
    fb.set_status("t4", "Agent review")
    assert "T4: Backlog -> Agent review" in capsys.readouterr().out
    assert board.read_state(fb.state_file) == {"T4": "Agent review"}


def test_file_board_set_refuses_an_unknown_status_or_task(tmp_path: Path) -> None:
    fb = file_board(tmp_path)
    with pytest.raises(SystemExit, match="unknown status"):
        fb.set_status("T4", "Doing")
    with pytest.raises(SystemExit, match="T99 is not in docs/BACKLOG.md"):
        fb.set_status("T99", "Ready")
    assert not fb.state_file.exists()


def test_file_board_shows_task_ids(tmp_path: Path) -> None:
    lines = board.render_show(file_board(tmp_path, {"T4": "In progress"}))
    assert lines[0] == "Backlog:"
    assert "  T5 [human] The owner's" in lines
    assert lines[lines.index("In progress:") + 1] == "  T4 [agent] In progress"
    backlog_rows = lines[1 : lines.index("In progress:")]
    assert backlog_rows[0].startswith("  T1 ")


def test_an_unreadable_state_file_counts_as_empty(tmp_path: Path) -> None:
    path = tmp_path / "board.json"
    path.write_text("{not json", encoding="utf-8")
    assert board.read_state(path) == {}
    path.write_text("[1, 2]", encoding="utf-8")
    assert board.read_state(path) == {}
    assert board.read_state(tmp_path / "missing.json") == {}


def test_file_board_load_uses_the_backlog_the_state_and_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / "board.json"
    board.write_state(state_file, {"T4": "In progress"})
    text = BACKLOG + "\n## T2: A duplicate\n\n- **Status:** agent-ready\n- **Depends on:** none\n"
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(text))
    monkeypatch.setattr(board, "state_path", lambda: state_file)
    monkeypatch.setattr(board, "merged_task_ids", lambda config: {"T3"})
    fb = board.FileBoard.load(backlog_config())
    by_id = {i["id"]: i for i in fb.items}
    assert by_id["T3"]["state"] == "CLOSED"
    assert by_id["T4"]["status"] == "In progress"
    assert "warning: T2 appears twice" in capsys.readouterr().err


def test_board_main_in_backlog_mode_needs_no_github(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    state_file = tmp_path / "board.json"
    monkeypatch.setattr(tasks, "load_backlog", lambda config=None: backlog.parse(BACKLOG))
    monkeypatch.setattr(board, "state_path", lambda: state_file)
    monkeypatch.setattr(board, "merged_task_ids", lambda config: set())

    def no_gh(*args: str) -> Any:
        raise AssertionError("backlog mode must not call gh")

    monkeypatch.setattr(board, "_run_gh", no_gh)
    board.main(["promote", "--show"], backlog_config())
    out, err = capsys.readouterr()
    promoted, _, listing = out.partition(board.BOARD_MARKER)
    assert "T2: Backlog -> Ready" in promoted
    assert "Ready:" in listing and "  T2 [agent] Unblocked once T1 is done" in listing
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


def test_the_state_file_is_shared_by_every_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_env: None
) -> None:
    root = make_repo(tmp_path)
    worktree = root / ".claude" / "worktrees" / "agent-1"
    git("worktree", "add", "--quiet", "-b", "agent-1", str(worktree), cwd=root)
    monkeypatch.chdir(root)
    from_main = board.state_path()
    monkeypatch.chdir(worktree)
    # Inside the git directory, so it is never committed.
    assert board.state_path() == from_main == root / ".git" / "gc-factory" / "board.json"


def test_state_path_outside_a_repo_exits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    with pytest.raises(SystemExit, match="not in a git repository"):
        board.state_path()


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

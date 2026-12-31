"""Tests for `gc-factory workflow path|release|step` (gc_factory.workflow): real repositories
and worktrees in tmp_path with a bare origin; only GitHub and the usage reading are faked."""

from __future__ import annotations

import json
import shutil
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from gc_factory import config, deliver, lead, tier, usage, workflow
from support import (
    checkout_refusal,
    copy_of,
    git,
    make_repo,
    push_task_branch,
    rebase_and_force_push,
)

LEFTOVER = "refs/gc-factory/leftover"


@pytest.fixture
def root(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A main checkout (with origin) that the tests run from."""
    checkout = make_repo(tmp_path)
    (checkout / "scripts").mkdir()
    (checkout / "scripts" / "a.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "scripts/a.py", cwd=checkout)
    git("commit", "--quiet", "-m", "add a", cwd=checkout)
    git("push", "--quiet", "origin", "HEAD:main", cwd=checkout)
    git("fetch", "--quiet", "origin", cwd=checkout)
    monkeypatch.chdir(checkout)
    return checkout


def add_worktree(
    root: Path, name: str, branch: str | None = None, pushed: bool = True
) -> Path:
    """`.claude/worktrees/<name>` on `branch` (default `worktree-<name>`) at origin/main.
    A task branch (not the placeholder) is pushed, so that it is clean."""
    branch = branch or f"worktree-{name}"
    path = root / ".claude" / "worktrees" / name
    git("worktree", "add", "--quiet", "-b", branch, str(path), "origin/main", cwd=root)
    if pushed and not branch.startswith("worktree-"):
        git("push", "--quiet", "origin", branch, cwd=path)
        git("fetch", "--quiet", "origin", cwd=root)
    return path


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    """`workflow.main(argv)`: the exit code and what it printed."""
    capsys.readouterr()
    code = 0
    try:
        workflow.main(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 0
    return code, capsys.readouterr().out


def release(
    path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[int, dict[str, Any]]:
    monkeypatch.chdir(path)
    code, printed = run(["release"], capsys)
    return code, json.loads(printed) if printed.strip() else {}


def step(argv: list[str], capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    code, printed = run(["step", *argv], capsys)
    assert code == 0
    return json.loads(printed)


def settle(path: Path, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    return step(["--settle", str(path)], capsys)["settled"][0]


def detached(path: Path) -> bool:
    probe = subprocess.run(
        ["git", "symbolic-ref", "-q", "HEAD"],
        cwd=path,
        capture_output=True,
        check=False,
    )
    return probe.returncode != 0


def status(path: Path) -> str:
    return git("status", "--porcelain", cwd=path)


def make_dirty(path: Path) -> None:
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    (path / "scripts" / "a.py").write_text("a = 2\n", encoding="utf-8")


def leftover_files(root: Path, ref: str) -> dict[str, str]:
    names = git("ls-tree", "-r", "--name-only", ref, cwd=root).splitlines()
    return {n: git("show", f"{ref}:{n}", cwd=root) for n in names}


# release


def test_release_of_a_clean_pushed_tree_frees_the_branch(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is True
    assert result["leftover"] is None
    assert result["branch"] == "task-7-x"
    assert detached(path)
    git("checkout", "-B", "task-7-x", "origin/task-7-x", cwd=root)


def test_release_saves_dirty_files_as_a_leftover_and_changes_none(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)
    before = status(path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert sorted(result["files"]) == ["scratch.txt", "scripts/a.py"]
    ref = f"{LEFTOVER}/wf_abc-1"
    assert git("rev-parse", ref, cwd=root) == result["leftover"]
    assert leftover_files(root, ref)["scratch.txt"] == "scratch"  # git() strips
    assert leftover_files(root, ref)["scripts/a.py"] == "a = 2"
    assert (path / "scratch.txt").read_text(encoding="utf-8") == "scratch\n"
    assert status(path) == before
    assert detached(path)
    git("checkout", "-B", "task-7-x", "origin/task-7-x", cwd=root)


def test_release_names_an_unpushed_commit_and_keeps_it_in_the_leftover(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "new.txt").write_text("new\n", encoding="utf-8")
    git("add", "new.txt", cwd=path)
    git("commit", "--quiet", "-m", "unpushed work", cwd=path)
    sha = git("rev-parse", "HEAD", cwd=path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert [sha.startswith(s) for s in result["unpushed"]] == [True]
    assert sha in git("rev-list", result["leftover"], cwd=root).splitlines()


def test_release_refuses_the_main_checkout_and_a_locked_worktree(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    locked = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(locked)
    git("worktree", "lock", "--reason", "agent running", str(locked), cwd=root)

    code_locked, _ = release(locked, monkeypatch, capsys)
    code_main, _ = release(root, monkeypatch, capsys)

    assert (code_locked, code_main) == (2, 2)
    assert not detached(locked)
    assert git("symbolic-ref", "--short", "HEAD", cwd=root) == "main"
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


# step --settle and --free


def test_settle_removes_a_clean_worktree_and_its_merged_placeholder_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")

    entry = settle(path, capsys)

    assert entry["state"] == "removed"
    assert not path.exists()
    assert "worktree-wf_abc-1" not in git("branch", cwd=root)


def test_settle_keeps_and_detaches_a_dirty_worktree_without_force(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert sorted(entry["files"]) == ["scratch.txt", "scripts/a.py"]
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == entry["leftover"]
    assert path.exists()
    assert detached(path)
    assert (path / "scratch.txt").exists()


def test_settle_reports_a_locked_worktree_and_leaves_it_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    git("worktree", "lock", "--reason", "agent running", str(path), cwd=root)

    entry = settle(path, capsys)

    assert entry["state"] == "locked"
    assert path.exists()
    assert not detached(path)


def test_settle_refuses_paths_outside_the_agent_worktrees(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = tmp_path / "elsewhere"
    git(
        "worktree",
        "add",
        "--quiet",
        "-b",
        "other",
        str(outside),
        "origin/main",
        cwd=root,
    )

    result = step(
        ["--settle", str(root), "--settle", str(outside), "--settle", "/no/such"],
        capsys,
    )

    assert [e["state"] for e in result["settled"]] == ["refused"] * 3
    assert outside.exists()
    assert not detached(outside)
    assert git("symbolic-ref", "--short", "HEAD", cwd=root) == "main"


def test_settle_of_an_unregistered_worktree_path_is_missing(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = settle(root / ".claude" / "worktrees" / "wf_gone-1", capsys)

    assert entry["state"] == "missing"


def test_free_settles_the_worktree_holding_a_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_dead-1", "task-9-y")
    make_dirty(path)

    result = step(["--free", "task-9-y"], capsys)

    assert [e["state"] for e in result["settled"]] == ["left"]
    assert detached(path)
    git("checkout", "-B", "task-9-y", "origin/task-9-y", cwd=root)


def failing_git(
    monkeypatch: pytest.MonkeyPatch, failing: str, stderr: str = "boom"
) -> None:
    """Make `workflow.git` fail the way a real failure does, for one subcommand."""
    real = workflow.git

    def fake(*args: str, **kwargs: Any) -> Any:
        if " ".join(args).startswith(failing):
            if kwargs.get("check", True):
                raise SystemExit(f"failed: git {args[0]}\n{stderr}")
            return subprocess.CompletedProcess(args, 1, "", stderr)
        return real(*args, **kwargs)

    monkeypatch.setattr(workflow, "git", fake)


def test_settle_reports_left_with_a_note_when_detaching_fails(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)
    failing_git(monkeypatch, "switch", "mid-rebase")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert "mid-rebase" in entry["note"]
    assert path.exists()


def test_free_reports_a_worktree_it_cannot_detach(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    make_dirty(add_worktree(root, "wf_dead-1", "task-9-y"))
    failing_git(monkeypatch, "switch")

    result = step(["--free", "task-9-y"], capsys)

    assert [e["state"] for e in result["settled"]] == ["left"]
    assert "note" in result["settled"][0]


def test_settle_keeps_a_clean_worktree_with_a_note_when_removal_fails(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    failing_git(monkeypatch, "worktree remove", "cannot remove")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert entry["note"] == "cannot remove"


# step --deliver


@pytest.fixture
def delivery(monkeypatch: pytest.MonkeyPatch) -> Callable[..., list[Any]]:
    """Fake the PR's queue stage and `deliver.deliver`; return the calls it gets."""

    def install(stage: str, lines: list[str] = (), code: int = 0) -> list[Any]:  # type: ignore[assignment]
        calls: list[Any] = []
        monkeypatch.setattr(tier, "fetch_pr", lambda n: {"number": n})
        monkeypatch.setattr(
            tier, "records_for", lambda prs: [{"pr": prs[0]["number"], "stage": stage}]
        )

        def fake_deliver(
            number: int, *, out: Callable[[str], None] = print, **options: Any
        ) -> int:
            calls.append((number, options.get("mark_ready", False)))
            for line in lines:
                out(line)
            return code

        monkeypatch.setattr(deliver, "deliver", fake_deliver)
        return calls

    return install


def test_deliver_waits_for_a_pr_not_yet_ready(
    delivery: Callable[..., list[Any]], capsys: pytest.CaptureFixture[str]
) -> None:
    calls = delivery("needs-review")

    result = step(["--deliver", "40"], capsys)["deliver"]

    assert calls == []
    assert result["ran"] is False
    assert result["outcome"] is None
    assert "needs-review" in result["lastLine"]
    assert result["stage"] == "needs-review"


@pytest.mark.parametrize(
    ("stage", "lines", "code", "outcome"),
    [
        (
            "ready-for-delivery-review",
            ["merged PR #40 (Tier B)", "confirm later: keep the alias"],
            0,
            "merged",
        ),
        ("ready-to-merge", ["ready for the owner: PR #40"], 0, "ready"),
        ("ready-to-merge", ["stopped at the merge check"], 1, "stopped"),
        ("ready-to-merge", ["merged PR #40 (Tier B)"], 1, "stopped"),
    ],
)
def test_deliver_runs_at_a_ready_stage_and_reports_the_outcome(
    delivery: Callable[..., list[Any]],
    capsys: pytest.CaptureFixture[str],
    stage: str,
    lines: list[str],
    code: int,
    outcome: str,
) -> None:
    calls = delivery(stage, lines, code)

    result = step(["--deliver", "40", "--mark-ready"], capsys)["deliver"]

    assert calls == [(40, True)]
    assert result["ran"] is True
    assert result["outcome"] == outcome
    assert result["lastLine"] == next(
        ln for ln in reversed(lines) if not ln.startswith("confirm later:")
    )
    assert result["confirmLater"] == (
        ["keep the alias"] if "confirm later: keep the alias" in lines else []
    )


def test_deliver_output_from_child_processes_stays_out_of_the_json(
    delivery: Callable[..., list[Any]],
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    delivery("ready-to-merge")

    def noisy_deliver(
        number: int, *, out: Callable[[str], None] = print, **options: Any
    ) -> int:
        subprocess.run(["sh", "-c", "echo child-out; echo child-err >&2"], check=False)
        out("merged PR #40 (Tier B)")
        return 0

    monkeypatch.setattr(deliver, "deliver", noisy_deliver)

    code, printed = run(["step", "--deliver", "40"], capfd)

    assert code == 0
    assert json.loads(printed)["deliver"]["outcome"] == "merged"
    assert "child" not in printed


def test_deliver_from_a_checkout_of_the_project_refuses_before_delivery_runs(
    delivery: Callable[..., list[Any]],
    capsys: pytest.CaptureFixture[str],
    code_in_checkout: Path,
) -> None:
    calls = delivery("ready-to-merge", ["merged PR #40 (Tier B)"])

    result = step(["--deliver", "40"], capsys)["deliver"]

    assert calls == []
    assert result["ran"] is False
    assert result["outcome"] == "stopped"
    assert result["lastLine"] == checkout_refusal("merging PR #40", code_in_checkout)


# step --usage: from a temporary checkout, whose git folder may hold a saved threshold


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (
            ["5-hour: 95%", "pause: 5-hour at or above 90%", "parallel: 0"],
            {"pause": True, "unavailable": False, "parallel": 0},
        ),
        (
            ["usage unavailable (OSError)", "parallel: 3"],
            {"pause": False, "unavailable": True, "parallel": 3},
        ),
    ],
)
def test_usage_reading_reports_pause_and_unreadable_as_fields(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    lines: list[str],
    expected: dict[str, Any],
) -> None:
    monkeypatch.setattr(usage, "gate_limits", lambda: ({}, None))
    monkeypatch.setattr(usage, "apply_limits", lambda limits: None)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: lines)

    result = step(["--usage"], capsys)["usage"]

    assert {k: result[k] for k in expected} == expected
    assert result["line"] == next(
        (ln for ln in lines if ln.startswith("pause:")), lines[0]
    )


@pytest.mark.usefixtures("root")
def test_usage_applies_the_configured_limits(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    applied: list[Any] = []
    monkeypatch.setattr(usage, "gate_limits", lambda: ({"five_hour": 80}, None))
    monkeypatch.setattr(usage, "apply_limits", applied.append)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: ["parallel: 2"])

    step(["--usage"], capsys)

    assert applied == [{"five_hour": 80}]


def test_a_saved_weekly_threshold_reaches_the_workflows_reading(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = datetime(2026, 12, 22, 13, tzinfo=UTC)
    reset = now + timedelta(hours=16)
    payload = {
        "five_hour": {"utilization": 10.0, "resets_at": reset.isoformat()},
        "seven_day": {"utilization": 92.0, "resets_at": reset.isoformat()},
    }
    limits = config.defaults().data["limits"]
    monkeypatch.setattr(usage, "gate_limits", lambda: (limits, None))
    reader = partial(usage.read_limits, lambda: "invented", lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    monkeypatch.setattr(usage, "now", lambda: now, raising=False)
    assert step(["--usage"], capsys)["usage"]["pause"] is True

    usage.save_threshold(98, reset, root)
    monkeypatch.chdir(add_worktree(root, "agent-1"))
    reading = step(["--usage"], capsys)["usage"]
    assert (reading["pause"], reading["parallel"]) == (False, 10)


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize(
    ("week", "pause", "parallel"), [(12.0, False, 10), (92.0, True, 0)]
)
def test_the_workflows_reading_without_a_five_hour_limit_pauses_on_weekly_only(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    week: float,
    pause: bool,
    parallel: int,
) -> None:
    now = datetime(2026, 12, 22, 13, tzinfo=UTC)
    reset = (now + timedelta(hours=16)).isoformat()
    payload = {
        "five_hour": None,
        "seven_day": {"utilization": week, "resets_at": reset},
    }
    limits = config.defaults().data["limits"]
    monkeypatch.setattr(usage, "gate_limits", lambda: (limits, None))
    reader = partial(usage.read_limits, lambda: "invented", lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    monkeypatch.setattr(usage, "now", lambda: now, raising=False)

    reading = step(["--usage"], capsys)["usage"]

    assert (reading["unavailable"], reading["pause"], reading["parallel"]) == (
        False,
        pause,
        parallel,
    )


# command line


def test_a_usage_error_exits_2(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["step"], capsys)[0] == 2
    assert run(["step", "--deliver", "abc"], capsys)[0] == 2


def test_path_of_an_unknown_workflow_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(["path", "nope"], capsys)[0] == 2


def test_path_prints_the_script_in_the_workflows_folder(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "batch.js").write_text("// workflow\n", encoding="utf-8")
    monkeypatch.setattr(workflow, "WORKFLOWS", tmp_path)

    code, printed = run(["path", "batch"], capsys)

    assert code == 0
    assert printed.strip() == str(tmp_path / "batch.js")


# follow-ups from the reviews of the first version (task 271)


def stop_mid_rebase(root: Path, name: str, branch: str) -> Path:
    """A worktree on `branch` stopped by a conflicting `git rebase origin/main`."""
    path = add_worktree(root, name, branch)
    (path / "scripts" / "a.py").write_text(f"a = '{name}'\n", encoding="utf-8")
    git("commit", "--quiet", "-am", "theirs", cwd=path)
    git("push", "--quiet", "origin", branch, cwd=path)
    return path


def conflict_on_main(root: Path) -> None:
    (root / "scripts" / "a.py").write_text("a = 3\n", encoding="utf-8")
    git("commit", "--quiet", "-am", "ours", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)


def start_rebase(path: Path) -> None:
    stopped = subprocess.run(
        ["git", "rebase", "origin/main"], cwd=path, capture_output=True, check=False
    )
    assert stopped.returncode != 0 and detached(path)  # git lists it as detached


def test_free_finds_a_worktree_stopped_mid_rebase_and_frees_its_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = stop_mid_rebase(root, "wf_dead-1", "task-9-x")
    conflict_on_main(root)
    start_rebase(path)
    conflicted = (path / "scripts" / "a.py").read_text(encoding="utf-8")

    result = step(["--free", "task-9-x"], capsys)

    assert [e["worktree"] for e in result["settled"]] == [str(path)]
    assert result["settled"][0]["state"] == "left"
    assert result["settled"][0]["leftover"]
    assert (path / "scripts" / "a.py").read_text(encoding="utf-8") == conflicted
    other = root.parent / "elsewhere"
    git("worktree", "add", "--quiet", str(other), "task-9-x", cwd=root)  # not held now


def test_free_leaves_a_mid_rebase_worktree_on_another_branch_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = stop_mid_rebase(root, "wf_dead-1", "task-9-z")
    conflict_on_main(root)
    start_rebase(path)

    result = step(["--free", "task-9-x"], capsys)

    assert result["settled"] == []
    assert detached(path)


def test_free_skips_a_registered_worktree_whose_folder_is_gone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-8-y")
    git("switch", "--detach", cwd=path)
    shutil.rmtree(path)

    result = step(["--free", "task-8-y"], capsys)

    assert result["settled"] == []


def test_settle_reports_a_removed_worktree_whose_placeholder_branch_stays(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")
    failing_git(monkeypatch, "branch -D", "branch is checked out elsewhere")

    entry = settle(path, capsys)

    assert not path.exists()
    assert entry["state"] == "removed"
    assert "branch is checked out elsewhere" in entry["branch_error"]


def test_settle_reports_a_removed_worktree_when_the_placeholder_check_stops(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")

    def timed_out(*args: Any, **kwargs: Any) -> bool:
        raise SystemExit("timed out after 120s: git merge-base")

    monkeypatch.setattr(workflow.lead, "is_merged", timed_out)

    entry = settle(path, capsys)

    assert not path.exists()
    assert entry["state"] == "removed"
    assert "timed out" in entry["branch_error"]


def test_deliver_json_is_last_when_a_child_writes_to_standard_error(
    delivery: Callable[..., list[Any]],
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    delivery("ready-to-merge")

    def noisy_deliver(
        number: int, *, out: Callable[[str], None] = print, **options: Any
    ) -> int:
        subprocess.run(["sh", "-c", "echo child-err >&2"], check=False)
        out("merged PR #40 (Tier B)")
        return 0

    monkeypatch.setattr(deliver, "deliver", noisy_deliver)

    code, printed = run(["step", "--deliver", "40"], capfd)

    seen = capfd.readouterr()  # anything the child wrote after `run` collected output

    assert code == 0
    assert json.loads(printed)["deliver"]["ran"] is True  # the whole output is the JSON
    assert "child-err" not in printed
    assert "child-err" not in seen.err


# leftover refs and checkouts (task 286)


def test_a_clean_release_deletes_its_own_earlier_leftover(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_run-1", "task-7-x")
    make_dirty(path)
    release(path, monkeypatch, capsys)
    ref = f"{LEFTOVER}/wf_run-1"
    assert git("rev-parse", ref, cwd=root)
    git("checkout", "--quiet", "-B", "task-7-x", "origin/task-7-x", cwd=path)
    git("reset", "--hard", "--quiet", cwd=path)
    (path / "scratch.txt").unlink()

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is True
    assert result["leftover"] is None
    refs = git("for-each-ref", "--format=%(refname)", LEFTOVER, cwd=root)
    assert refs == ""


def test_step_usage_needs_no_git_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    monkeypatch.setattr(usage, "gate_limits", lambda: ({}, None))
    monkeypatch.setattr(usage, "apply_limits", lambda limits: None)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: ["parallel: 2"])

    result = step(["--usage"], capsys)

    assert result["usage"]["parallel"] == 2


def test_settle_and_free_act_on_the_main_checkouts_worktrees_from_another_worktree(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    first = add_worktree(root, "wf_abc-1", "task-9-y")
    second = add_worktree(root, "wf_abc-2", "task-9-z")
    monkeypatch.chdir(second)

    entry = settle(first, capsys)

    assert entry["state"] == "removed"
    assert not first.exists()

    third = add_worktree(root, "wf_abc-3", "task-9-w")
    monkeypatch.chdir(second)

    result = step(["--free", "task-9-w"], capsys)

    assert [e["worktree"] for e in result["settled"]] == [str(third)]
    assert result["settled"][0]["state"] == "removed"


# copies of pushed branches, and the agent's own lock (task 312)

OWN_LOCK = "claude agent wf_abc-1 (pid 1 start 2)"


def newest_reflog_entry(path: Path) -> str:
    return git("reflog", "show", "--format=%gs", "HEAD", cwd=path).splitlines()[0]


def locked(root: Path, path: Path) -> bool:
    entry = next(
        e
        for e in workflow.registered(root)
        if Path(e["worktree"]).resolve() == path.resolve()
    )
    return "locked" in entry


def test_a_clean_release_marks_its_detach_as_a_pushed_copy(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-5-x")

    code, result = release(path, monkeypatch, capsys)

    assert (code, result["clean"]) == (0, True)
    assert newest_reflog_entry(path) == "gc-factory release: pushed task-5-x"
    assert lead.pushed_copy(path) == "task-5-x"


def test_a_release_that_saves_an_unpushed_commit_detaches_with_gits_own_message(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "new.txt").write_text("new\n", encoding="utf-8")
    git("add", "new.txt", cwd=path)
    git("commit", "--quiet", "-m", "unpushed work", cwd=path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == result["leftover"]
    assert newest_reflog_entry(path).startswith("checkout: moving from task-7-x to ")
    assert lead.pushed_copy(path) is None


def test_settle_removes_a_reviewers_clean_copy_of_a_branch_since_rebased(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    push_task_branch(root, "task-5-x")
    path = copy_of(root, "wf_abc-1", "origin/task-5-x")
    rebase_and_force_push(root, "task-5-x")

    entry = settle(path, capsys)

    assert entry["state"] == "removed"
    assert not path.exists()
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


def test_settle_saves_the_files_left_in_a_copy_of_a_branch_since_rebased(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    push_task_branch(root, "task-5-x")
    path = copy_of(root, "wf_abc-1", "origin/task-5-x")
    (path / "notes.md").write_text("draft\n", encoding="utf-8")
    rebase_and_force_push(root, "task-5-x")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert path.exists()
    assert leftover_files(root, f"{LEFTOVER}/wf_abc-1")["notes.md"] == "draft"


def test_release_goes_ahead_under_its_own_agents_lock_and_keeps_the_lock(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    git("worktree", "lock", "--reason", OWN_LOCK, str(path), cwd=root)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == result["leftover"]
    assert leftover_files(root, f"{LEFTOVER}/wf_abc-1")["scratch.txt"] == "scratch"
    assert detached(path)
    assert locked(root, path)


@pytest.mark.parametrize(
    "reason", ["claude agent wf_abc-10 (pid 1 start 2)", "agent running", None]
)
def test_release_refuses_any_lock_but_its_own_agents(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reason: str | None,
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    given = ["--reason", reason] if reason is not None else []
    git("worktree", "lock", *given, str(path), cwd=root)
    monkeypatch.chdir(path)
    capsys.readouterr()

    with pytest.raises(SystemExit) as stopped:
        workflow.main(["release"])

    assert stopped.value.code == 2
    assert capsys.readouterr().err.startswith("refused:")
    assert git("symbolic-ref", "--short", "HEAD", cwd=path) == "task-7-x"
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


def test_settle_still_leaves_a_worktree_under_its_agents_lock_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    git("worktree", "lock", "--reason", OWN_LOCK, str(path), cwd=root)

    entry = settle(path, capsys)

    assert entry["state"] == "locked"
    assert path.exists()
    assert not detached(path)
    assert locked(root, path)


@pytest.mark.parametrize(
    ("reason", "own"),
    [
        (OWN_LOCK, True),
        ("claude agent wf_abc-1", True),
        (f"  {OWN_LOCK}\n", True),
        ("claude agent wf_abc-10 (pid 1 start 2)", False),
        ("claude agent wf_abc-1(pid 1 start 2)", False),
        ("claude agent wf_abc", False),
        ("agent running", False),
        ("", False),
    ],
)
def test_own_agent_lock_matches_only_the_folders_own_agent(
    reason: str, own: bool
) -> None:
    assert workflow.own_agent_lock(reason, "wf_abc-1") is own
